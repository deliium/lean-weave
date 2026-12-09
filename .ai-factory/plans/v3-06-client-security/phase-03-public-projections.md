# Phase 3: Bounded public metadata and credential redaction

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: none

## Objective

Keep response and log surfaces bounded and unambiguous when the service projects untrusted filenames, plan metadata, or review material.

## Current-Code Evidence

| Path | Symbols / sections | Why it matters |
|---|---|---|
| `src/lean_weave/integration/service.py` | `result`, `diff`, `_public_text`, `_challenge_from_envelope` | Diff can receive names decoded with surrogate escapes; UTF-8 bounds must fail closed per path, not abort a whole call. Result task IDs check shape but do not test known credential values. |
| `src/lean_weave/integration/contracts.py` | `ReviewDecisionRequest.token`, `ReviewChallenge.token` | Only the challenge token currently uses `repr=False`. |
| `src/lean_weave/context/policy.py`, `src/lean_weave/logging_setup.py` | `contains_secret`, `SecretRedactionFilter`, `redact_console_message` | `redact_console_message` consults installed handlers, so its result is not a stable service policy. Reuse the environment-value logic separately. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `src/lean_weave/integration/service.py` | Modify | Reject invalid or sensitive public fields at existing admission/projection boundaries, keeping metadata-only outputs and current caps. |
| `src/lean_weave/integration/contracts.py` | Modify | Hide the decision token in representation and keep strict validation errors safe. |
| `src/lean_weave/logging_setup.py` | Modify | Share the existing nonempty environment-value lookup without depending on handler configuration. |
| `tests/integration/test_inspection.py`, `tests/integration/test_control.py`, `tests/integration/test_contracts.py`, `tests/integration/test_start.py` | Modify | Add encoding, output, credential and token regressions. |

## Task 4: Withhold unsafe public metadata

### Intent

Avoid returning a live credential or ambiguous path in a public DTO or a token in an ordinary object representation. Preserve safe metadata and existing inspection behavior.

### Implementation Steps

1. In `FeatureService.diff`, normalize with the existing `normalize_tool_path` and admit only the same canonical spelling after removing Git's single directory suffix. Move UTF-8 validation inside the existing per-entry refusal path. Reject C1 controls and explicit bidi formatting characters (U+061C, U+200E–U+200F, U+202A–U+202E, U+2066–U+2069); keep ordinary Unicode and do not substitute a displayed path for an actual filename. Apply existing hard-deny, config-basename and aggregate bounds. Withhold invalid rows without exposing a withheld count. Source and symlink target bodies remain outside the metadata API.
2. Extract the existing nonempty environment-value lookup from `SecretRedactionFilter.redact` into a shared function that takes an explicit sequence of variable names. `FeatureService` takes a keyword-only, trusted-host `secret_env_names: tuple[str, ...] = ()` and always includes `DEEPSEEK_API_KEY`; names are never request/DTO fields and values are read at use, not stored. Combine `contains_secret` with literal containment of those configured nonempty values. Do not consult log handlers, scan arbitrary environment variables, or read operator config on an inspection. Operators embedding the service can pass their own configured names; standard local MCP covers the default variable and high-confidence patterns, without claiming detection of all custom environment literals.
3. In `start`, keep mode authorization, semantic-digest comparison and matched replay ahead of credential admission. Apply the sensitive-description check only before a new dispatch/admission (`invalid_request`); exact replay and same-key conflict do not reopen config or revalidate historical descriptions against a new secret value. In `result`, omit sensitive task IDs using the existing omission/truncation behavior. Apply the predicate to projected diff paths and review goal/title/description, IDs, dependencies and file paths; an unpresentable challenge and a direct decision against it both refuse as `review_unavailable`. Never pass actual review tokens into this predicate or logging.
4. Mark `ReviewDecisionRequest.token` `repr=False`, matching the challenge token, with unchanged authorized serialization and validation. Retain `_Contract.hide_input_in_errors` and `require_exact`'s fixed public errors; do not log raw structured Pydantic errors, which are not public service responses.

### Required Interfaces and Contracts

- Exact existing result/diff pagination, byte caps, fixed errors and API version. `filtered` means observed changes with no publicly admissible entries; mixed changes keep `changes` and only expose admitted entries. `truncated` denotes the existing limit/byte behavior; no hidden diff count.
- Detection is bounded to recognized patterns and configured secrets, with typed sensitive-field handling for approval tokens. Returned ordinary metadata remains untrusted client data.

### Requirement Evidence

Original Request requirements 1, 3–5; RULES secret and stage-isolation rules; ADR-004; ADR-005 §§6–7; `docs/integration-api.md` inspection and review contracts.

### Error Handling and Logging

No per-entry log or raw validation payload. DEBUG may record the operation and fixed denial category, not withheld filenames, counts, input or tokens. Reuse the current formatter/filter for application stderr.

### Tests

- In `test_inspection.py`, use the existing disposable Git and `GitStatusResult` fixtures to cover ordinary Unicode, unrepresentable text, display controls, and disallowed normalization, alone and mixed with safe entries. Require metadata-only output and unchanged byte/limit behavior. Use disposable credentials in `test_inspection.py`, `test_control.py` and `test_start.py` for the default and host-selected names with and without logging setup; assert omission or fixed refusal without leakage. Assert a newly detected description is denied for new admission but a matched existing key still returns its safe snapshot after the environment value changes, with zero extra provider calls. Assert a direct decision cannot bypass unsafe challenge presentation.
- In `test_contracts.py`, assert decision token does not appear in `repr`, remains available for the authorized decision, and invalid client input still maps to fixed `invalid_request`. Keep `tests/test_logging_setup.py` redaction tests.

### Acceptance Criteria

Zero canary bytes in public serialization/error/log outputs except intended authorized review-token serialization. Invalid filename metadata cannot fail the whole response or masquerade as a different path; normal Unicode remains readable and the existing limits still hold.

### Verification

`env -u DEEPSEEK_API_KEY uv run --offline --locked pytest -q tests/integration tests/test_logging_setup.py`

## Phase Risks and Mitigations

- Rejecting a legitimate near-match credential is preferable to disclosing a detected value. Keep the predicate specific to existing application redaction and credential rules.
- Rollback: revert projection/formatting changes with their tests; no state migration or sensitive-data rewrite.

## Phase Completion Checklist

- Task 4 acceptance and verification pass; update only Task 4 in `index.md`.
