# Phase 01: Prerequisites and optional packaging

Plan: [index.md](index.md)  
Tasks: 1–2  
Depends on: v3-02 and accepted ADR-005

## Objective

Establish a verified upstream baseline and a lockable optional SDK with no protocol dependency in the default installed package.

## Current-Code Evidence

| Path | Evidence |
|---|---|
| `.ai-factory/adr/ADR-005-optional-external-client-protocol-adapters.md`, `.ai-factory/RULES.md`, `tests/test_dependency_policy.py` | ADR-005 is accepted; commit `6c124c2` applies the approved rule and test changes. The three existing dependency-boundary tests already cover direct core dependencies, optional placement, and static SDK imports. |
| `src/lean_weave/workflow/session.py::FeatureSession.resume`, `src/lean_weave/workflow/orchestrator.py::_cancel_requested`, `src/lean_weave/worktree/registry.py::read_cancel_marker_scoped` | Active resume uses the legacy reader; the driver treats probe failures as absent. The scoped reader and pre-dispatch checks already exist. |
| `pyproject.toml`, `uv.lock`, `src/lean_weave/cli/app.py` | The project supports Linux Python ≥3.12; both entrypoints are installed from one wheel. Keep existing core dependency constraints, aliases and `spikes` entries. |
| `tests/spikes/test_langgraph_probe.py`, `spikes/langgraph_probe/probe.py` | The full suite imports LangGraph at collection. A warmed development environment can hide this distinction; the full repository suite must explicitly select `spikes`, while SDK-free product checks must not. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| None for Task 1 | Verify | Any corrective work belongs to a separately approved upstream v3-02 fix; this plan does not edit workflow or governance. |
| `pyproject.toml`, `uv.lock` | Modify in Task 2 | Add `[project.optional-dependencies].mcp = ["mcp==2.3.0", "anyio>=4.16,<5"]` (the adapter imports AnyIO directly); lock resolved versions/hashes. Do not enable the SDK's `cli` extra. |
| `tests/test_dependency_policy.py` | Extend assertions in Task 2 | Assert MCP extra/pin, no competing dependency-group entries, and no adapter imports from core components; preserve every existing assertion. The only application-to-adapter import is the explicit lazy CLI launch edge in Phase 3. |

## Task 1: Verify upstream execution and activation gates

### Implementation Steps and Contracts

1. Confirm the current effective ADR-005 is explicitly accepted, the committed `RULES.md` and dependency-policy changes are in force, ADR-002 remains accepted, and v3-01 is deferred. Record the project owner's explicit approval of this separate implementation plan before Task 2. If governance changed, stop and obtain approved changes through the owning workflow.
2. Require offline upstream evidence for the v3-02 Phase 3 active-marker contract. On a disposable checkout, use `tests/integration/support.py` and the blocked provider pattern from `tests/integration/test_timeouts.py`. Start in review mode; use a strict service approval or eligible scoped resume with a barrier at provider I/O. Once the call is active, publish malformed marker data, or a structurally valid marker bound to the wrong worktree, in separate cases; release the barrier. Cover scoped start across a stage/effect boundary too. Use a valid marker and an absent marker as controls. Inspect the durable checkpoint, marker, provider attempts and verification/effect counts after return. A final `state_unavailable` response alone does not show execution stopped.
3. After the upstream owner provides the fix and tests, rerun the focused and full offline suites. Advance only if both marker cases stop at the next guarded boundary for inspection, preserve evidence and prior accepted effects, do not become terminal success or cancellation, and do not dispatch a later effect or check. A valid marker retains existing cooperative-cancel semantics and legacy CLI behavior remains compatible. Do not repair this in the adapter.

### Requirement Evidence, Errors and Logging

Original Request governance; ADR-005 §7 and Approval and activation; v3-02 Phase 3 Task 6. This is an activation gate even if other tests pass. Record only outcome codes, counts, revision and exact commands in the acceptance evidence. Keep marker bytes, workspace paths, credentials, and token details out of logs.

### Tests, Verification and Acceptance

```sh
lanes=$(mktemp -d /tmp/opencode/lean-weave-v303-upstream.XXXXXX)
env -u DEEPSEEK_API_KEY UV_PROJECT_ENVIRONMENT="$lanes/core" \
  uv run --offline --locked --exact --python 3.12 pytest -ra -o addopts='' \
  tests/integration tests/test_dependency_policy.py
env -u DEEPSEEK_API_KEY UV_PROJECT_ENVIRONMENT="$lanes/repo" \
  uv run --offline --locked --exact --python 3.12 --group spikes pytest -ra -o addopts=''
```

Pass: committed upstream regressions include both active-marker cases and controls and both commands have zero failures. Otherwise leave this task unchecked and do not begin runtime work. Current historical baseline: focused 119 and full 1,365 passed in the existing development environment, but the temporary active-marker probe failed the required behavior. An offline cache miss is a setup failure; prime the selected locked environments separately and repeat these exact offline runs. Neither lane reuses or modifies the checkout's `.venv`.

## Task 2: Lock and isolate the optional SDK

### Implementation Steps and Contracts

1. Add the extra shown above. Run `uv lock`, inspect the diff, and preserve independently resolvable default and optional environments. The temporary planning resolution retained existing versions; if later resolution forces core dependency changes, stop for explicit approval before proceeding.
2. Verify the official wheel metadata, version and protocol at install time. The inspected system distribution points to `modelcontextprotocol/python-sdk`, is MIT, and declares Python ≥3.10. PyPI's unyanked 2.3.0 universal wheel SHA-256 is `dd0c44c089d16453e8ae31a3877a0054d7a2314caaa81f5e0541b9b1734b2377`; match the official distribution via the lock. Target `mcp.types.LATEST_PROTOCOL_VERSION == "2026-07-28"` and constructor callbacks on `mcp.server.Server`; do not depend on legacy FastMCP decorators. Repeat the SDK-only discovery/list/call probe already verified in a fresh Python 3.12 environment, using `mcp.client.Client` with `StdioServerParameters`, `mcp.server.stdio.stdio_server` and `Server.run`. Locate the wheel via the declared index when priming a cache; run acceptance offline.
3. Build the wheel and install it into two fresh environments outside the checkout, one plain and one with `[mcp]`. Use the lock-exported runtime requirements to constrain dependencies. With `PYTHONPATH` unset, assert the relevant distributions are not installed in the plain environment and neither `mcp` nor `mcp_types` is importable. Repeat the normal `lean_weave`, CLI, `integration`, and `workflow` imports and both help paths with the extra installed; assert none of those paths populate `sys.modules` with either SDK namespace or the adapter. Only explicit serve may import the SDK; being installed cannot hide an eager import. Separate wheel installs prove the published boundary, independent of package presence in a development environment or the lock.

### Requirement Evidence, Errors and Logging

Original Request required work 1; ADR-005 §§1, 4, 5, 9. A missing artifact in an offline cache is a setup failure to report, not a passing check or permission to install into the default env. An unexpected negotiated revision or dependency boundary is a hard failure. Log version, negotiated revision and resolution outcome only.

### Tests, Verification and Acceptance

```sh
lane=$(mktemp -d /tmp/opencode/lean-weave-v303-deps.XXXXXX)
env -u DEEPSEEK_API_KEY UV_PROJECT_ENVIRONMENT="$lane/core" \
  uv run --offline --locked --exact --python 3.12 pytest -q \
  tests/test_dependency_policy.py tests/integration/test_contracts.py
uv lock --check
out=$(mktemp -d /tmp/opencode/lean-weave-v303-wheel.XXXXXX)
uv build --offline --wheel --out-dir "$out"
uv export --offline --locked --no-default-groups --no-emit-project --no-hashes -o "$out/core.txt"
uv export --offline --locked --no-default-groups --no-emit-project --no-hashes --extra mcp -o "$out/mcp.txt"
wheel=$(find "$out" -maxdepth 1 -name 'lean_weave-*.whl' -print)
uv venv --offline --python 3.12 "$out/core"
uv venv --offline --python 3.12 "$out/extra"
uv pip install --offline --python "$out/core/bin/python" -c "$out/core.txt" "$wheel"
uv pip install --offline --python "$out/extra/bin/python" -c "$out/mcp.txt" "$wheel[mcp]"
```

From `$out` with `PYTHONPATH` unset, both installations support both aliases and retain the original entry points. The default env finds no protocol SDK, even after normal imports/help; the extra env reports MCP and `mcp-types` 2.3.0, negotiates `2026-07-28`, and discovers and invokes a single inert test tool. The package smoke test does not use a model, a real feature, or a listener.

## Phase Risks and Rollback

- A green historical suite can conceal a missing cancellation boundary; block on behavioral evidence, not the checkbox history. A dependency resolution change can make MCP a de facto default; require the two clean installs.
- Rollback: revert only the V3-03 optional-extra/lock/test delta if introduced. Keep approved governance and the upstream service intact; no state migration.

## Phase Completion Checklist

Both tasks meet their verification criteria; record evidence against the revision and update only [index.md](index.md).
