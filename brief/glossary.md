# Glossary: Marine Cargo

Longer definitions. Keep `brief.md` short; detail lives here.

| Term | Definition | Field |
|---|---|---|
| TIV | Total insured value across all conveyances and locations, in policy currency. Taken from the SOV totals unless the slip states otherwise. | `tiv` |
| AOC | Any one conveyance: the maximum the policy pays for loss on a single vessel, aircraft or vehicle. | `aoc_limit` |
| Line size | Our share of the risk, as a percentage of the order. | `line_size_pct` |
| Sanctions hit | A possible match on a sanctions list for insured, owner, vessel (IMO number) or port. "Possible" is enough to refer. | `sanctions_hit` |
| Conveyance | A vessel, aircraft or vehicle carrying the cargo. | `conveyances[]` |
| Fact | One field, one value, with source, author, confidence and time, accepted after validation. | event `FactAccepted` |
| Observation | Something an agent read or said that has not been validated. Lives in the trace log, never in the case record. | — |
| Conflict | Two accepted facts about the same field that disagree. | event `ConflictDetected` |
| Decision | A judgement based on facts that changes what happens next. Made by rules or people. | events `SubmissionReferred`, `RiskBound` |
