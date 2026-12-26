# agent-coding-lab

Personal Agent Coding rules, skills, project templates, and isolated snapshot distribution CLI (`aglab`).

## Design Goals

- **Isolation first**: edit and test rules/skills freely inside `agent-coding-lab`; live tools and projects update **only** on explicit snapshot copy (`aglab sync` / `aglab project upgrade`).
- **Context hygiene**: `rules/AGENTS.md` stays <= 80 lines; workflows live in progressive-disclosure `SKILL.md` files; Antigravity loads coding rules via `trigger: model_decision` so non-coding chats stay clean.
- **Cross-tool coexistence**: Antigravity keeps `~/.gemini/config/GEMINI.md` private; Claude Code and Codex use `<!-- aglab:begin/end -->` Managed Blocks.
- **Single-agent closed loop (v1)**: 12 skills covering onboarding, alignment interview (`grill-me`), spec, vertical slicing, design, TDD, debugging, evidence verification, two-axis review, PR, cross-session handoff, and retro learning.

## Quick Start

Add `bin/` to your shell `PATH` (optional, or invoke `./bin/aglab` directly):

```bash
export PATH="/Users/rj.chen/Documents/antigravity/agent-coding-lab/bin:$PATH"
```

### 1. Check Repository Health

```bash
aglab doctor
aglab doctor --json
```

### 2. Publish to Global Tools (On Demand)

```bash
# Preview changes without writing anything
aglab sync --dry-run
aglab sync --dry-run --json

# Publish all rules & skills to detected targets (Antigravity + existing Claude/Codex)
aglab sync

# Publish only specific skills
aglab sync --skills tdd,code-review

# Inspect drift between agent-coding-lab and installed targets
aglab diff

# Cleanly remove aglab-managed files (preserves GEMINI.md, unmanaged skills, and text outside Managed Blocks)
aglab remove --dry-run
```

### 3. Onboard & Upgrade Individual Projects (Per-Project Isolation)

```bash
# Scaffold docs/templates only (uses global skills)
aglab init /path/to/project

# Scaffold templates AND pin isolated project-local copies of skills into .agents/skills/
aglab init /path/to/project --skills all
aglab init /path/to/project --skills tdd,code-review,verify-evidence

# Check which pinned skills are outdated or locally modified
aglab project diff /path/to/project

# Upgrade selected (or all pinned) skills on demand
aglab project upgrade /path/to/project --dry-run
aglab project upgrade /path/to/project --skills tdd
```

## Directory Map

- `rules/AGENTS.md` — Global coding constitution (<= 80 lines SSOT).
- `skills/` — 12 full-lifecycle skills (`invocation: user | model`) + `lang/` reserved for battle-tested language packs.
- `templates/project/` — Minimal project scaffold (`AGENTS.md`, `CODING_STANDARDS.md`, `GLOSSARY.md`, `docs/{adr,features,specs,handoffs}/`).
- `research/` — Distilled external practices, source links, and v1.5 / v2 deferral ADRs.
- `bin/aglab`, `src/aglab/`, `tests/` — Zero-dependency Python 3 distribution & hygiene CLI with isolated unit tests.

## References

- **Poteto Articles (`@poteto`)**: https://x.com/poteto/articles ([notes](./research/poteto.md))
- **Matt Pocock Skills (`mattpocock/skills`)**: https://github.com/mattpocock/skills ([notes](./research/matt-pocock.md))

See [research/README.md](./research/README.md) for the full source index and adoption/deferral rubric.
