---
name: pr
description: >-
  Write a high-signal PR body with a minimal visual summary, concrete execution
  or visual evidence (from verify-evidence), and merge danger assessment
  (one-way vs two-way door and blast radius). Use when drafting a PR description.
metadata:
  invocation: model
  credits:
    skill: show-me
    author: Dex Horthy
    organisation: Humanlayer
    url: "https://github.com/humanlayer/skills/blob/main/plugins/show-me/skills/show-me/SKILL.md"
---

# PR Description

Use this template for writing the PR body:

```markdown
## Summary

<diagram, diff-sketch, or tree>

## Evidence

- **Before:** <screenshot/output/failing test run>
  **After:** <screenshot/output/passing test run>

## Merge Danger

**Door:** <one-way or two-way>

<optional: description>

**Blast Radius:** <one-word description>

<optional: potential ramifications of merge>
```

## Sections

Skip all preambles and keep prose brief. Use the project's domain language from `GLOSSARY.md`.

### Summary

Pick the smallest view that makes the key point clear (one or a few — never overwhelm):

- **Logic / algorithm**: concise pseudocode.
- **Runtime control flow**: call tree or `diff` call tree.
- **UI structure**: component tree showing state and module boundaries.
- **File responsibility / refactor**: shallow file tree or `diff` file layout.
- **Component / data flow**: Mermaid `sequenceDiagram` or `flowchart`.
- **Focused changes**: `diff` block matching surrounding shape, or whole block when most of it is new.

Place each visual right next to the short line it supports. Keep only the files, calls, states, and boundaries needed to understand the change.

### Evidence

Pull concrete before/after evidence directly from `verify-evidence` runs:
- **S-tier**: screenshots/recordings when the change is visual.
- **A-tier**: execution-based evidence — exact commands, failing-then-passing test output, redacted CLI/API outputs.

### Merge Danger

- **Door**: `two-way` (cheap and safe to roll back) vs `one-way` (destructive migration, schema/contract break, hard to reverse).
- **Blast Radius**: concise scope of impact (e.g., `Isolated`, `CLI`, `Auth`, `Global`) plus brief potential ramifications.
