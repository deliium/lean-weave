# Phase 1: Capability audit and authority baseline

Plan: [index.md](index.md)\
Tasks: 1\
Depends on: V6-01 audited disposition and verified V3 CLI/MCP contracts

## Objective

Bind the audit to the actual source and installed builds. Distinguish CLI availability, frontend rendering, the MCP server role and verified MCP client compatibility.

## Current-Code Evidence

| Path | Symbols / behavior | Why it matters |
|---|---|---|
| `pyproject.toml`, `uv.lock` | Optional `mcp==2.3.0`; executable `wl` | Installed `.venv` reports Lean Weave `0.1.0` and MCP `2.3.0`; Lem/Herdr/OMP are not product dependencies. |
| `src/lean_weave/cli/commands/{feature,mcp}.py`, `src/lean_weave/integration/{service,contracts}.py` | Terminal views, local stdio launcher, separate approval, strict v1 DTOs | Existing surface and limits to validate, rather than infer from the roadmap. |
| `src/lean_weave/benchmark/fixtures/manifests/single_file_feature.json`, `tests/cli/test_feature_offline_e2e.py` | `test_review_persists_plan_without_patch_until_approve` uses the packaged `single_file_feature` | Real workflow lifecycle for Task 3's pending and completed seeds. |
| `tests/adapters/mcp/test_stdio.py` | `test_cli_discovers_and_calls_status_against_real_fixture` builds a separate synthetic Git repo via `make_repo` and `_review_feature` | Tests installed CLI wire and service parity with SDK calls; it does not use the packaged case or exercise an editor. |
| `.ai-factory/plans/v4-05-herdr-runtime-adapter/phase-01-installed-surface.md`, `docs/v4-execution-contracts.md` | Historical Herdr/OMP versions and terminal observations | Manual layout may reuse them; current or historical pane metadata has no workflow authority. |
| Lem `18e91fe804e2860548804bf2931ec37854b0cf03`: `scripts/build-webview-ncurses.lisp`, `src/interface.lisp`, `lem.asd`, `extensions/mcp-server/README.md`, `extensions/claude-code/claude-code-sdk.lisp` | Combined build, interface selection, packaged MCP server and external-agent delegation | Compiled frontend availability and reverse MCP direction are separate facts. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `.ai-factory/plans/v6-07-lem-ui-integration/index.md` | Update during execution | Bind the refreshed inventory and summarized test evidence to the tested HEAD and versions. |

## Task 1: Bind the installed capability inventory

### Intent

Prove which safe read/approval routes actually exist and which optional host capabilities are unavailable or unverified.

### Implementation Steps

1. Compare `git rev-parse HEAD` and `git status --short` to the planning baseline. Re-read the linked ADRs, predecessor receipts and current source if they drift; distinguish untracked plans from HEAD evidence. Record SDK metadata from the existing environment, plus resolved executable paths, version and binary hashes.
2. Recheck Lem's pinned package/build source and trustworthy local frontend selector. Inspect the pinned MCP extension docs and its client/server direction, transport, protocol revision, and any installed client source. Reuse the initial receipt below when hashes match. For drift, run only verified version/help commands (`lem -h`, `lem -v`, `herdr --version`, `omp --version`) with a 10-second deadline, stripped credentials, disposable home, read-only access to needed installed runtime libraries and no network. If safe probes cannot be repeated, retain the prior result as historical and mark the current row unverified. Never start an MCP server from Lem.
3. Compare Lean Weave's stdio/DTO contract to any discovered client. For already-installed verified clients only, test provider-free discovery/status on scratch fixtures with read-only `wl mcp serve`; no permanent config editing. Bind the client to Linux pipe/FIFO pairs or distinct connected Unix stream endpoints and separate stderr, as required by `docs/mcp.md`; an interactive terminal or file redirection is not the wire. If a Lem ncurses/webview renderer can be manually exercised without installs and with an isolated throwaway home and no network, record startup and exit separately from client negotiation; otherwise mark unrun. Do not use host/application default startup or launch OMP for a test.
4. Re-run the bounded Lean Weave regressions if the source or environment changes. Confirm `not_found` is indistinguishable for foreign/missing feature requests, no secret/token/source in public output, and no approval tool. Confirm terminal equality on a scripted fixture and strictly keep read, review decision and verification as different operations.

### Required Interfaces and Contracts

- Existing service DTO v1: `FeatureRequest(feature_id)`, `ResultRequest(feature_id, limit=32)`, `DiffRequest(feature_id, limit=32)`; limits 1–32, strict fields. `WorkspaceScope` binds the canonical Git top level out of band. Use existing `wl` launcher rather than new entrypoints.
- MCP pin `2.3.0` and protocol `2026-07-28`: `server/discover`, `tools/list`, `tools/call`, typed `structuredContent`. Read-only tools: `status`, `result`, `diff`, `approval_status`. Separate controlling TTY for `wl mcp approve`; no Lem/agent approval.
- The audit observes versions, help and fixtures only. No global dependency, installation, new user config, live feature approval, or release process.

### Requirement Evidence

Original Request work 1, 4 and 5; ADR-002, ADR-004, ADR-005 §§1–9; V3-03, V3-06 and V3-07; V6-01 remains an unwired package prototype. Match the correct-scope, wrong/missing-scope, expired-review and tool-absence combinations in the index.

### Error Handling and Logging

Record `VERIFIED`, `UNVERIFIED`, `NOT AVAILABLE` or `INCOMPATIBLE` per discrete capability, with evidence and fixed reason. Version mismatch or missing tool means no integration attempt. Preserve only version/hash, operation, outcome, duration and counts; no env values, plan text, feature IDs, raw stdout/stderr or transcripts.

### Tests

Use `test_cli_discovers_and_calls_status_against_real_fixture` for SDK-to-installed-CLI discovery, strict requests and scope refusal. Separately use `test_review_persists_plan_without_patch_until_approve` and `test_expired_review_checkpoint_projects_inspect_without_token` for the packaged fixture lifecycle. From project root, using existing `.venv`:

```sh
audit_tmp=$(mktemp -d /tmp/opencode/lean-weave-v607-pytest.XXXXXXXX)
timeout -k 5s 90s unshare -Urn env -u DEEPSEEK_API_KEY -u LW_OPENCODE_SMOKE -u LW_OPENCODE_INTERACTIVE \
  TMPDIR="$audit_tmp" PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  .venv/bin/python -m pytest -o addopts= -m 'not network' -q -p no:cacheprovider \
  tests/test_dependency_policy.py tests/cli/test_feature.py tests/integration/test_cli_parity.py \
  tests/adapters/mcp/test_tools.py tests/adapters/mcp/test_approval.py tests/adapters/mcp/test_stdio.py \
  tests/test_cli_mcp.py tests/integration/test_inspection.py \
  tests/cli/test_feature_offline_e2e.py::test_review_persists_plan_without_patch_until_approve \
  tests/cli/test_feature_offline_e2e.py::test_expired_review_checkpoint_projects_inspect_without_token
```

The missing-SDK test only supplies missing-extra evidence if an already provisioned SDK-free environment runs it; a skip in the MCP environment is not a pass. `test_mcp_approve_help_does_not_import_the_sdk` establishes the help-path import boundary; `docs/mcp.md` and `cli/commands/mcp.py::approve` establish the separate runtime entry point.

The context-only owner baseline (`tests/workflow/test_stage_context_packages.py`, `tests/context/test_dependency_coverage.py`, `tests/knowledge/test_projection.py`) is deterministic; run it with the same private `TMPDIR`, key removal and pytest flags, without the UID-remapped namespace if it makes trusted root-owned cache ancestors fail admission. Do not change the code-index path checks or skip required source/anchor cases. If provisioned tooling cannot run, record `NOT EVALUATED`.

### Acceptance Criteria

A named source and runtime tuple establishes supported reads and terminal approval. Missing installs or client incompatibility are explicitly classified; there is no claim of live Lem, vendor reconnect, provider savings or verified webview operation from static inspection or help.

### Verification

Compare the resulting inventory with this initial receipt; confirm hashes and runtime status labels are tied to the observed binaries. Existing first-party tests must pass or carry a precise environment blocker.

## Initial planning receipt (2026-12-13)

- **Lem:** `/usr/bin/lem`, package `lem-editor-webview-ncurses-nightly 2.3.0.926.g18e91fe80-1`, SHA-256 `5395f04bf2f4b850df22321f525ea4eede8247fcf610402a24a9ccebfe348044`. The local recipe `$HOME/.cache/yay/lem-editor-webview-ncurses-nightly/PKGBUILD` and pinned commit in the sibling `lem` source cache confirm both compiled frontends. Bounded, read-only, network-isolated `lem -h` / `lem -v` succeeded with the already-present embedded runtime libraries admitted read-only; version `2.3.0-18e91fe80 (X86-64-nya)`. `-i ncurses`, `-i webview` and `-q` are advertised; neither renderer was launched. `--help`/`--version` are SBCL's options for this build. `-e` is startup Lisp, not a demonstrated headless feature API. No external host is needed for the verified terminal-only fallback.
- **Lem MCP:** pinned source exposes an inbound HTTP `/mcp` server (`2024-11-05`); its Claude Code extension forwards external client config rather than proving native client support. This surface cannot be used as a client for Lean Weave's `2026-07-28` local stdio server. No other compatible native Lem client was found or verified; neither MCP endpoint was launched from Lem.
- **Herdr:** `0.9.5`, SHA-256 `14d9e8bc8b4a9e0118d77c32266f76d461f09b40342eb23752960bd89f59929d`; **OMP:** `19.4.9`, SHA-256 `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156`. Both match historical V4 receipts. Herdr schema 1, protocol 22 and OMP pane integration v10 are historical on that tuple; no current session status was queried. Manual layout only; same-build Herdr CLI source/license binding is unverified, so the project cannot mandate or distribute it. OMP as a `wl` MCP client remains unverified.
- **Existing tests at audited HEAD:** 85 selected V3/CLI/dependency-policy cases passed in network isolation. The 63 context/dependency/knowledge cases passed with a private temp directory under the ordinary user mapping; the initial UID-remapped attempt correctly refused the remapped root-owned cache ancestors (`unsafe_cache`). These are internal regression receipts; they do not test a Lem frontend.

## Phase Risks and Mitigations

- **Rollback:** Stop test-owned scratch processes and discard their ephemeral fixture selection. No settings, dependencies, runtime code or authoritative state are changed.
- **Estimated overhead:** 0 paid sends/tokens and $0 provider spend; ≤10 seconds per help/version probe and ≤90 seconds per regression group. Scripted provider fixture calls are local test activity only.

## Phase Completion Checklist

- Audit tuple and evidence limits are explicit; missing/unsupported optional paths remain clearly labeled.
- Update only Task 1 in `index.md` after verifying the refreshed audit.
