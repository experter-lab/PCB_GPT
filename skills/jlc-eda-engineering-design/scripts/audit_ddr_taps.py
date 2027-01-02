#!/usr/bin/env python3
"""Screen AM335x dual-x8 A3 geometry on explicitly segmented board.json trees."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import yaml

from audit_routes import RULES
from route_input import MIL, load_board


def signal_tree(board, net, root):
    """The input must split every tap at an exact endpoint, including via centers."""
    edges = defaultdict(dict)

    def join(a, b, length):
        if b in edges[a]:
            raise ValueError(f"{net}: repeated edge")
        edges[a][b] = edges[b][a] = length

    for line in board.lines:
        if line.net == net:
            join((line.layer, *line.a), (line.layer, *line.b), line.length)
    for via in board.vias:
        if via.net != net:
            continue
        hits = sorted(p for p in edges if p[1:] == via.center and via.covers(p[0], via.center))
        if len(hits) < 2:
            raise ValueError(f"{net}: check drill span and endpoints at {via.id}")
        for a, b in zip(hits, hits[1:]):
            join(a, b, 0.0)

    parents = {root: None}
    lengths = {root: 0.0}
    todo = [root]
    while todo:
        node = todo.pop()
        for end, length in edges[node].items():
            if end == parents[node]:
                continue
            if end in parents:
                raise ValueError(f"{net}: cycle")
            parents[end] = node
            lengths[end] = lengths[node] + length
            todo.append(end)
    if parents.keys() != edges.keys():
        raise ValueError(f"{net}: disconnected copper")
    return parents, lengths


def measure(board, row, loads, faces):
    net, source, tail = row["net"], row["source"], row["tail_pad"]
    pads = {}
    for pad in board.surface_pads:
        if pad.net != net:
            continue
        if pad.name in pads:
            raise ValueError(f"{net}: ambiguous land {pad.name}")
        pads[pad.name] = (pad.layer, *pad.center)
    if source == tail or source not in pads or tail not in pads:
        raise ValueError(f"{net}: missing or ambiguous endpoints")
    parents, lengths = signal_tree(board, net, pads[source])
    if not set(pads.values()) <= parents.keys():
        raise ValueError(f"{net}: check terminal centers")
    leaves = parents.keys() - set(parents.values())
    if not leaves <= set(pads.values()):
        raise ValueError(f"{net}: dangling copper")

    trunk = []
    node = pads[tail]
    while node is not None:
        trunk.append(node)
        node = parents[node]
    rank = {p: i for i, p in enumerate(reversed(trunk))}
    taps, balls = {}, {}
    for ref in loads:
        names = [name for name in pads if name.rpartition(".")[0] == ref]
        if len(names) != 1 or names[0] in (source, tail):
            raise ValueError(f"{net}: expected one ball on {ref}")
        node = balls[ref] = pads[names[0]]
        if faces.setdefault(ref, node[0]) != node[0]:
            raise ValueError(f"{net}: inconsistent mounting face for {ref}")
        while node not in rank:
            node = parents[node]
        taps[ref] = node
    first, second = sorted(loads, key=lambda ref: rank[taps[ref]])
    a, b = taps[first], taps[second]
    if a == b or pads[tail] in (a, b) or pads[source] in (a, b):
        raise ValueError(f"{net}: expected two distinct interior taps")
    sections = dict(to_tap1=lengths[a], between_taps=lengths[b] - lengths[a],
                    tail=lengths[pads[tail]] - lengths[b])
    for ref in loads:
        sections["to_" + ref] = lengths[balls[ref]] - lengths[taps[ref]]
    return dict(order=[first, second], taps=taps, source=source, tail_pad=tail,
                to_pad_mm={k: round(lengths[p], 6) for k, p in pads.items() if k != source},
                sections_mm={k: round(v, 6) for k, v in sections.items()}), sections["between_taps"]


def screen(path, loads):
    if path.suffix.lower() != ".json" or len(loads) != 2 or len(set(loads)) != 2:
        raise ValueError("supply a v1.0 geometry snapshot and two distinct load references")
    raw = path.read_bytes()
    doc = json.loads(raw)
    board = load_board(path)
    config = yaml.safe_load(RULES.read_bytes())
    limits = next(r["parameters"] for r in config["rules"] if r["id"] == "DDR-CA-001")
    # A dropped path row can hide the longest bus member. Compare the roster
    # with the routed nets shared by both load footprints, including RESET.
    shared = {line.net for line in board.lines}
    for ref in loads:
        shared.intersection_update(p.net for p in board.surface_pads if p.name.rpartition(".")[0] == ref)
    classes = {row["net"]: row["net_class"] for row in doc["paths"]}
    if len(classes) != len(doc["paths"]):
        raise ValueError("duplicate path declaration")
    omitted = shared - classes.keys()
    if omitted:
        raise ValueError(f"missing classification for shared nets: {sorted(omitted)}")
    if sum(kind == "CK" for kind in classes.values()) not in (0, 2):
        raise ValueError("include both CK polarities when screening a clock pair")
    nets, faces, lengths = {}, {}, {}
    for row in doc["paths"]:
        if row["net_class"] not in limits["classes"]:
            continue
        name = row["net"]
        nets[name], lengths[name] = measure(board, row, loads, faces)
    if len(nets) < 2:
        raise ValueError("need at least two CK or ADDR_CTRL paths")
    topology = "two_same_side_x8" if len(set(faces.values())) == 1 else "two_mirrored_x8"
    if doc["metadata"]["topology"] != topology:
        raise ValueError("declared topology conflicts with ball layers")
    skew = limits["a3_skew_max_mil"][topology]
    maximum = limits["a3_length_max_mil"]
    spread = max(lengths.values()) - min(lengths.values())
    a3 = dict(length_limit_mil=maximum, skew_limit_mil=skew,
              shortest=min(lengths, key=lengths.get), longest=max(lengths, key=lengths.get),
              spread_mil=round(spread / MIL, 6), over_skew=spread > skew * MIL + 1e-9,
              over_length=[name for name, v in lengths.items() if v > maximum * MIL + 1e-9])
    return dict(rule_version=config["skill_version"], input_sha256=sha256(raw).hexdigest(),
                topology=topology, load_layers=faces, a3=a3, nets=nets,
                scope="Listed CK and ADDR_CTRL only. Planar A3 only. Check vertical paths, "
                      "other section limits, population, reference planes and timing separately.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path)
    parser.add_argument("--loads", nargs=2, required=True, metavar=("REF1", "REF2"))
    args = parser.parse_args()
    try:
        report = screen(args.board, args.loads)
    except (ValueError, TypeError, KeyError, OSError, OverflowError, yaml.YAMLError) as exc:
        print(f"Cannot audit {args.board.name}: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return int(bool(report["a3"]["over_length"]) or report["a3"]["over_skew"])


if __name__ == "__main__":
    sys.exit(main())
