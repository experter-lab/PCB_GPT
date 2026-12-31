"""Regression examples for the project routing review. Coordinates are mil in native records."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit_routes.py"


def record(kind, key, data, ticket=1):
    head = {"type": kind, "ticket": ticket, "id": key}
    return json.dumps(head) + "||" + (json.dumps(data) if data is not None else "") + "|"


def header(doc="PCB", uuid="p", client="1"):
    return record("DOCHEAD", "doc", {"docType": doc, "uuid": uuid, "client": client})


def line(key, a, b, net="A", layer=1, ticket=1):
    return record("LINE", key, dict(netName=net, layerId=layer, width=5,
                  startX=a[0], startY=a[1], endX=b[0], endY=b[1]), ticket)


def board(*rows):
    return "\n".join([header(), record("LAYER", '["LAYER",1]', {"layerType": "TOP"}),
                      record("LAYER", 2, {"layerType": "BOTTOM"}), *rows]).removesuffix("|")


class Review(unittest.TestCase):
    def run_file(self, data, code=0, suffix=".epcb2"):
        self.assertTrue(SCRIPT.is_file(), "native PCB review command is missing")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / ("sample" + suffix)
            if suffix == ".zip":
                with ZipFile(src, "w") as archive:
                    for name, value in data.items():
                        archive.writestr(name, value)
            else:
                src.write_text(data, encoding="utf-8")
            result = subprocess.run([sys.executable, "-X", "utf8", "-B", str(SCRIPT), str(src)],
                                    capture_output=True, encoding="utf-8")
            self.assertEqual(result.returncode, code, result.stderr or result.stdout[:500])
            if code != 2:
                return json.loads(result.stdout)
            self.assertNotIn("Traceback", result.stderr)

    def test_right_angle_reversed_record_and_location(self):
        r = self.run_file(board(line("a", (0, 0), (100, 0)), line("b", (100, 90), (100, 0))), 1)
        f = r["findings"][0]
        self.assertEqual((f["kind"], f["layer"], f["net"], f["at_mm"]), ("right", 1, "A", [2.54, 0]))
        self.assertEqual(sorted(f["ids"]), ["a", "b"])

    def test_diagonal_right_and_acute_return(self):
        for end, kind in [((0, 200), "right"), ((0, 100), "acute")]:
            with self.subTest(end=end):
                r = self.run_file(board(line("a", (0, 0), (100, 100)), line("b", (100, 100), end)), 1)
                self.assertEqual(r["findings"][0]["kind"], kind)

    def test_vertical_chamfer_other_layers_nets_and_gaps(self):
        r = self.run_file(board(line("a", (0, 0), (0, 50)), line("b", (0, 50), (50, 100)),
                                line("c", (50, 100), (100, 100)), line("d", (0, 0), (90, 0), layer=2),
                                line("e", (0, 0), (45, 0), net="B"),
                                line("f", (100.0001, 100), (100, 160))))
        self.assertEqual(r["nets"]["A"]["bends"], 2)
        self.assertEqual(r["summary"]["right"], 0)

    def test_t_junction_both_split_and_unsplit(self):
        for stem in [[line("a", (0, 0), (200, 0))],
                     [line("a", (0, 0), (100, 0)), line("b", (100, 0), (200, 0))]]:
            r = self.run_file(board(*stem, line("c", (100, 0), (100, 90))))
            self.assertEqual(r["summary"]["branch"], 1)
            self.assertEqual(r["summary"]["right"], 0)

    def test_via_junction_is_a_review(self):
        via = record("VIA", "v", dict(netName="A", centerX=100, centerY=0, viaDiameter=20))
        r = self.run_file(board(line("a", (0, 0), (100, 0)), line("b", (100, 0), (100, 90)), via))
        self.assertEqual(r["summary"]["via_junction"], 1)

    def test_snapshot_blind_and_buried_vias_only_cover_their_physical_layers(self):
        # Same projection as a bend, on a different layer pair.
        via = dict(id="v", net="A", x_mm=1, y_mm=0, diameter_mm=.2)
        doc = dict(schema_version="1.0", metadata=dict(physical_layers=["TOP", "Mid1", "Mid2", "BOT"]),
                   vias=[via], lines=[])
        for layer in range(1, 5):
            for end in ([0, 0], [1, 1]):
                doc["lines"].append(dict(id=str(len(doc["lines"])), net="A", layer_id=layer,
                                         start_mm=[1, 0], end_mm=end, width_mm=.1))
        for span, outside in [([1, 2], {3, 4}), ([2, 3], {1, 4}), ([4, 2], {1})]:
            with self.subTest(span=span):
                via["span"] = span
                result = self.run_file(json.dumps(doc), 1, ".json")
                self.assertEqual({i["layer"] for i in result["findings"] if i["kind"] == "right"},
                                 outside)
                self.assertEqual(result["summary"]["via_junction"], 4 - len(outside))
        for span in ([1, 5], [0, 2], [2, 2], [1, True], [1], "14"):
            with self.subTest(invalid=span):
                via["span"] = span
                self.run_file(json.dumps(doc), 2, ".json")
        via["span"] = [1, 2]
        doc["lines"][0]["layer_id"] = 15  # A native Inner1 ID in a physical 1..4 snapshot.
        self.run_file(json.dumps(doc), 2, ".json")
        doc["lines"][0]["layer_id"] = 1
        del doc["metadata"]
        self.run_file(json.dumps(doc), 2, ".json")

    def test_snapshot_drilled_span_can_have_missing_inner_lands(self):
        # CKAA var1 has eight through vias with flashes on the outside only.
        via = dict(id="v", net="A", x_mm=1, y_mm=0, diameter_mm=.5, span=[1, 4],
                   pad_layers=[1, 4])
        doc = dict(schema_version="1.0", metadata=dict(physical_layers=["TOP", "G1", "G2", "BOT"]),
                   vias=[via], lines=[])
        for layer in (1, 2, 3, 4):
            for end in ([0, 0], [1, 1]):
                doc["lines"].append(dict(id=str(len(doc["lines"])), net="A", layer_id=layer,
                                         start_mm=[1, 0], end_mm=end, width_mm=.1))
        report = self.run_file(json.dumps(doc), 1, ".json")
        self.assertEqual({i["layer"] for i in report["findings"] if i["kind"] == "right"}, {2, 3})
        self.assertEqual(report["summary"]["via_junction"], 2)

        via["span"] = [1, 2]
        for layers in ([1, 3], [True, 2], [1, 1], "12", None):
            with self.subTest(pad_layers=layers):
                via["pad_layers"] = layers
                self.run_file(json.dumps(doc), 2, ".json")
        via["pad_layers"] = [1, 2]
        del via["span"]
        self.run_file(json.dumps(doc), 2, ".json")

    def test_named_v3_via_without_layer_pair_retains_bend_and_reports_rule(self):
        via = record("VIA", "v", dict(netName="A", centerX=100, centerY=0, viaDiameter=20,
                                       ruleName="HDI-a", viaType="NORMAL", unusedInnerLayers=[]))
        r = self.run_file(board(record("LAYER", 15, {"layerType": "SIGNAL"}),
                                line("a", (0, 0), (100, 0), layer=2),
                                line("b", (100, 0), (50, 50), layer=2), via), 1)
        self.assertEqual(r["summary"]["acute"], 1)
        self.assertEqual(r["coverage"], "partial")
        self.assertEqual(r.get("unresolved_via_rules"), [dict(id="v", net="A", rule_name="HDI-a",
                                                              at_mm=[2.54, 0])])

    def test_omitted_inner_pad_and_unresolved_span_cannot_bridge_a_detour(self):
        pins = [record("PAD_NET", str(i), {"padNet": "A"}) for i in (1, 2)]
        for name, omitted in (("HDI-a", []), ("", [15])):
            with self.subTest(name=name, omitted=omitted):
                via = record("VIA", "v", dict(netName="A", centerX=100, centerY=0, viaDiameter=20,
                                               ruleName=name, unusedInnerLayers=omitted))
                result = self.run_file(board(*pins, record("LAYER", 15, {"layerType": "SIGNAL"}),
                                             line("a", (0, 0), (100, 0)),
                                             line("b", (100, 0), (50, 50), layer=15), via))
                self.assertNotIn("detour_ratio", result["nets"]["A"])

    def test_surface_pad_screen_keeps_alarm_and_checks_every_drill_against_each_land(self):
        doc = dict(schema_version="1.0", metadata=dict(physical_layers=["TOP", "G1", "G2", "BOT"],
                                                      terminal_geometry="axis_aligned_mm"),
                   terminals=[dict(ref="U1", pad="E7", net="A", layer_id=1, at_mm=[0, 0],
                                   shape="C", size_mm=[.2, .2]),
                              dict(ref="U1", pad="E8", net="B", layer_id=1, at_mm=[.35, 0],
                                   shape="R", size_mm=[.2, .25]),
                              dict(ref="U2", pad="1", net="A", layer_id=4, at_mm=[0, 0],
                                   shape="C", size_mm=[.2, .2])],
                   lines=[dict(id=str(i), net="A", layer_id=1, start_mm=[0, 0], end_mm=end,
                               width_mm=.1) for i, end in enumerate([[0, 1], [1, 0]])],
                   vias=[dict(id="blind", net="B", x_mm=.15, y_mm=0, diameter_mm=.43,
                              drill_mm=.25, span=[1, 2]),
                         dict(id="buried", net="A", x_mm=0, y_mm=0, diameter_mm=.3,
                              drill_mm=.15, span=[2, 3])])
        r = self.run_file(json.dumps(doc), 1, ".json")
        self.assertEqual(r["summary"]["right"], 1)
        self.assertEqual(r["findings"][0]["land_context"], [{"pad": "U1.E7", "margin_mm": .05}])
        pairs = r["surface_review"]["drill_pad_pairs"]
        self.assertEqual([(p["via"], p["pad"], p["pad_net"]) for p in pairs],
                         [("blind", "U1.E7", "A"), ("blind", "U1.E8", "B")])
        self.assertTrue(all(not p["center_in_pad"] for p in pairs))
        doc["vias"][0].pop("drill_mm")
        self.assertEqual(self.run_file(json.dumps(doc), 1, ".json")["surface_review"]["checked_vias"], 1)
        doc["terminals"][0]["size_mm"] = [.2, .3]  # A circle needs a single diameter.
        self.run_file(json.dumps(doc), 2, ".json")

    def test_log_scope_ticket_client_and_deleted_line(self):
        src = board(line("a", (0, 0), (100, 0)), record("LINE", "b", None, 4),
                    line("b", (100, 0), (100, 90), ticket=3),
                    header(client="2"), line("a", (100, 0), (220, 0)),
                    header("FOOTPRINT"), line("a", (0, 0), (90, 0)))
        r = self.run_file({"a.epcb2": src, "page.esch2": "ignored"}, suffix=".zip")
        self.assertEqual(r["summary"]["length_mm"], 2.54)
        self.assertEqual(r["summary"]["lines"], 1)

    def test_bent_path_between_two_pads_linked_by_via(self):
        pins = [record("PAD_NET", str(i), {"padNet": "A"}) for i in (1, 2)]
        rows = [line("a", (0, 0), (100, 100)), line("b", (100, 100), (100, 200)),
                record("VIA", "v", dict(netName="A", centerX=100, centerY=200, viaDiameter=10)),
                line("c", (100, 200), (0, 100), layer=2)]
        r = self.run_file(board(*pins, *rows))
        self.assertAlmostEqual(r["nets"]["A"]["detour_ratio"], 3.8284, places=3)
        self.assertEqual(r["summary"]["detour"], 1)
        multi = self.run_file(board(*pins, *rows, record("PAD_NET", "3", {"padNet": "A"})))
        self.assertNotIn("detour_ratio", multi["nets"]["A"])

    def test_collinear_split_is_not_an_extra_bend_or_short_jog(self):
        r = self.run_file(board(line("a", (0, 0), (2, 0)), line("b", (2, 0), (100, 0))))
        self.assertEqual(r["nets"]["A"]["bends"], 0)
        self.assertEqual(r["summary"]["short_jog"], 0)

    def test_many_vias_still_reviewed_if_length_estimate_unavailable(self):
        pads = [record("PAD_NET", str(i), {"padNet": "A"}) for i in (1, 2)]
        vias = [record("VIA", str(x), dict(netName="A", centerX=x, centerY=0, viaDiameter=10))
                for x in (20, 40, 60)]
        r = self.run_file(board(*pads, *vias, line("a", (0, 0), (100, 0))))
        self.assertNotIn("detour_ratio", r["nets"]["A"])
        self.assertEqual(r["summary"]["many_vias"], 1)

    def test_loop_detached_from_two_pad_line_cannot_be_scored(self):
        pads = [record("PAD_NET", str(i), {"padNet": "A"}) for i in (1, 2)]
        vertices = [(0, 10), (20, 10), (30, 20), (30, 40), (20, 50), (0, 50),
                    (-10, 40), (-10, 20), (0, 10)]
        loop = [line(str(i), a, b) for i, (a, b) in enumerate(zip(vertices, vertices[1:]))]
        r = self.run_file(board(*pads, *loop, line("a", (0, 0), (100, 0))))
        self.assertNotIn("detour_ratio", r["nets"]["A"])

    def test_incomplete_earlier_document_is_not_a_valid_board(self):
        good = board(line("a", (0, 0), (100, 0)))
        self.run_file('{"type":"LINE","id":"lost","ticket":1}||{}|\n' + good, 2)
        self.run_file(good + '\n[]||{}|', 2)
        self.run_file(good + '\n' + record("LINE", "x", []), 2)

    def test_real_archived_versions_when_available(self):
        root = SCRIPT.parents[3] / "research/upstream/lceda-layout-skill/cases"
        initial = root / "case1_dual_foc_6layer/expected/board.json"
        later = root / "case4_foc_board2/input/FOC_LL_Board2.zip"
        if not initial.exists() or not later.exists():
            self.skipTest("local case archive is optional")
        for src, code, counts in [(initial, 1, (1834, 24, 5)), (later, 0, (1352, 0, 0))]:
            result = subprocess.run([sys.executable, "-X", "utf8", "-B", str(SCRIPT), str(src)],
                                    capture_output=True, encoding="utf-8")
            self.assertEqual(result.returncode, code, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(tuple(report["summary"][k] for k in ("lines", "right", "acute")), counts)
        self.assertAlmostEqual(report["nets"]["LED_1"]["detour_ratio"], 6.24919, places=4)
        self.assertEqual(report["summary"]["detour_eligible"], 41)
        self.assertEqual(report["summary"]["many_vias"], 9)
        jogs = [item for item in report["findings"] if item["kind"] == "short_jog"]
        self.assertCountEqual([item["outer_turn_deg"] for item in jogs], [90] * 10 + [0] * 2)
        self.assertCountEqual([item["net"] for item in jogs if item["outer_turn_deg"] == 0],
                              ["5V", "M1_SHUNT_A"])

    def test_short_cut_back_warns_even_when_corners_are_45(self):
        r = self.run_file(board(line("a", (0, 0), (20, 0)), line("b", (20, 0), (21, 1)),
                                line("c", (21, 1), (21, 50))))
        self.assertEqual(r["summary"]["short_jog"], 1)
        self.assertEqual(r["findings"][0]["outer_turn_deg"], 90)

    def test_short_jog_parallel_offset_or_doubled_back_with_reversed_records(self):
        for end, angle in [((50, 1), 0), ((0, 1), 180)]:
            with self.subTest(end=end):
                result = self.run_file(board(line("a", (20, 0), (0, 0)),
                                             line("b", (21, 1), (20, 0)),
                                             line("c", end, (21, 1))), 1 if angle == 180 else 0)
                jog, = [item for item in result["findings"] if item["kind"] == "short_jog"]
                self.assertEqual(jog["outer_turn_deg"], angle)
                self.assertCountEqual(jog["neighbor_ids"], ["a", "c"])

    def test_jog_at_via_retains_manual_review(self):
        via = record("VIA", "v", dict(netName="A", centerX=20, centerY=0, viaDiameter=10))
        result = self.run_file(board(line("a", (0, 0), (20, 0)), line("b", (20, 0), (21, 1)),
                                     line("c", (21, 1), (50, 1)), via))
        self.assertEqual(result["summary"]["via_junction"], 2)
        jog, = [item for item in result["findings"] if item["kind"] == "short_jog"]
        self.assertIsNone(jog["outer_turn_deg"])

    def test_snapshot_mm_and_off_axis(self):
        data = {"schema_version": "1.0", "lines": [dict(id="a", net="A", layer_id=1,
                start_mm=[0, 0], end_mm=[3, 4], width_mm=.2)], "vias": []}
        r = self.run_file(json.dumps(data), suffix=".json")
        self.assertEqual((r["summary"]["length_mm"], r["summary"]["off_axis"]), (5, 1))

    def test_unmeasured_arcs_visible(self):
        r = self.run_file(board(line("a", (0, 0), (100, 0)),
                                record("ARC", "arc", {"netName": "A", "layerId": 1})))
        self.assertEqual(r["summary"]["curves"], 1)
        self.assertEqual(r["coverage"], "partial")

    def test_reject_empty_corrupt_ambiguous_and_unknown(self):
        good = line("a", (0, 0), (100, 0))
        for src in [board(), board(good, "broken"), board(good, header(uuid="other")),
                    board(good, record("DELETE_DOC", "d", {"isDelete": True})),
                    board(line("a", (0, 0), (0, 0))), board(line("a", (0, 0), (float("nan"), 1))),
                    board(line("a", (0, 0), (1, 1), layer=16))]:
            self.run_file(src, 2)
        self.run_file({"1.epcb2": board(good), "2.epcb2": board(good)}, 2, ".zip")
        self.run_file('{"lines": []}', 2, ".json")
        bad_via = dict(schema_version="1.0", metadata=dict(physical_layers=["TOP", "BOT"]),
                       lines=[], vias=[["span"]])
        self.run_file(json.dumps(bad_via), 2, ".json")


if __name__ == "__main__":
    unittest.main()
