"""Replay audio pin maps and routing examples from stored measurements."""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
import unittest

import yaml

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from audit_pins import audit_pins, matches
from audit_routes import RULES, audit
from route_input import snapshot

DATA = SKILL.parents[1] / "research/notes/measurements"
CONFIG = yaml.safe_load(RULES.read_bytes())
CODEC = DATA / "esp32-adf-audio.json"
AMP = DATA / "tida-060026-audio.json"
TRIALS = DATA / "audio-class-d.json"


def pins(board):
    groups = {}
    for pad in board["terminals"]:
        groups.setdefault(pad["ref"] + "." + pad["pad"], []).append(pad["net"])
    return groups


class AudioEvidence(unittest.TestCase):
    def test_rule_requires_a_return_and_measured_conditions(self):
        rule = next((r for r in CONFIG["rules"] if r["id"] == "ANA-AUDIO-001"), None)
        self.assertIsNotNone(rule)
        self.assertEqual(rule["status"], "conditional")
        self.assertIn("both_driven_legs", rule["parameters"]["bridge"])
        self.assertIn("analyzer_bandwidth", rule["parameters"]["validation"])

    def test_schematic_groups_on_both_native_boards(self):
        for path in (CODEC, AMP):
            with self.subTest(board=path.stem):
                self.assertTrue(path.exists())
                board = json.loads(path.read_bytes())
                count = len(board["pin_checks"])
                self.assertGreaterEqual(count, 25)
                self.assertEqual(audit_pins(path)["summary"],
                                 dict(matched=count, mismatch=0, unresolved=0))
                actual = audit(snapshot(path.read_text(encoding="utf8")), CONFIG, True)
                self.assertEqual(actual["summary"], board["geometry"])

    def test_wrong_pin_one_and_grounded_speaker_are_detected(self):
        self.assertTrue(AMP.exists())
        board = json.loads(AMP.read_bytes())
        terminals = pins(board)
        self.assertEqual([terminals[ref][0] for ref in ("J11.1", "J4.1", "J8.1")],
                         ["Left+", "Right-", "SUB+"])
        for ref, other in (("J4.1", "J4.2"), ("J8.2", "U2.33"), ("C17.1", "U2.33")):
            wrong = dict(terminals)
            wrong[ref] = terminals[other]
            self.assertTrue(any(matches(group, wrong, set())["status"] == "mismatch"
                                for group in board["pin_checks"]), ref)

    def test_jumpers_select_the_input_to_pin_seven(self):
        self.assertTrue(AMP.exists())
        board = json.loads(AMP.read_bytes())
        terminals = pins(board)
        self.assertEqual(terminals["U2.7"], terminals["J9.2"])
        for setting, outer, source in (("1-2", "J9.1", "U1.11"), ("2-3", "J9.3", "J5.49")):
            self.assertEqual(board["sources"][setting], source)
            self.assertEqual(terminals[source], terminals[outer])
        self.assertEqual(board["bench"]["J9"], "2-3")

    def test_split_reference_and_speaker_polarity(self):
        self.assertTrue(CODEC.exists())
        board = json.loads(CODEC.read_bytes())
        terminals = pins(board)
        self.assertEqual(terminals["U6.15"], terminals["C28.2"])
        self.assertEqual(terminals["C28.1"], terminals["R32.2"])
        self.assertEqual(terminals["R32.1"], terminals["U7.10"])
        self.assertEqual(terminals["U7.13"], terminals["FB3.2"])
        self.assertEqual(terminals["FB3.1"], terminals["RSPK1.1"])
        self.assertEqual(terminals["U10.1"], terminals["U3.25"])
        self.assertEqual(len({terminals[k][0] for k in
                              ("U6.20", "U6.19", "U6.10", "U7.6", "U6.29")}), 5)

    def test_reference_projection_uses_the_adjacent_layer(self):
        board = json.loads(CODEC.read_bytes())
        self.assertEqual(board["registration"]["selected_centers_matching"], len(board["terminals"]))
        projections = board["projections"]
        clock = projections["/ES_SCLK"]["layers"]["4"]
        self.assertLess(sum(clock["l3_islands_mm"].values()), clock["union_mm"])
        self.assertNotIn("absent_l2_gnd_mm", clock)
        master = projections["/ES_MCLK"]["layers"]["1"]
        self.assertAlmostEqual(sum(math.dist(*gap) for gap in master["gaps_mm"]),
                               master["absent_l2_gnd_mm"], places=5)
        self.assertEqual(board["returns"]["C12.2"]["via"], board["returns"]["C31.2"]["via"])
        self.assertGreater(board["returns"]["C12.2"]["direct_line_outside_gnd_mm"], 1)

    def test_thermal_paste_and_polygon_output_are_distinct_from_tracks(self):
        board = json.loads(AMP.read_bytes())
        self.assertEqual(pins(board)["U2.33"], ["GND"])
        self.assertEqual(set(board["registration"]), {"3", "4", "5", "6"})
        for layer in board["registration"].values():
            self.assertEqual(layer["matched"], len(board["vias"]))
        for net, pad, inductor in [("OUT_P", "U2.24", "L5.1"), ("OUT_N", "U2.17", "L6.1")]:
            self.assertFalse(any(t["net"] == net for t in board["lines"]))
            self.assertIn(dict(net=net, layer="TOP"), board["polygons"])
            self.assertIn(inductor, board["pdf_top_sub"]["local_top_pad_clusters"][pad])


class AudioTrials(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(TRIALS.read_bytes())
        cls.trials = cls.data["trials"]

    def test_clock_edits_preserve_three_terminal_net_and_replay_turns(self):
        codec = json.loads(CODEC.read_bytes())
        original = {t["id"]: t for t in codec["lines"] if t["net"] == "/ES_MCLK"}
        clock = self.data["clock"]
        self.assertEqual(set(clock), {f"M{i}" for i in range(6)})
        for key, variant in clock.items():
            with self.subTest(key=key):
                self.assertTrue(set(variant["removed"]) <= original.keys())
                lines = [t for k, t in original.items() if k not in variant["removed"]]
                lines.extend(variant["added"])
                report = audit(snapshot(json.dumps(dict(codec, lines=lines, vias=[]))), CONFIG, True)
                self.assertEqual(report["summary"], variant["geometry"])
                self.assertEqual({t["net"] for t in lines}, {"/ES_MCLK"})
                for p in codec["terminals"]:
                    if p["net"] == "/ES_MCLK":
                        def margin(t, pt):
                            return min(size/2 - abs(x-c) - t["width_mm"]/2
                                       for x, c, size in zip(pt, p["at_mm"], p["size_mm"]))

                        end_gap = max(margin(t, t[end]) for t in lines
                                      for end in ("start_mm", "end_mm"))
                        if key == "M4" and p["ref"] == "U10":
                            # The diagonal crosses the pad with neither end disk inside.
                            self.assertAlmostEqual(end_gap, -.077)
                            mid_gap = max(margin(t, [(a+b)/2 for a, b in
                                                     zip(t["start_mm"], t["end_mm"])])
                                          for t in lines)
                            self.assertAlmostEqual(mid_gap, .0205)
                        else:
                            self.assertGreater(end_gap, 0)
        self.assertEqual(clock["M0"]["geometry"]["acute"], 3)
        self.assertEqual(clock["M2"]["geometry"]["right"], 1)
        self.assertEqual(clock["M3"]["mclk_xor_mm2"], 0)
        self.assertGreater(clock["M4"]["mclk_xor_mm2"], 0)

    def test_clock_clearance_delta_is_reproduced_by_the_net_class(self):
        for key in ("M0", "M3"):
            trial = self.data["clock"][key]
            controls = trial["controlled_clearance_mm"]
            self.assertEqual(controls["0.2"], trial["reopen"])
            self.assertEqual(controls["0.1524"], trial["refill"])
            differences = dict(controls["0.2"]["violations"])
            self.assertEqual(differences.pop("clearance"), 394)
            self.assertEqual(differences, controls["0.1524"]["violations"])
            self.assertGreater(sum(differences.values()), 0)

    def test_all_output_trials_replay_pin_groups_geometry_lengths_and_loop_area(self):
        self.assertEqual(set(self.trials), set("ABCDEFGHIJKLMN"))
        for key, trial in self.trials.items():
            with self.subTest(key=key):
                board, measured = trial["board"], trial["measured"]
                self.assertEqual(audit(snapshot(json.dumps(board)), CONFIG, True)["summary"],
                                 measured["geometry"])
                terminals = pins(board)
                for check in self.data["pin_checks"]:
                    self.assertEqual(matches(check, terminals, set())["status"], "matched")
                tracks = {line["id"]: line for line in board["lines"]}
                self.assertEqual(measured["refill"], measured["reopen"])
                for channel in ("L", "R"):
                    sides = []
                    for sign in ("P", "N"):
                        leg = channel + sign
                        points = []
                        for prefix, stage in (("", "pre_mm"), ("SPK_", "post_mm")):
                            net = prefix + leg
                            path = [tracks[i] for i in board["paths"][net]]
                            self.assertEqual({t["net"] for t in path}, {net})
                            self.assertTrue(all(a["end_mm"] == b["start_mm"]
                                                for a, b in zip(path, path[1:])))
                            coords = [t["start_mm"] for t in path] + [path[-1]["end_mm"]]
                            distance = sum(math.dist(a, b) for a, b in zip(coords, coords[1:]))
                            self.assertAlmostEqual(distance, measured["legs"][leg][stage], places=5)
                            points.extend(coords)
                        sides.append(points)
                    loop = sides[0] + sides[1][::-1]
                    area = abs(sum(x*y2-y*x2 for (x, y), (x2, y2)
                                   in zip(loop, loop[1:] + loop[:1]))) / 2
                    if key == "A" and channel == "L":
                        self.assertIsNone(measured["loop_mm2"][channel])
                        self.assertIn("shorting_items", measured["refill"]["violations"])
                    else:
                        self.assertAlmostEqual(area, measured["loop_mm2"][channel], places=5)

    def test_ground_via_to_inner_leg_clearance(self):
        for key in ("B", "C", "L", "M"):
            board = self.trials[key]["board"]
            measured = self.trials[key]["measured"]
            diagonal = next(t for t in board["lines"] if t["net"] == "LN" and t["layer_id"] == 3
                            and t["start_mm"][1] != t["end_mm"][1])
            x, y = diagonal["start_mm"]
            u, v = diagonal["end_mm"]
            self.assertAlmostEqual(u-x, y-v)
            via = next(h for h in board["vias"] if h["net"] == "GND" and h["y_mm"] < 0
                       and math.isclose(h["x_mm"], 10 + board["metadata"]["amp_dx_mm"]))
            projection = (via["x_mm"]-x - (via["y_mm"]-y))/2
            self.assertTrue(0 < projection < u-x)
            gap = abs(via["x_mm"] + via["y_mm"] - x - y) / math.sqrt(2)
            gap -= (diagonal["width_mm"] + via["diameter_mm"]) / 2
            self.assertAlmostEqual(gap, measured["left_to_pgnd_gap_mm"], places=5)
            self.assertEqual(gap < .15, "clearance" in measured["reopen"]["violations"])

    def test_port_swap_and_filter_shift_have_different_costs(self):
        same, split, close = (self.trials[k]["measured"] for k in "MNK")
        self.assertAlmostEqual(same["post_mm"], split["post_mm"])
        self.assertEqual(same["geometry"]["vias"] - split["geometry"]["vias"], 4)
        self.assertGreater(same["loop_mm2"]["L"], split["loop_mm2"]["L"])
        self.assertEqual(split["loop_mm2"], close["loop_mm2"])
        self.assertAlmostEqual(split["pre_mm"] - close["pre_mm"], 8.4)
        self.assertAlmostEqual(close["post_mm"] - split["post_mm"], 8.4)
        self.assertEqual(self.trials["J"]["measured"]["geometry"]["short_jog"], 4)

    def test_archived_layouts_and_offset_port_landings(self):
        self.assertEqual(set(self.data["projects"]), set("MNK"))
        for key, project in self.data["projects"].items():
            board = self.trials[key]["board"]
            measured = self.trials[key]["measured"]
            self.assertEqual(measured["reopen"], dict(violations={}, unconnected=0))
            for kind in ("right", "acute", "short_jog", "off_axis"):
                self.assertEqual(measured["geometry"][kind], 0)
            self.assertGreaterEqual(measured["min_gap_mm"], .15)
            for filename, expected in project.items():
                text = (TRIALS.with_suffix("") / filename).read_text(encoding="utf8")
                self.assertEqual(sha256(text.encode()).hexdigest(), expected)
            for p in board["terminals"]:
                if p["drill_mm"]:
                    last = board["paths"][p["net"]][-1]
                    line = next(t for t in board["lines"] if t["id"] == last)
                    radius = min(p["size_mm"]) / 2
                    margin = radius - math.dist(line["end_mm"], p["at_mm"]) - line["width_mm"]/2
                    self.assertAlmostEqual(margin, .176)

    def test_differential_filter_and_loss_against_complex_divider(self):
        model = self.data["type2"]
        for case in model["cases"]:
            load = case["load_ohm"]
            def response(hz):
                s = 2j * math.pi * hz
                shunt = 1 / (1/load + s*model["C_each_F"]/2)
                return 20 * math.log10(abs(shunt / (shunt + s*2*model["L_each_H"])))
            for hz, value in case["response_dB"].items():
                self.assertAlmostEqual(response(float(hz)), value, places=5)
            self.assertAlmostEqual(response(case["minus3dB_Hz"]), -10*math.log10(2))
            op = case["at_10W"]
            self.assertAlmostEqual(op["i_rms"]**2 * load, 10, places=4)
            self.assertAlmostEqual(op["copper_W"], 2*op["assume_dcr_per_leg_ohm"]*10/load)
