# Phase 2: Compiler contract

Plan: [index.md](index.md)
Tasks: 2
Depends on: Task 1 prototype GO, reproduced caller gap, frozen oracle and whole-task decision rule.

## Objective

Add an explicit local API that turns one trusted stage descriptor into a revision-bound context package using existing V2 packing policies.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/context/packer.py` | `ContextPacker.compose_scoped`, `Composition`, `_compose`, `_select`, `_ready` | Already caps the unprunable system/task envelope before selection, then chooses required units and bounded dependency closure; ready can still carry incomplete evidence. |
| `src/lean_weave/context/packing_models.py` | `PackRequest`, `SymbolSelector`, `FragmentRef`, `PackedContextV2` | Existing typed inputs, exact spans, dependency evidence and token measurements. The path and symbol branches of `_select` are alternatives at HEAD. |
| `src/lean_weave/context/repository.py`, `src/lean_weave/worktree/git.py` | `SourceScan.revalidate`, `FileSnapshot`, `_git`, `preflight_repository` | Existing descriptor-relative content checks and trusted Git invocation. |
| `src/lean_weave/knowledge/extraction.py`, `src/lean_weave/knowledge/projection.py` | `extract_evidence`, `require_current` | Explicit checked fact lookups; use a witnessed source pointer as a nomination, never a prior store verification bit. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `src/lean_weave/context/stage_package.py` | Create | Six-profile descriptor, canonical manifest, compiler and live handoff check. |
| `src/lean_weave/context/packer.py` | Modify | Private opt-in `Composition` witness and required-only selection from the existing checked scan; no public V2 package changes. |
| `src/lean_weave/context/dependency_coverage.py` | Modify | Expose bounded per-use dispositions only for the strict package path, before charging/deduplication; reuse the existing resolver. |
| `src/lean_weave/worktree/git.py` | Modify | Small read-only `read_checkout_head(root)` over existing fixed Git runner. |
| `tests/workflow/test_stage_context_packages.py` | Modify | Six profile, budget, determinism, drift and closure tests. |

## Task 2: Compile canonical revision-bound stage packages

### Intent

Keep criteria intact, bind output to current admitted source and give both consumers the same immutable content without creating an authority or storage layer.

### Implementation Steps

Treat the paths and interfaces below as the maximum prototype scope. Before adding a seam, connect it to Task 1's failing case and check the current owner's API. Use existing `Composition`, `session_from_composition`, checked scan, proof and wire-guard outputs wherever they already express the needed behavior. Add a private projection only for a value those owners cannot supply; do not duplicate their validation or open another scan for V5 evidence. If an owner-local fix resolves the gap, stop and record reuse in the index.

1. Add frozen, strict `StageContextSpec` (v1) with `stage`, stable `task_id`, `objective`, ordered typed `requirements` (`id`, `kind`, `text`), `source_refs`, `output_tokens`, and `expansion` (`none` or `bounded`). The trusted caller supplies the exact approved scan universe, read filter and configured `ContextPacker`; no member of the spec grants permission. Cap input with existing packer text validation and existing repository/config bounds; bound each package to 16 mandatory refs (matching the current native per-task file cap). A ref uses either existing required-path or `SymbolSelector` shape per invocation, never both; canonicalize and validate before opening files. For required eligible paths, reuse V2's complete anchor selection; exact dependencies of the anchor are mandatory, not every possible reference in the file. An optional V5 witness for that ref must match the same admitted path, raw digest and span; V5 observations are not inserted as instructions and no automatic extra fact scan is added.
2. Enforce the profile matrix below. Keep one ordered English criteria block, with every requirement ID and verbatim text, in the budgeted task section. Reject duplicate IDs. For identical text render its body once at first occurrence with all associated IDs; retain each ordered `(id, kind, text hash)` entry in the manifest, so deduplication never drops a distinct requirement or kind. Validate stage kinds before rendering. Keep registered policy instructions in the system section; task/plan/repository data stays out of it. Derive the optional retrieval query from the objective by folding whitespace and limiting it independently to `RetrievalRequest`'s bounds; never shorten the objective or criteria in the rendered task to satisfy retrieval validation. Refuse overlong mandatory inputs and likely secrets; never truncate a requirement, borrow from output/other sections, or fall back to harder-to-audit context.
3. Use `compose_scoped` with explicitly empty `scan_paths`/output paths and an empty map allowed for metadata-only profiles. Pass trusted approved path identifiers as structured requirements where needed; never resolve source bodies for these profiles. For source profiles use L1 with existing required paths or selectors, same approved paths for scan/output, original read filter, existing read/size/token caps and **explicitly enabled** `dependency_coverage`. Add a default-off internal `required_only` option to scoped compose/open; bypass optional map-row and optional-unit selection in `_select` after building mandatory units/closure, retaining candidate and relation metadata for explicit authorized expansion. This defines sufficiency by the input oracle and proven closure, rather than filling slack or attempting semantic minimization. Use the same strict scan and analyzer to build the graph; no second ranker, AST pass for the manifest, force-read or expanded source scope. Accept only verified anchors and a complete required closure. Refuse incomplete scans, missing required refs, denied required edges, ambiguous/unresolved required local relations or any depth/definition/token stop leaving mandatory coverage incomplete. Preserve the analyzer’s typed uncertainty. If existing V2 evidence cannot safely distinguish required completeness, refuse that case rather than weakening V2.
4. In strict mode use `DependencyAnalyzer.discover`'s own reference results to retain bounded dispositions keyed by exact origin/ref line and column, import declaration span and target span when present. Capture these before `covered_set` charging/deduplication: an already-emitted target can discharge an edge without being charged again. Existing `referenced_import` rows and `coverage_complete` alone are insufficient: `_resolve_name` can return a declaration with no verified target. Explicit local descriptors can pin required edges by origin selector/use site, target selector and import span; require exact positive dispositions and emitted coverage, including when the target is already an anchor. A targetless import refuses unless the trusted local caller classifies that exact checked import/use as external; this cannot waive a pinned intra-repo edge or override a known local/ambiguous resolution. Native projection supplies no external exemptions in this slice. Unknown targets, missing mandatory targets, blocked frontiers and analyzer uncertainty give a typed refusal, not an expanded scan or guessed dependency. Keep V2's default analyzer output and counting unchanged.
5. Add `include_scope_witness=False` to scoped compose/open and populate a private `Composition` witness from the same selected scan on opt-in. Use sorted `(relative path, raw_revision)` for every admitted snapshot plus an explicit absence for requested paths not admitted, and a canonical digest of the portable effective admission/packing/dependency policy. Do not substitute normalized `FileSnapshot.digest` for raw revision, and refuse absent raw revisions on admitted files. Keep normalized digests in existing pack fragment IDs/dependency relations. If a `SourceEvidence` pointer is nominated, validate path, exact span, normalized digest, raw revision and `knowledge.contracts.span_sha256` against that same accepted snapshot; accept no supplied assertion of claim state or independent fact scan. Existing `rank_checked` final witnesses must pass before publication. Metadata profiles bind an empty source-body universe. `read_checkout_head` returns a validated HEAD using fixed read-only top-level/HEAD commands for a real checkout, including linked worktrees; `None` requires explicit no-Git mode and no checkout marker. Compare HEAD before/after compile and before/after reproof; hold root identity locally and keep it out of portable policy/manifest data.
6. Produce canonical UTF-8 manifest bytes and SHA-256 over them using existing `canonical_json`. Hash the replay-free message array separately and bind the complete normalized outbound shape with `normalize_chat_request`, `project_wire` and `wire_fingerprint` as used by `prepare_packed_request`: effective model, thinking, schema/format, output cap and messages. Use the existing default conservative counter in this slice; pin its ID and deterministic measurement fields. Manifest also binds spec/ordered requirement hashes, stage, scope witness, raw revisions, source/closure refs and coverage, effective budget/policy and Git HEAD or `null`. No wall time, absolute paths, feature ID, cache-hit data, provider replies or transcript. No artifact body is stored in a checkpoint/cache/ledger.
7. `compile_stage_package(spec, *, packer, scan_paths, read_filter, system_instructions, envelope, output_cap, git_mode, editable_revisions=()) -> StageContextPackage` is local/no-dispatch and rejects envelope replay. Keep the initial `PackRequest` and private `Composition` behind the in-process handle. `require_current_stage_package(package, *, packer, scan_paths, read_filter, git_mode) -> PackedContextV2` recomputes manifest/evidence/message/wire bindings, checks current root and policy, re-scans the bounded universe including absence with the current filter, and invokes `SourceScan.revalidate()` while the descriptor is still open. Recheck path authorization for each admitted input before returning a defensive copy. No rank/pack on reproof; recompile explicitly after drift. Imported manifests grant no access. Metadata-only native path-set checks run at the native boundary in Phase 3.

### Required Interfaces and Contracts

| Profile | Mandatory requirement kinds and evidence | Expansion / consumer intent |
|---|---|---|
| PLAN | `acceptance`, `plan_contract` (schema and exact approved paths). Metadata only. | None; native plan or explicit local compile. |
| IMPROVE | `acceptance`, `allowed_changes`; exact current requirement anchor(s). | None; explicit local compile. |
| IMPLEMENT | `acceptance`, `active_task`, `prerequisites`; exact task/definition anchors and proven local closure. | Bounded only under existing V2 session limits; native tool stage or local compile. |
| CONTINUE | `acceptance`, `active_task`, `resume_boundary`, `prerequisites`; current task anchors and closure, no old handles or transcripts. | Bounded under existing V2 policy; explicit local compile from resumed state. |
| VERIFY | `acceptance`, `required_checks`, `check_policy` (pass/blocking semantics); no source bodies, tool schemas or provider dispatch. | None; checks use the existing runner. |
| FIX | `acceptance`, `active_task`, `diagnostics`, `required_checks`; exact attributed anchors and closure within approved read scope. | Bounded with existing retry limits; native retry or explicit local compile. |

`objective` is required for every profile. Each row lists the minimum required kinds; optional additional kinds are `constraint` and `plan_context`. Use an explicit “no prerequisites” row only when the trusted projection proves the list is empty. Check IDs come from the already-selected registry; a missing check set where required is a refusal. No source-bearing profile can request an empty anchor set. Metadata-only packages use the counted replay-free pack representation locally; VERIFY never books its output reservation or calls the provider. `bounded` records the effective existing expansion policy; it does not create an expansion session or permission for a standalone consumer.

### Requirement Evidence

- Original Request items 1–4; ADR-003/004; `RULES.md`; V5-04/07 no joined store consumer. Stage acceptance and anchored closure are both mandatory; a successful hash is never proof of freshness or permissions.

### Error Handling and Logging

- Fixed `ContextPreparationError` categories/codes for invalid spec, mandatory overflow, incomplete coverage, denied/missing anchor, and stale revision/policy/scope. Refuse before booking or effect. DEBUG stage/counts/estimator; WARN stage/category/code only. Do not log criteria, source, paths, payloads, Git environment or credentials.

### Tests

- Run `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider tests/workflow/test_stage_context_packages.py tests/context/test_packer.py tests/context/test_dependency_coverage.py tests/retrieval_dependencies/test_dev_eval.py`.
- Six fixtures: byte-identical manifest/payload on repeated compile and cache on/off; changed required text, budget or revision changes identity; exact fit versus one-under mandatory limit. Check no replay, no private roots, no source opens in PLAN/VERIFY; linked worktree, explicit no-Git, EOL-only change (same normalized digest), rename, revoked filter, sibling scope, HEAD drift and mutations to messages, schema and output cap independently. On the real import fixture check a pinned edge with the target already anchored, denied/missing target with declaration still witnessed, and exact external classification versus unclassified import. Stale/mismatched V5 span evidence and unproven anchors must refuse.

### Acceptance Criteria

- Same inputs/live scope give identical bytes; ready metadata and source profiles keep their complete mandatory rows. Required dependencies are witnessed and all source deliverables stay in declared scope. Adverse cases return no ready handle and do not mutate state. Passing this contract admits only the next evidence-gathering step; it does not justify retaining runtime.

### Verification

- The focused command passes; the non-opt-in V2 pack projection and dependency-development oracle remain unchanged.

## Phase Risks and Mitigations

- Dirty files can change without a commit; bind raw admitted revisions and revalidate checkout/scope at consumption. No promise of locking the working tree across model execution.
- Rollback: remove the new compiler/Git helper and private optional witness; no persisted state or config migration to reverse.
- Estimated overhead: zero extra provider calls; manifest bytes are never sent. Added prompt text is bounded by the existing mandatory-section cap and may include the whole original request where required. No numeric savings or overhead target before measurement. Local work adds one bounded delivery reproof and fixed Git checks; $0 offline.

## Phase Completion Checklist

The Phase 2 commands pass and Task 2 is updated in the index.
