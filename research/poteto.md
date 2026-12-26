# Research: Poteto (`noodle`, `pstack`, `poteto-mode`)

## Reference Links

- **Poteto Articles (X)**: https://x.com/poteto/articles
- **Noodle (Skill-based Agent Orchestrator)**: https://github.com/poteto/noodle
- **Ecosystem References**: `pstack` / `poteto-mode` (Cursor plugin & multi-playbook engineering skill suite authored by Lauren Tan / `@poteto`)

## Core Ideas Distilled

### 1. Extreme Context Hygiene (`AGENTS.md` + Progressive Disclosure)
- Bloated always-on instruction files degrade attention and burn token budget on every turn.
- Keep root `AGENTS.md` razor-thin (only non-obvious invariants, verification commands, and pointers); put procedures into on-demand `SKILL.md` directories with sibling `references/` and `scripts/`.
- **Status in `agent-coding-lab`**: **Adopted** — `rules/AGENTS.md` hard-capped at 80 lines / 8 KB and enforced by `aglab doctor`.

### 2. Subtract Before You Add & Anti-Slop Discipline
- Default LLM bias is additive: wrapping abstractions, defensive boilerplate, verbose prose, and redundant comments.
- Force an explicit check before adding code/config/rules: can we delete, simplify, or converge an existing seam instead?
- **Status in `agent-coding-lab`**: **Adopted** — encoded in `rules/AGENTS.md` and `retro-learn`'s One-in, One-out rule budget.

### 3. Evidence Before Confidence
- Builds, lints, and typechecks are necessary but never sufficient.
- Agents must prove behavior against the running system (real CLI runs, API calls, tests, or UI flows) with redacted, reproducible outputs before claiming completion.
- **Status in `agent-coding-lab`**: **Adopted** — codified into `verify-evidence` skill and promoted thin `--dry-run` + `--json` verification CLIs.

### 4. `pstack` / `poteto-mode` (Front-Door Routing & Playbooks)
- `poteto-mode` acts as an explicit front-door router that classifies a user's goal and dispatches it into one of 20+ specialized playbooks (bugfix, refactor, feature build, PR queue, etc.).
- **Trade-off for v1**: With only 11 core skills, a compact routing table inside `rules/AGENTS.md` already covers dispatch cleanly without introducing an extra routing skill layer or violating our no-`user → user`-nesting invariant.
- **Status in `agent-coding-lab`**: **Deferred to v1.5 Observation** — see [decisions.md](./decisions.md).

### 5. `noodle` Autonomous Worktree Orchestration
- Brief → Schedule → Dispatch in isolated Git worktrees → Verify → Merge autonomous loop.
- **Trade-off for v1**: Building or adopting a custom autonomous scheduler before single-agent specs, slices, and verification loops are rock solid amplifies slop instead of quality.
- **Status in `agent-coding-lab`**: **Deferred to v2** — use native tool subagents/worktrees in v1; revisit isolated sandbox/cloud concurrency in v2.
