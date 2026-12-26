# Glossary

> **Boundary Rule (Strict)**
> This file records ONLY business terms, domain concepts, and high-level module responsibilities.
> **NEVER** put code implementation details, file-internal helper names, database columns, or API paths here.

## Domain Terms

| Term | Definition |
| :--- | :--- |
| **Source Repo** | This `agent-coding-lab` repository — the single source of truth where rules, skills, and project templates are edited, tested, and committed before release. |
| **Snapshot Copy** | An explicit, point-in-time file copy deployed from the Source Repo to a target environment. Isolates live work from in-progress edits in the Source Repo. |
| **Global Target** | A user-level AI coding tool configuration root (Antigravity, Claude Code, or Codex) receiving explicitly published rules and skills. |
| **Scoped Rule** | A rule file activated selectively by model decision for coding tasks only, preventing coding constraints from polluting non-coding conversations. |
| **Managed Block** | A delimited region inside a shared user rule file owned by `aglab`, updated idempotently without altering user-authored text outside the markers. |
| **Global Manifest** | Provenance ledger stored per Global Target recording deployed files, source commit, and SHA-256 digests so drift and local edits are detected before overwriting. |
| **Project Lockfile** | Per-repository provenance ledger recording pinned skills, source repo location, source commit, and file digests for on-demand per-project upgrades. |
| **Local Conflict** | A safety state raised when a deployed managed file (or Managed Block interior) was edited outside the Source Repo since the last release. |
| **Invocation Tier** | Skill classification (`user` vs `model`): `user` skills are top-level workflow sessions; `model` skills are reusable engineering protocols callable by users or `user` skills. |
| **Spec** | A verifiable feature or refactor specification defining scope, touched modules, non-goals, seams, and acceptance criteria before coding begins. |
| **Slice** | A vertical tracer-bullet work item derived from a Spec, sized for one clean session and verified end-to-end. |
| **Feature Map** | Materialized project memory indexing feature entry points, runnable verification commands, and historical pitfalls for fast session onboarding. |

## Module Responsibilities

| Module | Responsibility |
| :--- | :--- |
| **Config** | Resolves Source Repo metadata, Global Target conventions, and default directory mappings. |
| **Snapshot Engine** | Computes file/tree digests, classifies three-way state (`CREATE`, `UPGRADE`, `UNCHANGED`, `LOCAL_CONFLICT`, `PRUNE`), manages backups, and handles Managed Block updates. |
| **Global Sync** | Publishes, diffs, and removes managed rules and skills across Global Targets without disturbing unmanaged files. |
| **Project Manager** | Initializes project scaffolds and performs version-pinned per-project skill diff and upgrade. |
| **Doctor** | Enforces repository hygiene budgets, skill metadata invariants, link integrity, and target drift checks. |
| **CLI** | Parses arguments and renders human-readable summaries or strict `--json` payloads. |
