# Project Roadmap

> Token-efficient AI coding pipeline: structured FeatureState, DeepSeek, deterministic verify — minimize tokens without sacrificing quality.

## Milestones

- [x] **Architecture and technical validation (v1-01)** — Contracts, schemas, spikes, ADRs, isolation, MVP 1 acceptance gate
- [x] **Git bootstrap** — Initialize repository, baseline ignore/hygiene, first commits of architecture artifacts
- [x] **Core StateStore + MetricsCollector** — Persist FeatureState under `.lean-weave/`; token/usage counters only (no chat history)
- [x] **LLMProvider (DeepSeek)** — Thinking/tools/`reasoning_content` echo, JSON mode caveats, usage fields; live probe when key available
- [x] **ContextProvider** — Stage-scoped budgets, digests, allowlists; ban secrets/skill trees/cross-stage transcripts
- [x] **Minimal WorkflowOrchestrator** — plan → implement → verify → retry/interrupt/resume on FeatureState (LangGraph remains deferred)
- [x] **CodeExecutor + VerificationRunner** — Subprocess cwd jail; deterministic compile/test/schema gates (no LLM verify in MVP)
- [x] **Thin CLI** — Feature start/resume/status commands wired to orchestrator; keep `lean_weave:main` canonical
- [x] **End-to-end MVP feature loop** — Offline CLI/worktree acceptance and token baseline corpus (live DeepSeek capture optional; see `docs/mvp1-readiness.md`)
- [x] **V2 - Context Intelligence** — Persistent incremental code index and compact repository maps (`wl index` / `wl map`); optional indexed context preview; no embeddings or LangGraph
- [ ] **V3 - Client Integration** — Client-neutral `FeatureService` and optional local MCP stdio adapter with terminal approval delivered (v3-02, v3-03); OpenCode client delivered (v3-04); JetBrains Air in PyCharm documented with live Air **NOT VERIFIED** (v3-05); no second orchestrator, provider loop, or durable jobs
- [ ] **V4 - Agent Execution Interoperability** — Client-neutral execution contracts (v4-01) plus native recovery and human-control hardening (v4-03, v4-04) delivered and locally verified; OMP adapter (v4-02), Herdr runtime adapter (v4-05) and cross-backend hard-budget/stop runtime recorded as **NO-GO** for managed execution; no second orchestrator, state store, ledger, or provider loop
- [x] **V5 - Verified Knowledge** — Versioned disposable knowledge contracts (v5-01) plus explicit deterministic evidence extraction over checked source, tests and project config (v5-02); opt-in, with no provider calls, prompt integration or workflow/retrieval connection. V5-03 adds a separate explicit observation store whose measured local disposition is NO-GO for rollout (absolute timing gate missed).
- [x] **V6 - Workflow Context Optimization** — Stage-scoped context compiler audited and prototyped (v6-01): six-profile revision-bound packages, deterministic manifests and strict closure gates; native retention is NO-GO on the frozen whole-task value rule, and the compiler remains an unwired explicit local API. Artifact-based cross-session memory audited (v6-02): same-feature resume reused, native request/plan admission hardened, and independent-process parity verified for the available arms; new memory runtime, OMP mirroring and the strict-V2 repair arm remain NO-GO.
- [ ] **V7 - Evidence-Driven Optimization** — Whole-task economic baseline audit complete (v7-01: 8/8 scripted cells reconciled, 252 scripted tokens, runtime **NO-GO** for added machinery); adaptive context-policy audit (v7-02) closed as runtime **NO-GO** (no safe selector gap over native L1; local screen **NOT EVALUATED**); real cohort, billing and break-even remain **NOT EVALUATED**, so optimization work is pending measured evidence
- [ ] **Hardening** — Prompt-injection allowlists, executor path canonicalization, git-present isolation when `.git` exists
- [ ] **Optional LangGraph revisit** — Only if HITL/branching complexity justifies ADR-002 revisit

## Completed

| Milestone | Date |
|-----------|------|
| Architecture and technical validation (v1-01) | 2026-11-08 |
| Git bootstrap | 2026-11-18 |
| LLMProvider (DeepSeek) | 2026-11-18 |
| ContextProvider (deterministic offline preview) | 2026-11-19 |
| CodeExecutor + VerificationRunner | 2026-11-19 |
| Core StateStore + MetricsCollector | 2026-11-20 |
| Minimal WorkflowOrchestrator | 2026-11-20 |
| Thin CLI | 2026-11-20 |
| End-to-end MVP feature loop | 2026-11-21 |
| V2 - Context Intelligence | 2026-11-21 |
| V5 - Verified Knowledge (v5-02 evidence extraction) | 2026-12-11 |
| V6 - Workflow Context Optimization (v6-01 audit; v6-02 admission hardening; native retention/new memory NO-GO) | 2026-12-12 |
