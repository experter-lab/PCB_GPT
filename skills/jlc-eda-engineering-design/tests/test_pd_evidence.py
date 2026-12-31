"""Replay the TPS25750D port, copper islands and nine CC routing experiments."""
import json
import math
from pathlib import Path
import sys
import unittest

import yaml

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from audit_pins import audit_pins
from audit_routes import RULES, audit
from route_input import snapshot

FILE = SKILL.parents[1] / "research/notes/measurements/tida-050047-pd.json"
CONFIG = yaml.safe_load(RULES.read_bytes())


def point_gap(point, trace):
    """Signed distance to the edge of a round-ended trace."""
    a, b = trace["start_mm"], trace["end_mm"]
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = ((point[0] - a[0]) * dx + (point[1] - a[1]) * dy) / (dx * dx + dy * dy)
    t = min(1, max(0, t))
    return math.dist(point, (a[0] + t * dx, a[1] + t * dy)) - trace["width_mm"] / 2


class PdEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads(FILE.read_bytes())
        cls.pads = {p["ref"] + "." + p["pad"]: p for p in cls.doc["terminals"]}
        cls.vias = {v["id"]: v for v in cls.doc["vias"]}
        cls.trials = {row["name"]: row for row in cls.doc["trials"]}

    def traces(self, name):
        trial = self.trials[name]
        lines = {t["id"]: t for t in self.doc["lines"] if t["id"] not in trial["removed"]}
        lines.update({t["id"]: t for t in trial["edited"]})
        return lines

    def test_port_pins_and_assembly_boundaries(self):
        groups = self.doc["pin_checks"]
        self.assertEqual(audit_pins(FILE)["summary"], dict(matched=len(groups), mismatch=0, unresolved=0))
        for pad, cap, pin in [("A5", "C42", "28"), ("B5", "C41", "29")]:
            net = self.pads["J6." + pad]["net"]
            self.assertEqual(net, self.pads[cap + ".1"]["net"])
            self.assertEqual(net, self.pads["U4." + pin]["net"])
            self.assertEqual(self.pads[cap + ".2"]["net"], "GND")
        separate = ["J6.A5", "J6.B5", "L3.1", "L3.2", "U4.20-21-22", "U4.34-35",
                    "J1.1", "J2.2", "NT1.1", "NT1.2"]
        self.assertEqual(len({self.pads[k]["net"] for k in separate}), len(separate))
        self.assertEqual(self.pads["J3.9"]["net"], self.pads["U4.17"]["net"])
        self.assertNotEqual(self.pads["J7.1"]["net"], self.pads["J3.9"]["net"])

    def test_port_copper_paths_through_different_islands(self):
        islands = self.doc["copper_islands"]
        self.assertNotEqual(islands["U4.32-33"]["1"], islands["U4.23-24-25"]["1"])
        self.assertEqual(islands["U4.23-24-25"]["1"], islands["L3.2"]["1"])
        for k in ["J6.A4", "J6.A9", "J6.B4", "J6.B9", "U6.4", "U6.5", "U6.6"]:
            self.assertEqual(islands[k]["1"], islands["L3.1"]["1"])
        for net, a, b, bridge, sizes in [
                ("VBUS", "U4.32-33", "U4.23-24-25", "4", [3, 5]),
                ("PPHV", "U1.8", "U1.2", "3", [1, 1])]:
            vias = [islands[k] for k, v in self.vias.items() if v["net"] == net]
            self.assertEqual(len(vias), sum(sizes))
            self.assertEqual([sum(v["1"] == islands[k]["1"] for v in vias) for k in (a, b)], sizes)
            self.assertEqual(len({v[bridge] for v in vias}), 1)
            self.assertTrue(all(v[bridge] is not None for v in vias))
        for k in ["J6.A1", "J6.A12", "J6.B1", "J6.B12", "U6.7", "V24", "V25"]:
            self.assertEqual(islands[k]["1"], islands["J2.1"]["1"])
        self.assertEqual(islands["C41.2"]["1"], islands["V421"]["1"])
        self.assertEqual(islands["C42.2"]["1"], islands["V421"]["1"])
        self.assertEqual(islands["V421"]["2"], islands["V24"]["2"])

    def test_selected_sections_and_clamp_drills(self):
        origin = self.doc["metadata"]["gerber_origin_mm"]
        for via in self.vias.values():
            position = [a + b for a, b in zip(origin, via["nc_xy_mm"])]
            self.assertLess(math.dist(position, [via["x_mm"], via["y_mm"]]),
                            self.doc["drill_registration"]["tolerance_mm"])
        cuts = {s["id"]: s for s in self.doc["sections"]}
        widths = {name: [hi - lo for lo, hi in row["intervals_mm"]] for name, row in cuts.items()}
        self.assertEqual(len(widths["exit"]), 2)
        for width in widths["exit"]:
            self.assertAlmostEqual(width, .254, places=5)
        self.assertAlmostEqual(sum(widths["bulk"]), 3.200146)
        self.assertAlmostEqual(sum(widths["bridge"]), 1.4, places=3)
        ep = self.pads["U6.7"]
        for name in ["V24", "V25"]:
            via = self.vias[name]
            for axis, center, size in zip(["x_mm", "y_mm"], ep["at_mm"], ep["size_mm"]):
                self.assertLess(abs(via[axis] - center) + via["drill_mm"] / 2, size / 2)
            self.assertEqual(via["openings"], ["GTS", "GTP"])

    def test_all_trials_retain_both_cc_paths_and_capacitors(self):
        self.assertEqual(list(self.trials), ["base", *"ABCDEFGHI"])
        for name, row in self.trials.items():
            with self.subTest(trial=name):
                lines = self.traces(name)
                data = dict(self.doc, lines=list(lines.values()))
                report = audit(snapshot(json.dumps(data)), CONFIG, True)["summary"]
                self.assertEqual(report["right"], 2 if name == "base" else 0)
                self.assertEqual(report["short_jog"], 2 if name == "base" else 0)
                self.assertEqual(report["acute"] + report["off_axis"], 0)
                self.assertAlmostEqual(report["length_mm"], row["readback_mm"], delta=.00001)
                self.assertEqual(row["drc"]["unconnected"], {"TS": 1, "STAT": 1, "PPHV": 1, "NetC22_1": 1})
                for net, route in self.doc["cc_paths"].items():
                    path = [lines[k] for k in route["ids"] if k in lines]
                    self.assertCountEqual([t["id"] for t in path],
                                          [k for k, t in lines.items() if t["net"] == net])
                    previous = self.pads[route["port"]]["at_mm"]
                    level = 1
                    transitions = []
                    for i, trace in enumerate(path):
                        a, b = sorted([trace["start_mm"], trace["end_mm"]],
                                      key=lambda p: math.dist(previous, p))
                        self.assertLess(math.dist(previous, a), .03 if i == 0 else .00001)
                        if level != trace["layer_id"]:
                            transitions.extend(k for k, v in self.vias.items() if v["net"] == net
                                               and math.dist([v["x_mm"], v["y_mm"]], a) < .00001)
                            level = trace["layer_id"]
                        previous = b
                    self.assertLess(math.dist(previous, self.pads[route["chip"]]["at_mm"]), .005)
                    self.assertEqual(transitions, route["vias"])
                    self.assertEqual(level, 1)
                    # The exit can land off-center. Require the entire end disk in the land.
                    cap = self.pads[route["capacitor"]]
                    exit_line = lines[route["chip_side_exit"]]
                    self.assertEqual(exit_line["layer_id"], cap["layer_id"])
                    for coord, center, size in zip(exit_line["start_mm"], cap["at_mm"], cap["size_mm"]):
                        self.assertLess(abs(coord - center) + exit_line["width_mm"] / 2, size / 2)

    def test_clearance_tradeoff_survives_drc_count_improvement(self):
        for name, target in [("base", .1270), ("A", .0794), ("B", .0286), ("I", .1553)]:
            lines = self.traces(name)
            for key, ref, sign in [("T2743", "C42.2", 1), ("T2596", "C41.2", -1)]:
                land = self.pads[ref]
                x, y = land["at_mm"]
                w, h = land["size_mm"]
                gap = point_gap((x + w / 2, y + sign * h / 2), lines[key])
                self.assertAlmostEqual(gap, target, delta=.00006)
        via = self.vias["V490"]
        for name, clearance in [("B", .246), ("H", .258), ("I", .2968)]:
            traces = [t for t in self.traces(name).values() if t["net"] == "C_CC1" and t["layer_id"] == 3]
            gap = min(point_gap((via["x_mm"], via["y_mm"]), t) for t in traces)
            self.assertAlmostEqual(gap - via["drill_mm"] / 2, clearance, places=5)
        self.assertLess(self.trials["B"]["drc"]["error"], self.trials["base"]["drc"]["error"])
        self.assertEqual(self.trials["B"]["drc"]["new_pairs"]["solder_mask_bridge"], 2)
        self.assertEqual(self.trials["I"]["drc"]["new_pairs"], {})
