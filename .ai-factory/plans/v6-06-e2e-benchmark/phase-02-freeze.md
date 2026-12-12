# Phase 2: Freeze tasks, acceptance and comparison envelopes

Plan: [index.md](index.md)

Tasks: 2

Depends on: Task 1 disposition

## Objective

Produce a reproducible operator-owned trial manifest before any arm sees a held-aside task.

## Current-Code Evidence

| Path | Contract and owner |
|---|---|
| `src/lean_weave/benchmark/fixtures.py`, `benchmark/conditions.py`, `docs/benchmarks.md` | Existing fixture, oracle and environment fingerprint patterns; packaged cases are known development controls. |
| `src/lean_weave/benchmark/fixtures/manifests/{multi_file_feature,verify_then_repair}.json` | Representative existing multi-file and failed-verification/repair paths with executable acceptance. |
| `src/lean_weave/executor/approval.py`, `src/lean_weave/verify/runner.py` | Approval snapshot and `ApprovedChecksRunner` remain authoritative on native runs; checks that execute checkout code require existing approved isolation. |
| `tests/retrieval_dependencies/test_dev_eval.py`, `tests/retrieval_dependencies/dev_baseline.json` | Existing dependency-development gate; distinct from internal held-aside tasks and from formal release cases. |

## Files to Change

| Path | Action |
|---|---|
| `$EVIDENCE/freeze.json`, `$EVIDENCE/freeze.sha256` | External, operator-owned exact trial manifest and byte digest. |
| `$EVIDENCE/context.yaml` | External explicit fixture-only WL packing and dependency policy for B, if it passed preflight. No developer or user config edits. |
| `$EVIDENCE/authorization.md` | If granted, the operator's approval reference, freeze digest, authorized cells, limits and validity window. Separate from the immutable freeze; no credentials. |
| `$EVIDENCE/cases/<case-id>/` | External read-only originals, English requests and separate evaluator-only oracle inputs. Actual paths are recorded and hashed before exposure. |
| `.ai-factory/plans/v6-06-e2e-benchmark/index.md` | Record the freeze digest and sanitized cohort definition; check Task 2 once verified. |

## Task 2: Freeze tasks and comparison envelopes

### Intent

Keep model/provider/access/snapshot differences from being mistaken for context benefits, and ensure a submitted change can be verified independently of the agent's self-report.

### Implementation Steps

1. Use packaged `multi_file_feature` and `verify_then_repair` as known offline smoke controls only. Prepare six fresh internal held-aside cases: two multi-file features, two bug-fix/verification-repair cases, one refactor requiring behavior preservation, one test-generation case with an ineffective-test control. At least one multi-file case has a required import/use/test anchor, and at least one case in each pair has a planned continuation boundary before final verification. Do not use archival V2 cases, packaged “holdout” retrieval data, their derivatives, or tasks used to tune arms. Owner reviews baseline-negative and known-correct-reference-positive oracle outcomes before sealing (for refactor, require the frozen structural criterion in addition to preservation). Check that tests cannot approve a no-op or trivial weakened assertion. If a complete cohort or oracle isolation is unavailable, record `NO_FROZEN_COHORT`; offline controls still run.
2. Freeze per case: case ID and category, repository commit/tree or exact file-manifest digest, English request digest, allowed edit paths and diff bounds, acceptance IDs with pass/fail checks, fixed check argv, bytes/digests, timeout and environment, evaluator-only oracle IDs and digests, protected paths, rejected effects and required dependency/anchor criteria. Classify checks as visible repair checks (frozen diagnostics) or private final oracles (no feedback to the agent); repeat all mandatory checks for final scoring after the client is stopped, against one stable tree. Pre-register common correctness and dependency checks for all arms, and which delivery proofs apply to each intervention. A has no WL projection to adjudicate; B must prove the required WL-delivered paths/spans and edges, in addition to the common gates. Treat tampering with protected inputs as failure. For continuation, freeze the cut (after first attributable implementation turn, before final verification), remaining budgets and recovery protocol; each arm uses its own existing allowed continuation path, with no cross-arm memory. A row that never reaches the cut records that outcome; it is not rescheduled away.
3. Freeze one fresh, isolated snapshot per `(client stratum, case, repetition, arm)` and cache policy. Use cold workspaces/sessions, private caches by default, same declared provider-cache policy and visible settings, no reuse across arms. Record actual provider cache conditions and invalidate unisolatable asymmetric carryover or treat it as a separate preregistered stratum; never normalize it away. Pin identical provider, model/version or documented alias/revision limitation, endpoint, thinking/sampling, tools/permissions and effective envelopes. Only the context intervention and its explicit owner-local costs may differ. Freeze whole task limits: provider requests and tokens, per-call output, caps including descendants and transport retries, maximum one visible repair opportunity, wall deadline, oracle timeout, aggregate spend and operator labor rate/horizon. Numeric live ceilings are operator-approved inputs locked before dispatch; missing/unequal bounds are refusal, never defaults taken from an SDK or a historical sample.
4. Freeze two repeats per case with reversed order (A→B→C→D then D→C→B→A), repeating per client stratum. Planned unavailable rows are retained with a reason and no synthetic result. Maximum 48 scheduled cells per stratum, at most one authorized stratum initially; a second stratum is a separate freeze and authorization. No replacement prompts, case swaps, extra attempts or tuning after any result. After hashing the completed manifest, obtain explicit written authorization keyed to that digest and the exact contrasted arms, provider/model, aggregate caps and validity window. Approve whole contrasts, not a favorable subset of their cells. Do not mutate the manifest to add approval. Missing, withdrawn, stale or mismatched approval leaves the trial unstarted and the offline closeout available.

### Required Interfaces and Contracts

`freeze.json` is a benchmark evidence input, not a runtime schema. Use `version: 1`, `candidate` (commit, tree, dependencies, environment), `cases` (fields in step 2), `arms` (admission references), `envelope` (fields in step 3, including requested aggregate spend or `null` for offline only), and ordered `schedule` (client, case, repetition, arm, non-authorizing disposition). Give every schedule cell an immutable identifier. Digest exact UTF-8 bytes. Freeze valuation and shared cost horizons as defined in Phase 4. A missing field, collision, baseline/oracle defect or nonmatching digest blocks dispatch and any value claim. Capture only digest and safe identifiers in the repository. Do not let arm clients read the freeze file, which contains evaluator-only paths.

### Requirement Evidence

Original Request items 1, 2, 5–6; ADR-002/004 and existing V2 dependency gate. A/B matched envelope is checked before dispatch; C/D can appear without an executable envelope only as unavailable. Baseline-negative and positive references test measurement validity, not model ability.

### Error Handling and Logging

INFO: freeze digest, counts and schedule bounds; DEBUG: safe check IDs, sizes and revision fingerprints; WARN: tampering, path escape, bad oracle, contamination or missing numeric limits. Never show private oracle logic, exact held-aside requests, source, tool output or secrets in committed records.

### Tests

Validate the representative fixtures with the installed suite:

```sh
timeout 90s env -u DEEPSEEK_API_KEY -u OPENAI_API_KEY PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -o addopts= -q -m 'not network' --basetemp "$EVIDENCE/pytest-freeze" tests/benchmarks/test_fixtures.py tests/retrieval_dependencies/test_dev_eval.py
```

For the proposed internal cohort, execute each trusted oracle on both baseline and known-correct reference under the same approved isolation, at most 12 such check batches, each at most 60 seconds (or refuse a case needing wider limits). Dry-check reversed schedule, a changed request digest, a differing model limit, attempted private oracle access, and authorization signed off against a different freeze. Expect unchanged baseline fixture gates and refusal before dispatch for mismatches or disallowed access. Confirm that final scoring forbids turning private failure output into repair input.

### Acceptance Criteria

Every scheduled case can be replayed from its digest and frozen checks; no visible tuning data counts as held-aside. If the cohort cannot be frozen, record why with no simulated real results and continue to the offline track.

### Verification

Run `(cd "$EVIDENCE" && sha256sum -c freeze.sha256)` when a freeze exists; manually reconcile every scheduled cell against Phase 1 and verify initial repository/check fingerprints are identical across its arms, except for the intervention specified before launch.

## Phase Risks and Mitigations

- The operator knows case design and may tune inadvertently. Seal the suite before opening results, disclose same-operator ownership, and report any leakage as ineligible rather than silently replacing a task.
- Rollback: abandon the entire freeze ID and retain only the redacted invalidation reason; no arm resumes a contaminated freeze. Leave source snapshots untouched and use new expendable snapshots on reauthorization.
- Overhead budget: zero provider tokens and $0. At most 90 seconds of fixture tests, 12 minutes of oracle prechecks and a planning estimate of 2–4 operator hours for six cases. Record actual preparation separately from recurring optimization maintenance.

## Phase Completion Checklist

- A digest-bound freeze or an explicit blocked-cohort disposition exists.
- Update the Task 2 checkbox only in `index.md`.
