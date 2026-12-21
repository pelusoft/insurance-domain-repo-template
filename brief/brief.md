# Domain brief: Marine Cargo

Version: see `/VERSION`. Owners: see `/.github/CODEOWNERS`. Changed by pull request only.
Teams import a pinned version. Do not copy this file; import it.

## 1. Scope
- Covers: marine cargo, open cover and single voyage.
- Excludes: hull, P&I, specie (separate domains).

## 2. Glossary
Full definitions in `glossary.md`. The essentials:
- **TIV**: total insured value across all conveyances and locations, in policy currency.
- **AOC**: any one conveyance limit.
- **Line size**: our share of the risk, as a percentage of the order.
- **Sanctions hit**: a possible match on insured, owner, vessel (IMO number) or port.
- **Observation**: what one source says about a field (event `ValueObserved`). True about the document, not yet agreed.
- **Fact**: one agreed value for a field (event `FactAccepted`): the sources agreed, or a person resolved a conflict.
- **Decision**: a judgement based on facts that changes what happens next.

## 3. Hard rules
Enforced by the rules engine (`/rules/hard-rules.yaml`). Never left to a model.
- **R1**: Possible sanctions hit → refer. No exceptions.
- **R2**: TIV above the authority limit (£15m) → refer to a senior underwriter. See decision 0002.
- **R3**: Excluded cargo (livestock, bloodstock, cash in transit) → refer.
- **R4**: Any key field with confidence below 0.8 → human check before triage.

## 4. Decision ownership
- Rules engine: referrals under R1–R4.
- Underwriter: appetite judgement, conflicts, overrides, all pricing, all quotes.
- Agents: extraction, summaries and suggestions only. Always proposals, never decisions.
- Agents never quote, bind, decline or send anything to a broker.

## 5. Facts and evidence
- Every value an agent reads is recorded as an observation with source (document and page or cell), author, confidence and time.
- Sources agree → the value becomes a fact. Sources disagree → raise `ConflictDetected`; the underwriter resolves it with a reason. Never pick silently.
- Only the orchestrator records events, after validating an agent's output. Agents propose; they never write.
- Corrections supersede earlier facts. Nothing is edited or deleted.

## 6. Contracts
- Fields: `/contracts/fields.schema.json`
- Case record: `/contracts/case-record.schema.json`
- Cross-team events: `/contracts/events/`

## 7. Reference data
- Appetite: `/reference/appetite.csv`. Sources and refresh: `/reference/SOURCES.md`.

## 8. Constraints
- Client data stays in approved regions and approved models only.
- Personal data is masked before any model call.
- Retention of events and traces: [set by your records policy].
