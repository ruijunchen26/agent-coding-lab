---
name: slice-spec
description: >-
  Break a specification (docs/specs/<slug>/spec.md) into small, vertical
  tracer-bullet slices saved to docs/specs/<slug>/slices.md, with explicit
  AFK/HITL labels, blocked_by DAG edges, status tracking, test seams, and
  runnable verification commands. Use after a spec is written and before coding.
metadata:
  invocation: user
---

# Slice Spec

Decompose `docs/specs/<slug>/spec.md` into vertical **tracer-bullet slices** at `docs/specs/<slug>/slices.md`.

## Slicing Principles

- **Vertical, never horizontal**: every slice delivers observable end-to-end behavior through a real seam — never "all models in slice 1, all handlers in slice 2, all tests in slice 3".
- **Single-session sized**: each slice must be small enough to implement, verify, and review cleanly in one fresh context window.
- **Minimal diff per slice**: keep blast radius tight; note deletions or simplifications first (Subtract Before You Add).
- **DAG dependencies**: declare `blocked_by` edges explicitly so independent slices can run in any order (or concurrently in future workflows).

## Required Fields per Slice

Every slice in `docs/specs/<slug>/slices.md` MUST include:

| Field | Format |
| :--- | :--- |
| **ID & Title** | `S1: <imperative behavior title>` |
| **Mode** | `AFK` (fully verifiable unattended via automated command) or `HITL` (requires human judgment, visual check, or external approval) |
| **blocked_by** | `none` or comma-separated slice IDs (e.g., `S1, S2`) — must be acyclic |
| **Status** | `todo` \| `in_progress` \| `done` \| `blocked` |
| **Scope & Seams** | Which module/interface seam is exercised (aligned with `spec.md` Touched Modules) |
| **Done Check** | Single concrete test/CLI command that fails before and passes after the slice |

## Template Structure

```markdown
# Slices: <Feature Name>

- **Spec**: [spec.md](./spec.md)

## Dependency Overview

| ID | Slice | Mode | blocked_by | Status |
| :--- | :--- | :--- | :--- | :--- |
| S1 | ... | AFK | none | todo |
| S2 | ... | HITL | S1 | todo |

## Slice Details

### S1: <Title>
- **Mode**: AFK
- **blocked_by**: none
- **Status**: todo
- **Seam / Scope**: ...
- **Acceptance**: ...
- **Done Check**: `<exact command>`
```

## Completion Criteria

- [ ] Every requirement in `spec.md` is covered by at least one slice, with zero out-of-scope extras.
- [ ] `blocked_by` graph is acyclic and every slice has an explicit `AFK` or `HITL` tag and `Done Check` command.
- [ ] Remind the user in 1 sentence that each slice is best executed in a clean session.
