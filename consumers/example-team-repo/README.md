# Example team repo: `intake-service`

This folder shows what a **team's own repository** looks like when it uses the domain repo.
It is not part of the domain. In real life it would be a separate repository, with the domain pinned as a git
submodule at `domain/`. It sits here so you can see both sides, and run them together.

> If you only read one thing: **agents propose, the orchestrator validates and records, people decide.**

## What lives where

| | Domain repo (this repository's root) | Team repo (this folder) |
|---|---|---|
| Holds | What the business means and requires | How this team's system does its job |
| Examples | Glossary, hard rules, event contracts, evaluation cases | Prompts, agent config, workflow, team schemas, orchestrator code |
| Owned by | Underwriting, compliance, architecture | The team |
| Changes | Rarely, by pull request, released as a version | Often, as the team improves its agents |
| Versioned as | `domain v2.0.0` | `extract.v9`, `workflow v6` |

**The domain brief does not contain prompts.** Prompts are team implementation and change weekly; the brief holds
definitions and rules that change rarely and need business approval. The orchestrator combines the two at call time.

## Files

| File | What it is |
|---|---|
| `CODEOWNERS.example` | Who owns what: one process owner for the flow, each team for its own agents. Copy to `.github/CODEOWNERS`. |
| `domain/` | Empty placeholder. In a real team repo, the domain repo pinned as a git submodule. See its README. |
| `CLAUDE.md` | **Team instructions**: what developers' Claude Code sessions read first. Imports the domain brief with one `@` line, then adds the team's own rules. |
| `agents.yaml` | Each agent: its one job, prompt file, which brief sections it gets, its output schema, its input slice, what it is deliberately **not** given, and its call budget. |
| `workflow.yaml` | The orchestrator's state machine: states, guards, retries, waits for people, budget. |
| `prompts/` | One file per agent per version. *How* to do the job. Never restates a definition. |
| `schemas/` | The JSON each agent must return. Anything else is rejected. |
| `orchestrator/simulate.py` | A runnable end-to-end run of case S-1042 with canned agent outputs. |
| `fixtures/S-1042/` | The synthetic case: submission, canned agent outputs, the underwriter's actions, a stub sanctions lookup, and `expected-run.txt` (the full narrated output). |

## How one agent call is put together

The agent does not look anything up. The orchestrator builds one package per call:

```
prompts/extract.v9.md                 HOW to do the job                 (team repo)
+ brief sections: glossary,           WHAT the words mean, which         (domain repo, pinned version)
  facts_and_evidence                  rules hold
+ schemas/extract-output.json         the exact JSON to return           (team repo)
+ input slice: documents, case header the data for THIS case only        (case record + documents)
= one request to the Extract agent, sent through the AI gateway and written to the trace log
```

What Extract is **not** given, on purpose: hard rules, appetite, pricing, other cases, previous attempts, chat history.
Give a model the rules and it starts judging the risk; extraction should only extract.

## The loop the orchestrator runs

1. **Decide the next step** from `workflow.yaml` guards over the case record. Code, not a model.
2. **Build the request**: prompt + brief sections + schema + input slice.
3. **Call the agent** through the AI gateway. Every model call goes to the trace log.
4. **Validate the proposal** against the schema, value ranges, forbidden words, existing facts.
   Invalid → retry once, then a person. Nothing invalid is recorded.
5. **Record events**. Only the orchestrator writes. Each event says who produced the content (`author`) and that the
   orchestrator recorded it (`recorded_by`), and is checked against the domain's event contract.
6. **Project**: the case record is rebuilt from events. Nobody edits it.
7. **Repeat** until the case waits for a person, ends, or breaches its budget.

## Who decides what

| Decision | Made by |
|---|---|
| Which step comes next | Orchestrator: `workflow.yaml` guards |
| What a document says | Agent: a proposal |
| Whether a proposal is recorded | Orchestrator: validation |
| Whether two sources agree | Orchestrator: compares observations |
| Refer, refer to senior, human check | Rules engine: `domain/rules/hard-rules.yaml` |
| Clear a referral, resolve a conflict, set the price, bind | A person, with a reason |
| Anything at all | Never an agent |

## Run it

```bash
pip install pyyaml jsonschema
python consumers/example-team-repo/orchestrator/simulate.py
```

You will see each state, what each agent was given and not given, every event as it is recorded, why the orchestrator
chose each next step, and the final case record. CI runs it with `--quiet` and fails if, for example, an agent ever
authors a decision event, or the case uses more model calls than expected.

The step-by-step explanation of this run is in [`docs/walkthrough-S-1042.md`](../../docs/walkthrough-S-1042.md).
Concepts and common questions are in [`docs/concepts.md`](../../docs/concepts.md).

## Making changes in a team repo

- **Better prompt:** add `prompts/extract.v10.md`, point `agents.yaml` at it, run the evaluation set, merge.
- **New step or guard:** edit `workflow.yaml`, bump its version, run the simulation and evaluation set.
- **A definition or hard rule is wrong:** don't patch it here or in a prompt. Open a pull request in the domain repo.
  If you can't wait, see "moving faster than the domain approval cycle" in `docs/concepts.md`.
