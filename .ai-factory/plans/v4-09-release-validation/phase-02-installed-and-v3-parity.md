# Phase 2: Verify the installed wheel and V3 authority parity

- Plan: [index.md](index.md)
- Tasks: 2
- Depends on: Task 1's frozen candidate and eligible source test environments for parity, and its hashed wheel for installed smokes. A missing wheel blocks only the installed lane; preserve independent source evidence. No path receives GO without its required gates.

## Objective

Verify the core wheel and optional local MCP path on their own merits, and replay V3 feature lifecycle/authority parity against the frozen source.

## Current-Code Evidence

| Path | Symbols / sections | Use |
|---|---|---|
| `src/lean_weave/integration/{service,contracts}.py`, `src/lean_weave/workflow/session.py` | `FeatureService`, `WorkspaceScope`, `FeatureSession` | Versioned scoped facade over the same native feature execution. |
| `src/lean_weave/adapters/mcp/{tools,stdio,approval}.py` | Bounded tools, stdio, separate terminal approval | No protocol-side approval or duplicate authority. |
| `tests/integration/test_cli_parity.py`, `tests/adapters/mcp/test_parity.py` | `test_cli_and_service_are_the_same_workflow_per_context_mode`, `test_cli_matches_mcp_review_workflow`, `LW_V307_OFFLINE` | Same-fixture native and wire parity with versioned sanitized observations. |
| `tests/adapters/mcp/test_stdio.py`, `docs/examples/jetbrains-air-mcp.json` | `test_cli_discovers_and_calls_status_against_real_fixture`, checked-in Air example | Current SDK and source-scope control; distinct from actual Air UI. |
| `tests/worktree/test_manager.py`, `tests/cli/test_feature_isolation_e2e.py`, `tests/cli/test_feature_recovery_e2e.py` | Dirty-origin and sibling-scope tests, `test_separate_runs_do_not_share_checkpoints`, `test_unauthorized_write_path_fails_closed`, `test_post_edit_failure_blocks_cli_to_service_recovery` | Separate worktrees/checkpoints, refused writes and refusal to replay an unconfirmed effect. |

## Files to Change

| Path | Action |
|---|---|
| Bundle `index.md` | Update Task 2 status when verified. |
| `$E/core/`, `$E/mcp/`, `$E/installed-core.json`, `$E/installed-mcp.json`, `$E/v3-parity.xml`, `$E/v3-parity.jsonl` | Candidate-only environments and sanitized receipts. No tracked source, test, settings or dependency edits. |

## Task 2: Verify installed entry points and V3 authority parity

### Intent

Distinguish a supported tested path from a source-only run, historical client receipt or optional observation.

### Implementation Steps

1. Use two pre-provisioned **non-editable** installs of the exact candidate wheel or, only with express approval, install it offline into two fresh private environments from locked dependencies using the `docs/v3-readiness.md` wheel recipe. Use one core-only environment and a second with the pinned MCP extra. Verify the install record names Task 1's wheel SHA; compare installed `lean_weave/` package/resource hashes and distribution metadata to the wheel's `RECORD` and installed `.dist-info/RECORD`. Resolve the console scripts to the matching interpreters. Invoke from outside `$E/source` and the original checkout; `python -I` must resolve `lean_weave` into the verified site-packages directory. Reject editable metadata or an injected source mapping. No `mcp`/`mcp_types` package may be present in core; `FeatureService` and `lean_weave` imports and both CLI help paths must not load the SDK even in the extra environment. A version string, benchmark installation label, or preexisting environment without byte binding does not count as installed evidence.
2. With `$CORE` and `$MCP` pointing to the respective `bin` directories, execute the installed smokes below. From the pinned MCP test and checked-in Air example reuse only the public SDK shape `Client(StdioServerParameters(...))`, `list_tools()` and `call_tool()`. In `$E/mcp-smoke/repo`, initialize an isolated toy Git checkout with one fixture commit; use that checkout only. The launch is the installed `wl mcp serve --workspace <toy-root>` with default read-only grants. Require the four tool names `status`, `result`, `diff`, `approval_status`; on `status` with `{"feature_id":"abc123"}`, require error code `not_found`. No route, workflow, journal or worktree should be created. Save a sanitized result instead of SDK debug output. This shows installed SDK wire compatibility on the pinned tuple, not real Air operation.
3. On the frozen candidate, run V3 parity/security selectors below. Capture only `LW_V307_OFFLINE` JSONL rows from the parity process; preserve the command's own status (no success masked by a pipe). Confirm each of the six profiles is uniquely observed and passes. Check matching fixture HEAD, allowed paths and final outcomes; absolute paths, feature IDs, review tokens and transcripts are not report fields.
4. In review-mode cases require a pending plan before any patch, independent trusted approval through the tested CLI/PTY, denial/stale/replay safeguards, identical authorized edit/oracle outcomes, and zero provider sends or state changes from foreign/read-only/terminal projections and keyed replay. Require unchanged origin HEAD/index/status/tracked bytes and unchanged sibling where applicable. Reconcile native recovery and budget denial using V4 recovery and isolation tests. Label optional actual host tuples independently: V3's OpenCode 2.4.6 pass is historical; actual Air is unverified. Do not run a user-configured client as part of this phase.

### Required Interfaces and Contracts

- `FeatureService` accepts host scope and strict DTOs; MCP error/projection limits remain fixed by service and adapter tests. The approval path is a trusted local decision, distinct from MCP or a host transport permission.
- Required: installed core and candidate V3 CLI/service parity, plus SDK/installed MCP evidence for a GO on the optional local MCP path. Absence of installed MCP evidence gives that path no GO; the full source suite still requires its offline MCP assertions. A required authority/isolation failure blocks the affected path regardless of throughput.

### Requirement Evidence

- ADR-004, ADR-005 §§2, 6–8; `docs/integration-api.md` authority and recovery; V3-02/03/04/05/06/07. The actual Air configuration example is included in the source wired test, with no claim about Air itself.

### Error Handling and Logging

Record safe counts, observed outcomes, import class (installed/source), protocol tuple and process status. Mark installation approval/prerequisite gaps `BLOCKED`; mark a wrong import origin, approval breach, foreign visibility or duplicate execution `FAIL`. Keep PTY input, operator secrets, raw routing/checkpoint data and prompts out of receipts.

### Tests

Run from a neutral scratch cwd for installed smokes and from `$E/source` for source tests:

```sh
timeout 30 "$CORE/wl" --help
timeout 30 "$CORE/lean-weave" --help
timeout 180 "$CORE/wl" benchmark run --suite workflow --variant v1 \
  --case multi_file_feature --repeats 1 --output "$E/installed-core.json"
timeout 30 "$MCP/wl" --help
timeout 30 "$MCP/lean-weave" --help
```

Run the installed discovery/status scenario in Step 2 with `$MCP/python -I` and a 30-second outer timeout; assert the named version and tool/error contract, using the phase's isolated environment. Run the following offline source selectors:

```sh
timeout 300 "$PY_EXTRA" -m pytest -p no:cacheprovider -q -ra -m 'not network' \
  --basetemp="$E/v3-parity-tmp" --junitxml="$E/v3-parity.xml" \
  tests/integration tests/adapters/mcp tests/cli/test_feature_recovery_e2e.py \
  tests/cli/test_feature_isolation_e2e.py \
  tests/worktree tests/test_cli_mcp.py tests/test_dependency_policy.py
timeout 180 "$PY_EXTRA" -m pytest -p no:cacheprovider -q -s -m 'not network' \
  --basetemp="$E/v3-receipt-tmp" \
  tests/adapters/mcp/test_parity.py::test_cli_matches_mcp_review_workflow
```

Apply Phase 1's expected skip rules. Require the installed core case to have `correct=true`, `oracle_ok=true`, `verification_status="pass"` and `evidence.workspace_changes` equal to `src/app.py` and `src/config.py`. Missing paths or unavailable effect evidence cannot pass. Use the source isolation tests for claims about origin and sibling effects; the installed row alone only describes its own managed worktree.

### Acceptance Criteria

Bound the wheel imports and actual smokes to the candidate, observe all required parity profiles with zero unauthorized effects and no cross-worktree side effects, and give each optional integration its own status.

### Verification

Compare installed metadata and wheel pins against Task 1, verify parity counts and candidate labels, and confirm before/after workspace invariants. Check that Air example success is labeled `SDK`, and OpenCode host evidence names its actual historical version and SHA.

## Phase Risks and Mitigations

- A working source import can conceal missing wheel fixtures or adapter dependencies. Require isolated installed entry points, an actual core fixture, and separate extra discovery before awarding installed evidence.
- Rollback: stop only the private client/server and select the core environment; do not touch the candidate's source, user settings, or stored feature state.
- Estimated provider overhead: **0 live sends, 0 billed tokens, $0**. Scripted usage and MCP bytes are observables, not provider spend.

## Phase Completion Checklist

- Keep separate installed-core, installed-MCP, source parity, and historical real-host rows.
- Update Task 2 only for completion of required checks, retaining any optional blocked or unverified rows.
