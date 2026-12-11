# Phase 1: Bind the candidate and verify the caller gap

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: current HEAD; V5-03, V5-04 and V5-05 recorded dispositions; installed project `.venv`

## Objective

Confirm which existing callers need freshness and which planned consumers never shipped. Freeze the comparison before attempting any optimization.

## Current-Code Evidence

| Path | Symbols and significance |
|---|---|
| `src/lean_weave/knowledge/projection.py`, `src/lean_weave/knowledge/extraction.py` | `project_record`, `require_current`, `project_hit`, `extract_evidence`: use a live checked scope; no durable task-context or documentation output. |
| `src/lean_weave/knowledge/store.py` | `KnowledgeStore.query` and `refresh` use an exact `FactSelector` and re-extract the checked scope. `changed=True` means a committed write. |
| `src/lean_weave/knowledge/contracts.py`, `src/lean_weave/context/policy.py` | `AdrReference` is syntax-checked citation data; `.ai-factory/` is protected. An ADR pin cannot replace live `SourceEvidence`. |
| `src/lean_weave/workflow/session.py`, `src/lean_weave/integration/service.py`, `src/lean_weave/workflow/context_lifecycle.py` | `FeatureSession`, `FeatureService`, `WorkflowContextAdapter`: existing authorities and default/opt-in routes. |
| `tests/knowledge/test_retrieval_compat.py`, `tests/knowledge/test_store.py` | Default/opt-in workflow tripwire and real `render.py` import with test-file drift. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v5-06-knowledge-maintenance/index.md` | Update Task 1 and record binding and caller result under `Execution Outcome`. |
| `$AUDIT/binding.json` | Create outside checkout; freeze comparison inputs and permitted outcomes. `$AUDIT` is one new owner-only `mktemp -d /tmp/opencode/lw-v506.XXXXXX` directory for all phases. |

## Task 1: Confirm the caller gap before runtime edits

### Intent

Establish whether stale authority or unmet local latency has a concrete caller. Carry V5-03/04/05 as completed decisions, including their limitations.

### Implementation Steps

1. Bind the trusted checkout using `git rev-parse HEAD 'HEAD^{tree}'`, `git --no-optional-locks status --porcelain=v1 --untracked-files=all`, and `git grep -n -E 'lean_weave\.knowledge|KnowledgeStore|extract_evidence' HEAD -- src tests benchmarks`. Require the audited commit/tree and a clean tracked worktree at the initial bind. Allow the four plan files as the only untracked planning artifacts; later plan progress edits are outside the runtime input manifest. Make an ordered SHA-256 manifest of tracked `src/`, `tests/`, `benchmarks/`, `pyproject.toml`, `uv.lock`, the fixed ADR-002 file, and `docs/integration-api.md` / `docs/context-packing.md` (the authored V5-05 references). Hash the actual local bytes, check regular files and containment in the audited root, and compare raw input bytes with the pinned Git blobs; on drift refuse to claim a matched replay. Record branch, checkout identity privately, commit/tree, Python, SQLite, pytest, and `importlib.metadata` versions for Lean Weave and its installed runtime dependencies (use `pyproject.toml`; record an absent optional dependency explicitly if used by a control). Recheck the manifest and runtime tuple at each phase boundary, including after the timed runs. HEAD alone is not a worktree revision.
2. Use the real `render_system` slice (`src/lean_weave/context/render.py`, `src/lean_weave/context/models.py`, and `tests/code_index/test_identity.py` copied by `test_real_render_static_import_and_unrelated_test_drift`). Verify a current declaration, a current direct static import, and the prior-observation path through the existing APIs and regressions. Use the V5-05 guide-plus-extraction path for the Human Docs/LLM view comparison. Record an actual failed caller action and its required result, or `no_unmet_caller`; absence of a combined API or cached file is insufficient.
3. Bind case/arm IDs and the digest of the frozen fixture/mutation recipes in `binding.json`. After creating the scratch fixtures, Phase 2 records a separate fixture preimage manifest, the probe digest and its expectation/control digest in `mutation.json`. Phase 3 validates both receipts and rematerializes the pinned preimages; it may not silently replace Phase 2's fixtures or expected values. For ADR-002, pin the fixed path, audited full commit OID, exact Markdown heading and raw digest from the trusted source checkout. The historical read uses that checkout’s object database; the copied file in the fixture supplies a separate live-edit control. Neither proof scope nor prompts admit the ADR.

### Required Interfaces and Contracts

`binding.json` is an audit artifact only: `head`, `tree`, `lock_sha256`, `input_sha256` (repo-relative path → raw digest), `runtime`, `recipe_sha256`, `cases`, `arms`, `adr_pin`, `caller_result` (`no_unmet_caller`, `witness`, or `indeterminate`) and `reason_code`. `witness` also requires a named supported entry point, expected/observed result and a bounded reproduction. Store selectors never enumerate, infer test behavior, or make a retained digest proof of current data. No schema or API changes.

### Requirement Evidence

Original Request goal and decision gate; V5-03 exact observation lifecycle, V5-04 and V5-05 outcomes; ADR-002/004/005 and project rules. Existing source evidence, operator-authored docs, and absent generated projections require different dispositions.

### Error Handling and Logging

Missing `.venv`, dirty inputs, blocked test, or missing fixture is `indeterminate`, never a capability pass. Record safe fixed reason codes and counts at DEBUG; preserve failure/timeout locally without logging source bodies, owner IDs, payloads, or unrestricted stderr.

### Tests and Verification

Run from repository root with an already provisioned `.venv` and the existing offline pytest rules; do not sync dependencies:

```sh
timeout 120s .venv/bin/python -B -m pytest -p no:cacheprovider --basetemp "$AUDIT/pytest-phase01" \
  tests/knowledge/test_store.py::test_real_render_static_import_and_unrelated_test_drift \
  tests/knowledge/test_retrieval_compat.py::test_default_and_opt_in_workflows_never_invoke_projection \
  tests/knowledge/test_contracts.py::test_adr_reference_syntax_is_enforced \
  tests/integration/test_scope.py::test_read_queries_never_scan_git_or_write_checkpoints
```

### Acceptance Criteria

Bind every subsequent comparison to named inputs and either a concrete witness or `no_unmet_caller`. A reproducible correctness failure blocks the audit verdict; it does not authorize a product edit in this bundle.

## Rollback, Risk and Cost

Keep all scratch inputs under `$AUDIT`; abandon an incomplete directory and rerun in a new one. Record receipts by digest rather than copying source. No branch, source, policy, or package changes to undo. Estimated execution-agent context: 3–5k tokens; provider calls/cost: 0 / $0; local lane cap: 120 seconds.

## Phase Completion Checklist

- Current inputs, caller disposition, case list, and command results are recorded.
- Task 1 is updated in `index.md` only after verification.
