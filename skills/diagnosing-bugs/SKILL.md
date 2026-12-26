---
name: diagnosing-bugs
description: >-
  Diagnosis loop for hard bugs and performance regressions: build a tight,
  red-capable feedback loop first, reproduce and minimise, rank falsifiable
  hypotheses, instrument, lock down with a regression test, and clean up. Use
  when diagnosing/debugging something broken, throwing, failing, or slow.
metadata:
  invocation: model
  credits:
    author: Matt Pocock
    url: "https://github.com/mattpocock/skills"
---

# Diagnosing Bugs

A discipline for hard bugs. Skip phases only when explicitly justified.

When exploring the codebase, read `GLOSSARY.md` and `docs/features/INDEX.md` (if they exist) to get a clear mental model of the relevant modules, and check ADRs in the area you're touching.

## Redact

This skill has you show commands, outputs and captured artifacts. **Redact every secret first**: write `<REDACTED>` in its place. Build loops against env vars so credentials stay in the environment rather than in what you show.

If the redacted output is not enough to diagnose the bug, say so and ask the user.

## Phase 1: Build a feedback loop

**This is the skill.** Everything else is mechanical. If you have a **tight** pass/fail signal for the bug (one that goes red on _this_ bug), you will find the cause. If you don't have one, no amount of staring at code will save you.

### Ways to construct one, in roughly this order

1. **Failing test** at whatever seam reaches the bug: unit, integration, e2e.
2. **Curl / HTTP script** against a running dev server.
3. **CLI invocation** with a fixture input, diffing stdout against a known-good snapshot.
4. **Headless browser script** (Playwright / Puppeteer) that drives the UI and asserts on DOM/console/network.
5. **Replay a captured trace** (network request / payload / event log) through the code path in isolation.
6. **Throwaway harness** spinning up the minimal subset of the system that hits the bug path.
7. **Property / fuzz loop** for "sometimes wrong output".
8. **Bisection harness** (`git bisect run`) when a regression appeared between two known states.
9. **Differential loop** comparing old vs new version/config outputs.
10. **HITL bash script** (last resort): drive the human with [scripts/hitl-loop.template.sh](scripts/hitl-loop.template.sh) so captured output feeds back deterministically.

### Tighten the loop

Once you have _a_ loop, tighten it:
- Faster (cache setup, narrow test scope — seconds, not minutes).
- Sharper signal (assert on the exact symptom, not "didn't crash").
- Deterministic (pin time, seed RNG, isolate filesystem, freeze network).

For non-deterministic bugs, raise the reproduction rate (100x loop, stress, narrow timing windows) until it is reliably debuggable.

### When you genuinely cannot build a loop

Stop and say so explicitly. List what you tried and ask the user for environment access, a redacted artifact (HAR/logs/recording), or permission to add temporary instrumentation. **Do not hypothesise without a red-capable loop.**

### Completion criterion

Name **one command** you have **already run at least once** (redacted output shown) that is:
- [ ] **Red-capable** on the user's exact symptom
- [ ] **Deterministic**
- [ ] **Fast** (seconds)
- [ ] **Agent-runnable**

## Phase 2: Reproduce + minimise

Run the loop and confirm it reproduces the **exact** user symptom. Then shrink inputs, callers, config, and steps **one at a time**, re-running after each cut, until every remaining element is load-bearing.

## Phase 3: Hypothesise

Generate **3–5 ranked, falsifiable hypotheses** before testing any:

> Format: "If `<X>` is the cause, then `<changing Y>` will make the bug disappear / `<changing Z>` will make it worse."

Show the ranked list to the user before testing (don't block if the user is AFK).

## Phase 4: Instrument

Map each probe to a specific prediction. **Change one variable at a time.**
- Prefer debugger/REPL inspection first, targeted boundary logs second.
- Tag every debug log with a unique prefix, e.g. `[DEBUG-a4f2]`, so cleanup is one grep.
- **Perf branch**: establish a baseline measurement/profiler/query plan first, then bisect.

## Phase 5: Fix + regression test

Write the regression test **before the fix** at a **correct seam** (if no correct seam exists, flag that architectural finding explicitly):
1. Turn the minimised repro into a failing test at that seam and watch it fail.
2. Apply the minimal fix and watch it pass.
3. Re-run the Phase 1 loop against the original (un-minimised) scenario.

## Phase 6: Cleanup

- [ ] Original repro no longer reproduces (re-run Phase 1 loop)
- [ ] Regression test passes (or missing seam documented)
- [ ] All `[DEBUG-...]` instrumentation removed (`grep` the prefix)
- [ ] One-off throwaway prototypes deleted; if the diagnostic harness covers a recurring failure or state-inspection path, promote it into a project debug CLI (`--dry-run`, `--json`, deterministic exit code) and record it in `docs/features/`
- [ ] Root cause recorded in commit/PR message (and suggest updating `docs/features/` pitfalls if recurring)
