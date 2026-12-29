---
name: lang-python
description: >-
  High-discipline Python backend engineering guardrails that linters cannot
  enforce: async lifecycle & cancellation safety, explicit I/O timeouts and
  bounds, strict Pydantic boundary validation, narrow exception handling, and
  dependency injection seams, plus a minimal ruff + pyright starter config.
  Apply when writing, reviewing, or onboarding Python services or CLIs.
metadata:
  invocation: model
---

# Python Backend Guardrails

Rules here cover structural and runtime hazards that formatters and basic linters cannot catch. Keep style, import sorting, and syntax checks in `ruff` + `pyright`, not prose.

## 1. Async Lifecycle & Concurrency

- **Own every resource lifecycle**: open and close HTTP clients, DB pools, and queue connections via explicit `async with` or framework `lifespan` hooks; never leak per-request clients or rely on `__del__`.
- **Never block the event loop**: never call sync network/DB I/O (`requests`, blocking drivers) or heavy CPU work directly inside `async def`; offload blocking calls via `asyncio.to_thread()` or a dedicated worker.
- **No fire-and-forget tasks**: track spawned background tasks in a managed set/TaskGroup with explicit error logging and graceful shutdown cancellation.
- **Propagate cancellation**: never catch and swallow `asyncio.CancelledError`; if cleanup is needed, run it in `finally` or re-raise immediately.

## 2. Explicit Timeouts & Resource Bounds

- **Timeout every external I/O**: every HTTP request, RPC, DB query, lock acquire, and subprocess call MUST specify an explicit timeout (connect + read/total).
- **Bound retries and buffers**: cap retry attempts with exponential backoff + jitter on idempotent/transient errors only; cap batch sizes, queue depths, and response/stream reads instead of unbounded `fetchall()` or `read()`.

## 3. Strict Boundary Validation

- **Validate at the edge, trust inside**: parse all untrusted external inputs (HTTP bodies/query params, env/settings, webhook/queue payloads, third-party API JSON) into strict Pydantic models (or explicit typed decoders) at the module boundary.
- **No raw `dict[str, Any]` propagation**: pass validated domain/DTO objects across internal seams; fail fast with structured validation errors at the boundary.
- **Typed configuration**: load and validate runtime config once at startup (e.g., `pydantic-settings` or a typed config loader); never scatter raw `os.environ[...]` lookups through business logic.

## 4. Explicit Error Boundaries (No Bare `except`)

- **Ban bare `except:` and silent catches**: never write bare `except:` or `except Exception: pass`.
- **Catch narrow, preserve cause**: catch specific transport/domain exceptions at seam boundaries and chain context with `raise DomainError(...) from exc`.
- **Safe observability**: attach structured context (request/job ID, entity key) to error logs; never log secrets, tokens, cookies, or raw sensitive payloads.

## 5. Dependency Injection & Testable Seams

- **Inject collaborators**: pass DB sessions, HTTP clients, clocks, config, and filesystem roots through constructors, function arguments, or framework DI (`Depends(...)`) instead of module-level mutable singletons.
- **Test at seams without patching internals**: use DI overrides or lightweight fakes/adapters at boundaries rather than monkeypatching private functions.

## 6. Minimal Mechanical Guardrails (`pyproject.toml`)

If the repository lacks a Python linter or typechecker, start with this minimal baseline:

```toml
[tool.ruff]
target-version = "py311"
line-length = 100

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "ASYNC", "S"]
ignore = ["S101"] # allow assert in tests

[tool.pyright]
typeCheckingMode = "standard"
pythonVersion = "3.11"
exclude = ["**/__pycache__", ".venv", "build", "dist"]
```

Baseline verification commands to register in project `AGENTS.md`:

```bash
ruff check . && ruff format --check .
pyright
pytest
```
