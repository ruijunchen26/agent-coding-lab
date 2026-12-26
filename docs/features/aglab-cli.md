# Feature: `aglab` CLI & Snapshot Engine

## Entry Points

- CLI executable: `bin/aglab`
- Argument parser & command dispatch: `src/aglab/cli.py`
- Target path & rendering config: `src/aglab/config.py`
- Snapshot copy, SHA-256 & Managed Block engine: `src/aglab/snapshot.py`
- Global sync (`sync` / `diff` / `remove`): `src/aglab/sync.py`
- Per-project init & upgrade (`init` / `project diff` / `project upgrade`): `src/aglab/project.py`
- Hygiene checker (`doctor`): `src/aglab/doctor.py`

## Verification / Driver Commands

```bash
# Run full isolated test suite
python3 -m unittest discover -s tests -v

# Run repository hygiene checks (human & JSON)
./bin/aglab doctor
./bin/aglab doctor --json

# Dry-run global publish without writing
./bin/aglab sync --dry-run --json
```

## Pitfalls

- Never hardcode `Path.home()` inside core sync/project functions; inject target roots so tests stay 100% isolated.
- For Managed Blocks (`<!-- aglab:begin -->` ~ `<!-- aglab:end -->`), hash ONLY the managed block interior so user edits outside the markers never trigger `LOCAL_CONFLICT`.
- Antigravity global coding rules live at `rules/aglab-coding.md` (with `trigger: model_decision`), never `GEMINI.md`.
