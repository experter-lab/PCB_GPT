#!/usr/bin/env python3
"""Read-only straight-track screening for the 嘉立创EDA project skill."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from zipfile import BadZipFile

import yaml

from route_input import load_board

RULES = Path(__file__).resolve().parents[1] / "rules" / "jlc-eda-rules.yaml"
KINDS = ("right", "acute", "branch", "via_junction", "off_axis", "short_jog", "detour", "many_vias")


def heading(a, b):
    return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))


def other_end(line, point):
    return line.b if line.a == point else line.a


def turn(point, first, second):
    # Both vectors point outwards. A straight continuation has a 180° included angle.
    a = other_end(first, point)
    b = other_end(second, point)
    return 180 - abs(math.remainder(heading(point, a) - heading(point, b), 360))


def on_interior(p, line):
    """Match an unsplit trunk at a T. Never bridge separated endpoints."""
    if p == line.a or p == line.b:
        return False
    x, y = p
    x1, y1 = line.a
    x2, y2 = line.b
    if not (min(x1, x2) <= x <= max(x1, x2) and min(y1, y2) <= y <= max(y1, y2)):
        return False
    return abs((x - x1) * (y2 - y1) - (y - y1) * (x2 - x1)) <= 1e-10 * line.length


def location(kind, layer, point, lines):
    return dict(kind=kind, layer=layer, at_mm=[round(x, 6) for x in point],
                ids=[s.id for s in lines])


def inspect_layer(lines, vias, params, short_widths, pads=()):
    layer = lines[0].layer
    tol = params["tolerance_deg"]
    step = params["heading_step_deg"]
    limit = params["turn_limit_deg"]
    nodes = defaultdict(list)
    issues = []
    for line in lines:
        nodes[line.a].append(line)
        nodes[line.b].append(line)
        if abs(math.remainder(heading(line.a, line.b), step)) > tol:
            issues.append(location("off_axis", layer, line.a, [line]))
    bends = set()
    via_bends = set()
    for p, edges in nodes.items():
        trunks = [s for s in lines if on_interior(p, s)]
        if trunks or len(edges) > 2:
            issues.append(location("branch", layer, p, edges + trunks))
            continue
        if len(edges) != 2:
            continue
        delta = turn(p, *edges)
        if delta <= tol:
            continue
        bends.add(p)
        if any(v.covers(layer, p) for v in vias):
            via_bends.add(p)
            kind = "via_junction"
        elif abs(delta - limit) <= tol:
            kind = "right"
        elif delta > limit:
            kind = "acute"
        else:
            continue
        finding = dict(location(kind, layer, p, edges), turn_deg=round(delta, 5))
        if kind in ("right", "acute") and pads:
            radius = max(edge.width for edge in edges) / 2
            finding["land_context"] = [
                dict(pad=pad.name, margin_mm=round(-pad.edge_distance(p) - radius, 8))
                for pad in pads if pad.edge_distance(p) <= 0
            ]
        issues.append(finding)
    for s in lines:
        if s.a in bends and s.b in bends and s.length < short_widths * s.width:
            # Follow both neighbors in path order, regardless of the stored segment directions.
            before = next(edge for edge in nodes[s.a] if edge is not s)
            after = next(edge for edge in nodes[s.b] if edge is not s)
            outer_turn = None
            if s.a not in via_bends and s.b not in via_bends:
                incoming = heading(other_end(before, s.a), s.a)
                outgoing = heading(s.b, other_end(after, s.b))
                outer_turn = round(abs(math.remainder(outgoing - incoming, 360)), 5)
            issues.append(dict(location("short_jog", layer, s.a, [s]), length_mm=round(s.length, 6),
                               neighbor_ids=[before.id, after.id], outer_turn_deg=outer_turn))
    return len(bends), issues


def detour(lines, vias):
    """Estimate straight-track excess only for one unbranched path between two free ends."""
    graph = defaultdict(list)
    for line in lines:
        a, b = (line.layer, line.a), (line.layer, line.b)
        graph[a].append(b)
        graph[b].append(a)
    if any(len(neighbors) > 2 for neighbors in graph.values()):
        return None
    ends = {node for node, neighbors in graph.items() if len(neighbors) == 1}
    used = set()
    for via in vias:
        hits = [n for n in ends if via.covers(*n)]
        if len(hits) != 2 or hits[0][0] == hits[1][0] or used.intersection(hits):
            return None
        a, b = hits
        used.update(hits)
        graph[a].append(b)
        graph[b].append(a)
    free = sorted(ends - used)
    if len(free) != 2:
        return None
    seen = set()
    todo = [free[0]]
    while todo:
        node = todo.pop()
        if node not in seen:
            seen.add(node)
            todo.extend(graph[node])
    if len(seen) != len(graph):
        return None
    a, b = free
    small, large = sorted(abs(x - y) for x, y in zip(a[1], b[1]))
    shortest = large + (math.sqrt(2) - 1) * small
    if shortest == 0:
        return None
    return shortest, [dict(layer=l, at_mm=[round(x, 6) for x in p]) for l, p in free]


def surface_review(board):
    """Screen physical hole openings against every supplied component land on that face."""
    if not board.surface_pads:
        return None
    pairs = []
    checked = 0
    for via in board.vias:
        if via.span is None or via.drill is None:
            continue
        checked += 1
        for pad in board.surface_pads:
            if pad.layer not in via.span:
                continue
            distance = pad.edge_distance(via.center)
            if distance < via.drill / 2:
                pairs.append(dict(via=via.id, via_net=via.net, pad=pad.name, pad_net=pad.net,
                                  layer=pad.layer, center_in_pad=distance <= 0,
                                  offset_mm=round(math.dist(via.center, pad.center), 8),
                                  edge_gap_mm=round(distance - via.drill / 2, 8)))
    return dict(pads=len(board.surface_pads), checked_vias=checked, drill_pad_pairs=pairs)


def audit(board, config, snapshot=False):
    params = {r["id"]: r["parameters"] for r in config["rules"]}
    angle = params["RTR-ANGLE-001"]
    direct = params["RTR-DIRECT-001"]
    groups = defaultdict(lambda: defaultdict(list))
    holes = defaultdict(list)
    for s in board.lines:
        groups[s.net][s.layer].append(s)
    for v in board.vias:
        holes[v.net].append(v)
    pads = defaultdict(list)
    for pad in board.surface_pads:
        pads[pad.net, pad.layer].append(pad)
    nets = {}
    findings = []
    for name, layers in sorted(groups.items()):
        lines = [s for group in layers.values() for s in group]
        vias = holes[name]
        length = math.fsum(s.length for s in lines)
        stats = dict(lines=len(lines), length_mm=round(length, 6), vias=len(vias),
                     layers=sorted(layers), bends=0)
        issues = []
        for layer, group in layers.items():
            count, local = inspect_layer(group, vias, angle, direct["short_jog_widths"],
                                         pads.get((name, layer), ()))
            stats["bends"] += count
            issues.extend(local)
        if board.pads[name] == 2 and len(vias) >= direct["review_vias"]:
            issues.append(dict(kind="many_vias", ids=[v.id for v in vias], count=len(vias)))
        if (board.pads[name] == 2 and name not in board.other_copper and not board.curves[name]
                and not any(i["kind"] in {"branch", "via_junction"} for i in issues)):
            estimate = detour(lines, vias)
            if estimate:
                shortest, ends = estimate
                stats.update(baseline_mm=round(shortest, 6), detour_ratio=round(length / shortest, 5),
                             endpoints=ends)
                if length / shortest >= direct["review_detour_ratio"]:
                    issues.append(dict(kind="detour", ratio=stats["detour_ratio"], endpoints=ends))
        nets[name] = stats
        findings.extend(dict(net=name, **i) for i in issues)
    kinds = Counter(f["kind"] for f in findings)
    summary = {k: kinds[k] for k in KINDS}
    summary.update(lines=len(board.lines), length_mm=round(math.fsum(s.length for s in board.lines), 6),
                   vias=len(board.vias), curves=sum(board.curves.values()), unassigned=board.unassigned,
                   detour_eligible=sum("detour_ratio" in n for n in nets.values()))
    unresolved = [dict(id=v.id, net=v.net, rule_name=v.unresolved_rule,
                       at_mm=[round(x, 6) for x in v.center]) for v in board.vias if v.unresolved_rule]
    partial = snapshot or board.curves or board.unassigned or board.other_copper or unresolved
    return dict(rule_version=config["skill_version"], coverage="partial" if partial else "named_lines",
                unresolved_via_rules=unresolved, surface_review=surface_review(board),
                summary=summary, nets=nets, findings=findings, curve_nets=dict(board.curves),
                scope="Straight centerlines only. Review pads, copper, vias, curves and return paths in CAD.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path, help=".epcb2, single-PCB .zip or board.json")
    args = parser.parse_args()
    try:
        config = yaml.safe_load(RULES.read_text(encoding="utf-8"))
        board = load_board(args.board)
        report = audit(board, config, args.board.suffix.lower() == ".json")
        report["input_sha256"] = sha256(args.board.read_bytes()).hexdigest()
    except (ValueError, KeyError, TypeError, OSError, BadZipFile, OverflowError, yaml.YAMLError) as exc:
        print(f"Cannot audit {args.board.name}: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 1 if report["summary"]["right"] or report["summary"]["acute"] else 0


if __name__ == "__main__":
    sys.exit(main())
