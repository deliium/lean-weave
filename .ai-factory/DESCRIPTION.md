# lean-weave

Token-efficient AI coding pipeline that automates feature development with structured workflow state, DeepSeek LLM calls, and deterministic local verification — minimizing total tokens while preserving implementation quality.

## Stack

- **Language:** Python ≥3.12
- **Packaging:** uv (`pyproject.toml`, `src/lean_weave`)
- **CLI/configuration foundation:** Typer (Click-based release), Click, PyYAML; product configuration is `.lean-weave/config.yaml` (separate from AI Factory tooling). Executables: `wl` and `lean-weave`.
- **Context retrieval:** deterministic, LLM-free `context/` package — bounded repository inventory with `pathspec` ignore semantics, AST symbols/imports, literal search (`rg` stdin with Python fallback), optional preview Git recency, lexicographic ranking, provenance, progressive expansion, and prompt budgets.
- **Code tools:** standalone `executor/` and `verify/` APIs for bounded reads, exact single-file patches, approved checks, and read-only Git path/status inspection. YAML does not authorize writes or spawns; the workflow binds them through a caller approval snapshot, with no tool CLI.
- **Workflow:** minimal deterministic `workflow/` orchestrator (plan → implement → verify → bounded retry) with contained atomic checkpoints under `.lean-weave/workflow/`, typed results, plan policy, bounded tool loops, and per-scope token/call budgets. Public CLI wiring via `workflow/session.py` and `worktree/` isolation (`wl feature` / resume / status / cancel / result).
- **Integration API (V3):** `integration/` exposes a versioned, client-neutral synchronous Python service over `FeatureSession` with host-issued workspace scope, idempotent keyed starts, bounded status/result/diff projections, strict single-use review decisions, resume/cancel, and fixed stable errors. No second orchestrator, store, ledger, provider loop, MCP/ACP transport, or durable jobs.
- **Local MCP adapter (V3, optional):** `adapters/mcp/` is a post-MVP stdio adapter authorized by ADR-005 and loaded only by explicit `wl mcp serve`. It maps a bounded review/read/resume/cancel tool table onto public `FeatureService` calls, keeps the MCP SDK in the optional `mcp` extra, and uses a separate SDK-free `wl mcp approve` foreground-terminal command. No second authority, provider loop, state, or durable job; V3 stdio is not durable if the host dies.
- **Code index (V2):** optional disposable SQLite cache under `${XDG_CACHE_HOME:-~/.cache}/lean-weave/code-index/<checkout-key>/`; strict descriptor-relative admission, AST fact extraction, content-hash incremental reconcile, checked lookup, and per-checkout isolation. Explicit offline commands `wl index build/update/status/clear`; no LLM calls, no prompt authority, no writes into the checkout.
- **Repository map (V2):** `repository_map/` builds an in-memory static import graph from a checked index generation; budgeted `wl map show|module|dependencies|references` and optional `wl context build --indexed-map`. No LLM, no automatic index maintenance, no workflow orchestrator changes.
- **Task-aware retrieval (V2):** `context/retriever.py` ranks admitted files/definitions with hybrid signals; opt-in `wl context rank|explain|search --task-aware` and `DeterministicContextProvider.retrieve`. Stage builds unchanged; evaluation via `python -m benchmarks.retrieval`.
- **Token-aware packing (V2):** `context/packer.py` composes revision-checked ranked source under independent section/request budgets (L0 map, L1 definitions, bounded explicit L2 expansion); opt-in `wl context build|inspect --packed` and `wl context budget`; explicit guarded DeepSeek adapter. No embeddings, LLM summaries, or workflow-stage changes.
- **Dependency coverage (V2):** opt-in `context.dependency_coverage` (disabled by default) runs scan-local AST/import proof in `context/dependency_coverage.py` during L1 packing and explicit L2 expansion; admits whole verified definition/import groups under independent depth/definition/token sub-caps before map/optional source; reports provenance and typed uncertainty; never persists proof graphs or invents targets. Independent development gates live under `tests/retrieval_dependencies/` (not holdout/release certification).
- **Context cache (V2):** opt-in checkout-local `context_cache/` SQLite store for deterministic facts, import relations, map rows, ranking projections, and packing spans; live keys/proofs, bounded LRU storage, epochs, explicit `wl cache status|stats|clear|rebuild`, and optional trusted peer facts. No model-response caching, dependency proofs, distributed store, background work, or prompt authority.
- **Workflow context (V2):** `context.workflow_mode` opts the existing Python orchestrator into scoped planning, implement, and retry projections through `workflow/context_lifecycle.py`; guarded packed rounds, bounded current-task expansion, deterministic diagnosis, safe V1 fallback, and non-persistent telemetry. V1 remains the default.
- **Knowledge records (V5, opt-in):** `knowledge/` provides a versioned, disposable Python-only interchange for verified AST declarations and provenance. Explicit `project_record` / `require_current` / `project_hit` calls reuse the strict retrieval scan and AST facts, keep source/tests/ADRs authoritative, refuse stale or ambiguous evidence, and write no store. `knowledge/extraction.py` adds a transient `extract_evidence` batch over one checked scope: file anchors, public signatures, literal exports, direct import headers, named `raise` spellings, fixed `pyproject.toml` keys, bounded static candidates and AST/symtable-checked test associations. It reuses the V2 map/analyzer, never invokes `rg`, executes tests or calls a provider, and adds no default CLI, workflow, retrieval, prompt or client hook. `knowledge/store.py` and `knowledge/_sqlite_store.py` add the separate opt-in V5-03 observation store: one checkout-bound, owner-scoped SQLite namespace with a retained lease, exact selector/fresh-reproof lifecycle (`verified`/`inferred`/`stale`/`missing`/`conflict`), bounded capacity and owner-local `prune`. It is constructed only by an explicit local caller, is used by no default path, and its measured local disposition is NO-GO for rollout (absolute timing ceilings missed).
- **Token analytics and benchmarks:** read-only `wl stats` joins the existing attempt journal and checkpoint; installed `lean_weave.benchmark` owns the packaged fixture corpus, offline workflow/retrieval suites, versioned run schema, comparison eligibility, threshold gates and Markdown/JSON reports. `benchmarks/` remains a developer compatibility wrapper; live evaluation is explicit and bounded.
- **Release evidence (operator tooling):** stdlib `benchmarks/release_evidence.py` plus blind capture/score helpers produce clean double-build proofs, artifact bindings, frozen run IDs, offline/live dispositions and fail-closed `decide` verdicts. Evidence stays external; historical holdouts are archival only. See `docs/v2-release-evidence.md`.
- **LLM:** DeepSeek OpenAI-compatible API (`deepseek-flash` / `deepseek-v4-pro`) via the locked `openai` SDK client; centralized budgeted `DeepSeekProvider` with an atomic JSONL usage ledger
- **Orchestrator (MVP 1):** minimal deterministic state machine (LangGraph deferred; spike retained)
- **Schemas:** Pydantic FeatureState / FeaturePlan / tasks / VerificationResult

## MVP 1 exclusions

The MVP 1 core runtime has no MCP/ACP transport, Docker orchestration, background
workers, or multi-agent architecture. Optional post-MVP adapters are permitted
only under ADR-005 and stay outside the core (see `docs/mcp.md`).

## Pointers

- Architecture: `.ai-factory/ARCHITECTURE.md`
- Plan: `.ai-factory/plans/v1-01-architecture.md`
- Human docs: `docs/getting-started.md`, `docs/architecture.md`, `docs/code-index.md`, `docs/context-retrieval.md`, `docs/context-packing.md`, `docs/integration-api.md`, `docs/mcp.md`, `docs/opencode.md`, `docs/knowledge-records.md`
- Roadmap: `.ai-factory/ROADMAP.md`
