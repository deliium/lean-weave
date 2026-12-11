# Phase 3: Record overhead and storage disposition

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: Phase 2 / Tasks 2–3

## Objective

Measure the implemented record on a fixed offline comparison, make the storage decision explicit, and close with a documented GO or NO-GO for this small local surface.

## Current-Code Evidence

| Path | Symbol or policy | Why it matters |
|---|---|---|
| `src/lean_weave/code_index/sqlite_store.py` | Strict code-index schema and generation validation | This database owns replaceable Python facts; rows cannot become authority for knowledge evidence. |
| `src/lean_weave/context_cache/models.py` | `ArtifactKind`, `CacheKey`, `CacheProof`, `CacheCodec` | A future recomputable projection could fit this typed proof-keyed API; current artifact kinds do not implement knowledge records. |
| `docs/context-cache.md` | Checkout-local, opt-in, bounded eviction and clear/rebuild; peer reuse only for local facts | No authored claims, ready-to-trust evidence, scopes or cross-worktree records in SQLite. |
| `src/lean_weave/context/packing_tokens.py` | `ConservativeByteCounter` | Byte-based local units, no inference about provider token count or savings. |
| `tests/retrieval_dependencies/test_dev_eval.py`, `docs/v2-release-evidence.md` | Existing dependency/anchor development gates and formal release tooling | Re-run existing checks independently; neither this plan nor its benchmark changes or replaces the V2 tooling. |
| `benchmarks/release_evidence.py` | `write_exclusive_json` | Existing create-once publication pattern on Linux; use the pattern without coupling this developer benchmark to formal release tooling. |
| `tests/cli/test_feature_context_e2e.py`, `tests/workflow/test_context_lifecycle.py` | Offline V1/V2 paths | Exercise real workflow entry points independently of the microbenchmark. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `benchmarks/knowledge_overhead.py` | Create | Explicit developer-only stdlib/installed project benchmark; no registration in the product CLI. |
| `tests/knowledge/test_overhead.py` | Create | Verify pairing, metric calculation, refusal outcomes and no unrelated effects, without asserting wall time in tests. |
| `tests/knowledge/test_retrieval_compat.py` | Extend Task 3 file | Assert V1/default and V2/opt-in workflow entry points do not invoke projection. |
| `docs/knowledge-records.md` | Create via mandatory docs checkpoint | Record authority/limits, commands, actual measurements and disposition, or a measured NO-GO after runtime rollback. |

## Task 4: Measure overhead and decide storage

### Intent

Separate real record costs from the planning probe. Keep the default runtime path storage-free even if a SQLite table could physically fit the bytes.

### Implementation Steps

1. Freeze a 15-selector matrix in `benchmarks/knowledge_overhead.py`: a whole-file selector and the two named declarations for each path in the table below. Resolve their V2 start lines and fixture hashes from one local HEAD commit before timing; any missing or ambiguous selector invalidates the run. Copy only these five blobs into an isolated temporary root. Use local bounded Git reads with no shell, no lazy fetching and no checkout; a missing blob is invalid evidence. Bind commit/tree, fixture hashes/lines, source digests for the actual projection and harness under test (including uncommitted inputs), `uv.lock`, runtime versions, scope and caps. Verify implementation/harness source digests still match before publication. Both arms use the identical five-file read scope.
2. Compare (A) a benchmark-only source locator built from the same strict scan, selected file's existing AST facts for a symbol, selector match, and final witness checks, and (B) `project_record` on the identical selector/scope. A does not build confidence states, cross-file IDs or knowledge claims; B's incremental costs include those. Require both returns to agree on path, canonical digest, inclusive span and symbol kind/name where present. Time full operations including scans and revalidation. Warm up once per selector, then run five timed repeats in fixed table order (file then named symbols); alternate AB/BA by global pair ordinal starting with AB. Report expected/actual pairs, p50 and nearest-rank p95 per arm, signed paired deltas, separate canonical encode/decode latency, wire bytes, conservative units and separate `tracemalloc` peak allocations. Record file and symbol strata as well as aggregate; validate forged/stale/denied/duplicate controls outside timing.
3. Compare payload page bytes in two isolated SQLite `:memory:` databases using one `id INTEGER PRIMARY KEY, payload BLOB NOT NULL` table each, same page size and number of rows; report page-count delta from empty, marginal byte estimates and row counts, not production throughput. Never open a live cache for the timing or introduce a schema migration. Compare what would additionally be required to reuse the **context cache**: new codec/kind, checkout-local key spanning schema/extractor/policy/evidence, fresh reproof, bounded retention, no stored authority/claims, no peer sharing. The strict **code index** is NO-GO for record storage. **Context-cache physical fit is conditional**, but storage integration is NO-GO for this plan: on-demand derivation has no production consumer to justify invalidation and retention overhead. If performance misses the gate, narrow or withdraw the standalone runtime and record NO-GO rather than adding cache writes.
4. Accept the local explicit call path only if correctness/compatibility pass, all 75 timing pairs and refusal controls are valid, each record is ≤4,096 bytes, and both strata have candidate p95 ≤100 ms and ≤3× that stratum's baseline p95. These are internal development ceilings for the recorded host. A valid timing miss gets one identical rerun to a second receipt, retaining both results; a repeat miss is NO-GO. Timeout, missing pair or drift is invalid evidence, never GO or a measured timing NO-GO. Separately assert zero projection calls from default V1 and explicitly opted-in V2 workflow paths using offline scripted runs; this check is not inferred from the timing arms.
5. Write actual results and storage disposition in `docs/knowledge-records.md`; record blocked/failed lanes honestly. Explain stable IDs and refusal, no automatic prompt or client use, and that future behavioral verification or cache use needs its own source/authority decision. Docs checkpoint follows implementation; ledger closes only after the scope-appropriate verification or audited NO-GO.

### Required Interfaces and Contracts

| Frozen fixture path | Declaration selectors (after whole-file selector) |
|---|---|
| `src/lean_weave/code_index/identity.py` | `CheckoutIdentity`, `IndexLocation` |
| `src/lean_weave/context/python_index.py` | `extractor_key`, `DefinitionFact` |
| `src/lean_weave/context/retrieval_models.py` | `_Model`, `_reject_query` |
| `src/lean_weave/integration/contracts.py` | `ServiceError`, `_Contract` |
| `tests/code_index/test_read_generation.py` | `test_healthy_generation_is_ordered_immutable`, `test_empty_generation_is_valid` |

`python -m benchmarks.knowledge_overhead --output <new-absolute-receipt-path>` emits compact JSON with `evidence_version: 1`, `candidate`, `environment`, `fixtures`, `method`, `baseline`, `candidate_arm`, `paired_deltas`, `refusals`, `storage`, `limits`, and `disposition`. Require an existing caller-owned private output directory outside the checkout, resolving and checking containment before staging; keep staging and publication in that directory. Flush a private staged file and publish with a no-replace operation (the same-directory hard-link pattern in `write_exclusive_json`); fail closed on an existing target or unsupported publication. Reuse the pattern without changing or importing formal V2 tooling. Exit 0 for complete passing evidence, 1 for complete valid timing-gate failure (eligible for the specified rerun), and 2 for invalid/unavailable evidence; invalid runs emit a fixed diagnostic and no final receipt. Outer timeout is unavailable evidence. Only private scratch and the explicit receipt get writes. Use the already provisioned offline Python; zero provider cost and no savings claim.

### Requirement Evidence

- Original Request items 1 and 5 and decision gate; existing index/cache proof designs, V2 dependency/anchor gates and V4 internal-only baseline in `docs/v4-release-validation.md`.
- Live record timings and size are **DEV / OFFLINE** evidence. Plan integrity and test passes verify different things; neither is external certification or a provider billing measurement.

### Error Handling and Logging

Refusal cases produce fixed codes and counts, and benchmark output is bound to exact fixture hashes. DEBUG safe timing buckets, count, environment version and disposition only; no source text, rejected values or arbitrary absolute source paths in logs. Fail closed on fixture drift, mismatch, unsafe receipt path or failed checks.

### Tests

`tests/knowledge/test_overhead.py`: fake-clock pair/order/percentile tests including a file/symbol stratum failure that a pooled metric hides; actual small matching arms, receipt/storage checks, invalid evidence and create-once publication (existing target and output directory resolving inside the checkout). Assert no project/config changes, disk SQLite artifact or provider dispatch. Add a guard test in `tests/knowledge/test_retrieval_compat.py` using the existing scripted workflow fixtures for V1 and opt-in V2; spy on or fail on invocation of the knowledge projection and assert the paths still complete. Real wall-time gates are evaluated only by the benchmark on the recorded host.

### Acceptance Criteria

Complete matched observations or explicit invalid evidence; keep no production store and no default runtime cost. No changed acceptance thresholds, no widened integration authority and no retroactive record or rationale changes.

### Verification

- `timeout 180s .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider -m 'not network' tests/knowledge tests/context tests/code_index tests/repository_map tests/context_cache tests/retrieval_dependencies tests/integration tests/cli/test_feature_context_e2e.py tests/workflow/test_context_lifecycle.py` → all required selectors pass.
- `receipt_dir=$(mktemp -d /tmp/opencode/lw-v501.XXXXXX)` then `PYTHONDONTWRITEBYTECODE=1 timeout 120s .venv/bin/python -m benchmarks.knowledge_overhead --output "$receipt_dir/knowledge-overhead.json"` → complete candidate-bound receipt or explicit failure. A timing-gate rerun uses `knowledge-overhead-rerun.json` in the same private directory. Evaluate both strata and retain both valid receipts.
- `git diff --name-only HEAD` plus `git status --short` → only task paths and this plan ledger, after excluding pre-existing work. Formal V2 release tooling, historical ADRs and user configuration have no stage edits.

## Phase Risks and Mitigations

Page sizes and wall time are environment-specific, and the selected corpus is small. Bind the receipt to its conditions and do not extrapolate to provider costs, broad use, installed client readiness or blind release evidence.

## Rollback and Overhead

Withdraw the standalone runtime in reverse phase order if the gate fails, leaving the documented disposition and evidence. Preserve baseline stores and user state; no clear, schema migration or reset. Local benchmark budget: 15 pairs × 5 repeats plus warmup and separate allocation pass, capped at 120 seconds. Added production prompt tokens and provider cost are zero. Planning probe suggested roughly 0.8 KiB per one-claim record; actual implemented cost remains to be recorded here.

## Phase Completion Checklist

Verify the result or document the audited NO-GO; update only Task 4's checkbox when the disposition is supported.
