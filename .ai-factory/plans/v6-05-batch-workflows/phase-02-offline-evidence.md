# Phase 2: Check batch boundaries and value offline

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Phase 1 / Task 1.

## Objective

Verify the native building blocks and specify exactly what a real external comparison must demonstrate. A fake can demonstrate behavior of an available path against the contract; it cannot prove a third-party runtime or justify a new runner.

## Current-Code Evidence

| Path | Owner or constraint |
|---|---|
| `src/lean_weave/integration/service.py::FeatureService`, `src/lean_weave/integration/contracts.py::FeatureResult` | Public scoped observations; typed terminal state and bounded verification summary are native feature evidence only. |
| `src/lean_weave/workflow/state.py::JsonCheckpointStore`, `src/lean_weave/workflow/budget.py`, `src/lean_weave/workflow/stages.py`, `src/lean_weave/worktree/manager.py` | Native atomic checkpoint, per-feature budget and guarded transitions; no batch cursor. New managed worktrees start at source checkout HEAD. |
| `tests/cli/test_feature_recovery_e2e.py`, `tests/workflow/test_feature_e2e.py`, `tests/workflow/test_budget.py`, `tests/integration/{test_start,test_control}.py` | Local fakes and recovery/approval boundaries; these do not run an external batch. |
| `tests/retrieval_dependencies/test_dev_eval.py`, `tests/knowledge/test_retrieval_compat.py` | Existing dependency/anchor and V5 compatibility evidence. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v6-05-batch-workflows/index.md` | Record tests, eligible paired measurements or missing arms, and the batch applicability decision. |
| `.ai-factory/plans/v6-05-batch-workflows/phase-02-offline-evidence.md` | Append the non-secret disposition for each case if an eligible existing path is exercised. |

No new product or test path is authorized. A named, already available external path would be exercised through its supported interface with an offline fake, in a disposable directory outside the checkout. If none qualifies, mark the batch lane unrun; do not write a reference scheduler to turn the test green.

## Task 2: Check fail-closed transitions and measure eligible comparisons

### Intent

Require both correct transitions and net operator value relative to the best available existing workflow.

### Implementation Steps

1. Own the native regression evidence once using the reuse or rerun rule below. If Phase 1 reports an unavailable external lane, record the fake and timing arms as unrun with the reason and proceed to Phase 3. Otherwise use a disposable two-prompt fixture, following the real V6-03 bundle's read-only ordering evidence. Each prompt must require verification and an approval-sensitive check. Use existing native fakes for native features and supported offline fakes for the existing candidate. Do not run the real plan or an LLM.
2. For an eligible existing candidate, compare the same immutable ordered inputs and base revision, required checks and approval policies on the direct operator baseline and candidate. Apply every failure case in the table with an isolated scratch directory and a fixed two-minute cap per run; no background jobs or mutable access to the real checkout. Verify effect counts and attempts as well as final status.
3. If an eligible fake pair exists, predeclare five paired runs on the same host, alternating arm order and retaining failures/timeouts. Count only tasks fully verified and approved. Record elapsed total and overhead (orchestration setup, startup, waits, recovery, checks, CPU/disk), operator hands-on time, retries, success/failure, and telemetry coverage. Require equal completed verified work, identical check/approval coverage, zero unsafe advancement or duplicate effects, and zero scheduling LLM calls. Record fake-run timing as local coordination overhead only. Assess net workload value in Phase 3 using separately identified, admissible matched workload observations; if absent, record it as unknown.

### Required Interfaces and Contracts

- **Verification:** Require a trusted, invocation-bound final VERIFY result with `status=pass`, `blocking=false` and no blockers. Independently match every frozen required check to evidence that it ran and passed on the checked source and worktree bytes (including drift at unchanged Git HEAD), under the applicable isolation and approval policy. Bind the plan/prompt, attempt, invocation, checked inputs, output digest and approval/effect scope. An old result, agent JSON, process exit zero, or `aif-gate-result` alone cannot unlock the next item.
- **Native inspection:** Check `FeatureService.status` and `result` by known feature ID; verify against the authorized check context, without private store access. The bounded result cannot attest to current bytes, and native `success` can include a nonblocking warning or still require inspection. Neither substitutes for the batch gate. `start` is potentially effectful when no matching route exists; matching duplicate replay returns an observation and deliberately survives unrelated HEAD/config drift (`integration/service.py::start` and `::request_digest`; `tests/integration/test_start.py::test_replay_survives_unrelated_head_and_config_drift`).
- **Cross-prompt admission:** The existing scheduler, if admitted, owns the cursor and stable references only; native checkpoints remain native. Require the owner to serialize or otherwise enforce once-only advancement for the exact predecessor receipt and successor identity, and to honor stop intent already recorded before admission. A missing or uncertain guarantee blocks admission. Missing or unattributable usage makes the remaining budget unknown and blocks unattended admission; summing results after execution cannot enforce an aggregate cap.

| Case | Required observation |
|---|---|
| Two ordered prompts, both legitimately pass | First plan/implement/verify produces bound pass before second start; one authorized effect per idempotency identity; final completion only after second trusted pass. |
| Dependent second prompt or drift of order, identity, source or policy | Require explicit authorized integration and proof that the successor sees the verified predecessor bytes. Reject drift or missing handoff even when A has a recorded success. Compare a single native feature with dependent tasks before treating this as a batch requirement. |
| Missing, expired, rejected, stale or wrong-scope approval; destructive request or change to required checks | Pause for explicit human decision when admissible, or refuse. No effect or next prompt, and no approval substituted by agent/scheduler. |
| Agent says pass; required check fails, is skipped, or lacks a trusted receipt; evidence is stale, mismatched, or malformed | Stop with bounded reason and retain current evidence; zero advancement. |
| Matched arms both omit the same required check, or a pass receipt is reused for a different attempt/item | Independent frozen check-registry comparison rejects both arms even though parity matches. A stale, replayed, or contradictory result cannot authorize another admission. |
| Transient failure before effects; repeated identical failed semantic prompt | Only an existing owner's bounded retry policy may retry a proven no-effect transport operation with the same identity. A semantic retry requires newly scoped inputs/diagnosis and approved remaining budget; stop identical failed prompts. |
| Crash before accepted start; accepted start but response lost | Inspect read-only with the known ID. A matching route with no checkpoint or uncertain effects stays stopped for inspection. Same-key resubmission is allowed only if frozen inputs have been revalidated and preflight still authorizes an actual first dispatch if no route exists. A duplicate only reports state; it is not proof of unchanged inputs. No replacement key on uncertainty. |
| Crash after an effect but before trustworthy confirmation; crash after pass but before cursor advancement | Re-read the authoritative result and revision. Unknown effect stops for operator; a re-proven pass allows one advance. A known finalized feature is not rerun. |
| Two controllers consume the same pass; cancel arrives after pass but before successor admission | Duplicate consumers may see the same evidence, but at most one authorized successor admission occurs. A recorded stop that wins the admission boundary produces zero successor starts or sends. If the owner cannot establish ordering or authority, stop and inspect. |
| Budget exhausted or unknown; cancel requested or active stop uncertain | Zero new dispatches. Use existing cancellation; pending/uncertain is not stopped and does not unlock a successor. Preserve worktree and state for inspection. |

### Requirement Evidence

Original Request 2, 4–6, and verification/acceptance; `docs/v4-execution-contracts.md`; `.opencode/skills/aif-verify/references/GATE-RESULT-CONTRACT.md`; native paths above. V6-02's independent-process recovery checks inform the crash lane; they do not establish batch replay. V6-03 telemetry evidence cannot be used to attribute external usage.

### Error Handling and Logging

Record phase, case, reason, elapsed time, counts, and bounded identity references in the plan only. Log no prompts, commands containing secrets, raw tool output, approval nonces, or credentials. A fatal preflight refusal leaves worktrees and journals intact; missing evidence invalidates that comparison arm.

### Tests

Reuse the recorded **121 passed / 5 skipped** native lane if the audited source, selected tests and their helpers, dependency lock, interpreter/pytest/MCP versions, and relevant test options can be matched. Record the matching basis; if any input changed or cannot be established, use the provisioned environment to rerun once:

```sh
scratch=$(mktemp -d /tmp/opencode/lw-v605-pytest.XXXXXXXX) || exit 1
timeout 120s env -u PYTEST_ADDOPTS LW_OPENCODE_SMOKE=0 LW_OPENCODE_INTERACTIVE=0 \
  PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 \
  .venv/bin/python -m pytest -o addopts= -q -rs -m 'not network' \
  -p no:cacheprovider --basetemp "$scratch" \
  tests/workflow/test_feature_e2e.py tests/workflow/test_budget.py \
  tests/cli/test_feature_recovery_e2e.py \
  tests/integration/test_start.py tests/integration/test_control.py \
  tests/adapters/mcp/test_opencode.py tests/retrieval_dependencies/test_dev_eval.py \
  tests/knowledge/test_retrieval_compat.py
```

Record actual flags, counts, skips and outcome, or the missing prerequisite. Expected skips are the five opt-in real OpenCode/PTY cases when the same suite and dependencies are available. A timeout or unavailable lane is not a pass. No live provider, software installation or external release command.

### Acceptance Criteria and Verification

Native lanes are recorded with counts and flags; any unavailable lane remains explicitly unavailable. The candidate must pass every applicable case, including crash, cancel, budget, approval, malformed verification and duplicate-effect windows, before it can count as equivalent. Report any measured timings with workload, units and denominators. A failed or unavailable comparison retains NO-GO; it is not a failed implementation test and does not waive any future activation requirement.

## Rollback and Estimated Overhead

End only the disposable fake run using its existing stop contract; preserve scratch evidence if effects are uncertain. No product config, source, checkpoint migration, or destructive rollback. Audit estimate: 45–90 operator minutes plus at most two minutes for native tests; optional paired lane at most 20 minutes of bounded local execution for baseline/success arms, plus up to two minutes per fault case. Zero provider tokens/spend. Report actual costs separately.

## Phase Completion Checklist

Record separate native test, fake-path and measurement dispositions in the index before marking Task 2 complete.
