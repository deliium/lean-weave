# Phase 2: Measure fact quality, repeated analysis and retrieval

Plan: [index.md](index.md)  
Tasks: 2  
Depends on: Phase 1 / Task 1 for bound source and pinned inputs. Held-aside capture additionally requires the frozen split/scoring and the development controls below. It does not wait for the installed-wheel lane.

## Objective

Establish whether a retained observation changes local work for the same checked answer, and whether direct evidence is useful without losing any required source.

## Current-Code Evidence

| Path | Symbols / sections | Why it matters |
|---|---|---|
| `src/lean_weave/knowledge/projection.py`, `knowledge/extraction.py` | `project_record`, `require_current`, `extract_evidence` (paths under `src/lean_weave/`) | Live source proof; test/config syntax observations remain available without a persistent store. |
| `src/lean_weave/knowledge/store.py` | `FactSelector`, `FactResult`, `KnowledgeStore.query/refresh/prune` | Exact prior-observation lookup after live reproof, with typed refusals and recognized selector shapes only. |
| `benchmarks/knowledge_overhead.py`, `benchmarks/knowledge_store.py` | Candidate-bound offline receipts documented in `docs/knowledge-records.md` | Reuse timing/storage and refusal controls; historical timing misses remain part of the disposition. |
| `src/lean_weave/context/packer.py`, `src/lean_weave/context/dependency_coverage.py`, `tests/retrieval_dependencies/dev_eval.py` | `ContextPacker.build/expand`, `DependencyAnalyzer`, `interval_fully_covered`, `run_case_arm` | Score delivered source against required spans, not ranked paths or an inferred graph alone. |
| `docs/knowledge-records.md`, `docs/context-packing.md` | Authored operator guides | Existing baseline for usefulness; no focus-doc renderer assumed. |

## Files to Change

| Path | Action |
|---|---|
| `$E/knowledge-overhead.json`, `$E/knowledge-store.json`, `$E/dependency-dev.json`, `$E/{dev,holdout}/facts-retrieval.jsonl`, `$E/{dev,holdout}/docs-rubric.jsonl` | Private external receipts. No new tracked tests, fixture package, runtime module, or CLI. |
| `$E/pairs.py` | Only if existing harnesses cannot feed the frozen pair manifest: scratch-only driver for the sequence below, calling public product APIs and existing dev scoring helpers. |
| `index.md` | Update only Task 2 progress after verification. |

## Task 2: Score direct proof, retained observations, and delivered source

### Intent

Separate semantic correctness from a storage hit, and local repeated-work savings from text-size changes or provider usage.

### Implementation Steps

1. Run existing overhead/store harnesses and the required dependency dev gate first. Use their original gates, fixture pins, and receipt limits. Historical receipts and freshly run development cases are development controls only. The stock retrieval/all benchmark loads its entire packaged catalog before case filtering, so it must not be used to isolate this split. For the real-source development case use `src/lean_weave/context/render.py` and `src/lean_weave/context/models.py` with the declared-signature scenario from `docs/knowledge-records.md`; anchor intervals to Task 1's pinned source, not stale historical line numbers.
2. For each frozen paired fact case pin identical revision, `Repository(..., strict_source=True)`, canonical `source_paths`, `entry_paths`, selector and read filter on both arms. In A, `extract_evidence` supplies the exact checked observation selected by the fixture. In B, use `query` and, on `missing` or `stale`, at most one `refresh` of that exact selector when the caller is authorized to store; no retry, refresh or wider scope on conflict/denial or an unsupported shape. Retain both B outcomes and use the final result for the serving comparison. Measure cold serving (`query` + required `refresh`), warm serving (seeded `query` in a second process, same checkout/owner), and post-edit serving (query and any required refresh) versus A at the corresponding revision. Measure bare cold/stale `query` separately as refusal controls, not as faster answers to a positive case. For deliberate mutations establish the oracle per revision; a moved declaration outside the exact selector is a refusal unless the case independently specifies a new exact selector. Unsupported store kinds are live-only or refused and excluded from the store saving claim.
3. Alternate AB/BA order for each paired profile and repetition. Use isolated fixtures and a private cache base per case/repetition, with identical initial bytes and mutation schedule; when sharing one read-only fixture snapshot between arms, establish the final snapshot before changing it. Prime the warm store before the measured pair; account for prime and other setup separately, without charging refresh twice. Use equivalent process boundaries in both arms; keep process startup separate or in both totals. Freeze one unscored warmup and five repetitions per profile, maximum eight held-aside cases and eight development cases. Existing harnesses keep their own defaults. For work counters use one separately labeled diagnostic repetition if instrumentation affects timing. Count actual bytes read, AST parses or graph rebuilds only at observed boundaries, otherwise mark that counter unavailable.
4. Score both arms against the manually frozen oracle, not against each other alone. Resolve `EvidenceObservation.origin/target` indices via `EvidenceBatch.evidence`; classify a unique eligible exact file anchor/signature or import with a target as verified syntax, and a reference candidate as inferred. Match kind, derived state, origin/target paths and spans, and live digest evidence; compare the observation's `line/depth/value` with `FactResult.fact.reference_line/depth/relation` for the reference-candidate shape only. Do not invent a retained signature text field. Reject duplicate matches or an ambiguity issue at the selected origin. Count a prior hit only for a seeded, current result returned directly by `query`; a result served by refresh is never a hit. `inferred` remains non-authoritative even if reused. Require no retained payload for `stale`, `missing`, `conflict` and no authoritative payload on refusal. A correctly detected stale row is distinct from stale evidence delivered to a caller.
5. On the same relevant cases, run the unmodified V2 dependency-enabled packer baseline with the frozen budgets. For the experimental arm keep the same pack and compare an external, separately metered proof attachment only if it was checked against that case's exact current input snapshot and the full combined rendered request fits the same predeclared character and token caps (`ConservativeByteCounter.count_request` on the complete request). Otherwise mark the attachment refused and retain the pack unchanged. Never trim required source, treat a knowledge pointer as an interval, or send the attachment to a provider. Score complete digest-matched anchor and dependency intervals, bytes/units of the delivered pack, attachment bytes and the conservative estimate tagged `estimate_only`. Compare required delivery per case, catch issue/blocked/refusal states, and keep positive/negative cases and V2 cache cold/warm separate.
6. Test docs usefulness as operator evidence: compare the same authored guides alone and with an optional checked proof appendix for the frozen questions. Reveal only the guide/appendix and question to the answerer; reserve the rubric for scoring, vary order across comparable questions, and record scorer identity as role only and any repeat/exposure bias. Record correct supported answers, correct abstentions, wrong answers/citations, time and manual source lookups per arm. If the operator comparison is unavailable, run deterministic citation/answerability checks, and mark human usefulness/time unavailable. The appendix experiment measures evidence usefulness, independently of how a fact was obtained; it does not measure storage reuse.

### Required Interfaces and Contracts

- The store accepts `file_anchor`, `declared_signature`, `static_import`, and `static_reference_candidate`; the last is inferred. `query` is read-only and `refresh.changed` counts committed writes. Keep caller filter and source admission authoritative; use an existing 0700 external base and a scratch 32-byte owner. Unsupported facts go through live proof or refuse; no silent conversion.
- Output one JSONL row per case/arm/profile/repetition containing manifest digest, opaque case ID, split, typed query/refresh/final outcomes where applicable, answer/refusal class, prior-hit flag, oracle counts, elapsed ns by operation plus serving total, observed counters, write/storage counters, packed and attachment bytes, and evidence availability. Label equivalent serving pairs separately from refusal controls, incomplete pairs and diagnostic rows. Keep all attempts for accounting. No fact bodies, absolute paths, secrets, transcripts, task text, or holdout oracle contents in summary rows. Keep development and holdout rows in disjoint outputs during capture (separate directories with the same receipt names).
- Metrics: `correct_verified / emitted_verified`, `stale_authoritative_deliveries / authoritative_deliveries`, `stale_refusals / deliberate_stale_probes`, per-case `covered_required / required` for anchors and dependencies separately. Report counts as well as ratios; denominator zero means unavailable. An all-refuse arm fails the positive controls. Reuse records prime/query/update/prune elapsed and CPU work if measured, writes, bytes on disk and separately labeled cold/warm timings.

### Requirement Evidence

Original Request work items 2–4; ADR-004; `docs/knowledge-records.md` (Authority and limits, Explicit observation store, Offline disposition); V5-03/04/05 dispositions; `tests/retrieval_dependencies/` development gates. Valid held-aside answers and positive delivery must pass alongside refusal controls.

### Error Handling and Logging

DEBUG: split, opaque case ID, arm, typed code, counts, elapsed and provenance digest. INFO: receipt status. On a timeout, missing provenance or a mismatched arm, retain the receipt and mark the affected comparison inconclusive. Wrong verified fact, stale delivery, lost required interval, unintended write or scope violation is a hard fail. Never print contents or enable verbose product HTTP logging.

### Tests

Run the component benchmarks from `$E/source-git` with `$PY_GIT` bound to its committed source; run the tests from Task 1's source-suite root with `$PY`. All commands use Task 1's locked offline environment and external scratch base:

```sh
timeout 120s "$PY_GIT" -m benchmarks.knowledge_overhead --output "$E/knowledge-overhead.json"
timeout 120s "$PY_GIT" -m benchmarks.knowledge_store --output "$E/knowledge-store.json"
timeout 300s "$PY" -m pytest -p no:cacheprovider -m 'not network' \
  --basetemp="$E/phase2-pytest" tests/knowledge tests/retrieval_dependencies
timeout 300s "$PY" -m tests.retrieval_dependencies.dev_eval \
  --arms v1,v2,candidate --latency-repeats 0 --output "$E/dependency-dev.json"
```

Capture `$?` for `knowledge_overhead` and `knowledge_store`: exit `0` is a pass, and exit `1` is a valid recorded `NO-GO` only when the receipt carries the expected disposition; any other exit or refusal is `FAIL`. Keep the receipt either way and do not run these harnesses under `set -e`.

The dev evaluator's `candidate` is V2 dependency coverage, not V5. For an external driver, cap each split at 300 seconds; use a distinct scratch working directory and enforce frozen case and repetition counts before any iteration. Verify that a cold positive includes both B operations, a cross-process warm hit is read-only, and a stale no-payload control is excluded from positive serving latency. Reuse the store tests for those public behaviors. Validate one development row for each expected state and reject one intentionally tampered receipt or wrong-digest interval before opening the held-aside inputs. No changes to the existing dev baseline or gates are permitted.

### Acceptance Criteria

All required semantic controls and the existing dependency gates pass. No incorrect verified fact, stale authority, or per-case required interval loss. Report measured reuse cost even when zero/negative; preserved correctness alone never qualifies as reduced analysis. Record operator usefulness with its controls and limitations or mark it unavailable.

### Verification

Recompute counts and denominators from receipts, verify split and manifest identities, and attest that refused and over-budget arms delivered no claimed extra evidence. Record pack size separately from any token estimate.

## Phase Risks and Mitigations

- Warm SQLite/OS cache or an unchanged slot can masquerade as skipped semantic work; require matched case lifecycle, independent oracle and separate work counters. Do not call one noisy timing sample a savings result.
- Rollback: stop the scratch caller and cease constructing `KnowledgeStore` or attaching experimental evidence. Keep receipts and scoped scratch separate; do not clear a user's caches.
- Estimated provider overhead: **0 live sends, 0 billed tokens, $0**. Local time/disk are measured, not estimated token savings. No upper-bound cost claim from the timeouts.

## Phase Completion Checklist

- Semantic and dependency gates, reuse measurements and usefulness status are independently identifiable.
- Update Task 2 only after scoring and recording any failures or unavailable evidence.
