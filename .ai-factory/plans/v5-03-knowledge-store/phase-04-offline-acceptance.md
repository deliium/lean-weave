# Phase 4: Measure overhead and decide rollout

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: Phases 1–3 / Tasks 1–3.

## Objective

Demonstrate actual restart value and measured disk/latency cost, and preserve the default workflow/retrieval paths. Make a bounded local GO or an audited NO-GO without implying independent certification or provider savings.

## Current-Code Evidence

| Path | Symbols or recorded evidence | Why it matters |
|---|---|---|
| `benchmarks/knowledge_overhead.py`, `docs/knowledge-records.md` | V5-01 locator/projection pairing and evidence publication | Reuse bounded offline source binding/receipt patterns. Its in-memory SQLite figures do not measure a production-shaped store. |
| `benchmarks/context_cache.py` | Offline disabled/empty/warm comparison | Sample methodology; do not route knowledge through V2 cache. |
| `tests/knowledge/test_retrieval_compat.py`, `tests/cli/test_feature_context_e2e.py`, `tests/workflow/test_context_lifecycle.py` | Existing offline workflow, opt-in V2 and pack witnesses | Prove no store call/effect in the normal paths. |
| `tests/retrieval_dependencies/test_dev_eval.py`, `tests/integration/test_cli_parity.py`, `docs/v2-release-evidence.md` | Existing dependency, parity and formal release boundaries | Run unchanged offline gates; no formal release or client provisioning. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `benchmarks/knowledge_store.py` | Create | Developer-only explicit harness and candidate-bound JSON receipt. |
| `tests/knowledge/test_store_benchmark.py` | Create | Receipt validity, pair/order, metric math and failure controls. |
| `tests/knowledge/test_retrieval_compat.py` | Extend | Add a store tripwire to default V1, V2 packed and dependency-enabled V2 runs. |
| `docs/knowledge-records.md` | Modify via mandatory docs checkpoint | Actual evidence/disposition and opt-in local usage, authority and retention limits. |

## Task 4: Measure and document the offline disposition

### Intent

Prove a concrete consumer function—“did this owner record the currently provable observation in an earlier invocation?”—and measure what it costs compared with fresh extraction. A warm hit still includes live reproof. Faster extraction or billed-token savings are not predicates for this retention use case.

### Implementation Steps

1. Freeze sources from local implementation HEAD into private scratch using bounded local Git blob reads with lazy fetch disabled, no checkout/fetch. Use `src/lean_weave/context/render.py`, `src/lean_weave/context/models.py`, `tests/code_index/test_identity.py` as the exact `source_paths` set, with `render.py` as the only entry. Use the file anchor, `render_system` declaration and `from lean_weave.context.models ...` import, resolving unique positions from the pinned AST. Preflight exactly one observation per selector and require the verified `models.py` target for the import only. Bind commit/tree, exact fixture hashes/positions, actual loaded first-party runtime and harness paths plus digests (including uncommitted code, validated under the intended source root), `uv.lock`, Python/SQLite/dependency versions and limits. Recheck these inputs before receipt publication.
2. For each selector/arm, warm up once with disposable setup, then record 10 matched pairs, alternating direct-first and candidate-first. Compare with a full direct `extract_evidence` and selection from the identical checked scope, checkout and raw-byte variant in each pair. Use a new private cache base for every absent query and first refresh (rotating owner alone does not make a DB cold). For each warm query, seed the selector with unchanged bytes outside timing. For each update, seed at one newline variant of the exact admitted test fixture, then switch the fixture once outside timing to the opposite variant, alternating transitions LF→CRLF and CRLF→LF across pairs. Both timed arms see the post-edit variant; verify canonical equality, differing raw hashes, and the expected `stale` outcome before timing the replacement. No fixture or cache setup in the timed interval. Separately test two-process retained-vs-never-recorded, no-op refresh, max-size envelope, prune and contention.
3. Capture p50 and nearest-rank p95 per selector/arm, signed paired deltas, logical row writes, main DB bytes/pages, payload sizes, return/refusal counts and main-plus-journal size observed at the staged-write boundary in a separate untimed control. Label that observation as a sample, not a measured process peak. Check no write with SQL mutation counts, main DB bytes, file size/mtime and journal-creation witness; ignore access-time changes caused by reads. Separate first schema/metadata initialization from steady-state row writes: bootstrap makes one fact, an update changes one fact plus the sequence, and query/no-op refresh changes neither. Compare warm and update metadata against independently selected V5-02 facts; an absent query is `missing` even when direct extraction finds the live fact. No operator cache or sleeps.
4. Apply predeclared development ceilings: 120 valid timing pairs, warm query p95 ≤100 ms and ≤2× matched direct extraction p95 per selector; cold query p95 ≤100 ms, first refresh and update p95 ≤150 ms each, no payload over 4,096 bytes and no main database above 8 MiB. Report all arms regardless of which fails. A complete timing miss gets one identical rerun to a different receipt; if it misses again, record a measured NO-GO, do not activate or roll out the candidate, and either withdraw the runtime or explicitly retain it only as an inert opt-in local API with no default activation. Integrity, acceptance or compatibility failures block rollout and require repair or a supported audited NO-GO; missing/invalid measurements are blocked and never presented as a measured NO-GO. Thresholds are internal policy for this scoped host/corpus, not product SLAs.
5. In the existing scripted workflow test, make `KnowledgeStore` operations and knowledge DB opening fail if reached. Exercise actual V1 paths, actual V2 ready packs, and ready dependency-enabled V2 packs with coverage summaries; ordinary V1 has no ready L1 pack and plain V2 has no summary. Keep scripted sends and authority checks; run the existing dependency/anchor acceptance unchanged. Use `/aif-docs` for the documentation checkpoint: explicit construction and owner-ID stability within a checkout incarnation, mandatory rotation after recreation or uncertain continuity, retained vs live semantics, unsupported version behavior, and pruning/uncertain-publication guidance. Document the explicit fresh-base fallback for abandoned journals and the lack of automatic owner or orphan cleanup. Keep earlier V5 evidence scoped to its own candidate.

### Required Interfaces and Contracts

`python -m benchmarks.knowledge_store --output <new-absolute-receipt-path>` uses a pre-existing owner-only directory outside checkout and exclusively publishes one JSON receipt in that directory. Use the staged-file/no-replace hard-link pattern in `benchmarks/knowledge_overhead.py`, without importing or changing formal V2 release tooling. Include `evidence_version`, `candidate`, `environment`, `fixtures`, `method`, `pairs`, `storage`, `controls`, `limits`, and `disposition`. Exit 0 for complete passing evidence, 1 for a valid measured gate miss, 2 for unavailable/invalid evidence without a final receipt. Caller timeout is invalid/unavailable evidence. Never use a live provider or install packages for evidence.

### Requirement Evidence

Original Request acceptance, decision gate and common evidence rules; earlier V5 storage dispositions and `docs/v2-release-evidence.md`. Distinguish bundle integrity, implementation verification (functional tests), actual candidate-bound local measurement and external-release certification.

### Error Handling and Logging

Fail closed on invalid/missing pairs, fixture mutation beyond its declared raw-only control, guard mismatch, source/harness drift, or an unsafe/existing receipt path. DEBUG includes counts, outcomes and time buckets only; no source, signature values or absolute source paths. Receipts may contain vetted checkout-relative fixture names and provenance hashes, not raw contents or owner keys.

### Tests

Test fake-clock order and percentile calculation, per-selector failures hidden by pooled numbers, matched small real fixture, genuinely empty DB for every first refresh, identical raw bytes within each pair, update raw-only drift, no-write accounting that tolerates access-time changes, and rejection of evidence bound to a different loaded source tree. Check receipt refusal/absence on invalid evidence, immutable prior receipts, and zero model/subprocess dispatch by store operations (the harness may use bounded local Git for fixture blobs). Check actual timing ceilings only with the real benchmark.

### Acceptance Criteria

Offline correctness and unchanged regression gates pass. The benchmark actually distinguishes previously recorded and never-recorded facts across processes, records measured overhead including reproof and demonstrates minimal writes. A passing candidate is eligible only for the explicit local API; a measured no-go is documented and the runtime is withdrawn or explicitly retained as an inert opt-in local API with no default activation. No external evaluator, SDK install, live provider or release claim.

### Verification

- `PYTHONDONTWRITEBYTECODE=1 timeout 240s .venv/bin/python -m pytest -q -o addopts='' -p no:cacheprovider -m 'not network' tests/knowledge tests/context tests/code_index tests/context_cache tests/repository_map tests/retrieval_dependencies tests/workflow tests/integration tests/cli/test_feature_context_e2e.py` → all required selectors pass; unexpected required skips block.
- Create `receipt_dir=$(mktemp -d /tmp/opencode/lw-v503.XXXXXX)`, then run `PYTHONDONTWRITEBYTECODE=1 timeout 120s .venv/bin/python -m benchmarks.knowledge_store --output "$receipt_dir/knowledge-store.json"` → the receipt shows actual disposition. One valid timing retry writes `knowledge-store-rerun.json`; retain both.
- Compare `git diff --name-only HEAD`, `git diff --check`, and untracked paths against the pre-existing work and this bundle: no changes to formal V2 tooling, authority/state, protocol adapters, user config or governance.

## Phase Risks, Rollback and Overhead

A finite offline corpus does not prove broad-use readiness. Keep receipts outside checkout and document host/candidate limits. On supported NO-GO, stop rolling out or activating the opt-in API; withdraw only V5-03 runtime code in reverse order unless an explicit inert opt-in retention decision is recorded, retain disposition/evidence, and leave installed state and user data intact. Budget: 120 timing pairs plus bounded controls and warmup within 120 seconds; expected prompt-token overhead zero, added provider calls zero, $0 provider cost. No measurements are implied until the candidate benchmark runs.

## Phase Completion Checklist

Complete Task 4 only with actual receipts and the documentation checkpoint, or a documented equivalent-API/failed-gate NO-GO supported by evidence.
