---
name: code-review
description: >-
  Review changes since a fixed point (commit, branch, tag, or merge-base) along
  two independent axes: Standards (documented repo conventions + Fowler smell
  baseline) and Spec (requirements, Touched Modules, and Out of Scope from
  docs/specs/). Runs both reviews in parallel fresh sub-agents and reports them
  side by side. Use when reviewing a branch, PR, or work-in-progress changes.
metadata:
  invocation: user
  credits:
    author: Matt Pocock
    url: "https://github.com/mattpocock/skills"
---

# Two-Axis Code Review

Review changes since a fixed point along two separate axes:

- **Standards**: does the code conform to this repo's documented coding standards and clean-code smell baseline?
- **Spec**: does the code faithfully implement the originating spec without missing requirements or scope creep?

Both axes run as **parallel sub-agents with fresh context windows** so neither axis pollutes or masks the other.

## Process

### 1. Pin the fixed point

Use the fixed point the user supplied (commit SHA, branch, tag, `main`, `HEAD~5`, etc.). If none was supplied, ask for it.

Collect:
- Diff: `git diff --merge-base <fixed-point>`
- Untracked files: `git ls-files --others --exclude-standard`
- Commits: `git log <fixed-point>..HEAD --oneline`

Verify `git rev-parse <fixed-point>` succeeds and the diff is non-empty before spawning sub-agents.

### 2. Identify the spec source

Look for the originating spec in this order:
1. A path the user passed explicitly.
2. A matching `spec.md` under `docs/specs/` (matching branch name or feature slug).
3. A spec file under `specs/` or `.scratch/`.
4. Issue references in commit messages (`#123`, `Closes #45`, etc.) if a tracker CLI (e.g., `gh`) is configured in the repo.
5. If nothing is found, ask the user where the spec is. If none exists, skip the **Spec** sub-agent and report "no spec available".

### 3. Identify the standards sources

Search the repo for every file documenting coding conventions (`AGENTS.md`, `CODING_STANDARDS.md`, `CONTRIBUTING.md`, `GLOSSARY.md`, relevant ADRs).

On top of repo docs, the Standards axis always carries the **smell baseline** below (Fowler, _Refactoring_ ch. 3):
- **The repo overrides.** A documented repo standard always wins over the baseline.
- **Always a judgement call.** Label each baseline finding as a heuristic ("possible Feature Envy"), never a hard violation. Skip anything tooling already enforces.

Smell baseline (*what it is* → *how to fix*):
- **Mysterious Name**: name hides intent → rename; if no honest name comes, design is murky.
- **Duplicated Code**: same logic shape repeated across hunks/files → extract shared shape.
- **Feature Envy**: method reaches into another object's data more than its own → move method onto the data.
- **Data Clumps**: same fields/params travel together → bundle into one type.
- **Primitive Obsession**: primitive/string standing in for a domain concept → give it a small type.
- **Repeated Switches**: same `switch`/`if`-cascade recurs → replace with polymorphism or shared map.
- **Shotgun Surgery**: one logical change scatters edits across many files → gather into one module.
- **Divergent Change**: one module edited for unrelated reasons → split by reason to change.
- **Speculative Generality**: abstractions/hooks not needed by the spec → delete and inline.
- **Message Chains**: long `a.b().c().d()` chains → hide behind one method on the first object.
- **Middle Man**: pass-through wrapper that mostly delegates → cut it, call target directly.
- **Refused Bequest**: subclass ignores/overrides most inherited behavior → prefer composition.

### 4. Spawn both sub-agents in parallel

Issue both sub-agent calls together and wait for both reports.

**Standards sub-agent brief**:
- Provide the diff commands, commit list, repo standards file list, and the full smell baseline above.
- Task: "Report per file/hunk: (a) every breach of a documented standard (cite file + rule); (b) any baseline smell spotted (name it and quote the hunk). Distinguish hard documented-standard breaches from baseline judgement calls. Repo standards override baseline. Skip anything tooling enforces."

**Spec sub-agent brief** (when spec exists):
- Provide the diff commands, commit list, and spec path/contents.
- Task: "Report: (a) spec requirements missing or partial; (b) scope creep — especially edits outside **Touched Modules** or touching **Out of Scope** items; (c) implemented requirements that look wrong. Quote the exact spec line for each finding."

### 5. Aggregate without merging

Present both reports verbatim (or lightly cleaned) under `## Standards` and `## Spec`. Do **not** merge or rerank across axes.

End with a one-line summary: total findings per axis and the worst issue *within each axis* (if any).
