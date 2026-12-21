# Insurance domain repository template

A starting point for keeping **one versioned source of truth for an insurance domain**, shared by every team, every developer's coding agent (Claude Code or similar) and every production AI agent.

It holds what the business *means* and *requires*: definitions, hard rules, data contracts, reference data and a shared evaluation set. It does **not** hold any team's prompts, workflows or case data.

The example domain is **marine cargo**. Replace it with your own.

> **Documentation site:** https://pelusoft.github.io/insurance-domain-repo-template/
>
> Companion article: *Your AI agents need a domain repo, not a wiki* (Massimiliano Peluso, Medium).

**To start your own:** click **Use this template** at the top of this page, name the new repository after your domain, and keep it private if your rules are confidential.

![How teams use the domain repo](docs/img/how-teams-use-it.jpg)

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
