"""Replay ADC placement, assembly, filter and sampling checks from the two TI studies."""
from itertools import product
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
RTD = DATA / "tipd120-adc.json"
WIDE = DATA / "dc105a-adc.json"


def replay(board, name):
    changes = board["route_changes"].get(name, {})
    if "same_geometry_as" in changes:
        changes = board["route_changes"][changes["same_geometry_as"]]
    tracks = {t["id"]: t for t in board["lines"] if t["id"] not in changes.get("removed", [])}
    tracks.update({t["id"]: t for t in changes.get("edited", [])})
    pads = []
    for pad in board["terminals"]:
        key = pad["ref"] + "." + pad["pad"]
        xy = changes.get("moved", {}).get(key, pad["at_mm"])
        pads.append(dict(pad, at_mm=xy))
    return dict(board, lines=list(tracks.values()), terminals=pads)


def cm_gain(row, signs):
    """Common-mode excitation of both Thevenin sources, ideal local return."""
    rp, rn, cp, cn, cd = signs
    r1 = row["series_ohm"] * (1 + rp * row["r_tol"]) + row["extra_source_p_ohm"]
    r2 = row["series_ohm"] * (1 + rn * row["r_tol"])
    c1 = row["cm_f"] * (1 + cp * row["c_tol"])
    c2 = row["cm_f"] * (1 + cn * row["c_tol"])
    bridge = row["diff_f"] * (1 + cd * row["c_tol"])
    s = 2j * math.pi * row["f_hz"]
    det = (1 + s * r1 * (c1 + bridge)) * (1 + s * r2 * (c2 + bridge))
    det -= s**2 * r1 * r2 * bridge**2
    return abs(s * (r2 * c2 - r1 * c1) / det)


def rtd_response(frequency, rtd):
    """Reduce each symmetric RC pair to common and differential admittances."""
    s = 2j * math.pi * frequency

    def pair(resistance, common_cap, bridge_cap):
        diff_cap = common_cap + 2 * bridge_cap
        common = s * common_cap / (1 + s * resistance * common_cap)
        gain = 1 / (1 + s * resistance * diff_cap)
        differential = s * diff_cap * gain
        return (common + differential) / 2, (common - differential) / 2, gain

    own, mutual, input_gain = pair(9090, 3.3e-9, 33e-9)
    ref_load, _, ref_gain = pair(20000, 1.5e-9, 15e-9)
    # One ampere of AC excitation at the high terminal. The low terminal
    # shares the 820-ohm return and the reference filter's positive input.
    diagonal_p = 1 / rtd + own
    diagonal_n = diagonal_p + 1 / 820 + ref_load
    cross = mutual - 1 / rtd
    determinant = diagonal_p * diagonal_n - cross**2
    vp = diagonal_n / determinant
    vn = -cross / determinant
    return abs((vp - vn) * input_gain / rtd), abs(vn * ref_gain / 820)


class AdcEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rtd = json.loads(RTD.read_bytes())
        cls.wide = json.loads(WIDE.read_bytes())
        cls.stages = {t["name"]: t for t in cls.rtd["trials"]}

    def test_reference_load_depends_on_device(self):
        rules = {r["id"]: r for r in CONFIG["rules"]}
        rule = rules["ANA-ADC-001"]
        self.assertEqual(rule["status"], "conditional")
        self.assertEqual(rule["parameters"]["reference_examples"], {
            "ADS1247": "buffered_ratiometric",
            "ADS127L11": "switched_capacitor_optional_refp_precharge",
        })

    def test_pin_groups_and_assembly(self):
        for path, count in [(RTD, 9), (WIDE, 20)]:
            self.assertEqual(audit_pins(path)["summary"], dict(matched=count, mismatch=0, unresolved=0))
        pop = self.wide["population"]
        self.assertTrue({"U4", "U6", "R2", "R4", "R90", "R92"} <= set(pop["fitted"]))
        self.assertTrue({"R35", "R56", "R89", "R93"} <= set(pop["dnp"]))
        self.assertFalse(set(pop["fitted"]) & set(pop["dnp"]))

    def test_nc_registration(self):
        for board, count, tolerance in [(self.rtd, 78, .002), (self.wide, 264, .001)]:
            regs = board["registration"]
            self.assertEqual(len(regs), count)
            self.assertEqual({r["nc_index"] for r in regs}, set(range(count)))
            for r in regs:
                self.assertLess(math.dist(r["board_xy_d_mm"], r["nc_xy_d_mm"]), tolerance)
        self.assertEqual(sum(r["plated"] for r in self.wide["registration"]), 260)

    def test_trial_geometry_and_gaps(self):
        self.assertEqual(list(self.stages), ["base", *"ABCDEFGHI"])
        for name, stage in self.stages.items():
            board = replay(self.rtd, name)
            result = audit(snapshot(json.dumps(board)), CONFIG, True)
            self.assertEqual(result["summary"], stage["audit"])
            self.assertAlmostEqual(stage["readback_length_mm"], stage["audit"]["length_mm"], delta=.001)
            self.assertEqual(stage["drc"]["unconnected"], 0)
            pins = {p["ref"] + "." + p["pad"]: p["at_mm"] for p in board["terminals"]}
            for k, dims in stage["capacitors"].items():
                self.assertAlmostEqual(math.dist(pins[k], pins[dims["adc"]]), dims["centre_mm"], places=5)
        self.assertEqual(self.stages["base"]["audit"]["right"], 6)
        final = self.stages["I"]["audit"]
        self.assertEqual((final["right"], final["acute"], final["short_jog"]), (0, 0, 1))
        self.assertLess(self.stages["B"]["top"]["J3.1"]["nearest_other_island_mm"], .1778)
        self.assertGreater(self.stages["I"]["top"]["J3.1"]["nearest_other_island_mm"], .2)
        self.assertGreater(self.stages["I"]["drc"]["error"], 0)

    def test_force_sense_junction_and_nearby_digital_clearance(self):
        for name in ("base", "A", "B", "I"):
            stage = self.stages[name]
            for pad in ("J3.1", "J3.2"):
                self.assertEqual(stage["split_probe"][pad]["connected_outside_land"], name in ("base", "A"))
        self.assertLess(self.stages["A"]["u2_5_to_6_mm"], .1778)
        self.assertGreater(self.stages["I"]["u2_5_to_6_mm"], .2)

    def test_refill_return_islands(self):
        source = self.rtd["source_copper"]["returns_to_common_bottom"]
        filled = self.stages["base"]["returns_to_common_bottom"]
        self.assertEqual(source["C14.1"]["top_area_mm2"], source["C16.1"]["top_area_mm2"])
        for pad, via in [("C14.1", "V5"), ("C16.1", "V12")]:
            self.assertEqual(filled[pad]["nearest_via"], via)
            self.assertEqual(filled[pad]["via_count"], 1)

    def test_strokes_and_refn_dnp_branch(self):
        lines = {t["id"]: t for t in self.wide["lines"]}
        for net, paths in self.wide["paths"].items():
            for path in paths.values():
                traces = [lines[key] for key in path["segments"]]
                self.assertEqual({t["net"] for t in traces}, {net})
                length = sum(math.dist(t["start_mm"], t["end_mm"]) for t in traces)
                self.assertAlmostEqual(length, path["length_mm"], places=6)
        branch = self.wide["paths"]["REFN"]
        span = sum(branch[k]["length_mm"] for k in ("R4_to_via", "bottom_to_TP2", "TP2_to_R56"))
        self.assertAlmostEqual(span, 10.19296, places=4)
        holes = {p["id"] for p in self.wide["registration"] if p["net"] == "REFN"}
        self.assertEqual(holes, {"I733", "I734"})
        self.assertEqual(self.wide["inner_layers"]["2"]["avss_component_holes"], 60)

    def test_filter_imbalance_and_source_impedance(self):
        for model in [self.rtd["model"], self.wide["model"]]:
            for row in model["cm"]:
                self.assertAlmostEqual(cm_gain(row, [0] * 5), row["nominal_v_per_v"], places=11)
                worst = max(cm_gain(row, values) for values in product((-1, 1), repeat=5))
                self.assertAlmostEqual(worst, row["max_of_32_v_per_v"], places=11)
                self.assertAlmostEqual(worst * 1e4, row["uv_at_10mv"], places=5)
        matched, extra = self.wide["model"]["cm"]
        self.assertEqual(matched["nominal_v_per_v"], 0)
        self.assertGreater(extra["uv_at_10mv"], matched["uv_at_10mv"])

    def test_rtd_and_reference_share_the_return_node(self):
        for row in self.rtd["model"]["poles"]:
            for output, frequency in enumerate(row["half_power_hz"]):
                amplitude = rtd_response(frequency, row["rtd_ohm"])[output]
                self.assertAlmostEqual(amplitude**2, .5, places=8)
        for output, frequency in enumerate((246.590, 246.626)):
            amplitude = rtd_response(frequency, 390.48)[output]
            self.assertAlmostEqual(20 * math.log10(amplitude), -3, places=4)

    def test_current_swap_and_noise(self):
        guide = self.rtd["model"]["guide"]
        self.assertAlmostEqual(guide["peak_to_peak_uv"] / (2 * guide["drive_ma"]), 1.725)
        case = self.rtd["model"]["idac_example"]
        ip, inn = case["ip_ma"], case["inn_ma"]
        rtd = case["rtd_ohm"]
        plus = rtd + case["lead_p_ohm"]
        minus = case["lead_n_ohm"]
        errors = [2 * (i * plus - j * minus) / (i + j) - rtd for i, j in [(ip, inn), (inn, ip)]]
        self.assertAlmostEqual(sum(errors) / 2, .01)
        self.assertLess(errors[0], -.28)
        self.assertGreater(errors[1], .30)

    def test_sampling_time_and_error_allocation(self):
        model = self.wide["model"]
        ratio = model["example"]["start_ppm"] / model["example"]["goal_ppm"]
        for row in model["timing"]:
            self.assertEqual(row["fmod_mhz"], row["fclk_mhz"] / 2)
            self.assertAlmostEqual(row["phase_ns"], 500 / row["fmod_mhz"])
            self.assertEqual(row["fine_ns"], row["phase_ns"] / 2)
            for window, limit in zip((row["phase_ns"], row["fine_ns"]), row["example_max_tau_ns"]):
                self.assertAlmostEqual(math.exp(-window / limit), 1 / ratio, places=9)
