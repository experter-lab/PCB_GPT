#!/usr/bin/env python3
"""Validate the project-local 嘉立创EDA rule schema."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    raise SystemExit("PyYAML is required to validate the rule file") from exc

ALLOWED_STATUS = {"verified", "provisional", "conditional", "experimental", "blocked_until_context"}
ALLOWED_SEVERITY = {"block", "error", "warning", "advisory"}
ALLOWED_EVIDENCE = {"official", "fabricator", "datasheet", "cross-platform", "engineering-heuristic"}
REQUIRED = {"id", "domain", "scope", "severity", "status", "evidence", "rationale", "check", "parameters", "remediation"}


def walk_numbers(value, path="parameters"):
    if isinstance(value, bool):
        return
    if isinstance(value, (int, float)):
        if not math.isfinite(float(value)):
            yield f"{path}: non-finite number"
    elif isinstance(value, dict):
        for key, item in value.items():
            yield from walk_numbers(item, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from walk_numbers(item, f"{path}[{index}]")


def validate(path: Path):
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    errors = []
    if not isinstance(data, dict):
        return ["root must be a mapping"]
    if data.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    rules = data.get("rules")
    if not isinstance(rules, list) or not rules:
        errors.append("rules must be a non-empty list")
        return errors

    seen = set()
    for index, rule in enumerate(rules):
        prefix = f"rules[{index}]"
        if not isinstance(rule, dict):
            errors.append(f"{prefix}: must be a mapping")
            continue
        missing = REQUIRED - rule.keys()
        if missing:
            errors.append(f"{prefix}: missing {sorted(missing)}")
        rule_id = rule.get("id")
        if not isinstance(rule_id, str) or not rule_id:
            errors.append(f"{prefix}: id must be a non-empty string")
        elif rule_id in seen:
            errors.append(f"{prefix}: duplicate id {rule_id}")
        else:
            seen.add(rule_id)
        if rule.get("status") not in ALLOWED_STATUS:
            errors.append(f"{prefix}: invalid status {rule.get('status')!r}")
        if rule.get("severity") not in ALLOWED_SEVERITY:
            errors.append(f"{prefix}: invalid severity {rule.get('severity')!r}")
        evidence = rule.get("evidence")
        if not isinstance(evidence, dict):
            errors.append(f"{prefix}: evidence must be a mapping")
        else:
            if evidence.get("level") not in ALLOWED_EVIDENCE:
                errors.append(f"{prefix}: invalid evidence.level {evidence.get('level')!r}")
            refs = evidence.get("source_refs")
            if not isinstance(refs, list) or not refs:
                errors.append(f"{prefix}: source_refs must be a non-empty list")
            if rule.get("status") == "verified" and evidence.get("level") == "engineering-heuristic":
                errors.append(f"{prefix}: verified rule cannot rely only on engineering-heuristic evidence")
        check = rule.get("check")
        if not isinstance(check, dict) or not isinstance(check.get("type"), str) or not check.get("type"):
            errors.append(f"{prefix}: check.type must be a non-empty string")
        if not isinstance(rule.get("parameters"), dict):
            errors.append(f"{prefix}: parameters must be a mapping")
        errors.extend(f"{prefix}: {item}" for item in walk_numbers(rule.get("parameters", {})))

    return errors


def main(argv):
    if len(argv) != 2:
        print(f"usage: {argv[0]} RULE_FILE", file=sys.stderr)
        return 2
    path = Path(argv[1])
    if not path.is_file():
        print(json.dumps({"ok": False, "errors": [f"file not found: {path}"]}, ensure_ascii=False, indent=2))
        return 1
    errors = validate(path)
    result = {"ok": not errors, "rule_file": str(path), "errors": errors}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
