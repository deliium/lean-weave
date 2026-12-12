# lean-weave Architecture

## Overview

lean-weave is a **single-process CLI pipeline** that plans, implements, verifies, and retries feature work using:

- structured `FeatureState` (not chat history),
- DeepSeek via `LLMProvider` gateway (`DeepSeekProvider`),
- stage-scoped `ContextProvider` budgets,
- local `CodeExecutor` + deterministic `VerificationRunner`,
- `StateStore` under `.lean-weave/`,
- `MetricsCollector` plus an atomic JSONL usage/budget ledger.

Primary objective: **minimize LLM tokens** while keeping implementation quality.

## Boundaries

```text
CLI → WorkflowOrchestrator
        ├─ ContextProvider (deterministic allowlists)
        ├─ LLMProvider (DeepSeek only in MVP)
        ├─ CodeExecutor (subprocess, cwd jail)
        ├─ VerificationRunner (no LLM in MVP)
        ├─ StateStore
        └─ MetricsCollector
```

MVP exclusions: MCP/ACP transport, Docker, background workers, multi-agent routers, nested AI Factory agent sessions. These exclusions scope the MVP 1/core runtime; optional post-MVP adapters are governed by ADR-005 and stay outside the core.

## Token strategy

See `.ai-factory/references/v1-01-token-budget-principles.md`:

- Stage-isolated prompts; zero chat history in FeatureState.
- Digests for artifacts; full files only on allowlist + size caps.
- Never load skill trees or secrets into LLM context.
- Prefer deterministic ops (verify, file select) over LLM calls.

## Orchestrator decision

**Adopt minimal Python state machine** for MVP 1; **defer LangGraph** despite validated interrupt/checkpoint/sqlite resume (spikes). Evidence: `.ai-factory/references/v1-01-orchestrator-comparison.md` · ADR-002.

Methodology reuse from `aif-plan` / `aif-implement` / `aif-verify` is **artifact + procedure** only — no nested autonomous sessions (`.ai-factory/references/v1-01-aif-methodology-reuse.md`).

## Package structure

Proposed layout: `.ai-factory/references/v1-01-project-structure.md`.  
Canonical entry: `lean_weave:main`. `src/main.py` is an IDE sample to remove/rehome later.

Foundation modules: `config/` holds strict YAML models and safe file IO;
`logging_setup.py` owns application stderr logging and secret redaction;
`errors.py` holds the shared application error hierarchy. Configuration paths
and state containment currently use the working directory as the project root.

`app.py` supplies a typed `AppContext` with optional injected Protocol
implementations. `create_llm_provider(context)` is the lazy DeepSeek
construction seam: injected providers win, atomic journals are required, and
nothing dials the network or opens the ledger until a gateway call is made.
`providers/` holds `DeepSeekProvider` and the deterministic `MockLLMProvider`;
`metrics/` holds typed usage records, conservative estimation, and the atomic
JSONL journal. `cli/` is the Typer dispatch/error boundary with offline init,
config inspection, doctor, public feature start/resume/status/result/cancel and
worktree inspect/cleanup commands over `workflow/session.py::FeatureSession`,
offline `context` preview, and explicit `llm check`. Both `wl` and `lean-weave`
use this single app; `lean_weave:main` remains the canonical Python entrypoint.

`context/` is the deterministic, LLM-free retrieval seam. `repository.py`
performs bounded path inventory and no-follow content admission; `policy.py`
applies nested ignore rules, hard bans, and a high-confidence credential filter;
`python_index.py` extracts AST symbols and in-repo import edges without importing
modules; `search.py` streams canonical lines to `rg` and falls back to Python;
`git_metadata.py` supplies optional preview-only recency from an isolated Git
subprocess; `ranking.py` ranks inside an eligible scope; `builder.py` admits whole
units under prompt/character caps with provenance and deduplication; `render.py`
produces one system/user message pair; `provider.py` is the stage-scoped adapter.
`app.py::create_context_provider` constructs it lazily without scanning.

`executor/` and `verify/` are standalone code tools. `approval.py` freezes a
trusted root and, only when the caller opts in, a write scope or check
registry. `workspace.py` re-admits paths with no-follow handles, nested ignore
rules, and the shared credential filter; a symlinked or unreadable
`.gitignore` makes that subtree indeterminate. `source.py` serves ranged
reads, whole symbols, and literal symbol search through `python_index.py`.
`patch.py` applies one exact unified diff and replaces the file atomically.
`git_diff.py` returns staged or unstaged path/status metadata from an isolated
read-only Git subprocess. `verify/process.py` captures a fixed argv with a
deadline and byte cap; `verify/checks.py` turns recognized diagnostics into
template summaries. `workflow/tools.py` and `verify/runner.py` bind these
surfaces under fixed names for the orchestrator without widening approvals.

`workflow/` is the MVP 1 minimal deterministic orchestrator. `state.py` owns
contained, atomic, version-checked checkpoints under `.lean-weave/workflow/`
with a single-writer lease and a private control envelope; `results.py`
projects a typed `WorkflowResult`. `lifecycle.py` adds optional review-gate,
continuation, and in-flight/applied-effect fields on the control record.
`session.py` composes worktree provisioning with `create_orchestrator` for the
public CLI, freezes approvals, and reads archived terminal state.
`instructions.py` loads only bounded, registered stage fragments and
`planning.py` validates a `FeaturePlan` before any write. `budget.py` books
conservative reservations before dispatch and settles them against verified
usage; `tool_loop.py` runs a bounded, ephemeral tool loop with cancel checks.
`stages.py` owns transition policy and `orchestrator.py` drives plan →
implement → verify → retry, keeping effect guards until the outcome checkpoint
lands. `app.py::create_orchestrator` is the lazy wiring seam and accepts an
explicit `workspace_root`. Automatic writes require a caller `ToolApproval`,
and checks that execute workspace code require an injected
`IsolationBackend`; there is no direct-execution fallback.

`worktree/` owns the fixed Git adapter, routing registry under the Git common
directory, and `WorktreeManager` lifecycle (create / adopt / inspect /
cleanup). Managed worktrees live in an owner-only sibling parent outside the
source checkout. Routing never stores plans or budgets.

`integration/` is the optional V3 local Python service. `contracts.py` owns
strict, frozen, versioned request/result DTOs, fixed public codes, and the
public `ServiceError`; `service.py` owns host-issued `WorkspaceScope`,
identity revalidation, idempotent keyed admission, bounded status/result/diff
projection, strict single-use review decisions, and resume/cancel over the
existing `FeatureSession`. It adds no second orchestrator, state store, ledger,
provider loop, network service, MCP/ACP transport, background worker, or durable
job identity. Routing v2 adds only a submission digest to keyed records; legacy
v1 records stay unchanged. The service is not imported by the workflow engine,
and normal reads never dispatch an LLM call or run a Git status scan.

`adapters/mcp/` is the optional post-MVP local MCP stdio adapter authorized by
ADR-005. It is loaded only by an explicit `wl mcp serve`, imports the MCP SDK
only on that launch, and maps a bounded tool table onto public `FeatureService`
calls. It owns the local wire descriptors and request/response bounds but no
orchestration, state, provider, approval policy, or durable job. The separate
`wl mcp approve` operator process is SDK-free and calls the existing
`review_challenge`/`decide_review` methods from a foreground terminal. The
default install, imports and help paths stay SDK-free.

`code_index/` is the optional V2 persistent index. `identity.py` binds a cache
namespace to the resolved checkout path, device, and inode and validates an
owner-only external cache; `models.py` owns canonical facts serialization,
source revisions, policy/extractor keys, and stable identifiers;
`sqlite_store.py` validates the schema, integrity, manifest checksum, scoped
reads, and transactional writes; `index.py` performs strict admission,
incremental reconciliation, checked freshness/lookup, whole-generation reads,
scoped provider loads, and clear. The cache is disposable, contains no source
bodies or Git metadata, and is never consulted for membership, ranking, or
prompt authority. `app.py::create_code_index` is the lazy wiring seam; no cache
path, directory, or database is opened for help, provider construction, plan,
or verify.

`repository_map/` is the optional V2 compact map layer. It reads a checked
`IndexGeneration`, resolves traceable static imports into an in-memory graph,
ranks by direct import evidence, and renders budgeted views. `app.py::create_repository_map`
is lazy. Default ContextProvider behavior is unchanged; only explicit `wl map`
and `wl context build --indexed-map` consume map rows. No LangGraph, graph
database, or orchestrator dependency.

`context/retriever.py` and `context/retrieval_ranking.py` add opt-in task-aware
hybrid ranking over one strict text scan, with optional checked-graph and Git
path signals injected at `app.py::create_retrieval_provider`. Stage
`ContextProvider.build` is unchanged; only explicit `retrieve()` / CLI preview
paths consume ranked hits.

`context_cache/` is a separate optional V2 store keyed to checkout
path/device/inode under the private external cache root. It reuses the index
identity/lease patterns but owns a distinct schema, lock, epoch, and set of
`wl cache` maintenance commands. Only bounded deterministic metadata is
persisted behind live proofs; source/admin authority, prompts, task text, and
model output never enter it. `app.py::create_context_cache` and
`open_peer_fact_reuse` are lazy seams, and disabled mode performs no cache I/O.

`knowledge/` is the opt-in V5 interchange layer for verified AST declarations.
`contracts.py` owns the strict versioned record/evidence DTOs, canonical wire
codec and fixed refusal codes. `projection.py` derives file/symbol records and
reproves them through the existing strict retrieval scan and AST extractor,
keeping checkout identity, digest evidence and move-stable IDs separate from the
location that proves them; `_checked_projection` is the shared checked-scan
envelope. `extraction.py` is a separate transient metadata projection over one
such scan: file anchors, public signatures, literal `__all__` exports, direct
import headers, named `raise` spellings, fixed `pyproject.toml` keys, bounded
static candidates and AST/symtable-checked test associations. It reuses the V2
scoped graph and dependency analyzer, never invokes `rg`, executes tests or
calls a provider, and writes no store. `store.py` and its private
`_sqlite_store.py` add the separate V5-03 opt-in observation store: a
checkout-bound, owner-scoped SQLite namespace with a retained lease, exact
selector shapes, live reproof, `verified`/`inferred`/`stale`/`missing`/`conflict`
outcomes, bounded capacity and owner-local pruning. Construction is explicit,
all default paths are tripwired, and the recorded local disposition is NO-GO for
rollout because the absolute benchmark ceilings were missed. The package has no
default CLI, workflow, retrieval, prompt, client or storage hook; serialized
`verified` is only a claim until explicit synchronous reproof. See
`docs/knowledge-records.md`.

`context/packer.py`, `packing_source.py`, `packing_tokens.py`,
`packing_session.py`, and `packing_gateway.py` add the opt-in V2 composition
surface. `PackedContextV2` is additive: whole units are materialized from one
strict scan, deduplicated, budgeted by independent section caps, and tracked in a
process-local expansion session that stores revisions/coverage/receipts rather
than source bodies. The DeepSeek adapter attaches a local wire guard validated
before gateway booking or transport. `app.py::create_context_packer` is lazy; no
index maintenance, stage prompt change, or orchestrator dependency is added.

`context/stage_package.py` is an explicit, **unwired** local prototype for
revision-bound stage packages. It composes the existing V2 packing, dependency
proof, strict scan and wire normalization into one canonical manifest and
reproof handle for six caller-supplied profiles. It has no default CLI, workflow,
retrieval, prompt, provider, state or client hook; native retention was audited
NO-GO and the native wiring was withdrawn. Do not treat it as a product entry
point without a separately approved activation plan.

`context/dependency_coverage.py` is the opt-in L1/L2 packing policy for verified
use-site closure. `DependencyAnalyzer` builds a scan-local AST projection over
already-admitted snapshots plus a scoped import graph from `repository_map/`; it
resolves unique unconditional imports and top-level definitions, retains whole
original import statements when referenced, and reports typed uncertainty instead
of guessing. `ContextPacker` fits mandatory roots and proven closure before map
rows, applies independent `context.dependency_coverage` depth/definition/token
ceilings under existing total/source caps, and binds analyzer contract version plus
exact relationships onto expansion receipts for delivery-time re-proof against the
original checked read universe. ContextCache may reuse path-local facts/spans only;
dependency links, traversals, and ready packs are never persisted. Disabled mode
keeps legacy packing and receipt bytes unchanged.

`metrics/analytics.py` and `workflow/stats.py` are read-only reporting
projections over the existing atomic attempt journal and control checkpoint.
They never book a second charge or create a second telemetry store.
`wl stats` exposes feature and checkout views; absent evidence is unavailable,
not zero, and in-flight/legacy records are marked partial. `benchmark/` is the
installed deterministic benchmark core (packaged fixtures, offline workflow and
retrieval suites, run/compare/report schema, threshold eligibility, explicit
live admission), with `benchmarks/` retained as a compatibility wrapper. V1
workflow defaults, budgets and verification paths are unchanged.

Operator-only release evidence lives under `benchmarks/release_evidence.py`,
`release_blind_capture.py`, and `release_blind_score.py`. These are stdlib or
developer wrappers that bind clean double builds, freeze run IDs, publish
offline/live/blind receipts, and emit fail-closed decide verdicts. They are not
product CLI surfaces, do not change V1 defaults, and never persist holdout
oracles into the package.

## ADRs

| ADR | Topic |
|-----|-------|
| ADR-001 | Component boundaries |
| ADR-002 | Orchestrator LangGraph vs minimal |
| ADR-003 | LLM provider DeepSeek |
| ADR-004 | Context isolation and state |
| ADR-005 | Optional external client protocol adapters |

## Related references

- Contracts, schemas, isolation, risks, MVP acceptance under `.ai-factory/references/v1-01-*.md`
- Spikes under `spikes/`
- Integration service guide: `docs/integration-api.md`
