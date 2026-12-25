"""Read a single EasyEDA PCB log or a v1 board.json snapshot, in millimetres."""
from collections import Counter
from dataclasses import dataclass, field
import json
import math
from pathlib import Path
from zipfile import ZipFile

MIL = 0.0254
COPPER = {"TOP", "BOTTOM", "SIGNAL", "PLANE"}
KINDS = {"LINE", "ARC", "CARC", "VIA", "PAD_NET", "LAYER", "DELETE_DOC",
         "POUR", "FILL", "POLY", "PAD"}
Point = tuple[float, float]


@dataclass(frozen=True)
class Line:
    id: str
    net: str
    layer: int
    a: Point
    b: Point
    width: float

    @property
    def length(self):
        return math.dist(self.a, self.b)


@dataclass(frozen=True)
class Via:
    id: str
    net: str
    center: Point
    diameter: float


@dataclass
class Board:
    lines: list[Line] = field(default_factory=list)
    vias: list[Via] = field(default_factory=list)
    pads: Counter = field(default_factory=Counter)
    curves: Counter = field(default_factory=Counter)
    other_copper: set = field(default_factory=set)
    unassigned: int = 0


def number(x):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError(f"invalid dimension {x!r}")
    return x


def point(coords, scale=1):
    x, y = coords
    return number(x) * scale, number(y) * scale


def active_records(text):
    """Resolve events within the PCB by ticket and then lowest client identifier."""
    pcb_ids = set()
    active = None
    events = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        if not raw.strip():
            continue
        left, sep, right = raw.strip().removesuffix("|").partition("||")
        if not sep:
            raise ValueError(f"expected a V3 record at line {lineno}")
        head = json.loads(left)
        kind = head["type"]
        if kind == "DOCHEAD":
            doc = json.loads(right)
            active = doc["docType"] == "PCB"
            if active:
                pcb_ids.add(doc["uuid"])
                client = str(doc["client"])
            continue
        if active is None:
            raise ValueError(f"record before DOCHEAD at line {lineno}")
        if not active or kind not in KINDS:
            continue
        key = kind, head.get("id")
        if key[1] is None and kind != "DELETE_DOC":
            raise ValueError(f"missing {kind} id at line {lineno}")
        rank = (-number(head["ticket"]), client)
        obj = json.loads(right) if right else None
        if obj == "":
            obj = None
        if obj is not None and not isinstance(obj, dict):
            raise ValueError(f"bad {kind} body at line {lineno}")
        prev = events.get(key)
        if prev is None or rank < prev[0]:
            events[key] = rank, obj
        elif rank == prev[0] and obj != prev[1]:
            raise ValueError(f"conflicting records for {key}")
    if len(pcb_ids) != 1:
        raise ValueError("expected exactly one PCB document")
    return [(kind, key, obj) for (kind, key), (_, obj) in events.items() if obj is not None]


def layer_number(key):
    if isinstance(key, str) and key.startswith("["):
        tag, key = json.loads(key)
        if tag != "LAYER":
            raise ValueError("invalid layer identifier")
    return int(key)


def native(text):
    records = active_records(text)
    layers = {layer_number(i): obj["layerType"] for t, i, obj in records if t == "LAYER"}
    board = Board()
    for kind, key, obj in records:
        if kind == "DELETE_DOC" and obj["isDelete"]:
            raise ValueError("deleted PCB")
        if kind == "PAD_NET":
            board.pads[obj["padNet"]] += 1
        if kind not in {"LINE", "ARC", "CARC", "VIA", "POUR", "FILL", "POLY", "PAD"}:
            continue
        net = obj.get("netName")
        if kind in {"POUR", "FILL", "POLY", "PAD"}:
            if net:
                board.other_copper.add(net)
            continue
        if kind != "VIA":
            layer = obj["layerId"]
            if layer not in layers:
                raise ValueError(f"missing layer definition {layer}")
            if layers[layer] not in COPPER:
                if net:
                    raise ValueError(f"named route on unsupported layer {layer}")
                continue
        if not obj["netName"]:
            board.unassigned += 1
        elif kind == "LINE":
            a = point((obj["startX"], obj["startY"]), MIL)
            b = point((obj["endX"], obj["endY"]), MIL)
            board.lines.append(Line(key, net, layer, a, b, number(obj["width"]) * MIL))
        elif kind == "VIA":
            center = point((obj["centerX"], obj["centerY"]), MIL)
            board.vias.append(Via(key, net, center, number(obj["viaDiameter"]) * MIL))
        else:
            board.curves[net] += 1
    return board


def snapshot(text):
    doc = json.loads(text)
    if doc["schema_version"] != "1.0":
        raise ValueError("expected a v1.0 board.json snapshot")
    board = Board()
    for row in doc["lines"]:
        board.lines.append(Line(row["id"], row["net"], row["layer_id"], point(row["start_mm"]),
                                point(row["end_mm"]), number(row["width_mm"])))
    for row in doc["vias"]:
        board.vias.append(Via(row["id"], row["net"], point((row["x_mm"], row["y_mm"])),
                              number(row["diameter_mm"])))
    return board


def load_board(path: Path):
    suffix = path.suffix.lower()
    if suffix == ".zip":
        with ZipFile(path) as archive:
            members = [n for n in archive.namelist() if n.lower().endswith(".epcb2")]
            if len(members) != 1:
                raise ValueError("select one .epcb2 from this archive")
            board = native(archive.read(members[0]).decode("utf-8-sig"))
    elif suffix in {".json", ".epcb2"}:
        text = path.read_text(encoding="utf-8-sig")
        board = snapshot(text) if suffix == ".json" else native(text)
    else:
        raise ValueError("expected .epcb2, a single-board .zip or board.json")
    if not board.lines:
        raise ValueError("no named copper LINE segments to audit")
    for group in (board.lines, board.vias):
        if len({item.id for item in group}) != len(group):
            raise ValueError("duplicate primitive id")
        for item in group:
            if not isinstance(item.net, str) or not item.net.strip() or not item.id:
                raise ValueError("invalid net or primitive id")
    for s in board.lines:
        if type(s.layer) is not int or s.layer <= 0 or s.width <= 0 or not 0 < s.length < math.inf:
            raise ValueError(f"invalid or zero-length segment {s.id}")
    if any(v.diameter <= 0 for v in board.vias):
        raise ValueError("invalid via diameter")
    return board
