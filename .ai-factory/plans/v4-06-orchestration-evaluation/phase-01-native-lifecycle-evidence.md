# Phase 1: Measure native lifecycle and contention

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: completed V4-03 and V4-04; V4-05 disposition recorded

## Objective

Establish where the minimal driver already owns a lifecycle and where the caller must remain responsible. Distinguish a route/checkpoint that survives process death from a job that progresses with no live caller.

## Current-Code Evidence

| Path | Contract and authority |
|---|---|
| `src/lean_weave/schemas/models.py`, `src/lean_weave/workflow/stages.py` | `TRANSITIONS` and `ready_task` select legal transitions and the first dependency-ready task; an active task resumes first. This is intra-feature ordering, not a cross-feature queue or concurrent same-worktree task execution. |
| `src/lean_weave/integration/service.py`, `src/lean_weave/integration/contracts.py` | Synchronous v1 `FeatureService.start(StartRequest) -> StartResult`; same key and normalized request resolves the same route, changed request conflicts; `busy` is retryable contention, not an enqueue receipt. `review_challenge`, `decide_review`, `resume`, `cancel`, `status` and `result` retain their existing permission and projection contracts. |
| `src/lean_weave/workflow/session.py`, `src/lean_weave/worktree/manager.py`, `src/lean_weave/worktree/registry.py` | `FeatureSession` runs under the existing per-feature lease; the manager owns worktree/routing identity and allocation contention. Separate admitted features can run from separate callers in separate worktrees. |
| `src/lean_weave/workflow/state.py`, `src/lean_weave/workflow/orchestrator.py`, `src/lean_weave/workflow/lifecycle.py` | `JsonCheckpointStore` persists `FeatureState` and `ControlRecord`; the driver owns effect reconciliation, and the existing gate binds approval to current evidence and expiry. A human authorizes review; cancellation intent is not terminal settlement. |
| `src/lean_weave/workflow/budget.py`, `src/lean_weave/providers/deepseek.py`, `src/lean_weave/metrics/jsonl.py` | Native round admission, gateway attempt reservation, and journal settlement are distinct; preserve uncertain charges and avoid replay. |
| `src/lean_weave/adapters/mcp/server.py` | Separate nonblocking one-slot execution, inspection and cancel lanes; saturation is `busy`, with no durable queue. The independent Python callers below do not measure MCP throughput. |

Static complexity baseline: the schema transition table has nine entries (six normal edges, one legacy resume entry, and pause/exhaustion entries handled explicitly by the driver); `_drive` dispatches four active stages. These counts describe current control structure, not nine live branches or a graph benchmark. `requeue` is a stage transition, not a job backlog.

## Files to Change

Update this phase's evidence and the Task 1 checkbox in `index.md` when verified. Runtime, existing tests, datasets and configuration are read-only. A newly reproduced invariant failure becomes a separate regression proposal, with the implicated path and failing selector recorded here; it does not authorize any runtime edit.

## Task 1: Verify native lifecycle and locate the unattended gap

### Implementation Steps

1. Record reviewed commit, tracked source delta, installed Python/pytest versions, isolation and commands. Rebaseline if executable inputs changed. Reuse `.venv/bin/python` under a read-only checkout, private writable scratch root, cleared environment and isolated network/PID namespaces. Do not load a real provider credential.
2. Verify the matrix through existing test receipts and the parallel probe below; use the Phase 3 receipt policy to decide whether a replay is needed. For each case record fixture, owner, transition/outcome, sends and effects (or unavailable), wall time, and pass/fail/skip. Backpressure evidence is admission/refusal and explicit retry behavior. The probe measures caller-to-first-plan latency; HEAD has no queue latency metric.
3. Record the unattended distinction: auto mode can run headlessly under pre-existing trusted grants while an execution process lives; review pauses for a human. A pre-allocation `busy` request has no admitted route; a ready route without a checkpoint is inspect-only through `FeatureService`, and an eligible saved checkpoint still has no automatic dispatcher. A positive durability requirement must name which event must happen without a resubmission or resume, and within what time.

### Offline Matrix and Verification

Run from the repository root with the pre-existing uv environment (`.venv`) and Bubblewrap. This wrapper mirrors the receipt's mount and environment policy. If these prerequisites are unavailable, record `UNVERIFIED` for the affected replay; do not sync packages or fall back to a non-isolated run.

```sh
audit_python() {
  limit=$1
  shift
  # Mount the uv Python directory, including the version alias used by .venv.
  runtime_root=$(dirname "$(dirname "$(dirname "$(readlink -f .venv/bin/python)")")")
  bwrap --unshare-net --unshare-pid --die-with-parent --clearenv \
    --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/lib /lib \
    --symlink usr/lib /lib64 --ro-bind /etc /etc --proc /proc --dev /dev \
    --tmpfs /tmp --dir /tmp/opencode --dir /tmp/home \
    --ro-bind "$PWD" "$PWD" --ro-bind "$runtime_root" "$runtime_root" \
    --chdir "$PWD" --setenv HOME /tmp/home --setenv TMPDIR /tmp/opencode \
    --setenv PATH /usr/bin:/bin --setenv LC_ALL C.UTF-8 \
    --setenv PYTHONDONTWRITEBYTECODE 1 \
    /usr/bin/timeout "$limit" .venv/bin/python "$@"
}

audit_python 180s -m pytest -o addopts= -p no:cacheprovider -q -rs --durations=8 \
  tests/integration/test_start.py tests/integration/test_control.py \
  tests/worktree/test_manager.py tests/workflow/test_orchestrator.py \
  tests/cli/test_feature_recovery_e2e.py \
  tests/adapters/mcp/test_stdio.py::test_busy_status_cancel_matrix_and_same_key_replay \
  tests/adapters/mcp/test_stdio.py::test_hard_kill_and_keyed_reconnect_do_not_dispatch
```

| Workload | Fixture/assertion and required behavior |
|---|---|
| Admission contention, keyed replay | `test_allocation_contention_before_admission_is_busy`: no route/worktree/sends. `test_competing_starts_launch_at_most_one_workflow`: one worktree and one scripted execution across two callers; reusing the key settles lookup, not a new dispatch. |
| Branching and retry | `test_ready_task_and_failed_dependencies`, `test_retry_repairs_only_the_attributed_task`, `test_retry_cap_and_ambiguous_diagnostics_fail_closed`, and the checked-in `verify_then_repair` fixture via the Phase 3 parity lane. Inspect `ready_task`: failed prerequisite does not make dependent work ready; do not claim arbitrary conditional DAG or parallel tasks from a retry branch. |
| Review | `test_concurrent_approvals_consume_the_gate_once`, `test_review_gate_expiry_boundary_and_zero_effect_refusal`, plus accepted-review/expiry coverage in `test_orchestrator.py`. No implementation send or write on refusal. |
| Lost reply after admitted execution | `test_crash_after_admission_reports_uncertainty_and_same_key_recovers` raises after the original `FeatureSession.start` returns. Same-key lookup reports the original successful route; this simulates a lost response, not a process death before dispatch. |
| Ready route without a checkpoint | `test_ready_route_without_checkpoint_replays_as_unavailable` deletes the checkpoint of a scratch feature to exercise the persisted shape. Replay yields `duplicate` with `unavailable` / `state_unavailable` and `next_action=inspect`; `FeatureService.resume` returns the read-only status when no envelope exists. No proof of crash timing is inferred from this fixture. |
| Active child kill, uncertain effect, and cancel | The named MCP hard-kill test kills the child after one scripted planning send and checks the same route, same checkpoint bytes and no redispatch on reconnect. `test_post_edit_failure_blocks_cli_to_service_recovery` exercises the effect boundary. Preserve guard/reservation on uncertainty; distinguish active intent from idle terminal cancel. |
| Parallel callers | Run the probe below. Expect two first planning calls in flight together, distinct worktrees and IDs, two synthetic calls per feature, successful results and unchanged source HEAD/status. The no-patch scripts do not prove concurrent patching or edit throughput. |

```sh
audit_python 40s - <<'PY'
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, Event
from time import monotonic

sys.path[:0] = ["tests", "src"]
from integration.support import (
    final_response, git, make_config, make_parser, make_repo, plan_response,
)
from lean_weave.integration import FeatureService, WorkspaceScope
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.worktree.manager import WorktreeManager


class ProbeProvider(MockLLMProvider):
    def __init__(self, entered, rendezvous):
        super().__init__([plan_response(), final_response()])
        self.entered = entered
        self.rendezvous = rendezvous
        self.first_plan_at = None

    def complete(self, request):
        if not self.requests:
            self.first_plan_at = monotonic()
            self.entered.set()
            self.rendezvous.wait(timeout=5)
        return super().complete(request)


def run_trial(root):
    root.mkdir()
    repo = make_repo(root)
    original = git(repo, "rev-parse", "HEAD")
    config = make_config(root, make_parser(root))
    first_entered = Event()
    rendezvous = Barrier(2)
    providers = [ProbeProvider(first_entered, rendezvous), ProbeProvider(Event(), rendezvous)]

    def invoke(index):
        started = monotonic()
        provider = providers[index]
        scope = WorkspaceScope(repo, frozenset({"start_auto", "read"}), config)
        service = FeatureService(scope, llm_provider=provider)
        result = service.start({
            "description": "edit a",
            "mode": "auto",
            "idempotency_key": str(index) * 16,
        })
        assert provider.first_plan_at is not None
        first_plan_ms = round((provider.first_plan_at - started) * 1000)
        result_ms = round((monotonic() - started) * 1000)
        return result, first_plan_ms, result_ms

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(invoke, 0)
        assert first_entered.wait(timeout=5), "first plan did not start"
        second = pool.submit(invoke, 1)
        results = [future.result(timeout=12) for future in (first, second)]
    assert all(
        result.disposition == "started" and result.feature.status == "success"
        for result, _, _ in results
    )
    ids = {result.feature.feature_id for result, _, _ in results}
    manager = WorktreeManager(repo)
    assert len(ids) == len({manager.lookup(feature_id).worktree_root for feature_id in ids}) == 2
    assert [len(provider.requests) for provider in providers] == [2, 2]
    assert git(repo, "rev-parse", "HEAD") == original and git(repo, "status", "--porcelain") == ""
    print(f"overlap=true first_plan_ms={[entry for _, entry, _ in results]} "
          f"result_ms={[elapsed for _, _, elapsed in results]} calls=[2, 2]", flush=True)


with TemporaryDirectory() as scratch:
    for index in range(3):
        run_trial(Path(scratch) / str(index))
PY
```

### Planning-Time Receipt

On `cfc239be58a016dccbb9d5c7dc65b9ab33fa67fc`, CPython 3.12.14, pytest 9.2.0, optional `mcp` 2.3.0, read-only Bubblewrap checkout, private tmpfs, no network, no live credential: **110 tests passed in 28.23 s**, no skips. The active contention/cancel MCP case took 1.73 s and hard-kill/reconnect 1.70 s in pytest call time. The same-origin probe overlapped two planning calls in **3/3 trials**, with two distinct routes and unchanged source. Caller-to-first-plan milliseconds `[A, B]`: `[171,184]`, `[167,174]`, `[185,170]`; elapsed-to-return milliseconds: `[389,218]`, `[378,209]`, `[393,208]`. Each caller made two scripted provider calls. These are local fixture observations, not throughput or latency promises. No worker was measured.

Refinement replay on the same revision: the saved wrapper and probe reproduced planning overlap in **3/3** fresh trials. The two targeted lost-reply and missing-checkpoint tests passed in **0.98 s**; they are repeats from the 110-test lane, not additional coverage.

### Implementation Closeout Record (Task 1)

Verified against the planning-time receipt at closeout:

- **Reviewed commit:** `cfc239be58a016dccbb9d5c7dc65b9ab33fa67fc` (`docs(v4): record Herdr runtime adapter NO-GO audit`), identical to the audited revision.
- **Tracked source delta:** none. The only working-tree entry is the untracked `v4-06-orchestration-evaluation/` plan bundle, so production files, selected tests and helpers/fixtures are unchanged.
- **Executable inputs:** CPython 3.12.14, pytest 9.2.0, optional `mcp` 2.3.0; `uv.lock` unchanged; `/usr/bin/bwrap` present for the documented read-only, private-namespace wrapper. These match the receipt.
- **Receipt decision:** **reused**, not replayed, under the Phase 3 receipt policy. The native invariant matrix and the 3/3 same-origin planning-overlap probe remain bound to the same revision and inputs. The probe was not rerun.
- **Matrix outcome:** the native invariants hold. The absent behavior is only no-caller dispatch: a pre-allocation `busy` leaves no route, a ready route without a checkpoint is inspect-only, and an eligible checkpoint still needs explicit resume. No durable worker requirement was established, and a worker would not authorize a pending review or make an uncertain side effect safe to repeat.

### Failure Behavior, Acceptance, and Rollback

- Log DEBUG case ID, fixed status/reason, synthetic counts, elapsed time and authority owner; WARN on environmental block, mismatch or timeout. Do not retain request text, checkpoint payloads, paths from receipts, approvals or prompts. Treat missing measurements as unavailable.
- Pass when the native invariants hold and the matrix identifies exactly what no-caller behavior is absent. A failure requires an exact reproduction and affected authority path. Never relabel failure as a worker requirement or a missing skip as pass.
- On failure or timeout, tear down only sandbox-owned processes and private scratch state. Revert only new audit text if no receipt can be retained; no product-state rollback.
- Incremental model tokens/sends: **0**. Existing scripts provide synthetic counters only. Provider cost: **$0**; allow two bounded local lanes including the probe and a short source review.
