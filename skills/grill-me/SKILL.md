---
name: grill-me
description: >-
  Interview the user relentlessly about a requirement, plan, or design until
  shared understanding is reached. Walks down each branch of the decision tree
  one question at a time with a recommended answer, exploring the codebase first
  whenever a question can be answered directly. Use before writing a spec or
  starting any ambiguous or high-stakes task.
metadata:
  invocation: user
  credits:
    author: Matt Pocock
    url: "https://github.com/mattpocock/skills"
---

# Grill Me

Alignment before code. Expose blind spots, hidden dependencies, and scope traps before a single line of code or spec is written.

## Ground Rules

1. **Explore the codebase first.** Never ask a question that can be answered by reading existing files, configs, tests, or `GLOSSARY.md` / `docs/features/INDEX.md`.
2. **One question at a time.** Walk down the decision tree in dependency order (upstream choices before downstream details). Do not dump a 10-question survey.
3. **Always provide a recommended answer.** Lead with your strongest recommendation and briefly state why, so the user can ratify or steer rather than author from scratch.
4. **Use structured choices when helpful.** For clear trade-offs, present crisp mutually exclusive options (using interactive choice UI if the harness supports it).

## Decision Tree Checklist

Cover only the branches relevant to the task (skip what is already obvious or fixed by the repo):

- **Outcome & Scope**: exact goal, target user/caller, and explicit **Out of Scope**.
- **Minimal Diff Surface**: what existing modules/seams can be reused or simplified first (Subtract Before You Add) vs what truly needs to be added.
- **Interfaces & Seams**: public contract, inputs/outputs (`--dry-run`, `--json` for CLIs), error modes, and backward compatibility.
- **Data, State & Failure Modes**: edge cases, conflicts, rollback / one-way vs two-way door risks.
- **Verification Strategy**: concrete test or runnable command that will prove the change works.

## Completion

Stop interviewing as soon as every load-bearing branch is resolved:
- Summarize the agreed decisions in a terse bullet list (<= 10 bullets).
- Note any deferred items explicitly so they do not creep into implementation.
- State that alignment is complete and ready for specification or planning.
