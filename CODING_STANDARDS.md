# Coding Standards

Only conventions not already enforced by standard formatting or syntax checks belong here.

## Python (`src/aglab/`, `tests/`)

- **Standard library only**: no external packages; target Python 3.9+.
- **Deep modules with explicit seams**: pass filesystem roots, target paths, and backup directories as parameters into core functions rather than hardcoding `Path.home()`. Tests must run purely inside `tempfile.TemporaryDirectory()`.
- **Structured output first**: every CLI subcommand returns a JSON-serializable result dictionary internally; `--json` prints it verbatim, while human output formats that same result.
- **Fail safe on conflict**: never overwrite locally modified managed files or unmanaged files without an explicit backup and `--force` flag (except initial takeover backups as documented).
- **Idempotency**: running `sync`, `init`, or `project upgrade` twice with no upstream changes must report zero mutations on the second run.

## Rules & Skills (`rules/`, `skills/`)

- **Earn every line**: remove redundant prose; prefer checklists, concrete commands, and explicit completion criteria.
- **Progressive disclosure**: keep `SKILL.md` focused on workflow and decisions (target <= 250 lines); offload examples, checklists, and scripts into sibling files (`references/`, `scripts/`).
- **Attribution**: keep `metadata.credits` when adapting upstream skills.
