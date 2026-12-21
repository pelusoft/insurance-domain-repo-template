# CLAUDE.md: intake-service (example team repo)

<!-- In a real team repo the domain is a git submodule at domain/ and this line reads:
     @domain/brief/brief.md
     Here the example lives inside the domain repo, so it points two levels up. -->
@../../brief/brief.md

## What this service does
Turns broker submissions (email, slip, SOV) into a case for underwriter review.
Agents extract, summarise and suggest. They never quote, bind, decline or refer.

## How it is built (keep to this)
- The orchestrator (`orchestrator/`) owns the process. Its steps and guards are in `workflow.yaml`.
- Each agent has one job, defined in `agents.yaml`: prompt, brief sections, output schema, input slice.
- Agents return JSON proposals only. The orchestrator validates them and records events.
- Only the orchestrator writes events. The case record is a projection of events; nobody edits it.
- Hard rules run in the rules engine from `domain/rules/hard-rules.yaml`. Never re-implement them in a prompt.
- Every event carries domain version, workflow version and prompt version.
- Every model call goes through the AI gateway and is written to the trace log. Traces are never fed back into prompts.

## Changing things
- Prompt change: edit `prompts/<agent>.vN.md` as a new version, bump it in `agents.yaml`, run the evaluation set.
- Workflow change: edit `workflow.yaml`, bump its version, run the simulation and the evaluation set.
- Domain change (a definition, a hard rule, an event contract): do NOT edit here. Open a pull request in the domain repo.

## Known quirks
- Some brokers put SOV totals in row 2, not the last row. Check both.
