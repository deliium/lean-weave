# Phase 4: Adversarial regression checks

Plan: [index.md](index.md)  
Task: 8  
Depends on: Tasks 2–7.

## Objective

Independently exercise every required rejection against labeled synthetic data, with deterministic reasons and no real release authority.

## Current-Code Evidence

`tests/test_release_evidence.py` has a temporary Git builder and the permissive `test_decide_ready_path`; preserve reusable Git helpers and replace that assertion. `tests/test_release_blind.py` has synthetic fixture and worker patterns and an Ed25519 interoperability test. `tests/release_pytest_ledger.py` supplies actual phased node results for exercising the offline reader.

## Files to Change

| Path | Action |
|---|---|
| `tests/test_release_evidence.py` | Add parametrized integrity matrix with exact stage/reason assertions and CLI exit checks. |
| `tests/test_release_blind.py` | Add paired schedule, scope, measurement, snapshot and label failure cases. |

## Task 8: Prove deterministic rejection of invalid evidence

### Intent
Prevent regressions where a single invalid field or missing file is ignored. A blanket synthetic rejection must not mask missing validation branches.

### Implementation Steps
1. Extend temporary Git/synthetic helpers. Use per-test directories containing only explicitly marked `synthetic` fixtures, public invented source and bounded fake worker output. Verify the unmodified fixture passes each targeted structural validator before mutation. Each parameter alters one independent condition. Exercise direct validators for precise errors and the relevant CLI for nonzero exit, using decision gate assertions independently of the synthetic eligibility gate. For custody plumbing, use verifier spies for the exact message, key and signature routing plus the existing local cryptographic interoperability test. Do not issue custody credentials, approve policy or fabricate an official signature.
2. Cover the following minimum matrix; repeat unchanged malformed decision inputs with fresh report directories and compare verdict/gates/issue codes exactly (not output paths).

| Perturbation | Boundary and expected failure |
|---|---|
| Swap same-named candidate wheel; alter one preserved wheel | Binding rejects bytes even if path and filename are unchanged (`binding_mismatch`). |
| Mismatch source commit or tree in each proof/manifest/receipt role | Binding or affected receipt rejected; vary one identity at a time. |
| Wrong configuration digest | Freeze or targeted receipt rejects the changed config; both offline and blind cases. |
| Tampered result bytes; missing referenced file | Rehash detects `output_digest_mismatch` or `output_missing`; include nested capture file and offline report. |
| Missing pin; conflicting explicit run assertion; reused receipt from another run | No eligible decision, with `run_pin_missing`, `run_pin_mismatch` or `receipt_mismatch`. |
| Invalid preregistration, unknown or duplicate stage/keys, changed schedule | Freeze or revalidation rejects `preregistration_invalid` / `run_identity_mismatch`; malformed outcomes never pass. |
| Substituted label-free dataset, snapshot, or oracle commitment | Blind stage rejects `holdout_invalid`; candidate mismatch also blocks. |
| Missing signature, changed signed bytes, invalid signature, wrong pinned key | Test freeze and scoring independently; each rejects custody verification. A changed capture seal fails rehashing independently. |
| Concurrent publishers or interrupted freeze | An existing file keeps its original bytes; partial freeze lacks a valid pin. |
| Missing or substituted workload isolation observation | Reject even with a passing pytest/benchmark report; same launcher or a passing independent probe is insufficient. |
| Matrix/config mismatch, missing threshold gate, invalid comparison exit | Offline gate rejects despite syntactically valid reports; use checked-in workflow thresholds and a public fixture. |
| Claimed no dispatch with contrary evidence, blocking regression with incomplete counters | Reject the live disposition or preserve `evaluated_fail` as appropriate; no contradictory record can benefit from optional policy. |
| Incomplete paired schedule, duplicate slot, wrong order, repeat mismatch | Reject `pair_incomplete` / `capture_nondeterministic`, despite valid first pair. |
| Scope escape, undeclared file, missing measurement or one cap exceeded | Reject `scope_or_budget_violation`; equality to cap remains valid. |
| Attempt messages and delivered units do not match | Use a public real-worker fixture to exercise separately budget-compliant messages and misbound delivered spans; validation rejects before coverage scoring. |
| Missing, duplicate, malformed or empty scored labels | Reject `holdout_invalid`, including missing vs valid empty control dependency list. |
| Legacy, historical, malformed or mislabeled synthetic artifacts | Cannot satisfy release eligibility. No historical files need to be opened; reuse only existing non-holdout baseline diagnostic coverage. |

### Required Interfaces and Contracts
Tests run offline without access to private evidence, credentials or egress. Invalid bundles must never return 0 or Ready. A valid local synthetic fixture proves component behavior, not end-to-end certification.

### Requirement Evidence
Request Phase D and acceptance 1–9; v2-10 Phase 4 Task 7. Confirm that exact stage-specific reasons still appear when more than one required gate rejects the final decision.

### Error Handling and Logging
Assert deterministic stable codes, no raw exception dump due to malformed evidence and no source/label leakage in CLI output or DEBUG logs. Use harmless sentinels in public test data to test redaction.

### Tests
Run the two release test modules and the offline suite with the release ledger; assert no real provider/network subprocess is launched by synthetic readiness cases.

### Acceptance Criteria
Every matrix row independently fails its intended gate and available decisions deterministically report Not ready; valid synthetic controls exercise the same validator code.

### Verification
`uv run --locked --offline --no-sync pytest -q tests/test_release_evidence.py tests/test_release_blind.py` — all selected tests pass. Repeat full offline ledger verification from Phase 1 after the final docs/CLI checks.

## Phase Risks and Mitigations

- A constructed negative may otherwise fail for a different reason. Assert a passing structural control and a targeted rejection for every case.

## Phase Completion Checklist

- Targeted commands pass; no vendor requests, holdout access or release authority used.
- Update progress only in `index.md`.
