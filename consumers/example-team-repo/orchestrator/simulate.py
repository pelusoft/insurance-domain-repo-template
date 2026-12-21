"""End-to-end simulation of one case (S-1042) through the intake workflow.

No model is called: agent outputs come from fixtures/S-1042/agent-outputs.json, so the run is deterministic.
Everything else is real: the workflow state machine, the agent call assembly (prompt + brief sections + schema +
input slice), output validation, events checked against the domain's event contracts, the hard rules from
domain/rules/hard-rules.yaml, the projection that builds the case record, the trace log and the call budget.

Run from the repository root:
    pip install pyyaml jsonschema
    python consumers/example-team-repo/orchestrator/simulate.py           # full narrated run
    python consumers/example-team-repo/orchestrator/simulate.py --quiet   # CI: only assertions
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

TEAM = Path(__file__).resolve().parent.parent
DOMAIN = TEAM.parent.parent  # in a real team repo this is the `domain/` submodule
CASE = "S-1042"
QUIET = "--quiet" in sys.argv

DOMAIN_VERSION = (DOMAIN / "VERSION").read_text().strip()
WORKFLOW = yaml.safe_load((TEAM / "workflow.yaml").read_text())
AGENTS = yaml.safe_load((TEAM / "agents.yaml").read_text())
RULES = yaml.safe_load((DOMAIN / "rules/hard-rules.yaml").read_text())["rules"]
FIX = TEAM / "fixtures" / CASE
OUTPUTS = json.loads((FIX / "agent-outputs.json").read_text())
HUMAN = json.loads((FIX / "human-actions.json").read_text())
SANCTIONS = set(json.loads((FIX / "sanctions-lookup.json").read_text())["possible_matches"])
SUBMISSION = json.loads((FIX / "submission.json").read_text())

clock = datetime(2026, 12, 18, 9, 12, tzinfo=timezone.utc)
events: list[dict] = []   # the event store for this case (append-only)
trace: list[dict] = []    # the trace log (every model call; never fed back)
model_calls = 0


def say(*a):
    if not QUIET:
        print(*a)


def tick(minutes=1):
    global clock
    clock += timedelta(minutes=minutes)
    return clock.isoformat()


# ---------------------------------------------------------------- events
def contract(name):
    files = sorted((DOMAIN / "contracts/events").glob(f"{name}.v*.json"))
    schema = json.loads(files[-1].read_text())  # newest version
    return files[-1].stem, Draft202012Validator(schema)


def append(name, author, **body):
    """Only the orchestrator calls this. Every event is checked against its domain contract."""
    version, validator = contract(name)
    ev = {"event_id": f"e{len(events) + 1}", "case_id": CASE, "occurred_at": tick(0),
          "author": author,                       # who produced the content: agent, rule or person
          "recorded_by": f"orchestrator:wf.v{WORKFLOW['version']}",  # who wrote the event: always the orchestrator
          "domain_version": DOMAIN_VERSION, **body}
    errors = [e.message for e in validator.iter_errors(ev)]
    if errors:
        raise SystemExit(f"Event {name} breaks contract {version}: {errors}")
    ev["type"] = name
    events.append(ev)
    say(f"    + {ev['event_id']:<4} {name:<18} {short(body)}   by {author}")
    return ev


def short(body):
    s = ", ".join(f"{k}={v}" for k, v in body.items() if k not in ("inputs",))
    return s if len(s) < 90 else s[:87] + "..."


# ---------------------------------------------------------------- projection
def project():
    """Builds the case record from events. Nobody writes the record directly."""
    rec = {"case_id": CASE, "status": "received", "facts": {}, "observations": {}, "conflicts": [],
           "checks": [], "decision": None, "summary": None, "pricing": None,
           "versions": {"domain": DOMAIN_VERSION, "workflow": WORKFLOW["version"], "prompts": {}}}
    for e in events:
        t = e["type"]
        if t == "SubmissionReceived":
            rec["broker"] = e["broker"]
        elif t == "ValueObserved":
            rec["observations"].setdefault(e["field"], []).append(
                {"value": e["value"], "source": e["source"], "confidence": e["confidence"], "event": e["event_id"]})
        elif t == "FactAccepted":
            obs = rec["observations"].get(e["field"], [])
            src = [o for o in obs if o["event"] in e["basis"]]
            rec["facts"][e["field"]] = {"value": e["value"], "basis": e["basis"],
                                        "source": src[0]["source"] if src else "person",
                                        "confidence": min((o["confidence"] for o in src), default=1.0),
                                        "author": e["author"], "accepted_at": e["occurred_at"]}
        elif t == "ConflictDetected":
            rec["conflicts"].append({"field": e["field"], "status": "open", "event": e["event_id"],
                                     "values": [o["value"] for o in rec["observations"][e["field"]]]})
        elif t == "ConflictResolved":
            for c in rec["conflicts"]:
                if c["event"] == e["conflict_event_id"]:
                    c.update(status="resolved", resolved_by=e["author"], reason=e["reason"])
        elif t == "RuleEvaluated":
            rec["checks"].append({"rule": e["rule_id"], "outcome": e["outcome"], "status": "open"})
        elif t == "SubmissionReferred":
            rec["decision"] = {"type": "referred", "reason": e["reason"], "by": e["author"]}
            rec["status"] = "referred"
        elif t == "ReferralCleared":
            for c in rec["checks"]:
                if c["rule"] == e["rule_id"]:
                    c.update(status="cleared", by=e["author"], reason=e["reason"])
            if all(c["status"] == "cleared" for c in rec["checks"] if c["outcome"].startswith("refer")):
                rec["decision"] = {"type": "referral cleared", "by": e["author"]}
                rec["status"] = "in_review"
        elif t == "SummaryAccepted":
            rec["summary"] = e["bullets"]
        elif t == "PricingSuggested":
            rec["pricing"] = {"rate_band": e["rate_band"], "deductible_options": e["deductible_options"]}
        elif t == "RiskBound":
            rec["status"] = "bound"
            rec["policy_ref"] = e["policy_ref"]
        m = re.match(r"agent:(\w+)\.(v\d+)", e["author"])
        if m:
            rec["versions"]["prompts"][m.group(1)] = m.group(2)
    return rec


# ---------------------------------------------------------------- guards (workflow.yaml `when:` names)
def open_conflicts(rec):
    return [c for c in rec["conflicts"] if c["status"] == "open"]


def open_referrals(rec):
    return [c for c in rec["checks"] if c["outcome"].startswith("refer") and c["status"] == "open"]


GUARDS = {
    "referred_or_conflicts_open": lambda r: bool(open_referrals(r) or open_conflicts(r)),
    "ready_to_price": lambda r: not open_referrals(r) and not open_conflicts(r),
    "declined": lambda r: r["status"] == "declined",
}


# ---------------------------------------------------------------- agent call assembly
BRIEF_SECTIONS = {"glossary": "## 2. Glossary", "hard_rules": "## 3. Hard rules",
                  "decision_ownership": "## 4. Decision ownership", "facts_and_evidence": "## 5. Facts and evidence"}


def brief_section(name):
    text = (DOMAIN / "brief/brief.md").read_text()
    start = text.index(BRIEF_SECTIONS[name])
    end = text.find("\n## ", start + 1)
    return text[start:end if end > 0 else None].strip()


def input_slice(spec, rec):
    out = {}
    for item in spec:
        if item == "documents":
            out["documents"] = SUBMISSION["documents"]
        elif item == "case.header":
            out["case"] = {"case_id": CASE, "broker": SUBMISSION["broker"]}
        elif item.startswith("case."):
            key = item.split(".", 1)[1]
            out[key] = rec.get(key)
        elif item == "reference.appetite":
            out["appetite"] = (DOMAIN / "reference/appetite.csv").read_text().splitlines()
    return out


def call_agent(name, rec):
    """Assemble prompt + brief sections + schema + input slice, 'call' the agent, validate its proposal."""
    global model_calls
    cfg = AGENTS[name]
    prompt_file = TEAM / cfg["prompt"]
    version = re.search(r"\.(v\d+)\.md$", cfg["prompt"]).group(1)
    request = {
        "instructions": prompt_file.read_text(),
        "brief": {s: brief_section(s) for s in cfg["brief_sections"]},
        "output_schema": cfg["output_schema"],
        "input": input_slice(cfg["input"], rec),
    }
    say(f"    -> {name}.{version}: brief sections {cfg['brief_sections']}, input {list(request['input'])},"
        f" not given {cfg.get('not_given', [])}")
    canned = OUTPUTS[name]
    model_calls += canned["model_calls"]
    for i in range(canned["model_calls"]):
        trace.append({"case": CASE, "agent": f"{name}.{version}", "call": i + 1, "at": tick(0),
                      "request_chars": len(json.dumps(request)), "brief_sections": cfg["brief_sections"],
                      "domain_version": DOMAIN_VERSION, "via": "ai-gateway"})
    proposal = canned["output"]
    schema = json.loads((TEAM / cfg["output_schema"]).read_text())
    errs = [e.message for e in Draft202012Validator(schema).iter_errors(proposal)]
    if errs:
        raise SystemExit(f"{name} proposal rejected: {errs}")  # in production: retry once, then human_check
    say(f"    <- proposal passed {cfg['output_schema']}")
    return proposal, f"agent:{name}.{version}"


# ---------------------------------------------------------------- steps
def step_received(rec):
    append("SubmissionReceived", f"orchestrator:wf.v{WORKFLOW['version']}",
           broker=SUBMISSION["broker"], channel=SUBMISSION["channel"])


def step_extract(rec):
    proposal, author = call_agent("extract", rec)
    for field, obs in proposal.items():
        obs_list = obs if isinstance(obs, list) else [obs]
        ids = [append("ValueObserved", author, field=field, value=o["value"], source=o["source"],
                      confidence=o["confidence"])["event_id"] for o in obs_list]
        values = {json.dumps(o["value"]) for o in obs_list}
        if len(values) == 1:
            append("FactAccepted", f"orchestrator:wf.v{WORKFLOW['version']}", field=field,
                   value=obs_list[0]["value"], basis=ids)
        else:
            append("ConflictDetected", f"orchestrator:wf.v{WORKFLOW['version']}", field=field,
                   observation_event_ids=ids)


def rule_inputs(rec):
    facts, obs = rec["facts"], rec["observations"]
    tiv_values = [o["value"] for o in obs.get("tiv", [])]
    tiv = facts["tiv"]["value"] if "tiv" in facts else max(tiv_values)  # conflict open: use the higher value
    vessels = facts.get("conveyances", {}).get("value", [])
    key = [o["confidence"] for f in ("insured", "class", "tiv", "cargo_type") for o in obs.get(f, [])]
    return {"sanctions_hit": any(v in SANCTIONS for v in vessels), "tiv_gbp": tiv,
            "cargo_type": facts.get("cargo_type", {}).get("value"), "min_key_confidence": min(key)}


OPS = {"eq": lambda a, b: a == b, "gt": lambda a, b: a is not None and a > b,
       "lt": lambda a, b: a is not None and a < b, "in": lambda a, b: a in b}


def step_rules(rec):
    inputs = rule_inputs(rec)
    say(f"    rules engine inputs: {inputs}")
    fired = [r for r in RULES if OPS[r["when"]["op"]](inputs.get(r["when"]["field"]), r["when"]["value"])]
    author = f"rules-engine:domain.v{DOMAIN_VERSION}"
    for r in fired:
        append("RuleEvaluated", author, rule_id=r["id"], outcome=r["then"], inputs=inputs)
    refer = [r for r in fired if r["then"].startswith("refer")]
    if refer:
        append("SubmissionReferred", author, reason="; ".join(r["reason"] for r in refer), rule_id=refer[0]["id"])
    if not fired:
        say("    no hard rule fired")


FORBIDDEN = re.compile(r"\b(quote|bind|decline|accept)\b", re.I)


def step_triage(rec):
    proposal, author = call_agent("triage", rec)
    if any(FORBIDDEN.search(b) for b in proposal["bullets"]):
        raise SystemExit("triage proposal rejected: contains decision words")
    append("SummaryAccepted", author, bullets=proposal["bullets"])


def step_price(rec):
    proposal, author = call_agent("price", rec)
    append("PricingSuggested", author, **proposal)


def step_human(state, rec):
    for a in HUMAN.get(state, []):
        tick(45 if state == "underwriter_review" else 15)
        who = f"person:{a['by']}"
        if a["type"] == "ReferralCleared":
            append("ReferralCleared", who, rule_id=a["rule_id"], reason=a["reason"])
        elif a["type"] == "ConflictResolved":
            conflict = next(c for c in rec["conflicts"] if c["field"] == a["field"] and c["status"] == "open")
            ev = append("ConflictResolved", who, field=a["field"], value=a["value"], reason=a["reason"],
                        conflict_event_id=conflict["event"])
            append("FactAccepted", f"orchestrator:wf.v{WORKFLOW['version']}", field=a["field"], value=a["value"],
                   basis=[ev["event_id"]])
        elif a["type"] == "RiskBound":
            append("RiskBound", who, policy_ref=a["policy_ref"], bound_by=a["by"])
        rec = project()


RUN = {"received": step_received, "extract": step_extract, "rules": step_rules,
       "triage": step_triage, "price": step_price}


def next_state(state, rec):
    nxt = WORKFLOW["states"][state].get("next")
    if isinstance(nxt, str):
        return nxt, "always"
    for option in nxt:
        if "when" in option and GUARDS[option["when"]](rec):
            return option["goto"], f"guard `{option['when']}` is true"
        if "else" in option:
            return option["else"], "no guard matched (else)"
    raise SystemExit(f"no transition from {state}")


# ---------------------------------------------------------------- main loop
def main():
    state = "received"
    say(f"Case {CASE}: workflow {WORKFLOW['workflow']} v{WORKFLOW['version']}, domain v{DOMAIN_VERSION}\n")
    while True:
        tick()
        say(f"[{clock:%H:%M}] state: {state}")
        rec = project()
        cfg = WORKFLOW["states"][state]
        if cfg.get("end"):
            break
        if "wait_for" in cfg:
            say("    waiting for a person on the workbench")
            step_human(state, rec)
        else:
            RUN[state](rec)
        if model_calls > WORKFLOW["budget"]["model_calls"]:
            raise SystemExit("budget breached -> human_check")
        rec = project()
        state, why = next_state(state, rec)
        say(f"    next: {state}  ({why})\n")

    rec = project()
    rec.pop("observations")
    say("FINAL CASE RECORD (projection of events)")
    say(json.dumps(rec, indent=2))
    say(f"\nEVENT STORE: {len(events)} events · TRACE LOG: {len(trace)} model calls "
        f"(budget {WORKFLOW['budget']['model_calls']})")

    # assertions used in CI
    assert rec["status"] == "bound", rec["status"]
    assert rec["facts"]["tiv"]["value"] == 12_400_000
    assert all(c["status"] == "resolved" for c in rec["conflicts"])
    assert any(e["type"] == "RuleEvaluated" and e["rule_id"] == "R1" for e in events)
    assert model_calls == 4
    assert not any(e["author"].startswith("agent:") and e["type"] in
                   ("SubmissionReferred", "ReferralCleared", "RiskBound", "ConflictResolved") for e in events), \
        "an agent made a decision"
    print(f"Simulation passed: {CASE} bound as {rec['policy_ref']} after {len(events)} events and {model_calls} model calls.")


if __name__ == "__main__":
    main()
