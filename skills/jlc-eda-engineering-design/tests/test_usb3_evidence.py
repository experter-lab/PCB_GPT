"""Replay the connector, MUX and ESD evidence behind the USB 3.x routing rule."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import sys
import tempfile
import unittest

import yaml

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
from audit_pins import audit_pins
from audit_routes import RULES, audit
from route_input import snapshot

DATA = SKILL.parents[1] / "research/notes/measurements"
CONFIG = yaml.safe_load(RULES.read_bytes())
BOARDS = [DATA / f"tida-008{n}-usb3.json" for n in (90, 91)]
TRIALS = DATA / "usb3-routing.json"


def replay(path):
    return audit(snapshot(path.read_text(encoding="utf-8")), CONFIG, True)["summary"]


class Usb3Evidence(unittest.TestCase):
    def test_rule_preserves_state_and_checkpoint_checks(self):
        rule = next((r for r in CONFIG["rules"] if r["id"] == "RTR-USB3-001"), None)
        self.assertIsNotNone(rule)
        self.assertEqual(rule["status"], "conditional")
        self.assertIn("clamp_vs_nc", rule["parameters"]["path"])
        self.assertIn("signed_skew_at_breaks", rule["parameters"]["measure"])

    def test_pad_maps_and_geometry(self):
        for path in BOARDS:
            with self.subTest(path=path):
                self.assertTrue(path.is_file())
                board = json.loads(path.read_bytes())
                count = len(board["pin_checks"])
                self.assertGreaterEqual(count, 26)
                self.assertEqual(audit_pins(path)["summary"],
                                 dict(matched=count, mismatch=0, unresolved=0))
                self.assertEqual(replay(path), board["geometry"])

    def test_type_a_positive_leg_changes_contacts(self):
        for path, contact, mux_pin in zip(BOARDS, ("9", "6"), ("10", "7")):
            self.assertTrue(path.is_file())
            board = json.loads(path.read_bytes())
            pins = {t["ref"] + "." + t["pad"]: t["net"] for t in board["terminals"]}
            self.assertEqual(pins["J3." + contact], "USB3_TX0P")
            self.assertEqual(pins["U2." + mux_pin], pins["J3." + contact])
            self.assertNotEqual(pins["U2.1"], pins["U2.2"])
            self.assertEqual(pins["J4.A6"], pins["J4.B6"])
            self.assertNotEqual(pins["J4.A2"], pins["J4.B2"])

    def test_local_skew_survives_equal_end_lengths(self):
        self.assertTrue((SKILL / "scripts/audit_pairs.py").is_file())
        from audit_pairs import measure_pair
        from route_input import Board, Line
        board = Board(lines=[
            Line("a", "P", 1, (0, 0), (1, 0), .1),
            Line("b", "P", 1, (1, 0), (3, 0), .1),
            Line("c", "N", 1, (0, 1), (2, 1), .1),
            Line("d", "N", 1, (2, 1), (3, 1), .1),
            Line("e", "P", 1, (1, 0), (1, -2), .1),
        ])
        pair = dict(id="test", stations=["start", "bend", "end"],
                    P=dict(net="P", nodes=[[1, 0, 0], [1, 1, 0], [1, 3, 0]]),
                    N=dict(net="N", nodes=[[1, 0, 1], [1, 2, 1], [1, 3, 1]]))
        report = measure_pair(board, pair)
        self.assertEqual(report["p_minus_n_mm"], [0, -1, 0])
        self.assertEqual(report["P"]["off_path_ids"], ["e"])
        for bad in ([[1, 0, 0], [1, 1, -2], [1, 3, 0]],
                    [[1, 0, 0], [1, 3, 0], [1, 1, 0]],
                    [[1, 0, 0], [1, 1, 0], [2, 3, 0]]):
            pair["P"]["nodes"] = bad
            with self.assertRaises(ValueError):
                measure_pair(board, pair)

    def test_trials_have_measured_evidence(self):
        self.assertTrue(TRIALS.is_file())
        trials = json.loads(TRIALS.read_bytes())["variants"]
        self.assertEqual(set(trials), set("ABCDEFGHIJKLMNO"))
        for key, board in trials.items():
            with self.subTest(variant=key):
                result = board["results"]
                actual = audit(snapshot(json.dumps(board)), CONFIG, True)
                self.assertEqual(actual["summary"], result["geometry"])
                self.assertEqual(result["refill"], result["reopen"])
                self.assertEqual(result["manufacturing"]["drills"], len(board["vias"]))
                self.assertEqual(result["manufacturing"]["pads"], len(board["terminals"]))
                self.assertEqual(len(result["min_gaps"]), 6)
                self.assertEqual(result["reopen"]["unconnected"], 0)
                if key not in "GIM":
                    self.assertFalse(result["reopen"]["violations"])
                self.assertEqual(result["geometry"]["right"], 4 if key == "N" else 0)
                self.assertEqual(result["geometry"]["acute"], 0)
                self.assertEqual(result["geometry"]["short_jog"], 0)

    def test_replay_station_lengths_and_transitions(self):
        for path in BOARDS:
            board = json.loads(path.read_bytes())
            self.assertEqual(len(board["pair_checks"]), 9)
            self.check_pairs(board, board["pairs"])
        for board in json.loads(TRIALS.read_bytes())["variants"].values():
            self.check_pairs(board, board["results"])

    def check_pairs(self, board, saved):
        from audit_pairs import measure_pair
        tree = snapshot(json.dumps(board))
        for row in board["pair_checks"]:
            actual = measure_pair(tree, row)
            ref = saved[row["id"]]
            self.assertEqual(actual["p_minus_n_mm"], ref["p_minus_n_mm"])
            for side in "PN":
                arm = actual[side]
                self.assertEqual(arm["cumulative_mm"], ref[side]["cumulative_mm"])
                self.assertEqual(arm["off_path_ids"], ref[side]["off_path_ids"])
                self.assertEqual([list(t["xy_mm"]) for t in arm["transitions"]],
                                 [t["xy_mm"] for t in ref[side]["transitions"]])
                for node in ref[side]["transitions"]:
                    bridge = next(v for v in board["vias"] if v["id"] == node["nearest_bridge"])
                    self.assertEqual(bridge["net"], "GND")
                    self.assertEqual(bridge["span"], [1, 6])
                    self.assertAlmostEqual(math.dist(node["xy_mm"], [bridge["x_mm"], bridge["y_mm"]]),
                                           node["to_bridge_center_mm"], places=5)

    def test_plug_orientation_selects_distinct_lanes_with_the_expected_polarity(self):
        for path, expected in zip(BOARDS, [
                {"CC1": ["B10", "B11", "A3", "A2"], "CC2": ["A11", "A10", "B2", "B3"]},
                {"CC1": ["A3", "A2", "B10", "B11"], "CC2": ["B2", "B3", "A11", "A10"]}]):
            board = json.loads(path.read_bytes())
            pads = {p["ref"] + "." + p["pad"]: p["net"] for p in board["terminals"]}
            for cc, contacts in expected.items():
                state = board["states"][cc]
                self.assertEqual(state["dir_level"], int(cc == "CC1"))
                for start, contact in zip(("J3.5", "J3.6", "J3.8", "J3.9"), contacts):
                    lane = state["lanes"][start]
                    self.assertEqual((lane[0], lane[-1]), (start, "J4." + contact))
                    for a, b in zip(lane, lane[1:]):
                        ref = a.split(".")[0]
                        if ref == b.split(".")[0] and (ref == "U2" or ref.startswith("C")):
                            self.assertNotEqual(pads[a], pads[b])
                        else:
                            self.assertEqual(pads[a], pads[b])

    def test_type_c_lanes_reach_a_real_clamp_and_pass_over_nc_on_copper(self):
        for path in BOARDS:
            board = json.loads(path.read_bytes())
            for row in board["pair_checks"]:
                if row["id"] not in ("CTX1", "CTX2", "CRX1", "CRX2"):
                    continue
                for side in "PN":
                    net = row[side]["net"]
                    pads = [p for p in board["terminals"] if p["net"] == net and p["ref"] in ("U3", "U4")]
                    self.assertEqual(len(pads), 2)
                    clamp, nc = sorted(pads, key=lambda p: int(p["pad"]))
                    self.assertIn(int(clamp["pad"]), [1, 2, 4, 5])
                    self.assertEqual(int(nc["pad"]) + int(clamp["pad"]), 11)
                    for i, pad in enumerate((clamp, nc), 1):
                        self.assertLess(math.dist(row[side]["nodes"][i][1:], pad["at_mm"]), 0.00001)
                    trace = board["pairs"][row["id"]][side]["cumulative_mm"]
                    self.assertAlmostEqual(trace[2] - trace[1], .77013, places=5)

    def test_bias_spur_cannot_count_as_signal_length(self):
        board = json.loads(BOARDS[0].read_bytes())
        pair = board["pairs"]["USB3_RX0_C"]
        self.assertEqual(pair["N"]["off_path_ids"], ["t82"])
        self.assertFalse(pair["P"]["off_path_ids"])
        delta = pair["p_minus_n_mm"][-1]
        self.assertGreater(delta, .53)
        self.assertLess(abs(delta - pair["N"]["off_path_mm"]), .003)

    def test_original_and_both_local_elbow_edits(self):
        from audit_pairs import measure_pair
        board = json.loads(BOARDS[1].read_bytes())
        self.assertEqual([board["geometry"][k] for k in ("right", "acute")], [2, 2])
        for key, edits in board["trial_edits"].items():
            updated = deepcopy(board)
            changes = {t["id"]: t for t in edits["replace"]}
            updated["lines"] = [changes.get(t["id"], t) for t in board["lines"]
                                if t["id"] not in edits["remove"]]
            tree = snapshot(json.dumps(updated))
            self.assertEqual(audit(tree, CONFIG, True)["summary"], edits["geometry"])
            self.assertEqual(edits["geometry"]["right"], 0)
            self.assertEqual(edits["geometry"]["acute"], 2 if key == "ESD" else 0)
            for row in [edits["tx_stations"], *board["pair_checks"][-2:]]:
                self.assertEqual(measure_pair(tree, row)["p_minus_n_mm"],
                                 edits["p_minus_n_mm"][row["id"]])
            for net, item in edits["local_copper"].items():
                self.assertEqual(item["old"], item["new"])
                if net.startswith("USB3"):
                    self.assertEqual(item["copper_xor_mm2"], 0)

    def test_clamp_rotation_and_offset_change_distance(self):
        trials = json.loads(TRIALS.read_bytes())["variants"]
        for key in "ABCD":
            board = trials[key]
            pads = {int(p["pad"]): p for p in board["terminals"] if p["ref"] == "U3"}
            clamp = next(pads[i] for i in [1, 2, 4, 5] if pads[i]["net"] == "RX_P")
            self.assertEqual(clamp["pad"], "1" if key in "AB" else "5")
            self.assertLess(clamp["at_mm"][0], 20)
        lengths = [trials[key]["results"]["RX"]["P"]["port_to_clamp_mm"] for key in "ABCD"]
        self.assertAlmostEqual(lengths[0] - lengths[1], 3)
        self.assertAlmostEqual(lengths[1] - lengths[3], .77013)

    def test_far_and_local_compensation_have_different_histories(self):
        trials = json.loads(TRIALS.read_bytes())["variants"]
        far, near, clean = [trials[k]["results"]["RX"] for k in "KLF"]
        self.assertEqual(far["p_minus_n_mm"][-1], 0)
        self.assertGreater(far["p_minus_n_mm"][2], .47)
        self.assertFalse(any(near["p_minus_n_mm"]))
        self.assertLess(clean["P"]["outside_mm"], near["P"]["outside_mm"])
        extra = near["P"]["cumulative_mm"][-1] - clean["P"]["cumulative_mm"][-1]
        self.assertAlmostEqual(extra, 1.15 * (math.sqrt(2) - 1), places=5)

    def test_ground_via_lands_and_reference_gap(self):
        trials = json.loads(TRIALS.read_bytes())["variants"]
        baseline, bad, gap = [trials[k]["results"] for k in "FGH"]
        self.assertEqual(len(trials["F"]["vias"]), len(trials["G"]["vias"]))
        self.assertEqual(len(baseline["bridges"]) - len(bad["bridges"]), 4)
        self.assertEqual(bad["reopen"]["violations"], {"via_dangling": 4})
        for side in "PN":
            self.assertAlmostEqual(gap["RX"][side]["missing_mm"] - baseline["RX"][side]["missing_mm"], .9)
            self.assertEqual(gap["RX"][side]["cumulative_mm"], baseline["RX"][side]["cumulative_mm"])

    def test_bottom_plane_clearance_after_moving_one_hole(self):
        trials = json.loads(TRIALS.read_bytes())["variants"]
        old, new = [trials[k] for k in "IO"]
        self.assertEqual(old["lines"], new["lines"])
        self.assertEqual(old["results"]["refill"]["violations"], {"clearance": 1})
        self.assertEqual(trials["M"]["results"]["refill"]["violations"], {"clearance": 12})
        moves = [b["y_mm"] - a["y_mm"] for a, b in zip(old["vias"], new["vias"]) if a != b]
        self.assertEqual(moves, [.1])
        for trial, dy in [(old, .35), (new, .45)]:
            self.assertAlmostEqual(trial["results"]["min_gaps"][-1]["mm"], dy - (.4572 + .1143)/2)

    def test_archives_and_section_model(self):
        study = json.loads(TRIALS.read_bytes())
        for key, files in study["projects"].items():
            self.assertEqual(len(files), 2)
            for name, digest in files.items():
                text = (DATA / "usb3-routing" / name).read_text(encoding="utf-8")
                self.assertEqual(hashlib.sha256(text.encode()).hexdigest(), digest)
        for section in study["odd_mode"]:
            c0, c = (section[k] * 1e-12 for k in ("air_pf_per_m", "c_pf_per_m"))
            self.assertAlmostEqual(section["z_ohm"], 2 / (299792458 * math.sqrt(c0 * c)), places=3)
            self.assertAlmostEqual(section["ps_per_mm"], 1e9 * math.sqrt(c / c0) / 299792458, places=5)

    def test_native_pair_coordinates_and_rejection_of_ambiguous_inputs(self):
        from audit_pairs import screen
        from test_routes import board, line
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.epcb2"
            checks = Path(tmp) / "pairs.json"
            path.write_text(board(line("p", (0, 0), (100, 0), "P"),
                                  line("n", (0, 100), (200, 100), "N")), encoding="utf-8")
            pair = dict(id="SS", stations=["src", "dest"],
                        P=dict(net="P", nodes=[[1, 0, 0], [1, 2.54, 0]]),
                        N=dict(net="N", nodes=[[1, 0, 2.54], [1, 5.08, 2.54]]))
            checks.write_text(json.dumps(dict(pair_checks=[pair])), encoding="utf-8")
            self.assertEqual(screen(path, checks)["pairs"]["SS"]["p_minus_n_mm"], [0, -2.54])
            for rows in ([], [pair, pair], [dict(pair, N=pair["P"])], [dict(pair, stations=["a", "a"])]):
                checks.write_text(json.dumps(dict(pair_checks=rows)), encoding="utf-8")
                with self.assertRaises(ValueError):
                    screen(path, checks)
