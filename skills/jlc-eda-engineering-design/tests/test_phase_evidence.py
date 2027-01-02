"""Recheck the two TI phase-current examples using the stored millimetre exports."""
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
CONFIG = yaml.safe_load(RULES.read_bytes())
DCR = DATA / "pmp23380-phase.json"
SHUNT = DATA / "pmp23392-phase.json"


class PhaseEvidence(unittest.TestCase):
    def test_rule_checks_assembly_and_the_actual_phase_currents(self):
        rules = {rule["id"]: rule for rule in CONFIG["rules"]}
        self.assertIn("PWR-PHASE-001", rules.keys())
        rule = rules["PWR-PHASE-001"]
        self.assertEqual(rule["status"], "conditional")
        self.assertIn("installed_sense_network", rule["parameters"]["per_phase"])
        self.assertIn("simultaneous_phase_currents", rule["parameters"]["validation"])

    def test_bare_board_pin_groups(self):
        for path in (DCR, SHUNT):
            with self.subTest(board=path.stem):
                data = json.loads(path.read_bytes())
                count = len(data["pin_checks"])
                self.assertGreaterEqual(count, 20)
                self.assertEqual(audit_pins(path)["summary"], dict(matched=count, mismatch=0, unresolved=0))

    def test_registration_distinguishes_printed_revision_from_native_vias(self):
        for path, matched, misses in ((DCR, 535, 0), (SHUNT, 846, 25)):
            board = json.loads(path.read_bytes())
            reg = board["plot_registration"]
            self.assertEqual(reg["matched"], matched)
            self.assertEqual(len(set(reg["unmatched"])), misses)
            self.assertEqual(matched + misses, len(board["vias"]))
            self.assertLess(reg["max_center_error_mm"], 0.05)
            self.assertLess(reg["max_drill_delta_mm"], 0.001)
        holes = reg["drill_table_P29"]
        self.assertEqual(sum(holes.values()), 882)
        self.assertEqual(holes["0.200"], 38)
        self.assertEqual(sum(round(v["drill_mm"], 3) == 0.2 for v in board["vias"]), 48)
        self.assertIn("V27", reg["unmatched"])
        self.assertNotIn("V25", reg["unmatched"])

    def test_output_links_and_options(self):
        board = json.loads(SHUNT.read_bytes())
        pins = {p["ref"] + "." + p["pad"]: p["net"] for p in board["terminals"]}
        for bridge in ("J9", "J10", "J11"):
            self.assertIn(bridge, board["assembly"]["links"])
            self.assertEqual(pins[bridge + ".1"], "VOUT2")
            self.assertEqual(pins[bridge + ".2"], "VOUT1")
        for shunt, options in (("R8", ("R5", "R64", "R66")), ("R33", ("R30", "R65", "R67"))):
            self.assertIn(shunt, board["assembly"]["shunts"])
            for part in options:
                self.assertIn(part, board["assembly"]["DNI"])
                for suffix in (".1", ".2"):
                    self.assertEqual(pins[shunt + suffix], pins[part + suffix])
        self.assertEqual(pins["R43.2"], pins["U2.15"])
        self.assertEqual(pins["R43.1"], pins["U5.16"])
        self.assertNotEqual(pins["U2.15"], pins["U5.16"])

    def test_unconnected_count_can_hide_a_split_input_island(self):
        board = json.loads(DCR.read_bytes())
        copper = board["copper"]
        self.assertEqual(board["import_drc"]["refill"]["unconnected"], 16)
        self.assertEqual(board["import_drc"]["checkrefill"]["unconnected"], 0)
        for cap, drain in (("C22.1", "Q1.5-6"), ("C19.1", "Q2.5-6")):
            witness = copper["pdf_copper"]["1"]["islands"]
            self.assertEqual(witness[cap], witness[drain])
            for stage in ("base", "finalrefill", "finalE"):
                self.assertTrue(copper[stage]["top"][cap]["same_island"][drain])
            self.assertFalse(copper["checkrefill"]["top"][cap]["same_island"][drain])

    def test_two_boards_replay_every_trial(self):
        for path, cases, chosen in ((DCR, "ABCDE", "E"), (SHUNT, "ABCDEFG", "G")):
            data = json.loads(path.read_bytes())
            self.assertEqual(list(data["route_changes"]), list(cases))
            self.assertEqual(data["selected"], chosen)
            for name, result in data["trials"].items():
                with self.subTest(board=path.stem, variant=name):
                    lines = replay(data, name)
                    actual = audit(snapshot(json.dumps(dict(data, lines=lines))), CONFIG, True)["summary"]
                    self.assertEqual(actual, result["all_routes"])
                    self.assertEqual(result["readback"]["matched_lines"], len(lines))
                    self.assertEqual(result["readback"]["via_count"], len(data["vias"]))
                    self.assertLess(result["readback"]["max_delta_mm"], 0.00001)
                    meta = data["metadata"]
                    ids = meta["scope_ids_after"].get(name, meta["scope_ids"])
                    select = [t for t in lines if t["id"] in ids]
                    self.assertEqual(len(select), len(ids))
                    scoped = audit(snapshot(json.dumps(dict(data, lines=select))), CONFIG, True)
                    self.assertEqual(scoped["summary"], result["scope"])
                    self.assertEqual(result["drc"]["unconnected"], 0)
            final = data["trials"][chosen]
            self.assertEqual(final["scope"]["right"] + final["scope"]["acute"], 0)
            self.assertGreater(final["all_routes"]["right"], 0)
            self.assertEqual(final["drc"]["added"], [])
            self.assertGreater(final["drc"]["errors"], 0)
            repeat = data["repeat_drc"]
            self.assertEqual(repeat["all_track_errors"][chosen]["added"], [])
            count = sum(v["drill_mm"] < repeat["min_drill_mm"] for v in data["vias"])
            self.assertEqual(count, repeat["native_drills_below_copy_min"])

    def test_layer5_pickoff_length_ground_and_distinct_islands(self):
        for path, stage in ((DCR, "finalE"), (SHUNT, "checkG")):
            data = json.loads(path.read_bytes())
            copper = data["copper"]
            islands = copper["pdf_copper"]["5"]["islands"]
            self.assertEqual(len(set(islands.values())), 4)
            self.assertEqual(len(copper[stage]["layer_witnesses"]), 6)
            for name, trial in data["trials"].items():
                tracks = {t["id"]: t for t in replay(data, name)}
                self.assertEqual(len(trial["L5"]), 4)
                for run in trial["L5"]:
                    first, last = run["vias"]
                    self.assertEqual(islands[first], islands[last])
                    self.assertTrue(copper[stage]["L5_connected"][first + "-" + last])
                    chain = [tracks[i] for i in run["ids"]]
                    self.assertTrue(all(t["layer_id"] == 5 and t["net"] == run["net"] for t in chain))
                    length = sum(math.dist(t["start_mm"], t["end_mm"]) for t in chain)
                    self.assertAlmostEqual(run["length_mm"], length, places=5)
                    self.assertGreater(run["outside_L4_ground_mm"], 0)
                    self.assertLess(run["outside_L4_ground_mm"], length)
                    self.assertGreaterEqual(length + 0.00001, run["octile_mm"])

    def test_geometric_gap_to_ground_vias_needs_pair_specific_clearance(self):
        data = json.loads(SHUNT.read_bytes())
        rules = data["native_clearances_mm"]
        ground = [v for v in data["vias"] if v["id"] in ("V25", "V27")]
        self.assertEqual([v["net"] for v in ground], ["GND", "GND"])
        for name, result in data["trials"].items():
            tracks = [t for t in replay(data, name) if t["layer_id"] == 5 and t["net"] == "VOUT2"]
            gap, track, via = min((via_gap(t, v), t["id"], v["id"]) for t in tracks for v in ground)
            self.assertAlmostEqual(gap, result["GND_gap"]["mm"], places=6)
            self.assertEqual((track, via), (result["GND_gap"]["track"], result["GND_gap"]["via"]))
            if name in ("B", "D", "E", "F"):
                self.assertLess(gap, rules["VOUT_to_GND"])
                self.assertEqual([x[0] for x in result["drc"]["added"]], ["clearance"])
        d_gap = data["trials"]["D"]["GND_gap"]["mm"]
        self.assertLess(rules["common"], d_gap)
        self.assertAlmostEqual(rules["VOUT_to_GND"], 15 * 0.0254)
        self.assertGreater(data["trials"]["G"]["GND_gap"]["mm"], 0.410)

    def test_nearest_copper_moves_away_from_the_edited_corner(self):
        data = json.loads(SHUNT.read_bytes())
        for stage in ("checkrefill", "checkG"):
            distances = data["copper"][stage]["GND_distances"]
            for row in distances.values():
                self.assertAlmostEqual(math.dist(*row["points_mm"]), row["gap_mm"], places=6)
        self.assertGreater(distances["island"]["points_mm"][0][0], 90)
        self.assertLess(distances["local"]["points_mm"][0][0], 58)
        self.assertLess(distances["island"]["gap_mm"], data["trials"]["G"]["GND_gap"]["mm"])
        self.assertLess(distances["island"]["gap_mm"] - data["native_clearances_mm"]["VOUT_to_GND"], 0.001)

    def test_crossover_and_clearance_rejections(self):
        data = json.loads(DCR.read_bytes())
        records = data["trials"]
        self.assertEqual([r[0] for r in records["B"]["drc"]["added"]], ["tracks_crossing"])
        self.assertEqual([r[0] for r in records["C"]["drc"]["added"]], ["clearance"] * 3)
        self.assertLess(records["E"]["scope_length_mm"], records["refill"]["scope_length_mm"])
        self.assertEqual(records["E"]["scope"]["short_jog"], 14)
        detailed = data["repeat_drc"]["all_track_errors"]["C"]
        self.assertCountEqual([r[0] for r in detailed["added"]], ["clearance"] * 3 + ["hole_clearance"])
        self.assertGreater(data["repeat_drc"]["native_drills_below_copy_min"],
                           records["E"]["drc"]["counts"]["drill_out_of_range"])

    def test_dcr_parallel_arm_changes_both_pole_and_scale(self):
        e = json.loads(DCR.read_bytes())["electrical"]
        series, parallel = e["Rseries_ohm"], e["Rparallel_ohm"]
        ratio = parallel / (series + parallel)
        self.assertAlmostEqual(e["effective_mohm"], ratio * e["DCR_mohm"])
        self.assertAlmostEqual(e["tau_RC_us"], series * ratio * e["C_nF"] / 1000)
        self.assertAlmostEqual(e["tau_L_us"], e["L_uH"] * 1000 / e["DCR_mohm"])
        self.assertLess(e["tau_tolerance_us"][0], e["tau_L_us"])
        self.assertGreater(e["tau_tolerance_us"][1], e["tau_L_us"])
        hot, cool = e["dc_scenario_A"]
        self.assertAlmostEqual(hot + cool, 60)
        self.assertAlmostEqual(hot * (1 + e["alpha_per_C"] * e["hot_delta_C"]), cool)
        self.assertIsNone(e["measured_phase_A"])

    def test_shared_copper_error_and_measurement_boundary(self):
        e = json.loads(SHUNT.read_bytes())["electrical"]
        self.assertAlmostEqual(e["tau_RC_us"], e["Rseries_ohm"] * e["C_nF"] / 1000)
        self.assertAlmostEqual(e["signal_mV"], e["phase_A"] * e["shunt_mohm"])
        self.assertAlmostEqual(e["loss_W"], e["phase_A"] * e["signal_mV"] / 1000)
        left, right = e["dc_scenario_A"]
        self.assertAlmostEqual(left + right, e["thermal"]["total_A"])
        self.assertAlmostEqual(left * (e["shunt_mohm"] + e["extra_uohm"] / 1000), right * e["shunt_mohm"])
        self.assertIsNone(e["measured_phase_A"])
        self.assertEqual(e["independent_LM5145"]["source"], "SSZT900")
        self.assertNotEqual(sum(e["independent_LM5145"]["fig9_scope_means_A"]), 15)


def replay(data, name):
    changes = data["route_changes"].get(name, {})
    tracks = {t["id"]: t for t in data["lines"] if t["id"] not in changes.get("removed", [])}
    tracks.update({t["id"]: t for t in changes.get("edited", [])})
    return list(tracks.values())


def via_gap(track, via):
    """Signed edge distance to a round-ended segment, including both copper radii."""
    x, y = track["start_mm"]
    end_x, end_y = track["end_mm"]
    dx, dy = end_x - x, end_y - y
    vx, vy = via["x_mm"] - x, via["y_mm"] - y
    fraction = max(0, min(1, (vx * dx + vy * dy) / (dx * dx + dy * dy)))
    return math.hypot(vx - fraction * dx, vy - fraction * dy) - (via["diameter_mm"] + track["width_mm"]) / 2
