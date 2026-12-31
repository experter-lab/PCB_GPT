"""Pin intent from explicit groups, before routing or from a partial board snapshot."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from test_routes import header, record

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "research/notes/measurements"
SCRIPT = Path(__file__).resolve().parents[1] / "scripts/audit_pins.py"


def component(key, ref):
    return [record("COMPONENT", key, {}),
            record("ATTR", key + "-name", dict(parentId=key, key="Designator", value=ref))]


def pad(pin, land, net, ticket=1):
    key = json.dumps(["PAD_NET", "a", pin, land])
    return record("PAD_NET", key, None if net is None else {"padNet": net}, ticket)


def rule(*pins, relation="same_net"):
    return dict(id="pair", relation=relation, pins=list(pins))


class PinChecks(unittest.TestCase):
    def cli(self, board, checks=None, code=0):
        cmd = [sys.executable, "-X", "utf8", "-B", str(SCRIPT), str(board)]
        if checks:
            cmd.extend(["--checks", str(checks)])
        result = subprocess.run(cmd, capture_output=True, encoding="utf-8")
        self.assertEqual(result.returncode, code, result.stderr)
        if code == 2:
            self.assertNotIn("Traceback", result.stderr)
            self.assertIn("Cannot audit", result.stderr)
            return
        return json.loads(result.stdout)

    def native(self, rows, checks, code=0):
        with tempfile.TemporaryDirectory() as tmp:
            board = Path(tmp) / "project.zip"
            config = Path(tmp) / "pins.json"
            with ZipFile(board, "w") as z:
                z.writestr("pcbs/test.epcb2", "\n".join([header(), *component("a", "J1"), *rows]))
            config.write_text(json.dumps({"pin_checks": checks}), encoding="utf-8")
            return self.cli(board, config, code)

    def test_two_native_representations_and_route_free_board(self):
        rows = [pad("1", "e1", "RF"), pad("2", "e2", "GND"), pad("2", "e3", "GND"),
                *component("b", "C1"),
                record("PAD_NET", "b", dict(padNum="1", padId="e5", padNet="RF")),
                record("PAD_NET", "b", dict(padNum="2", padNet="GND"))]
        checks = [rule("J1.1", "C1.1"), dict(rule("J1.2", "C1.2"), id="ground")]
        result = self.native(rows, checks)
        self.assertEqual(result["summary"], dict(matched=2, mismatch=0, unresolved=0))
        self.assertEqual(result["results"][1]["pins"]["J1.2"], ["GND", "GND"])

    def test_deletion_and_later_ticket_exclude_stale_evidence(self):
        rows = [pad("1", "e1", "old"), pad("1", "e1", "new", 4), pad("2", "e2", "new")]
        self.native(rows, [rule("J1.1", "J1.2")])
        for deletion in [pad("2", "e2", None, 5), record("COMPONENT", "a", None, 5),
                         record("ATTR", "a-name", None, 5)]:
            r = self.native(rows + [deletion], [rule("J1.1", "J1.2")], 1)
            self.assertEqual(r["summary"]["unresolved"], 1)

    def test_empty_missing_conflict_or_ambiguous_designator_never_matches(self):
        pins = [pad("1", "e1", "GND"), pad("2", "e2", "GND")]
        for extra in [[pad("1", "e3", "")], [pad("1", "e3", "AGND")], component("b", "J1")]:
            r = self.native(pins + extra, [rule("J1.1", "J1.2")], 1)
            self.assertEqual(r["summary"]["unresolved"], 1)
        r = self.native(pins, [rule("J1.1", "J1.3", relation="different_net")], 1)
        self.assertEqual(r["results"][0]["pins"]["J1.3"], [])

    def test_different_net_means_pairwise_distinct(self):
        rows = [pad("1", "e1", "X"), pad("2", "e2", "Y"), pad("3", "e3", "X")]
        r = self.native(rows, [rule("J1.1", "J1.2", "J1.3", relation="different_net")], 1)
        self.assertEqual(r["summary"]["mismatch"], 1)

    def test_component_only_tombstone_invalidates_old_pad_map(self):
        rows = [record("PAD_NET", "a", dict(padNum="1", padId="e1", padNet="RF")),
                record("PAD_NET", "a", dict(padNum="2", padId="e2", padNet="RF")),
                record("PAD_NET", "a", None, 2), pad("1", "e1", "RF", 3)]
        result = self.native(rows, [rule("J1.1", "J1.2")], 1)
        self.assertEqual(result["results"][0]["unresolved_pins"], ["J1.2"])

    def test_invalid_pad_identity_does_not_override_header_or_combine_designators(self):
        key = json.dumps(["PAD_NET", "a", "1", "e1"])
        self.native([record("PAD_NET", key, dict(padNum="3", padNet="RF"))],
                    [rule("J1.1", "J1.2")], 2)
        self.native([record("PAD_NET", "a", dict(padNum=True, padNet="RF"))],
                    [rule("J1.1", "J1.2")], 2)

    def test_pixhawk_excluded_parts_still_have_copper_connections(self):
        result = self.cli(DATA / "pixhawk-imu.json")
        self.assertEqual(result["summary"], dict(matched=6, mismatch=0, unresolved=0))
        self.assertEqual(result["physical_pads"], 19)
        clock, = [row for row in result["results"] if row["id"] == "SPI_INT_SCK"]
        self.assertEqual(len(clock["pins"]), 7)
        self.assertEqual(clock["pins"]["X503.10"], ["SPI_INT_SCK"])

    def test_invalid_rules_and_deleted_pcb(self):
        for bad in [[], [rule("J1.1")], [rule("J1.1", "J1.1")], [rule("J1.1", "J1.2", relation="any")],
                    [rule("J1.1", "J1.2")] * 2]:
            self.native([], bad, 2)
        self.native([record("DELETE_DOC", "p", {"isDelete": True})], [rule("J1.1", "J1.2")], 2)

    def test_rf_switch_keeps_separate_board_nets_and_four_ground_lands(self):
        r = self.cli(DATA / "pca10056-rf.json")
        self.assertEqual(r["summary"]["matched"], 5)
        checks = {x["id"]: x["pins"] for x in r["results"]}
        self.assertEqual(checks["separate-copper"]["J1.2"], ["GND"] * 4)
        self.assertEqual(checks["separate-copper"]["J1.1"], ["RF"])
        self.assertEqual(checks["separate-copper"]["J1.3"], ["ANT"])

    def test_vesc_second_low_side_pull_down_is_cross_phase(self):
        r = self.cli(DATA / "vesc-gate-loops.json", code=1)
        self.assertEqual(r["summary"], dict(matched=44, mismatch=1, unresolved=0))
        issue, = [x for x in r["results"] if x["status"] == "mismatch"]
        self.assertEqual(issue["id"], "pull-down-L_B")
        self.assertEqual(issue["pins"], {"R36.1": ["/Mosfet driver/H1_LOW"],
                                         "Q4.S": ["GND"] * 5, "U3.39": ["GND"]})

    def test_foc_board2_physical_input_when_archived(self):
        src = ROOT / "research/upstream/lceda-layout-skill/cases/case4_foc_board2/input/FOC_LL_Board2.zip"
        if not src.exists():
            self.skipTest("local Board2 archive is optional")
        config = DATA / "foc-board2-pins.json"
        r = self.cli(src, config)
        self.assertEqual(r["input_sha256"], json.loads(config.read_bytes())["reference_sha256"])
        self.assertEqual(r["summary"]["matched"], 11)
        self.assertEqual((r["physical_pads"], r["logical_pins"], r["empty_pads"]), (491, 488, 31))
