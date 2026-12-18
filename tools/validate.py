"""Validate the domain repository.

Checks:
  1. Every JSON schema under contracts/ is a valid JSON Schema.
  2. Every event contract has the common envelope fields.
  3. Every evaluation case's expected facts match contracts/fields.schema.json.
  4. Every hard rule passes its test cases.
  5. Every rule id appears in brief/brief.md, and every rule id in the brief exists in the rules file.
  6. Every rule's decision record, if referenced, exists.
  7. VERSION is semantic (X.Y.Z) and appears in CHANGELOG.md.

Run: python tools/validate.py
"""
import json
import re
import sys
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parent.parent
ENVELOPE = {"event_id", "case_id", "occurred_at", "author", "domain_version"}
errors: list[str] = []


def fail(msg: str) -> None:
    errors.append(msg)


def check_schemas() -> None:
    for path in sorted((ROOT / "contracts").rglob("*.json")):
        try:
            schema = json.loads(path.read_text())
            Draft202012Validator.check_schema(schema)
        except Exception as exc:  # noqa: BLE001
            fail(f"{path.relative_to(ROOT)}: invalid schema ({exc})")
            continue
        if path.parent.name == "events":
            missing = ENVELOPE - set(schema.get("required", []))
            if missing:
                fail(f"{path.relative_to(ROOT)}: missing envelope fields {sorted(missing)}")
            if not re.search(r"\.v\d+\.json$", path.name):
                fail(f"{path.relative_to(ROOT)}: event file must end in .vN.json")


def check_eval_cases() -> None:
    fields = Draft202012Validator(json.loads((ROOT / "contracts/fields.schema.json").read_text()))
    for path in sorted((ROOT / "eval/cases").glob("*.json")):
        case = json.loads(path.read_text())
        for err in fields.iter_errors(case.get("expected_facts", {})):
            fail(f"{path.relative_to(ROOT)}: expected_facts {err.message}")


OPS = {
    "eq": lambda a, b: a == b,
    "gt": lambda a, b: a is not None and a > b,
    "lt": lambda a, b: a is not None and a < b,
    "in": lambda a, b: a in b,
}


def fired(rules: list[dict], facts: dict) -> list[str]:
    out = []
    for rule in rules:
        cond = rule["when"]
        if OPS[cond["op"]](facts.get(cond["field"]), cond["value"]):
            out.append(rule["id"])
    return out


def check_rules() -> None:
    rules = yaml.safe_load((ROOT / "rules/hard-rules.yaml").read_text())["rules"]
    ids = [r["id"] for r in rules]
    if len(ids) != len(set(ids)):
        fail("rules/hard-rules.yaml: duplicate rule ids")
    for rule in rules:
        if rule["when"]["op"] not in OPS:
            fail(f"rule {rule['id']}: unknown operator {rule['when']['op']}")
        decision = rule.get("decision")
        if decision and not (ROOT / decision).exists():
            fail(f"rule {rule['id']}: decision record {decision} not found")

    cases = yaml.safe_load((ROOT / "rules/tests/cases.yaml").read_text())["cases"]
    for case in cases:
        got = sorted(fired(rules, case["facts"]))
        want = sorted(case["expect"])
        if got != want:
            fail(f"rule test '{case['name']}': expected {want}, got {got}")

    brief = (ROOT / "brief/brief.md").read_text()
    in_brief = set(re.findall(r"\*\*(R\d+)\*\*", brief))
    for rid in ids:
        if rid not in in_brief:
            fail(f"rule {rid} is in hard-rules.yaml but not described in brief.md")
    for rid in in_brief - set(ids):
        fail(f"rule {rid} is described in brief.md but missing from hard-rules.yaml")


def check_version() -> None:
    version = (ROOT / "VERSION").read_text().strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        fail(f"VERSION '{version}' is not X.Y.Z")
    if version not in (ROOT / "CHANGELOG.md").read_text():
        fail(f"CHANGELOG.md has no entry for {version}")


def main() -> int:
    check_schemas()
    check_eval_cases()
    check_rules()
    check_version()
    if errors:
        print("Domain validation FAILED:")
        for e in errors:
            print(f"  - {e}")
        return 1
    print("Domain validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
