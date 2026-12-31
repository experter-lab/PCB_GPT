"""Replay the TIA reference-plane decision and the two source boards."""
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

import yaml

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from audit_pins import audit_pins
from audit_routes import RULES, audit
from route_input import snapshot

DATA = SKILL.parents[1] / "research/notes/measurements"
CONFIG = yaml.safe_load(RULES.read_bytes())
SINGLE = DATA / "tipd176-tia.json"
DIFFERENTIAL = DATA / "tida-01350-tia.json"


def path_length(segment):
    return math.dist(segment["start_mm"], segment["end_mm"])


def stroke_clearance(segment, circle):
    x, y, radius = circle
    a, b = segment["start_mm"], segment["end_mm"]
    dx, dy = b[0] - a[0], b[1] - a[1]
    fraction = ((x - a[0]) * dx + (y - a[1]) * dy) / (dx * dx + dy * dy)
    fraction = max(0, min(1, fraction))
    distance = math.hypot(x - a[0] - dx * fraction, y - a[1] - dy * fraction)
    return distance - radius - segment["width_mm"] / 2


def replay(board, name):
    changes = board["route_changes"].get(name, {})
    tracks = {t["id"]: t for t in board["lines"] if t["id"] not in changes.get("removed", [])}
    tracks.update({t["id"]: t for t in changes.get("edited", [])})
    positions = next(row for row in board["trials"] if row["name"] == name)["feedback"]
    pads = []
    for p in board["terminals"]:
        if p["ref"] in positions:
            p = dict(p, at_mm=[positions[p["ref"]]["x_mm"], p["at_mm"][1]])
        pads.append(p)
    return dict(board, lines=list(tracks.values()), vias=changes.get("vias", board["vias"]),
                terminals=pads)


class TiaEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.single = json.loads(SINGLE.read_bytes())
        cls.trials = {t["name"]: t for t in cls.single["trials"]}
        cls.fda = json.loads(DIFFERENTIAL.read_bytes())

    def test_plane_policy_depends_on_device_and_segment(self):
        rules = {rule["id"]: rule for rule in CONFIG["rules"]}
        self.assertIn("ANA-TIA-001", rules)
        rule = rules["ANA-TIA-001"]
        self.assertEqual(rule["status"], "conditional")
        examples = rule["parameters"]["reference_examples"]
        self.assertEqual(examples["TIPD176"]["summing_node"], "local_pour_cutout")
        self.assertEqual(examples["TIPD176"]["after_R4"], "continuous_reference")
        self.assertEqual(examples["LMH5401"]["under_device_and_io"], "retain_ground_plane")

    def test_pin_groups_and_reversed_photodiode(self):
        for path, count in [(SINGLE, 7), (DIFFERENTIAL, 22)]:
            self.assertEqual(audit_pins(path)["summary"], dict(matched=count, mismatch=0, unresolved=0))
        pin_map = self.single["metadata"]["device_polarity"]
        self.assertEqual(pin_map["TI_rev1"]["cathode"], "PD1.1")
        self.assertEqual(pin_map["SFH213_v1.4_land_pattern"]["anode"], "1")
        # Simulate applying the other library numbering without updating the expected K/A mapping.
        board = replay(self.single, "H")
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "copy.json"
            path.write_text(json.dumps(board), encoding="utf-8")
            self.assertEqual(audit_pins(path)["summary"]["matched"], 7)
            swapped = [dict(p, pad={"1": "2", "2": "1"}[p["pad"]]) if p["ref"] == "PD1" else p
                       for p in board["terminals"]]
            path.write_text(json.dumps(dict(board, terminals=swapped)), encoding="utf-8")
            bad = {r["id"] for r in audit_pins(path)["results"] if r["status"] == "mismatch"}
            self.assertEqual(bad, {"sum", "return", "separate-domains"})
            # Reassign the expected pins by *function* using the drawing from the new library.
            target = pin_map["SFH213_v1.4_land_pattern"]
            names = {source: "PD1." + target[role] for role, source in pin_map["TI_rev1"].items()}
            checks = [dict(group, pins=[names.get(pin, pin) for pin in group["pins"]])
                      for group in board["pin_checks"]]
            path.write_text(json.dumps(dict(board, terminals=swapped, pin_checks=checks)), encoding="utf-8")
            self.assertEqual(audit_pins(path)["summary"], dict(matched=7, mismatch=0, unresolved=0))

    def test_detector_land_change_can_outweigh_trace_savings(self):
        board = replay(self.single, "H")
        drawing = board["metadata"]["device_polarity"]["SFH213_v1.4_land_pattern"]
        result = board["land_sensitivity_H"]
        pads = {p["pad"]: p for p in board["terminals"] if p["ref"] == "PD1"}
        pitch = math.dist(pads["1"]["at_mm"], pads["2"]["at_mm"])
        self.assertAlmostEqual(pitch - drawing["land_mm"], result["pad_gap_mm"])
        track, = [t for t in board["lines"] if t["net"] == pads["1"]["net"]]
        self.assertEqual(track["start_mm"][0], pads["1"]["at_mm"][0])
        self.assertEqual(track["start_mm"][1], track["end_mm"][1])
        offset = pads["1"]["at_mm"][1] - track["start_mm"][1]
        half = track["width_mm"] / 2

        def exposed_disk(radius):
            # Subtract only the horizontal strip already covered by the right-going trace.
            def primitive(y):
                return (y * math.sqrt(radius**2 - y**2) + radius**2 * math.asin(y / radius)) / 2

            return math.pi * radius**2 - (primitive(offset + half) - primitive(offset - half))

        extra = exposed_disk(drawing["land_mm"] / 2) - exposed_disk(pads["1"]["size_mm"][0] / 2)
        gross = self.trials["H"]["sum_mm2"] + extra
        net = gross - math.pi * (drawing["hole_mm"] / 2)**2
        self.assertAlmostEqual(gross, result["sum_mm2"], delta=.0003)
        self.assertAlmostEqual(net, result["sum_after_hole_mm2"], delta=.0003)
        self.assertGreater(net, self.trials["control"]["sum_net_mm2_after_drill"])
        footprint = next(r for r in CONFIG["rules"] if r["id"] == "SCH-FOOTPRINT-001")
        self.assertIn("affected_copper_and_clearances", footprint["parameters"]["on_library_change"])

    def test_drill_registration_and_return_connections(self):
        holes = self.single["drill_registration"]
        self.assertEqual(sorted(h["nc_index"] for h in holes), list(range(38)))
        origin = self.single["metadata"]["gerber_origin_mm"]
        for h in holes:
            x, y, drill = h["nc_xy_d_mm"]
            self.assertLess(math.dist(h["xy_mm"], [x + origin[0], y + origin[1]]), .0002)
            self.assertAlmostEqual(h["diameter_mm"], drill, delta=.0002)
        lands = self.single["ground_islands"]
        self.assertNotEqual(lands["U1.2"]["1"], lands["C3.1"]["1"])
        free = self.single["ground_free_pads"]
        self.assertEqual(len(free), 26)
        for low, high, ref in [(0, 10, "U1.2"), (11, 21, "C3.1")]:
            bank = [h for h in free if low <= int(h["number"]) <= high]
            self.assertEqual(len(bank), 11)
            for h in bank:
                self.assertEqual(h["top"], lands[ref]["1"])
                self.assertEqual(h["bottom"], lands["J4.4"]["2"])

    def test_refill_and_plane_boundaries(self):
        conv = self.single["conversion"]
        stages = conv["stages"]
        self.assertEqual([stages[k]["unconnected"] for k in ("saved", "refill", "topOnly", "mapped")],
                         [0, 1, 0, 0])
        self.assertFalse(conv["raw_refill"]["u1_ground_connection"])
        self.assertGreater(conv["raw_refill"]["u1_ground_gap_mm"], .31)
        self.assertEqual(stages["mapped"]["types"]["starved_thermal"], 1)
        self.assertTrue(conv["mapped"]["u1_ground_connection"])
        self.assertNotIn("starved_thermal", self.trials["control"]["drc"]["types"])
        lo, hi = self.single["gerber"]["u1_ground_exit_x30p02_mm"][0]
        self.assertAlmostEqual(hi - lo, .508)
        line = next(t for t in self.single["lines"] if t["id"] == "T657")
        for name, trial in self.trials.items():
            gaps = trial["post_R4_missing_mm"]
            if name == "C":
                start, end = gaps[0]
                self.assertAlmostEqual(start, line["start_mm"][0], places=6)
                self.assertAlmostEqual(end, 37.1)
                self.assertAlmostEqual((end - start) * line["width_mm"],
                                       trial["post_R4_missing_mm2"], places=5)
                self.assertEqual(trial["drc"]["added"], ["starved_thermal"])
            else:
                self.assertEqual(gaps, [])
                self.assertEqual(trial["post_R4_missing_mm2"], 0)
                self.assertEqual(trial["drc"]["added"], [])
            self.assertEqual(trial["drc"]["unconnected"], 0)
        for name, area in [("control", 0), ("A", 4.236084), ("B", .979197), ("C", 0)]:
            self.assertAlmostEqual(self.trials[name]["sum_over_bottom_gnd_mm2"], area)

    def test_trial_geometry_and_off_land_vias(self):
        self.assertEqual(list(self.trials), ["control", *"ABCDEFGH"])
        for name, trial in self.trials.items():
            with self.subTest(name=name):
                doc = replay(self.single, name)
                # Only surface lands participate in the via-in-pad check.
                doc["terminals"] = [p for p in doc["terminals"] if p["layer_id"] != "thru"]
                doc["metadata"] = dict(doc["metadata"], terminal_geometry="axis_aligned_mm")
                report = audit(snapshot(json.dumps(doc)), CONFIG, True)
                summary = report["summary"]
                self.assertEqual({k: summary[k] for k in trial["audit"]}, trial["audit"])
                self.assertAlmostEqual(summary["length_mm"], trial["readback_length_mm"], delta=.00001)
                self.assertEqual(summary["acute"] + summary["off_axis"], 0)
                self.assertEqual(summary["right"], 0 if name in "EFGH" else 1)
                self.assertEqual(summary["short_jog"], summary["right"])
                pairs = report["surface_review"]["drill_pad_pairs"]
                self.assertEqual({p["pad"] for p in pairs},
                                 set() if name in "FGH" else {"C3.2", "R2.1"})
                for mask in trial["smd_via_mask"].values():
                    self.assertEqual(mask["same_opening"], name not in "FGH")
                    self.assertTrue(mask["via_open"])
                tracks = {t["id"]: t for t in doc["lines"]}
                for leg in trial["feedback"].values():
                    x = leg["x_mm"]
                    ret = tracks["T660"]["end_mm"][0] - x
                    ret += sum(path_length(tracks[k]) for k in ("T661", "T662"))
                    self.assertAlmostEqual(ret, leg["return_to_U1_1_mm"], places=5)
                    dist = tracks["T664"]["end_mm"][0] - x
                    dist += sum(path_length(tracks[k]) for k in ("T665", "T666", "T667") if k in tracks)
                    self.assertAlmostEqual(dist, leg["input_to_U1_4_mm"], places=5)

    def test_offset_route_hits_all_four_lands_with_full_width(self):
        margins = {}
        for name in ("G", "H"):
            doc = replay(self.single, name)
            route = [t for t in doc["lines"] if t["net"] == "NetC1_2"]
            self.assertEqual(len(route), 1)
            line = route[0]
            self.assertEqual(line["start_mm"][1], line["end_mm"][1])
            lands = [p for p in doc["terminals"] if p["net"] == line["net"]]
            self.assertEqual(len(lands), 4)
            for pad in lands:
                x, y = pad["at_mm"]
                self.assertLessEqual(line["start_mm"][0], x)
                self.assertGreaterEqual(line["end_mm"][0], x)
                margin = pad["size_mm"][1] / 2 - abs(y - line["start_mm"][1]) - line["width_mm"] / 2
                self.assertGreater(margin, 0)
                if pad["ref"] == "U1":
                    margins[name] = margin
        self.assertAlmostEqual(margins["G"], .0141, places=5)
        self.assertAlmostEqual(margins["H"], .0776, places=5)
        self.assertLess(self.trials["H"]["sum_mm2"], self.trials["G"]["sum_mm2"])
        self.assertGreater(self.trials["H"]["feedback"]["R1"]["input_to_U1_4_mm"],
                           self.trials["control"]["feedback"]["R1"]["input_to_U1_4_mm"])

    def test_noise_gain_and_half_power_with_finite_gbw(self):
        model = self.single["model"]
        layer = self.single["metadata"]["source_layer1_dielectric"]
        for name, row in model["main"].items():
            area = self.trials[name]["sum_over_bottom_gnd_mm2"]
            delta = .0088541878128 * layer["dk"] * area / (layer["height_mil"] * .0254)
            self.assertAlmostEqual(row["cin_pf"], model["source_pf"] + model["cm_pf"] + model["dm_pf"] + delta)
        for row in [*model["main"].values(), *model["tolerance"], *model["input_sweep"]]:
            rf = model["rf_ohm"]
            ci, cf = row["cin_pf"] * 1e-12, row["cf_pf"] * 1e-12
            s = 2j * math.pi * 1e6
            zf = rf / (1 + s * rf * cf)
            self.assertAlmostEqual(abs(1 + s * ci * zf), row["ng_mhz1"])
            self.assertAlmostEqual(1 + ci / cf, row["ng_infinite"])
            self.assertAlmostEqual((ci + cf) / (2 * math.pi * rf * cf ** 2 * 1e6), row["gbw_screen_mhz"])
            s *= row["single_pole_3db_mhz"]
            gain = 2 * math.pi * 1e6 * model["gbw_mhz"] / s
            zf = rf / (1 + s * rf * cf)
            zt = -gain * zf / (1 + gain + s * ci * zf)
            self.assertAlmostEqual(abs(zt / rf) ** 2, .5)

    def test_fda_optionals_and_projected_sma_strokes(self):
        fda = self.fda
        self.assertEqual(len(fda["terminals"]), 156)
        self.assertEqual(len({p["net"] for p in fda["terminals"]}), 21)
        self.assertEqual(fda["inner_plane_symbol_counts"], [47, 139, 139, 47])
        self.assertTrue({"C11", "C14", "R7", "R8", "C36", "C37"} <= set(fda["assembly"]["dnp"]))
        strokes = {t["id"]: t for t in fda["plot_strokes"]}
        for region in fda["regions"].values():
            length = sum(path_length(strokes[k]) for k in region["ids"])
            self.assertAlmostEqual(length, region["stroke_sum_mm"], places=5)
        for key in ["upper_sma", "lower_sma"]:
            region = fda["regions"][key]
            first, last = [strokes[k] for k in region["ids"]]
            # The lower diagonal is drawn from the bend towards the resistor.
            self.assertIn(last["start_mm"], (first["start_mm"], first["end_mm"]))
            self.assertAlmostEqual(region["stroke_sum_mm"], 10.5451, places=4)
            self.assertAlmostEqual(last["width_mm"], .0254 * fda["metadata"]["signal_width_mil"], delta=.001)
            self.assertEqual(region["plane_symbol_overlap_mm2"], 0)
            gap = min(stroke_clearance(line, circle) for line in (first, last)
                      for circle in fda["ground_clearance_symbols_x_y_radius_mm"])
            self.assertAlmostEqual(gap, region["nearest_plane_symbol_gap_mm"], delta=.0001)
