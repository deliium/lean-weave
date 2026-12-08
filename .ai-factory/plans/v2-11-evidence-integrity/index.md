<!-- aif:plan-mode:ultra -->
# Ultra Implementation Plan: V2 Release Evidence Integrity and Blind Evaluation Tooling Hardening

Plan ID: `v2-11-evidence-integrity`  
Mode: ultra  
Branch: `main` (planning checkout; use this explicit plan path for discovery)  
Created: 2026-12-08  
Inspected baseline: `8f88329` (`release evidence`)

## Original Request

Plan ID: v2-11-evidence-integrity
Plan Title: V2 Release Evidence Integrity and Blind Evaluation Tooling Hardening
Milestone: V2 Release Hardening

Dependencies:
- v2-09-retrieval-generalization
- v2-10-release-evidence

Goal:
Correct verified release-evidence integrity defects and offline verification regressions so that an independently controlled operator can subsequently execute the approved V2 release protocol.

Authority:
- RULES.md and accepted ADRs remain authoritative.
- ADR-002 requires the minimal deterministic Python orchestrator.
- Preserve existing V1 default behavior.
- Do not change retrieval algorithms or holdout thresholds.
- Do not modify historical evidence.

Before planning:
1. Inspect the current repository and actual source implementation.
2. Reproduce each reported defect independently.
3. Reuse existing v2-10 tooling and interfaces.
4. Do not implement unrelated infrastructure.
5. Do not create a new release protocol.

## Phase A — Offline regression repair

1. Investigate the failing end-to-end context test expecting `lean_weave.app.create_llm_provider`.
2. Determine whether the actual defect is in source selection, configuration, or the test.
3. Repair the underlying behavior without weakening the intended test contract.
4. Investigate the two retrieval-search tests incorrectly skipping because of shared `shutil.which` monkeypatching.
5. Fix test isolation.
6. Run the full offline suite.
7. Require zero failures and zero skips of required test nodes.
8. Preserve V1/V2 retrieval quality and budgets.

## Phase B — Artifact and receipt integrity

1. Add the missing command for producing `artifact-binding.json`.
2. Validate build-proof commit and source tree identity.
3. Verify wheel hash and pinned build input identities.
4. Require an independently pinned run ID.
5. Recompute run identity from approved frozen inputs.
6. Reject missing or inconsistent run pins.
7. Cross-check every offline and blind receipt against:
   - artifact ID
   - commit SHA
   - source tree
   - wheel SHA-256
   - configuration digest
   - dataset digest
   - frozen run identity
8. Rehash every referenced output artifact.
9. Verify freeze and scoring signatures using the pinned custodian public key.
10. Reject missing, swapped, stale, or corrupted receipts.
11. Fail closed on ambiguous provenance.

## Phase C — Blind evaluation tooling completeness

1. Implement the approved three paired repeats.
2. Enforce the preregistered alternating arm schedule.
3. Record required context-size measurements.
4. Verify scope and token-budget constraints.
5. Validate source digests, snapshot identities, unique symbol IDs, and source intervals.
6. Validate required corpus structure and labels.
7. Bind blind receipts to the frozen configuration, dataset, schedule, capture outputs, and candidate artifact.
8. Preserve hidden labels and evaluator isolation.
9. Do not create or reuse a development holdout as fresh release evidence.
10. Do not run a real blind evaluation during implementation.

## Phase D — Adversarial testing

Create synthetic, clearly labeled test-only evidence.

Test:
- swapped wheel
- mismatched source commit
- wrong configuration digest
- tampered result bytes
- missing output file
- missing run-ID pin
- incorrect preregistration
- substituted dataset
- invalid signatures
- incomplete paired schedule
- scope and budget violations
- missing or malformed labels

Every invalid evidence bundle must produce a deterministic rejection.

## Phase E — Operator readiness

1. Document the real evidence collection sequence.
2. Specify the approved candidate record.
3. Specify pinned build-input manifest requirements.
4. Specify release policy and preregistration requirements.
5. Specify external custodian prerequisites.
6. Verify commands are executable and consistent with the implementation.
7. Run only offline synthetic readiness tests.
8. Report which requirements remain outside the developer's authority.

Acceptance criteria:
- Full required offline suite passes.
- Evidence cross-binding defects are fixed.
- Invalid receipts cannot obtain a READY verdict.
- Three-pair blind schedule is supported.
- Context-size and scope gates are enforced.
- Existing interfaces remain compatible.
- No real holdout labels are exposed.
- No paid LLM calls occur.
- No release is certified without real independent evidence.

Out of scope:
- New retrieval algorithms
- LangGraph
- MCP or ACP
- Autonomous policy approval
- Generating independent custody credentials
- Fabricating signatures
- Real blind evaluation
- Live DeepSeek evaluation
- Publishing or tagging a release

Generate implementation-ready ultra phases with explicit file changes, tests, dependencies, and acceptance criteria.

Save with exact ID:
v2-11-evidence-integrity

## Settings

- Testing: yes
- Logging: verbose
- Docs: yes
- Verification: normal workflow, plus the explicit full offline and required-node gates below.
- Plan dependencies: [v2-09-retrieval-generalization](../v2-09-retrieval-generalization/index.md), [v2-10-release-evidence](../v2-10-release-evidence/index.md).

## Roadmap Linkage

Milestone: "V2 Release Hardening"  
Rationale: User-supplied milestone; applies the existing v2-10 evidence protocol before operator execution. The exact milestone name is absent from `.ai-factory/ROADMAP.md`; this plan does not add or complete a roadmap item.

## Requirements Reconciliation

Authority: The Original Request, `.ai-factory/RULES.md` and accepted ADRs govern scope and product behavior; v2-09 governs development vs holdout discipline and v2-10 governs the existing release protocol. `docs/v2-release-evidence.md` is the operational guide; older command examples and permissive implementation/tests yield to the explicit independent-pin and signature requirements in the request and v2-10.

| Decision / supported combination | Source path and section | Verification evidence |
|---|---|---|
| V1 defaults unchanged; V2 strict L1 evaluation only in tooling; no new product CLI or orchestrator | `.ai-factory/RULES.md`; `.ai-factory/adr/ADR-002-orchestrator-langgraph-vs-minimal.md`; v2-10 Phase 2 Tasks 3–4 | Full offline default-path regressions; scoped synthetic capture. |
| Source regression and installed-wheel evidence are separate; required offline test nodes must all pass | v2-10 Phase 3 Task 5 and request A | Real `src/lean_weave/app.py` through CLI; phased ledger; existing `benchmarks/validation/v2-08-workflow-thresholds.json` exercised by the documented installed workflow comparison and read-only synthetic validation. |
| Isolation applies to the workload that produced the evidence, not a separate successful probe | v2-10 Phase 2 Task 3 and Phase 3 Task 5 | Per-launch namespace checks plus artifact/exit binding; reject substituted launch observations, reachable parent listener and an ownership-incompatible runner. |
| Real vs synthetic vs archival: only verified real evidence can contribute to eligibility; tests use synthetic validation and public development fixtures | v2-09 evaluation discipline; v2-10 Phases 1, 2 and 4 | Synthetic matching build/record can pass structural validation but remains ineligible; historical catalog existence only. |
| Artifact + independent run pin + custody + complete outputs are jointly required; missing or invalid evidence is deterministic Not ready | Request B; v2-10 Phase 1 Task 2, Phase 2 Task 3, Phase 4 Task 7 | Negative matrix in Phase 4; unchanged re-verification produces identical decision content. |
| Blind schedule: three paired alternating repeats; both start orders supported when preregistered; budgets and source coverage come from the same sealed attempt | v2-10 Phase 2 Tasks 3–4; request C | Both six-slot orders, real adapters on a public synthetic fixture, private rendered-message and span correspondence, repeat parity, clip-free size, nonempty labels and revision checks. |
| Optional live: explicit verified no dispatch is Not evaluated; optional incomplete measured usage needs separately verified safety; required live needs verified pass. No live evaluation authorized here | v2-10 Phase 3 Task 6 and Phase 4 Task 7; docs “Offline and live dispositions”. Current implementation's optional policy can excuse a missing receipt; explicit bound disposition is required by Phase 3. | Synthetic disposition truth table, no calls; missing/unknown custody fails closed. |

## Architecture and Decisions

- Extend existing files under `benchmarks/` and preserve existing command names, reported schemas/verdicts and historical evidence. New fields/arguments refine eligibility; legacy incomplete records are readable for diagnostics and cannot qualify.
- Reviewed before planning: missing `bind-artifact` confirmed by CLI help; a partial preregistration froze successfully; both preserved paths omitted returned no recheck errors; the unmodified release test suite (32 tests) passed while covering a permissive decision path. A passing phased ledger is currently rejected. The existing scorer accepted synthetically supplied single-pair anchors with missing labels and discarded whole-source digest when normalizing capture. Phase files cite code anchors and isolate the additional rejection paths in tests.
- The CLI symbol lookup failure was reproduced both with synthetic inventory growth and directly in the planning checkout. Both parity skips were observed with installed `rg`; Phase 1 records the concrete nodes and test-only remedy. This host's unprivileged namespace hides root ownership from cache admission; Phase 1 specifies the required operator preflight and separates local regression results from namespace-qualified evidence.
- Broad developer offline baseline: 1,180 passed, 2 failed (CLI symbol lookup, concurrent cache publish), 2 false rg skips, 1 deliberately deselected because its current assertion reads archival catalog bytes. The cache failure reproduced independently with transient journal evidence. Phase 1 restores a full selection and requires the archived-label read to be removed first.
- The real candidate, independent key, approved numerical blind caps/profiles and actual corpus/schedule are operator-supplied prerequisites. Their absence blocks real evaluation, not implementation: validators support explicit preregistration and reject missing values. No approval or additional release protocol is implied by this bundle.

## Phase Index

1. [Phase 1: Offline regression repair](phase-01-offline-regressions.md) — Tasks 1–2
2. [Phase 2: Artifact and receipt integrity](phase-02-artifact-and-receipts.md) — Tasks 3–5
3. [Phase 3: Blind evaluation tooling completeness](phase-03-blind-evaluation.md) — Tasks 6–7
4. [Phase 4: Adversarial regression checks](phase-04-adversarial-checks.md) — Task 8
5. [Phase 5: Operator readiness](phase-05-operator-readiness.md) — Task 9

## Cross-Phase Dependencies

- Task 2 follows Task 1 to validate the full offline baseline; Task 3 has no dependency on Phase 1 and can start independently.
- Task 4 consumes Task 3’s binding and exclusive writer. Task 5 consumes Task 2’s ledger and isolation checks and the identity checks from Tasks 3–4. Task 5 publishes the common receipt contract but leaves the blind gate fail-closed.
- Task 6 uses the launcher, binding and freeze contracts (Tasks 2–4). Task 7 consumes Task 5’s envelope and Task 6’s sealed captures, then connects the completed scorer to the blind decision gate. Task 8 integrates Tasks 2–7; Task 9 documents and rehearses the executable contracts.

## Tasks

### Phase 1: Offline regression repair
- [x] Task 1: Fix offline context and search test isolation ([details](phase-01-offline-regressions.md#task-1-fix-offline-context-and-search-test-isolation))
- [x] Task 2: Enforce full offline outcomes and required coverage ([details](phase-01-offline-regressions.md#task-2-enforce-full-offline-outcomes-and-required-coverage)) (depends on 1)

### Phase 2: Artifact and receipt integrity
- [x] Task 3: Produce and verify artifact bindings ([details](phase-02-artifact-and-receipts.md#task-3-produce-and-verify-artifact-bindings))
- [x] Task 4: Validate frozen inputs and independent run pins ([details](phase-02-artifact-and-receipts.md#task-4-validate-frozen-inputs-and-independent-run-pins)) (depends on 3)
- [x] Task 5: Revalidate receipts and outputs at decision time ([details](phase-02-artifact-and-receipts.md#task-5-revalidate-receipts-and-outputs-at-decision-time)) (depends on 2, 3, 4)

### Phase 3: Blind evaluation tooling completeness
- [x] Task 6: Capture the three paired repeats ([details](phase-03-blind-evaluation.md#task-6-capture-the-three-paired-repeats)) (depends on 2–4)
- [x] Task 7: Validate the corpus and score verified deliveries ([details](phase-03-blind-evaluation.md#task-7-validate-the-corpus-and-score-verified-deliveries)) (depends on 5, 6)

### Phase 4: Adversarial regression checks
- [x] Task 8: Prove deterministic rejection of invalid evidence ([details](phase-04-adversarial-checks.md#task-8-prove-deterministic-rejection-of-invalid-evidence)) (depends on 2–7)

### Phase 5: Operator readiness
- [x] Task 9: Document and rehearse the existing operator sequence ([details](phase-05-operator-readiness.md#task-9-document-and-rehearse-the-existing-operator-sequence)) (depends on 8)

## Commit Plan

- **Commit 1** (Tasks 1–5): `fix(release): verify offline outcomes and bind evidence to frozen inputs`
- **Commit 2** (Tasks 6–9): `fix(release): enforce the blind evaluation protocol and document operator prerequisites`

## Definition of Done

- Full marked offline suite passes with zero failures and no required-node skips; published ledger matches approved collection and executed outcomes.
- Artifact, run, outputs and custodial evidence all cross-validate; every specified negative fails deterministically without eligible verdict.
- Three paired repeats, common size/token limits, native and readable scope, exact intervals and labels are verified under unchanged v2-10 gates.
- Operators have executable instructions and an explicit list of evidence and approvals outside developer authority. No real holdout data, live usage, historical evidence modification, release approval, publication or tagging is part of implementation.
