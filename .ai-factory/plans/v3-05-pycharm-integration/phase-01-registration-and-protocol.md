# Phase 1: Registration and protocol

- Plan: [index.md](index.md)
- Tasks: 1–2
- Depends on: delivered v3-02/v3-03; v3-04 is a reference and its current changes must be preserved.

## Objective

Validate one copyable Air registration against the installed Lean Weave launcher and shared MCP protocol without requiring an IDE, agent, network, or user's configuration.

## Current-Code Evidence

| Path | Symbols / sections | Reuse |
|---|---|---|
| `src/lean_weave/cli/commands/mcp.py` | `serve`, `approve` | Existing absolute-path and grant validation, optional SDK, stderr launch failures. |
| `src/lean_weave/adapters/mcp/{server,tools,stdio}.py` | `run_stdio`, `ToolRegistry`, `open_transport` | Existing tool contract and Linux stdio boundary. |
| `tests/adapters/mcp/test_stdio.py` | `_cli_params`, `_review_feature`, `test_cli_discovers_and_calls_status_against_real_fixture` | Real CLI process, canonical Git fixture, SDK `Client`, read-only wire lane. |
| `tests/integration/support.py` | `make_repo`, `git` | Disposable, deterministic Git repository and linked worktree. |
| `tests/test_cli_mcp.py`, `tests/test_dependency_policy.py` | CLI refusals and core/extra import policy | Existing negative launch and dependency lanes. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `docs/examples/jetbrains-air-mcp.json` | Create | One valid, inert example with an absolute executable and repository placeholder. |
| `tests/adapters/mcp/test_stdio.py` | Modify | Extend the existing real CLI test to use this example and add sibling-scope coverage on the same path. Preserve the current pipe/socket and OpenCode tests. |

## Task 1: Define the Air registration

### Intent

Provide the smallest documented Linux configuration; leave activation with the operator.

### Implementation Steps

1. Add the following strict JSON to `docs/examples/jetbrains-air-mcp.json`:

   ```json
   {
     "mcpServers": {
       "lean_weave": {
         "command": "/absolute/path/to/bin/wl",
         "args": ["mcp", "serve", "--workspace", "/absolute/path/to/source-checkout"]
       }
     }
   }
   ```

2. Verify an installed launcher, for example `realpath .venv/bin/wl`, `test -x /resolved/path/to/wl`, and `/resolved/path/to/wl mcp serve --help`. Do not hardcode a workstation path in the example. No `~`, shell expansion, wrappers, `cwd`, env entries, review grants, undocumented JetBrains keys, OpenCode `protocol`/`codemode` fields, URLs, or secrets. JSON argv preserves spaces.
3. The example is a merge source only. Never write `~/.jetbrains/mcp/mcp.json`, the active IDE, or an OpenCode configuration from code or tests. A name collision requires a manual operator choice (update the known entry or choose a new name); unrelated entries remain intact.

### Required Interfaces and Contracts

Air consumes a `mcpServers` object with `command` string and `args` array. The entry launches `wl mcp serve` with the canonical source Git top level. Defaults are read-only; protocol negotiation is the selected agent's responsibility.

### Requirement Evidence

Original Request §§2–3; index decisions A–B; JetBrains [Extend agent capabilities](https://www.jetbrains.com/help/air/air-in-ides-extend-agent-capabilities.html); `docs/mcp.md` Launching.

### Error Handling and Logging

Missing or non-executable paths are diagnosed before launch; invalid scope or missing optional SDK retains the installed CLI's existing nonzero exit and safe stderr. No new logger, stdout text, or diagnostic containing secrets.

### Tests

Run `python -m json.tool docs/examples/jetbrains-air-mcp.json`. Task 2 pins exact shape and executes it with only the two placeholders substituted.

### Acceptance Criteria

One valid Air entry, no ambient authority, no installer or changes to real user configuration.

### Verification

Run the JSON validator and launcher help above; expect the installed CLI's `--workspace`, `--operator-config`, and three grant flags, while the example passes only `--workspace`.

## Task 2: Exercise the example against the installed adapter

### Intent

Prove that the actual example launches the shared adapter, and that route identity comes from launch scope rather than process cwd or a supplied feature ID.

### Implementation Steps

1. In `test_cli_discovers_and_calls_status_against_real_fixture`, load `docs/examples/jetbrains-air-mcp.json` from `REPO_ROOT`. Assert equality with Task 1's single entry before substituting placeholders. Resolve the installed console script with `Path(sys.executable).with_name("wl").resolve(strict=True)` and assert it is executable. The MCP test lane is an installed development environment; a missing launcher should give a clear install failure, rather than quietly falling back to `uv` or `python -c`. Use it as `StdioServerParameters.command`, pass the example's argv with the checkout path substituted, and reuse `_cli_params(repo).env` to keep credentials out of the run. Keep `_cli_params` itself unchanged for other tests.
2. Use `make_repo(tmp_path, name="source checkout")` and reuse `_review_feature` to seed one pending record with the mock provider. Keep the external operator fixture in `tmp_path`, outside the checkout. Run the child from a different cwd; the checkout path with a space must arrive as one literal argv element. Assert the existing four-tool list, modern discovery, pending status, and forbidden ungranted `start`. For `status` and `result`, use the same arguments on the direct service and wire calls (`limit: 1` for `result`) and compare `structured_content` with the direct DTO serialized using `model_dump(mode="json")`; assert the separate success `content` list is empty. For a wrong ID or rejected request, assert `is_error`, the fixed safe envelope, and no leaked absolute path or approval token.
3. Create a sibling linked worktree using `git` from `tests/integration/support.py`. Use the same entry with the sibling path as explicit scope, keep the original feature ID, and expect `not_found` with no feature operation. Use a sibling cwd with the *original* explicit scope for the positive case: switching cwd does not transfer the bound authority. Use the same source scope with an unexpected `workspace` argument and expect `invalid_request`. Ensure the seeded status is unchanged after the refusals.
4. Reuse the existing CLI validation tests for relative/invalid scope and malformed grant combinations. Run the full focused suites; do not replicate adapter projections, fixture workflow drivers or an Air/ACP host in offline test code.

### Required Interfaces and Contracts

SDK discovery negotiates `2026-07-28` (`server/discover`, `tools/list`, `tools/call`); service `api_version` is independently `1`. Uses `FeatureService(WorkspaceScope(repo, frozenset({"read"})))`. Error handling does not assume a foreign feature can be identified as such; it appears as `not_found`.

### Requirement Evidence

Original Request §§3–8; index decisions A–F and G. `test_scope.py`, `test_control.py`, `test_inspection.py`, `test_tools.py`, `test_approval.py`, existing `test_stdio.py` and `test_parity.py` cover revalidation, stale gates, bounded projections, cancellation, disconnect, stdout and provider invariants.

### Error Handling and Logging

Failed spawn, wire negotiation, and tool error are distinct test failures. Preserve existing debug logging on stderr and bounded wire data; no test debug dumps of raw packets containing plan data, paths or credentials.

### Tests

```sh
uv run --locked --extra mcp pytest -q tests/integration tests/adapters/mcp tests/test_cli_mcp.py tests/test_dependency_policy.py
uv run --locked --isolated --group dev pytest -o addopts='' -q -r s tests/test_cli_mcp.py::test_missing_extra_has_a_fixed_hint
```

No PyCharm or network requirement for test execution after dependencies are available; use `uv run --offline` when the locked dependencies are cached. The SDK-free command runs in a separate environment so it does not remove MCP from the main development environment. Require `test_missing_extra_has_a_fixed_hint` to pass there; a skip means the environment was not SDK-free and does not count. Run the existing MCP parity over the packaged `multi_file_feature` fixture and `verify_then_repair`; preserve V1's documented compatibility baseline and exact V2 two-path delivered-source proof. Run the available v3-04 static and shared-regression tests; when its prerequisites are available, run the opt-in OpenCode lane separately with `LW_OPENCODE_SMOKE=1 LW_OPENCODE_INTERACTIVE=1 uv run --locked --extra mcp pytest -q tests/adapters/mcp/test_opencode.py`. That lane uses a scripted loopback provider, not Air.

### Acceptance Criteria

The published example launches the installed adapter with a checkout path containing spaces; shared feature status/result and errors agree with direct service behavior; wrong workspace and forged scope are rejected without effects. The SDK-free lane passes the missing-extra check; the dependency/import policy and absence of JetBrains dependency changes are verified separately.

### Verification

Run both lanes above without live model access. Record the installed-SDK suite and SDK-free result separately, including intentional skips. The SDK lanes are not evidence of Air tool delivery.

## Phase Risks and Mitigations

- Passing SDK tests could be mistaken for JetBrains compatibility. Only Phase 3 measures the actual Air session.
- An existing OpenCode working change could be overwritten. Add narrowly to the real CLI test and re-run current shared and v3-04 lanes; do not rewrite v3-04 helper files.

## Rollback

Remove the new example and its specific test edits; leave pre-existing stdio, SDK, fixtures and config unchanged. No state migration.

## Phase Completion Checklist

- Example and fixture-driven protocol checks meet their acceptance criteria.
- Record exact offline outcomes and update Tasks 1–2 in `index.md`.
