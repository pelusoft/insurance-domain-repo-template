# Concepts and FAQ

Plain answers to the questions people ask when they first meet this pattern. The examples use the marine cargo
domain and case S-1042 from [`consumers/example-team-repo`](../consumers/example-team-repo).

> **This repository is the domain repo.** The folders at its root (`brief/`, `rules/`, `contracts/`, `reference/`,
> `eval/`) are the shared domain. There is no `domain/` folder here: `domain/` only exists inside a *team's* repo,
> where it is this repository pinned at a version. See [what is shared and what each team creates](#0-what-is-shared-and-what-each-team-creates).

**Contents**
0. [What is shared and what each team creates](#0-what-is-shared-and-what-each-team-creates)
1. [The five things you keep](#1-the-five-things-you-keep)
2. [Transcript, memory and CLAUDE.md](#2-transcript-memory-and-claudemd)
3. [Proposal, observation, fact, conflict, decision](#3-proposal-observation-fact-conflict-decision)
4. [The case record](#4-the-case-record)
5. [Event store, case record and trace log](#5-event-store-case-record-and-trace-log)
6. [The orchestrator](#6-the-orchestrator)
7. [Agents](#7-agents)
8. [Domain brief vs team instructions vs prompt](#8-domain-brief-vs-team-instructions-vs-prompt)
9. [Sharing across teams](#9-sharing-across-teams)
10. [Vendor "memory" products](#10-vendor-memory-products)
11. [Rules written twice](#11-rules-written-twice)
12. [Moving faster than the domain approval cycle](#12-moving-faster-than-the-domain-approval-cycle)
13. [Common mistakes](#13-common-mistakes)

---

## 0. What is shared and what each team creates

![Set up](img/how-to-use-setup.jpg)

![Run](img/how-a-case-runs.jpg)

There are **three levels**. Knowing which level a file sits at tells you who may change it.

| Level | Where it lives | Who owns it | Example |
|---|---|---|---|
| **1. Shared by everyone** | The domain repo (this template), pinned at `domain/` | Domain owners (underwriting, compliance, architecture) | The hard rule "TIV over £15m is referred" |
| **2. One per process** | The team repo for that process (one end-to-end flow, e.g. new-business submissions) | One **process owner** | The workflow: extract → rules → triage → review → price |
| **3. One per team inside a process** | Files inside that team repo | The team that owns that agent | The extract prompt and its output schema |

"Team repo" in this template means **the repo for one process**. One team may own it alone, or several teams may
work in it, each owning its own agents. What never happens: two teams each writing orchestrator code for the same
process, or two copies of the same prompt.

```
domain-marine-cargo/  (level 1)              submission-service/  (level 2: one process)       claims-service/  (level 2)
├── brief/        ┐                          ├── domain/ → v2.0.0   pinned, read-only           ├── domain/ → v2.0.0
├── rules/        │  same for                ├── CLAUDE.md          ┐                           ├── CLAUDE.md
├── contracts/    │  every team and          ├── workflow.yaml      │ process owner             ├── workflow.yaml
├── reference/    │  every process           ├── agents.yaml        │                           ├── agents.yaml
├── eval/         ┘                          ├── orchestrator/      ┘                           ├── orchestrator/
├── consumers/   ← starter files             ├── prompts/extract.v9.md      ┐ team-extract      ├── prompts/
└── docs/        ← guides                    ├── schemas/extract-output.json┘                   └── schemas/
                                             ├── prompts/triage.v4.md       ┐ team-triage
                                             └── schemas/triage-summary.json┘
```

### Level 1: same for every team (the domain repo, pinned at `domain/`)

Teams read these and never edit them in their own repos. Changes go to the domain repo by pull request.

| Item | What it is | Maintained by |
|---|---|---|
| `brief/brief.md` | The domain brief: scope, glossary, hard rules, who decides | Underwriting, architecture |
| `brief/glossary.md` | Full definitions | Underwriting |
| `brief/decisions/` | Why each rule exists, who approved it | Domain owners |
| `rules/hard-rules.yaml`, `rules/tests/` | Hard rules as code, with tests | Underwriting, compliance |
| `contracts/fields.schema.json` | Canonical fields | Architecture |
| `contracts/case-record.schema.json` | Shape of a case record | Architecture |
| `contracts/events/` | Events processes exchange (`RiskBound`, `FactAccepted`, …) | Architecture |
| `reference/` | Appetite, codes, or pointers to the owning system | Data owners |
| `eval/cases/` | Shared test cases every process must pass | Underwriting |
| `tools/validate.py`, `.github/`, `VERSION`, `CHANGELOG.md` | The domain repo's own checks, approvals and releases | Domain owners |

### Level 2: one per process, owned by the process owner (in the team repo)

The process owner is one person or team: a lead architect, a platform team, or the team that owns the service.
They approve every change to the flow.

| Item in the team repo | What it is | Start from |
|---|---|---|
| `domain/` | A pointer to the domain repo at a version, not a copy. The process owner decides when to bump it. | `git submodule add …` |
| `CLAUDE.md` | **Team instructions** for everyone working in this repo: imports `@domain/brief/brief.md`, then the process's own rules | `consumers/CLAUDE.md.example` |
| `workflow.yaml` | The process: states, guards, model-call budget | `consumers/example-team-repo/workflow.yaml` |
| `agents.yaml` | Which agents exist; for each, its prompt, brief sections, schema, input, what is not given | `consumers/example-team-repo/agents.yaml` |
| `orchestrator/` | The workflow engine code. **Generic**: it reads `workflow.yaml` and `agents.yaml`, so no team adds code for its own agent | `orchestrator/simulate.py` shows the logic |
| `.github/CODEOWNERS` | Who owns which files (below) | `consumers/example-team-repo/CODEOWNERS.example` |
| `.github/workflows/block-domain-edits.yml` | Stops local edits to `domain/` | `consumers/block-domain-edits.yml` |
| Event store, case records, trace log | The process's runtime data (not in git) | — |

### Level 3: one per team inside the process (its own agents)

| Item | What it is | Start from |
|---|---|---|
| `prompts/<agent>.vN.md` | **The agent prompt** | `consumers/example-team-repo/prompts/` |
| `schemas/<agent>-output.json` | The JSON that agent must return | `consumers/example-team-repo/schemas/` |
| Test cases for that agent | Its evaluation cases, on top of the shared ones | `fixtures/` as an example |

### How the ownership is enforced

GitHub's CODEOWNERS file in the team repo makes it mechanical: a pull request touching a file needs its owner's
approval.

```
/workflow.yaml            @your-org/process-owner
/orchestrator/            @your-org/process-owner
/agents.yaml              @your-org/process-owner
/prompts/extract.*        @your-org/team-extract
/schemas/extract-output.* @your-org/team-extract
/prompts/triage.*         @your-org/team-triage
/schemas/triage-summary.* @your-org/team-triage
```

**What each team can change on its own, and what needs the process owner:**

| Change | Who approves |
|---|---|
| Improve the extract prompt (v9 → v10), tighten its output schema | Team extract alone |
| Give triage one more brief section, or a bigger model-call budget | Process owner (`agents.yaml`, `workflow.yaml`) |
| Add a step, e.g. "if triage is unsure, ask a person" | Process owner (`workflow.yaml`, maybe `orchestrator/`) |
| Change a hard rule, a field or an event | Domain owners, in the domain repo; then the process owner bumps `domain/` |

### Two processes, or one?

- **Steps of one end-to-end process** (extract, triage and price run on the same case, one after the other, with
  shared guards, like S-1042): **one team repo, one orchestrator**, several teams, split by CODEOWNERS as above.
- **Separate processes** (new business and claims, or two products with their own release cycles): **one team repo
  and one orchestrator each**. They never touch each other's code; they connect only through events whose contracts
  are in the domain repo (`domain/contracts/events/`).

```
submission-service (orchestrator A)                claims-service (orchestrator B)
... → RiskBound ─────────── event ───────────────▶ listens, opens the policy record
      contract: domain/contracts/events/RiskBound.v1.json
```

- **The same agent needed by two processes:** one team owns it and runs it as a service; the other process calls it.
  Never two copies of the same prompt.

### Template help (read once, not used day to day)

| Item | Purpose |
|---|---|
| `consumers/` | Starter files and a worked example team repo. Copy the pattern once into your own repo. |
| `docs/` | The GitHub page, this guide, the S-1042 walkthrough |
| `README.md` | How to use the template |

**Same names, different contents.** Every team repo has a `CLAUDE.md`, `agents.yaml` and `prompts/`, because the
pattern is the same. What is *inside* them differs: new business extracts slips and SOVs; claims extracts loss
notices. What is identical everywhere is `domain/`.

---

## 1. The five things you keep

| Thing | What it is | Where it lives | Who writes it |
|---|---|---|---|
| **Domain brief** | Definitions, hard rules, who decides what | Domain repo `brief/` | Domain owners, by pull request |
| **Prompts** | How each agent does its one job | Team repo `prompts/` | The team |
| **Event store** | Every fact and decision for every case, append-only | Database | Orchestrator only |
| **Case record** | The current state of one case, built from its events | Projection of the event store | Nobody directly; rebuilt from events |
| **Trace log** | Every model call: what went in, what came out, cost | Log store, access-controlled | AI gateway |

## 2. Transcript, memory and CLAUDE.md

**What is a transcript?** The word-for-word record of a conversation with a model: every message in and out, every
tool call and result. For one submission it can run to tens of thousands of words.

**Why not use the transcript as memory?** Models remember nothing between calls; whatever they need must be sent each
time. Re-sending the transcript makes every call longer and more expensive, carries old guesses forward ("TIV looks
like £12.1m?"), and lets two agents read the same chat differently.

**So do we stop storing prompts and transcripts?** No. Keep them, in the **trace log**, for audit and debugging. Just
never feed them back into a prompt. Pull the facts out into events as you go.

**What is CLAUDE.md, in these terms?** In Claude Code, `CLAUDE.md` is a short file of instructions and project facts
that every session reads first. It is closest to the **standing brief**: the same for every task, changed on purpose.
The mapping:

| Coding with Claude Code | AI intake at an insurer |
|---|---|
| `CLAUDE.md`: instructions, conventions, project facts | Domain brief (shared) + team instructions (each team's CLAUDE.md): definitions, rules, how the team works |
| The codebase and git history: current state, every change and its author | Case record + event store: current state, every fact and its author |
| The chat session | The trace log: useful to look back at, not something you build on |
| Sub-agents with their own clean context | Stateless agents with one job and a narrow input |
| Tests run on every change | Evaluation set run on every prompt or domain change |

## 3. Proposal, observation, fact, conflict, decision

| Term | Meaning | S-1042 example | Recorded as |
|---|---|---|---|
| **Proposal** | An agent's raw JSON output, before validation | Extract returns two TIV values | Trace log only |
| **Observation** | What one source says, after validation | "SOV totals say £12.4m" | `ValueObserved` |
| **Fact** | One agreed value for a field | `tiv = £12.4m` | `FactAccepted` |
| **Conflict** | Observations for the same field disagree | SOV £12.4m vs slip p.14 £12.1m | `ConflictDetected` |
| **Decision** | A judgement that changes what happens next | Refer under R1; referral cleared; bound | `SubmissionReferred`, `ReferralCleared`, `RiskBound` |

**What makes something a fact?** It is about one thing (one field, one value), it has a source you can follow
(a page, a cell, a person), and it is replaced, never edited: a correction is a new event that supersedes the old one.
"Fact" means *accepted as true for now, with the evidence attached*, not truth with a capital T.

**Why would two sources disagree?** Very often in real submissions: the slip was drafted from last year's figures and
the SOV updated later; one figure includes stock in transit and the other doesn't; currency conversion or rounding; a
copy-paste error. That is why the system never picks: a person resolves it, with a reason
(`ConflictResolved`: "SOV is current, confirmed with broker").

## 4. The case record

**What is it?** The current state of one case, rebuilt from its events. It answers "where are we now, and why?"

| Section | Contents | S-1042 example |
|---|---|---|
| Header | Case id, broker, status | `S-1042 · Howden · bound` |
| Facts | Field, value, source, confidence, author, time, basis | `tiv: £12.4m · basis e21 (J. Smith)` |
| Conflicts | Field, values, open or resolved, by whom, why | `tiv: 12.4m vs 12.1m → resolved, J. Smith` |
| Checks | Hard rules that fired, open or cleared | `R1 sanctions → cleared, J. Smith` |
| Decision | Current decision and who made it | `referral cleared` |
| Summary, pricing | Accepted agent outputs, clearly marked as such | 3 bullets; band B |
| Versions | Domain, workflow, prompts that touched the case | `domain 2.0.0 · wf v6 · extract v9` |

**What it does not contain:** transcripts or prompts (trace log), the documents themselves (pointers only), rejected
proposals (trace log), the history of each field (event store), other cases.

**Does every agent get the whole record?** No. Each gets the slice listed under `input` in `agents.yaml`. Triage gets
facts, conflicts, checks and the decision; Price gets agreed facts only.

**Who generates it?** Nobody writes it. The orchestrator appends events; a projection (code, not a model) reads the
events and builds the record. Change the projection, replay the events, and you get a corrected record.

## 5. Event store, case record and trace log

| | Event store | Case record | Trace log |
|---|---|---|---|
| Answers | How did we get here? | Where are we now? | What exactly did the model see and say? |
| Holds | Every accepted observation, fact, conflict, decision | Latest state only | Every model call |
| Changes by | Append only | Rebuilt from events | Append only |
| Fed to agents? | No | A slice of it, yes | **Never** |
| Read by | Auditors, replay, other teams (selected events) | Agents, underwriters | Engineers, audit, cost analysis |

**Is the case record "all the events"?** No. The event store is all the events; the case record is the summary of
where they leave the case. Four TIV events become one line: `tiv: £12.4m, resolved by J. Smith`.

## 6. The orchestrator

**What does it do?** Runs the process. For each step it decides what's next, builds the agent's request, validates the
answer, records events, and moves on. See the loop in the [example team repo README](../consumers/example-team-repo/README.md).

**How does it make decisions?** It doesn't think. It follows a state machine (`workflow.yaml`) whose transitions are
guarded by named functions over the case record, for example `referred_or_conflicts_open` or `ready_to_price`. Same
record, same next step, every time. In S-1042 at 09:16 the record had an open referral, so the guard sent the case to
`underwriter_review`, not `price`.

| Decision | Source |
|---|---|
| Next step | Workflow guards |
| Is a proposal acceptable | Schemas and validation |
| Refer, refer to senior, human check | Rules engine (domain hard rules) |
| When to stop trying | Retries, budget, timeouts |
| Judgement calls | People |

**Can a model help route?** Yes, as just another agent: it proposes (`class: marine_cargo, confidence 0.93`), the
orchestrator validates, and a guard decides (`confidence < 0.8 → human`). The model informs the route; a rule picks it.

**Does the orchestrator write the case record?** It writes **events**. The record is built from them. Writing the
record directly would lose the history of how each value changed and who changed it, and you could not replay a case.

**What do I build it with?** A workflow engine: Azure Durable Functions, Temporal or AWS Step Functions give you
states, retries, timeouts, waiting for a person and a history of every step. `simulate.py` is a teaching model of one.

## 7. Agents

**What is an agent here?** A stateless worker with one job, a fixed input and a fixed output schema. It returns a
proposal and has no authority: it cannot write, decide, refer, quote or call another agent.

**Does the agent read the brief itself?** No. The orchestrator sends it the brief **sections** it needs, chosen in
`agents.yaml`. That guarantees every agent uses the same pinned version, keeps the input small, and makes the trace
log show exactly what each call was given.

**Why are some things deliberately not given?** Extract is not given the hard rules or appetite, so it can't start
judging the risk. Price is not given the documents or conflicts, so it only rates agreed facts.

**How do I stop too many model calls?** Process in code (agents never call agents), rules before models, one structured
call instead of a chat, a call budget per case (`budget.model_calls` in `workflow.yaml`), and caching by document hash.

## 8. Domain brief vs team instructions vs prompt

| | Domain brief (`brief.md`) | Team instructions (`CLAUDE.md`) | Prompt |
|---|---|---|---|
| Says | What the business means and requires | How this team's system is built | How one agent does one job |
| Example | "TIV = total insured value across all conveyances" | "Agents never call agents; only the orchestrator writes events" | "Return both values if two documents disagree" |
| Lives in | Domain repo | Team repo | Team repo |
| Owner | Underwriting, compliance, architecture | The team | The team |
| Changes | Rarely, with approval | When the architecture changes | Weekly, as agents improve |

**Is CLAUDE.md the brief?** No. The word *brief* only ever means the shared domain brief, `domain/brief/brief.md`,
identical for every team. Each team's `CLAUDE.md` holds **team instructions**: its first line imports the shared brief,
and the rest is that team's own rules.

```
intake-service/CLAUDE.md                 claims-service/CLAUDE.md
@domain/brief/brief.md   ← same brief    @domain/brief/brief.md   ← same brief
## This team            ← different     ## This team            ← different
- extract, triage, price                 - extract, coverage, reserve
```

**Does the brief contain prompts?** No. Prompts never restate definitions either; they rely on the brief sections the
orchestrator sends with them, so a changed definition reaches every agent at the next release.

**What must never go in the domain brief?** Model names, prompts, agent names, workflows, budgets, real client data,
and anything that changes weekly.

## 9. Sharing across teams

**Should other teams use the same brief?** Yes: one versioned domain brief, imported by every team (git submodule or
internal package), pinned and upgraded on purpose after running the team's evaluation set.

**What is shared and what isn't?**

| Shared (domain repo, versioned) | Local to each team | Never shared |
|---|---|---|
| Domain brief, glossary, decisions | Team instructions (CLAUDE.md), prompts, workflow | Trace logs (contain documents and raw outputs) |
| Event contracts and field definitions | Event store and case records | Personal "memory" of individual users |
| Reference data or pointers | Evaluation runs and results | Case data, personal data, secrets |
| Shared evaluation cases | Agent and model choices | |

**How do teams exchange case data?** Through **events**, not databases. Intake publishes `RiskBound`; claims subscribes.
Each team keeps its own records, and access to personal data stays controlled.

## 10. Vendor "memory" products

**If CLAUDE.md is enough, why do vendors sell memory?** Because memory matters; a transcript just isn't memory. Good
memory products pull durable facts out of conversations and bring back the relevant ones later. That is CLAUDE.md
written and searched automatically, which helps when there are thousands of users or cases.

**Can an insurer use it?** For people's preferences, yes ("this underwriter likes marine referrals summarised"). For
anything that drives a decision, no: it is usually free text the model wrote, without source, author or version. A fact
that declines a risk must answer "where did this come from?". That's the case record.

## 11. Rules written twice

Every hard rule is in plain English in `brief/brief.md` (for people and models) and as code in
`rules/hard-rules.yaml` (for the rules engine). A prompt that says "always refer sanctions hits" is a request; the
rules engine is the guarantee. The model still needs to know the rule, or its summaries will contradict it.
`tools/validate.py` fails CI if a rule is in one place and not the other.

## 12. Moving faster than the domain approval cycle

1. **Most changes aren't domain changes.** New prompts, agents and workflow steps stay in the team repo and wait for nobody.
2. **Additive changes get a fast lane.** A new optional field, event or glossary term needs one owner's approval.
   Changing what an existing rule or field means gets the full review.
3. **A temporary local override.** If a team truly can't wait, it adds the override to its team instructions (CLAUDE.md) with an expiry
   date and opens the domain pull request the same day. CI flags overrides past their expiry, so a workaround can't
   quietly become a fork.
4. **A review time the owners commit to**, so the fast path is the normal path.

## 13. Common mistakes

- Agents calling agents, so nobody owns the process or the cost.
- Passing chat history as memory.
- Letting an agent write to the record, so a hallucinated field becomes "fact".
- Picking one value when sources disagree.
- Restating definitions in prompts, so they drift.
- Re-implementing hard rules in prompt text instead of the rules engine.
- Feeding trace logs back into prompts.
- Copying the domain brief into each team repo instead of pinning one version.
