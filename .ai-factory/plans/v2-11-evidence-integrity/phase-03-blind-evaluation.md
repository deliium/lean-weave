# Phase 3: Blind evaluation tooling completeness

Plan: [index.md](index.md)  
Tasks: 6–7  
Depends on: Tasks 2–4 for capture, and Task 5 for scoring and final decision integration; `v2-10-release-evidence` Phase 2.

## Objective

Run and validate the existing independent comparison protocol on synthetic inputs during development. The real corpus, labels and decisions remain with external custodians.

## Current-Code Evidence

| Path | Symbols / evidence |
|---|---|
| `benchmarks/release_blind_capture.py` | `deliver_units_from_installed`, `_invoke_worker`, `run_worker`, `run_installed_capture`: arm list is caller-controlled against one fixture; real token count is `None`; no cold-repeat parity or artifact provenance. `extract_delivered_spans` drops source digest; `capture_arm` uses excerpt-relative symbol positions. |
| `benchmarks/release_blind_score.py` | `validate_suite`, `union_spans`, `rank_covered_files`, `rank_covered_symbols`, `score_pair`, `build_blind_receipt`: existing scorer collapses repeated arms, groups by excerpt digest, uses labels to select ranks, and accepts a single pair with missing labels when both anchors appear. |
| `src/lean_weave/context/packing_tokens.py`, `tests/retrieval_dependencies/dev_eval.py` | Existing `canonical_json`, `ConservativeByteCounter`, and development-only `wire_token_counts` provide a deterministic measurement pattern. Development caps/labels are not the blind protocol. |

## Files to Change

| Path | Action |
|---|---|
| `benchmarks/release_blind_capture.py` | Harden installed worker, frozen case scheduler, independent attempts, rendered measurements, capture seals. |
| `benchmarks/release_blind_score.py` | Validate suite and labels, verify captures, fix rank/scoring eligibility, emit bound scoring receipt. |
| `benchmarks/release_evidence.py` | Wire the completed signed score and sealed capture contract into the blind decision gate in Task 7. |
| `tests/test_release_blind.py` | Extend existing synthetic-only tests; never consult the historical catalog or invoke real custody/evaluation. |

## Task 6: Capture the three paired repeats

### Intent
Deliver six distinct attempt records per case under identical frozen conditions except for the approved arm and order.

### Implementation Steps
1. Extend existing installed capture controller (`--mode installed --python ... --spec ... --output ...`) with Task 4's frozen run arguments plus binding/repo/evidence root and label-free suite/config/schedule files. Validate exact spec against committed label-free suite: case ID, snapshot (full commit/tree and materialized inventory), request digest, ordinary edit target, allowed readable union and arm-native scope/settings. Start with an explicit preregistered case order and starting arm per case. For repeat 1–3, alternate first arm, emitting one record for each `(case_id, repeat, ordinal, arm)` in order. Reject supplied schedules with missing, repeated, reordered or extra slots; never pad, rerun or replace evidence.
2. Verify the file inventory against pinned Git/tree and materialized bytes, including types and filenames; refuse undeclared files, escapes/symlinks or unavailable provenance. Each attempt uses a fresh read-only materialization and private scratch/HOME/cache. The worker can read only its approved fixture/input and required verified runtime files; it cannot read the oracle store, execute fixture code, use credentials, share mutable index state or call a model. Verify isolation with Task 2’s launcher checks on the actual worker invocation. Keep inputs explicitly allowlisted and separate from private scorer input. Reject installed `worker_stub` specs; use an internal test seam. Launch the verified worker from a fixed external cwd with an allowlisted environment and the frozen deadline/output cap. Check wheel and fixture before/after using Task 3’s verifier; keep undispatchable/refused status even when diagnostic fragments exist.
3. Reuse V1 `DeterministicContextProvider.build("implement", ...)` and V2 `ContextPacker.open_task` strict L1 with dependency coverage depth 2, max definitions 8, dependency token limit 1024. V1 targeted native reads and V2's whole-snapshot scan may differ; both are bounded by the same materialized allowed universe; `output_paths` is never a read guard. Apply frozen `ContextConfig`/`PackingConfig` and guard against fallback, L2, unbound cache warming or silent arm setting defaults.
4. From a single production provider result/pack, capture the actual V1 `bundle["messages"]` or V2 `pack.messages` and the ordered units that were rendered into it; derive slice bytes and source coordinates directly from that same result, never a second retrieval. Store the exact canonical message envelope and a private ordered projection of rendered source (unit ID, path, interval, source/slice digest and the corresponding render representation) together under one `(case_id, repeat, ordinal, arm)` record. Use V1 `context/render.py` excerpt framing and the V2 production pack renderer to establish correspondence, including escaped text; excerpt membership in a global substring search is insufficient. The controller seals a hash of the complete attempt record and pins the worker identity; no independent user-supplied unit list is accepted. Measure UTF-8 `canonical_json({"messages": messages})` and `ConservativeByteCounter.count_request` on that envelope. Sum emitted source bytes independently. Enforce frozen byte/token caps, native limits and equal output reserve without evaluator truncation. Report retrieval+materialization, V2 index setup and cold wall time separately.
5. Record exact source spans and their 1-based inclusive intervals, pinned whole-file digest, slice digest and byte length. Compare normalized V1 `builder.slice_lines` vs V2 `packing_source.slice_lines` bytes to the pinned representation per arm; do not normalize inputs to make a mismatching slice pass. Seal each complete case capture exclusively; the ordered capture index references every case file and raw hash plus stage/run/config/dataset/schedule and artifact identity. Custodian seals the index before opening labels (`capture-seal.json`, binding index hash, run and custody disposition) in the restricted create-once store. The signed scoring receipt binds the seal bytes and the scorer verifies that all references still match. Never put raw evidence or labels in public output.

### Required Interfaces and Contracts
`lw-blind-capture-v1` remains the family; new release records require attempt slots, identity and measurements. Synthetic controller and old case fixtures can exercise measurement logic, labeled `synthetic`, but never count as installed-wheel release evidence. Numeric blind caps, native profiles, approval of the measurement profile and case order are inputs to freeze; there is no default release approval.

Capture keeps one case per `--spec`; use `--suite FILE --config FILE --schedule FILE` as assertions against the preregistered stage paths. Each successful or failed case output is under the private run root at its preregistered case slot. The controller's `--seal-index` mode takes the same verified stage arguments, `--output FILE` for the new index and `--capture-seal FILE` for its create-once seal; it takes no oracle or case spec, resolves only the scheduled capture slots and rehashes their bytes in frozen order. The score command takes the index via existing `--capture` and verifies it against the schedule and the seal; empty/missing/extra entries reject before scoring.

### Requirement Evidence
Request C.1–5, C.7–10; v2-10 Phase 2 Tasks 3–4. Test both alternating start orders, exact six slots, matched frozen inputs, boundary and over-cap metrics, and recorded refusal.

### Error Handling and Logging
`pair_incomplete`, `scope_or_budget_violation`, `fixture_changed`, `installed_wheel_unverified` and bounded typed reasons. INFO aggregate counts, DEBUG opaque slot and timing fields, ERROR no query, prompt, label or source body. Preserve failed slots and stop invalid inputs before any arm.

### Tests
In `tests/test_release_blind.py`, keep worker spies for failure and isolation cases, and exercise the real `deliver_units_from_installed` V1/V2 adapters and `--worker` entrypoint with a public synthetic Python fixture, without `worker_stub`. Assert message/span correspondence, absolute line positions, Unicode/escaping, exact canonical byte/token counts, refusal and no provider construction. The test interpreter may use the developer install; the output is synthetic tooling evidence, not installed-wheel proof. Also cover fresh scope per slot, inventory pre/post, credential/label boundary, wheel verification arguments and deadline/output failures.

### Acceptance Criteria
Only frozen alternating schedules yield complete capture; every attempt is attributable, scope-checked and measured. No real evaluation is run to verify this task.

### Verification
`uv run --locked --offline --no-sync pytest -q tests/test_release_blind.py -k 'capture or worker or schedule'` — all selected tests pass.

## Task 7: Validate the corpus and score verified deliveries

### Intent
Reject invalid corpus, missing labels and incomplete or inconsistent captures before metrics can become release evidence.

### Implementation Steps
1. Expand `validate-suite` into the custodian-side preflight for a versioned label-free input suite and separate private oracle with exact case-set match. Require ≥12 unique tasks, ≥3 independently sourced pinned repository snapshots and ≥8 dependency-heavy cases with ≥2 unique required references each, covering the strata in v2-10 Phase 2 Task 3. Check origin/license and independence/review attestations, scope and label feasibility before output exists. Require nonempty unique relevant file and symbol IDs, edit anchor and dependency-list presence (empty dependencies only for eligible controls), source-bound in-range intervals, and resolvable canonical AST identities. Bind the oracle with the preregistered private nonce plus canonical label commitment, not naked private-label bytes in a public digest.
2. Extend `score --capture ... --labels ... --output ...` to load the verified Task 4 context, suite, capture index and sealed outputs; retain existing identity flags as assertions. Verify the signed freeze, capture seal, six slots, verified worker/namespace identities, scope and budgets. Require the same-arm repeats to agree on delivery status, effective config/fixture, ordered spans/ranks, rendered digest and measurements. Validate attempt-specific slot, namespace and timing observations independently; they need not be identical. Recompute measurements from the private canonical messages, validate each recorded unit against the production rendering projection and pinned slice/source bytes, and reject missing, swapped or extra units before ranking. The same sealed attempt must supply both budget and coverage evidence. Require the private oracle commitment to match; no dropping cases or adjusting labels after seeing output.
3. Use `union_spans`/`interval_covered` with same path and pinned **source** digest; require full inclusive interval for dependency and edit-anchor coverage. Derive canonical file IDs and `(path, qualified_name, definition_start_line)` from pinned AST definitions with absolute positions (reuse the product's read-only AST facts where they expose the needed identity; obtain declaration header end at the tokenizer's top-level colon, respecting nested delimiters and multiline headers). A symbol ranks only when its whole declaration header is covered across verified spans. Rank all unique delivered candidates before relevance intersection, by earliest contributing emitted unit and then canonical ID. Reject malformed/duplicate claimed IDs and compare claimed ranks with derived results; map-only rows do not count.
4. Keep existing approved gates: paired delivery and edit anchors on both arms, zero V2 dependency misses, no per-case file or symbol Recall@5 loss, scope/budget compliance. Use fixed denominator 5 for precision and nonempty label count for recall. Report per-case and aggregate denominators, source/rendered bytes, estimated input tokens and separate latency statistics (median and nearest-rank p95 with sample counts). Repeats are measurements, not more cases. Precision, latency and context size are diagnostic except the required common caps or expressly approved preregistered limits; do not import development threshold values.
5. Publish score output and canonical `BlindReceiptV1` once, binding required gates, artifact/commit/tree/wheel, config, dataset/oracle commitment, run and schedule, capture index/seal, worker/scorer identities and hashed score references from Task 5. Custodian signs exactly those bytes separately. Preserve failures and existing `retire-corpus` semantics; never re-score after revelation.
6. Connect the blind gate in `decide_release` once this scorer contract exists. Use Task 5's common envelope and output validator; require both freeze and scoring signatures from the pinned custodian, all required signed gate facts and their preserved score/capture bytes, including each sealed attempt. Add `decide --blind-signature FILE`; an existing policy signature-path value may only agree with that reference, never choose the signer. Missing raw evidence or a public aggregate alone is insufficient. `decide` verifies custody and hashed outputs without opening private oracle labels.

### Required Interfaces and Contracts
Keep `score_pair` as focused per-case scoring logic behind validated inputs; eligibility is determined only by the full verified suite and schedule. No release-capable legacy single-pair path. Stable aggregates are public; labels, requests and scored spans stay in the restricted archive.

Add `validate-suite --labels FILE` for custody preflight and require the same suite/snapshot and oracle schema at `score`. For release scoring use `--suite FILE --capture-seal FILE --score-output FILE` plus the common frozen-run arguments; `--output` remains the blind receipt destination. The signed blind receipt's minimum output roles are `capture_index`, `capture_seal` and `score_result`; the index binds every per-case capture rather than embedding them in the public view.

### Requirement Evidence
Request C.4–10 and acceptance 4–8; v2-10 Phase 2 and v2-09 evaluation discipline. Verify both canonical symbols and label expectations separately with development-only synthetic examples.

### Error Handling and Logging
Stable `holdout_invalid`, `pair_incomplete`, `capture_nondeterministic`, `dependency_gate_failed`, `recall_gate_failed`, `scope_or_budget_violation`; INFO aggregate counts and gate outcomes, DEBUG internal validation stages, ERROR stable reason codes without label/host data.

### Tests
`tests/test_release_blind.py`: missing/wrong/duplicate/malformed labels, invalid source revision and inclusive ranges, split headers, irrelevant delivered items using top-five slots, quota/strata checks, mismatch among repeats, dataset substitution and no overwrite. Also use a valid small public attempt from the real worker as a test input and check rejection of a mismatched message/unit projection. Test decision integration alongside `tests/test_release_evidence.py`; valid synthetic fixtures prove gate behavior but remain ineligible.

### Acceptance Criteria
Valid synthetic cases exercise every approved gate; no malformed, mismatched or incomplete preregistration/capture/oracle can become a passing release receipt.

### Verification
`uv run --locked --offline --no-sync pytest -q tests/test_release_blind.py` — all selected tests pass.

## Phase Risks and Mitigations

- Case labels must not influence ranking, native scope or byte accounting. Evaluate equality/scoping from frozen inputs before scoring.
- The authoring environment is not an existing custodian. Missing approvals block real execution, not implementation of strict validators.

## Phase Completion Checklist

- Tasks 6–7 pass synthetic checks; required verifier changes from Phase 2 consume the new capture and score contract.
- Update progress only in `index.md`.
