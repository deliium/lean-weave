# Phase 1: Contracts and workspace scope

Plan: [index.md](index.md)  
Tasks: 1–2  
Depends on: none

## Objective

Define the versioned Python boundary and make it possible to inspect one authorized feature through the existing session without provider construction, repository status scans, or state creation.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/workflow/session.py` | `FeatureSession`, `FeatureView`, `_read_only_view`, `_view_from_state` | Existing application composition; public projection cannot serialize `FeatureView` wholesale. |
| `src/lean_weave/worktree/{manager,registry,git}.py` | `WorktreeManager.__init__/lookup/lease/request_cancel`, `read_routing`, `preflight_repository` | Manager initializes layout eagerly; routes are keyed by Git common dir, which sibling checkouts share. |
| `src/lean_weave/workflow/{state,results}.py` | `normalize_feature_id`, `JsonCheckpointStore`, `project_result` | Reuse safe ID rules and checkpoint/workflow projection. |
| `tests/worktree/test_manager.py`, `tests/workflow/test_session.py` | Real Git and session tests | Regression anchors for legacy manager/session defaults. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `src/lean_weave/integration/contracts.py` | create | Strict v1 DTOs and safe public error. |
| `src/lean_weave/integration/__init__.py` | create | Curated re-exports, extended in later phases. |
| `src/lean_weave/integration/service.py` | create | Host-bound service, capability discovery and status. |
| `src/lean_weave/worktree/manager.py` | modify | Opt-in scoped routing, lazy layout and live identity reuse. |
| `src/lean_weave/worktree/registry.py` | modify | Bound scoped routing and cancel-marker reads; distinguish absence from failed admission. |
| `src/lean_weave/workflow/state.py` | modify | Scoped no-follow checkpoint admission for live and archived state, without schema changes. |
| `src/lean_weave/workflow/session.py` | modify | Pass scoped options to managers; add cheap snapshot path without changing existing default views. |
| `tests/integration/test_contracts.py`, `tests/integration/test_scope.py` | create | Boundary and real-workspace tests. |

## Task 1: Define versioned Python contracts

### Intent

Separate the public integration contract version from package, route, checkpoint, and workflow schema versions.

### Implementation Steps

1. Create Pydantic v2 models with `extra="forbid"`, strict validation, `frozen=True` and `hide_input_in_errors=True`. Each service method accepts its exact request DTO class or a Python mapping of that method's shape; reject sibling DTOs and subclasses rather than recasting them. Revalidate exact DTOs at entry, including instances made with `model_construct` or `model_copy(update=...)`. Before Pydantic literal validation, test a supplied `api_version` with `type(value) is int`: booleans, floats and strings are `invalid_request`; an integer other than 1 is `unsupported_version`. An omitted version defaults to 1. Map validation failures to a fixed `ServiceError`, without chaining validation payloads. Document validating at the service boundary for untrusted input.
2. Export `StartRequest`, `FeatureRequest`, `ResultRequest`, `DiffRequest`, `ReviewRequest`, `ReviewDecisionRequest`, `FeatureStatus`, `FeatureResult`, `FeatureDiff`, `ReviewChallenge`, `StartResult`, `Capabilities`, `ServiceError`, and `API_VERSION = 1` from `lean_weave.integration`. Use nested DTOs internal to `contracts.py`, with primitive JSON values only.
3. Freeze the schemas below. Each outer request and response has `api_version: Literal[1] = 1`. Clients ignore additive response fields and use capabilities for optional operations; unknown request fields and versions are rejected. DTO `.model_dump(mode="json")` is the transport-neutral representation. A cap in later phases is measured using compact `json.dumps(..., ensure_ascii=True, separators=(",", ":")).encode("ascii")`; transport-specific framing is outside the cap.

### Required Interfaces and Contracts

| Contract | Fields beyond `api_version` |
|---|---|
| `StartRequest` | `description` (trimmed, nonblank, ≤4,096 UTF-8 bytes, no NUL or invalid Unicode), `mode` (`auto` or `review`, required), `idempotency_key` (required, 16–128 ASCII `[A-Za-z0-9_-]`, caller generates high entropy). |
| `FeatureRequest` | `feature_id` (existing `normalize_feature_id` contract). Used by status, resume and cancel. |
| `ResultRequest`, `DiffRequest` | Feature ID plus `limit` (strict integer 1–32, default 32); no user path, offset, Git flags or raw patch mode. |
| `ReviewRequest`, `ReviewDecisionRequest` | Feature ID; decision additionally requires `decision="approve"`, existing `sha256:<64 lowercase hex>` plan digest and bounded token (use existing token length limits). Review challenge is explicit, never embedded in generic status or result. |
| `FeatureStatus` | `feature_id`, `status`, `stage`, `reason`, `next_action`, `cancel_requested`, `archived`. Fixed, allowlisted machine codes; no shell actions. |
| `StartResult` | `feature: FeatureStatus`, `disposition` (`started` or `duplicate`). |
| `FeatureResult`, `FeatureDiff`, `ReviewChallenge`, `Capabilities` | Shapes and omission rules in Task 2 and [phases 2](phase-02-start-and-inspection.md) and [3](phase-03-review-and-control.md); no embedding internal models. |
| `ServiceError` | Exception with `code`, `retryable: bool`, `feature_id: str \| None`; fixed message per code. Feature ID on a post-admission error only when the route is known and in scope. |

`status`: `not_started`, `in_progress`, `interrupted`, `success`, `failed`, `budget_exhausted`, `cancelled`, `unavailable`. `stage`: existing `Stage` values or `unknown`. `next_action`: `inspect`, `status`, `resume`, `review`, `result`, `none`. Keep `reason` distinct from errors: stable public categories `provisioning`, `run_in_progress`, `review_pending`, `provider_error`, `interrupted`, `inspection_required`, `context_refused`, `budget_exhausted`, `cancelled`, `completed`, `failed`, `state_unavailable`, `none`. Map only reviewed internal strings; use status-appropriate defaults, never pass arbitrary text through.

Map `reserved`/`provisioning` to `not_started/provisioning/status`, and `run_in_progress` to `in_progress/run_in_progress/status`. A healthy unaccepted gate with no cancel or unsafe effect maps to `interrupted/review_pending/review`, including the window before the pause checkpoint. `unresolved_effect`, `committed_unconfirmed`, `manual_inspection`, and `ambiguous_continuation` take priority over review or resume guidance and map to `inspection_required/inspect` while retaining the workflow status. `context_insufficient`/`context_stale` map to `context_refused`; authority or approval binding drift maps to `inspection_required/inspect`. Other interrupted results use `interrupted/resume`, except `provider_error` retains its reason. Terminal workflow status maps to itself with reason `completed`, `failed`, `cancelled`, or `budget_exhausted` and action `result`. Archived settled records use `none` as next action; missing archived state remains unavailable. Unknown or failed routing without usable state maps to `unavailable/state_unavailable/inspect`.

### Requirement Evidence

Original Request items 2–3 and 6; ADR-001 component boundary; ADR-004 structured state; `WorkflowResult` is an input to projection, not the public schema.

### Error Handling and Logging

Start with `unsupported_version`, `invalid_request`, `invalid_scope`, `forbidden`, `not_found`, `busy`, `state_unavailable`, `operation_failed`. Add explicitly listed later-phase codes, never class names or exception strings. Unsupported integer version → `unsupported_version`; ill-typed version → `invalid_request`. No request/response bodies, keys, tokens, paths, raw exception text or stack traces in service logs. Track operation plus outcome/code at DEBUG and typed operational failure category at WARN.

### Tests

`tests/integration/test_contracts.py`: round-trip via JSON-compatible mappings, omitted version, unsupported integer version, `True`/`1.0`/`"1"` rejection, omitted/extra fields, sibling/subclass DTOs, invalid constructed/copied DTOs, invalid path-like IDs, Unicode byte/NUL boundaries, raw decision/authority injection, and fixed error text on canary values. Fail-on-construction sentinels verify invalid requests do not create a session.

### Acceptance Criteria

Every documented valid request round-trips with version 1. Malformed input yields the listed stable errors and does not instantiate a session. No Typer/Click or transport SDK import from the new package.

### Verification

`UV_OFFLINE=1 uv run --locked pytest tests/integration/test_contracts.py` — all cases pass.

## Task 2: Bind service operations to a trusted checkout

### Intent

Make authority explicit and enforce it before touching feature data, including when two Git worktrees share the same routing registry.

### Implementation Steps

1. Introduce frozen host-only `WorkspaceScope(root: Path, permissions: frozenset[str], operator_config: Path | None = None)` and `FeatureService(scope, *, llm_provider=None, backend=None)`. Require an absolute, canonical root that is the Git top level, not a subdirectory or symlink alias. Bind canonical root/Git dir/common dir and their device/inode at construction using preflight; recheck before feature operations (ignore normal branch/HEAD changes in the **source**); bind the manager used for each call to the verified snapshot, rather than relying on `cwd`. Export both types. The host authenticates the principal and constructs the scope; no identity claims, absolute execution paths or permissions accepted in DTOs. `operator_config` is trusted host input, outside checkout/common/target and subject to existing provenance checks. No implicit config discovery for this API.
2. Add internal opt-in scoped handling and lazy layout to `WorktreeManager`; leave defaults intact for established callers. For scoped route lookup verify `source_root` and `source_common_dir`, managed ownership, expected exact worktree path (`worktree_parent(root, common)/feature_id`), and, if present, exact archive path (`archive_parent(common)/feature_id`); reject symlink components below trusted parents and verify existing routing directories before route reads. For `READY` reads revalidate live root/common/git-dir/branch using `assert_identity_match`; enforce pinned HEAD for executable resume as today. For archived reads verify the archive boundary then reuse expected original checkpoint identity. Never open state, inspect Git, or publish cancel against a rejected target. Use this checked lookup at initial admission and at the existing lease/mutation points; route mismatch and missing both look like `not_found` to the service. Capability discovery does not probe routes, config contents, model availability, or the network.
3. Scoped reads must hold a vetted directory descriptor while descending through routing, marker and live/archive checkpoint parents; open each child relative to its parent with `O_DIRECTORY | O_NOFOLLOW`. Reuse existing bounded decoders and the repository's descriptor-relative admission pattern (`context/repository.py::_read_strict`); open leaves with `O_NONBLOCK | O_NOFOLLOW`, require a regular file, and read at most the existing route/checkpoint cap plus one byte. The marker uses `MAX_ROUTING_BYTES` and validates version, feature ID and the exact recorded worktree path. A missing layout or leaf is absence only through a checked parent; a dangling link, FIFO, over-limit, mismatched or malformed file is not absence. Keep these additions scoped to integration admission and inspection; no new store or changes to record formats in this phase. Apply the same checkpoint/marker admission before scoped mutations in later phases.
4. Keep `FeatureSession` as the only composition layer. Add default-preserving internal scoped options, including forwarding them when start builds a config-specific manager. In scoped status projection use a single checkpoint read for workflow and gate fields; pass an explicit no-changes option to bypass `_changes` and its fallback. Retain a distinct internal missing-checkpoint outcome for the keyed startup/cancel race; never classify a corrupt or inaccessible checkpoint as missing. A ready route without readable checkpoint reports `unavailable/state_unavailable` and `inspect`; provisioning reports `not_started/provisioning`. Preserve `run_in_progress` as a point-in-time checkpoint observation, not proof a process is alive. Keep the existing CLI projection and defaults.

### Required Interfaces and Contracts

- Permissions: `read` (status, result, diff), `start_auto`, `start_review`, `resume`, `approve` (review challenge and approval), `cancel`. Default deny by omitted verb. Define `capabilities()` with `execution="synchronous"`, lexically sorted `operations`, `start_modes`, `new_start_requires_config=true`, `execution_config_bound: bool`, `diff_kind="path_metadata"`, `deadline="operation_limits"`, `durable_jobs=false`. Advertise only implemented methods for which the host holds grants: Phase 1 adds `capabilities` and `status`; Tasks 3–4 add `start`, `result`, `diff`; Tasks 5–6 add `review_challenge`, `decide_review`, `resume`, `cancel`. `start_modes` is empty until `start` is advertised, then lists the granted modes. Advertise grants independently of config; `decide_review` needs both `approve` and `resume`, while `review_challenge` needs only `approve`. Presence of config is not a readiness assertion. Duplicate start and terminal/inspection-only resume can resolve without config.
- Scope is one operator-granted checkout, not a per-feature multi-tenant ACL. A trusted host must not grant a shared checkout to principals who should not see each other's features. Legacy managed records from the exact checkout remain readable; adopted records remain local CLI-only in v1.
- Scope validation/permission refusal precedes feature lookup; public errors distinguish `invalid_scope` and `forbidden`, but not foreign vs absent IDs. Never initialize registry/state during capability discovery or read commands. Layout creation stays in existing write/lease paths.

### Requirement Evidence

Original Request items 1, 4–6; ADR-004; v1-07 “Ownership and location” and “CLI and authority.” Existing common-dir routing is reused with a stricter integration scope; the legacy local CLI trust model remains intact.

### Error Handling and Logging

Use `not_found` for source/ownership mismatch and missing records; `state_unavailable` for unsafe/corrupt/identity-drifted in-scope routes when proven. Do not recreate malformed layouts or repair drift. Never log scope paths or rejected feature identifiers. Reads return no optimistic clean/success outcome on a storage or identity error.

### Tests

`tests/integration/test_scope.py`: real temp repo plus linked sibling with same common dir, foreign repo, subdirectory, alias, replaced root, legacy record and missing ID; dangling links, FIFO, over-limit and invalid marker/route/checkpoint; swap a state/archive parent between initial route validation and leaf read and assert the external canary is never opened. Include mismatched marker identity, omitted permissions and a fresh repo with no routing layout. Assert advertised operations exactly match phase and permissions, with zero provider calls/construction, checkpoint writes or Git status scans. Use actual manager cleanup of an app-only terminal worktree to exercise archival.

### Acceptance Criteria

Authorized status resolves only managed routes of the bound checkout. Denied or cross-checkout requests make zero reads or writes against feature targets. Fresh capability/status requests leave routing and state directories absent. Existing CLI/session tests remain green.

### Verification

`UV_OFFLINE=1 uv run --locked pytest tests/integration tests/worktree/test_manager.py tests/workflow/test_session.py tests/cli/test_feature.py` — pass, including no-provider/no-write sentinels.

## Phase Risks and Mitigations

- Git common-dir equality alone gives a sibling checkout access: require both admitted source and recorded target identity.
- A status read can race cleanup: return a bounded unavailable observation on changed/unusable state; do not mix snapshots or take a write lease to retry.
- Rollback: remove scoped API and its opt-in manager/session hooks; no persisted format or CLI change in this phase.

## Phase Completion Checklist

- Tasks 1–2 satisfy the contracts and regression commands.
- Update only the corresponding checkboxes in [index.md](index.md).
