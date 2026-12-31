#!/usr/bin/env python3
"""Compare explicit schematic pin groups with saved PCB pad-net assignments."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import BadZipFile

import yaml

from audit_routes import RULES
from route_input import active_records, read_board_text


def native_pads(text):
    records = active_records(text, {"DELETE_DOC", "COMPONENT", "ATTR", "PAD_NET"})
    components = {key for kind, key, _ in records if kind == "COMPONENT"}
    names = defaultdict(set)
    owners = defaultdict(set)
    for kind, key, obj in records:
        if kind == "DELETE_DOC" and obj["isDelete"]:
            raise ValueError("deleted PCB")
        if kind != "ATTR" or obj.get("key") != "Designator":
            continue
        parent, ref = obj["parentId"], obj["value"]
        if parent in components and isinstance(ref, str) and ref.strip():
            names[parent].add(ref)
            owners[ref].add(parent)

    pads = []
    ambiguous = {ref for ref, ids in owners.items() if len(ids) > 1}
    for kind, key, obj in records:
        if kind != "PAD_NET":
            continue
        if not isinstance(key, tuple):
            raise ValueError("expected PAD_NET component, pin and optional land ID")
        parent, number, _ = key
        if len(names[parent]) > 1:
            ambiguous.update(names[parent])
        for ref in names[parent]:
            pads.append((ref, number, obj.get("padNet")))
    return pads, ambiguous


def matches(check, pins, ambiguous):
    names = check["pins"]
    relation = check["relation"]
    if relation not in ("same_net", "different_net"):
        raise ValueError(f"unknown relation for {check['id']}")
    if (not isinstance(names, list) or len(names) < 2
            or any(not isinstance(name, str) or not name.rpartition(".")[0]
                   or not name.rpartition(".")[2] for name in names)
            or len(set(names)) != len(names)):
        raise ValueError("expected at least two distinct ref.pad names")
    evidence = {name: pins.get(name, []) for name in names}
    uncertain = [name for name, nets in evidence.items()
                 if name.rpartition(".")[0] in ambiguous or len(set(nets)) != 1
                 or not nets[0] or not nets[0].strip()]
    if uncertain:
        status = "unresolved"
    else:
        unique = {nets[0] for nets in evidence.values()}
        expected = 1 if relation == "same_net" else len(names)
        status = "matched" if len(unique) == expected else "mismatch"
    return dict(id=check["id"], relation=relation, pins=evidence, status=status,
                unresolved_pins=uncertain)


def audit_pins(path, checks_path=None):
    text = read_board_text(path)
    if path.suffix.lower() == ".json":
        doc = json.loads(text)
        if doc["schema_version"] != "1.0" or not isinstance(doc["terminals"], list):
            raise ValueError("expected a v1.0 snapshot with terminals")
        pads = [(p["ref"], p["pad"], p["net"]) for p in doc["terminals"]]
        ambiguous = set()
        config = doc
    else:
        if checks_path is None:
            raise ValueError("supply --checks for a native board")
        pads, ambiguous = native_pads(text)

    if checks_path is not None:
        config = json.loads(checks_path.read_bytes())
    checks = config["pin_checks"]
    if not isinstance(checks, list) or not checks:
        raise ValueError("expected nonempty pin_checks")
    ids = [check["id"] for check in checks]
    if any(not isinstance(key, str) or not key.strip() for key in ids) or len(set(ids)) != len(ids):
        raise ValueError("expected distinct nonempty check IDs")

    pins = defaultdict(list)
    for ref, number, net in pads:
        if (not isinstance(ref, str) or not ref.strip() or type(number) not in (str, int)
                or not str(number).strip() or (net is not None and not isinstance(net, str))):
            raise ValueError("invalid ref, pad number or net")
        pins[f"{ref}.{number}"].append(net)
    results = [matches(check, pins, ambiguous) for check in checks]
    summary = dict(matched=0, mismatch=0, unresolved=0)
    for result in results:
        summary[result["status"]] += 1
    return dict(rule_version=yaml.safe_load(RULES.read_bytes())["skill_version"],
                input_sha256=sha256(path.read_bytes()).hexdigest(),
                checks_sha256=sha256((checks_path or path).read_bytes()).hexdigest(),
                physical_pads=len(pads), logical_pins=len(pins),
                empty_pads=sum(not net or not net.strip() for _, _, net in pads),
                summary=summary, results=results,
                scope="PCB net assignments on mapped pads only. Review copper, parts and switch states in CAD.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", type=Path, help=".epcb2, single-board ZIP or snapshot with terminals")
    parser.add_argument("--checks", type=Path, help="JSON file with pin_checks, default embedded in snapshot")
    args = parser.parse_args()
    try:
        report = audit_pins(args.board, args.checks)
    except (ValueError, KeyError, TypeError, OSError, BadZipFile, OverflowError, yaml.YAMLError) as exc:
        print(f"Cannot audit {args.board.name}: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["summary"]["mismatch"] or report["summary"]["unresolved"] else 0


if __name__ == "__main__":
    sys.exit(main())
