"""Recompute RF sections, motor-driver trials and sensor variants from measured coordinates."""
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
CONFIG = yaml.safe_load(RULES.read_bytes())


def length(row):
    return math.dist(row["start_mm"], row["end_mm"])


def distance(point, line):
    start, end = line["start_mm"], line["end_mm"]
    dx, dy = end[0] - start[0], end[1] - start[1]
    fraction = ((point[0] - start[0]) * dx + (point[1] - start[1]) * dy) / (dx * dx + dy * dy)
    t = min(1, max(0, fraction))
    return math.dist(point, [start[0] + t * dx, start[1] + t * dy])


class RfFeed(unittest.TestCase):
    def test_switch_and_unmounted_capacitor(self):
        doc = json.loads((DATA / "pca10056-rf.json").read_bytes())
        empty, inserted = doc["states"]
        self.assertEqual(empty["connected"], ["J1.1", "J1.3"])
        self.assertEqual(inserted["connected"], ["J1.1", "probe"])
        self.assertIn("C23.1", inserted["disconnected_side"])
        self.assertEqual([p["ref"] for p in doc["assembly"] if not p["fit_per_bom"]], ["C22"])
        cap = [p for p in doc["terminals"] if p["ref"] == "C22"]
        self.assertEqual(len(doc["c22_paste_xy_mm"]), len(cap))
        for pad in cap:
            self.assertLess(min(math.dist(pad["at_mm"], p) for p in doc["c22_paste_xy_mm"]), .0018)

    def test_marked_segment_and_section_do_not_extend_to_antenna(self):
        doc = json.loads((DATA / "pca10056-rf.json").read_bytes())
        g = doc["gerber"]
        marked = g["marked_50ohm"]
        track, = [x for x in doc["lines"] if x["id"] == marked["id"]]
        self.assertEqual(track["net"], "RF")
        for xy, key in zip(marked["xy_mm"], ["start_mm", "end_mm"]):
            self.assertLess(math.dist(xy, track[key]), .0018)
        lower, signal, upper = g["reference_cut_at_x_124_5_y_mm"]["GTL"]
        self.assertAlmostEqual(signal[1] - signal[0], track["width_mm"])
        self.assertAlmostEqual(signal[0] - lower[1], .19939)
        self.assertAlmostEqual(upper[0] - signal[1], .19939)
        area, mid1, mid2, bottom = g["feed_projection_mm2"]
        self.assertGreater(area, 4)
        self.assertEqual((mid1, mid2, bottom), (0, 0, area))
        self.assertEqual(g["antenna_copper_mm2"][1:], [0, 0, 0])
        self.assertAlmostEqual(g["edge_GM1_x_mm"] - g["at_y_30_x_mm"]["GTL"][-1][1], .33782)
        self.assertEqual({p["pad"] for p in doc["return_probes"] if not p["direct_chord_covered"]},
                         {"P1116", "P1075"})
        holes = {v["id"]: v for v in doc["vias"]}
        for key in ("V81", "V804", "V810"):
            self.assertEqual(holes[key]["pad_layers"], [1, 4])


class SensorBranches(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((DATA / "pixhawk-imu.json").read_bytes())
        cls.lines = {s["id"]: s for s in cls.doc["lines"]}

    def test_selected_and_unfitted_paths_account_for_every_wire_once(self):
        self.assertEqual(len(self.doc["variant_branches"]), 9)
        for row in self.doc["variant_branches"]:
            selected = self.doc["variants"][row["option"]]
            tree, = [t for t in self.doc["trees"] if t["net"] == row["net"]]
            active = set()
            excluded = set()
            for path in tree["path_from_U101"]:
                ref = path["terminal"].split(".")[0]
                traces = {key for key in path["ids"] if key in self.lines}
                self.assertAlmostEqual(sum(length(self.lines[i]) for i in traces), path["mm"])
                if ref in selected:
                    active.update(traces)
                else:
                    excluded.add(ref)
            self.assertEqual(excluded, {p["ref"] for p in row["unfitted"]})
            idle = {i for path in row["unfitted"] for i in path["ids"] if i in self.lines}
            self.assertFalse(active & idle)
            self.assertEqual(active | idle, {k for k, t in self.lines.items() if t["net"] == row["net"]})
            self.assertAlmostEqual(sum(length(self.lines[i]) for i in idle), row["unique_idle_wire_mm"])

    def test_mpu_reference_gap_and_clock_drill_against_source_setting(self):
        probes = {q["id"]: q for q in self.doc["section_probes"]}
        cut = probes["!MPU_CS:T8"]
        self.assertAlmostEqual(math.dist(*cut["outside_contour_mm"][0]), .8128)
        self.assertAlmostEqual(math.dist(*cut["off_converted_ground_mm"][0]), .5588)
        limit = self.doc["metadata"]["geometry_limits"]["source_msDrill_mm"]
        small = [v["id"] for v in self.doc["vias"] if v["drill_mm"] < limit]
        self.assertEqual(small, ["SPI_INT_SCK:V6"])


class GateDrive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = json.loads((DATA / "vesc-gate-loops.json").read_bytes())
        cls.lines = {r["id"]: r for r in cls.doc["lines"] + cls.doc["return_lines"]}
        cls.board = snapshot(json.dumps(cls.doc))

    def test_separate_gate_and_branch_lengths_and_reference_cut(self):
        drives = self.doc["drives"]
        self.assertEqual(sum(len(r["drive"]["lines"]) for r in drives), 73)
        self.assertEqual(len(drives), 6)
        for row in drives:
            self.assertEqual(len(row["drive"]["vias"]), 2)
            self.assertEqual(len(row["same_exit_copper_pads"]), 5)
            gate_net = self.lines[row["gate_main"][0]]["net"]
            self.assertCountEqual(row["gate_main"] + row["branch"],
                                  [s["id"] for s in self.doc["lines"] if s["net"] == gate_net])
            for group, ids in [("drive", row["drive"]["lines"]), ("gate_main", row["gate_main"]),
                               ("branch", row["branch"])]:
                self.assertAlmostEqual(sum(length(self.lines[i]) for i in ids), row[group + "_mm"])
        for row, expected in zip(drives[::2], [25.654, 1.562491, 2.286]):
            cut = row["cut"]
            for key, x in zip(["drive", "reference"], cut["x_mm"]):
                line = self.lines[cut[key]]
                self.assertEqual(line["layer_id"], 2)
                self.assertAlmostEqual(distance([x, cut["y_mm"]], line), 0)
            self.assertAlmostEqual(abs(cut["x_mm"][0] - cut["x_mm"][1]), expected)

    def test_repeated_segments_covered_by_shunt_land_including_half_width(self):
        pad, = [p for p in self.board.surface_pads if p.name == "R54.3"]
        for key in ["T5808", "T5809", "T5810", "T5811"]:
            line = self.lines[key]
            self.assertEqual((line["net"], line["layer_id"]), (pad.net, pad.layer))
            for end in ("start_mm", "end_mm"):
                self.assertLessEqual(pad.edge_distance(line[end]) + line["width_mm"] / 2, -.22859)
        for trial in self.doc["trials"]:
            for layer in trial["refilled_gerber"]:
                self.assertEqual(layer["copper_delta_mm2"][pad.net], 0)

    def test_replay_both_jog_trials_including_far_side_of_via(self):
        neighbour, = [p for p in self.board.surface_pads if p.name == "U3.41"]
        edge = [a + b / 2 for a, b in zip(neighbour.center, neighbour.size)]
        supply = [r for r in self.doc["neighbours"] if r["id"] in ("T5198", "T5199")]
        limit = self.doc["metadata"]["net_class_clearance_mm"]
        for variant in self.doc["trials"]:
            hole = variant["via_5773_mm"]
            lines = [s for s in self.doc["lines"] if s["id"] not in variant["removed_ids"]]
            lines.extend(variant["added_lines"])
            vias = [dict(v, x_mm=hole[0], y_mm=hole[1]) if v["id"] == "V5773" else v
                    for v in self.doc["vias"]]
            report = audit(snapshot(json.dumps(dict(self.doc, lines=lines, vias=vias))), CONFIG, True)
            for field, count in variant["selected"].items():
                self.assertEqual(report["summary"][field], count)
            indexed = {s["id"]: s for s in lines}
            front = [indexed[key] for key in variant["front_ids"]]
            self.assertEqual(front[-1]["end_mm"], hole)
            self.assertEqual(indexed[variant["inner_id"]]["start_mm"], hole)
            self.assertEqual({s["width_mm"] for s in front}, {.3048})
            for first, second in zip(front, front[1:]):
                self.assertEqual(first["end_mm"], second["start_mm"])
            gap = min(distance(edge, t) - t["width_mm"] / 2 for t in front)
            self.assertAlmostEqual(gap, variant["front_clearance_mm"]["U3.41"])
            self.assertEqual(gap < limit, variant["name"] == "A")
            gap4 = min(distance(hole, t) - t["width_mm"] / 2 - .4 for t in supply)
            self.assertAlmostEqual(gap4, variant["via_clearance_mm"]["T5198"])
            self.assertGreater(gap4, limit)
            self.assertEqual(variant["refill"]["added_signatures"], int(gap < limit))
            self.assertEqual(variant["refill"]["errors"]["copper_edge_clearance"], 31)
            self.assertEqual(variant["refill"]["unconnected"], 0)
            self.assertEqual(variant["converted_fill"]["total"], 1062)
