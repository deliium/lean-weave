# Phase 02: FeatureService tool contracts

Plan: [index.md](index.md)  
Tasks: 3  
Depends on: Phase 1 / Tasks 1–2

## Objective

Define the smallest bounded tool surface as an independently testable translation layer, with authority derived solely from the host.

## Current-Code Evidence

| Path | Evidence |
|---|---|
| `src/lean_weave/integration/contracts.py` | `StartRequest`, `FeatureRequest`, `ResultRequest`, `DiffRequest`, result DTOs, `API_VERSION`, `compact_json_bytes` and stable `ServiceError` codes already exist. Feature IDs are normalized by the service; limits are 1–32 items and 4,096 UTF-8 bytes for a start description. |
| `src/lean_weave/integration/service.py::FeatureService` | Public operations already authorize calls, revalidate workspace identity, bind keyed admission, and cap result/diff at 64 KiB. `_request` owns strict DTO/version validation. `_status_from_envelope` can preserve `review_pending` even with a cancellation marker; `review_challenge` then refuses. The challenge requires `approve` and contains a token even when omitted from `repr`. |
| `tests/integration/test_scope.py`, `test_inspection.py`, `test_start.py`, `test_control.py` | Reuse managed Git fixtures, scope/refusal assertions, bounded projections, keyed starts and review tests. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `src/lean_weave/adapters/__init__.py`, `src/lean_weave/adapters/mcp/__init__.py` | Create | Inert package initializers; no SDK or provider imports on package import. |
| `src/lean_weave/adapters/mcp/tools.py` | Create | SDK-light tool registry (plain descriptors and dispatch), strict request translation, safe error/result projections; unit-test without MCP. |
| `tests/adapters/mcp/test_tools.py` | Create | Recording service and real service fixture coverage before the stdio wiring. |

## Task 3: Bind the minimal public tools

### Implementation Steps

1. Define an immutable per-launch table, intersecting explicit host grants with `FeatureService.capabilities()` once at launch. No arbitrary callable lookup on service or core imports. `tools/list` uses this table; undiscovered tools cannot be called. Keep one page in stable order; no paging state. Reject a supplied cursor with fixed invalid-params. `server/discover` advertises only the SDK's tools capability; no separate capability tool.
2. Expose the following input fields and delegates. Derive discovery schemas from the public request models, narrowing `StartRequest.mode` to literal `review` and keeping bounds and `additionalProperties: false`. Use DTO schemas as success output schemas; define the small approval projection schema locally. Treat JSON Schema as discovery metadata, not as a second validator that coerces input or masks stable service errors. Pass registered-tool argument mappings unchanged to the one service method after the adapter-only checks below. The service decides omission vs explicit null, integer vs boolean/float/string, `unsupported_version`, limits, ID validity and unknown fields. In particular, do not insert a version for an explicitly supplied null or construct a DTO in the adapter before the service can report an unsupported version.

| Tool | Host grant | Input besides `api_version` | One public call / success body |
|---|---|---|---|
| `start` | `start_review` | `description`, `idempotency_key`, `mode` literal `review` | `start` → `StartResult`. New admission, matched replay and conflicts follow the service. |
| `status` | `read` | `feature_id` | `status` → `FeatureStatus`. |
| `result` | `read` | `feature_id`, optional `limit` | `result` → `FeatureResult`. |
| `diff` | `read` | `feature_id`, optional `limit` | `diff` → `FeatureDiff` (relative path metadata only). |
| `resume` | `resume` | `feature_id` | `resume` → `FeatureStatus`. The grant permits continued execution under existing authority; pending human review does not dispatch. |
| `cancel` | `cancel` | `feature_id` | `cancel` → `FeatureStatus`. Marker intent is distinct from terminal cancellation. |
| `approval_status` | `read` | `feature_id` | `status` → `{api_version, feature_id, status, reason, next_action, cancel_requested, archived}`. This is a snapshot, not an indication that approval is currently available. A cancellation marker or archive can coexist with a stored review reason. The trusted review command revalidates independently. No secret, challenge, draft plan, or approval material. |

3. At the adapter boundary, reject an unknown/ungranted tool, a non-object argument envelope, or an argument object whose compact ASCII JSON exceeds 32 KiB. Omitted arguments map to an empty object and fail the service's required-field checks. Refuse explicit `mode="auto"` with `forbidden` before dispatch, even if the injected test service has an auto grant. Refuse MCP input continuations (`inputResponses`, `requestState`) at the transport boundary, regardless of the tool. All other fields within registered-tool arguments, including attempted root, scope, approval or token fields, are validated by the service; these fields never construct host authority. Do not normalize IDs, compute route IDs, mutate grants, or retry service calls in the adapter.
4. Serialize the allowlisted successful DTO/projection using compact JSON, maximum 65,536 bytes before the MCP envelope. Retain service truncation and availability semantics. An unexpected projection/serialization/size failure returns fixed `operation_failed` without partial data; do not create a new pagination or truncation algorithm. MCP success uses typed `structuredContent` and an empty `content` list; error uses `isError=true`, fixed structured fields `code`, `message`, `retryable`, optional service-authored normalized `feature_id`, and one fixed safe text item. `busy` is the only retryable code; reject unknown tool names with fixed `forbidden`, malformed inputs with `invalid_request`. Business status such as `failed`, `review_pending`, `budget_exhausted` and `cancelled` remains a successful tool response. Never forward raw JSON-RPC validation details or exceptions.

### Requirement Evidence and Logging

Original Request required work 3–5; ADR-005 §§2, 6–8; V3-02 public `docs/integration-api.md` §§Scope, Review, Stable errors. Use only fixed tool/outcome labels, byte/item counts and duration in stderr logs. Unrecognized names, feature IDs, args, responses, exception text, paths, tool text and SDK dumps must not be logged.

### Tests, Verification and Acceptance

```sh
lane=$(mktemp -d /tmp/opencode/lean-weave-v303-tools.XXXXXX)
env -u DEEPSEEK_API_KEY UV_PROJECT_ENVIRONMENT="$lane/core" \
  uv run --offline --locked --exact --python 3.12 pytest -q \
  tests/adapters/mcp/test_tools.py tests/integration/test_scope.py \
  tests/integration/test_start.py tests/integration/test_inspection.py tests/integration/test_control.py
```

- Recording service: exactly one expected call with original field values for each valid tool. Absent grant, unknown/review-decision name, explicit auto mode, invalid envelope and oversize data cannot reach the service. For other invalid fields, assert pass-through to the service, then use the real service test to prove validation prevents any workflow operation.
- Real service: valid own checkout vs foreign/sibling/invalid identity; unknown integer API version gives `unsupported_version`; boolean, float, string and explicit null versions, bad limits, invalid ID and attempted authority fields give `invalid_request` with no route, changes or sends. Test UTF-8 and byte boundaries, keyed duplicate vs conflicting payload, bounded result/diff, and business status vs service error. Cover pending resume with zero new sends, `review_pending` with an active cancellation marker, and archived/read-only states. Token/secret/source/absolute-path canaries are absent from structured output and logs. A deliberately oversize fake projection produces a fixed failure. No new provider, approval grant, direct Git call or durable state logic appears in the tool layer.

## Phase Risks and Rollback

Schema drift could expose authority or data if DTOs are blindly mirrored. Test narrowed schemas and allowlisted output fields, and keep review-challenge absent from the MCP process. Roll back by removing this adapter-only registry/tests; no stored state or routing changes.

## Phase Completion Checklist

Every advertised tool matches a granted public operation, all offline tests pass, and Task 3 is marked only in [index.md](index.md).
