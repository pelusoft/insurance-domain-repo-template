# Glossary: Marine Cargo

Longer definitions. Keep `brief.md` short; detail lives here.

| Term | Definition | Field |
|---|---|---|
| TIV | Total insured value across all conveyances and locations, in policy currency. Taken from the SOV totals unless the slip states otherwise. | `tiv` |
| AOC | Any one conveyance: the maximum the policy pays for loss on a single vessel, aircraft or vehicle. | `aoc_limit` |
| Line size | Our share of the risk, as a percentage of the order. | `line_size_pct` |
| Sanctions hit | A possible match on a sanctions list for insured, owner, vessel (IMO number) or port. "Possible" is enough to refer. | `sanctions_hit` |
| Conveyance | A vessel, aircraft or vehicle carrying the cargo. | `conveyances[]` |
| Observation | What one source says about a field, after the agent's output passed validation. True about the document, not yet agreed. | event `ValueObserved` |
| Fact | One agreed value for a field: sources agreed, or a person resolved a conflict. | event `FactAccepted` |
| Proposal | An agent's raw output before validation. Never written to the case record; kept in the trace log. | — |
| Conflict | Two accepted facts about the same field that disagree. | event `ConflictDetected` |
| Decision | A judgement based on facts that changes what happens next. Made by rules or people, never by an agent. | events `SubmissionReferred`, `ReferralCleared`, `RiskBound` |
| Case record | The current state of one case, built from its events: facts, open conflicts, checks, decisions, next step, versions. | `contracts/case-record.schema.json` |
| Event store | Every event for every case, append-only. The full history. | — |
| Trace log | Every model call: prompt version, input, output, cost, time. Audit and debugging only; never fed back into a prompt. | — |
