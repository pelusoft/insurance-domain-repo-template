# Insurance domain repository template

> **This repository is the domain repo.** The folders at its root (`brief/`, `rules/`, `contracts/`, `reference/`,
> `eval/`) are the shared domain, the same for every team. There is no `domain/` folder here: `domain/` exists only
> inside a *team's* repo, where it is this repository pinned at a version (like a NuGet package reference).
> Each process gets its own team repo for its workflow, agents and prompts; see the worked example in
> [`consumers/example-team-repo/`](consumers/example-team-repo) and the full list in
> [what is shared and what each team creates](docs/concepts.md#0-what-is-shared-and-what-each-team-creates).

A starting point for keeping **one versioned source of truth for an insurance domain**, shared by every team, every developer's coding agent (Claude Code or similar) and every production AI agent.

It holds what the business *means* and *requires*: definitions, hard rules, data contracts, reference data and a shared evaluation set. It does **not** hold any team's prompts, workflows or case data.

The example domain is **marine cargo**. Replace it with your own.

> **Documentation site:** https://pelusoft.github.io/insurance-domain-repo-template/
>
> Companion article: *Your AI agents need a domain repo, not a wiki* (Massimiliano Peluso, Medium).

**To start your own:** click **Use this template** at the top of this page, name the new repository after your domain, and keep it private if your rules are confidential.

![How teams use the domain repo](docs/img/how-teams-use-it.jpg)

## How it fits together

![Set up: one shared domain repo, one team repo per process](docs/img/how-to-use-setup.jpg)

![Run: how a case moves through the system](docs/img/how-a-case-runs.jpg)

## What is shared and what each team creates

Three levels. The level tells you who may change a file.

| 1. Same for everyone | 2. One per process | 3. One per team inside a process |
|---|---|---|
| This repo, pinned at `domain/` in every team repo | The team repo for one end-to-end process | Files in that team repo |
| Owned by domain owners | Owned by **one process owner** | Owned by the team that owns the agent |
| `brief/` (domain brief, glossary, decisions) | `CLAUDE.md`: **team instructions**, importing `@domain/brief/brief.md` | `prompts/<agent>.vN.md`: **the agent prompt** |
| `rules/` (hard rules + tests) | `workflow.yaml`: states, guards, budget | `schemas/<agent>-output.json` |
| `contracts/` (fields, case record, events) | `agents.yaml`: which agents, what each gets | Test cases for that agent |
| `reference/`, `eval/cases/` | `orchestrator/`: generic engine, reads the two YAML files | |
| `tools/`, `.github/`, `VERSION`, `CHANGELOG.md` | `.github/CODEOWNERS`, `block-domain-edits.yml`, runtime data | |

Teams never write orchestrator code for their own agent: they change their prompt and schema, and the orchestrator
picks them up. A change to the flow (a new step, a guard, a budget) is a pull request the process owner approves.
Separate processes (e.g. new business and claims) get a team repo and orchestrator each, and talk only through
events defined in `contracts/events/`. See [`CODEOWNERS.example`](consumers/example-team-repo/CODEOWNERS.example)
and [Concepts §0](docs/concepts.md#0-what-is-shared-and-what-each-team-creates).

`consumers/` and `docs/` are help: starter files, a worked team repo, and guides. Teams copy the pattern once.

## Two repositories, two jobs

| | **Domain repo** (this template) | **Team repo** (one per team) |
|---|---|---|
| Holds | What the business means and requires: glossary, hard rules, event contracts, evaluation cases | How the team's system works: **agent prompts**, `agents.yaml`, `workflow.yaml`, schemas, orchestrator |
| Owned by | Underwriting, compliance, architecture | The team |
| Changes | Rarely, by pull request, as a released version | Often, as agents improve |
| Example in this template | The root folders | [`consumers/example-team-repo/`](consumers/example-team-repo) |

**The agent prompts are not in the domain repo.** They live in each team's repo, under `prompts/`
(see [`consumers/example-team-repo/prompts`](consumers/example-team-repo/prompts)). At call time the orchestrator
combines a prompt with the brief sections that agent needs, its output schema and the case data.

```text
DOMAIN REPO (shared)                         TEAM REPO (e.g. intake-service)
domain-marine-cargo/                         intake-service/
├── brief/        definitions, hard rules    ├── domain/        ◀ domain repo pinned at v2.0.0
├── rules/        hard rules as code + tests ├── CLAUDE.md      imports @domain/brief/brief.md
├── contracts/    fields, case record, events├── agents.yaml    prompt + brief sections + schema per agent
├── reference/    small data or pointers     ├── workflow.yaml  orchestrator states and guards
├── eval/         shared test cases          ├── prompts/       ◀ THE AGENT PROMPTS
├── tools/        CI checks                  │   ├── extract.v9.md
├── docs/         guides                     │   ├── triage.v4.md
└── consumers/    help + worked team repo ──▶│   └── price.v3.md
                                             ├── schemas/       JSON each agent must return
                                             └── orchestrator/  workflow engine code
```

## What's inside

| Folder | Read by | Purpose |
|---|---|---|
| `brief/brief.md` | People, coding agents, runtime agents | The 1–2 page domain brief: scope, glossary, hard rules, decision ownership |
| `brief/decisions/` | People, auditors | Why each rule exists (lightweight decision records) |
| `contracts/` | Code, CI, output validation | Field definitions, case-record shape, cross-team events |
| `rules/hard-rules.yaml` | Rules engine, CI | The hard rules, executable, with test cases |
| `reference/` | Lookups and tools | Reference data, or pointers to the system that owns it |
| `eval/` | Each team's CI | Shared, anonymised evaluation cases |
| `consumers/` | Consuming teams | How to pin this repo and import it into a team's CLAUDE.md |
| `consumers/example-team-repo/` | Teams | A worked team repo: prompts, `agents.yaml`, `workflow.yaml`, schemas, and a runnable end-to-end simulation |
| `tools/validate.py` | CI | Checks schemas, runs rule tests, checks the brief and the rules agree |
| `docs/` | Everyone | The documentation site (GitHub Pages) |

![Folder layout](docs/img/layout.jpg)

## Start here

- **[Concepts and FAQ](docs/concepts.md)**: transcript vs memory, observation vs fact, what the case record holds, how the orchestrator decides, brief vs prompt, what to share.
- **[Walkthrough of case S-1042](docs/walkthrough-S-1042.md)**: one submission from email to bound risk, every event explained.
- **[Example team repo](consumers/example-team-repo)**: where prompts, agent config and the workflow live, and how one agent call is assembled.

```bash
pip install pyyaml jsonschema
python tools/validate.py                                        # domain checks
python consumers/example-team-repo/orchestrator/simulate.py     # run case S-1042 end to end
```

![The pattern](docs/img/pattern.jpg)

## Principles

1. **Share definitions, keep data local, exchange events.** Teams import this repo; they never share databases or transcripts.
2. **Hard rules exist twice, on purpose.** In plain English in `brief.md` (for people and models) and as code in `rules/hard-rules.yaml` (for enforcement). CI fails if they disagree.
3. **Versioned like code.** Changes by pull request, approved by the owners in `.github/CODEOWNERS`, released as tags. Teams pin a version and upgrade deliberately.
4. **Events are backward-compatible.** Add optional fields; never remove or rename. Breaking changes get a new event name or major version.
5. **Short beats complete.** Every agent that imports the brief pays for its length. Put large data behind a lookup, not in the brief.
6. **No real client data.** Evaluation cases are synthetic or anonymised.
7. **Agents propose, the orchestrator records, people decide.** No agent writes an event or makes a decision; CI checks it.
8. **Prompts are not in the domain.** They live in each team's repo; the orchestrator sends each agent the brief sections it needs.

## Using it in a team repo

```bash
git submodule add https://github.com/<your-org>/<your-domain-repo> domain
cd domain && git checkout v1.0.0 && cd ..
git commit -am "Pin domain v1.0.0"
```

Then in the team's `CLAUDE.md`:

```markdown
## Domain (shared, do not edit here)
@domain/brief/brief.md
```

See `consumers/` for a full example and the CI check that blocks local edits to the domain.

## Validate locally

```bash
pip install pyyaml jsonschema
python tools/validate.py
```

## Releasing a change

1. Open a pull request with: the decision record (`brief/decisions/NNNN-*.md`), the brief edit, the rule change and rule tests.
2. Owners approve; CI passes.
3. Update `VERSION` and `CHANGELOG.md`, merge, tag `vX.Y.Z`.
4. Consuming teams bump their pin, run their evaluation set, merge.

## Publishing the docs site (maintainers)

The page in `docs/` is served by GitHub Pages: **Settings → Pages → Build and deployment → Deploy from a branch → `main` / `/docs`**. To show the **Use this template** button: **Settings → General → tick Template repository**.

## License

MIT. See `LICENSE`.
