# `domain/` (placeholder)

**In a real team repo, this folder is the domain repo, pinned at a version as a git submodule:**

```bash
git submodule add https://github.com/<your-org>/domain-marine-cargo.git domain
cd domain && git checkout v2.0.0 && cd ..
```

It then contains the same `brief/`, `rules/`, `contracts/`, `reference/` and `eval/` folders you see at the root of
this template, at exactly that version. Nobody edits them here; changes go to the domain repo by pull request.
Think of it like a NuGet package reference: the files are restored locally to read, there is one source.

**In this example it is empty on purpose.** The example team repo lives *inside* the domain repo, so it reaches the
domain two folders up (`../../`). That is why `CLAUDE.md` here imports `@../../brief/brief.md`; in a real team repo the
line is `@domain/brief/brief.md`, and the simulation reads the domain from the repository root.
