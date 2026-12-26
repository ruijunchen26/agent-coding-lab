# Research & External Practices Archive

This directory isolates external learning notes, source links, and trade-off analyses from runtime agent context (`rules/` and `skills/`). Notes here can be detailed without costing a single token during coding sessions.

## Evaluation Rubric (Adopt / Adapt / Defer / Reject)

Every external practice must pass through this filter before entering `rules/` or `skills/`:

1. **Adopt**: Directly solves a real friction point with minimal token cost.
2. **Adapt**: Principle is strong, but workflow/format needs tailoring for our cross-tool SSOT (`AGENTS.md` + `SKILL.md`) and isolated snapshot model.
3. **Defer (v1.5 / v2)**: Valuable in specific contexts, but premature before v1 single-agent loop is battle-tested.
4. **Reject**: Bloats global context, duplicates what linters/types enforce, or locks into a single vendor.

## General Reference Links

- **Poteto Articles (`@poteto`)**: https://x.com/poteto/articles ([notes](./poteto.md))
- **Matt Pocock Skills (`mattpocock/skills`)**: https://github.com/mattpocock/skills ([notes](./matt-pocock.md))
- **AGENTS.md Open Convention**: https://agents.md/
- **Evidence & Visual PR Template (`show-me`)**: https://github.com/humanlayer/skills/blob/main/plugins/show-me/skills/show-me/SKILL.md
- **Architecture & Deferral Decisions**: [decisions.md](./decisions.md)
