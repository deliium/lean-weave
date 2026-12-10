[← Getting Started](getting-started.md) · [Back to README](../README.md) · [CLI Reference →](cli.md)

# Architecture

lean-weave is a **single-process** coding pipeline: plan → implement → verify → retry while minimizing LLM tokens.

Authoritative agent docs: [ARCHITECTURE.md](../.ai-factory/ARCHITECTURE.md). This page is the human overview.

## Design choices

- **Structured state**, not chat logs — `FeatureState`, `FeaturePlan`, tasks, `VerificationResult`
- **DeepSeek** as the MVP LLM (OpenAI-compatible API) with explicit thinking / tools / `reasoning_content` handling
- **Budgeted gateway** — each outbound attempt reserves estimated input plus output cap in an atomic JSONL ledger; measured usage and local estimates stay separate
- **Minimal state machine** orchestrator for MVP 1; LangGraph interrupt/checkpoint capabilities were validated in spikes and **deferred**
- **Deterministic verification** (compile / tests / schema / file checks) preferred over LLM review
- **Stage-scoped context** with hard bans on secrets, full skill trees, and cross-stage transcripts
- **Deterministic context retrieval** — bounded repository inventory, AST symbols/imports, literal search with an `rg`/Python fallback, lexicographic ranking, and prompt budgets; no embeddings or LLM calls
- **Disposable code index** — an optional SQLite cache of admitted Python facts outside the checkout; read-only reuse only, never a prompt authority, never written by the workflow
- **Repository map** — in-memory static dependency graph and budgeted views over a checked index generation; explicit `wl map` / `--indexed-map` only
- **Task-aware retrieval** — opt-in hybrid ranking over a strict text scan plus optional checked graph/Git signals; explicit `wl context rank|explain|search --task-aware` and `DeterministicContextProvider.retrieve` only (see [context-retrieval.md](context-retrieval.md))
- **Token-aware packing** — opt-in L0/L1 composition and bounded L2 expansion under independent section/request budgets; exact source provenance, local estimators kept separate from provider usage, and an explicit guarded DeepSeek adapter (see [context-packing.md](context-packing.md))
- **Context cache** — opt-in checkout-local SQLite reuse of deterministic facts, import relations, map rows, ranking projections, and packing spans, gated by live keys/proofs and never a prompt authority (see [context-cache.md](context-cache.md))
- **Standalone code tools** — exact reads, one-file patches, approved checks, and read-only Git metadata through an explicit caller approval snapshot
- **Worktree session** — public CLI provisions or adopts a linked worktree, freezes approvals, and drives the existing orchestrator without a second engine

## Component boundaries

```text
CLI → FeatureSession → WorktreeManager + WorkflowOrchestrator
                              ├─ ContextProvider
                              ├─ LLMProvider
                              ├─ CodeExecutor / VerificationRunner
                              ├─ StateStore (per worktree)
                              └─ MetricsCollector (per worktree journal)
```

Contracts (typing-only Protocols): `src/lean_weave/contracts/`.  
Schemas (Pydantic): `src/lean_weave/schemas/`.

## Context retrieval

`src/lean_weave/context/` implements the deterministic `ContextProvider` seam.
It is read-only and LLM-free: no pack, transcript, or usage record is
persisted.

`src/lean_weave/code_index/` adds a separate, disposable SQLite cache of
path-independent Python facts. It is populated only by explicit
`wl index build/update` commands, stored outside the checkout, and read by
implement/retry context builds after V1 admission. It cannot change file
membership, ranking, graph edges, prompt shape, or verification authority.

`src/lean_weave/repository_map/` derives an in-memory dependency graph from a
checked index generation. Ranking uses direct import evidence (no PageRank
dependency). Default ContextProvider builds are unchanged; only explicit
`wl map` and `wl context build --indexed-map` consume map rows.

```text
Repository (inventory + safe admissions)
  → policy (ignore rules, hard bans, credential filter)
  → python_index (AST symbols + in-repo import edges)
  → repository_map (legacy compact structural map for default packs)
  → search (rg stdin / Python fallback) + git_metadata (preview recency)
  → ranking (exact symbol → explicit path → terms → one-hop → path → recency)
  → builder (progressive admission, dedup, provenance, budgets)
  → render (one system + one user message)
  → provider (stage adapter)

CodeIndex (checked generation)
  → repository_map.RepositoryMap (static graph + budgeted views)
  → wl map / optional indexed ContextPack preview
```

Design constraints:

- Inventory is path-only; bounded snapshots are admitted through one policy for
  maps, search, AST indexing, and rendering. Preview indexing/search may read
  eligible candidates before prompt admission; workflow stages prefilter to
  their approved scope first.
- Ranking stays inside an eligible stage scope; it never widens it. Stage
  builds also scope the repository map to task paths, one-hop imports, and
  enabled matching tests.
- Credential-quarantined candidates and secret-like path names are excluded
  from maps, packs, prompts, and CLI output before exposure.
- The root is the canonical working directory, not the config file parent or Git
  top level.
- Git and `rg` are optional; both degrade safely. Git never runs for workflow
  stages.
- Prompt estimates are local and conservative. They are separate from measured
  provider usage and the gateway's per-feature spend ledger.
- Plan and verify use approved metadata digests only. Implement reads task paths,
  one-hop imports, and enabled matching tests. Retry reads eligible affected
  files and ignores arbitrary diagnostics.
- The feature workflow builds stage-scoped packs through `ContextProvider` by
  default. `context.workflow_mode: v2` opts into the private adapter below.
  `wl context` remains a separate offline preview surface.

## Token-aware context packing (V2)

`src/lean_weave/context/packer.py` is a read-only, opt-in composition surface on
top of the same admitted snapshot used for ranking:

```text
PackRequest
  → ContextRetriever (strict scan + optional checked graph)
  → PackingCatalog (operation-local snapshots, AST structural spans)
  → ContextPacker (required/optional selection, dedup, independent caps)
      ↳ optional DependencyAnalyzer (context/dependency_coverage.py)
  → PackedContextV2 (fragments, map rows, revisions, messages, metrics)
  → PackingSession (task-local revisions/coverage/receipts; no bodies)
  → prepare_packed_request (explicit guarded LLMRequest)
```

Design constraints:

- `PackedContextV2` is a versioned additive contract. `ContextPack`,
  `ContextQuery`, `ContextProvider.build`, and stage prompts are unchanged.
- L0/L1 are initial levels; L2 is an explicit in-process caller action. The
  packer opens a fresh strict scan for every expansion and rejects stale
  references instead of refreshing them.
- Every emitted fragment is a complete contiguous canonical slice. Required
  evidence is never clipped or silently replaced by cheaper evidence.
- Opt-in `context.dependency_coverage` (disabled by default) resolves verified
  use-site imports/definitions during L1 packing and L2 expansion under
  independent depth/definition/token sub-caps. Ambiguity is reported; targets
  are never invented. Sessions freeze the open-time read universe so narrower
  expand filters cannot manufacture uniqueness; delivery re-proves receipt
  relationships against that universe. Proof graphs are never cached.
- Local section/request counts are separate from the gateway's reservation and
  API-reported settlement. The default estimator is conservative bytes; an
  exact adapter must be explicitly injected and must support the effective wire.
- The DeepSeek adapter attaches a local guard for the counted wire shape. The
  gateway validates it before client creation, booking, or transport.
- No index maintenance, checkout writes, model calls, embeddings, summaries, or
  new orchestrator dependency are involved.

## Workflow context integration (V2)

`context.workflow_mode` selects the workflow context path in the trusted
operator config:

- `v1` (default) — unchanged `ContextProvider.build`; no V2 construction or
  store I/O.
- `v2` — the private `workflow/context_lifecycle.py` adapter projects only the
  active stage. Planning receives exact request text, approved paths, registered
  fragments, and compact map metadata. Implement and retry receive mandatory
  complete units for the active task (or attributed retry paths), bounded
  dependencies, and counted raw-byte edit revisions. Verification and diagnosis
  remain deterministic and issue no model calls.
- `v2-with-v1-fallback` — identical to `v2`, except an implement attempt whose
  sole pre-send reason is `no_relevant_source` may render the V1 builder under
  the same frozen read scope and output cap.

Expansion stays inside the existing `read_range` / `read_symbol` tool loop.
Accepted units are added to the next round's freshly assembled source block;
duplicates return `no_change`; cumulative attempt/source caps survive owned
edits; stale or unproven source never reuses an old packed block. The existing
`PackedRequestGuard` validates each sealed wire shape before gateway booking.

`workflow/context_metrics.py` records stage/attempt counts, opaque fragment
ordinals, section estimates, the gateway-comparable input estimate, retrieval
time, expansion and duplicate counts, and cache hit/miss observations. It does
not persist events in `FeatureState`, add a ledger, or log paths, prompts,
source, diagnostics, keys, or reasoning.

## Standalone code tools

`src/lean_weave/executor/` and `src/lean_weave/verify/` read, patch, and check
one explicit workspace. YAML is data: writes and check argv are copied into an
immutable approval only when the caller opts in. There is no tool CLI command.
`workflow/` binds these functions under fixed names; it does not widen the
approval snapshot.

```text
approve_tools (explicit root, optional write scope, optional check registry)
  → workspace (no-follow admission, ignore policy, credential filter)
  → source (read_range, read_symbol, search_symbols)
  → patch (exact unified diff, atomic replace)
  → git_diff (staged or unstaged path/status only)
  → verify (approved argv, bounded capture, template diagnostics)
```

Reads reuse the context AST index and hard-deny rules. A bad `.gitignore` makes
its subtree indeterminate instead of being ignored. Patches require the current
byte revision and do not create, delete, or rename files. Git inspection is
read-only and does not search a parent repository. Checks that load workspace
code need an injected offline backend; none is bundled here.

Details, request shapes, and limits: [Standalone code tools](code-tools.md).

## Workflow orchestrator and durable state

`src/lean_weave/workflow/` implements the minimal deterministic state machine.
There is no graph framework runtime dependency.

```text
MinimalWorkflowOrchestrator
  run_feature  ── ContextProvider.build("plan") → validated FeaturePlan
  run_simple   ── caller-supplied single-task spec (no planning call)
  resume       ── checkpoint + fresh approvals, never prior messages
  result       ── read-only WorkflowResult projection
```

Stage flow: `PLAN → IMPLEMENT (one ready task) → VERIFY → DONE | RETRY → IMPLEMENT | FAILED`.
Retries are cumulative and bounded. Successful unrelated tasks are not rerun.
Budget exhaustion is projected as `budget_exhausted` while the public
`FeatureState.stage` remains `failed`.

Durable state lives under `.lean-weave/workflow/`. Each feature has one atomic,
version-checked checkpoint containing the schema v1.0.0 `FeatureState` plus a
private control envelope (task/plan spend, pending effect marker, terminal
reason). A single-writer lease rejects concurrent writers, symlinks, torn files,
oversized records, duplicate starts, and workspace mismatches. Schema v1.0.0
payloads without an envelope still decode.

Entry points:

- `create_orchestrator(AppContext, approval=..., check_ids=..., backend=...)` in
  `app.py` is the lazy wiring seam. It reuses injected dependencies and provider
  factories; construction performs no network call, repository scan, or ledger
  write.
- `MinimalWorkflowOrchestrator.run_feature(...)` is the string-in/state-out
  protocol path.
- `run_simple(feature_id, request, task_spec)` is the typed bypass; invalid
  input fails before any planning call or write.
- `result(feature_id)` returns `success`, `failed`, `budget_exhausted`, or
  `interrupted` with a reason code, task status, verification summary, and
  cumulative counters.

Authority and limits:

- Caller approval supplies authority. Plan text, YAML, tool responses, and
  repository content never widen it.
- Patches are limited to the active task's approved files and the current
  byte revision. A committed patch whose durability is unconfirmed stops the
  batch, preserves the effect marker, and interrupts without replay.
- Checks that execute workspace code require an injected offline
  `IsolationBackend`; without it the workflow refuses before editing. There is
  no direct-execution fallback.
- Limits cover plan calls/tokens, per-task calls/tokens, tool rounds and batch
  size, retries, and the feature token budget. A reservation is booked before
  dispatch and settled from verified usage, or retained conservatively.

## Orchestrator decision

| Option | MVP 1 |
|--------|-------|
| Minimal Python state machine | **Adopted** |
| LangGraph | Deferred (spikes retained) |

Evidence: [orchestrator comparison](../.ai-factory/references/v1-01-orchestrator-comparison.md) · [ADR-002](../.ai-factory/adr/ADR-002-orchestrator-langgraph-vs-minimal.md).

Methodology from `aif-plan` / `aif-implement` / `aif-verify` is reused as **artifacts + procedures**, not nested agent sessions.

## Package layout (target)

```text
src/lean_weave/   # cli, config, context, executor, verify, workflow, providers, metrics, contracts, schemas, app
spikes/           # bounded probes — not production CLI
tests/            # config / contracts / providers / metrics / cli / context / executor / verify / workflow
.lean-weave/      # runtime FeatureState and metrics ledger (gitignored)
.ai-factory/      # DESCRIPTION, ARCHITECTURE, plans, ADRs, references
docs/             # human docs
```

Canonical entry: `lean_weave:main` (`uv run lean-weave`). `src/main.py` is an IDE sample to remove/rehome later.

## Token analytics and benchmarks

Provider usage remains single-sourced in the atomic JSONL attempt journal. New
read-only projections (`metrics/analytics.py`, `workflow/stats.py`) join
canonical reservations/outcomes with the existing checkpoint and never book a
second charge. `wl stats` exposes those views; provider totals, local
estimates, cache observations and budget charge stay separately labeled.

The installable `lean_weave.benchmark` package owns the shared fixture corpus,
offline workflow driver, retrieval evaluation, matched-run schema, comparison
eligibility and Markdown/JSON reporting. `benchmarks/` is a compatibility
wrapper. `wl benchmark run` is offline by default; live evaluation requires
explicit token/cost/deadline limits, external pricing, fixture configs and
environment credentials, and never replaces existing output files.

### V2 release validation

The V2 offline stack is exercised end to end by a paired V1/V2 workflow matrix
with fixture/condition digests, per-metric coverage, declared schedules and
version-2 regression policies. Retrieval quality is reported separately by
split and K, and cache/index updates are measured without provider calls.
The current assessment is in [v2-readiness.md](v2-readiness.md): V1 remains the
default; V2 is not release-certified. Historical holdout required-dependency
regression remains unchanged evidence and must not be used for tuning; opt-in
dependency coverage is validated on an independent development set only, and a
new blind holdout is required before any generalization claim. Live DeepSeek
savings remain unvalidated.

## MVP 1 exclusions

The MVP 1 core runtime has no MCP/ACP transport, Docker orchestration,
background workers, multi-agent routers, or nested AI Factory agent launchers.
Optional post-MVP MCP/ACP adapters are permitted only under
[ADR-005](../.ai-factory/adr/ADR-005-optional-external-client-protocol-adapters.md);
they live outside the core and delegate to `FeatureService` (see
[Local MCP adapter](mcp.md)). A custom Lean Weave ACP agent remains **NO-GO**
under [V4-08](v4-execution-contracts.md#61-follow-up-v4-08-custom-acp-agent-2026-12-10);
use the existing MCP edge with a compatible host agent when needed.

## ADRs

| ADR | Topic |
|-----|-------|
| [ADR-001](../.ai-factory/adr/ADR-001-component-boundaries.md) | Component boundaries |
| [ADR-002](../.ai-factory/adr/ADR-002-orchestrator-langgraph-vs-minimal.md) | Orchestrator choice |
| [ADR-003](../.ai-factory/adr/ADR-003-llm-provider-deepseek.md) | DeepSeek LLM provider |
| [ADR-004](../.ai-factory/adr/ADR-004-context-isolation-and-state.md) | Context isolation and state |
| [ADR-005](../.ai-factory/adr/ADR-005-optional-external-client-protocol-adapters.md) | Optional external protocol adapters |

## See Also

- [Getting Started](getting-started.md) — install and verify
- [CLI Reference](cli.md) — commands, context preview, configuration
- [Integration API](integration-api.md) — scoped Python service over the same session
- [Local MCP adapter](mcp.md) — optional local stdio adapter and terminal approval
- [V4 execution contracts](v4-execution-contracts.md) — OMP/Herdr/worker/ACP dispositions
- [Standalone code tools](code-tools.md) — reads, patches, checks, Git metadata
- [Token budget principles](../.ai-factory/references/v1-01-token-budget-principles.md) — ContextProvider rules
- [MVP 1 acceptance criteria](../.ai-factory/references/v1-01-mvp1-acceptance-criteria.md) — architecture gate checklist
- [V2 readiness](v2-readiness.md) — release validation verdict and evidence
