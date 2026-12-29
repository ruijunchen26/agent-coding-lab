---
name: write-spec
description: >-
  Turn an aligned requirement or grill-me conversation into a concise,
  verifiable specification saved under docs/specs/<slug>/spec.md. Supports
  README-Driven mode (CLI/API/user-facing features) and Standard Spec mode
  (internal or brownfield changes), with mandatory Touched Modules and Out of
  Scope sections for downstream review. Use after alignment and before slicing.
metadata:
  invocation: user
---

# Write Spec

Compress aligned intent into a single verifiable contract at `docs/specs/<slug>/spec.md`.

## Hard Rules

- **No secondary interview**: requirements interrogation belongs to a prior alignment interview (`grill-me`). Do not launch a long Q&A loop here.
- **Pre-write confirmation (only if prior alignment was skipped)**: restate understanding in 3–5 lines covering Goal, **Minimal Diff surface**, Out of Scope, and Verification method. Wait for confirmation before writing `spec.md`.
- **Minimal Diff vs. phase completeness**: Minimal Diff means not modifying unrelated modules and avoiding over-engineering—it does **not** mean prematurely shrinking a phase `spec.md` down to a single slice. A single-phase `spec.md` should cover the complete deliverable boundary for that phase; single-session vertical splitting belongs to `slice-spec`.
- **Read project vocabulary first**: consult `GLOSSARY.md` and `docs/features/INDEX.md` if present so names match the codebase.

## Choose Spec Mode

Pick ONE mode matching the change:

1. **README-Driven Mode** — for new CLIs, public APIs, user-facing workflows, or tools.
   - Lead with the target user-facing usage: exact CLI flags/subcommands, example invocations, inputs, and concrete expected outputs (including `--dry-run` and `--json` payloads where applicable).
   - Design from the caller's experience inward.
2. **Standard Spec Mode** — for internal refactors, brownfield extensions, or infrastructure work.
   - Lead with Problem Statement, Current vs Desired Behavior, Invariants, and Migration/Rollback notes.

## Required Sections in `docs/specs/<slug>/spec.md`

Every spec — regardless of mode — MUST include:

1. **Header**: Title, Mode (`README-Driven` | `Standard`), Date, Optional Issue/Link.
2. **Goal & Non-Goals**: concise problem and explicit outcome.
3. **Contract / Design** (README usage examples OR Standard behavior & invariants):
   - Reference `codebase-design` vocabulary (`module`, `interface`, `seam`, `adapter`) when defining boundaries.
4. **Touched Modules (Minimal Diff Surface)**: explicit list of modules/files expected to be added, modified, or deleted (apply **Subtract Before You Add**).
5. **Out of Scope**: explicit list of tempting adjacent changes that MUST NOT be included. (Consumed directly by the Spec axis of code review to catch scope creep.)
6. **Acceptance Criteria & Verification Strategy**: concrete, falsifiable checks and the exact commands or runtime flows that will prove each criterion.

## Completion Criteria

- [ ] `docs/specs/<slug>/spec.md` is written and concise (no filler prose).
- [ ] **Touched Modules** and **Out of Scope** are both explicit and non-empty.
- [ ] Every acceptance criterion maps to an observable test or runnable command.
- [ ] Remind the user in 1 sentence that switching to slicing is a good checkpoint for a fresh session if context is already long.
