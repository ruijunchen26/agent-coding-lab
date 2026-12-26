---
name: onboard-repo
description: >-
  Onboard a new or existing repository into the agent-coding-lab workflow:
  scaffold project docs/templates via `aglab init`, probe real build/test/lint
  commands, establish GLOSSARY.md and docs/features/INDEX.md, and propose thin
  CLI wrappers (`--dry-run`, `--json`) for high-frequency verification paths.
  Use when starting work in a repo that lacks AGENTS.md or Feature Map docs.
metadata:
  invocation: user
---

# Onboard Repository

Bootstrap a repository with minimal, high-signal context so every future coding session starts fast without burning tokens rediscovering commands and architecture.

## Process

### 1. Decide Skill Isolation Strategy

Ask the user (or confirm their stated preference):
- **Global skills only**: run `aglab init <repo-path>` (scaffolds docs/templates only).
- **Project-pinned skills**: run `aglab init <repo-path> --skills all` (or a comma-separated subset) to copy an isolated snapshot into `.agents/skills/` tracked by `.agents/aglab.lock.json`.

Preview first with `--dry-run` if the repo already has docs.

### 2. Probe Real Commands & Existing Standards

Inspect the repository (use a subagent if the repo is large) to extract ONLY verified facts:
- Build, test, typecheck, and lint commands from `package.json`, `Makefile`, `pyproject.toml`, `go.mod`, `Cargo.toml`, or CI workflows.
- Existing guidelines (`CONTRIBUTING.md`, `CODING_STANDARDS.md`, ADRs).
- Run at least one fast read-only verification command to confirm it actually works.

### 3. Populate Lean Project Artifacts

Fill the scaffolded files concisely — **earn every line**:
- **`AGENTS.md`** (target <= 60 lines): verified build/test commands, non-obvious architectural invariants, hard "do not touch" constraints, and pointers to `GLOSSARY.md`, `CODING_STANDARDS.md`, `docs/features/INDEX.md`.
- **`CODING_STANDARDS.md`**: ONLY conventions linters/formatters cannot enforce. Leave empty sections removed rather than inventing fluff.
- **`GLOSSARY.md`**: strictly business terms, domain concepts, and high-level module responsibilities. **Never** write code details, DB columns, or API paths here.
- **`docs/features/INDEX.md`** (+ 1–3 initial feature files): ONLY entry points, runnable CLI verification commands, and known pitfalls.

### 4. Promote Mechanical Guardrails & Thin Debug CLIs

- If the repository lacks basic lint/typecheck/format guardrails, recommend adding the lightest mechanical guardrail early so style and structural constraints live in tooling instead of prose rules.
- If you spot repeated multi-step manual verification (seeding fixtures, curling endpoints, inspecting state), recommend wrapping that hot path into a small project debug CLI supporting `--dry-run`, `--json`, and deterministic exit codes, and record the command in `docs/features/`.

## Completion Criteria

- [ ] `AGENTS.md` contains at least one verified runnable test/build command.
- [ ] `GLOSSARY.md` obeys the no-code-details boundary.
- [ ] `docs/features/INDEX.md` lists real entry points and commands.
- [ ] Suggest starting a fresh session before implementing the first feature.
