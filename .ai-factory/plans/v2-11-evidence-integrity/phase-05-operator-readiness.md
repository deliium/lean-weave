# Phase 5: Operator readiness

Plan: [index.md](index.md)  
Task: 9  
Depends on: Task 8 and all producer/consumer contracts in Tasks 2–7.

## Objective

Make the v2-10 operating procedure executable after external approval, and verify only its local synthetic mechanics.

## Current-Code Evidence

`docs/v2-release-evidence.md` documents an unimplemented artifact-binding production step, an optional-looking decision pin, and no complete paired-capture/score CLI sequence. `benchmarks/release_evidence.py` and the two existing blind scripts define the operator surfaces. `docs/v2-readiness.md` is historical, not a runbook to edit.

## Files to Change

| Path | Action |
|---|---|
| `docs/v2-release-evidence.md` | Revise the present runbook in place; include file shapes, ordered commands and authority boundaries. |
| `tests/test_release_evidence.py`, `tests/test_release_blind.py` | Extend existing tests with command-line/readiness smoke checks if parser coverage does not already exercise each form. |

## Task 9: Document and rehearse the existing operator sequence

### Intent
Give an approved operator an unambiguous evidence collection order and describe precisely what developers cannot supply.

### Implementation Steps
1. In the existing runbook specify the approved candidate record kept externally: approval identity/revision, full Git commit/tree, exported driver/capture/scorer blob and byte hashes, lock and `pyproject.toml` digests, artifact ID and SHA-256 of wheel, pinned build-input byte digest and evidence root. The post-build approval record completes this identity before freeze; do not invent a separate signing or policy approval system.
2. Specify approved tool/binary verifiers and manifest fields from Task 3 (pinned Python/Git/uv/uv_build, hashed constraints, exact wheelhouse inventory, flags, wheel filename, reproducibility settings), plus OpenSSL, `rg`, and the pinned namespace launcher in their relevant tool/runner profiles. Document exact schemas/files and relative-path rules for policy and preregistration from Tasks 4–7: policy owner/approval and live disposition; independent custodian key fingerprint and approval; stage tools/modes, config, input/oracle/dataset commitments, exact schedule/caps, required nodes, offline and blind gates, and artifact outputs. Show placeholders only for independent inputs and numerical release caps.
3. Provide literal commands consistent with implemented `--help`, using `<pinned-python> -I -B` on verified external exports. Sequence: approve candidate/manifests → `build` → `bind-artifact` → `verify-binding` → install and verify wheel/`RECORD` → custodial suite/labels preflight → `freeze-run` with independent `--pin-output` and unsigned canonical `freeze.json` → custodian verifies and signs the output bytes → pytest collect/run and installed three-repeat workflow smoke/matrix/compare through the checked workload launcher → `offline` → label-free captures through the same isolation contract → seal index → restricted `score` once and custodian signs → `live --disposition` records verified no-dispatch under approved optional policy → `decide` with independent pin, raw reports and both custody signatures. Document the exact approved workload/namespace preflight and what it must record for each invocation; distinguish a launcher capability probe from evidence attached to a workload. List fixed references, flags, exact pinned workflow thresholds file, output roles, exit codes and preservation on failure. Required live is an external authorization/blocker.
4. Document custody: independent author and reviewer, separate OS identities or equivalent enforcement, sealed original corpus and private labels, access log, external keys and signatures, trusted audit access and private retention, no real holdout in the dev checkout, retire on disclosure/failure per v2-10. Explicitly distinguish verified developer tooling from external candidate/policy/cap approval, actual reproducible build and isolation attestations, independent holdout execution/signatures/run-pin custody, live admission and release certification/publishing.
5. Verify every command shape with the actual isolated parser and reviewed flags. Rehearse test-only stages with temporary fixtures, real context adapters on public synthetic source, the comparison CLI with the checked-in workflow thresholds, and a no-dispatch live disposition. Assert no real provider calls, no exposure and deterministic Not ready. Run the full marked offline suite after code changes. Where the local runner lacks namespace privileges, distinguish developer-only suite results from the unresolved release isolation gate, without touching the historical readiness report.

### Required Interfaces and Contracts
Keep the existing runbook as operator entrypoint. No workspace-local default custody paths, no invented identities, no implicit live policy. Examples of artifact paths and CLI placeholders do not confer approval.

### Requirement Evidence
Request Phase E and acceptance 1, 6–9; v2-10 Phases 1–4; `.ai-factory/RULES.md`. Verify source and installed runtime syntax, the optional no-dispatch workflow, and missing-approval behavior.

### Error Handling and Logging
Document exit 0/1/2 for `decide` and blocking reasons, explain redacted INFO/DEBUG output and private file handling. Synthetic rehearsal logs test outcomes and aggregate statuses only.

### Tests
Run parser `--help` on all documented stages (`build`, `bind-artifact`, `verify-binding`, `freeze-run`, `offline`, `live`, `decide`, `validate-suite`, `score`, `verify-signature`, capture installed/worker), and run synthetic end-to-end negatives via existing test modules. Full suite must contain all required nodes and no required skips.

### Acceptance Criteria
The documented operator commands match the implemented parser and state transitions; only synthetic rehearsal was executed; missing independent evidence prevents certification.

### Verification
`uv run --locked --offline --no-sync pytest -q tests/test_release_evidence.py tests/test_release_blind.py` and the full offline commands in Phase 1 — all selected tests pass and required-node checks are green. Run the documented `-I -B ... --help` commands against verified temporary exports.

## Phase Risks and Mitigations

- Tooling readiness and candidate certification are distinct. Keep any real approvals, labels, signer material and decision evidence in the custody archive; report missing prerequisites rather than improvising them.

## Phase Completion Checklist

- Runbook commands match executable tooling and synthetic rehearsal passes.
- Final offline ledger passes and the outside-authority prerequisites are listed.
- Update progress only in `index.md`.
