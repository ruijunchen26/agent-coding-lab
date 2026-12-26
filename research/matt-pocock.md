# Research: Matt Pocock (`mattpocock/skills`)

## Reference Links

- **Skills Repository**: https://github.com/mattpocock/skills

## Core Ideas Distilled

### 1. Alignment Before Code (`/grill-me` → Spec → Vertical Slices)
- Prevent agents from confidently building the wrong thing by interrogating assumptions one decision at a time (`/grill-me`), locking decisions into a verifiable spec, then slicing into small vertical tracer bullets that fit cleanly inside one fresh context window.
- **Status in `agent-coding-lab`**: **Adopted & Adapted** — `/grill-me` stays the interrogation step; `write-spec` has zero secondary interviewing and adds README-Driven vs Standard Spec modes + mandatory Touched Modules & Out of Scope; `slice-spec` adds `AFK/HITL`, `blocked_by` DAG edges, and status tracking.

### 2. Deep Modules & Shared Design Vocabulary (`codebase-design`)
- Drawn from Ousterhout (*A Philosophy of Software Design*) and Michael Feathers (*Working Effectively with Legacy Code*): small interface + deep implementation at clean seams, consistent glossary (`module`, `interface`, `depth`, `seam`, `adapter`, `leverage`, `locality`), and "Design It Twice" via parallel subagents.
- **Status in `agent-coding-lab`**: **Adopted & Upgraded** — absorbed `codebase-design` (`SKILL.md`, `DEEPENING.md`, `DESIGN-IT-TWICE.md`) and upgraded `DESIGN-IT-TWICE.md` with throwaway prototype validation and sunk-cost immunity.

### 3. Seam-First Vertical TDD (`tdd`) & Tight-Loop Debugging (`diagnosing-bugs`)
- Tests live at public seams, verify observable behavior, avoid implementation coupling/tautologies/mock drift, and advance one vertical slice at a time (Red → Green).
- Hard bugs start by building a fast, deterministic, red-capable feedback loop before forming hypotheses.
- **Status in `agent-coding-lab`**: **Adopted** — absorbed both skills with `metadata.invocation: model` and upstream attribution.

### 4. Two-Axis Parallel Code Review (`code-review`)
- Run **Standards** (repo docs + Fowler code smell baseline) and **Spec** (missing requirements, scope creep, wrong implementation) in separate fresh subagents so neither axis masks the other.
- **Status in `agent-coding-lab`**: **Adopted & Cleaned** — removed stale `/setup-matt-pocock-skills` dependency and connected directly to `docs/specs/<slug>/spec.md` (including Touched Modules & Out of Scope).

### 5. Autonomous Loops (Ralph / AFK Execution)
- Unattended execution across queued vertical tickets.
- **Status in `agent-coding-lab`**: **Deferred to v2** — `slice-spec` already marks `AFK` vs `HITL` slices so v2 orchestration can plug in cleanly later.
