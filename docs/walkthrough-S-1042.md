# Walkthrough: case S-1042, end to end

One synthetic marine cargo submission, from the broker's email to a bound risk. Every event below is produced by
[`consumers/example-team-repo/orchestrator/simulate.py`](../consumers/example-team-repo/orchestrator/simulate.py);
the full output is in [`expected-run.txt`](../consumers/example-team-repo/fixtures/S-1042/expected-run.txt).
Run it yourself:

```bash
pip install pyyaml jsonschema
python consumers/example-team-repo/orchestrator/simulate.py
```

![The pattern](img/pattern.jpg)

> Agents propose. The orchestrator validates and records. People decide. The case record is rebuilt from events.

---

## 0. The submission arrives

Howden emails a cargo renewal for Acme Logistics with `slip.pdf` and `sov.xlsx`. The orchestrator opens the case.

```
e1  SubmissionReceived  broker=Howden, channel=email          author: orchestrator
```
Workflow `received → extract` has no guard, so the next step is **extract**.

## 1. Extract

**What the orchestrator sends** (assembled from `agents.yaml`):

| Part | Content | From |
|---|---|---|
| Prompt | `extract.v9`: extract every field with value, source, confidence; if documents disagree return both | Team repo |
| Brief sections | `glossary` (what TIV, AOC, sanctions hit mean), `facts_and_evidence` (never pick between sources) | Domain repo v2.0.0 |
| Output schema | `schemas/extract-output.json` | Team repo |
| Input | The two documents and the case header | Case |
| Not given | Hard rules, appetite, pricing, other cases, earlier attempts | — |

**What comes back** (a proposal; 2 model calls, both in the trace log):
```json
"tiv": [ { "value": 12400000, "source": "sov.xlsx totals", "confidence": 0.92 },
         { "value": 12100000, "source": "slip p.14",       "confidence": 0.81 } ]
```
plus insured, class, currency, AOC, cargo type and conveyances, each with a source.

**The orchestrator validates** it against the schema, then records each value as an **observation**. Where a field has
one value, it becomes a **fact**. Where it has two different values, it raises a **conflict** instead of choosing:

```
e2   ValueObserved     insured = Acme Logistics Ltd (slip p.1, 0.98)     author: agent:extract.v9
e3   FactAccepted      insured, basis [e2]                               author: orchestrator
...
e8   ValueObserved     tiv = 12,400,000 (sov.xlsx totals, 0.92)          author: agent:extract.v9
e9   ValueObserved     tiv = 12,100,000 (slip p.14, 0.81)                author: agent:extract.v9
e10  ConflictDetected  tiv: [e8, e9]                                     author: orchestrator
...
e15  ValueObserved     conveyances = [MV Northern Star] (slip p.6, 0.95)  author: agent:extract.v9
e16  FactAccepted      conveyances, basis [e15]                          author: orchestrator
```

Every event also carries `recorded_by: orchestrator` and `domain_version: 2.0.0`. Agents produce content; only the
orchestrator writes.

## 2. Hard rules (no model)

The rules engine runs `domain/rules/hard-rules.yaml` on the case. With the TIV conflict still open it uses the higher
value, £12.4m, to be safe.

| Rule | Input | Result |
|---|---|---|
| R1 sanctions | Vessel "MV Northern Star" matches the screening list | **Fires: refer** |
| R2 authority | TIV £12.4m vs £15m limit | No |
| R3 excluded cargo | General cargo | No |
| R4 confidence | Lowest key confidence 0.81 vs 0.8 | No |

```
e17  RuleEvaluated       R1 → refer                         author: rules-engine (domain 2.0.0)
e18  SubmissionReferred  "Possible sanctions hit", R1        author: rules-engine
```

## 3. Triage (summary only)

Triage gets the case's facts, conflicts, checks and decision, plus the brief sections `hard_rules` and
`decision_ownership`. It does **not** get the documents. It cannot override the referral.

```
e19  SummaryAccepted  3 bullets                              author: agent:triage.v4
     • General cargo via Howden; TIV £12.4m per SOV, slip p.14 says £12.1m (conflict open)
     • Vessel MV Northern Star: possible sanctions match, referred under R1
     • Otherwise within appetite (general cargo, worldwide) and authority (£15m)
```
The orchestrator rejected nothing here, but it checks: at most three bullets, and no decision words such as
"quote", "bind" or "decline".

**Next step:** guard `referred_or_conflicts_open` is true, so the case goes to **underwriter_review**, not to pricing.

## 4. The underwriter

J. Smith opens the case. Every line links to its source page or cell. She checks the vessel's IMO number and calls the
broker. Each action becomes an event with her name and a reason:

```
e20  ReferralCleared   R1: "Different vessel, IMO number does not match the listed ship"   author: J. Smith
e21  ConflictResolved  tiv = 12,400,000: "SOV is current, confirmed with broker by phone" author: J. Smith
e22  FactAccepted      tiv = 12,400,000, basis [e21]                                      author: orchestrator
```

**Next step:** guard `ready_to_price` (no open referral, no open conflict) is true, so the next step is **price**.

## 5. Price (a suggestion)

Price gets agreed facts only. It suggests; the underwriter sets the price.
```
e23  PricingSuggested  band B, deductibles [10,000, 25,000]  author: agent:price.v3
```

## 6. Quote and bind

```
e24  RiskBound  MC-2027-0481  author: J. Smith
```
In production the orchestrator would now send the bound risk to the policy system (for a PAS without an API, through
its file import) and publish `RiskBound` for the claims team.

## The final case record

```yaml
case_id: S-1042        status: bound        policy_ref: MC-2027-0481
facts:
  insured:     Acme Logistics Ltd   slip p.1          0.98
  class:       marine_cargo         slip p.2          0.97
  currency:    GBP                  slip p.2          0.99
  tiv:         12,400,000           resolved by J. Smith (e21)
  aoc_limit:   10,000,000           slip p.3          0.95
  cargo_type:  general              slip p.2          0.90
  conveyances: [MV Northern Star]   slip p.6          0.95
conflicts:  tiv 12.4m vs 12.1m → resolved, J. Smith, "SOV is current…"
checks:     R1 sanctions → cleared, J. Smith, "Different vessel…"
summary:    3 bullets (triage v4)      pricing: band B, deductibles 10k / 25k
versions:   domain 2.0.0 · workflow v6 · extract v9 · triage v4 · price v3
```
24 events, 4 model calls against a budget of 6.

## What you can answer afterwards

| Question | Answer from |
|---|---|
| Why was it referred? | e17–e18: rule R1, vessel match, domain 2.0.0 |
| Who cleared it, and why? | e20: J. Smith, "Different vessel, IMO number does not match" |
| Where did £12.4m come from? | e8 (SOV), e21 (confirmed by the underwriter), e22 |
| What did the model actually see? | Trace log for `extract.v9` on S-1042 |
| Did any agent make a decision? | No. CI fails the simulation if one ever does |
| What would change with a new prompt? | Replay from e1 with `extract.v10` and compare |
| How much did the case cost in model calls? | 4 (extract 2, triage 1, price 1) |

## Try changing it

- In `fixtures/S-1042/agent-outputs.json`, make both TIV values the same. No conflict is raised, the fact is accepted
  directly, and only the referral sends the case to the underwriter.
- Remove the vessel from `sanctions-lookup.json` and the TIV conflict. The guard sends the case straight from triage
  to price.
- Raise a TIV above £15m. Rule R2 fires and refers the case to a senior underwriter.
- Make an agent output break its schema. The run stops, because nothing invalid is ever recorded.
