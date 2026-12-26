---
name: verify-evidence
description: >-
  Evidence-before-confidence verification protocol. Proves changes work in the
  running environment with concrete commands, redacted outputs, and explicit
  coverage gaps before claiming completion. Promotes wrapping high-frequency
  verification paths as thin --dry-run + --json CLIs. Use before finishing any
  slice, bug fix, or PR.
metadata:
  invocation: model
---

# Verify Evidence

Confidence comes from execution evidence, never from reading code and assuming it works.

## Evidence Ladder (Aim as High as Applicable)

1. **Level 1 — Static guardrails** (repo lint, typecheck, build): **mandatory baseline whenever configured**, *never sufficient alone*. Do not silence failures with suppression comments (`eslint-disable`, `# noqa`, `@ts-ignore`, etc.) without explicit justification.
2. **Level 2 — Automated tests** (unit / integration tests at public seams): verifies contract and regressions.
3. **Level 3 — Real execution path** (CLI invocation, HTTP/API request, DB roundtrip, browser UI flow): proves the change works end-to-end in the real runtime.

## Agent Debug CLI Contract

For repeated verification or app-interaction paths (seeding state, checking invariants, triggering flows, inspecting outputs), build a thin executable CLI instead of relying on verbose prose docs:
- **Replaces docs to save tokens**: one deterministic command beats pages of manual instructions.
- **Safe dry-run**: support `--dry-run` (zero side effects) for any mutating path.
- **Low-noise structured output**: support `--json` with concise, parseable fields (never raw log dumps).
- **Semantic exit codes**: exit `0` on verified pass, non-zero on failure or conflict.
- **Discoverable**: provide minimal `--help` and record the exact command in `docs/features/<feature>.md`.

## Verification Checklist

Before declaring any slice or fix complete:

1. **Run the exact verification commands** — do not cite stale outputs from before your last edit.
2. **Check edge cases & negative paths** — prove failure modes fail safely (e.g., conflicts, invalid input, idempotent re-runs).
3. **Redact secrets** — replace any token, cookie, or credential with `<REDACTED>` before quoting output.
4. **Report structured evidence**:

```markdown
### Verification Evidence
- **Commands Run**:
  - `<cmd 1>` → `<exit code, pass count / key output>`
  - `<cmd 2>` → `<exit code, key output>`
- **Real Path Verified**: <what user-observable behavior was exercised>
- **Not Covered / Residual Risk**: <explicitly list anything not executed, e.g. manual UI check or external API>
```

## Forbidden Claims

Never say "should work", "looks correct", "compiles cleanly so it's done", or "logic is sound" without corresponding execution evidence. If a check cannot be run in the current environment, state that explicitly as **Unverified**.
