---
name: code-review
description: >-
  Review changes since a fixed point (commit, branch, tag, or merge-base) along
  independent parallel axes: Standards (documented repo conventions + Fowler
  smell & dead-code baseline), Spec (requirements, Touched Modules, and Out of
  Scope from docs/specs/), and conditional Security (triggered on high-risk
  surfaces or on request). Runs active axes in parallel fresh sub-agents and
  reports them side by side. Use when reviewing a branch, PR, or
  work-in-progress changes.
metadata:
  invocation: user
  credits:
    author: Matt Pocock
    url: "https://github.com/mattpocock/skills"
---

# Multi-Axis Code Review

Review changes since a fixed point along independent axes:

- **Standards**: does the code conform to this repo's documented coding standards, clean-code smell baseline, and dead-code hygiene?
- **Spec**: does the code faithfully implement the originating spec without missing requirements or scope creep?
- **Security** *(conditional)*: when the diff touches high-risk surfaces (or the user requests it), does it introduce vulnerabilities, secret leaks, or unsafe dependency/boundary behavior?

All active axes run as **parallel sub-agents with fresh context windows** so no axis pollutes or masks another.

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

On top of repo docs, the Standards axis always carries the **smell baseline** below (Fowler, _Refactoring_ ch. 3, plus dead-code hygiene):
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
- **Dead Code / Unused Symbols**: orphaned helpers, exports, parameters, feature flags, or config left unused by the diff → delete only after checking for dynamic imports, route/DI registration, or reflection callers; skip what configured linters already catch.
- **Message Chains**: long `a.b().c().d()` chains → hide behind one method on the first object.
- **Middle Man**: pass-through wrapper that mostly delegates → cut it, call target directly.
- **Refused Bequest**: subclass ignores/overrides most inherited behavior → prefer composition.

### 4. Decide whether to activate the Security axis

Activate the **Security** sub-agent if the user explicitly asks for security review **or** the diff touches any high-risk surface:
- AuthN / AuthZ, sessions, tokens, RBAC, permissions, or tenant isolation
- Untrusted input parsing, deserialization, template rendering, or file/path I/O
- Database queries, shell/subprocess calls, or outbound HTTP/RPC calls
- Secrets, crypto, webhook verification, or dependency manifests / lockfiles

If none apply, skip the **Security** sub-agent and note `Security: skipped (no high-risk surface in diff)`.

### 5. Spawn active sub-agents in parallel

Issue all active sub-agent calls together and wait for their reports.

**Standards sub-agent brief**:
- Provide the diff commands, commit list, repo standards file list, and the full smell baseline above.
- Task: "Report per file/hunk: (a) every breach of a documented standard (cite file + rule); (b) any baseline smell spotted (name it and quote the hunk), including Dead Code / Unused Symbols orphaned by the diff (verify no dynamic/DI/reflection callers before recommending deletion). Distinguish hard documented-standard breaches from baseline judgement calls. Repo standards override baseline. Skip anything tooling enforces."

**Spec sub-agent brief** (when spec exists):
- Provide the diff commands, commit list, and spec path/contents.
- Task: "Report: (a) spec requirements missing or partial; (b) scope creep — especially edits outside **Touched Modules** or touching **Out of Scope** items; (c) implemented requirements that look wrong. Quote the exact spec line for each finding."

**Security sub-agent brief** (when activated):
- Provide the diff commands, commit list, and changed high-risk files.
- Task:
  1. Run already-installed repo/local security checks on the changed scope if available (e.g., `gitleaks`, `pip-audit`/`npm audit`/`govulncheck`, `ruff check --select S`, `semgrep`). Do not install new tools; report unavailable checks briefly.
  2. Audit the diff against: **AuthN/AuthZ & IDOR** (missing permission/tenant checks, default-allow), **Injection & Path Traversal** (SQL/command/template injection, unvalidated paths, unsafe deserialization), **SSRF & Resource Abuse** (unvalidated outbound URLs, missing timeouts/bounds), **Secrets & Sensitive Logs** (hardcoded credentials, secrets in logs/errors/responses — redact with `<REDACTED>`), and **Dependency Changes** (unpinned or vulnerable additions).
  3. Report per file/hunk with severity (`High` / `Medium` / `Low`), concrete exploit/failure scenario, and fix. Separate confirmed issues from unverified hypotheses.

### 6. Aggregate without merging

Present each active report verbatim (or lightly cleaned) under `## Standards`, `## Spec`, and `## Security` (or the skipped note). Do **not** merge or rerank across axes.

End with a one-line summary: total findings per axis and the worst issue *within each axis* (if any).
