# Phase 2: Artifact and receipt integrity

Plan: [index.md](index.md)  
Tasks: 3–5  
Depends on: Task 2 for the offline ledger contract; v2-10 Phases 1, 3 and 4. Task 3 can begin independently of Phase 1.

## Objective

Give the existing operator CLI one authoritative path from a pinned source/build to a frozen run and revalidated receipts. A supplied receipt status is never sufficient for eligibility.

## Current-Code Evidence

| Path | Symbols / evidence |
|---|---|
| `benchmarks/release_evidence.py` | `build_parser` has `verify-binding` but no binding producer. `cmd_build` records `inputs_digest` and tool paths; `_load_build_inputs` checks only four keys; `_run_real_uv_build` is given a per-attempt `cwd` without provisioning it. |
| `benchmarks/release_evidence.py` | `build_artifact_binding` computes an embedded proof digest; `verify_artifact_binding` does not validate that digest or match the nested commit/tree/tool identities; `_recheck_preserved_wheels` silently accepts missing path fields. |
| `benchmarks/release_evidence.py` | `freeze_run` hashes a nonce and a partially checked stage list; `cmd_decide` extracts only a string from a pin and never loads/recomputes `release-run.json`. `cmd_offline` trusts CLI config/dataset claims, hashes report bytes without stable references and does not validate the installed report's result. |
| `benchmarks/release_evidence.py`, `tests/test_release_evidence.py` | `decide_release` accepts offline/blind status independently of the full envelope; blind score signature is optional and freeze signature absent. The existing `test_decide_ready_path` demonstrates the inadequate contract using test-only records. |

## Files to Change

| Path | Action |
|---|---|
| `benchmarks/release_evidence.py` | Extend existing commands, validators, publication and decision; keep stdlib-only, standalone `-I -B` behavior. |
| `tests/test_release_evidence.py` | Exercise command wiring and each validator with temporary Git, public synthetic records and bounded local process fixtures. |

## Task 3: Produce and verify artifact bindings

### Intent
Complete the missing v2-10 CLI path and connect both preserved builds to independently pinned bytes.

### Implementation Steps
1. Add `bind-artifact --repo REPO --commit FULL_OID --evidence-root ROOT --build-proof FILE --build-inputs FILE`. Write `ROOT/artifact-binding.json` exclusively after validation. Resolve the proof under `ROOT`; resolve each `preserved_relative` first against the proof file’s parent, then serialize normalized evidence-root-relative references. Retain the original proof and hash it as an external file; embed its parsed object unaltered. Derive `wheel_relative` from the first preserved build, not a free-form CLI wheel selection. Both preserved artifacts must be distinct regular files, with matching expected wheel names and bytes. Never overwrite any evidence.
2. Share validation between `bind-artifact` and `verify_artifact_binding`. Require full Git object commit and matching tree in proof, manifest and requested candidate. Read committed lock, `pyproject.toml` and driver through existing isolated `_git` helpers; validate their digests/blob identities. Require `BuildProofV1`, canonical embedded-proof digest, raw preserved proof hash, exactly two successful indexed builds, four clean observations, no build errors, and actual bytes matching both recorded hashes and the bound wheel. Reject unsupported types, missing fields and ambiguous paths.
3. Make the existing `--build-inputs` document enforceable: require full SHA-256 pins for the Python/Git/uv executable files (`tool_sha256` keyed by existing tool names), build constraints (`build_constraints_sha256`), exact wheelhouse filename→hash inventory (`wheelhouse_sha256`), exact hashed `uv_build` requirement with its identified wheel, candidate wheel filename, and fixed environment/SOURCE_DATE_EPOCH policy. Retain existing path keys and `mode`; record normalized observed identities and raw input document digest. Check manifest against the separately supplied pinned document and rehash the referenced bytes before build and revalidation. Check both sides of each build for drift; provision private HOME, temp, cache and cwd before invoking uv. Apply tracked-byte verification on both sides and limit cleanup to the owned worktrees per v2-10. Stub the real build subprocess in tests; never fabricate real proof.
4. Add `verify-binding --installed-python FILE` to return the installed-wheel verification result as well as binding checks. Use the absolute interpreter in isolated mode to resolve install paths without importing `lean_weave`; confirm the planned environment, reject unverified startup/editable path injection, and require `site_packages` in `verify_installed_wheel` on release paths. Verify that every required RECORD-backed package and metadata file matches the wheel, no extra importable code is present, and the resolved `lean_weave` origin belongs to the checked install. The blind controller reuses this same check before and after each worker. Record successful observations as before/after evidence with interpreter/runtime/artifact identity; retain no secrets.
5. Add an exclusive writer before the first `bind-artifact` publication and reuse it in later tasks. Flush a private exclusive temporary file in the destination directory, publish with a no-replace operation (e.g. same-directory `os.link` on supported Linux filesystems), then flush directory metadata. Keep `_atomic_write_json` for replaceable data only; `exists()` then `os.replace()` races. Fail closed on filesystems without the required semantics.

### Required Interfaces and Contracts
`verify-binding` retains its command and output shape and accepts `--build-inputs`; release-path validation requires the pin. Programmatic records lacking the new required provenance may be read for diagnostics but are ineligible. `build --build-inputs` keeps its CLI; legacy synthetic mode may exercise plumbing but is never release-eligible. Tests must not need actual builds. Keep SHA conventions consistent with existing `sha256_file` and `canonical_digest`.

### Requirement Evidence
Request B.1–3; v2-10 Phase 1 Tasks 1–2. Independently test a valid synthetic bind and a wrong wheel, proof commit/tree, missing preserved artifact or mismatched tool/input pin.

### Error Handling and Logging
Return 1 with stable `binding_incomplete`, `binding_mismatch` or existing build codes for invalid evidence; usage errors remain 2. INFO stage disposition, DEBUG names of validated fields/tool roles, ERROR bounded reason codes; no host paths or environment contents.

### Tests
In `tests/test_release_evidence.py`, exercise `build` → `bind-artifact` → `verify-binding` on a temporary Git repo, each invalid identity on an independent fixture copy, a stub real subprocess requiring provisioned directories, path/symlink rejection and create-once publication.

### Acceptance Criteria
The producer requires no handmade binding JSON, reviewable pinned inputs are checked against build proof and bytes, and any one broken identity blocks binding.

### Verification
`uv run --locked --offline --no-sync pytest -q tests/test_release_evidence.py -k 'build or binding'` — all selected tests pass.

## Task 4: Validate frozen inputs and independent run pins

### Intent
Make the run record reproducible from approved frozen inputs, with the pin outside the mutable evidence tree.

### Implementation Steps
1. Extract a shared run-identity builder/validator from `freeze_run`, using the existing canonical payload (schema version, fresh nonce, artifact ID, policy digest, custodian fingerprint/approval ID, ordered stage expectations). Require defined `offline`, `blind`, and `live` stage expectations exactly once in execution order; each binds `id`, `tool`, `runner_mode`, config, dataset/fixture and schedule digests. Stage-specific preregistration also binds the exact required output roles and required-node/manifest/threshold or blind commitments. Include these claims in the hashed stage expectations. Record source tree and raw manifest/preregistration digests in `release-run.json`. Validate policy owner and approval/effective revision; accept only `live: optional|required`.
2. Keep `freeze-run --manifest --preregistration --output`; add `--policy`, `--repo`, `--build-inputs`, and `--pin-output` for the release path. Validate all inputs before publication. Publish the run record and the full `run-id-pin.json` at the explicit operator-controlled path outside mutable evidence; reject aliases, duplicates and partial prior attempts. Use exclusive complete publication and require a fresh run after an interrupted publication. Do not infer the pin from the run record or receipts.
3. Use `--release-run FILE --preregistration FILE --policy FILE --build-inputs FILE --expected-run-id-file FILE` on release producers/decision in addition to their current provenance arguments. Retain `--expected-run-id` and blind `--run-id`/digest values as optional consistency assertions where already supported; they cannot replace the independent pin. Compare pin `run_id`, `artifact_id` and `created_from` digests with recomputed identity and raw source documents; compare record commit/tree/wheel and every stage field with verified manifest and approved preregistration. Rehash actual configuration, applicable dataset/fixture and schedule documents against their preregistered commitments; blind oracle is separately committed and validated only by the custodian.
4. Have release-mode `freeze-run` produce a signable **unsigned** `freeze.json` (`lw-blind-freeze-v1`) alongside `release-run.json`. Derive its run/artifact identities, preregistration, config, label-free suite, nonce-protected oracle commitment, schedule, gates and capture/scorer hashes from verified inputs; include timestamp and the custodian-approved independence/exposure disposition. Use sorted-key compact JSON (`ensure_ascii=True`, `allow_nan=False`, UTF-8, one trailing LF) for both signable freeze and final score receipts. The custodian verifies the intended inputs and signs the exact bytes externally. Downstream validators compare signed contents to independently pinned inputs and verify those same bytes. The pin, approved policy, expected key fingerprint and OpenSSL identity are controlled outside the writable evidence tree. Check SHA-256 of key DER SubjectPublicKeyInfo and require Ed25519; never use key/tool paths from a receipt or allow `require_blind_signature: false` to waive signatures. No private key or custody approval in the driver.
5. Reuse Task 3’s exclusive writer in the driver and blind tooling. Publish references before their final record: run and freeze before the external pin, capture index before its seal, score results before the receipt. Verify completeness when reading. Interrupted or concurrently claimed slots stay ineligible for reuse; do not overwrite partial evidence.

### Required Interfaces and Contracts
Expose one stdlib run verification function returning verified manifest/run/stage context or typed rejection, used by `offline`, `live`, `decide` and the Phase 3 controllers. The original standalone driver stays importable; capture/score may load a verified absolute external export of this driver via `importlib` after independently checking the exported SHA-256 (no ambient `sys.path` or package installation dependency). Absent or invalid evidence yields *Not ready*; omission of release pins in diagnostics never creates an eligible artifact.

For downstream commands, use `--freeze FILE --freeze-signature FILE` alongside the run arguments; select the verification key/tool through the pinned policy. Stage `config_digest`, `dataset_digest` and `schedule_digest` are lowercase `sha256:<64 hex>` over the corresponding frozen files' raw bytes; each stage describes their explicit paths (`config`, `dataset`, `schedule`) relative to the preregistration directory, held read-only by the operator. Blind `dataset` is the label-free suite and its referenced inventory commitments, not the oracle file. The private oracle commitment is a separate field. The global policy and preregistration digests are raw; `artifact_id` and `run_id` continue to use canonical JSON payloads. Secure references must represent concrete files, not nullable claims.

### Requirement Evidence
Request B.4–6, B.9; v2-10 Phase 1 Task 2, Phase 2 Task 3, Phase 4 Task 7. Cover correct pin, absent or contradictory pin, changed preregistration and swapped signed freeze on distinct test runs.

### Error Handling and Logging
Use stable codes `run_pin_missing`, `run_pin_mismatch`, `run_identity_mismatch`, `preregistration_invalid` and `holdout_invalid`. DEBUG log comparison names; INFO verified stage IDs only; ERROR stable codes without signed body or key material.

### Tests
Extend freeze round-trip and create-once tests in `tests/test_release_evidence.py`; assert exact signable bytes and mutate the run, preregistration, policy and pin independently, including duplicate keys, wrong approval or digest, and a pin inside the evidence tree. Test simultaneous publishers (one wins, no overwrite) and interruption before pin publication (ineligible).

### Acceptance Criteria
All release validation paths reproduce the same run identity from approved inputs. No omitted, borrowed, stale or conflicting pin/freeze is eligible.

### Verification
`uv run --locked --offline --no-sync pytest -q tests/test_release_evidence.py -k 'freeze or pin or preregistration'` — all selected tests pass.

## Task 5: Revalidate receipts and outputs at decision time

### Intent
Build common receipt validation and make the offline and live gates rely on verified runs and actual outputs. Leave the blind gate fail-closed until Task 7 connects the signed score validator.

### Implementation Steps
1. Extend `make_envelope` additively with `source_tree`, `schedule_digest` and `output_paths` (role → normalized evidence-relative path; existing `output_hashes` remains role → digest). Cross-check schema, stage, runtime, run/artifact/commit/tree/wheel/config/dataset/schedule against verified context. Require the exact approved stage output role set in both maps. Contain paths under the specified private root, reject duplicate role/path aliases, escaping symlinks, non-regular files and malformed/duplicate JSON keys. Rehash every reference, including any nested capture index entries; parse the validated bytes rather than reopening unchecked paths. Store verified stage receipts at the existing fixed filenames; disallow ambiguous or duplicate stage publications.
2. In `cmd_offline` and `decide_release`, verify collection/outcomes, supplemental JUnit, installed smoke/matrix/compare results and before/after source and wheel verification. Reuse Task 2’s ledger reader and validate workload isolation for collect, source pytest, both CLI smokes, matrix and comparison. Verify the matrix covers the exact approved case×variant×repeat slots and fixture/settings. Use the installed `wl benchmark compare` path with the verified matrix as both inputs, strategy axis, `v1` / `v2` variants and the committed digest-pinned `benchmarks/validation/v2-08-workflow-thresholds.json`. Match `src/lean_weave/cli/commands/benchmark.py::benchmark_compare`: recorded exit 0, `comparable: true`, expected axis/variants, denominators and gate IDs, no `failed_gates` or `unevaluable_gates`, no incorrect pairs/errors/not-started rows. Bind matrix, thresholds and comparison bytes to that invocation. A zero exit or matching filenames alone is insufficient. Preserve separate source and installed evidence.
3. Bind `cmd_live` to the common run and stage validators and require `decide_release` to check the disposition against the frozen policy, admission and dispatch evidence rather than trusting CLI flags. Preserve a verified blocking regression even if usage is incomplete. Optional live is Not evaluated only for verified no dispatch; incomplete usage is Inconclusive only for authorized activity with separately verified safety and no blocking issue. Missing, unbound, contradictory, unauthorized or unknown activity blocks. Required live needs independently authorized valid `evaluated_pass`; this plan rehearses synthetic dispositions only and adds no dispatch.
4. Map missing, malformed or inconsistent evidence to deterministic gate statuses and reason codes with exit 1 and JSON/Markdown; reserve exit 2 for malformed CLI invocation or inability to publish the decision. Fresh decision directories may differ, but repeated unchanged inputs produce identical decision content. Replace the current permissive positive fixture with validator-level success and a top-level synthetic **Not ready** assertion. Do not provide a synthetic release-eligibility bypass.

### Required Interfaces and Contracts
Keep decision verdict text, command names, output formats and receipt schema families; legacy receipts without required fields remain readable, ineligible. Explicitly marked synthetic records cannot become release eligible even when their internal integrity checks pass. Changes affect only developer/operator tooling.

`offline` retains existing report flags and adds `--collection-ledger`, `--installed-comparison`, `--installed-smoke`, `--installed-verification-before`, and `--installed-verification-after`. Existing `--source-report` is JUnit, `--installed-report` is the matrix JSON, and `--ledger-path` is the executed ledger. Minimum output roles: `source_report`, `collection_ledger`, `ledger`, `required_nodes`, `installed_report`, `installed_comparison`, `installed_smoke`, `installed_verification_before`, `installed_verification_after`, `network_namespace` (workload observations by invocation role). `live` takes a frozen-run-bound `--disposition FILE`; rehash the original measured artifact if supplied. No-dispatch has no usage artifact, never invents a zero token count, and conflicts with any recorded dispatch or measured usage. Keep the fixed `<evidence-root>/{offline,blind,live}-receipt.json` discovery paths and separate decision output. Task 7 connects `--blind-signature FILE` and the final blind gate. Existing `--artifact-sha-before/after` are consistency assertions.

### Requirement Evidence
Request B.7–11, acceptance 2–3; v2-10 Phases 3–4. Cover absent/invalid binding, partially valid receipts, optional verified no-dispatch, required live missing, and clean validator outcomes separately from decision authority.

### Error Handling and Logging
Use stable field and reason codes (`offline_failed`, `artifact_changed`, `holdout_invalid`, `receipt_mismatch`, `output_missing`, `output_digest_mismatch`). DEBUG stage/role mismatch only; INFO gates/verdict; ERROR malformed inputs or unavailable provenance without private bytes or raw paths.

### Tests
`tests/test_release_evidence.py`: stage-specific receipt validation, corrupted/missing outputs, differing identities, strict role coverage and stable repeated decisions. Exercise an actual `wl benchmark compare` on a public workflow matrix with the checked-in thresholds; vary matrix, variants, gate outcomes and recorded exit independently. Cover optional verified no-dispatch, optional incomplete usage with and without established safety, unauthorized dispatch, contradictions, blocking failure with incomplete usage, required unrun and structurally valid synthetic evaluated-pass.

### Acceptance Criteria
Every release verdict depends on the complete verified chain. A legacy, synthetic, ambiguous, partially missing or stale receipt cannot obtain Ready.

### Verification
`uv run --locked --offline --no-sync pytest -q tests/test_release_evidence.py tests/benchmarks/test_live_limits.py` — all selected tests pass.

## Phase Risks and Mitigations

- `-I` excludes sibling imports; verify the exact exported stdlib tool by explicit path where reused, and exercise the real launcher form in Phase 5.
- Signature validity does not establish independence by itself. Operator-controlled policy, pinned key and external custody are prerequisites.

## Phase Completion Checklist

- Tasks 3–5 pass their focused checks; Phase 3 consumes the verified stage contract.
- Update progress only in `index.md`.
