"""Measure dual-load sections from coordinates, independently of saved length reports."""
from collections import Counter
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import yaml

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from audit_ddr_taps import screen
from audit_pins import audit_pins
from audit_routes import RULES, audit
from route_input import snapshot

DATA = SKILL.parents[1] / "research/notes/measurements"
TOOL = SKILL / "scripts/audit_ddr_taps.py"
GP = DATA / "gp-evm-ddr-routes.json"


def run_tool(path, *loads):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", str(TOOL), str(path),
                           "--loads", *loads], capture_output=True, encoding="utf-8")


class TapExtraction(unittest.TestCase):
    def test_current_copper_determines_order_and_limits(self):
        report = run_tool(GP, "U33", "U34")
        self.assertEqual(report.returncode, 1, report.stderr)
        result = json.loads(report.stdout)
        self.assertEqual(result["a3"]["skew_limit_mil"], 125)
        self.assertEqual(len(result["a3"]["over_length"]), 24)
        self.assertFalse(result["a3"]["over_skew"])
        self.assertAlmostEqual(result["a3"]["spread_mil"], 113.536, places=3)
        self.assertEqual(len(result["nets"]), 27)
        for path in json.loads(GP.read_bytes())["paths"]:
            if path["net_class"] not in ("CK", "ADDR_CTRL"):
                continue
            net = result["nets"][path["net"]]
            self.assertEqual(net["order"], ["U34", "U33"])
            self.assertEqual(net["sections_mm"], path["sections_mm"])
            for pad, route in path["destinations"].items():
                self.assertEqual(net["to_pad_mm"][pad], route["length_mm"])
        self.assertEqual(result["nets"]["DDR_CKE"]["tail_pad"], "R598.2")

    def test_invalid_inputs_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "changed.json"
            for change in ("face", "broken", "duplicate", "hole", "truncated", "one_clock", "missing_path"):
                with self.subTest(change=change):
                    doc = json.loads(GP.read_bytes())
                    if change == "face":
                        doc["metadata"]["topology"] = "two_mirrored_x8"
                    elif change == "broken":
                        doc["lines"].pop(0)
                    elif change == "duplicate":
                        doc["lines"].append(dict(doc["lines"][0], id="overlap"))
                    elif change == "hole":
                        doc["vias"][0]["span"] = [1, 2]
                    elif change == "one_clock":
                        next(p for p in doc["paths"] if p["net"] == "DDR_CLKN")["net_class"] = "other"
                    elif change == "missing_path":
                        doc["paths"] = [p for p in doc["paths"] if p["net"] != "DDR_A8"]
                    else:
                        doc["paths"] = []
                    path.write_text(json.dumps(doc), encoding="utf8")
                    report = run_tool(path, "U33", "U34")
                    self.assertEqual(report.returncode, 2)
                    self.assertIn("Cannot audit", report.stderr)
                    self.assertEqual(report.stdout, "")


class MirroredClockWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = DATA / "ddr-mirror.json"
        cls.doc = json.loads(cls.path.read_bytes())
        cls.parent = json.loads(GP.read_bytes())
        cls.trials = cls.doc["trials"]

    def replay(self, key):
        changes = self.trials[key]
        return {**self.doc, **{field: changes[field] for field in ("lines", "vias") if field in changes}}

    def test_ball_functions_and_physical_flip(self):
        geometry = GP.read_text(encoding="utf8").encode()
        self.assertEqual(sha256(geometry).hexdigest(), self.doc["metadata"]["parent_sha256"])
        self.assertEqual(audit_pins(self.path)["summary"], dict(matched=5, mismatch=0, unresolved=0))
        pads = {(p["ref"], p["pad"]): p for p in self.doc["terminals"]}
        ib = self.doc["parent_check"]["ibis_ball_functions"]
        self.assertEqual(len(ib), 50)
        for p in self.parent["terminals"]:
            if p["ref"] == "U2":
                self.assertEqual(ib[p["pad"]], p["net"].replace("CLK", "CK"))
            if p["ref"] in ("U33", "U34"):
                self.assertEqual(pads[p["ref"], p["pad"]]["parent_net"], p["net"])
        offsets = []
        for (ref, ball), pad in pads.items():
            if ref != "U34":
                continue
            other = pads["U33", ball]
            x, y = pad["at_mm"]
            self.assertEqual(other["at_mm"], [-x, y])
            self.assertEqual((pad["layer_id"], other["layer_id"]), (1, 6))
            if pad["parent_net"].startswith("DDR_") and other["parent_net"] == pad["parent_net"]:
                offsets.append(2 * abs(x))
        self.assertEqual(Counter(offsets), {3.2: 16, 4.8: 10, 6.4: 2})

    def test_eleven_windows_rebuild_taps_despite_equal_clock_totals(self):
        rules = yaml.safe_load(RULES.read_bytes())
        self.assertEqual(list(self.trials), list("ABCDEFGHIJK"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "window.json"
            for key, trial in self.trials.items():
                doc = self.replay(key)
                path.write_text(json.dumps(doc), encoding="utf8")
                result = screen(path, ["U34", "U33"])
                self.assertEqual(result["a3"], trial["a3"])
                self.assertEqual(result["a3"]["skew_limit_mil"], 25)
                self.assertEqual(result["a3"]["over_skew"], key == "B")
                ck, ckn = [result["nets"][net] for net in ("DDR_CLK", "DDR_CLKN")]
                self.assertEqual(ck["to_pad_mm"]["J2.1"], ckn["to_pad_mm"]["J2.2"])
                self.assertAlmostEqual(ck["to_pad_mm"]["U34.F7"] - ckn["to_pad_mm"]["U34.G7"],
                                       .8 if key == "B" else 0)
                self.assertEqual(ck["order"], ["U33", "U34"])
                self.assertEqual(ck["taps"]["U33"][0], 1 if key == "A" else 6)
                report = audit(snapshot(path.read_text(encoding="utf8")), rules, snapshot=True)
                self.assertEqual(report["summary"], trial["summary"])
                self.assertEqual(trial["refill"], trial["reopen"])
                self.assertEqual(bool(trial["reopen"]["violations"]), key in "DEFH")

    def test_etch_window_and_gerber_ground_intervals(self):
        for key in "IJK":
            trial = self.trials[key]
            self.assertEqual(self.replay(key)["vias"], self.doc["vias"])
            self.assertEqual(self.replay(key)["lines"], self.doc["lines"])
            self.assertFalse(trial["reopen"]["violations"])
            rows = trial["gerber"]["ground_webs"]
            self.assertEqual(len({(r["layer"], r["x"], r["y_start"]) for r in rows}), 12)
            holes = {(h["x_mm"], h["y_mm"]): h for h in self.doc["vias"]}
            for r in rows:
                x, y = r["x"], r["y_start"]
                one, two = [holes[x, round(y + dy, 2)] for dy in (0, .8)]
                space = .8 - (one["diameter_mm"] + two["diameter_mm"]) / 2
                predicted = space - 2 * trial["ground_clearance_mm"]
                ends = r["ground_interval_mm"]
                self.assertEqual(bool(ends), predicted >= trial["min_fill_width_mm"])
                if ends:
                    self.assertAlmostEqual(math.dist(*ends), .1218)
                    self.assertAlmostEqual(r["width_mm"], math.dist(*ends))
                else:
                    self.assertEqual(r["width_mm"], 0)

    def test_archive_matches_geometry_and_cross_section_dimensions(self):
        board = (DATA / "ddr-mirror/clock-window.kicad_pcb").read_text(encoding="utf8")
        self.assertEqual(sha256(board.encode()).hexdigest(), self.doc["metadata"]["kicad_hash_lf"])
        layers = self.doc["metadata"]["copper_and_dielectric_mm"]
        self.assertAlmostEqual(sum(layers) - (layers[0] + layers[-1]) / 2, 1.5034)
        for row in self.doc["sections"]:
            c, air = row["c_pf_per_m"], row["air_pf_per_m"]
            z = 1e12 / (299792458 * math.sqrt(c * air))
            self.assertAlmostEqual(z * (2 if row["pitch_mm"] else 1), row["z_ohm"], delta=.00006)
            self.assertAlmostEqual(1e9 * math.sqrt(c / air) / 299792458, row["ps_per_mm"], delta=.000001)

    def test_moving_ground_stitch_changes_both_ball_and_trace_gaps(self):
        for key, gap in [("F", .0063), ("G", .1064), ("H", .0964), ("K", .115)]:
            doc = self.replay(key)
            measured = self.trials[key]["gerber"]
            a, b = measured["closest"]
            vias = {h["id"]: h for h in doc["vias"]}
            tracks = {t["id"]: t for t in doc["lines"]}
            if a in vias:
                pad, = [p for p in doc["terminals"] if p["ref"] + "." + p["pad"] == b]
                via = vias[a]
                distance = math.dist((via["x_mm"], via["y_mm"]), pad["at_mm"])
                width = pad["size_mm"][0]
            else:
                via, trace = vias[b], tracks[a]
                start, end = trace["start_mm"], trace["end_mm"]
                self.assertEqual(start[1], end[1])
                self.assertLessEqual(start[0], via["x_mm"])
                self.assertLessEqual(via["x_mm"], end[0])
                distance = abs(via["y_mm"] - start[1])
                width = trace["width_mm"]
            self.assertAlmostEqual(distance - (width + via["diameter_mm"]) / 2, gap)
            self.assertAlmostEqual(measured["min_gap_mm"], gap)
