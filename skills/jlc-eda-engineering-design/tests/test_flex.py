"""Exercise the straight-strip flex screen and reread the reference coupons."""
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1]
DATA = SKILL.parents[1] / "research/notes/measurements"
TOOL = SKILL / "scripts/audit_flex.py"
sys.path.insert(0, str(SKILL / "scripts"))
from audit_pins import audit_pins
from audit_routes import RULES, audit
from route_input import snapshot
import yaml


def sample():
    return {
        "schema_version": "1.0",
        "metadata": {"physical_layers": ["F.Cu", "B.Cu"], "terminal_geometry": "axis_aligned_mm"},
        "lines": [dict(id="T1", net="OUT", layer_id=1, start_mm=[-8, 0], end_mm=[8, 0], width_mm=.2)],
        "terminals": [], "vias": [],
        "flex": {
            "axis_mm": [[0, -2], [0, 2]], "duty": "static", "cycles": 1,
            "angle_deg": 90, "inner_radius_mm": 3, "thickness_mm": .12, "neutral_mm": .06,
            "copper_depth_mm": {"1": [.025, .043], "2": [.077, .095]},
            "margin_mm": .3, "travel_each_way_mm": 0, "crossings": ["OUT"],
            "stiffeners": [], "openings": [],
        },
    }


def run_screen(doc, suffix=".json"):
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / ("sample" + suffix)
        path.write_text(json.dumps(doc) if isinstance(doc, dict) else doc, encoding="utf-8")
        return subprocess.run([sys.executable, "-X", "utf8", "-B", str(TOOL), str(path)],
                              capture_output=True, encoding="utf-8")


class FlexGeometry(unittest.TestCase):
    def test_neutral_arc_and_copper_surfaces(self):
        result = run_screen(sample())
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(result.stdout)
        self.assertAlmostEqual(report["arc_mm"], math.pi * 3.06 / 2, places=6)
        self.assertAlmostEqual(report["half_band_mm"], math.pi * 3.06 / 4 + .3, places=6)
        for face, depths in sample()["flex"]["copper_depth_mm"].items():
            for strain, depth in zip(report["strain_pct"][face], depths):
                self.assertAlmostEqual(strain, 100 * (depth - .06) / 3.06, places=6)

    def test_edges_and_travel_not_just_centers(self):
        doc = sample()
        doc["flex"].update(duty="dynamic", cycles=5000, travel_each_way_mm=1,
                           stiffeners=[[-5, -1, -3.7, 1]], openings=[[3.5, 0, 4, 1]])
        doc["vias"].append(dict(id="V0", net="OUT", x_mm=3.9, y_mm=0,
                                diameter_mm=.55, drill_mm=.3, span=[1, 2]))
        doc["terminals"].append(dict(ref="U1", pad="3", at_mm=[-4, 0], layer_id=1,
                                     net="OUT", shape="R", size_mm=[.8, .4]))
        result = run_screen(doc)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(set(json.loads(result.stdout)["hits"]),
                         {"V0", "U1.3", "stiffeners[0]", "openings[0]"})

    def test_rotate_reverse_axis_and_split_straight(self):
        doc = sample()
        doc["flex"]["axis_mm"] = [[2, -2], [-2, 2]]
        doc["lines"][0].update(start_mm=[-5, -5], end_mm=[0, 0])
        doc["lines"].append(dict(doc["lines"][0], id="T2", start_mm=[0, 0], end_mm=[5, 5]))
        self.assertEqual(run_screen(doc).returncode, 0)
        doc["lines"][1]["width_mm"] = .25
        self.assertEqual(run_screen(doc).returncode, 1)
        doc["lines"][1].update(width_mm=.2, start_mm=[.1, .1])
        self.assertEqual(run_screen(doc).returncode, 1)

    def test_missing_duplicate_return_oblique_or_unnamed_line(self):
        for case in ("return", "angle", "no-net", "extra", "parallel"):
            with self.subTest(case=case):
                doc = sample()
                if case == "return":
                    doc["flex"]["crossings"].append("OUT")
                elif case == "angle":
                    doc["lines"][0]["end_mm"][1] = .5
                elif case == "no-net":
                    doc["lines"][0]["net"] = ""
                elif case == "parallel":
                    doc["lines"].append(dict(doc["lines"][0], id="T3", start_mm=[0, 0], end_mm=[0, 1]))
                else:
                    doc["lines"].append(dict(doc["lines"][0], id="T2", start_mm=[-8, 1], end_mm=[8, 1]))
                result = run_screen(doc)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertTrue(json.loads(result.stdout)["hits"])

    def test_sidecar_unnamed_copper_cannot_disappear(self):
        doc = sample()
        doc["unnamed_copper"] = [dict(doc["lines"][0], id="T695", net="")]
        result = run_screen(doc)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["hits"], {"T695": "unnamed"})

    def test_reject_duplicate_ids(self):
        doc = sample()
        doc["lines"].append(deepcopy(doc["lines"][0]))
        result = run_screen(doc)
        self.assertEqual(result.returncode, 2)
        self.assertIn("duplicate", result.stderr)

    def test_reject_incomplete_or_nonphysical_inputs(self):
        for key, value in (("axis_mm", [[0, 0], [0, 0]]), ("angle_deg", 0),
                           ("neutral_mm", .14), ("inner_radius_mm", -1), ("margin_mm", math.nan),
                           ("crossings", []), ("cycles", True), ("openings", [[3, 2, 3, 4]]),
                           ("copper_depth_mm", {"1": [0, .06], "2": [.05, .12]})):
            with self.subTest(key=key):
                doc = sample()
                doc["flex"][key] = value
                result = run_screen(doc)
                self.assertEqual(result.returncode, 2)
                self.assertNotIn("Traceback", result.stderr)

    def test_native_stiffeners_are_inventory_only(self):
        def row(kind, ticket, body):
            header = dict(type=kind, ticket=ticket, id=kind)
            return json.dumps(header) + "||" + json.dumps(body) + "|\n"

        fill = dict(material="Polyimide", thickness=.2, layerId=59,
                    path=[["R", 0, 0, 120, 45, 0, 0], ["R", 400, 0, 120, 45, 0, 0]])
        text = (row("DOCHEAD", 0, dict(docType="PCB", uuid="PCB", client="a"))
                + row("FPC_FILL", 2, fill) + row("FPC_FILL", 1, dict(fill, thickness=.1))
                + row("CREASE", 1, dict(angle=90)) + row("LINE", 2, dict(netName="")))
        result = run_screen(text, ".epcb2")
        self.assertEqual(result.returncode, 1, result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["stiffeners"][0]["thickness_raw"], .2)
        self.assertEqual(report["stiffeners"][0]["subpaths"], 2)
        self.assertEqual(report["unnamed_lines"], ["LINE"])
        self.assertEqual(report["mode"], "inventory_only")
        deleted = run_screen(text + row("FPC_FILL", 3, None), ".epcb2")
        self.assertEqual(json.loads(deleted.stdout)["stiffeners"], [])


class FlexEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.coupon = json.loads((DATA / "flex-bend.json").read_bytes())
        cls.trials = cls.coupon["trials"]

    def test_pdf_sections_and_pin_assignments(self):
        for name, count, matches in [("01528", 6, 4), ("060034", 7, 8)]:
            path = DATA / f"tida-{name}-flex.json"
            doc = json.loads(path.read_bytes())
            self.assertEqual(audit_pins(path)["summary"], dict(matched=matches, mismatch=0, unresolved=0))
            lines = doc["lines"] + doc["unnamed_copper"]
            through = {t["id"]: t for t in lines if min(t["start_mm"][0], t["end_mm"][0]) < 100
                       < max(t["start_mm"][0], t["end_mm"][0])}
            self.assertEqual(len(through), count)
            self.assertEqual(set(through), {row["id"] for row in doc["cross_section"]})
            for row in doc["cross_section"]:
                line = through[row["id"]]
                scale = row["pdf_length_pt"] / math.dist(line["start_mm"], line["end_mm"])
                self.assertAlmostEqual(scale, 2.83, delta=.002)
                # PDF stroke weights and path coordinates have distinct rounding.
                # Check agreement within 0.001 pt at plot scale, using CAD for copper dimensions.
                self.assertAlmostEqual(row["pdf_width_pt"], line["width_mm"] * scale, delta=.001)

    def test_unassigned_path_is_one_chain_from_u1_to_finger(self):
        doc = json.loads((DATA / "tida-01528-flex.json").read_bytes())
        out = next(p for p in doc["terminals"] if p["ref"] == "U1" and p["pad"] == "3")
        self.assertFalse(out["net"])
        remaining = doc["unnamed_copper"][:]
        self.assertEqual(len(remaining), 12)
        here = out["at_mm"]
        total = 0
        while remaining:
            choices = [t for t in remaining if here in (t["start_mm"], t["end_mm"])]
            self.assertEqual(len(choices), 1)
            line = choices[0]
            remaining.remove(line)
            self.assertFalse(line["net"])
            a, b = line["start_mm"], line["end_mm"]
            total += math.dist(a, b)
            here = a if here == b else b
        self.assertAlmostEqual(total, doc["out_path"]["length_mm"], places=6)
        fingers = []
        for land in doc["fingers"]:
            x, y, x2, y2 = land["bounds_mm"]
            if x < here[0] < x2 and y < here[1] < y2:
                fingers.append(land["id"])
        self.assertEqual(fingers, ["F11"])

    def test_stiffener_margin_uses_annulus(self):
        doc = json.loads((DATA / "pca64110-flex.json").read_bytes())
        via = doc["vias"][0]
        _, y, bore = doc["plated_drills_mm"][0]
        self.assertAlmostEqual(bore, via["drill_mm"])
        gap = y - via["diameter_mm"] / 2 - doc["stiffener"]["gm4_end_y_mm"]
        self.assertAlmostEqual(gap, doc["neck_via_ring_to_gm4_mm"])
        self.assertEqual(len(doc["cuts"]["2"]["GTL"]), 2)
        self.assertEqual(len(doc["cuts"]["2"]["GTS"]), 5)

    def test_replay_corners_and_swept_band(self):
        for version in "ABJ":
            trial = self.trials[version]
            doc = dict(self.coupon, **trial.get("failure_geometry", {}))
            route = audit(snapshot(json.dumps(doc)), yaml.safe_load(RULES.read_bytes()), True)
            self.assertEqual(route["summary"], trial["geometry"])
            result = run_screen(doc)
            self.assertEqual(result.returncode, 0 if version == "J" else 1)
            self.assertEqual(json.loads(result.stdout)["hits"], trial["screen"]["hits"])
        for case in self.coupon["sensitivity"]:
            doc = deepcopy(self.coupon)
            for key in ("neutral_mm", "inner_radius_mm", "travel_each_way_mm", "cycles"):
                doc["flex"][key] = case[key]
            if case["travel_each_way_mm"]:
                doc["flex"]["duty"] = "dynamic"
            report = json.loads(run_screen(doc).stdout)
            self.assertEqual(report["hits"], case["hits"])
            self.assertEqual(report["strain_pct"], case["strain_pct"])
            self.assertAlmostEqual(report["edge_margin_mm"]["stiffeners[0]"], case["min_stiffener_margin_mm"])

    def test_mesh_phase_and_projected_margin(self):
        for version, project in self.coupon["projects"].items():
            path = DATA / "flex-bend" / project["filename"]
            self.assertEqual(sha256(path.read_text(encoding="utf-8").encode()).hexdigest(), project["sha256_lf"])
            trial = self.trials[version]
            self.assertEqual(trial["refill"], trial["reopen"])
            self.assertEqual(trial["reopen"], dict(checks={}, unconnected=0))
            for key, row in trial["reference"].items():
                total = sum(b - a for a, b in row["absent_x_mm"])
                self.assertAlmostEqual(total, row["total_absent_mm"], delta=.000002)
                if version in "DE":
                    y = -.254 if key == "OUT" else .254
                    covered = any(a < y < b for a, b in trial["ground_intervals_y_at_x14_mm"])
                    self.assertEqual(covered, version == "E" and key == "OUT")
                    self.assertEqual(covered, total == 0)
        for version in "GHIJ":
            trial = self.trials[version]
            g = trial["projected_clearance_mm"]
            margin = g["center_mm"] - .6 * (.254 + trial["back_width_mm"]) - .05
            self.assertAlmostEqual(margin, g["shift_050_width_120"])
            self.assertEqual(margin > 0, version == "J")
