# Changelog

All releases of this domain. Each entry: what changed, why, who approved, decision record.

## 2.0.0 — observations, conflicts and the example team repo
- New event `ValueObserved.v1`: what one source says about a field. Facts are now only agreed values.
- Breaking: `FactAccepted.v2` (adds `basis`, drops per-source fields) and `ConflictDetected.v2` (points at observations). v1 kept and marked deprecated.
- New events: `ConflictResolved`, `RuleEvaluated`, `ReferralCleared`, `SummaryAccepted`, `PricingSuggested`. All events carry optional `recorded_by`.
- Brief and glossary: observation vs fact vs proposal; only the orchestrator records events.
- Added `consumers/example-team-repo/`: prompts, agents.yaml, workflow.yaml, schemas and a runnable end-to-end simulation of case S-1042.
- Added docs: concepts and FAQ, S-1042 walkthrough.

## 1.0.0 — template
- Initial domain brief, glossary, hard rules R1–R4, field and event contracts, example reference data and evaluation case.
- Decision records 0001 (use decision records) and 0002 (authority limit, example).
