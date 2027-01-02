#!/usr/bin/env python3
"""Measure planar P−N length at corresponding breakpoints of tree-routed pairs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import BadZipFile

import yaml

from audit_ddr_taps import signal_tree
from audit_routes import RULES
from route_input import load_board, number


def checkpoint(node):
    if not isinstance(node, list) or len(node) != 3 or type(node[0]) is not int or node[0] < 1:
        raise ValueError("use [layer, x_mm, y_mm] for each checkpoint")
    return node[0], number(node[1]), number(node[2])


def measure_arm(board, arm, count):
    net = arm["net"]
    if not isinstance(net, str) or not net.strip() or board.curves[net]:
        raise ValueError(f"{net}: need a named, straight-segment tree")
    nodes = [checkpoint(row) for row in arm["nodes"]]
    if len(nodes) != count:
        raise ValueError(f"{net}: missing checkpoints")
    lines = [line for line in board.lines if line.net == net]
    ends = {(line.layer, *xy) for line in lines for xy in (line.a, line.b)}
    if not ends.issuperset(nodes):
        raise ValueError(f"{net}: split lines at the exact checkpoint coordinates")
    parents, lengths = signal_tree(board, net, nodes[0])
    path = []
    node = nodes[-1]
    while node is not None:
        path.append(node)
        node = parents[node]
    path.reverse()
    rank = {node: i for i, node in enumerate(path)}
    if any(node not in rank for node in nodes) or any(
            rank[a] >= rank[b] for a, b in zip(nodes, nodes[1:])):
        raise ValueError(f"{net}: checkpoints must follow a single path in order")

    off_path = sorted(line.id for line in lines
                      if (line.layer, *line.a) not in rank or (line.layer, *line.b) not in rank)
    changes = [dict(xy_mm=a[1:], layers=[a[0], b[0]])
               for a, b in zip(path, path[1:]) if a[0] != b[0]]
    return dict(net=net, cumulative_mm=[lengths[node] for node in nodes],
                transitions=changes, off_path_ids=off_path)


def measure_pair(board, pair):
    names = pair["stations"]
    if (not isinstance(names, list) or len(names) < 2
            or not all(isinstance(s, str) and s.strip() for s in names)
            or len(set(names)) != len(names)):
        raise ValueError("use at least two unique station names")
    if pair["P"]["net"] == pair["N"]["net"]:
        raise ValueError("P and N must be different nets")
    arms = {side: measure_arm(board, pair[side], len(names)) for side in ("P", "N")}
    delta = [round(p - n, 6) for p, n in zip(arms["P"]["cumulative_mm"], arms["N"]["cumulative_mm"])]
    for arm in arms.values():
        arm["cumulative_mm"] = [round(x, 6) for x in arm["cumulative_mm"]]
    return dict(stations=names, **arms, p_minus_n_mm=delta,
                peak_station=names[max(range(len(names)), key=lambda i: abs(delta[i]))])


def screen(path, checks=None):
    if checks is None and path.suffix.lower() != ".json":
        raise ValueError("supply a JSON --checks file for native boards")
    board = load_board(path)
    raw = (checks or path).read_bytes()
    rows = json.loads(raw)["pair_checks"]
    if not isinstance(rows, list) or not rows:
        raise ValueError("empty pair_checks")
    pairs = {}
    for pair in rows:
        name = pair["id"]
        if not isinstance(name, str) or not name.strip() or name in pairs:
            raise ValueError("invalid or duplicate pair id")
        pairs[name] = measure_pair(board, pair)
    config = yaml.safe_load(RULES.read_bytes())
    return dict(rule_version=config["skill_version"], input_sha256=sha256(path.read_bytes()).hexdigest(),
                checks_sha256=sha256(raw).hexdigest(), pairs=pairs,
                scope="Planar LINE length at listed stations only. Review pads, branches, via delay, "
                      "reference copper, component traversal and budgets separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    parser.add_argument("--checks", type=Path)
    args = parser.parse_args()
    try:
        report = screen(args.board, args.checks)
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, OSError, BadZipFile, OverflowError, yaml.YAMLError) as exc:
        print(f"Cannot audit {args.board.name}: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
