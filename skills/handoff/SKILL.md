---
name: handoff
description: >-
  Generate a concise, lossless cross-session handoff document so work resumes
  instantly in a fresh context window without relying on repeated compaction.
  Use after completing a vertical slice, transitioning phases, or finishing
  multi-round debugging.
metadata:
  invocation: user
---

# Session Handoff

Produce a high-signal handoff snapshot so the next fresh session starts at full accuracy in under 30 seconds.

## Output Path

1. If working on an active spec (`docs/specs/<slug>/`), write/overwrite `docs/specs/<slug>/handoff.md`.
2. Otherwise, write `docs/handoffs/<YYYY-MM-DD>-<short-slug>.md`.

## Required Sections (Keep Under ~80 Lines)

```markdown
# Handoff: <Task / Feature>

- **Updated**: YYYY-MM-DD HH:MM
- **Branch / HEAD**: `<branch>` @ `<short-sha>` (note uncommitted changes if any)
- **Active Spec / Slices**: `<path or none>`

## Current State
- **Completed**: bullet list of finished slices/items with exact file paths.
- **In Progress / Remaining**: exact next slice ID or single remaining objective.

## Verified vs Unverified
- **Verified (with command)**: `<command>` → `<pass/fail summary>`
- **Unverified / Open Assumptions**: anything not yet proven by execution.

## Key Decisions & Dead Ends
- Decisions made in this session (do not re-litigate).
- Failed approaches / dead ends (do not repeat).

## Exact Next Step
One concrete starting prompt / action for the next fresh session, plus exact files to read first (<= 5 paths).
```

## Discipline

- **Facts over prose**: record exact file paths, symbol names, git status, and command outputs — no narrative recap of the whole chat.
- **Update slice status first**: if `slices.md` exists, mark finished slices `done` before writing the handoff.
- **Redact secrets**: never write tokens, keys, or auth headers into handoff files.
- End by giving the user a 1-line copyable starter prompt pointing the next fresh session to the handoff file.
