# Phase 4: Client acceptance and operator contract

Plan: [index.md](index.md)  
Tasks: 5  
Depends on: Tasks 1–4

## Objective

Show that the existing Python, terminal and local MCP entry points apply the same authority rules and explain which outcomes an operator can safely act on.

## Current-Code Evidence

| Path | Symbols / sections | Why it matters |
|---|---|---|
| `src/lean_weave/adapters/mcp/tools.py` | `ToolRegistry.dispatch`, `error_result` | Stable errors and bounded transport responses; no new protocol logic needed. |
| `tests/adapters/mcp/test_stdio.py` | Busy/cancel, protocol cancellation, EOF, broken output and hard-kill reconnect cases | Already exercises disconnect behavior through real descriptors and child processes. |
| `tests/adapters/mcp/test_parity.py` | `test_mcp_matches_direct_service_per_context_mode`, `test_mcp_matches_direct_verify_then_repair`, `test_mcp_and_direct_interrupted_plan_are_partial` | Existing packaged-source and full workflow evidence; reuse the real checkpoint and journal. |
| `docs/examples/opencode.jsonc`, `docs/examples/jetbrains-air-mcp.json` | Checked-in launch examples | Representative client config, safe defaults, explicit launch options. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `docs/integration-api.md` | Modify | Publish a concise linked threat/authority table from the index, with the implemented refusal and cancellation semantics. |
| `docs/mcp.md` | Modify | Explain local process ownership, trusted launch configuration, uncertain response/delivery and the exact-key recovery path. |
| `docs/opencode.md`, `docs/air-in-pycharm.md` | Modify | Link the shared matrix and clarify the difference between a client tool confirmation and a terminal plan decision. Retain each client's existing verification disposition. |
| `tests/adapters/mcp/test_tools.py` | Modify | Verify that the existing adapter maps the changed service refusal cases to fixed public errors without echoing an exception, credential, or review material. |
| `tests/adapters/mcp/test_parity.py` | Modify | Report sanitized paired fixture metrics from the existing journal and same-send coverage assertions; retain semantic-oracle and provenance checks. |

## Task 5: Verify client parity and document authority

### Intent

Keep one authorization contract for local clients, including clients attached to the same checkout, with verifiable distinctions between tool dispatch, plan approval, and durable feature state.

### Implementation Steps

1. In `test_tools.py`, extend the existing registry/service error tests with the error codes returned by Tasks 1–4. Assert `isError`, fixed message and `busy`-only retryability. Separately assert that a successful status projection with `cancel_requested=true` stays a business outcome rather than an `isError` envelope.
2. Extend the existing `_journal_evidence` and parity assertions in `test_parity.py`. For each checked-in `multi_file_feature` and `verify_then_repair` pair, record case/mode, source revision, oracle outcomes, exact required spans delivered/required, send counts by stage, and whole-workflow prompt/completion totals with present/expected attempt counts. Keep request estimates, reasoning subtotals and budget charge separate. Assert paired field presence, do not turn missing counters into zero, and label the interrupted run partial; compare it separately from complete workflows. Count a span only when the same send contains the path and matching source bytes for the active task. Keep the mismatched-source negative control. Record sanitized numeric evidence in the implementation verification log; do not write a second ledger. Client host overhead remains a separate dimension.
3. At the documentation checkpoint, record who grants each verb, what it can mutate, how approval is obtained, which failures require inspection, and how to recover from a missing response. Apply the shared contract by reference to OpenCode and Air; inspect the shipped launch examples through the existing tests. State that a client disconnect or protocol cancellation does not itself record feature cancellation or completion. Distinguish a request recorded, a completed cancel, and an uncertain effect needing inspection.

### Required Interfaces and Contracts

- The V3 public API version, wire response structure, grants and checked-in launch defaults remain unchanged. Explicit host grants apply across a checkout; no client name, process name, transport request ID, or shared idempotency key is a user identity.
- Reconnect with status or an exact same-key retry when admission is uncertain. No automatic reissue of a distinct start or unconditional retry of an uncertain mutation.
- Keep the OpenCode client evidence scoped to its tested tuple. Air live use remains **NOT VERIFIED** unless separately observed; direct SDK execution of the tracked Air example establishes only offline protocol compatibility.

### Requirement Evidence

Original Request requirements 1, 3–5 and verification; ADR-005 §§5–8; `docs/integration-api.md` Review and Resume and cancel; v3-03/04/05 client verification logs; `docs/v2-release-evidence.md` evidence boundary.

### Error Handling and Logging

Use existing fixed error envelopes and bounded stderr; no new runtime logging. Verify that docs and captured test summaries contain sanitized outcome categories and numeric evidence only. Preserve distinction between a failed invocation, a nonterminal business snapshot and an unavailable transport.

### Tests

- In a clean environment with the extra, run `env -u DEEPSEEK_API_KEY uv run --offline --locked --extra mcp pytest -q -m 'not network' tests/integration tests/adapters/mcp tests/test_cli_mcp.py tests/test_dependency_policy.py tests/test_logging_setup.py`. Confirm MCP protocol, review and parity cases execute without SDK-missing skips. The missing-extra case is expected to skip in this environment only.
- Create a separate empty temp project environment with `export UV_PROJECT_ENVIRONMENT="$(mktemp -d)"`. With no extras, run `uv run --offline --locked python -c 'from importlib.util import find_spec; assert find_spec("mcp") is None'` and `env -u DEEPSEEK_API_KEY uv run --offline --locked pytest -q tests/test_cli_mcp.py::test_missing_extra_has_a_fixed_hint tests/test_dependency_policy.py`. Require the missing-extra test to run and pass. Keep the temp environment outside the checkout and unset `UV_PROJECT_ENVIRONMENT` before returning to the SDK lane.
- Run `env -u DEEPSEEK_API_KEY uv run --offline --locked --extra mcp pytest -q -m 'not network'` as the offline regression gate. Record optional real-client skips as unverified; missing required core or MCP cases or any failure blocks the phase.

### Acceptance Criteria

- No changes to tool discovery, response bounds, or the packaged examples' read-only defaults. Existing stdio tests confirm no feature cancellation marker from disconnect alone.
- Equal direct/MCP checkpoint and journal treatment on matched complete paths and on the interrupted fixture; no increase in replay count. Existing exact-span checks retain V1 `1/2` and V2 `2/2` on `multi_file_feature`, and V1 `0/1` on `verify_then_repair`; do not turn these fixture results into generalized coverage promises.
- Record paired whole-workflow token/call figures available from the parity fixtures through all stages when a relevant path changes; label synthetic counts and request estimates separately. Any claimed token savings require comparable measured runs; no provider-live or formal release disposition is inferred here.

### Verification

Both SDK lanes and the offline regression gate pass their required tests. Review of docs and sample launch configurations finds no added grant, duplicate safety rule, or stronger evidence claim than the tests support.

## Phase Risks and Mitigations

- A passing SDK fixture can be mistaken for Air live certification; retain the explicit evidence boundary in the docs.
- Synthetic provider-shaped counts can be mistaken for measured spend; retain provenance on every comparison.
- Rollback: revert docs and test edits as one checkpoint; no state migration or cleanup.

## Phase Completion Checklist

- Task 5 acceptance and verification pass; update only the Task 5 checkbox in `index.md`.
