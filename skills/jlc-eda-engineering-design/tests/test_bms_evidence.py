"""Replay a shunt bypass, signed current paths, and the TIDA-010208 filter moves."""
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

DATA = SKILL.parents[1] / "research/notes/measurements"
FILE = DATA / "tida-010208-shunt.json"
CONFIG = yaml.safe_load(RULES.read_bytes())


def length(line):
    return math.dist(line["start_mm"], line["end_mm"])


class BmsEvidence(unittest.TestCase):
    def setUp(self):
        self.assertTrue(FILE.is_file(), "missing measured TIDA-010208 pad and trace snapshot")
        self.doc = json.loads(FILE.read_bytes())

    def test_pin_groups_and_the_two_unassigned_pins(self):
        report = audit_pins(FILE)
        self.assertEqual(report["summary"], dict(matched=27, mismatch=0, unresolved=0))
        pins = {p["ref"] + "." + p["pad"]: p["net"] for p in self.doc["terminals"]}
        self.assertEqual({k for k, v in pins.items() if not v}, {"U1.19", "U1.40"})
        for i, resistor, sr, pin in [(1, "R96", "SRP", "18"), (2, "R95", "SRN", "20")]:
            net = pins[f"R112.{i}"]
            self.assertEqual(net, pins[f"R113.{i}"])
            self.assertEqual(net, pins[resistor + ".1"])
            self.assertEqual(sr, pins[resistor + ".2"])
            self.assertEqual(sr, pins["U1." + pin])
            self.assertNotEqual(net, pins["U1.17"])

    def test_pickoff_enters_between_both_lands_with_finite_line_width(self):
        lines = {t["id"]: t for t in self.doc["lines"]}
        for pin, key, end in [("1", "T7710", "start_mm"), ("2", "T7707", "end_mm")]:
            t = lines[key]
            x, y = t[end]
            lands = [p for p in self.doc["terminals"]
                     if p["ref"] in ("R112", "R113") and p["pad"] == pin]
            self.assertEqual(len(lands), 2)
            self.assertAlmostEqual(y, sum(p["at_mm"][1] for p in lands) / 2, places=5)
            for pad in lands:
                self.assertEqual(t["net"], pad["net"])
                self.assertLess(abs(x - pad["at_mm"][0]), pad["size_mm"][0] / 2)
                gap = abs(y - pad["at_mm"][1]) - pad["size_mm"][1] / 2
                self.assertTrue(0 < gap < t["width_mm"] / 2)

    def test_top_copper_vectors_and_separate_power_vias(self):
        fit = self.doc["top_vectors"]
        lines = {t["id"]: t for t in self.doc["lines"]}
        self.assertCountEqual(lines.keys(), [p["id"] for p in fit["segments"]])
        self.assertEqual({t["layer_id"] for t in lines.values()}, {1})
        for row in fit["segments"]:
            t = lines[row["id"]]
            for key, xy in zip(("start_mm", "end_mm"), row["ends_pt"]):
                x, y = t[key]
                expected = [a * x + b * y + c for a, b, c in fit["xy_to_pt"]]
                self.assertLess(math.dist(expected, xy), .001)
        for net in ("BAT-", "PACK-"):
            subset = [v for v in self.doc["vias"] if v["net"] == net]
            self.assertEqual(len(subset), 44)
            self.assertTrue(all(v["span"] == [1, 2] for v in subset))
        self.assertFalse(any(v["net"] in ("SRP", "SRN") for v in self.doc["vias"]))

    def test_filter_trials_replay_copper_contact_and_bend_counts(self):
        original = {t["id"]: t for t in self.doc["lines"]}
        base_length = sum(map(length, original.values()))
        pads = {p["ref"] + "." + p["pad"]: p for p in self.doc["terminals"]}
        self.assertEqual([r["name"] for r in self.doc["trials"]], ["base", "A", "B", "C", "D", "E"])
        for trial in self.doc["trials"]:
            name = trial["name"]
            lines = {k: v for k, v in original.items() if k not in trial["removed"]}
            lines.update({s["id"]: s for s in trial["edited"]})
            report = audit(snapshot(json.dumps(dict(self.doc, lines=list(lines.values())))), CONFIG, True)
            aligned = name in ("C", "D", "E")
            self.assertEqual(report["summary"]["short_jog"], 0 if aligned else 2)
            self.assertEqual(report["summary"]["right"] + report["summary"]["acute"], 0)
            self.assertAlmostEqual(sum(map(length, lines.values())), base_length, places=5)
            for pin, ids in self.doc["after_c33"].items():
                self.assertAlmostEqual(sum(length(lines[k]) for k in ids), trial["after_c33_mm"][pin])
            for ref, ids in self.doc["from_resistor"].items():
                path = [lines[i] for i in ids if i in lines]
                position = [a + b for a, b in zip(pads[ref + ".2"]["at_mm"], trial["moves_mm"][ref])]
                for t in path:
                    a, b = t["start_mm"], t["end_mm"]
                    if math.dist(position, b) < math.dist(position, a):
                        a, b = b, a
                    self.assertLess(math.dist(position, a), .00001)
                    position = b
                target = "U1.18" if ref == "R96" else "U1.20"
                self.assertAlmostEqual(math.dist(position, pads[target]["at_mm"]), 0)
            a, b = pads["C33.2"], pads["C19.2"]
            dx, dy = [abs(a["at_mm"][i] + trial["moves_mm"]["C33"][i] - b["at_mm"][i])
                      - (a["size_mm"][i] + b["size_mm"][i]) / 2 for i in (0, 1)]
            self.assertAlmostEqual(min(dx, 0) * min(dy, 0), trial["overlap_mm2"])
            self.assertEqual(max(dx, dy) < 0, name == "A")
            self.assertEqual(trial["refill"]["added_errors"], 2 if name == "A" else 0)
            self.assertEqual(trial["refill"]["unconnected"], ["NetD38_1"])
        self.assertEqual(self.doc["trials"][-1]["refill"]["added"], {})

    def test_signed_states_and_bypass(self):
        evm = json.loads((DATA / "bq76952evm.json").read_bytes())
        for state in evm["main_fets"]:
            q8, q9 = state["on"]
            # The two NMOS body diodes point from each outer node to the common drain.
            self.assertEqual(state["discharge"], ("channel" if q8 else "Q8-diode") if q9 else "blocked")
            self.assertEqual(state["charge"], ("channel" if q9 else "Q9-diode") if q8 else "blocked")
        self.assertEqual({tuple(s["on"]) for s in evm["main_fets"]},
                         {(True, True), (False, True), (True, False), (False, False)})
        current = evm["illustration_A"]
        shunt = evm["shunt_uohm"]
        self.assertEqual(shunt, 1 / sum(1 / r for r in self.doc["shunts_uohm"]))
        for row in evm["sensitivity"]:
            voltage = current * (shunt + row["shared_uohm"]) + row["offset_uV"]
            self.assertAlmostEqual((voltage / shunt - current) * 1000, row["error_mA"])
        bypass = evm["fixture_example"]
        fraction = bypass["external_uohm"] / (shunt + bypass["external_uohm"])
        self.assertAlmostEqual(current * fraction, bypass["indicated_A"])
        r = sum(evm["filter_ohm"])
        c = sum(evm["filter_pF"]) * 1e-12
        self.assertAlmostEqual(1 / (2 * math.pi * r * c), evm["ideal_pole_Hz"])
