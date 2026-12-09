# Phase 2: Verify the read-only boundary and retain the NO-GO

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Task 1; V4-02 OMP disposition, V4-03 recovery rules and V4-04 human-control disposition. V4-04 landed in `bef10dd` after the V4-05 audit; keep the two verification receipts distinct.

## Objective

Verify the distinction between manual terminal observability and Lean Weave feature authority. Preserve an auditable stage disposition with no runtime build tasks.

## Current-Code Evidence

| Path | Symbols or evidence | Why it matters |
|---|---|---|
| `src/lean_weave/integration/service.py`, `src/lean_weave/integration/contracts.py` | `FeatureService.status/result/cancel`, `WorkspaceScope`, existing API contracts | Scoped, bounded feature observations and separately granted cancellation. |
| `src/lean_weave/workflow/{session,state,orchestrator}.py`, `src/lean_weave/schemas/models.py` | `FeatureSession`, `JsonCheckpointStore`, `FeatureState` and guarded effects | Only Lean Weave owns feature transitions, terminal outcome and recovery. |
| `tests/integration/test_scope.py`, `tests/integration/test_control.py`, `tests/adapters/mcp/test_stdio.py`, `tests/cli/test_feature_recovery_e2e.py` | Scope, cancellation, keyed reconnect and guarded patch recovery | Existing offline behavior is usable without either terminal vendor. |
| `docs/v4-execution-contracts.md` §§4–5; V4-03 Phase 2; V4-04 audit | Exact invocation/process/checkout correlation; approval/budget authority | A timestamp, CWD, pane ID, stop ACK or session handle cannot authorize a feature action. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `.ai-factory/plans/v4-05-herdr-runtime-adapter/phase-02-bridge-disposition.md` | Modify at closeout | Add only the bounded test receipt and any concrete evidence changing the disposition. |
| `.ai-factory/plans/v4-05-herdr-runtime-adapter/index.md` | Modify at closeout | Record evidence limits, stage disposition and the Task 2 checkbox. |

## Task 2: Verify and retain the runtime no-go

### Intent

Verify that no currently approved interactive OMP execution path requires a product bridge and that manual Herdr status cannot be confused with native status or human control.

### Implementation Steps

1. Recheck exact HEAD and the predecessor dispositions via `git show HEAD:<path>`. Compare the V4-04 candidate receipt and landing commit with the V4-05 test revision. Confirm there is no feature-owned OMP run or named operator workflow which cannot be handled with manually opened Herdr and existing Lean Weave status/control.
2. Execute the bounded offline scenarios below; use native `FeatureService`/CLI fixtures for authoritative state. Preserve the receipt in this phase. No product modules, fields, migration, hooks, or persistent fixtures are introduced by the NO-GO.
3. Document the operator path: in their own interactive terminal, the owner keeps the existing Herdr OMP extension and uses `herdr session list --json` to check availability. Read `herdr api snapshot` only in a context the operator can confirm targets the intended running local session. Do not infer the target from a pane ID, current focus, or a default listing row; if the target cannot be confirmed, leave the observation unassociated. Separately query `wl status FEATURE` / `wl result FEATURE` from the owning checkout or use host-scoped service reads for the authoritative outcome. Any manual association stays outside product workflow state. OMP restore, Herdr attach and Lean Weave resume are separate operations. Native `wl cancel FEATURE` or the host-granted `FeatureService.cancel` path acts on the Lean Weave feature; it does not stop OMP or a pane.
4. Close as **NO-GO** for an automatic bridge and for process control, **ALREADY COVERED** for split manual observability and native control. If audit uncovers an approved unmet operator need, stop the stage for explicit refinement. Do not select or implement an adapter in this bundle.

### Required Interfaces and Contracts

- **Current stage:** no public API, configuration, checkpoint fields, mapping store, subprocess wrapper, or event feed. Absent, malformed, changed or uncorrelated vendor evidence leaves feature status and the native route unchanged.
- **Reopening contract, not a runtime design:** start with an explicit host association from existing `feature_id` plus real `WorkspaceScope`/checkout identity to the selected local Herdr namespace, pane/terminal identity and pinned OMP session reference. Admit only a fresh locally proven observation for the exact run, pane, namespace and checkout; a session name, pane ID, PID, CWD, revision, path or timestamp alone is insufficient. Missing, stale, ambiguous or wrong-scope associations return an unavailable observation without exposing the candidate's details. On reconnect/restart or native OMP restore, invalidate the association unless fresh checks establish exact ownership and continuity; do not auto-reattach, resume, redispatch, clear a guard, or accept a late vendor event as a feature transition. Render any stop/restore hints separately from the authoritative result. No hints establish human consent, completion, cancel settlement, or accounting.
- **Future transport decision:** prefer one bounded, read-only local CLI snapshot per explicit interactive request, using the supported versioned wrapper and fixed host-selected args. A socket subscription would require a demonstrated gap with snapshots, version-bound request/response and session validation, byte/event/time caps, explicit unsubscribe/close, and bounded reconnect. No subscription or polling is justified now.
- **Future control decision:** separate opt-in approval requires a verified unmet control need and same-build ownership/reconnect/verified descendant termination proof against an inert process without checkout authority. No `session stop`, server stop, pane close, input injection, or signal based on pane/process metadata.

### Requirement Evidence

Original Request items 2–6 and decision gate; ADR-002/004/005; V4-01 §5 and V4-03 Phase 2. Scope is established on the Lean Weave side; vendor status stays display-only even when both sources are available and disagree. The checked-in native recovery fixture demonstrates the evidence that actually blocks redispatch.

### Error Handling and Logging

For this audit record case ID, version/protocol, fixed outcome and existing native test results. Report missing dependency, timeout, invalid shape, wrong scope, identity discontinuity or uncertain status as unavailable; do not redirect to another pane or scope. No runtime logging changes; no raw JSON, error text, CWD, session paths, environment values, transcript or provider inputs in receipts.

### Tests

Use temporary inert fake CLI JSON fixtures modeled on Phase 1's envelope, with no user data and no socket listener or real OMP process. The audit invokes the fake via fixed argv once per case, caps stdout at 64 KiB, enforces a 2-second wall limit per case and a 30-second overall limit, and cleans up the fake child and scratch data. The harness observes the fake exit or reply separately; it never supplies the payload to Lean Weave. This checks native independence without introducing a parser or association layer.

For the native comparison, use `lean_weave.benchmark.offline`'s `prepare_case("single_file_feature", scratch)`, `ScriptedTransport(review_plan_only_script(...))`, `install_gateway_transport`, `bind_feature_session` and `invoke_cli`. Start a review-mode feature, capture its native `status`/`result`, and snapshot checkpoint and journal bytes. Invoke the fake separately with `api snapshot`, then put the trap executable on `PATH` for the native reads. Verify unchanged results, unchanged bytes and absence of a fake launch marker. Only then issue the explicit native `cancel`; require cancellation and unchanged journal bytes without a fake launch. This tests that native entry points do not consume vendor payloads; it does not validate a reattach or pane parser.

| Scenario | Evidence exercised | Future boundary or limit |
|---|---|---|
| Known protocol; synthetic `idle` or `done` while the native feature awaits review | Fake CLI variants; native result, checkpoint and journal unchanged. | No feature association or success inferred. No association code was exercised. |
| Missing executable, `server_not_running`, timeout, truncated/oversized response, changed protocol | The harness observed each case; the native read path did not invoke it. | There is no production parser or vendor version-rejection path. Schema version drift was not separately exercised. |
| Vanished/recycled pane, wrong vendor workspace; foreign Lean Weave feature | Synthetic pane variants were ignored by native reads. Native service scope denial was exercised by `test_sibling_checkout_cannot_invoke_read_control_or_review_operations` and `test_foreign_repository_and_missing_feature_are_not_found` in `tests/integration/test_scope.py`. | A future association must refuse stale, ambiguous or foreign vendor data without exposing candidate details. Native scope denial proves a different boundary. |
| Synthetic restored pane or `restore_error`; native transport reconnect | Synthetic pane variants were ignored. `test_hard_kill_and_keyed_reconnect_do_not_dispatch` in `tests/adapters/mcp/test_stdio.py` exercised keyed native reconnect. `tests/cli/test_feature_recovery_e2e.py` exercised existing guarded recovery. | No actual Herdr reconnect, continued OMP turn, or same-name session reuse was tested. A future association needs fresh owner and run continuity evidence. |
| Native cancellation; a vendor reports stop or idle | The fake audit's explicit idle cancel settled independently. `test_busy_status_cancel_matrix_and_same_key_replay` and `test_protocol_cancellation_leaves_no_marker` in `tests/adapters/mcp/test_stdio.py` exercised native active intent and transport cancellation separately. | `running: false` during active cancel, a vendor stop action and descendant teardown were not exercised. Vendor status cannot authorize cancellation or settle a native cancel marker. |

Run the existing repository regressions from `git archive` of the audited revision, mounted read-only at the original checkout path for the installed editable `wl` entry point. Create an empty `.venv` mount point in the archive copy; mount the existing virtualenv there at its original absolute path, put its `bin/` on `PATH`, and set `UV_NO_SYNC=1` and `UV_OFFLINE=1`. Use a cleared environment, no provider credentials, and a local network/PID-isolated namespace where available. Use a private root with read-only `/usr`, host-equivalent `/bin`, `/lib`, and `/lib64` mappings, and the resolved uv Python installation plus the venv interpreter's symlink path. Mount private mode-0755 `/tmp` and `/tmp/opencode` and set `TMPDIR=/tmp/opencode`; the existing cache gates reject untrusted ancestor ownership and modes. Include the real checked-in recovery fixture and frozen dependency gates:

```bash
PYTHONDONTWRITEBYTECODE=1 timeout 180s /path/to/existing/venv/bin/python -m pytest \
  -o addopts='' -p no:cacheprovider -q -m 'not network' \
  tests/integration/test_cli_parity.py tests/integration/test_scope.py \
  tests/integration/test_control.py tests/adapters/mcp/test_stdio.py \
  tests/cli/test_feature_offline_e2e.py tests/cli/test_feature_recovery_e2e.py \
  tests/workflow/test_session.py tests/workflow/test_orchestrator.py \
  tests/context/test_dependency_coverage.py tests/context_cache/test_dependency_coverage.py \
  tests/retrieval_dependencies/test_dev_eval.py \
  tests/test_dependency_policy.py
```

Optional interactive smoke is separate: only with explicit approval and a same-version, inert local session with no credentials, workspace write authority, model prompts or user config changes. Exercise operator attach/reconnect and cross-check the native status read; record what was observed versus `NOT EVALUATED`. If absent or not authorized, do not install, start, restore, or claim success. Do not run paid/live benchmarking.

### Acceptance Criteria

Receipt distinguishes plan verification, native offline regression evidence, fixture-level policy checks and live product evidence. The evidence-backed NO-GO has no runtime backlog. Unmet prerequisites or unavailable lanes are recorded explicitly; no claim of tested bridge implementation, paid cost or external certification.

### Verification

Verify the decision against Phase 1 and committed V4-01–03 evidence, separately account for V4-04, run the bounded tests above, and check the plan bundle's links and single marker. A native regression fails this phase and must be investigated in its owning stage; it is not evidence for integrating Herdr.

### Stage Report

- A disposable audit ran **13 fake CLI cases** at the audited HEAD in a cleared, network/PID-isolated environment. Cases covered missing CLI, `server_not_running`, timeout, truncated/oversized response, protocol drift, `idle`, `done`, vanished/recycled pane, wrong vendor workspace, restored pane and restore error. All used a real checked-in `single_file_feature` fixture via `lean_weave.benchmark.offline` with scripted transport, paused at `review_pending`. For each audit case `wl status` and `wl result` stayed unchanged, checkpoint and journal bytes stayed unchanged, and a fake launch marker proved native reads did not invoke Herdr even when the fake was on `PATH`. Explicit native idle cancellation settled without invoking Herdr or changing the journal. Scope denial, keyed reconnect and active cancellation are native regression cases, not behaviors of the fake adapter.
- The fake was invoked explicitly by the audit and its data was never passed to Lean Weave. This is evidence for path independence and the chosen disposition, not parser correctness, real restoration or vendor teardown. No persistent fake or adapter was created.
- The regression command above passed **182 tests, zero failures or skips** in 55.05 seconds on committed HEAD `cdb5a85e69819128a192d76b6ca9565d69f6ab9d`, with Python 3.12.14 and a cleared Bubblewrap environment with private network/PID namespaces. Setup attempts with the venv off `PATH` or a host-root bind failed before establishing the baseline (`wl` unavailable or `unsafe_cache` from unmapped root ownership). The final run used the private root and existing `wl` entry point; no guard or test was disabled.
- The committed V4-02 disposition is final for this audit, and the native V4-03 change is present at `cdb5a85`. V4-04's [candidate verification](../v4-04-human-control/index.md#implementation-verification-task-3) reports **418 passed** in its isolated rerun. V4-04 subsequently landed at `bef10dd9d47c165c488da462bde961f798bc0472`; the refinement inspected that commit, including its native review-gate changes and external-control NO-GO. The 182-test V4-05 receipt excludes that delta; neither test lane was rerun in the refinement.
- **Stage disposition:** NO-GO for runtime mapping, subscriptions and process control; ALREADY COVERED for manual Herdr inspection and existing native feature control. Runtime adapter verification is not applicable; interactive smoke and real benchmarks were not evaluated. No independent or external release claim.

## Phase Risks and Mitigations

- Fixture validation could be confused with proof of a production parser or live reconnect. Label fixture and native receipts separately; no new bridge implementation exists.
- **Overhead:** zero added runtime local calls on every workflow, including headless; manual inspection costs one local CLI process each for session list and snapshot on demand. Offline fixtures have the caps above. Zero incremental LLM calls, prompt tokens or provider cost from the proposed disposition; no savings claim.
- **Rollback:** product, configuration and state are untouched; discard only task-local fixtures. A decision change must supersede this receipt through approved refinement.

## Phase Completion Checklist

- The stage report records the disposition, exact evidence and unverified cases.
- Task 2 is marked in `index.md` only after the closeout checks.
