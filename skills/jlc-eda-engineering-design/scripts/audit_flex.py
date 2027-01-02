#!/usr/bin/env python3
"""Screen a straight, full-width bend on a two-layer v1 snapshot, or inventory EasyEDA stiffeners."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from zipfile import BadZipFile

import yaml

from audit_routes import RULES
from route_input import active_records, number, point, read_board_text, snapshot


def inventory(text):
    """Preserve source units and subpath counts. Geometry needs a registered drawing."""
    fills, unnamed = [], []
    for kind, key, obj in active_records(text, {"FPC_FILL", "LINE", "DELETE_DOC"}):
        if kind == "DELETE_DOC" and obj["isDelete"]:
            raise ValueError("deleted PCB")
        if kind == "LINE" and not (obj.get("netName") or "").strip():
            unnamed.append(key)
        if kind == "FPC_FILL":
            paths = obj["path"]
            if not isinstance(paths, list) or not paths or not all(isinstance(p, list) and p for p in paths):
                raise ValueError(f"review FPC_FILL path format for {key}")
            fills.append(dict(id=key, layer_id=obj["layerId"], material=obj["material"],
                              thickness_raw=number(obj["thickness"]), subpaths=len(paths)))
    return dict(mode="inventory_only", stiffeners=fills, unnamed_lines=unnamed,
                scope="PCB document only. Confirm units, side and contours in the client. Supply a registered snapshot.")


def bend_model(flex):
    thickness = number(flex["thickness_mm"])
    neutral = number(flex["neutral_mm"])
    inner = number(flex["inner_radius_mm"])
    angle = number(flex["angle_deg"])
    margin = number(flex["margin_mm"])
    travel = number(flex["travel_each_way_mm"])
    if not (0 < neutral < thickness and inner > 0 and 0 < angle <= 180 and min(margin, travel) >= 0):
        raise ValueError("invalid thickness, neutral plane, radius, angle or band allowance")
    if (flex["duty"] not in ("static", "dynamic") or type(flex["cycles"]) is not int
            or flex["cycles"] < 1):
        raise ValueError("specify duty and positive target cycle count")
    depths = flex["copper_depth_mm"]
    if set(depths) != {"1", "2"}:
        raise ValueError("supply both copper layer depth intervals from the inside surface")
    (a, b), (c, d) = sorted(point(z) for z in depths.values())
    if not 0 <= a < b < c < d <= thickness:
        raise ValueError("copper layers outside stack or overlapping")
    radius = inner + neutral
    arc = radius * math.radians(angle)
    half = arc / 2 + margin + travel
    strain = {k: [100 * (z - neutral) / radius for z in pair] for k, pair in depths.items()}
    return arc, half, strain


def screen(doc):
    flex = doc["flex"]
    meta = doc["metadata"]
    if meta.get("terminal_geometry") != "axis_aligned_mm" or len(meta["physical_layers"]) != 2:
        raise ValueError("require two physical layers and axis_aligned_mm terminal geometry")
    # Preserve unassigned copper kept apart from net-based route statistics.
    other = doc.get("unnamed_copper", [])
    if not isinstance(other, list) or any(row.get("net") for row in other):
        raise ValueError("unnamed_copper must contain only unassigned segments")
    board = snapshot(json.dumps(dict(doc, lines=doc["lines"] + other)))
    ids = [item.id for item in board.lines + board.vias]
    if any(not isinstance(key, str) or not key.strip() for key in ids) or len(ids) != len(set(ids)):
        raise ValueError("empty or duplicate line/via ID")
    arc, half, strain = bend_model(flex)
    expected = flex["crossings"]
    if (not isinstance(expected, list) or not expected
            or not all(isinstance(n, str) and n.strip() for n in expected)):
        raise ValueError("supply all expected crossings, repeating net names for parallel tracks")
    origin, end = map(point, flex["axis_mm"])
    length = math.dist(origin, end)
    if length == 0:
        raise ValueError("bend axis needs two distinct points")
    ux, uy = ((b - a) / length for a, b in zip(origin, end))

    def project(p):
        x, y = p[0] - origin[0], p[1] - origin[1]
        return x * ux + y * uy, y * ux - x * uy

    hits = {}
    margins = {}

    def obstacle(key, center, width, height, circular=False):
        extent = width / 2 if circular else (abs(uy) * width + abs(ux) * height) / 2
        gap = abs(project(center)[1]) - extent - half
        margins[key] = gap
        if gap <= 1e-9:
            hits[key] = "touches_or_enters_band"

    for kind in ("stiffeners", "openings"):
        if not isinstance(flex[kind], list):
            raise ValueError(f"provide a list of {kind} bounds")
        for index, bounds in enumerate(flex[kind]):
            x, y, x2, y2 = map(number, bounds)
            if x >= x2 or y >= y2:
                raise ValueError(f"invalid rectangle in {kind}")
            obstacle(f"{kind}[{index}]", ((x + x2) / 2, (y + y2) / 2), x2 - x, y2 - y)
    for i, pad in enumerate(board.surface_pads):
        obstacle(f"{pad.name}#{i}" if pad.name in margins else pad.name, pad.center,
                 *pad.size, circular=pad.shape == "C")
    for via in board.vias:
        if not 0 < via.drill < via.diameter:
            raise ValueError(f"invalid bore or annulus for {via.id}")
        obstacle(via.id, via.center, via.diameter, via.diameter, True)

    # Merge only touching collinear fragments of equal width on the same physical layer.
    tracks = defaultdict(list)
    for line in board.lines:
        if line.length <= 0 or line.width <= 0:
            raise ValueError(f"invalid segment {line.id}")
        a, p = project(line.a)
        b, q = project(line.b)
        lo, hi = sorted((p, q))
        if lo - line.width / 2 > half or hi + line.width / 2 < -half:
            continue
        if not line.net or not line.net.strip():
            hits[line.id] = "unnamed"
        elif abs(a - b) > 1e-8:
            hits[line.id] = "oblique_or_parallel"
        else:
            tracks[line.net, line.layer, round(a, 8), line.width].append((lo, hi, line.id))

    observed = Counter()
    for (net, layer, offset, width), segments in tracks.items():
        intervals = []
        for lo, hi, key in sorted(segments):
            if intervals and lo <= intervals[-1][1] + 1e-9:
                intervals[-1][1] = max(hi, intervals[-1][1])
                intervals[-1][2].append(key)
            else:
                intervals.append([lo, hi, [key]])
        for lo, hi, ids in intervals:
            if lo <= -half and hi >= half:
                observed[net] += 1
            else:
                hits.update(dict.fromkeys(ids, "ends_or_changes_in_band"))
    if observed != Counter(expected):
        hits["crossings"] = "check_count_and_net_names"
    return dict(mode="straight_strip", arc_mm=arc, half_band_mm=half, strain_pct=strain,
                crossings=dict(observed), edge_margin_mm=margins, hits=hits,
                scope="Infinite strip, named straight tracks, via lands, surface pads and supplied bounds. "
                      "Check arcs, pours, return continuity, as-built stack and fatigue separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path, help="registered v1 JSON or .epcb2 / single-board ZIP inventory")
    path = parser.parse_args().board
    try:
        text = read_board_text(path)
        result = screen(json.loads(text)) if path.suffix.lower() == ".json" else inventory(text)
        result["input_sha256"] = sha256(path.read_bytes()).hexdigest()
        result["rule_version"] = yaml.safe_load(RULES.read_bytes())["skill_version"]
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return int(result["mode"] == "inventory_only" or bool(result["hits"]))
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, BadZipFile, OSError) as exc:
        print(f"flex input error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
