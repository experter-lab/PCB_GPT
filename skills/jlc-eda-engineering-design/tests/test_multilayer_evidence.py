"""Rebuild the dual-load DDR trees and surface overlaps from the measured copper."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import sys
import unittest

import yaml

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from audit_routes import RULES, audit
from route_input import snapshot

DATA = SKILL.parents[1] / "research/notes/measurements"


def review(doc):
    return audit(snapshot(json.dumps(doc)), yaml.safe_load(RULES.read_bytes()), snapshot=True)


def node(terminal):
    return terminal["layer_id"], *terminal["at_mm"]


def root_path(parents, end):
    path = []
    while end is not None:
        path.append(end)
        end = parents[end]
    return path[::-1]


def last_common(first, second):
    for a, b in zip(first, second):
        if a != b:
            break
        last = a
    return last


class DualLoadDdr(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((DATA / "gp-evm-ddr-routes.json").read_bytes())

    def test_routing_profiles_preserve_topology_and_limit_columns(self):
        rules = {r["id"]: r for r in yaml.safe_load(RULES.read_bytes())["rules"]}
        self.assertIn(self.doc["metadata"]["topology"],
                      rules["DDR-BYTE-001"]["parameters"]["supported_memory_topologies"])
        dual = rules["DDR-CA-001"]
        self.assertEqual(dual["status"], "conditional")
        params = dual["parameters"]
        self.assertEqual(params["a3_skew_max_mil"], {"two_same_side_x8": 125, "two_mirrored_x8": 25})
        self.assertEqual(params["a3_length_max_mil"], 660)
        self.assertEqual(params["at_length_typ_mil"], 500)
        self.assertEqual(params["at_addr_ctrl_skew_typ_mil"], 100)
        self.assertEqual(params["at_ck_skew_max_mil"], 5)
        self.assertNotIn("at_length_max_mil", params)
        self.assertEqual(params["caclm_offset_mil"], 300)

    def test_50_trees_match_every_ball_branch_and_via_layer(self):
        self.assertEqual(len(self.doc["terminals"]), 158)
        self.assertEqual(len(self.doc["vias"]), 136)
        self.assertEqual(sum(len(v["used"]) == 3 for v in self.doc["vias"]), 31)
        self.assertEqual(Counter(p["net_class"] for p in self.doc["paths"]),
                         dict(DQ0=9, DQS0=2, DQ1=9, DQS1=2, ADDR_CTRL=25, CK=2, reset=1))
        self.assertEqual({p["layer_id"] for p in self.doc["metadata"]["placement"]}, {1})
        for path in self.doc["paths"]:
            with self.subTest(net=path["net"]):
                self.check_tree(path)

    def check_tree(self, path):
        net = path["net"]
        edges = defaultdict(dict)
        for s in self.doc["lines"]:
            if s["net"] == net:
                a = s["layer_id"], *s["start_mm"]
                b = s["layer_id"], *s["end_mm"]
                self.assertNotIn(b, edges[a])
                edges[a][b] = edges[b][a] = math.dist(a[1:], b[1:])
        for via in self.doc["vias"]:
            if via["net"] != net:
                continue
            hits = sorted(p for p in edges if p[1:] == (via["x_mm"], via["y_mm"]))
            self.assertEqual([p[0] for p in hits], via["used"])
            for a, b in zip(hits, hits[1:]):
                edges[a][b] = edges[b][a] = 0
        pads = {p["ref"] + "." + p["pad"]: node(p) for p in self.doc["terminals"] if p["net"] == net}
        start = pads.pop(path["source"])
        self.assertTrue(path["source"].startswith("U2."))
        parents = {start: None}
        distance = {start: 0}
        todo = [start]
        while todo:
            here = todo.pop()
            for end, length in edges[here].items():
                if end == parents[here]:
                    continue
                self.assertNotIn(end, parents, "cycle")
                parents[end] = here
                distance[end] = distance[here] + length
                todo.append(end)
        self.assertEqual(parents.keys(), edges.keys())
        self.assertEqual(pads.keys(), path["destinations"].keys())
        used = set()
        for pin, end in pads.items():
            route = root_path(parents, end)
            used.update(route)
            by_layer = Counter()
            for a, b in zip(route, route[1:]):
                if a[0] == b[0]:
                    by_layer[str(a[0])] += edges[a][b]
            measured = path["destinations"][pin]
            self.assertAlmostEqual(distance[end], measured["length_mm"], places=6)
            self.assertEqual({k: round(v, 6) for k, v in by_layer.items()}, measured["by_layer_mm"])
        self.assertEqual(used, set(edges))
        if path["net_class"].startswith("DQ"):
            target = "U33." if path["net_class"].endswith("0") else "U34."
            self.assertEqual(len(pads), 1)
            self.assertTrue(next(iter(pads)).startswith(target))
            return
        tail = pads[path["tail_pad"]]
        trunk = root_path(parents, tail)
        first, second = [next(end for pin, end in pads.items() if pin.startswith(ref))
                         for ref in ("U34.", "U33.")]
        p = last_common(root_path(parents, first), trunk)
        q = last_common(root_path(parents, second), trunk)
        self.assertEqual((p, q), (node(path["tap1"]), node(path["tap2"])))
        self.assertLess(distance[p], distance[q])
        values = dict(to_tap1=distance[p], between_taps=distance[q] - distance[p],
                      to_U34=distance[first] - distance[p], to_U33=distance[second] - distance[q],
                      tail=distance[tail] - distance[q])
        self.assertEqual({k: round(v, 6) for k, v in values.items()}, path["sections_mm"])

    def test_termination_population_and_clock_tail_skew(self):
        parts = {p["ref"]: p for p in self.doc["components"]}
        vtt = [p for p in parts.values() if p["bom_fitted"] and p["bom_value"] == "47"
               and p["pins"]["1"] == "VDDR_VTT"]
        self.assertEqual(len(vtt), 24)
        self.assertFalse(parts["R598"]["bom_fitted"])
        self.assertEqual(parts["R598"]["pins"], {"1": "VDDR_VTT", "2": "DDR_CKE"})
        self.assertEqual(parts["R630"]["pins"]["2"], "VDDS_DDR")
        common = parts["C352"]["pins"]["1"]
        self.assertEqual({parts[r]["pins"]["1"] for r in ("R624", "R625")}, {common})
        self.assertEqual(parts["C352"]["pins"]["2"], "VDDS_DDR")
        paths = {p["net"]: p for p in self.doc["paths"]}
        self.assertEqual(paths["DDR_CKE"]["tail_pad"], "R598.2")
        self.assertAlmostEqual(paths["DDR_CKE"]["sections_mm"]["tail"], 4.303772)
        ck = paths["DDR_CLK"]["sections_mm"]
        ckn = paths["DDR_CLKN"]["sections_mm"]
        self.assertAlmostEqual(abs(ck["tail"] - ckn["tail"]), .610438)
        ca = [p for p in paths.values() if p["net_class"] in ("CK", "ADDR_CTRL")]
        self.assertEqual(sum(p["sections_mm"]["between_taps"] > 660 * .0254 for p in ca), 24)

    def test_clock_microstep_trial_preserves_width_transition_and_outer_ends(self):
        trial, = self.doc["trials"]
        by_id = {s["id"]: s for s in self.doc["lines"]}
        before = [by_id[i] for i in trial["ids"]]
        after = trial["replacement"]
        self.assertEqual(before[0]["start_mm"], after[0]["start_mm"])
        self.assertEqual(before[-1], after[-1])
        self.assertEqual([s["width_mm"] for s in after], [.0762, .0762, .09525])
        for a, b in zip(after, after[1:]):
            self.assertEqual(a["end_mm"], b["start_mm"])
        candidate = [s for s in self.doc["lines"] if s["id"] not in trial["ids"]] + after
        baseline = review(self.doc)
        result = review(dict(self.doc, lines=candidate))
        self.assertEqual((baseline["summary"]["acute"], result["summary"]["acute"]), (2, 0))
        self.assertEqual((baseline["summary"]["short_jog"], result["summary"]["short_jog"]), (221, 219))
        self.assertEqual(result["summary"]["right"], 1)
        corner, = [i for i in result["findings"] if i["kind"] == "right"]
        self.assertEqual(corner["land_context"], [dict(pad="U34.K2", margin_mm=.104775)])
        change = result["nets"]["DDR_CLK"]["length_mm"] - baseline["nets"]["DDR_CLK"]["length_mm"]
        self.assertAlmostEqual(change, trial["local_length_delta_mm"], places=6)

    def test_clock_trial_clearance_to_complement_and_adjacent_ball(self):
        trial, = self.doc["trials"]
        by_id = {s["id"]: s for s in self.doc["lines"]}
        neighbor = by_id["T14647300"]
        ball, = [p for p in trial["adjacent_copper"] if p["id"] == "U34.F1"]

        def distance(point, edge):
            a, b = edge["start_mm"], edge["end_mm"]
            dx, dy = b[0] - a[0], b[1] - a[1]
            scale = ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / (dx * dx + dy * dy)
            scale = min(1, max(0, scale))
            return math.dist(point, (a[0] + scale * dx, a[1] + scale * dy))

        for state, group in [("before", [by_id[i] for i in trial["ids"]]), ("after", trial["replacement"])]:
            # The closest point on CKn is the projection of the fixed start of the narrow run.
            gap = distance(group[0]["start_mm"], neighbor) - (group[0]["width_mm"] + neighbor["width_mm"]) / 2
            self.assertAlmostEqual(gap, .07621291, places=8)
            near_ball = min(distance(ball["geometry_mm"][0], s) - (s["width_mm"] + ball["width_mm"]) / 2
                            for s in group)
            self.assertAlmostEqual(near_ball, trial[state][1]["gap_mm"], places=8)


class CkaaHdi(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((DATA / "ckaa-hdi.json").read_bytes())
        cls.report = review(cls.doc)

    def test_via_pad_pairs_match_quantized_nc_and_paste_independently(self):
        surface = self.report["surface_review"]
        self.assertEqual((surface["pads"], surface["checked_vias"]), (136, 104))
        pairs = surface["drill_pad_pairs"]
        self.assertEqual((len(pairs), len({x["via"] for x in pairs})), (40, 39))
        self.assertEqual({x["pad"] for x in pairs if x["via"] == "V101"}, {"U1.E7", "U1.E8"})
        vias = self.doc["vias"]
        self.assertEqual(Counter(tuple(v["span"]) for v in vias), {(1, 4): 46, (1, 2): 46, (2, 3): 12})
        self.assertEqual(Counter(tuple(v["pad_layers"]) for v in vias if v["span"] == [1, 4]),
                         {(1, 2, 3, 4): 34, (1, 3, 4): 4, (1, 4): 8})
        for v in vias:
            self.assertEqual(v["span"], v["nc"]["span"])
            self.assertLessEqual(math.dist((v["x_mm"], v["y_mm"]), v["nc"]["at_mm"]), math.sqrt(2) * .00127)
        balls = [p for p in self.doc["terminals"] if p["ref"] == "U1"]
        self.assertEqual(len(balls), 94)
        for dia in self.doc["metadata"]["u1_aperture_mm"].values():
            projected = {(v["id"], "U1." + p["pad"]) for v in vias if 1 in v["nc"]["span"] for p in balls
                         if math.dist(p["flash_mm"], v["nc"]["at_mm"]) < (dia + v["nc"]["drill_mm"]) / 2}
            self.assertEqual(projected, {(r["via"], r["pad"]) for r in pairs})
        self.assertEqual(sum(x["offset_mm"] == 0 for x in pairs), 36)
        self.assertEqual(sum(x["center_in_pad"] for x in pairs), 38)

    def test_variants_separate_component_drills_and_staggered_pairs(self):
        cases = self.doc["variants"]
        self.assertEqual(sum(sum(c["nc_by_tool"].values()) for c in cases), 632)
        self.assertEqual([len(v["blind_u1_pads"]) for v in cases], [37, 38, 38, 39, 38, 37])
        self.assertEqual((cases[4]["via_count"], cases[4]["nc_by_tool"]["5"]), (105, 2))
        self.assertEqual({p["ref"] + "." + p["pad"] for p in self.doc["var5_component_holes"]},
                         {"A1.1", "A1.2"})
        self.assertIsNone(cases[0]["u1_nets"]["A9"])
        self.assertEqual(cases[4]["u1_nets"]["A9"], "NetL2_2")
        vias = {v["id"]: v for v in self.doc["vias"]}
        links = self.doc["blind_buried_pairs"]
        self.assertEqual(len(links), 12)
        for link in links:
            a, b = vias[link["blind"]], vias[link["buried"]]
            self.assertEqual((a["span"], b["span"]), ([1, 2], [2, 3]))
            self.assertEqual({a["net"], b["net"]}, {link["net"]})
            d = math.hypot(a["x_mm"] - b["x_mm"], a["y_mm"] - b["y_mm"])
            self.assertAlmostEqual(d, link["offset_mm"])
            self.assertAlmostEqual(d - (a["drill_mm"] + b["drill_mm"]) / 2,
                                   link["projected_drill_gap_mm"])
        self.assertEqual([p["net"] for p in links if p["projected_drill_gap_mm"] < 0], ["P1.12"])

    def test_five_land_turns_stay_visible_for_copper_review(self):
        hits = [i for i in self.report["findings"] if i["kind"] in ("right", "acute")]
        self.assertEqual((self.report["summary"]["right"], self.report["summary"]["acute"]), (2, 3))
        actual = {frozenset(i["ids"]): i["land_context"][0] for i in hits}
        for item in self.doc["reviewed_turns"]:
            self.assertEqual(actual[frozenset(item["ids"])],
                             dict(pad=item["pad"], margin_mm=item["land_edge_margin_mm"]))
