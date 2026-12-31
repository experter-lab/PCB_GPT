"""Replay flyback terminal maps, route edits and bounded stress estimates."""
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
PSR = DATA / "bsr033a-flyback.json"
OPTO = DATA / "bmc029a-flyback.json"


def replay(board, name):
    changes = board["route_changes"].get(name, {})
    tracks = {t["id"]: t for t in board["lines"] if t["id"] not in changes.get("removed", [])}
    tracks.update({t["id"]: t for t in changes.get("edited", [])})
    pads = []
    for pad in board["terminals"]:
        key = pad["ref"] + "." + pad["pad"]
        xy = changes.get("moved", {}).get(key, pad["at_mm"])
        pads.append(dict(pad, at_mm=xy))
    return dict(board, lines=list(tracks.values()), terminals=pads)


def pins(board):
    return {p["ref"] + "." + p["pad"]: p for p in board["terminals"]}


def plane_land_review(board):
    """Only the physical faces and C/R lands supported by the route reader."""
    lands = [p for p in board["terminals"] if p["layer_id"] in (1, 2) and p["shape"] in ("C", "R")]
    data = dict(board, terminals=lands, metadata=dict(board["metadata"], terminal_geometry="axis_aligned_mm"))
    result = audit(snapshot(json.dumps(data)), CONFIG, True)["surface_review"]
    return {(r["via"], r["pad"]) for r in result["drill_pad_pairs"]}


class FlybackEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.psr = json.loads(PSR.read_bytes())
        cls.opto = json.loads(OPTO.read_bytes())

    def test_rule_requires_distinct_clamp_and_feedback_models(self):
        rule = next((r for r in CONFIG["rules"] if r["id"] == "PWR-FLYBACK-001"), None)
        self.assertIsNotNone(rule)
        self.assertEqual(rule["status"], "conditional")
        params = rule["parameters"]
        self.assertIn("leakage_test_conditions", params["required_context"])
        self.assertIn("pulse_voltage_at_current_and_temperature", params["diode_zener"])
        self.assertIn("clamp_capacitor_voltage_above_return", params["rcd"])
        self.assertIn("sampling_window", params["primary_feedback"])
        self.assertIn("opto_return", params["secondary_feedback"])
        self.assertIn("variant_parameter_overrides", params["required_context"])
        self.assertIn("native_net_class_clearances", params["after_refill"])

    def test_variant_beats_base_value_but_does_not_change_bare_board(self):
        for data in (self.psr, self.opto):
            self.assertIn("assembly", data)
            self.assertEqual(data["assembly"]["variant"], "001")
            self.assertFalse(any(data["validation"].values()))
        self.assertIn("C11", self.psr["assembly"]["dnp"])
        assembly = self.opto["assembly"]
        self.assertTrue({"R23", "C27", "C25", "Q2"} <= set(assembly["dnp"]))
        self.assertEqual(assembly["overrides"]["R24"]["value_ohm"], 0)
        self.assertEqual(self.opto["converter"]["layout_r24_ohm"], 9760)
        pads = pins(self.opto)
        self.assertNotEqual(pads["R24.1"]["net"], pads["R24.2"]["net"])
        self.assertEqual(pads["R23.1"]["net"], pads["U1.8"]["net"])
        self.assertEqual(pads["R23.2"]["net"], "VAUX")
        self.assertNotEqual(assembly["base_u1"], self.opto["converter"]["guide_bom_u1"])

    def test_both_clamps_return_to_the_winding_supply(self):
        for path, groups in [
            (PSR, ["T1.4 D4.2 R5.2 U1.1 C8.2", "D4.1 D1.1", "D1.2 T1.1 R1.2 C5.2"]),
            (OPTO, ["T1.3 D3.2 Q1.9", "D3.1 C16.2 R4.1", "T1.5 C16.1 R4.2 C6.1"]),
        ]:
            with self.subTest(path=path):
                self.assertTrue(path.is_file())
                board = json.loads(path.read_bytes())
                pads = pins(board)
                nets = []
                for group in groups:
                    net, = {pads[x]["net"] for x in group.split()}
                    nets.append(net)
                self.assertEqual(len(set(nets + [pads["U1.8" if path == PSR else "U1.4"]["net"]])), 4)
                count = 18 if path == PSR else 26
                self.assertEqual(audit_pins(path)["summary"], dict(matched=count, mismatch=0, unresolved=0))

    def test_routes_replay_after_refill(self):
        for path, initial in [(PSR, (3, 0)), (OPTO, (4, 1))]:
            with self.subTest(path=path):
                self.assertTrue(path.is_file())
                data = json.loads(path.read_bytes())
                self.assertEqual(set(data["trials"]), {"base", "refill", "fix", *data["route_changes"]})
                self.assertIn(data["candidate"], data["route_changes"])
                for name, row in data["trials"].items():
                    board = replay(data, name)
                    result = audit(snapshot(json.dumps(board)), CONFIG, True)["summary"]
                    self.assertEqual(row["geometry"], result)
                    self.assertLess(row["readback_max_mm"], .000025)
                    if name == "base":
                        self.assertEqual((result["right"], result["acute"]), initial)
                    if name == data["candidate"]:
                        self.assertEqual((result["right"], result["acute"]), (0, 0))
                        self.assertEqual((result["short_jog"], result["off_axis"]), (0, 0))
                        self.assertLess(result["length_mm"], data["trials"]["base"]["geometry"]["length_mm"])
                        self.assertEqual(row["drc"]["unconnected"], 0)
                        self.assertEqual(row["drc"]["new_vs_fix"], [])
                        self.assertGreater(row["drc"]["error"], 0)

    def test_refill_requires_recovering_pad_nets_or_polygon_clearance(self):
        for data, missing in ((self.psr, 2), (self.opto, 9)):
            self.assertEqual([data["trials"][n]["drc"]["unconnected"] for n in ("base", "refill", "fix")],
                             [0, missing, 0])
        for number, net in self.psr["converter"]["resolved_custom_pads"].items():
            self.assertEqual(pins(self.psr)["L2." + number]["net"], net)
        self.assertFalse(self.opto["trials"]["refill"]["copper"]["all_sources_on_shunt_island"])
        self.assertTrue(self.opto["trials"]["fix"]["copper"]["all_sources_on_shunt_island"])
        self.assertTrue({"Q1.1", "Q1.2", "Q1.3", "R11.1"} <= set(
            self.opto["witness"][self.opto["candidate"]]["islands"]["gtl"]["R12.2"]["contacts"]))

    def test_drill_registration_and_transformer_overlay(self):
        targets = {p["id"]: (p["at_mm"], p["drill_mm"]) for p in self.psr["terminals"] if "drill_mm" in p}
        targets.update({v["id"]: ((v["x_mm"], v["y_mm"]), v["drill_mm"]) for v in self.psr["vias"]})
        self.assertEqual(len(targets), 32)
        for row in self.psr["drill_match"]:
            xy, diameter = targets.pop(row["id"])
            self.assertLess(math.dist(xy, row["xy_mm"]), .0002)
            self.assertLess(abs(diameter - row["diameter_mm"]), .0002)
        self.assertFalse(targets)
        fp = self.psr["maker_footprint"]
        outer_x = fp["datum_center_x_mm"] - fp["inner_gap_mm"] / 2 - fp["land_mm"][0]
        for check in fp["via_checks"]:
            pad = pins(self.psr)[check["pad"]]
            via = next(v for v in self.psr["vias"] if v["id"] == check["via"])
            self.assertLess(abs(pad["at_mm"][1] - via["y_mm"]), min(fp["land_mm"][1], pad["size_mm"][1]) / 2)
            hole_edge = via["x_mm"] + via["drill_mm"] / 2
            self.assertAlmostEqual(pad["at_mm"][0] - pad["size_mm"][0] / 2 - hole_edge,
                                   fp["original_gap_mm"], places=5)
            self.assertAlmostEqual(outer_x - hole_edge, fp["proposed_gap_mm"], places=5)
        self.assertLess(fp["proposed_gap_mm"], 0)
        self.assertFalse(fp["footprint_approved"])

    def test_zero_corners_can_hide_drills_and_hv_clearance_loss(self):
        stages = self.psr["trials"]
        minimum = self.psr["converter"]["clearance_hv_mil"] * .0254
        self.assertEqual(stages["B"]["geometry"]["right"], 0)
        self.assertEqual(plane_land_review(replay(self.psr, "B")), {("V0", "D4.2"), ("V2", "D1.2")})
        for overlap in stages["B"]["aperture_drill_overlap_mm2"].values():
            self.assertGreater(min(overlap), 0)
        self.assertFalse(plane_land_review(replay(self.psr, "H")))
        for code in "ABCDE":
            self.assertLess(stages[code]["copper"]["sw_fb_gap_mm"], minimum)
        self.assertEqual(stages["A"]["drc"]["new_vs_fix"], [])
        self.assertGreaterEqual(stages["H"]["copper"]["sw_fb_gap_mm"], minimum)
        self.assertLess(stages["H"]["copper"]["sw_top_mm2"], stages["fix"]["copper"]["sw_top_mm2"])
        for code in ("fix", "B", "H"):
            p = pins(replay(self.psr, code))
            loop = [p[k]["at_mm"] for k in "T1.4 D4.2 D4.1 D1.1 D1.2 T1.1".split()]
            area = abs(sum(x*v - y*u for (x,y),(u,v) in zip(loop, loop[1:] + loop[:1]))) / 2
            self.assertAlmostEqual(area, stages[code]["copper"]["dz_centers_mm2"], places=5)

    def test_rcd_short_and_thermal_drills_are_independent_of_airwires(self):
        for code in "BC":
            row = self.opto["trials"][code]
            self.assertEqual(row["drc"]["unconnected"], 0)
            self.assertEqual({i["type"] for i in row["drc"]["new_vs_fix"]},
                             {"shorting_items", "solder_mask_bridge"})
            self.assertEqual(row["copper"]["clamp_sw_gap_mm"], 0)
        final = self.opto["candidate"]
        self.assertAlmostEqual(self.opto["trials"][final]["copper"]["clamp_sw_gap_mm"], 1.068)
        overlaps = plane_land_review(replay(self.opto, final))
        thermal = {(v, "D1.3") for v in self.opto["rectifier_thermal_vias"]}
        self.assertEqual(len(thermal), 9)
        self.assertEqual(overlaps, thermal | {("V25", "TP7.1"), ("V26", "TP6.1")})
        self.assertEqual(self.opto.get("test_point_paste_open"), {"V25": False, "V26": False})

    def test_hv_class_minimum_moves_to_another_pair_after_sw_edit(self):
        minimum = self.psr["converter"]["clearance_hv_mil"] * .0254
        hv = set(self.psr["converter"]["hv_nets"])
        self.assertIn("hv_island_scan", self.psr)
        scans = self.psr["hv_island_scan"]
        for stage in ("psr", "fix", *"ABCDEFGH"):
            for layer in ("gtl", "gbl"):
                scan = scans[stage][layer]
                self.assertGreater(scan["pair_count"], 0)
                self.assertGreater(scan["nearest_unassigned_mm"], minimum)
                self.assertAlmostEqual(math.dist(*scan["closest_mm"]), scan["gap_mm"], places=5)
                self.assertTrue(hv.intersection(scan["nets"]))
                if stage == "psr":
                    self.assertLess(abs(scan["gap_mm"] - minimum), .000254)
                elif stage in "ABCDE" and layer == "gtl":
                    self.assertEqual(set(scan["nets"]), {"NetC8_2", "NetR5_1"})
                    self.assertEqual(scan["below_nominal"], 2 if stage == "E" else 1)
                    self.assertLess(scan["gap_mm"], minimum)
                else:
                    self.assertGreaterEqual(scan["gap_mm"], minimum)
                    self.assertEqual(scan["below_nominal"], 0)
        self.assertEqual(set(scans["H"]["gtl"]["nets"]), {"NetC2_1", "NetR4_1"})
        # E starts widening the VIN trace one segment earlier, beside FB.
        e_traces = {r["id"]: r for r in replay(self.psr, "E")["lines"]}
        vin, fb = e_traces["vdiag0"], e_traces["fb0"]
        gap = vin["start_mm"][1] - fb["start_mm"][1] - (vin["width_mm"] + fb["width_mm"]) / 2
        self.assertLess(gap, minimum)
        self.assertAlmostEqual(gap, scans["E"]["gtl"]["vin_fb_mm"], places=5)

    def test_copper_paths_and_layer_returns(self):
        for board in (self.psr, self.opto):
            for name in ("fix", board["candidate"]):
                w = board["witness"][name]
                for path in w["top_paths"].values():
                    pts = path["xy_mm"]
                    length = sum(map(math.dist, pts, pts[1:]))
                    self.assertAlmostEqual(length, path["length_mm"], places=5)
                    self.assertEqual(path["outside_copper_mm"], 0)
                    self.assertGreater(path["centered_strip_mm"], 0)
                self.assertEqual(board["trials"][name]["copper"]["sw_over_bottom_ground_mm2"][1], 0)
                self.assertIn("domains", w)
                for layer, gap in zip(("gtl", "gbl"), board["trials"][name]["copper"]["ground_islands_gap_mm"]):
                    self.assertAlmostEqual(math.dist(*w["domains"][layer]["closest_mm"]), gap, places=5)
        bottom = self.psr["witness"]["H"]["islands"]["gbl"]
        self.assertEqual(bottom["C8.2"]["via_ids"], ["V0"])
        self.assertEqual(bottom["R1.2"]["via_ids"], ["V2"])
        for name in ("fix", "H"):
            for key in ("T1.4 D4.2", "D1.2 T1.1"):
                self.assertGreater(self.psr["witness"][name]["top_chords"][key]["outside_copper_mm"], 0)

    def test_redundant_turn_at_exposed_pad_preserves_ground_copper(self):
        self.assertIn("ep_island_mm2", self.opto)
        areas = self.opto["ep_island_mm2"]
        self.assertGreater(areas["G"], 0)
        self.assertEqual(areas["G"], areas["H"])
        self.assertEqual(self.opto["ep_island_xor_g_h_mm2"], 0)
        for stage in ("G", "H"):
            board = replay(self.opto, stage)
            findings = audit(snapshot(json.dumps(board)), CONFIG, True)["findings"]
            turns = [f for f in findings if f["kind"] == "via_junction" and f["turn_deg"] >= 89.9]
            self.assertEqual([sorted(f["ids"]) for f in turns], [["T437", "T439"]] if stage == "G" else [])
            tracks = {t["id"]: t for t in board["lines"]}
            self.assertEqual("T437" in tracks, stage == "G")
            via = next(v for v in board["vias"] if v["id"] == "V2")
            self.assertEqual(via["net"], pins(board)["U1.13"]["net"])
            self.assertLess(math.dist(tracks["T439"]["end_mm"], (via["x_mm"], via["y_mm"])), .00001)
        top = self.opto["witness"]["H"]["islands"]["gtl"]
        self.assertEqual(areas["H"], top["U1.4"]["area_mm2"])
        self.assertIn("V2", top["U1.4"]["via_ids"])

    def test_remote_pickoff_has_separate_positive_path_and_shared_return(self):
        pickoff = self.opto["vout_pickoff"]
        self.assertIn("bottom_path", pickoff)
        for stage in ("fix", "H"):
            board = replay(self.opto, stage)
            pads = pins(board)
            vias = {v["id"]: (v["x_mm"], v["y_mm"]) for v in board["vias"]}
            traces = {t["id"]: t for t in board["lines"] if t["layer_id"] == 2 and t["net"] == "VOUT"}
            self.assertEqual((pickoff["source"], pickoff["via"], pickoff["dest"]), ("J2.2", "V26", "TP6.1"))
            point = pads["J2.2"]["at_mm"]
            length = 0
            for key in pickoff["bottom_path"]:
                seg = traces.pop(key)
                a, b = sorted((seg["start_mm"], seg["end_mm"]), key=lambda xy: math.dist(xy, point))
                self.assertLess(math.dist(point, a), .00001)
                self.assertAlmostEqual(seg["width_mm"], .2413)
                length += math.dist(a, b)
                point = b
            self.assertFalse(traces)
            self.assertAlmostEqual(length, pickoff["bottom_length_mm"], places=5)
            self.assertLess(math.dist(point, vias["V26"]), .00001)
            self.assertLess(math.dist(point, pads["TP6.1"]["at_mm"]), .00001)
            layers = board["witness"][stage]["islands"]
            top, bottom = layers["gtl"], layers["gbl"]
            self.assertEqual(bottom["V26"]["contacts"], ["J2.2"])
            self.assertEqual(bottom["V26"]["via_ids"], ["V26"])
            self.assertEqual(set(top["R7.2"]["contacts"]), {"TP6.1", "R7.2"})
            self.assertEqual(top["R7.2"]["via_ids"], ["V26"])
            self.assertIn("TP7.1", top["R7.1"]["contacts"])
            self.assertIn("R19.2", top["R7.1"]["contacts"])
            self.assertNotEqual(pads["TP7.1"]["net"], pads["J2.1"]["net"])
            self.assertNotEqual(pads["TP7.1"]["net"], pads["TP6.1"]["net"])
            self.assertIn("J2.2", top["D1.3"]["contacts"])
            self.assertIn("R22.1", top["U3.3"]["contacts"])
            self.assertEqual(top["U3.3"]["via_ids"], ["V28", "V29"])
            self.assertIn("J2.1", bottom["V28"]["contacts"])
            self.assertTrue({"V28", "V29", "V24"} <= set(bottom["V28"]["via_ids"]))
            self.assertIn("V24", top["T1.9"]["via_ids"])

    def test_mask_and_paste_overlap_for_exposed_pads_and_test_points(self):
        for board, key, holes, pasted in (
            (self.psr, "U1.9", range(9, 13), {11, 12}),
            (self.opto, "U1.13", range(3), {0, 1}),
            (self.opto, "D1.3", range(98, 107), set(range(98, 107))),
            (self.opto, "TP6.1", [26], set()),
            (self.opto, "TP7.1", [25], set()),
        ):
            areas = board["witness"]["H"]["drill_mask_paste_mm2"][key]
            self.assertEqual(set(areas), {f"V{i}" for i in holes})
            self.assertEqual({name for name, (_, area) in areas.items() if area > 0}, {f"V{i}" for i in pasted})
            for via in board["vias"]:
                if via["id"] in areas:
                    mask, paste = areas[via["id"]]
                    self.assertAlmostEqual(mask, math.pi * (via["drill_mm"] / 2)**2, delta=mask * .001)
                    self.assertIn(paste, (0, mask))
        maker = self.psr["maker_gerber"]
        self.assertIn("paste_edge_check", maker)
        grid = maker["paste_grid_mm"]
        self.assertAlmostEqual(grid, 25.4 * 1e-5)
        drill = {r["id"]: r for r in self.psr["drill_match"]}
        for name in ("V9", "V10"):
            check = maker["paste_edge_check"][name]
            row = drill[name]
            gap = math.dist(row["xy_mm"], check["nearest_paste_edge_mm"]) - row["diameter_mm"] / 2
            self.assertAlmostEqual(check["drill_to_paste_mm"], gap)
            self.assertLess(gap, 0)
            self.assertLessEqual(abs(gap), grid)
            self.assertLess(abs(check["h_gap_same_drill_mm"]), grid)
            self.assertGreater(check["h_gap_same_drill_mm"], 0)
            self.assertEqual(check["classification"], "near_tangent_review")

    def test_switch_length_between_common_sections_excludes_pad_entry_bias(self):
        self.assertIn("switch_section", self.opto)
        section = self.opto["switch_section"]
        low, high = section["y_mm"]
        self.assertEqual((low, high), (24, 30.5))
        for stage in ("fix", "H"):
            board = replay(self.opto, stage)
            net = pins(board)["D3.2"]["net"]
            total = 0
            for seg in board["lines"]:
                if seg["net"] != net or seg["layer_id"] != 1:
                    continue
                a, b = seg["start_mm"], seg["end_mm"]
                y1, y2 = sorted((a[1], b[1]))
                if y1 == y2:
                    fraction = float(low <= y1 <= high)
                else:
                    fraction = max(0, min(high, y2) - max(low, y1)) / (y2 - y1)
                total += math.dist(a, b) * fraction
            self.assertAlmostEqual(total, section["length_mm"][stage], places=5)
        self.assertAlmostEqual(section["length_mm"]["fix"] - section["length_mm"]["H"], .17894, places=5)

    def test_waveform_readings_are_at_the_published_load_only(self):
        for board, inputs, load, limit in ((self.psr, [24, 48], 1, 95), (self.opto, [18, 24, 36], 4, 100)):
            wf = board["waveform"]
            self.assertEqual([r["vin_v"] for r in wf["rows"]], inputs)
            for r in wf["rows"]:
                self.assertEqual(r["iout_a"], load)
                for point in ("plateau", "peak"):
                    v = (r[point + "_y"] - wf["zero_y"]) * wf["v_div"] / wf["px_y_div"]
                    self.assertAlmostEqual(v, r[point + "_v"], places=3)
                xs = r["edge_x"]
                frequency = 1000 * (len(xs) - 1) * wf["px_x_div"] / ((xs[-1] - xs[0]) * wf["us_div"])
                self.assertAlmostEqual(frequency, r["frequency_khz"], places=3)
                self.assertAlmostEqual(r["peak_v"] + r["peak_to_limit_v"], limit)
                n = wf["nominal_np_ns"]
                self.assertAlmostEqual(r["model_plateau_v"], r["vin_v"] + n*(wf["vout_v"]+wf["assumed_diode_v"]))
                self.assertAlmostEqual(r["model_secondary_reverse_v"], wf["vout_v"] + r["vin_v"]/n)

    def test_leakage_fixture_and_operating_connections_differ(self):
        clamp = self.opto["clamp"]
        self.assertIsNone(clamp["as_built_mpn"])
        self.assertNotEqual(clamp["table_mpn"], clamp["bom_mpn"])
        fixture = clamp["leakage_test_conditions"]
        self.assertIn("750317933r00-spec.pdf", fixture["source"])
        self.assertEqual((fixture["revision"], fixture["cross_check_revision"]), ("00", "6A"))
        self.assertEqual((fixture["winding"], fixture["shorted"]), ([3, 5], [[1, 2], [6, 7, 9, 10]]))
        self.assertEqual((fixture["hz"], fixture["mv"], fixture["mode"]), (100000, 10, "Ls"))
        pads = pins(self.opto)
        self.assertNotEqual(pads["T1.6"]["net"], pads["T1.9"]["net"])
        self.assertNotEqual(pads["T1.1"]["net"], pads["T1.2"]["net"])

    def test_clamp_sensitivity_retains_mismatch(self):
        model = self.opto["clamp"]
        self.assertEqual(model["scope"], "sensitivity_only")
        for row in model["rows"]:
            energy = .5 * row["leakage_nh"] * 1e-9 * model["ipk_a"]**2
            self.assertAlmostEqual(row["energy_uj"], energy * 1e6)
            rate = energy * model["frequency_hz"]
            self.assertAlmostEqual(row["energy_rate_w"], rate)
            vc = row["predicted_cap_v"]
            self.assertAlmostEqual(row["resistor_w"], vc**2 / model["r_ohm"])
            self.assertAlmostEqual(rate, row["resistor_w"] * (1 - model["reflected_v"] / vc))
            self.assertAlmostEqual(row["predicted_drain_v"], vc + model["vin_v"])
            self.assertGreater(row["predicted_drain_v"], self.opto["waveform"]["rows"][0]["peak_v"] + 50)
        dz = self.psr["clamp"]
        self.assertAlmostEqual(dz["energy_rate_w"], .5 * dz["leakage_max_nh"] * 1e-9 * dz["ipk_a"]**2 * dz["frequency_hz"])
        self.assertEqual(dz["remaining_v"], dz["recommended_v"] - dz["vin_v"] - dz["nominal_zener_v"] - dz["assumed_forward_v"])
        self.assertFalse(dz["measured_at_max_vin"])

    def test_ccm_triangle_integrals(self):
        model = self.opto["ccm_estimate"]
        clamp = self.opto["clamp"]
        ratio = self.opto["waveform"]["nominal_np_ns"]
        load = model["output_a"]
        for row in model["rows"]:
            duty = row["duty"]
            self.assertAlmostEqual(row["vin_v"] * duty, clamp["reflected_v"] * (1-duty), places=6)
            ripple = row["vin_v"] * duty / (model["lm_uh"] * 1e-6 * clamp["frequency_hz"])
            peak = row["peak_a"]
            valley = peak - ripple
            self.assertGreater(valley, 0)
            mean = (peak + valley) / 2
            rms2 = (peak**2 + peak * valley + valley**2) / 3
            self.assertAlmostEqual(row["ripple_pp_a"], ripple, places=6)
            self.assertAlmostEqual((1-duty) * ratio * mean, load, places=6)
            self.assertAlmostEqual(row["shunt_w"], model["shunt_ohm"] * duty * rms2)
            self.assertAlmostEqual(row["cin_rms_a"], math.sqrt(duty * rms2 - (duty * mean)**2), places=6)
            self.assertAlmostEqual(row["cout_rms_a"], math.sqrt((1-duty) * ratio**2 * rms2 - load**2), places=6)
