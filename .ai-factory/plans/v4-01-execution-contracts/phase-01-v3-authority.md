# Phase 1: Establish the V3 authority baseline

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: none (prerequisites: V3 Python API, MCP, approval and security coverage)

## Objective

Make the audited source revision, current public behavior, and the division of authority reproducible before evaluating an execution seam.

## Current-Code Evidence

| Path | Symbols / behavior |
|---|---|
| `src/lean_weave/integration/contracts.py`, `integration/service.py` (same package root) | Strict frozen v1 DTOs; `WorkspaceScope`, `FeatureService`, `candidate_feature_id`, `request_digest`; checked root/config identity and scoped operations. |
| `src/lean_weave/workflow/session.py`, `workflow/results.py`, `workflow/lifecycle.py` | `FeatureSession` is shared by service and CLI, binds worktree/config/approval and runs or resumes the Python workflow. `project_result` derives `WorkflowResult` from workflow state/control. Review binds the canonical plan and authority to a single-use decision. |
| `src/lean_weave/contracts/state_store.py`, `schemas/models.py`, `workflow/state.py` | `StateStore` protocol and `FeatureState`; `JsonCheckpointStore` owns contained, atomic version-checked state with a private `ControlRecord`, leases and pending effects. |
| `src/lean_weave/worktree/manager.py`, `worktree/registry.py` | `WorktreeManager.create_keyed`, `lease_scoped`, `publish_cancel_scoped`; v1 legacy and v2 keyed routing under Git common dir; manager owns pinned worktree/provision/archive identity. Routing stores no plan or usage ledger. |
| `src/lean_weave/workflow/budget.py`, `providers/deepseek.py`, `metrics/jsonl.py`, `metrics/models.py` | `WorkflowBudget` reserves scope/calls before dispatch; `DeepSeekProvider.complete` reserves each transport attempt through the attempt journal and settles verified usage or conservative charges; missing counters remain missing. These are existing enforcement layers, not an external-agent spend account. |
| `src/lean_weave/cli/commands/feature.py`, `cli/commands/mcp.py`, `adapters/mcp/{tools,stdio,approval}.py` | CLI calls `FeatureSession` directly; MCP delegates to `FeatureService` and applies local wire/grant restrictions. `run_approval` requires a fresh foreground-terminal decision, outside MCP. |
| `src/lean_weave/app.py`, `config/models.py`, `workflow/context_lifecycle.py`, `context/packer.py` | `create_orchestrator` composes existing provider, tool and verification seams. `ContextConfig.workflow_mode` defaults to V1; V2 reuses bounded index/map/retrieval/packing/cache and dependency/anchor checks, not a new execution authority. |

Paths abbreviated after the first path in a row remain under `src/lean_weave/`.

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `docs/v4-execution-contracts.md` | Create during separately authorized execution | Record revision, evidence provenance and authority/compatibility baseline. |
| `tests/integration/`, `tests/adapters/mcp/`, `tests/test_dependency_policy.py` | Read and run | Reuse existing contract, security and parity checks. |

## Task 1: Verify the existing authority and compatibility baseline

### Intent

Separate verified feature-level functionality from any proposed task-level interoperability. A roadmap or checked plan alone cannot pass this gate.

### Implementation Steps

1. Record `git rev-parse HEAD`, `git status --porcelain=v1`, and the Python, Git, pytest and optional MCP SDK versions. At plan creation the audited revision was `cfc59015c818e20f4776a5ad39e101f09769eaa8`; `git diff --stat bcdb0f6..cfc5901` showed only docs and plan artifacts. For each lane record the exact arguments, exit status, pass/fail/skip totals and reasons, and whether executable sources, tests, fixture manifests, configuration defaults or lockfiles differ from the recorded revision. Planned documentation edits do not invalidate source parity. If executable inputs drift, re-audit affected rows and rerun before comparing; do not attribute a dirty executable tree to HEAD alone.
2. Use `.ai-factory/adr/ADR-001-component-boundaries.md` through ADR-005, `.ai-factory/RULES.md`, completed `.ai-factory/plans/v3-02-integration-api/` through `v3-07-e2e-validation/`, `docs/integration-api.md`, and `docs/v3-readiness.md` to bind each claim to current symbols and tests. Preserve the deferred `.ai-factory/plans/v3-01-langgraph-orchestrator/index.md`.
3. Record the current call paths: `wl feature* → FeatureSession → WorkflowOrchestrator` and `wl mcp serve → ToolRegistry → FeatureService → FeatureSession → WorkflowOrchestrator`; approval helper separately invokes the service review methods. Describe the differences between CLI `FeatureView`/`WorkflowResult`, `FeatureResult` and MCP envelopes; compare semantics, not exact presentation. Public `FeatureResult.usage` is checkpoint-derived; detailed attempt evidence is via the existing journal and `wl stats`.

### Required Interfaces and Contracts

- Python service `start(StartRequest) → StartResult`, `status`, `result`, `diff`, `review_challenge`, `decide_review`, `resume`, `cancel`, and `capabilities` remain unchanged. Omitted `api_version` defaults to 1; unsupported integer versions and invalid input are distinct; extras are rejected. `WorktreeManager` owns keyed admission; same key plus same normalized mode/description returns the original route, changed request conflicts. Unknown post-admission outcome is reconciled by the same key. The local CLI does not acquire the Python service's keyed-start contract.
- Read grants expose status/result/diff and redacted `approval_status`; permitted mutations are review-only start, resume and cooperative cancel. No approval-tool exposure or raw patch/body result. CLI automatic mode and trusted Python `start_auto` are separate existing operator policy.
- `cancel_requested` is intent; `cancelled` is terminal. `FeatureService.cancel` may settle an idle feature or record intent for an active run. A protocol cancel notification or client EOF is not the service `cancel` operation and does not publish its durable marker. A client wait deadline may expire while the original call and lease remain active. V3 reports `deadline="operation_limits"`; provider/Git/check limits and driver bounds are not an aggregate caller-supplied deadline. After a lost outcome inspect by feature ID, or recover admission with the same keyed start when the ID is unknown; never start with a fresh key to recover the original call.

### Requirement Evidence

ADR-002/005 and `RULES.md` settle the layering constraint; `docs/v3-readiness.md` reports the executed V3 surfaces as passing while full V3 readiness is `UNKNOWN` because live Air was unverified. Air and production-provider qualification are not prerequisites for the scoped offline V4 audit.

### Error Handling and Logging

Record `PASS`, `FAIL`, or `UNVERIFIED` by lane. A timeout, failed assertion or collection error is `FAIL`; a missing SDK or required test skipped because a documented prerequisite is absent is `UNVERIFIED`. Disposition optional host cases separately; neither a zero exit with missing coverage nor a historical receipt can replace the required current V3 lane. An unverified or failed required V3 lane blocks audit completion. Record revision, lane and sanitized outcome at INFO; DEBUG may record versions, counts and safe error codes only. Omit prompts, tokens, paths from requests, raw diagnostics and credentials.

### Tests and Verification

From the repository root, use the already installed environment in an isolated network namespace with a private HOME/TMPDIR and read-only checkout. Use the private-root bind and cache-ownership rules in [Phase 3](phase-03-contracts-and-decision.md#offline-test-environment-and-verification). Clear inherited environment, set `PYTHONDONTWRITEBYTECODE=1`, and use the explicit test lists below. `-o addopts=` keeps pytest's summary visible and `-rs` records skip reasons:

```sh
timeout 180 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs tests/integration tests/workflow/test_state.py tests/workflow/test_budget.py tests/worktree/test_manager.py tests/metrics/test_jsonl.py
timeout 180 .venv/bin/python -m pytest -o addopts= -p no:cacheprovider -q -rs tests/adapters/mcp/test_tools.py tests/adapters/mcp/test_approval.py tests/adapters/mcp/test_stdio.py tests/test_dependency_policy.py
```

Verify unsupported/invalid version handling, default-deny foreign scope, keyed contention/conflict/uncertainty, stale/consumed/declined approval, redaction, cancellation vs lease/disconnect, mixed routing readers, and conservative accounting. Select the same installed SDK used by the historical evidence (`mcp==2.3.0`); record drift, never install it automatically.

For transport controls, tie the four outcomes to `tests/adapters/mcp/test_stdio.py`: `test_protocol_cancellation_leaves_no_marker`, `test_client_wait_expiry_keeps_the_original_call_alive`, `test_input_eof_while_active_exits_cleanly_without_cancel`, and `test_busy_status_cancel_matrix_and_same_key_replay`. Use the existing keyed reconnect test for a server/process loss; the checkpoint and journal, not client receipt of a response, decide whether another attempt is safe.

### Acceptance Criteria

Every authority has one owner and a source/test anchor. All required offline lanes must pass or be recorded as a blocker. Neither public schema nor existing state is changed.

## Phase Risks and Mitigations

- CLI display and public DTOs intentionally differ. Compare stable business outcomes, writes, approvals and sends, not string equality.
- **Rollback:** remove only the new documentation authored during execution if the baseline is rejected; no state, configuration, dependency or schema migration.
- **Overhead:** zero paid calls, added provider context or runtime messages. Local evidence uses existing offline fixtures.

## Phase Completion Checklist

- Record the audited revision, anchor evidence and test disposition.
- Update Task 1's checkbox only in `index.md` once verified.
