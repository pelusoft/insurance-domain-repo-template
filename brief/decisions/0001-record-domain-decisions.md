# 0001. Record domain decisions

Status: accepted · Date: 2026-12-18 · Owners: domain lead, lead architect

## Context
Rules in AI-assisted underwriting get changed quietly: a prompt is edited, a threshold moves, and six months later nobody knows why a risk was referred.

## Decision
Every change to a hard rule, a definition or a contract comes with a short decision record in this folder, linked from the rule (`decision:` in `hard-rules.yaml`) and from `CHANGELOG.md`.

## Consequences
- Auditors can trace each rule to a dated, approved decision.
- Pull requests that change rules without a decision record are rejected in review.
