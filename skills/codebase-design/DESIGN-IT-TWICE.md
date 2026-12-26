# Design It Twice

When exploring alternative interfaces for a chosen deepening candidate or high-stakes architecture choice, use this parallel sub-agent pattern. Based on "Design It Twice" (Ousterhout): your first idea is unlikely to be the best.

Uses the vocabulary in [SKILL.md](SKILL.md): **module**, **interface**, **seam**, **adapter**, **leverage**.

## Process

### 1. Frame the problem space

Before spawning sub-agents, write a concise user-facing explanation of the problem space:

- Constraints any new interface must satisfy.
- Dependencies it relies on and their category (see [DEEPENING.md](DEEPENING.md)).
- A rough illustrative sketch to ground the constraints (not a final proposal).

Show this to the user, then immediately proceed to Step 2.

### 2. Spawn sub-agents

Spawn 3+ sub-agents in parallel, each with a fresh context window. Each must produce a **radically different** interface:

- Agent 1: "Minimize the interface: aim for 1–3 entry points max. Maximise leverage per entry point."
- Agent 2: "Maximise flexibility: support many use cases and extension."
- Agent 3: "Optimise for the most common caller: make the default case trivial."
- Agent 4 (if applicable): "Design around ports & adapters for cross-seam dependencies."

Include both [SKILL.md](SKILL.md) vocabulary and `GLOSSARY.md` vocabulary in the brief so each sub-agent names things consistently.

Each sub-agent outputs:
1. Interface (types, methods, params, invariants, ordering, error modes)
2. Caller usage example
3. What the implementation hides behind the seam
4. Dependency strategy and adapters (see [DEEPENING.md](DEEPENING.md))
5. Trade-offs: where leverage is high, where it's thin

### 3. Present and compare

Present designs sequentially, then contrast them by **depth** (leverage at the interface), **locality** (where change concentrates), and **seam placement**. Give an opinionated recommendation (or hybrid) and state why.

### 4. High-Uncertainty Rule: Throwaway Prototype & Sunk-Cost Immunity

When two candidate seams still look close on paper — or when runtime ergonomics, concurrency, performance, or library behavior is uncertain:

1. **Build a minimal throwaway prototype** in an isolated scratch area or temporary branch to exercise the real caller path for each top candidate (minutes, not hours).
2. **Run and compare concrete evidence** (caller friction, failure handling, test setup complexity, runtime behavior) rather than debating abstractions in prose.
3. **Delete the throwaway code** before implementing the winning design cleanly.
4. **Sunk-cost immunity**: if early implementation reveals the chosen seam was wrong, stop immediately, discard the bad slice, and rewrite on the right seam — never layer patches onto a broken interface.
