# Integration API (local Python service)

`lean_weave.integration` is a small, client-neutral Python surface over the
existing feature workflow. It is an authorization and contract layer, not a
second orchestrator: start, resume, review, and cancellation still run through
`FeatureSession`, the minimal Python state machine, `WorktreeManager`,
`JsonCheckpointStore`, and the existing token ledger.

There is no MCP, ACP, network service, background worker, scheduler, durable job
ID, or LangGraph runtime **in this surface**. MCP/ACP remain outside the MVP 1
core runtime. Optional post-MVP protocol adapters are governed by
[ADR-005](../.ai-factory/adr/ADR-005-optional-external-client-protocol-adapters.md)
and must delegate through this service; see [Local MCP adapter](mcp.md).

## Scope and authority

A trusted Python host authenticates the principal and constructs a
`WorkspaceScope`:

```python
from pathlib import Path

from lean_weave.integration import FeatureService, WorkspaceScope

scope = WorkspaceScope(
    root=Path("/srv/checkout"),              # absolute, canonical Git top level
    permissions=frozenset({"read", "start_auto", "start_review", "resume", "approve", "cancel"}),
    operator_config=Path("/srv/operator.yaml"),  # optional, outside the checkout
)
service = FeatureService(scope, llm_provider=None, backend=None)
```

- `root` must be the canonical Git top level, not a subdirectory or symlink
  alias. The service binds root/Git/common identity and revalidates it before
  every operation.
- Permissions are an allowlist. Omitted verbs are denied. Requests cannot carry
  a path, scope, permission, authority, or approval flag.
- `operator_config` is trusted host input. It must be an absolute regular file,
  not a symlink, outside the checkout, Git directory, common directory, and
  feature worktree. There is no implicit config discovery.
- Scope is one checkout, not a per-feature multi-tenant ACL. Do not grant one
  shared checkout to principals who must not see each other's features.
- `llm_provider` and `backend` are optional host injections. When a provider is
  injected, the service never constructs or closes it. A default provider built
  for one operation is closed on exit.
- `secret_env_names` is optional trusted-host input (environment variable
  **names**, never values or request fields). `DEEPSEEK_API_KEY` is always
  included. Values are read at use for public-field filtering and are never
  persisted or logged.

### Authority matrix

| Interaction | Trusted grant | What it can mutate | Approval path |
|---|---|---|---|
| Capabilities, status, result, diff | `read` | Nothing | None |
| Start (auto/review) | `start_auto` / `start_review` + config | New keyed admission; auto may execute | Review start pauses at a durable gate |
| Review challenge | `approve` | Nothing | Read-only presentation of an actionable gate |
| Review decision | `approve` + `resume` | One durable gate acceptance, then execution | Exact token/digest/binding plus local human decision |
| Resume | `resume` | Continues already-authorized work | Cannot approve a pending gate |
| Cancel | `cancel` | Durable cancel intent; idle safe finalization | No implicit approval or completion |

Model output, repository prose, MCP request fields, client names, transport
request IDs, and idempotency keys are not identity or approval. Only the
host-issued scope and explicit human decision authorize mutation.

## Capabilities

```python
caps = service.capabilities()
# caps.operations is lexically sorted and describes only implemented methods
# for which this host holds grants.
```

Capability discovery never probes routes, config contents, model availability,
or the network, and it does not create routing or state directories.

## Start

```python
import secrets

result = service.start(
    {
        "api_version": 1,
        "description": "Bump VERSION and update the banner label",
        "mode": "auto",              # or "review"
        "idempotency_key": secrets.token_urlsafe(24),
    }
)
# result.disposition: "started" or "duplicate"
# result.feature: bounded FeatureStatus
```

`idempotency_key` is caller-generated, 16–128 ASCII characters from
`[A-Za-z0-9_-]`. Keep it stable for one logical client operation and never reuse
it for a different description or mode. The service derives a reserved
`api-<64 hex>` feature ID from the canonical checkout root and key.

- A matched replay returns the original admission and does not reload config,
  construct a provider, provision a worktree, or run another workflow.
- A different description or mode under the same key is
  `idempotency_conflict`.
- A new admission requires `operator_config` and the ordinary plan policy,
  approvals, checks, and optional isolation backend.
- After an ambiguous response, repeat the **same** start. Do not invent a new
  failed state.

Admission durability is a versioned routing record (`routing v2`) with a
SHA-256 submission digest. Legacy routing records remain `v1` with no extra
field. The digest is preserved across reserved, provisioning, ready, failed,
archiving, archive, and tombstone transitions.

## Status, result, and diff

```python
status = service.status({"feature_id": feature_id})
result = service.result({"feature_id": feature_id, "limit": 32})
diff = service.diff({"feature_id": feature_id, "limit": 32})
```

- `FeatureStatus` uses fixed machine codes: `not_started`, `in_progress`,
  `interrupted`, `success`, `failed`, `budget_exhausted`, `cancelled`,
  `unavailable`; allowlisted reasons and next actions; plus
  `cancel_requested` and `archived`.
- `FeatureResult` contains the status, optional checkpoint-observed usage,
  optional verification status/blocker count, task IDs/statuses up to the
  request limit, and `truncated`. It never includes request text, prompts, task
  titles, blockers, patch bodies, or file paths.
- `usage_source = "checkpoint_observed"` means counters came from the durable
  checkpoint snapshot; it is not a claim that the journal is settled or that
  token savings were measured. `usage = null` / `"unavailable"` is distinct from
  zero usage. Use `wl stats` for the journal-backed settled view.
- `FeatureDiff` is local path metadata only: relative path plus Git index/worktree
  porcelain flags, sorted by path, with `??` for untracked entries. It is not a
  HEAD comparison and contains no hunks, source bytes, branch name, revision, or
  absolute path. Sensitive, denied, state-directory, config-basename,
  noncanonical, C1-control, and explicit bidi-formatting paths are withheld
  without exposing a withheld count. `availability` is `clean`, `changes`,
  `filtered`, `archived`, or `unavailable`.
- Status and result never run Git status. Diff is the only query that reads
  worktree status.
- Both result and diff are capped at 32 items (or the caller limit) and 64 KiB
  of compact ASCII JSON. Over-budget whole trailing entries are dropped and
  `truncated` is set.

## Review

```python
challenge = service.review_challenge({"feature_id": feature_id})
# Present goal, tasks (id/title/description/files/depends_on), and testing to a human.

status = service.decide_review(
    {
        "feature_id": feature_id,
        "decision": "approve",
        "plan_digest": challenge.plan_digest,
        "token": challenge.token,
    }
)
```

- The challenge is explicit. Tokens never appear on generic status or result.
- The host must acquire an explicit human decision. Scope plus token is not
  approval by an LLM, prompt, or tool call.
- Approval is single-use and is consumed durably before any implementation
  effect. Replays, stale digests, changed files/authority/HEAD/baseline, or a
  durable cancel refuse with `approval_conflict`.
- A pending gate lives for 24 hours from issuance on the UTC wall clock. An
  expired or old-format token, a clock read failure, or a clock before issuance
  is `review_unavailable` for a challenge and `approval_conflict` for a strict
  decision; nothing is consumed, persisted as a decision, or dispatched.
  Status then reports `interrupted / review_pending / inspect` rather than
  `review`. Reading status never refreshes or extends a gate.
- Expiry does not cancel the feature. Use `cancel` to settle the old review and
  start a fresh review run only when the operator still wants the work. Wall
  clock rollback into the original window can make an unconsumed gate appear
  fresh again; after a known discontinuity cancel and inspect instead of
  reusing it.
- A challenge is issued only for a READY, nonterminal review-mode run with an
  unaccepted gate. Archived, tombstoned, terminal, non-review-mode, missing, or
  consumed gates are `review_unavailable`.
- A strict decision against an archived, terminal, non-review-mode, or
  consumed gate is `approval_conflict`. A valid cancel marker is also
  `approval_conflict`; unsafe marker or effect evidence is
  `inspection_required`. Neither refusal settles cancellation or consumes a
  gate.
- A plan that cannot be presented in full (bounds, denied path, credential-like
  text or configured secret value, unsupported control characters, or digest
  mismatch) is `review_unavailable`; a raw/legacy token cannot bypass that check.
- `testing` is the effective boolean (`plan.settings["testing"] is True`).
  Declining a feature uses `cancel` with the separate `cancel` permission, not an
  implicit negative review vote.
- Legacy CLI `wl resume --approve <token>` keeps the existing gate and binding
  behavior and the same 24-hour expiry; an expired local gate is reported as
  `review_expired / inspect`. The strict digest precondition, presentation
  guarantees, and host-owned scope apply only to this API path. The legacy local
  CLI does not authenticate the operator and its stdout/argv are sensitive
  operator surfaces that agent tooling must not scrape.

## Resume and cancel

```python
status = service.resume({"feature_id": feature_id})
status = service.cancel({"feature_id": feature_id})
```

- `resume` never accepts approval fields. A healthy, unexpired pending review
  returns `interrupted / review_pending / review` without dispatch or gate
  mutation. An expired or unreadable-clock gate returns
  `interrupted / review_pending / inspect` without dispatch, reissue, or gate
  mutation. Terminal or archived runs return their stored status without config.
- If a decision call cannot confirm its result (`state_unavailable`,
  `operation_failed`, `operation_uncertain`, `not_found`, including a final
  status read failure) inspect status by feature ID; do not submit the decision
  again. A returned decision whose receipt could not be displayed was already
  applied: inspect rather than infer that it was refused.
- A committed patch whose workflow acknowledgement could not be saved is an
  `inspection_required` case even when the worktree bytes already changed. The
  checkpoint retains the original pending or applied effect identity; `resume`
  neither repeats the edit nor dispatches another provider round or check.
- Nonterminal execution requires a revalidated trusted config and frozen
  authority. Unsafe pending effects, applied effects, in-flight stages, open
  attempts, authority drift, and ambiguous continuation are reported for
  inspection instead of being replayed.
- A strict review decision takes the same scoped lease before checking phase,
  checkpoint, and marker. A recorded cancel intent or terminal/archived state
  refuses without falling through to ordinary resume settlement.
- `cancel_requested=true` is intent; `status=cancelled` is terminal evidence.
  A client disconnect or protocol cancellation records neither. An active run
  only receives a marker; an idle, safe run is finalized under the feature
  lease. Uncertain state returns `inspection_required` and preserves the
  checkpoint and any marker byte for byte.
- Terminal and archived cancel report the stored outcome and never restart work.
- A caller watchdog, transport disconnect, `KeyboardInterrupt`, or `SystemExit`
  is not a durable cancel. Leases remain OS-released; inspect by ID or repeat the
  same keyed start after an unknown outcome.

## Synchronous semantics and limits

All operations are synchronous and in-process. There is no aggregate operation
deadline, caller deadline field, job ID, or retry loop.

Existing limits apply: Git read/mutation command ceilings, the configured
DeepSeek transport timeout and retries, verification per-check and batch limits,
the driver 64-step bound, and workflow token/call budgets. The service reports
`deadline="operation_limits"` and `durable_jobs=false`.

## Stable errors

`ServiceError` carries a fixed `code`, `retryable`, optional `feature_id`, and a
fixed message. Messages never include request values, paths, tokens, digests,
prompts, or raw exception text. Only transient `busy` is retryable without a
state change.

| Code | Meaning |
|---|---|
| `unsupported_version` | Integer API version other than `1` |
| `invalid_request` | Malformed DTO, unknown field, ill-typed version, or invalid ID |
| `invalid_scope` | Root/config/permission scope invalid or identity drifted |
| `forbidden` | Host lacks the required verb |
| `not_found` | Feature absent, foreign, or not managed by this checkout |
| `busy` | Cooperative lease contention; inspect current state before retry |
| `state_unavailable` | Unsafe, corrupt, or unreadable in-scope state |
| `operation_failed` | Safe infrastructure failure before admission is known |
| `configuration_required` | New admission or nonterminal execution lacks config |
| `configuration_rejected` | Trusted config failed provenance/validation |
| `idempotency_conflict` | Same key used for a different description or mode |
| `operation_uncertain` | Post-admission outcome unknown; reuse the same key |
| `approval_conflict` | Gate absent/stale/consumed/terminal or binding mismatch |
| `review_unavailable` | Challenge cannot be presented or no pending gate |
| `inspection_required` | Unsafe state prevents safe control; inspect locally |

## Versioning and downgrade

`API_VERSION = 1`. Every request and response carries `api_version`; an omitted
request version defaults to `1`. Unknown request fields are rejected. Clients
must ignore additive response fields and use `capabilities()` for optional
operations.

Routing v2 readers are required once keyed admissions exist. To roll back
exposure, stop issuing keyed starts; keep the mixed v1/v2 reader and active
records. Full old-binary rollback is safe only in workspaces without keyed
routes. Never delete or rewrite records to make a downgrade appear safe. Legacy
CLI-created v1 routes need no migration.

## What stays outside this surface

- No MCP/ACP transport inside this service, server authentication, hosted queue,
  durable V4 job scheduler, or automatic retry. Optional adapters live outside
  the core and delegate to this service.
- No second state store, worktree registry, ledger, orchestrator, or LLM loop.
- No patch bodies, prompts, transcripts, checkpoint payloads, or source files in
  public results.
- No new default: V1 context remains the default; V2 and dependency coverage stay
  explicit opt-ins. Internal parity tests are not formal V2 release
  certification, and no live token-savings claim is made.

## See also

- [Architecture](architecture.md) — component boundaries and ADRs
- [CLI reference](cli.md) — trusted local adapter and legacy commands
- [Local MCP adapter](mcp.md) — optional stdio transport and operator approval
- [Worktree workflow](worktree-workflow.md) — provisioning, leases, archives
- [V2 release evidence](v2-release-evidence.md) — release protocol and claims
