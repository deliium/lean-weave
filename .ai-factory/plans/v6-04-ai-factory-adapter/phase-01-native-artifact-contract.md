# Phase 1: Establish the native artifact contract

Plan: [index.md](index.md)
Tasks: 1
Depends on: none; read the V6-01 and V6-02 dispositions linked in the index first.

## Objective

Freeze a reproducible, read-only baseline for the installed AI Factory format. Separate native format semantics from the extra evidence an external executor would need.

## Current-Code Evidence

| Path | Symbol or section | Relevance |
|---|---|---|
| `.ai-factory.json`, `.ai-factory/config.yaml` | Version, `paths.plan`, `paths.plans`, `paths.archive`, `workflow.plan_id_format` | Installation evidence and artifact layout; config is not permission to read arbitrary paths. |
| `.opencode/skills/aif-plan/references/ULTRA-FORMAT.md` | Sources of Truth, Consumer Contract, Required Detail Gate | Marker, phase membership, stable task numbers and the sole progress ledger. |
| `.opencode/skills/aif-implement/SKILL.md`, `.opencode/skills/aif-improve/SKILL.md`, `.opencode/skills/aif-verify/SKILL.md` | Plan discovery, task selection and persistence, refinement, plan integrity | Native consumers already implement the human-facing workflow. Explicit `@` is documented for implement/improve; verify asks at ambiguous discovery. |
| `.opencode/skills/aif-verify/references/GATE-RESULT-CONTRACT.md` | Schema v1, final fence rule | Native wire format; contains no plan, revision, or run binding. |
| `.ai-factory/plans/v1-07-worktree-state.md`, `.ai-factory/plans/v3-02-integration-api/`, `.ai-factory/plans/v6-01-stage-context-compiler/` | Full checklist, completed ultra, withdrawn task | Real fixtures: a checkbox reports recorded progress; surrounding lifecycle history can make an open row unsuitable for automatic dispatch. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `$AUDIT_DIR/test_artifact_contract.py`, `$AUDIT_DIR/fixtures/`, `$AUDIT_DIR/fixture-manifest.json` | Create in private scratch during plan execution | Fixture driver, disposable inputs and immutable input inventory; never run code sourced from a fixture. |
| `.ai-factory/plans/v6-04-ai-factory-adapter/index.md` | Append bounded evidence and update Task 1 after checks | Package/version observations, fixture counts, and limits. Keep Original Request bytes untouched. |
| Product code, native AI Factory artifacts, skills and configuration | None | All are read-only inputs. |

## Task 1: Verify native artifact and gate semantics

### Implementation Steps

1. Record the execution HEAD and tree, `ai-factory --version` and SHA-256 of the four installed skill entrypoints, ultra reference and verify result contract. Compare the package skill files to the checked-in `.opencode` copies. If a version differs, compare the required contracts; stop on incompatible changes rather than adapting by guesswork. Compare `ai-factory --help` and `audit-artifacts --help` with their available implementation; run the metadata audit only against the explicit scratch fixture, if available. Its JSON is metadata traceability evidence and must not pass the ultra or gate checks.
2. Use `GIT_NO_LAZY_FETCH=1 GIT_TERMINAL_PROMPT=0 git show <execution-commit>:<path>` to stage the real full and ultra fixtures in scratch. Copy only the entrypoints and files linked by the ultra Phase Index. Use independent literal expectations: `v1-07` has Tasks 1–8 checked, `v3-02` has Tasks 1–8 checked, and V6-01 has Task 3 open with a withdrawal disposition. For synthetic continuation, use separate disposable copies: clear two ordered dependent tasks and then check the prerequisite; compare status and dependency observations while stable task keys stay equal. Refuse to convert readiness or a checked row into a Lean Weave stage transition.
3. Record actual discovery per installed consumer. In particular, native implement warns and prefers ultra for a same-branch full/ultra collision; multiple named plans without a branch match require selection. The experimental reader has no inferred discovery: a host-selected full file remains valid even beside an ultra bundle, an explicit ultra directory and its index normalize to the same entrypoint, and a missing, ambiguous or malformed selection never falls back. Test the native documented expectation separately from the reader's refusal of unresolved selection. An absent installation or unsupported profile yields `unavailable` without tool discovery by the reader.
4. Run the fixture cases below against the installed contract and direct inspection. Use the verify skill's documented example as **synthetic contract data**, not an observed gate run. Include native-style output with an earlier quoted/example result and a final actual fence; ensure selection uses the final block and never recovers an earlier success when the final intended block is corrupt. Capture recorded check state and gate claims separately. Search for an existing genuine run-bound receipt on the execution revision; if none is found, record `not_observed`, without invoking a model-driven gate.
5. Freeze `$AUDIT_DIR/fixture-manifest.json` after verification: record the execution commit/tree, installed skill/reference SHA-256 values, and each base fixture's relative path, byte length and SHA-256. Record the directory locator and manifest digest in index evidence. Keep base fixtures immutable; the scratch driver recreates negative and continuation variants from them. At each dependent phase, compare the recorded manifest digest, commit/tree, install digests and fixture bytes. If scratch is missing, reconstruct and rerun Task 1's verification at the recorded revision before continuing; a different revision, profile or inventory needs a fresh audit baseline, not silent reuse.

### Required Interfaces and Contracts

- **Plan observations:** trusted checkout context, explicit entrypoint and canonical plan ID in; ordered `(plan_id, task_number)` keys, recorded checkbox state, recognized dependency references and snapshot digest out. A key is scoped to the host checkout and plan, survives checkbox-only changes, and is not authorization across workspaces or revisions. Carry a fresh digest for binding; a changed checklist invalidates the digest, not the task key. Never guess identity from title, ordinal position, copied links, or another plan's `Task N`.
- **Integrity and dependency grammar:** the audit profile accepts top-level `- [ ] Task N:` and `- [x] Task N:` rows in the real `## Tasks` section, with positive decimal IDs. Ignore list lookalikes in Original Request, block quotes, fences, and nested examples; the producer's `## Settings` heading ends the raw Original Request envelope even when the request contains headings. Read explicit `(depends on N[, M…])` clauses on actual task rows and validate local IDs and acyclicity. Do not interpret prose such as `requires dispositions for` as a dependency clause, or infer readiness from a missing clause: report recorded edges and unmet recorded dependencies only. A withdrawn unchecked row remains recorded as unchecked and never becomes runnable. Ultra detail comes only from ordered, directly linked phases; check exactly one canonical index marker, no phase markers, and one row and detail per ID. Original Request bytes are never rendered or rewritten; a duplicate marker anywhere in the index is still a refusal.
- **Gate observations:** accept only the final top-level `aif-gate-result` fenced JSON object at the end of bounded Verify output (trailing whitespace allowed). Ignore examples nested in other fences or quotes, and refuse a missing or malformed final result rather than recovering an earlier pass. Require schema v1, `gate: verify`, exact JSON types and native enum/command values; a blocker `file` field is optional. Reject duplicate JSON keys, missing required fields, contradictory status/blocking/blockers, unknown versions and incomplete or invalid results. `pass` and `warn` are non-blocking with no blockers; `fail` is blocking with blockers. Syntax-valid output without independent capture is an *untrusted claim*. `suggested_next` is display data and never dispatched. No persisted workflow state or authority results.
- **Failure behavior:** only safe fixed outcomes (`unavailable`, `ambiguous`, `malformed`, `unsupported`, `stale`, `unbound`) and fixture labels/counts; no partial task list or actionable next stage from an invalid snapshot. `unavailable` when the caller supplies no supported installation/profile; no discovery of global tools for ordinary Lean Weave operations. Phase 2 defines scratch input caps.

### Requirement Evidence

Original Request items 1, 2, 5 and 6; installed planner Original Request contract, improve's preservation and approval rules, implement's active-phase and checkbox steps, verify's whole-bundle integrity and final-gate contract. V6-01 Task 3 is the real counterexample to treating an unchecked row as executable authority.

### Tests

Use the real full/ultra examples and withdrawn row; mixed continuation before/after a prerequisite check; same `Task 1` across two plans and wrong-plan reference; explicit full with an ultra sibling; missing selection; missing/duplicate/late marker; fake `## Tasks` inside Original Request; fenced, quoted, and nested task examples; prose dependencies versus explicit edges; missing, escaping, aliased or orphaned phase; duplicate ID, unknown dependency and cycle; unavailable profile; exact Original Request bytes before and after parsing. Gate cases: valid pass/warn/fail including failure without blocker `file`, final fence after example, nested fence lookalike, malformed/truncated final fence after earlier pass, duplicate JSON key, wrong schema/gate/type, contradictory blocker state, prose-only completion and self-reported JSON pass. Resume controls: matching inventory passes; changed fixture bytes or revision refuses; a scratch rebuild at the same revision reproduces the base fixture inventory. Mutate only scratch copies.

### Error Handling and Logging

In scratch, DEBUG records fixture ID, format and counts only; WARN records a fixed reason and whether the failing input was a plan or gate. Do not log raw requests, reports, paths from gate findings, completion prose, commands, approval values or prompt text.

### Acceptance and Verification

- `timeout 60s env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider --basetemp "$AUDIT_DIR/pytest-01" "$AUDIT_DIR/test_artifact_contract.py"` after creating the scratch fixtures. Require every positive and negative expectation to pass; report unsupported native variants rather than treating them as compatible. No provider/network operations or package install.
- Histories, phases and gate fixtures remain read-only inputs: check digest equality before/after each read, compare repository status to preflight, and review the index-only evidence diff. If installed syntax or observations differ, document the reason and block any candidate that needs that variant.

## Phase Risks and Mitigations

- Confusing metadata audit with workflow verification: compare its actual documented scope and classify the result separately.
- Producer version drift or permissive examples: bind fixtures and findings to file digests, admit a known profile only and stop on ambiguity.

## Rollback and Estimated Overhead

Discard only the scratch files created for this phase; restore only its own pending evidence edits if needed. No migration or restoration of plans or worktrees. Estimated one engineer session (30–60 minutes), fixture CPU under 60 seconds, zero prompt/completion tokens, zero sends, $0 provider spend. Update only the index progress checkbox after verification.
