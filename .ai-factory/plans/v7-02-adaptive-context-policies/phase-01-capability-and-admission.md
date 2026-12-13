# Phase 1: Capability and evidence admission

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: completed V7-01 audit; committed V2 retrieval/packing and V5/V6 APIs.

## Objective

Identify a decision that differs from the existing stage policy and could preserve all gates. Freeze the fixed comparison and the evidence that is eligible for the study.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `src/lean_weave/workflow/context_lifecycle.py` | `prepare_plan`, `prepare_tool_stage`, `_read`, `_blockers` | Fixed L0 planning, L1 implementation/attributed retry, explicit bounded L2 reads, typed previous-failure attribution. |
| `src/lean_weave/context/packer.py`, `src/lean_weave/context/packing_models.py` | `compose_scoped`, `open_scoped`, `expand`, `prepare_expansion_delivery`; `PackRequest`, `PackResult`, `RequiredEdge`, `DependencyCoverageSummary` | Existing units, budgets, scope and revision checks are the only delivery authorities. `ready` alone does not prove complete closure. |
| `tests/workflow/test_context_expansion.py` | `test_retry_expansion_is_limited_to_attributed_paths`, `test_enabled_read_stages_forced_root_without_promoting_dependencies` | Native retry and guarded-round controls exercise a different path from a reduced test-local `required_only` pack. |
| `src/lean_weave/context/stage_package.py`, `.ai-factory/plans/v6-01-stage-context-compiler/index.md` | Strict stage package contract; native retention NO-GO | Checked closure is available; no reason to reactivate stage packages. |
| `tests/retrieval_dependencies/dev_cases.py`, `tests/retrieval_dependencies/test_dev_eval.py` | `DEV_CASES`, frozen baseline and development gates | Known development cases, not blind evidence. |
| `.ai-factory/plans/v7-01-economic-baseline/index.md`, `tests/benchmarks/test_workflow_matrix.py` | Completed audit receipts; `test_whole_task_evidence_reconciles_frozen_controls` | Reuse native/scripted evidence accounting and the whole-scenario denominator. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `$EVIDENCE/admission.json` | Create externally | HEAD/tree, lock and test digests, owner map, supported cases, dispositions, fixed comparator and observed decision differences. |
| `.ai-factory/plans/v7-02-adaptive-context-policies/index.md` | Update during execution | Task 1 progress and receipt digest. |

## Task 1: Confirm overlap and freeze fixed comparator

### Intent

Eliminate redundant runtime work and prevent a deliberately weak baseline.

### Implementation Steps

1. Use the installed `.venv`. Run `umask 077; EVIDENCE="$(mktemp -d /tmp/opencode/lw-v702.XXXXXX)"` and stop if creation failed. Export `EVIDENCE`, create its `tmp` and `cache` directories, set `TMPDIR` and `XDG_CACHE_HOME` to them, unset `DEEPSEEK_API_KEY`, and set `PYTHONDONTWRITEBYTECODE=1`. Use disposable fixture trees. Require a clean tracked source/test baseline or record `blocked:source_drift` without changing it.
2. Verify the owners in the index against committed source and run the existing tests below. Read V7-01’s verified disposition and note that real billed economics are unavailable there. Reuse V5 live reproof only if already supplied by the caller; a stored fact, stale record or inferred relationship does not establish confidence.
3. Use three pre-decision probe classes: `none`, `mandatory_or_explicit`, and `scheduled_optional`. Freeze `fixed_explicit` (try both probe classes when admitted) and `fixed_required` (try only `mandatory_or_explicit`), with L0 for map-only planning and L1 for source-required work in both. A verified repair diagnostic does not relabel a probe after the fact; keep inputs, scope, envelope, proof checks and budgets identical between arms. Any explicitly requested workflow read retains its normal behavior. Never give the adaptive arm scorer labels or a selector unavailable to the fixed arms. Record core mode separately from the fallback-capable benchmark variant.
4. Replay the native repair path using the fixture and `prepare_tool_stage(stage="retry", ...)` in `test_retry_expansion_is_limited_to_attributed_paths`: compare the initial native L1 and a permitted read through its guarded round as exercised by `test_enabled_read_stages_forced_root_without_promoting_dependencies`. Capture typed outcome and current fragment path/digest/interval, then replay matched strict packing for the proposed gap. Likewise check a wrong-first-definition anchor with an exact `SymbolSelector` and a pinned edge with `RequiredEdge`. Native L1 includes ranked optional units that `required_only=True` can discard; a gap that exists only in the reduced projection is already covered.
5. Record a concrete difference involving work the existing paths would actually perform or evidence they would miss. A synthetic repeat or a scheduled optional probe avoided by `fixed_required` at equal quality does not qualify on its own. Record `pilot_eligible` only if a matched case or set of cases leaves a plausible advantage over both fixed arms while keeping mandatory proof. Record `already_covered` if an existing path or eligible fixed arm supplies the same result with no more work; `no_go` if only a weaker scope/proof policy could differ; `blocked` for incomplete or failed mandatory controls. For any non-eligible result, follow the disposition rules in Task 4 instead of creating a pilot.

### Required Interfaces and Contracts

- Receipt keys: `head`, `tree`, `lock_sha256`, `test_sha256`, `fixed_policy`, `case_ids`, `native_control_outcomes`, `observed_differences`, `status`, `reason`. `status`: `pilot_eligible`, `already_covered`, `no_go`, or `blocked`. Keep evidence paths external; persist no product state.
- The overlap map covers workflow authority, client adapters, V5 proof, V6 packages, context policy, and telemetry. Upstream coding-agent choices can provide caller requests only; they do not determine authority or count as Lean Weave evidence.

### Requirement Evidence

Original Request work 1–5 and decision gate; ADR-001/002/004/005; `.ai-factory/RULES.md`; the V6-01 retention disposition and V7-01 audited denominator. Exercise L0 planning, required L1 editing, current-task retry, and explicit optional expansion before deciding if they differ.

### Error Handling and Logging

- DEBUG: case ID, arm class, typed outcome and comparable operations. INFO: owner confirmation and admission status. WARN: reason for a blocked or absent comparison. Never log source, task text, prompts, absolute workspace paths, or secrets.
- Red tests or mismatched controls block the candidate comparison. Distinguish observed overlap, no measurable study gap, and unavailable evidence.

### Tests

Run in the prepared environment:

```sh
.venv/bin/python -m pytest -q -p no:cacheprovider tests/context/test_packing_expansion.py tests/workflow/test_context_lifecycle.py tests/workflow/test_context_expansion.py tests/retrieval_dependencies/test_dev_eval.py tests/benchmarks/test_workflow_matrix.py::test_whole_task_evidence_reconciles_frozen_controls
```

Use existing `control_optional_expansion`, `relative_two_hop_chain`, and `budget_exhaustion_large_def` development evidence. Treat a benchmark pass as a scripted control.

### Acceptance Criteria

All owners and matched inputs are resolved; dependency/anchor gates pass unchanged. The receipt either demonstrates a safe, observable comparison gap or closes runtime work with a reason. An incomplete check is `blocked`, never a GO.

### Verification

Check the receipt digests against the admitted HEAD and tests, confirm `git diff --name-only` contains no product or formal release-tooling changes, and record the disposition in the plan index.

## Overhead and rollback

Estimated 1–2 minutes of local test execution plus 30 minutes of operator review; record actual wall/CPU separately. Zero provider calls, provider tokens, or provider charges by construction. On failure, discard the disposable study state by ceasing to use its directory; V1/fixed V2 remain selectable as before.

## Phase Risks and Mitigations

An existing no-change branch can make the proposed gap redundant. Measure that branch’s actual local work before claiming a difference.

## Phase Completion Checklist

Task 1 has a validated receipt or explicit blocker; update its checkbox only after a verified disposition.
