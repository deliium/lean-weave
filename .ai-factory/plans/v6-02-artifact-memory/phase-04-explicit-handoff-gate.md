# Phase 4: Decide whether explicit handoff needs anything new

Plan: [index.md](index.md)
Tasks: 4
Depends on: Task 1 for the fact audit; Task 3's measurement setup only for the optional paired comparison. Incorporate Task 2 and 3 dispositions at closeout.

## Objective

Decide whether a fresh task needs a prior artifact beyond trusted repo state, ordinary context retrieval, and explicit checked V5 evidence. Native same-feature resume remains a separate capability.

## Current-Code Evidence

| Path | Symbols / relevance |
|---|---|
| `.opencode/skills/aif-warmup/SKILL.md`, `.opencode/skills/aif-implement/SKILL.md` | Existing explicit development-session handoff and state reconciliation. |
| `src/lean_weave/knowledge/{extraction,projection,contracts}.py` | `extract_evidence`, `KnowledgeSelector`, `project_record`, `encode_record`/`decode_record`, `require_current`: fresh evidence and record reproof are different calls. |
| `src/lean_weave/context/packer.py`, `tests/retrieval_dependencies/dev_eval.py` | Existing strict pack and edge/anchor oracle; a match needs exact source and closure witnesses. |
| `docs/v4-execution-contracts.md`, `.ai-factory/plans/v6-01-stage-context-compiler/index.md` | Prior OMP and compiler dispositions, not authority for a new integration. |

## Files to Change

Only this bundle's `index.md` for the gap and disposition. A bounded experiment may use an ephemeral scratch driver. If scoped runtime lands under Task 2, run the existing `/aif-docs` checkpoint limited to the native CLI behavior in `docs/cli.md`, with no governance edits; skip any docs change if no runtime is retained.

## Task 4: Close the separate fresh-task handoff decision

### Intent

Test explicit reuse before proposing any product persistence or integration.

### Implementation Steps

1. In a fresh scratch caller, freeze the `dev_auth` oracle: `auth/routes.py` `handle_login`, its direct import/use and `auth/session.py` `login` definition; report the V5 checked test association only when evidenced in `tests/test_session.py`. Use identical strict `Repository`, `source_paths`, `entry_paths` and host read filter in all arms. Baseline: fresh lookup/selector and `extract_evidence` with no prior data. Hint arm: a `KnowledgeSelector` (canonical path, local name, kind and start line) can direct `project_record` but is never currentness evidence. Checked-artifact arm: generate one record with `project_record` before the handoff, carry its canonical `encode_record` bytes only in scratch, then `decode_record` and `require_current` in the fresh caller. Derive the import/use, target span and test relation again from current extraction/packing; a declaration record does not attest to those edges.
2. Make raw-newline drift, relocation, denied-path, tampered evidence and unrelated checkout separate negatives. A relocated symbol may be re-discovered with a new selector, but that does not validate its previous record. On an explicit stale/denied record, record the typed refusal; do not replace it silently with a fresh positive. No locator may widen the same admitted scope or invent evidence. If direct composition answers the same task with no demonstrated benefit, close **ALREADY COVERED / NO-GO** without the follow-up.
3. Only if the fact lane proves a material gap, measure a bounded follow-up using `multi_file_feature` and `verify_then_repair` and Phase 3's measurement setup. Freeze one necessary prior fact, mandatory oracles and identical configuration per case. Compare the cheapest eligible direct composition against explicit prior record + live reproof. Count production, encoding, lookup, validation and reconstruction in preparation time; require no weaker checks, no extra sends/retries and no worse whole-task input estimate. Freeze the threshold before timing: at least a 15% median reduction over paired preparation-time ratios across both cases, with no case's median worse than baseline. Run two repetitions per arm per case in alternating order. No estimated or scripted metric authorizes a real-cost claim.
4. Close **NO-GO** if the baseline already covers the need, if any correctness/cost gate fails, or if evidence is unavailable. A passing experiment only justifies an approved refinement with a concrete owner-local contract; it does not authorize shipping a new store, importer or OMP adapter. Record the result alongside the native resume findings.

### Required Interfaces and Contracts

- No new production API. One scratch locator is capped at 1 KiB; one separate prior record uses the existing V5 `MAX_WIRE_BYTES` (4,096 bytes). Retain no source bodies and use the existing bounded dependency/expansion caps. No widening or fallback on explicit stale/denied reproof. With no prior artifact, use existing retrieval unchanged.
- V6-01's compiler is committed but unwired and is not a baseline participant or memory authority. Use the committed native V1/V2 paths and existing V5 APIs.
- AI Factory progress belongs to its plan/index and checked repo artifacts. Standalone OMP history, restore, snapshots and counters stay wholly in the host; managed execution remains NO-GO. A new feature obtains a new scope and approvals and may use explicit factual evidence, never inherit actions or approval tokens.

### Requirement Evidence

Original Request items 1–5 and Single Ownership and Measurable Value; ADR-004/005; V5-03/04/07 and V6-01 NO-GO dispositions. Test exact anchor/edge relations, not just a `ready` flag.

### Error Handling and Logging

Use fixed `current`, `stale`, `denied`, `unavailable`, or equivalent existing result categories and aggregate counts. Reject out-of-scope and tampered locators without exposing document bodies, decisions or session metadata in logs.

### Tests

Run `tests/knowledge/test_projection.py`, `tests/knowledge/test_extraction.py`, `tests/retrieval_dependencies/test_dev_eval.py`, `tests/context/test_dependency_coverage.py` and the bounded scratch comparison described above. Use the packaged fixtures, private temp dirs and offline-only scripts; stop the fact experiment within 60 seconds and, if activated, the paired comparison within 180 seconds.

### Acceptance Criteria

Record a reproducible gap/no-gap decision, supported by source/reproof outcomes and the cheapest eligible route. Provider cost, certification and vendor runtime remain unclaimed. No product surface can be added merely for the experiment.

### Verification

```sh
.venv/bin/python -m pytest -q -p no:cacheprovider \
  tests/knowledge/test_projection.py tests/knowledge/test_extraction.py \
  tests/retrieval_dependencies/test_dev_eval.py tests/context/test_dependency_coverage.py
```

For completion, record exact fixture, binding, elapsed time, estimate provenance, and observed outcome; or record why a gated comparison was inapplicable.

## Phase Risks and Mitigations

- A locator can become implicit prompt or approval authority. Keep it read-only, explicit and checked on every use.
- Rollback: remove only temporary experiment artifacts at end of the run. No sidecar, TTL or runtime rollout. If an operator needs forensic records, existing checkpoint/archive policies govern.
- Estimated overhead: zero provider spend. Fact comparison adds zero sends and uses at most one scratch locator or one encoded record per trial with bounded live reproof. Follow-up costs include all local artifact work and request estimates; record actual totals before a decision.

## Phase Completion Checklist

- Record the scope-specific decision and any evidence gaps.
- Complete the documentation checkpoint if and only if the scoped native change lands.
