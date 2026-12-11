# Phase 3: Measure the matched candidate and decide local readiness

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: Phase 2 / Tasks 2–3 verified

## Objective

Measure the complete context overhead and missing mandatory facts against the actual V2 baseline. Publish an internal candidate disposition that cannot be mistaken for provider billing or formal release evidence.

## Current-Code Evidence

| Path | Symbols / use | Why it matters |
|---|---|---|
| `tests/retrieval_dependencies/dev_eval.py` | `run_suite`, `interval_fully_covered`, `evaluate_candidate_gates` | Existing frozen development gates distinguish full digest-bound evidence from path hits. |
| `src/lean_weave/benchmark/fixtures/retrieval/cases.json` | `multi_file_banner` | Committed paired task for dependent spans; preserve its existing oracle. |
| `src/lean_weave/context/packing_tokens.py` | `measure`, `canonical_json`, `ConservativeByteCounter` | Count the complete normalized request, including JSON escaping and framing. |
| `src/lean_weave/benchmark/compare.py` | Existing workflow comparison | Context strategy is its axis, not a generic knowledge-candidate toggle; leave unchanged. |
| `tests/integration/test_cli_parity.py`, `tests/adapters/mcp/test_parity.py` | Existing V3 authority fixtures | Check the same session and review boundary without extending either client. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/knowledge/test_task_retrieval_benchmark.py` | Create | Bounded offline matched scorecard test with on-demand private receipt output. |
| `docs/knowledge-records.md` | Modify via mandatory docs checkpoint if retained | Explain the exact opt-in Python preview, proof/status meaning, refusal, limits, and local-only scope. |
| `.ai-factory/plans/v5-04-knowledge-retrieval/index.md` | Update at execution | Record input revision/fixture fingerprints, verification, benchmark summary, receipt location/hash, and disposition. |

## Task 4: Gate the candidate on paired offline evidence

### Intent

Require more useful checked context without regressing exact source, dependency recall, refusals, or the full context budget.

### Implementation Steps

1. Reuse exactly Task 1's frozen cases and independent expected facts. Pair normal scoped V2 L1 with the local preview opt-in, using identical pinned checkout slices, envelopes, read/emit scopes, counter, policy, cache conditions and reserves. Include real committed product spans, `multi_file_banner`, a positive association/import, stage/objective negative, duplicate control, mandatory knowledge over-budget, ready-but-incomplete coverage, and baseline source/closure refusal. Use no historical holdout. Warm each arm once; run three alternating AB/BA measurements per fixture (maximum 48 measured pairs), with cold/warm cache parity as functional controls. Do not replace or drop cases after seeing deltas.
2. Bind the receipt to the baseline commit/tree and to actual candidate files and fixture/oracle bytes, not HEAD alone. SHA-256 a sorted path→bytes manifest before and after the run for the candidate preview, touched knowledge/packer code, direct V2/proof/render/count dependencies, benchmark and frozen fixture manifest; retain repo-relative names and hashes only. Bind effective scopes and settings by a canonical digest, including dependency caps, selected output reserve, and counter identity. Refuse drift between measurements and report dirty candidate state explicitly; re-run after a candidate byte change.
3. For each pair use original V2 messages and reconstruct the candidate with its returned fragments and exact ordered counted rows in the same original envelope. Use test-only observation of the final `_assemble` result to assert reconstructed normalized payload equality before scoring. Independently check canonical JSON UTF-8 byte length and `FRAMING_UNITS` against both reported input estimates, then total plus reserve. Record actual canonical payload bytes and framing-adjusted units separately, along with fixture identity, statuses, missing mandatory facts by delivery type, interval/hash/text checks, duplicate count, signed delta and median/max monotonic latency. Refused/no-wire cases have unavailable candidate counts; unchanged controls are labeled separately. Neither can enter the savings samples.
4. Assert exact source/dependency proof equality, the same module-to-file mappings, zero missing mandatory facts in their required delivery channel, no additional duplicates or forbidden emissions, and no regression in scope, span accuracy, anchor/dependency recall or required refusal behavior. For budget negatives assert the precise refusal and no preview payload. Apply the identical Task 1 efficiency rule to the actual candidate: all positive arms non-increasing and a strictly lower full estimate on at least one preregistered in-payload missing-fact case. This measures local request envelopes, not model tokens. Report elapsed-time deltas; do not inherit V5-03 ceilings or readiness.
5. Run the existing offline V2 gate and V1/V2/V3 regression selectors unchanged. If all gates pass, only the Python preview is eligible for internal use. If correctness fails, withdraw the candidate; if the overlap or efficiency gate fails, record audited NO-GO and withdraw the unused runtime. Missing comparable evidence is blocked. Record the reproducible outcome in the index and take the mandatory `/aif-docs` checkpoint before retaining the preview; document only the observed disposition.

### Required Interfaces and Contracts

- Scorecard lives in the test tree. The pytest fixture uses `tmp_path` by default; opt-in `LW_KNOWLEDGE_PREVIEW_EVIDENCE_DIR` may write one `v5-04-paired.json` under a pre-existing private external directory via exclusive-create. Include revision and fixture digests, counter name, pair schedule and per-case metrics; exclude absolute checkout paths, prompts, source text, tool schemas and identities. No production benchmark schema or CLI changes.
- Local engineering adjudicates correctness and estimated context overhead. The receipt contains neither measured provider token usage nor an independent blind assessment. Do not book journal usage or modify formal V2 release tooling.

### Requirement Evidence

Original Request verification/acceptance, decision gate, internal evidence and existing-gates rules. ADR-002/004/005 and the V3-07 historical readiness disposition establish which authorities and release claims are outside the paired benchmark.

### Error Handling and Logging

Fail malformed/missing or incomparable rows, stale evidence, differing envelopes or scope, oracle mismatch and unsafe emissions. Only fixed outcome codes, case IDs, counts and timings go in DEBUG logs. Refuse overwrite or a receipt directory within the checkout. Report unavailable environment or evidence distinctly.

### Tests and Verification

Run only with already provisioned dependencies, no credentials or live host smoke flags. `$E` is a unique private external evidence directory.

```sh
LW_KNOWLEDGE_PREVIEW_EVIDENCE_DIR="$E" uv run --offline --no-sync pytest tests/knowledge/test_task_retrieval_benchmark.py
uv run --offline --no-sync python -m tests.retrieval_dependencies.dev_eval --arms v1,v2,candidate --baseline tests/retrieval_dependencies/dev_baseline.json --latency-repeats 0 --output "$E/v2-development-gates.json"
uv run --offline --no-sync pytest -m 'not network' tests/knowledge tests/context tests/context_cache tests/retrieval_dependencies tests/workflow/test_context_lifecycle.py tests/workflow/test_context_expansion.py tests/integration tests/test_dependency_policy.py tests/test_release_evidence.py
uv run --offline --no-sync pytest -m 'not network' tests/adapters/mcp/test_parity.py::test_cli_matches_mcp_review_workflow
```

MCP parity is a separate existing optional-SDK lane; run only if already available, otherwise record it as unavailable and do not infer client verification. Core V3 integration parity must pass. Add failing scorecard controls for one changed runtime or oracle byte, structured-only evidence incorrectly offered as in-payload, a missing module mapping, an unexpected refusal and a miscounted complete payload.

### Acceptance Criteria

Internal GO requires a complete paired receipt bound to exact candidate and oracle bytes, passing correctness and efficiency gates, and unchanged baseline oracles. Rollout to workflow or clients is outside scope. An audited NO-GO can complete the plan without retained runtime.

## Rollback and Cost

If the gate fails, withdraw only the candidate edits listed in Phase 2 and its docs if added; retain reproducible evidence privately and record why it failed in the index. Do not roll back predecessor work. Benchmark input overhead is reported as the signed difference of complete local estimates per pair, including framing and evidence; 0 provider tokens and $0 provider cost.

## Phase Risks and Mitigations

Avoid a false gain from deleted required context, refusing arms, or a baseline containing fabricated duplicate docs. Use identical source, independent frozen oracles and the actual unchanged V2 wire shape. Provider savings would require independently authorized provider telemetry.

## Phase Completion Checklist

- Separate test verification, matched measurements and internal disposition in the index.
- Finish the documentation checkpoint if the candidate survives; preserve external release tooling and update only the index task ledger.
