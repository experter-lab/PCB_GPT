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
    pad_layers: frozenset[int] | None = None
    unresolved_rule: str = ""
    span: tuple[int, int] | None = None
    drill: float | None = None

    def covers(self, layer: int, at: Point) -> bool:
        if self.unresolved_rule or (self.pad_layers is not None and layer not in self.pad_layers):
            return False
        return math.dist(self.center, at) <= self.diameter / 2


@dataclass(frozen=True)
class SurfacePad:
    name: str
    net: str | None
    layer: int
    center: Point
    shape: str
    size: Point

    def edge_distance(self, at: Point) -> float:
        """Signed distance to the component land boundary, negative inside."""
        width, height = self.size
        if self.shape == "C":
            return math.dist(at, self.center) - width / 2
        dx = abs(at[0] - self.center[0]) - width / 2
        dy = abs(at[1] - self.center[1]) - height / 2
        if dx <= 0 and dy <= 0:
            return max(dx, dy)
        return math.hypot(max(0, dx), max(0, dy))


@dataclass
class Board:
    lines: list[Line] = field(default_factory=list)
    vias: list[Via] = field(default_factory=list)
    pads: Counter = field(default_factory=Counter)
    curves: Counter = field(default_factory=Counter)
    other_copper: set = field(default_factory=set)
    unassigned: int = 0
    surface_pads: list[SurfacePad] = field(default_factory=list)


def number(x):
    if type(x) not in (int, float) or not math.isfinite(x):
        raise ValueError(f"invalid dimension {x!r}")
    return x


def point(coords, scale=1):
    x, y = coords
    return number(x) * scale, number(y) * scale


def pad_net_key(identifier, obj):
    """Resolve V3 composite IDs and the documented component ID plus pad fields."""
    if isinstance(identifier, str) and identifier.startswith("["):
        tag, component, pin, land = json.loads(identifier)
        if tag != "PAD_NET":
            raise ValueError("invalid PAD_NET identifier")
        if obj and (obj.get("padNum", pin) != pin or obj.get("padId", land) != land):
            raise ValueError("PAD_NET header and body disagree")
        return component, pin, land
    if obj and "padNum" in obj:
        return identifier, obj["padNum"], obj.get("padId")
    return identifier


def active_records(text, kinds=KINDS):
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
        if not active or kind not in kinds:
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
        if kind == "PAD_NET":
            key = kind, pad_net_key(key[1], obj)
        prev = events.get(key)
        if prev is None or rank < prev[0]:
            events[key] = rank, obj
        elif rank == prev[0] and obj != prev[1]:
            raise ValueError(f"conflicting records for {key}")
    if len(pcb_ids) != 1:
        raise ValueError("expected exactly one PCB document")
    records = []
    for (kind, key), (rank, obj) in events.items():
        if obj is None:
            continue
        if kind == "PAD_NET" and isinstance(key, tuple):
            # A component-only deletion has no pin identity. Discard older mappings.
            parent = events.get((kind, key[0]))
            if parent and parent[1] is None and parent[0] <= rank:
                continue
        records.append((kind, key, obj))
    return records


def layer_number(key):
    if isinstance(key, str) and key.startswith("["):
        tag, key = json.loads(key)
        if tag != "LAYER":
            raise ValueError("invalid layer identifier")
    return int(key)


def native(text):
    records = active_records(text)
    layers = {layer_number(i): obj["layerType"] for t, i, obj in records if t == "LAYER"}
    copper = frozenset(i for i, kind in layers.items() if kind in COPPER)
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
            # V3 names a design rule for the layer pair. The via type describes stitching.
            rule = obj.get("ruleName", "")
            hidden = obj.get("unusedInnerLayers", [])
            if (not isinstance(rule, str) or not isinstance(hidden, list)
                    or any(type(i) is not int for i in hidden)):
                raise ValueError(f"invalid via rule or hidden layers for {key}")
            board.vias.append(Via(key, net, center, number(obj["viaDiameter"]) * MIL,
                                  copper.difference(hidden), rule))
        else:
            board.curves[net] += 1
    return board


def snapshot_pad_layers(row, layer_count):
    """Return layers with lands inside a physical drill span, or None for legacy through vias."""
    if "span" not in row and "pad_layers" not in row:
        return None
    span = row.get("span")
    if (not isinstance(span, list) or len(span) != 2
            or any(type(i) is not int or not 1 <= i <= layer_count for i in span)
            or span[0] == span[1]):
        raise ValueError(f"invalid physical span for {row['id']}")
    drilled = range(min(span), max(span) + 1)
    if "pad_layers" not in row:
        return frozenset(drilled)
    lands = row["pad_layers"]
    if (not isinstance(lands, list) or any(type(i) is not int or i not in drilled for i in lands)
            or len(set(lands)) != len(lands)):
        raise ValueError(f"invalid pad layers for {row['id']}")
    return frozenset(lands)


def surface_pad(row, layer_count):
    layer = row["layer_id"]
    shape = row["shape"]
    size = point(row["size_mm"])
    if (type(layer) is not int or layer not in (1, layer_count) or min(size) <= 0
            or shape not in ("C", "R") or (shape == "C" and size[0] != size[1])):
        raise ValueError("expected a round or axis-aligned rectangular surface land")
    return SurfacePad(f"{row['ref']}.{row['pad']}", row["net"], layer,
                      point(row["at_mm"]), shape, size)


def snapshot(text):
    doc = json.loads(text)
    if doc["schema_version"] != "1.0":
        raise ValueError("expected a v1.0 board.json snapshot")
    if not isinstance(doc["vias"], list) or any(not isinstance(row, dict) for row in doc["vias"]):
        raise ValueError("expected a list of via records")
    board = Board()
    for row in doc["lines"]:
        board.lines.append(Line(row["id"], row["net"], row["layer_id"], point(row["start_mm"]),
                                point(row["end_mm"]), number(row["width_mm"])))
    layer_count = 0
    meta = doc.get("metadata")
    measure_lands = isinstance(meta, dict) and meta.get("terminal_geometry") == "axis_aligned_mm"
    if measure_lands or any("span" in row or "pad_layers" in row for row in doc["vias"]):
        # Physical snapshots use 1-based positions, independent of native CAD IDs.
        physical = meta.get("physical_layers") if isinstance(meta, dict) else None
        if not isinstance(physical, list) or len(physical) < 2:
            raise ValueError("via spans require metadata.physical_layers in stack order")
        layer_count = len(physical)
        if any(type(s.layer) is not int or not 1 <= s.layer <= layer_count for s in board.lines):
            raise ValueError("line layer outside physical layer order")
    if measure_lands:
        board.surface_pads = [surface_pad(row, layer_count) for row in doc["terminals"]]
    for row in doc["vias"]:
        lands = snapshot_pad_layers(row, layer_count)
        span = tuple(row["span"]) if "span" in row else None
        drill = number(row["drill_mm"]) if measure_lands and "drill_mm" in row else None
        if drill is not None and drill <= 0:
            raise ValueError(f"invalid drill diameter for {row['id']}")
        board.vias.append(Via(row["id"], row["net"], point((row["x_mm"], row["y_mm"])),
                              number(row["diameter_mm"]), lands, span=span, drill=drill))
    return board


def read_board_text(path: Path):
    suffix = path.suffix.lower()
    if suffix == ".zip":
        with ZipFile(path) as archive:
            members = [n for n in archive.namelist() if n.lower().endswith(".epcb2")]
            if len(members) != 1:
                raise ValueError("select one .epcb2 from this archive")
            return archive.read(members[0]).decode("utf-8-sig")
    if suffix in {".json", ".epcb2"}:
        return path.read_text(encoding="utf-8-sig")
    raise ValueError("expected .epcb2, a single-board .zip or board.json")


def load_board(path: Path):
    text = read_board_text(path)
    board = snapshot(text) if path.suffix.lower() == ".json" else native(text)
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
