# Consuming this domain from a team repo

## 1. Pin a version
```bash
git submodule add https://github.com/<your-org>/<your-domain-repo> domain
cd domain && git checkout v1.0.0 && cd ..
git commit -am "Pin domain v1.0.0"
```
Upgrade deliberately: bump the tag in a pull request, run your evaluation set, then merge.

## 2. Import it into your CLAUDE.md
Copy `CLAUDE.md.example` to the root of your team repo as `CLAUDE.md` and edit the team section.
The `@domain/brief/brief.md` line imports the domain brief into every Claude Code session in that repo.

## 3. Block local edits to the domain
Add `block-domain-edits.yml` to your team's `.github/workflows/`. It fails any pull request that changes files under `domain/` other than the submodule pointer. Domain changes go upstream.

## 4. Use the same version at runtime
Load `domain/brief/brief.md` (or the relevant sections) into your agents' system prompts at build time, and stamp `domain_version` on every event you emit.
