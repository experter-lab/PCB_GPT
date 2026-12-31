"""Regression checks for source-backed, domain-specific evidence fixtures."""
import json
from itertools import combinations
import math
from pathlib import Path
import sys
import unittest

import yaml

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from audit_routes import RULES, audit
from route_input import load_board, snapshot

FIXTURE = Path(__file__).parent / "fixtures" / "beaglebone-ddr-csn-labels.json"
ROUTES = SKILL.parents[1] / "research/notes/measurements/beaglebone-ddr-routes.json"


class BeagleBoneDdrEvidence(unittest.TestCase):
    def test_controller_pin_function_is_not_the_board_net_name(self):
        self.assertTrue(FIXTURE.is_file(), "BeagleBone DDR label evidence fixture is missing")
        evidence = json.loads(FIXTURE.read_text(encoding="utf-8"))

        controller = evidence["controller"]
        memory = evidence["memory"]
        self.assertEqual(controller["pin_function"], "DDR_CSN0")
        self.assertEqual(controller["schematic_net_label"], "DDR_CSn")
        self.assertEqual(controller["parsed_net_name"], "DDR_CSN")
        self.assertNotEqual(controller["pin_function"], controller["parsed_net_name"])
        self.assertEqual(controller["schematic_net_label"].upper(), controller["parsed_net_name"])
        self.assertEqual((controller["reference"], controller["pad"]), ("U5", "H2"))
        self.assertEqual((memory["reference"], memory["pad"], memory["pin_function"]),
                         ("U12", "L2", "CSn"))
        self.assertEqual(evidence["pcb_net_name"], controller["parsed_net_name"])
        self.assertTrue(evidence["imported_pad_pair_confirmed"])
        self.assertFalse(evidence["csn_route_measured"])

    def test_page_part_annotation_does_not_prove_as_built_part(self):
        self.assertTrue(FIXTURE.is_file(), "BeagleBone DDR label evidence fixture is missing")
        evidence = json.loads(FIXTURE.read_text(encoding="utf-8"))
        memory = evidence["memory"]

        self.assertEqual(memory.get("page_part_number_annotation"), "D2516EC4BXGGB")
        self.assertEqual(memory.get("dsn_part_number"), "D2516ECMDXGJD-U")
        self.assertNotEqual(memory["page_part_number_annotation"], memory["dsn_part_number"])
        self.assertEqual(memory["page_design_part_number"], memory["dsn_part_number"])
        self.assertEqual(memory["bom_part_number"], memory["dsn_part_number"])
        self.assertEqual(memory["bom_quantity"], 1)
        self.assertNotEqual(evidence["pcb_revision_tag"], evidence["bom_pcb_revision_tag"])
        self.assertFalse(memory["as_built_part_confirmed"])

    def test_am335x_limit_columns_and_byte_scope(self):
        config = yaml.safe_load(RULES.read_text(encoding="utf-8"))
        rule, = [r for r in config["rules"] if r["id"] == "DDR-BYTE-001"]
        params = rule["parameters"]
        self.assertEqual(rule["status"], "conditional")
        self.assertFalse(params["match_across_bytes"])
        self.assertNotIn("nominal_length_target", params)
        self.assertEqual(params["nominal_length_max"], {"byte0": "DQLM0", "byte1": "DQLM1"})
        stack = params["am335x_ddr3_reference_stackup"]
        self.assertEqual((stack["minimum_copper_layers"], stack["minimum_signal_layers"]), (4, 2))
        self.assertEqual(stack["single_ended_zo_typ_ohm"], 50)
        self.assertNotIn("single_ended_zo_min_ohm", stack)
        self.assertEqual(params["maximum_skew_mil"],
                         dict(dq_within_byte=25, dqs_complementary_pair=5, dqs_to_associated_dq_class=25))

    def test_imported_byte_paths_match_schematic_and_consume_every_via(self):
        doc = json.loads(ROUTES.read_text(encoding="utf-8"))
        # H1 pp. 3 and 7, in D0..D15, DM0, DQS0, DQSn0, DM1, DQS1, DQSn1 order.
        names = [f"DDR_D{i}" for i in range(16)]
        names += [f"DDR_D{role}{lane}" for lane in (0, 1) for role in ("QM", "QS", "QSN")]
        controller = "M3 M4 N1 N2 N3 N4 P3 P4 J1 K1 K2 K3 K4 L3 L4 M1 M2 P1 P2 J2 L1 L2".split()
        memory = "E3 F7 F2 F8 H3 H8 G2 H7 D7 C3 C8 C2 A7 A2 B8 A3 E7 F3 G3 D3 C7 B7".split()
        self.assertEqual(len(doc["terminals"]), 44)
        pads = {(p["net"], p["ref"]): p for p in doc["terminals"]}
        vias = doc["vias"].copy()
        for net, src, dst in zip(names, controller, memory):
            start, end = pads[net, "U5"], pads[net, "U12"]
            self.assertEqual((start["pad"], end["pad"]), (src, dst))
            point, layer = start["at_mm"], start["layer_id"]
            for segment in (s for s in doc["lines"] if s["net"] == net):
                self.assertEqual(point, segment["start_mm"], net)
                if layer != segment["layer_id"]:
                    via, = [v for v in vias if v["net"] == net and [v["x_mm"], v["y_mm"]] == point]
                    self.assertEqual(via["span"], [1, 6])
                    self.assertEqual(via["used"], [layer, segment["layer_id"]])
                    vias.remove(via)
                point, layer = segment["end_mm"], segment["layer_id"]
            self.assertEqual((point, layer), (end["at_mm"], end["layer_id"]), net)
        self.assertFalse(vias)

    def test_rotating_memory_reduces_data_crossings_but_adds_control_crossings(self):
        doc = json.loads(ROUTES.read_text(encoding="utf-8"))

        def nm(point):
            return tuple(round(value * 1_000_000) for value in point)

        def side(a, b, p):
            return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])

        def crossing_count(pairs):
            return sum(side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0
                       for (a, b), (c, d) in combinations(pairs, 2))

        balls = {(p["net"], p["ref"]): nm(p["at_mm"]) for p in doc["terminals"]}
        data = [(balls[p["net"], "U5"], balls[p["net"], "U12"]) for p in doc["paths"]]
        other = [(nm(p["U5_mm"]), nm(p["U12_mm"])) for p in doc["placement_other_nets"]]
        center = nm(doc["metadata"]["u12_anchor_mm"])
        rotated = [(a, tuple(2 * x - y for x, y in zip(center, b))) for a, b in data + other]
        self.assertEqual((len(data), len(other)), (22, 26))
        self.assertEqual((crossing_count(data), crossing_count(rotated[:22])), (161, 63))
        self.assertEqual((crossing_count(data + other), crossing_count(rotated)), (310, 765))

    def test_small_byte_spread_does_not_clear_nominal_length_review(self):
        config = yaml.safe_load(RULES.read_text(encoding="utf-8"))
        params, = [r["parameters"] for r in config["rules"] if r["id"] == "DDR-BYTE-001"]
        result = audit(load_board(ROUTES), config, snapshot=True)
        doc = json.loads(ROUTES.read_text(encoding="utf-8"))
        measurements = result["nets"]
        for lane, ceiling, delta in [("byte0", 22.625304, 0.722972), ("byte1", 16.224504, 4.079095)]:
            group = params["example_byte_groups"][lane]
            data = group["data_nets"] + [group["mask_net"]]
            lengths = [measurements[name]["length_mm"] for name in data]
            strobes = [measurements[name]["length_mm"] for name in group["strobe_pair"]]
            self.assertLess(max(lengths) - min(lengths), 25 * 0.0254)
            self.assertLess(abs(strobes[0] - strobes[1]), 5 * 0.0254)
            self.assertLess(max(abs(x - y) for x in lengths for y in strobes), 25 * 0.0254)
            distances = []
            for net in data:
                a, b = [p["at_mm"] for p in doc["terminals"] if p["net"] == net]
                distances.append(sum(abs(x - y) for x, y in zip(a, b)))
            self.assertAlmostEqual(max(distances), ceiling, places=6)
            self.assertAlmostEqual(max(lengths) - ceiling, delta, places=6)

    def test_cleaned_offsets_replay_with_fixed_ends_and_widths(self):
        config = yaml.safe_load(RULES.read_text(encoding="utf-8"))
        doc = json.loads(ROUTES.read_text(encoding="utf-8"))
        before = audit(load_board(ROUTES), config, snapshot=True)
        jogs = [i for i in before["findings"] if i["kind"] == "short_jog"]
        self.assertEqual({i["net"] for i in jogs}, {"DDR_D1", "DDR_D2", "DDR_D15"})
        self.assertTrue(all(i["outer_turn_deg"] == 0 for i in jogs))
        for trial in doc["trials"]:
            parts = [s for s in doc["lines"] if s["id"] in trial["ids"]]
            self.assertEqual([s["id"] for s in parts], trial["ids"])
            self.assertEqual(len({(s["net"], s["layer_id"], s["width_mm"]) for s in parts}), 1)
            parts[0]["end_mm"] = parts[-1]["start_mm"] = trial["elbow_mm"]
            for segment in parts[1:-1]:
                doc["lines"].remove(segment)
        after = audit(snapshot(json.dumps(doc)), config, snapshot=True)
        for result, count, jog_count in [(before, 415, 3), (after, 409, 0)]:
            summary = result["summary"]
            self.assertEqual((summary["lines"], summary["short_jog"]), (count, jog_count))
            self.assertEqual((summary["vias"], summary["via_junction"]), (32, 6))
            self.assertEqual((summary["right"], summary["acute"], summary["branch"]), (0, 0, 0))
            self.assertEqual(result["coverage"], "partial")
        for net, stats in before["nets"].items():
            change = after["nets"][net]["length_mm"] - stats["length_mm"]
            self.assertTrue(math.isclose(change, -0.000210 if net == "DDR_D15" else 0, abs_tol=1e-6))


if __name__ == "__main__":
    unittest.main()
