# Architecture & Roadmap Decisions

## v1 Adopted Decisions

### D1: Snapshot Copy Isolation over Live Symlinks
- **Decision**: Distribute rules and skills via explicit snapshot copy (`aglab sync`, `aglab init`, `aglab project upgrade`) tracked by SHA-256 manifests/lockfiles instead of symlinks.
- **Why**: Editing drafts in `agent-coding-lab` must never silently mutate active coding sessions or live projects. Individual projects can pin and upgrade skills on their own schedule.

### D2: Cross-Tool Coexistence (Scoped AGY Rule + Managed Blocks)
- **Decision**:
  - Antigravity receives `~/.gemini/config/rules/aglab-coding.md` with `trigger: model_decision` so coding rules stay out of non-coding conversations, leaving `~/.gemini/config/GEMINI.md` private.
  - Claude Code (`~/.claude/CLAUDE.md`) and Codex (`~/.codex/AGENTS.md`) update only inside `<!-- aglab:begin -->` ~ `<!-- aglab:end -->` Managed Blocks.
- **Why**: Zero collateral damage to user-owned files or unrelated workflows (e.g., language practice, calendar).

### D3: Strict `user` vs `model` Invocation Tiering
- **Decision**: Every skill declares `metadata.invocation: user | model`. `user → model` calls are allowed; `user → user` nesting is forbidden and checked by `aglab doctor`.
- **Why**: Prevents recursive workflow confusion, keeps session boundaries clear, and ensures single-responsibility skills.

### D4: Event-Triggered Context Hygiene over Numeric Token Thresholds
- **Decision**: Trigger `handoff` reminders on observable events (vertical slice completed, phase transition, or multi-round debugging loops) rather than numeric token limits (e.g., "100k") that models cannot reliably self-measure.
- **Why**: Concrete event triggers actually fire in practice.

### D5: Minimal Single Project Template (`templates/project/`)
- **Decision**: Ship one minimal committed project template in v1 (`AGENTS.md`, `CODING_STANDARDS.md`, `GLOSSARY.md`, `docs/{adr,features,specs,handoffs}/`).
- **Why**: Subtract Before You Add — avoid maintaining dual templates until a restricted company repo actually requires zero-footprint mode.

---

## v1.5 Candidates & Observation Items (Add Only on Real Friction)

| Item | Origin / Motivation | Trigger Condition to Adopt |
| :--- | :--- | :--- |
| **Explicit Master Router Skill** | `pstack` / `poteto-mode` front-door routing | Revisit only if the compact routing table in `rules/AGENTS.md` fails to trigger the right skill reliably or skill count grows past ~15. |
| **Zero-Footprint Local Mode** (`.agent-local/` + `.git/info/exclude`) | Working in restricted team/company repos | Add back when actively onboarding a repo where committing `docs/` or `.agents/` is disallowed. |
| **`prototype` / `wizard` / `wayfinder` / `zoom-out` / `improve-codebase-architecture`** | Extended exploration & architecture skills | Promote individual skills only after observing repeated manual friction across >= 2 real projects. |
| **Language Packs (`skills/lang/`)** | High-density language rules (TS/React, Go, Python) | Extract from real bugs/reviews in `retro-learn`; never pre-author generic language trivia. |

---

## v2 Candidates (After Single-Agent Loop Stabilizes)

1. **Vendor-Neutral Isolated Sandbox / Cloud Concurrency**: Run `AFK`-tagged slices concurrently in isolated worktrees, containers, or cloud sandboxes (inspired by `noodle` / Ralph, without locking into a single IDE vendor).
2. **Multi-Model Adversarial Architecture Review (`/architect`)**: Cross-check high-stakes One-way Door designs across distinct model families before implementation.
