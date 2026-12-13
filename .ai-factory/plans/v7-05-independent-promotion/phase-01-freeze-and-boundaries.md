# Phase 1: Freeze and boundaries

Plan: [index.md](index.md)  
Tasks: 1–2  
Depends on: committed v7-03 and v7-04 dispositions; no eligible candidate is required for the audit.

## Objective

Identify the product owners and prove that the internal freeze/validation procedure rejects altered inputs without treating worktree separation as an OS security boundary.

## Current-Code Evidence

| Path | Symbols / checks | Reuse and limit |
|---|---|---|
| `src/lean_weave/benchmark/conditions.py` | `canonical_digest`, `source_tree_digest`, `verifier_conditions`, `config_conditions`, `capture_arm_conditions` | Reuse captured conditions where available. The source pathspec omits `tests/`, the verifier summary omits oracle bytes, and config conditions are not exact external file identity. |
| `src/lean_weave/workflow/session.py` | `FeatureSession._validate_operator_config_path`, `_authority_digest`, `_build_approval` | Feature execution uses external operator config and a bounded approval snapshot. Authority is scoped to a feature, not candidate promotion. |
| `src/lean_weave/worktree/manager.py`, `src/lean_weave/verify/process.py` | `WorktreeManager`, `IsolationBackend` | Worktrees split checkouts/state; check isolation must be separately established. Neither is evidence that arbitrary same-user code cannot access operator files. |
| `tests/retrieval_dependencies/dev_baseline.json`, `tests/retrieval_dependencies/dev_cases.py` | Committed native development baseline and cases | Representative real repository artifacts for audit, never a secret or held-aside cohort. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `.ai-factory/plans/v7-05-independent-promotion/index.md` | Modify during execution | Record sanitized audit findings, outcomes and progress. |

No product or test source changes. Use a fresh scratch directory under `/tmp/opencode` for synthetic fixtures and shadow copies; no real operator configuration or existing worktree is required.

## Task 1: Confirm admission and ownership

### Intent

Prove which prior disposition is available and prevent a NO-GO closeout from being counted as a successful candidate run.

### Implementation Steps

1. Capture `git show -s --format='%H %T %s' HEAD` and `git status --short --untracked-files=all`. Set `inspected` to the full `Inspected HEAD` in the index. Compare committed and local changes separately on `src`, `tests`, `benchmarks`, `pyproject.toml`, `uv.lock`, `.ai-factory/config.yaml`, `.ai-factory/RULES.md`, `.ai-factory/adr`, and the two prerequisite directories: use `git diff --name-status "$inspected" HEAD -- <paths>`, `git diff --name-status HEAD -- <paths>`, and the scoped status (which also sees untracked inputs). Verify the actual files the checks will consume match the reviewed checkout. A failed observation or dirty bound input is `INCOMPLETE`. A clean but different HEAD requires recording the commit/tree and why the changed paths do or do not affect this audit. Stop for refinement if changes affect ownership, an acceptance gate, a verification input or a prerequisite disposition. Never switch branches to force agreement.
2. Pin the observed full commit in `run_head`. For each of `.ai-factory/plans/v7-03-optimization-lab/index.md` and `.ai-factory/plans/v7-04-intelligence-compilation/index.md`, read `git show "$run_head:$path"`, obtain its blob ID with `git rev-parse "$run_head:$path"`, its blob SHA-256 by passing the exact successful `git show` output to `sha256sum`, and the last path-changing commit with `git log -1 --format=%H "$run_head" -- "$path"`. Record these separately from the audit revision named **inside** each closeout. Do not hash an empty stream after a failed `git show`. Label referenced but unopened external receipts as reported evidence.
3. Record `NO CANDIDATE` and `NO CHANGE` for this audit if no admissible candidate exists. If a new, separately authorized candidate appears, stop the audit's candidate lane and seek approved refinement rather than extending the run.

### Required Interfaces and Contracts

Input: commit/tree, bounded clean source scope, committed dependency dispositions. Output: `NO CANDIDATE`, or `ADMISSION REQUIRES REFINEMENT` with a bounded owner/gap reference. Dirty unrelated paths are not evidence inputs. Dirty, unobserved, or drifted bound paths invalidate the audit binding. `NO CANDIDATE` creates no candidate receipt and authorizes no dispatch.

### Requirement Evidence

Original Request decision gate and single-ownership policy, v7-03 intake and v7-04 closeout, ADR-001/002/004/005; see the first two reconciliation rows in the index.

### Error Handling and Logging

Record DEBUG revision, plan IDs, artifact digests, and admission outcome; WARN on drift, missing inputs or failed observation. Do not log task content, config bytes, absolute private paths, review tokens, or secrets.

### Tests

Manual offline checks: compare both committed dispositions to the inspected tree; substitute a synthetic `verified_skip` with zero paired cells and verify it is ineligible. Exercise the drift decision with a clean-but-different simulated revision affecting a verifier input, and a different revision containing documentation outside the bound scope. Expect `INCOMPLETE` pending refinement for the former and a recorded scope comparison before proceeding for the latter. Record exact command exit statuses. No provider or fixture workflow launch.

### Acceptance Criteria

Both prerequisite dispositions and their limitations are traceable. A skip cannot qualify for approval, even when all audit checks pass.

### Verification

Expected on inspected HEAD: v7-03 `verified_skip`, zero scheduled/matched pairs; v7-04 `REUSE EXISTING` and runtime NO-GO. The audit advances with zero eligible candidates.

## Task 2: Exercise freeze and tamper refusal

### Intent

Define the minimum operator-owned binding and demonstrate byte-level staleness and role isolation using scratch inputs.

### Implementation Steps

1. Future real use only: before candidate search or tuning, the operator freezes the baseline arm, development/validation split, validation task and oracle bytes, mandatory checks and thresholds, schedule, and evaluation budget in the **baseline freeze** below. Record its exact digest immediately through the separate operator channel. Development and validation case IDs and substantive tasks/inputs must be disjoint; a product code revision may be shared if the task itself is distinct. Aliases and known leaks invalidate the set. Candidate generation receives development cases only.
2. After selection on development evidence, freeze the candidate arm and allowed difference in a **candidate freeze** that references the already pinned baseline digest. Record the second digest **before** opening held-aside inputs to the runner. Recompare both records to their respective earlier pins; recomputing a candidate digest cannot legitimize a changed baseline. Record a one-time claim by the baseline/held-aside digest before opening it; a partial or failed evaluation consumes the set. A retry or later candidate requires fresh held-aside cases. Keep both records in the operator-controlled location outside all checkout/Git/worktree/delivered paths. Use `sha256sum -- <file>` for exact file bytes and `git show -s --format='%H %T' <pinned-ref>` for source identity. Retain sorted relative paths and hashes of all copied tests, oracles and inputs. Approval cites both digests.
3. Future execution uses separate, clean disposable task roots, state dirs, journals and cache scopes for each scheduled arm. Freeze common provider/model/runtime, dependency lock, effective configs, approved write/check scopes, budget caps and verifier independently of either arm. Keep production config, evidence fixtures and the sole approval channel out of candidate permissions, including visibility of validation oracles. A trusted operator/runner stages only the needed task input into each arm; never let candidate-controlled commands write protected roots or the final observations.
4. Verify bounds and file type/containment before staging. Recompute freeze and input identities before evaluation and after completion, and again before activation; use a pinned artifact/copy in the trusted domain, not a candidate path after a hash check. Preserve protected state and inputs if any check fails. Do not run candidate-origin code or new checks if the operator cannot demonstrate a permission boundary protecting the production policy, oracles and evidence from it. Mode `0700` alone does not isolate same-UID processes; if proposals have the operator's unrestricted permissions or holdout access, the arm is ineligible. Plan execution itself does not launch a candidate or change filesystem permissions outside scratch.

### Required Interfaces and Contracts

Two linked manual records, not a product API or journal:

- `format = internal-promotion-baseline-v1`; `baseline_freeze_id` is the SHA-256 of exact baseline bytes. Fields: baseline arm; task IDs and task/source/input hashes; development/validation split, evaluation fixture/oracle hashes; case order and allowed pairing; required anchors, checks and quality rubric; runtime/lock/model identities; cap, pricing/valuation, confidence and break-even parameters from Phase 2.
- `format = internal-promotion-freeze-v1`; candidate `freeze_id` is the SHA-256 of its exact bytes. Fields: `baseline_freeze_id`, candidate arm and the exact approved delta. It cannot redefine baseline fields. Phase 2 and Phase 3 carry both identities.
- Per arm: exact product commit and tree, clean-path observations, lock digest, raw config digest and resolved effective settings/digest, approved write/check authority projection including isolation, fixture scope and arm ID. Allowed baseline/candidate deltas are listed by exact setting and before/after values. For this config-only reuse route, both arms use identical trusted executable/source; any undeclared effective delta, including defaults changed by a runtime version bump, invalidates the packet.
- One frozen case/arm key per scheduled run; retries internal to a run never replace rows. Output: `binding-match` or `refused` with one of `missing`, `stale`, `scope`, `leakage`, `unauthorized-delta`. No automatic re-freeze over mismatches. No runtime input is authorized by an evidence packet.

### Requirement Evidence

Original Request items 1, 2, 6; ADR-004, rules on approval/secrets, and v7-03 freeze behavior. Current development fixtures establish a representative positive match, not held-aside evidence.

### Error Handling and Logging

Record DEBUG safe role, arm/case aliases and digest match; WARN on refusal. No secret-bearing config, raw request, oracle contents, review token, unredacted diagnostic or private path in the plan.

### Tests

Run:

```sh
timeout 120s env -u DEEPSEEK_API_KEY uv run --offline --no-sync pytest -q -m 'not network' \
  tests/workflow/test_session.py::test_operator_config_inside_checkout_refused \
  tests/workflow/test_session.py::test_scoped_config_requires_a_canonical_regular_file \
  tests/integration/test_control.py::test_stale_digest_wrong_token_and_tampering_never_continue \
  tests/retrieval_dependencies/test_dev_eval.py::test_frozen_baseline_matches_live_suite_when_present
```

In scratch, bind an unchanged copy of `dev_baseline.json` plus `dev_cases.py`, two synthetic config versions and distinct development/validation inputs. Verify both original pins first. Mutate separately a config byte, copied case, expected anchor/oracle, or freeze record. In one control, alter the baseline, update the candidate's baseline reference, and recompute the candidate digest; the earlier operator baseline pin must still cause refusal, even with an otherwise internally consistent pair. Verify a deliberately reused case is rejected and a synthetic proposal's permitted write list cannot include the control roots. Confirm that same-UID access with no isolation is refused by the procedure rather than reading a real operator file. These are manual acceptance cases, not proof of a production sandbox.

### Acceptance Criteria

Untampered scratch inputs match; each tampering, stale config, overlap and unisolated-host case refuses before evaluation or activation. Existing checks pass with no skips; the committed baseline check must exercise the real fixture.

### Verification

Record positive and negative results and evidence class; verify only the plan's index is written in the repository. Expected: no candidate registration, state change, or activation.

## Phase Risks and Mitigations

- Same operator can know both sets; the claim is internal held-aside testing with separated tasks and privileges, never independent blinding or defense against a dishonest operator.
- Reverting this audit removes its index entries with operator approval and leaves existing evidence and configuration untouched. Scratch inputs can be discarded individually; no broad cleanup.
- Overhead estimate: 120 seconds automated plus 15–30 operator minutes; zero provider calls, zero added workflow tokens, zero provider spend. Operator time is a cost; any authoring/tool tokens are unmeasured.

## Phase Completion Checklist

- Both tasks meet acceptance; record exact commands, counts and any skips as incomplete.
- Update only the verified tasks in `index.md`.
