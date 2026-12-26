---
name: retro-learn
description: >-
  Post-task retrospective with fixed two-part output: (1) Project Environment
  Health Check (severity-ranked friction + writing real pitfalls back into
  docs/features/ Feature Map), and (2) Cross-project feed-back to
  agent-coding-lab with strict anti-bloat guardrails (tooling first, One-in
  One-out for global rules). Use after finishing a feature, PR, or painful debug.
metadata:
  invocation: user
---

# Retro & Learn

Turn real friction from completed work into durable leverage — without bloating rules or skills.

## Trigger Rule

Only propose rule or skill changes grounded in an **observed failure, rework loop, misunderstanding, or repeated manual explanation** from this session/feature. Never invent speculative rules.

## Fixed Two-Part Output

Always produce both sections in order (keep items terse and actionable):

### Part 1: Project Environment Health Check

Audit what slowed down or tripped up the agent in **this project**, ranked by severity (`P0` High → `P2` Low):

1. **Missing / flaky verification loops**: commands that were slow, manual, or lacked `--dry-run` / `--json`.
2. **Codebase / doc traps**: outdated `AGENTS.md`, missing `GLOSSARY.md` terms, hidden coupling, or undocumented invariants.
3. **Feature Map write-back**: directly append confirmed pitfalls and newly discovered CLI commands into the relevant `docs/features/<feature>.md` (keep it to entry points, commands, and pitfalls only).

### Part 2: Cross-Project Feed-Back to `agent-coding-lab`

Route each generalized lesson through the **Narrowest-Scope Funnel** (stop at the first layer that solves it):

1. **Can a linter, type, test, or CLI check catch it?** → Build/strengthen the tool or test; **do NOT add a prose rule**.
2. **Project-specific only?** → Already handled in Part 1 (`AGENTS.md` / `docs/features/`).
3. **Workflow/procedure gap in a specific stage?** → Propose a tight edit to `agent-coding-lab/skills/<name>/SKILL.md` (keep SKILL.md <= 250 lines).
4. **Universal cross-project invariant that tooling cannot enforce?** → Propose a 1–2 line edit to `agent-coding-lab/rules/AGENTS.md`.
   - **Hard budget**: `rules/AGENTS.md` MUST stay <= 80 lines. If near the cap, enforce **One-in, One-out** (merge or delete a lower-value line for every line added).

## Isolation & Skill Verification Protocol

All Part 2 edits happen inside `agent-coding-lab` first — never push unverified edits straight to all live projects:
1. **Static gate**: run `aglab doctor` and `python3 -m unittest discover -s tests -v`.
2. **Fresh-session replay**: test the modified skill in a **brand-new clean session** (or parallel A/B sub-agents: old vs new) against the exact failure case that triggered the edit; verify both the fix and absence of over-defensive regressions.
3. **Canary then release**: roll out to one project first via `aglab project upgrade <project> --skills <name>`; only after real usage proves solid, commit and publish globally with `aglab sync`.
