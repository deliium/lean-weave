# Phase 1: Gap and fixtures

Plan: [index.md](index.md)
Tasks: 1
Depends on: none; V5-07 internal baseline, V3 `FeatureService`, and V4 contract decisions are evidence prerequisites, not installation prerequisites.

## Objective

Recheck the missing contract before runtime edits and freeze an offline oracle that can distinguish existing packing from the requested compiler.

## Current-Code Evidence

| Path | Symbols / evidence | Why it matters |
|---|---|---|
| `src/lean_weave/context/provider.py`, `src/lean_weave/contracts/context_provider.py` | V1 stage projection and its public contract | Existing context selection remains the baseline. |
| `src/lean_weave/workflow/context_lifecycle.py` | `prepare_plan`, `prepare_tool_stage`, `_round` | Current V2 prompts already preserve their supplied hard sections and use checked source; there is no six-stage package or reproducible package identity here. |
| `src/lean_weave/knowledge/extraction.py`, `src/lean_weave/knowledge/projection.py` | `extract_evidence`, `require_current` | Existing exact witnesses cover facts, not stage requirements, package budgets or delivery. |
| `src/lean_weave/benchmark/fixtures/retrieval/trees/dev_auth/` | `auth/routes.py`, `auth/session.py`, `decoy.py` and `src/lean_weave/benchmark/fixtures/retrieval/trees/dev_auth/tests/test_session.py` | Existing positive and negative controls; copy to a disposable temp checkout, never edit the corpus. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/workflow/test_stage_context_packages.py` | Create only on confirmed gap | Add a baseline characterization and shared six-profile fixtures; add candidate tests in later phases. |
| `index.md` in this bundle | Update | Record the execution HEAD, evidence, and disposition against Task 1. |

## Task 1: Recheck the gap and freeze the offline oracle

### Intent

Prevent a second retrieval path and prevent an implementation based on assumptions about existing gates.

### Implementation Steps

1. Resolve `git rev-parse HEAD` and `git rev-parse HEAD^{tree}`. Reread the inventory seams and accepted ADRs at that revision; if the binding has changed, check the behavioral differences before using these fixtures.
2. Characterize V1, V2 with and without closure, and explicit V5 extraction. Demonstrate one positive dependency/anchor case and one refusal. Show that the existing ready V2 pack and V5 evidence batch cannot jointly supply the ordered, budget-protected requirements of all six profiles, a revision-bound package identity and one delivery projection through the existing supported inputs alone. Do not characterize missing stage enums as a transition defect.
3. Freeze fixtures from the existing `dev_auth` tree: required anchor `auth.routes.handle_login`, whole import `from auth.session import login`, target `auth.session.login`; never substitute `logout` or `decoy.py`. Copy to pytest `tmp_path`. Record origin, use line, import span, and target span from the fixture before running the candidate. Keep the importer admitted and deny the target in one negative. Show whether stock V2 still reports complete or emits only an import declaration; the candidate must refuse either way. Pair this with an import intentionally declared external by the trusted local fixture, and the same import without that declaration. Include a required test witness with a checked selector in a source profile. Use ordinary dictionaries/expected values in Task 1 so baseline tests do not depend on Task 2's new types.
4. Freeze one descriptor per profile using the Phase 2 matrix, with independent must-keep rows and caps. Add a native legacy-plan case where a literal criterion is only in `FeatureState.request` and omitted from the model's task description and reconciliation. Use the authentic `FeaturePlan`/`ImplementationTask` input path, not a fabricated new field.
5. Name the actual caller, normal entry point and a reproducible adverse outcome: what authoritative requirement, dependency or delivery proof is missing and what effect that has for the caller. A missing enum, DTO or hypothetical future OMP consumer by itself is insufficient. For each capability record its owner, current supported path, reproduced result or evidence limit, and incremental cost of change. Compare unchanged V1/strict V2 as applicable, composition of supported V2 and explicit V5 APIs, a narrow fix in the current owner, and the full package. Recheck recorded OpenCode, OMP and Herdr overlap and the installed AI Factory plan/implement/verify workflow; distinguish documented or historical capabilities from current reproduction. No new vendor probes requiring execution, install, credentials or model calls.
6. Before any prototype, freeze the cheapest eligible comparison arm and the Phase 4 whole-task rule. Reuse the existing `multi_file_feature` and `verify_then_repair` runner fixtures; preserve their checks, fixture oracles and scripted responses. Include the reproduced caller case if those fixtures do not exercise it. Record identical required contract, scopes, envelope, checks and stopping conditions, baseline variance, a fixed repetition/order protocol, a primary outcome and minimum meaningful margin, and maximum acceptable local runtime and maintenance overhead. Quantify maintenance using proposed touched production seams, new interfaces/flags, and ongoing regression and support obligations; state numeric ceilings for measurable quantities. A correctness/contract benefit must be an observable failure repaired through the normal path, with the same required inputs and checks in both arms and within the frozen overhead ceilings. An efficiency benefit needs an observable improvement across the whole task; initial input counts alone are ineligible. Set the rule from the baseline and caller need, without candidate results.
7. Record **GO for a bounded prototype** only if the caller gap survives the alternatives and a comparable value evaluation is feasible. If existing behavior suffices, close **ALREADY COVERED**. If existing APIs can be reused or a smaller owner-local fix suffices, document that path and stop the compiler proposal. If the boundary, evidence or value case is blocked, record **NO-GO**. Cite the evidence and mark later tasks inapplicable on closure.

### Required Interfaces and Contracts

- Reuse the installed test environment, fixture corpus and existing `PackRequest`/`PackResult`, `FeatureState`, and `EvidenceBatch`. No product API yet.
- Oracle records exact required requirements/anchors/closure and expected refusal codes by stage. Neither retrieval results nor V5 observations define the oracle.

### Requirement Evidence

- Original Request items 1–4 and decision gate; ADR-002/004; V5-04 and V5-07 outcomes. Exercise at least one source-bearing and one metadata-only case using genuine checked source or existing plan/state shapes.

### Error Handling and Logging

- No product logging changes. Offline audit output records exit status, revision, case IDs and counts only. Missing tooling or an unrepeatable baseline is an explicit blocker, never a pass.

### Tests

- Keep at most six positive stage fixtures plus focused adverse variants. Use existing offline guards and tmp paths. Refuse a baseline comparison if a baseline arm changes admitted source, model envelope, dependency policy, required criteria, or token counter without labeling the difference.

### Acceptance Criteria

- Exact current gap or audited closure is evidenced. Prototype GO requires a failing normal-path case, a single-owner alternatives comparison, and a frozen whole-task decision rule. Every fixture has independently declared acceptance and evidence; package-specific tests have not modified the existing development gates.

### Verification

- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/workflow/test_context_lifecycle.py tests/context/test_dependency_coverage.py tests/knowledge/test_extraction.py tests/retrieval_dependencies/test_dev_eval.py tests/integration/test_cli_parity.py`
- On GO, also run `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/workflow/test_stage_context_packages.py -k baseline`. All collected baseline cases must pass.

## Phase Risks and Mitigations

- Historical receipts are not execution-HEAD evidence. Rerun the bounded tests and track the new identity; do not relabel historical holdout cases.
- Rollback: drop only the new test fixture module if the gap is disproved; leave existing fixtures and verification intact.
- Estimated overhead: no new runtime tokens or calls, $0 provider cost. The planning baseline took about 10 seconds of pytest time on this machine; later timings are observations, not ceilings.

## Phase Completion Checklist

Record GO or scoped closure, confirm the baseline and update Task 1 in the index.
