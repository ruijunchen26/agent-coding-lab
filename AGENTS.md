# agent-coding-lab

Personal Agent Coding rules, skills, templates, and snapshot distribution CLI (`aglab`).

## Verification Commands

```bash
python3 -m unittest discover -s tests -v
./bin/aglab doctor
./bin/aglab doctor --json
```

## Non-Negotiable Constraints

- Zero third-party Python dependencies: `src/aglab/` must use Python 3 standard library only.
- Strict isolation: never use live symlinks for distribution; all deployments are explicit snapshot copies tracked by SHA-256 manifests or lockfiles.
- Protect user content: `aglab sync` must never touch `~/.gemini/config/GEMINI.md`, unmanaged skills, or text outside `<!-- aglab:begin -->` ~ `<!-- aglab:end -->` Managed Blocks.
- Keep `rules/AGENTS.md` at or under 80 lines and 8,192 bytes.
- Every skill in `skills/*/SKILL.md` must declare `metadata.invocation: user | model`; `user` skills must not instruct invoking another `user` skill.

## Navigation

- Domain terms & module responsibilities: `GLOSSARY.md`
- Standards not enforced by tooling: `CODING_STANDARDS.md`
- Feature entry points & pitfalls: `docs/features/INDEX.md`
- Architecture decisions: `docs/adr/`
