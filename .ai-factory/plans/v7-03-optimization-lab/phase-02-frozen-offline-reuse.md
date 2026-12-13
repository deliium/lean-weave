# Phase 2: Frozen offline reuse

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Task 1. Dispatch is conditional on `admitted_offline`; a sound non-admission takes the no-run branch.

## Objective

Specify the smallest reusable, fail-closed procedure for an isolated paired development screen. Verify readiness without dispatch when there is no candidate.

## Current-Code Evidence

| Path | Symbols / boundary |
|---|---|
| `src/lean_weave/benchmark/{models,runner}.py` | `WorkflowVariant`, `run_matrix`, `run_offline_arm`; built-in selectors, declared schedule, one isolated fixture per arm, native `FeatureSession`. The offline matrix has no aggregate deadline or early stop between its arms. |
| `src/lean_weave/benchmark/{fixtures,offline}.py` | `load_manifest`, `prepare_case`, `write_operator_config`, `ScriptedTransport`, `run_all_oracles`; scripted responses and fresh origins, not OS-level isolation. |
| `src/lean_weave/benchmark/conditions.py` | `canonical_digest`, `scenario_definition`, `config_conditions`, `verifier_conditions`, `capture_arm_conditions`; separately bind exact test/oracle bytes and enforce permitted config leaves. |
| `src/lean_weave/benchmark/compare.py` | `_axis_pair` rejects the derived `config.context_digest` change on `map`, `budget` and `cache`; `strategy` accepts it. Use a separate exact-leaf check on the full configs. |
| `src/lean_weave/code_index/identity.py`, `src/lean_weave/context_cache/service.py`, `docs/v4-execution-contracts.md` §2.5 | External cache identity and the existing private Linux isolation pattern. A fixture checkout alone does not isolate home/cache or networking. |
| `src/lean_weave/verify/process.py` | Verification starts a new process session. An ordinary timeout on the matrix process group is insufficient evidence that verifier descendants were stopped. |
| `tests/benchmarks/{test_workflow_matrix,test_regressions}.py`, `tests/retrieval_dependencies/test_dev_eval.py` | Repeat fingerprint, declared schedule, failure retention, comparability and mandatory coverage controls. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v7-03-optimization-lab/index.md` | During execution, record readiness or verified no-run plus relevant artifact hashes. |
| `$EVIDENCE/freeze.json`, `$EVIDENCE/started`, `$EVIDENCE/pair-NN-intent.json`, `$EVIDENCE/batch-NN.json`, `$EVIDENCE/run-status.json` | External only and only for an admitted offline run; no new tracked tool. `NN` is the one-based case position. The operator owns the claim, intents, and trusted status; benchmark output is evidence only. |

## Task 2: Freeze and verify bounded offline reuse

### Intent

Use the installed benchmark for actual execution while containing inputs, effects and total cost. A missing isolation or verification primitive blocks the run rather than adding a replacement.

### Implementation Steps

1. **Non-admission:** record `verified_skip` with the Task 1 reason. Inspect the manifest and freeze contracts below and walk the tamper controls with fictitious metadata or existing documented evidence only. Do not create a run claim, rerun the V7-01 matrix as a demonstration, or mint candidate receipts.
2. **Admitted:** use a new owner-only `$EVIDENCE` under `/tmp/opencode` (`umask 077`, `mktemp -d`, verify ownership and no pre-existing child paths). Prepare a disposable no-local/no-alternates clone pinned to the audited commit and tree; no user caches, untracked files, existing worktrees, Git credentials/config, or product config are brought over. Recheck clean tracked inputs and assert benchmark imports resolve to that clone with the existing pinned interpreter and dependencies. If this cannot be done with available tools, stop; do not install. Inside the existing V4 Linux namespace pattern, mount the disposable source and interpreter/dependencies read-only; set no-network/private PID and filesystem, clear env, use private `HOME`, `TMPDIR`, `XDG_CACHE_HOME`, `XDG_CONFIG_HOME` and `XDG_STATE_HOME`, no credential variables, disable bytecode writes, mount only required runtime paths read-only and the new scratch/output paths writable. Do not mount the original checkout, `$HOME`, live state, or shared cache roots. Establish containment for the actual dispatch process, not just a standalone namespace probe; if mounts, child teardown, env or executable provenance cannot be checked, refuse to run.
3. Freeze the ordered case list `bug_fix`, `verify_then_repair`, `insufficient_context`, `budget_exhaustion`, one pair per case, one repetition, baseline then candidate (reverse pair order on even case positions by reversing the input `variants` list for that batch). Reuse `scenario_definition` for entries. Set `axis=strategy` for the existing comparator; constrain the treatment separately to one effective leaf and its frozen values. Candidate pairs use `v2` vs `v2-map-off` for `context.packing.map_tokens`, `v2` vs `v2-tight` for `context.packing.source_tokens`, or `v2` vs `v2-cache-cold` for `context.cache.enabled` (fresh cache only). Native `v1` vs fallback-capable `v2` is a strategy control, not strict V2. Park any proposal requiring another effective change or a quality proof the selected arms and available observation cannot furnish, including affirmative in-run workspace scope evidence for the negative controls.
4. In the same read-only input view, render effective operator configs with `write_operator_config` and hash the strict parsed `model_dump(mode="json")` through `config_conditions`. Compare the **full normalized parsed configs** per case for the exact allowlisted difference only; keep nested or incidental verifier, scope, dependency, limit, or fallback changes prohibited. Use the same sandbox mount paths when preflighting and dispatching so resolved config identities agree. Freeze all packaged fixture manifest, edit-script, tree and oracle bytes by exact canonical relative filename plus raw SHA-256. Also bind Git commit/tree, `uv.lock`, package/entry point, interpreter and dependency/runtime identities, explicit protected test files and any scorer bytes separately from `source_tree_digest`; the latter omits `tests/`. Store per-oracle byte hashes, since the verifier summary digest omits those bytes. No source checkout modification may occur between freeze and run.
5. Recompute the freeze in a fresh preflight directory; exact canonical IDs and ordered slots must agree, excluding only observations explicitly outside the freeze (timestamps, temp roots, generated feature IDs). Build metadata-only rows with the actual projected arm conditions and ordered schedule, then call existing `compare_runs` with `axis="strategy"` and explicit variants; require comparable conditions after checking the exact full-config diff. Synthetic row outcomes do not test quality. A comparator refusal, digest mismatch, unknown input, changed effective config, empty selector, unavailable oracle, or unobservable required protection blocks readiness. No benchmark fixture workflow may run in preflight.
6. Require the operator-held freeze digest; exclusively create `$EVIDENCE/started` with it and the candidate digest. Persist `$EVIDENCE/pair-NN-intent.json` exclusively **before** handing the pair to the existing runner; the intent gives the pair ordinal, freeze digest and ordered two slot keys. Refuse a second claim or intent, and never overwrite either after interruption. For each intended pair call `run_matrix({"cases": [case_id], "variants": [first, second], "repeats": 1})` once in the same isolated envelope. Publish its `BenchmarkRun.to_dict()` via exclusive temporary file and atomic publication to the one expected batch filename. Compute a raw SHA-256 over those exact bytes and record it against the intent digest in the operator-owned `$EVIDENCE/run-status.json` before starting another pair. Publish status updates atomically; do not treat partial writes, hashes taken only from a replaced batch, or a result without its prior intent as trustworthy. The operator holds the expected freeze and status digest independently of the batch files.
7. Before each next intent, check the preceding batch's identity, quality, usage coverage, workspace evidence and remaining budget. Stop on error or incomplete receipt, quality or coverage failure, config/provenance drift, isolation violation, or exhausted cap. The active pair runs only inside the hard envelope; `run_matrix` cannot stop between its two arms based on a returned result. Enforce the deadline against the **whole private PID namespace**, including session-detached descendants: the outer deadline must tear down the namespace's init, and containment must be verified with an inert child that starts a separate session. Refuse if that teardown is unavailable or cannot be demonstrated. Do not run outside isolation, retry or resume after an interrupted claim. Phase 3 accounts for every slot without inventing a usage value.

### Required Interfaces and Contracts

- `freeze.json` schema version `1`: `admission_digest`, `source` (commit/tree, package/runtime/lock and per-path hashes), `axis`, `baseline_variant`, `candidate_variant`, `allowed_effective_leaf`, `cases` (ordered), `schedule` (ordered `scenario_definition` rows), `config_digests` keyed by logical `(suite, case_id, variant, repetition)`, `fixture_and_verifier_bindings`, `quality_gate_ids`, `budget`. Use `benchmark.conditions.canonical_digest` on strict JSON data without floats for identity fields. Config digests use the loaded settings; raw SHA-256 complements projected digests. The external `candidate_digest` is the canonical digest of the intake record, baseline/treatment IDs, axis, ordered effective config digests and freeze digest (stored outside the hashed freeze; no self-reference).
- `run-status.json` records the freeze digest, ordered `{pair, intent_sha256, batch_sha256}` entries for each trusted batch, and terminal stop reason and phase. After exclusive claim, an intended pair without a trusted batch is unknown unless the operator positively records that the handoff did not occur. Later pairs without intents are unstarted only when the trusted status and verified teardown establish that dispatch ended before them; otherwise mark unknown. Do not accept skipped ordinals, batches without intents, or duplicates.
- Fixed ceiling for one admitted offline screen: at most **4 pairs / 8 arms**, **one** repetition, **one** claim, no resumed/repeated work; aggregate native per-arm `feature_token_budget` ceilings at most **120,002 reservation units** (six default 20,000 arms and two one-unit budget controls, with gateway retries zero). Validate exact effective caps and workspace/tool/check limits before claim; actual processed/scripted token totals are separate. No live sends or real USD; only injected scripted transport. Total collection wall cap **120 s including termination grace** across all pairs, enforced on the namespace, not reset per pair. Do not publish any single JSON receipt over 1 MiB or more than 8 MiB total. Keep scratch on the private filesystem; if no bounded process/output envelope is available, block readiness. Metadata checks, isolated non-dispatch tests and inert rehearsal share a separate 180 s preflight cap and may not launch any benchmark arms.
- A clean source clone and isolated checkout/cache identity are necessary but not sufficient: record actual mount/network/env checks and artifact identity. No production paths may be read from a mounted live home/index or written. No product configuration, cache initialization or knowledge store call against the real workspace is part of this protocol.
- **Paid lane closed in this plan.** A later opt-in requires separate recorded operator authorization naming exact fixture/config/artifact digests, approved endpoint/model, cases, absolute token/USD/deadline limits, pricing assumptions and stop/reconciliation conditions; then reuse modern `wl benchmark run` live preflight (`validate_live_request`) only if those inputs are demonstrably bound through dispatch. Plan or key presence gives no permission. Current live snapshots and effective arm identity are not sufficient lab evidence; park if the binding, hard limits, settlement or required limit enforcement cannot be proven. Do not call the legacy live runner or update formal V2 tooling.

### Requirement Evidence

Original Request work 1–4 and 7; ADR-001/002/004/005; V4-01 authority, V4-04 usage and stop limitations; V7-01 accounting and V7-02 non-admission.

### Error Handling and Logging

INFO: exact stage and budget ceiling; DEBUG: digest, case/variant IDs, capped counts and local timing; WARN: drift, timeout, missing proof, artifact size or isolation refusal. No config body, credential, request, absolute private paths, raw source, or copied live telemetry. Do not republish a partial or malformed batch as complete.

### Tests and Verification

| Check | Expected |
|---|---|
| Read-only, no-candidate lane: inspect packaged `manifests/bug_fix.json` plus `oracles/assert_add.py`, `verify_then_repair.json`, and both negative-control manifests. Reconcile source, oracle, approval and task IDs to `scenario_definition` and the declared units. | Listed controls are real existing fixtures, not new measurements. V7-01 already exercised them; there is no V7-03 run. |
| Metadata-only readiness/tamper walk: mutate one config SHA, one oracle hash, source/test digest, pair order, repeat count, protected leaf, artifact size, or expected freeze digest; consider missing sandbox or colliding claim. | Refuse before dispatch for every case. Changing observations outside the freeze changes no identity. |
| Prospective-run preflight: use metadata-only `compare_runs` and run `.venv/bin/python -m pytest -q -p no:cacheprovider tests/benchmarks/test_regressions.py tests/retrieval_dependencies/test_dev_eval.py` in the isolated envelope with the pinned interpreter. Inspect V7-01 workflow-matrix and budget tests as prior controls. Do not run `tests/benchmarks/test_workflow_matrix.py` during preflight: it dispatches fixture workflows, including the eight-arm control. | Exact-leaf and comparator checks pass; dependency checks stay at current floors. No hidden warmup, repeat or candidate fixture dispatch before claim. |
| Prospective-run inert rehearsal: force expiry with a session-detached child and a later unopened pair. Walk disposition for intent without batch, stray batch, altered batch, and a clean stop before the next intent. | Whole namespace gone before deadline handling completes. Intended-but-lost results remain unknown; a proven untouched pair is unstarted; stray or altered artifacts fail verification. |
| Admitted collection only: check actual dispatch mounts and private paths; verify the frozen budget-exhaustion fixture emits zero sends and satisfies scope proof. | No production paths mounted, no provider/network use, eight arms maximum including negatives. A reported empty changed-path list alone is not the scope proof. |

### Acceptance Criteria

No run or candidate artifacts are produced on verified skip. An admitted run must be pre-bound, independently re-checkable by digest, bounded by the fixed envelope, isolated for the actual process, and leave a terminal or explicitly incomplete status for all scheduled slots. Failure after admission cannot be reclassified as a successful skip.

## Overhead and Rollback

Estimated 15–30 operator minutes, zero paid tokens and USD. Optional admitted evaluation is capped by the preflight and dispatch limits above; no added production work. Before claim, halt without effects; after claim, stop the isolated process tree, retain a failure record, then let the owner dispose of only the named scratch/clone paths. The native baseline remains available immediately without data migration.

## Phase Risks and Mitigations

Dry-run isolation alone and matching labels alone are weak evidence. Require actual containment, exact source and effective settings, and per-check/oracle binding. Separate runtime approval or release infrastructure is neither implied nor needed.

## Phase Completion Checklist

Readiness and either verified skip or the bounded attempt's evidence are linked from the sole task ledger in `index.md`.
