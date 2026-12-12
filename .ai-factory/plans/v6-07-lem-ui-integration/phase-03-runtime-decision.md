# Phase 3: Runtime decision and gated prototype

Plan: [index.md](index.md)\
Tasks: 4\
Depends on: Phase 2 / Tasks 2–3

## Objective

Close with reuse or audited NO-GO unless a documented gap, proven local interface and explicit user GO all exist. Only then evaluate a reversible presentation-only prototype.

## Current-Code Evidence

| Path | Symbols / behavior | Why it matters |
|---|---|---|
| `src/lean_weave/integration/contracts.py`, `src/lean_weave/integration/service.py` | `FeatureRequest`, `ResultRequest`, `DiffRequest`, `WorkspaceScope`, `FeatureService` | Existing strict authority and bounded responses. |
| `src/lean_weave/cli/commands/mcp.py`, `src/lean_weave/adapters/mcp/tools.py` | `serve`, read-only tool table, `ApprovalStatus` | Existing trusted `wl` interface; no CLI-output parser or custom transport is warranted. |
| `src/lean_weave/adapters/mcp/approval.py` | `run_approval` | Only present an indication; preserve foreground human decision. |
| `docs/mcp.md`, `tests/adapters/mcp/test_stdio.py` | `test_client_wait_expiry_keeps_the_original_call_alive`, `test_protocol_cancellation_leaves_no_marker`, `test_input_eof_while_active_exits_cleanly_without_cancel` | A local wait deadline, completion of an admitted request, and workflow cancellation are distinct. |
| `.ai-factory/adr/ADR-005-optional-external-client-protocol-adapters.md` | §§1–9 and rejected CLI passthrough | No arbitrary subprocess wrapper, core dependency or expanded authority. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `.ai-factory/plans/v6-07-lem-ui-integration/index.md` | Modify during execution | Record GO/NO-GO/reuse, tested versions and evidence limits. |
| `examples/lem/lean-weave-view.lisp` | Conditional new file, only after separate user GO and approved refinement | Manually loaded read-only presentation with an already installed and verified local MCP client. |
| `examples/lem/lean-weave-view-tests.lisp` | Conditional new file under same gate | Small offline rendering, refusal, selection and restart tests for the optional example. |
| `docs/lem.md` | Conditional modify under same gate | Document only tested opt-in load/unload and the matching runtime tuple; preserve the manual path. |

## Task 4: Decide whether to prototype a Lem view

### Intent

Preserve the manual solution by default and spend runtime/maintenance effort only on a demonstrated unmet user interaction.

### Implementation Steps

1. Compare Task 3 with the predeclared thresholds. Close as **ALREADY COVERED** if available surfaces meet the workflow without the measured convenience shortfall. Close as **audited NO-GO** if the gap cannot be demonstrated, a safe transport is unavailable, the candidate cost is disproportionate, or the owner declines. Distinguish `NOT EVALUATED` host rows from positive evidence. This is a complete outcome; create no Lisp on either closure.
2. Before proposing GO, bind the exact open-source Lem build, supported renderer, Common Lisp runtime and **existing provider-free local MCP client** in that build to help/source and an offline compatible stdio probe. Specify verified Lisp entrypoints, existing JSON/request API, bounded cancellation/reset behavior, and exact test invocation in an approved refinement of this plan. No guessed Lem class, vendor schema or subprocess API; if any proof is missing, stop. A Lem MCP server, shell command buffer, raw terminal output parser or homegrown MCP client is insufficient. Ask the user to approve the named gap, pinned interface and exact touched paths before runtime work. Absence of GO leaves runtime blocked.
3. After approved refinement only, add `lean-weave-view.lisp` as a manually loaded example outside Python packaging. Add a command that asks for an explicit feature ID in a host-prebound canonical checkout, requests `status` and on explicit user action requests `result`, `diff` or `approval_status` using the existing read-only `wl mcp serve` host. Draw a text-only buffer; expose no file-opening, approval/submission command, raw response, subprocess passthrough or terminal automation. The approval area indicates status and links conceptually to the existing separate operator workflow; it has no action binding. It must work without Herdr or OMP. Prefer the proven ncurses renderer; webview is out of the prototype unless the approved evidence independently covers it.
4. Bind a read to the trusted connection, feature ID and in-memory selection generation. On workspace/host change, close, restart or reselection, clear displayed data and invalidate the outstanding response; never restore selections from disk. On a five-second client wait deadline, display unavailability and ignore the late payload for presentation. An outstanding call still owns its slot until it settles or a dedicated read-only connection is verified closed and replaced on explicit user action using the proven client API. Until then, send no new read and do not interpret protocol cancellation, timeout or EOF as feature cancellation or server completion. A late settlement may release the slot but cannot repaint an invalid view. No polling, automatic retries, background worker or automatic first launch. Consume only bounded typed `structuredContent`, with matching request and response identity; discard schema drift, malformed/oversized replies and refusals without retaining older data.
5. For a functional gap, repeat five paired trials against the best applicable existing route using the common steps; verify the missing required outcome separately on the candidate in all five trials. Incomplete baseline runs are not zero-time samples. Require no task, correctness, safety or verification regression and record any added overhead on common steps. For convenience, compare complete matched runs to the best tested complete route; retain only for at least a 20% and five-second improvement in median elapsed time and at least two fewer median actions. In either case record observed latency, requests/bytes, restart/error behavior, setup/operator time and expected maintenance. Zero UI-attributable provider calls/tokens/spend, no new dependency/extra, no persistence and invariant parity are mandatory. Remove the candidate if any hard gate fails or the benefit is unmeasured.

### Required Interfaces and Contracts

- Fixed allowlist: `status`/`approval_status` with `api_version: 1` and `feature_id`; `result`/`diff` may also send `limit: 1..32`. Existing `WorkspaceScope` is chosen by the trusted host. No client-supplied root/path/identity proof, no operator config on the read host, no `start`, `resume`, `cancel`, `review_challenge` or `decide_review` calls. The host starts the existing local stdio command directly with fixed argv and grants; no shell interpolation, configurable command passthrough or new transport.
- One unsettled read per view's dedicated read-only connection; five-second UI wait budget (not a server deadline); 32 KiB compact JSON arguments and 64 KiB compact JSON result maxima, distinct from the MCP frame limit. If the pinned client cannot bound delivery or prove settlement/closure without new infrastructure, the prerequisite fails.
- Validate `feature_id` on status/approval/diff and nested `feature.feature_id` on result against the request. Display only canonical status/reason/next action, bounded verification outcome/counts, task ID/status if needed, and safe relative path metadata with explicit `availability` and `truncated`. An empty `filtered`, `archived` or `unavailable` list is not `clean`. Control characters/bidi are escaped as text. Do not render absolute paths, raw code, request payloads, descriptions, plan materials, review tokens/digests or arbitrary diagnostics; user-supplied path values are never opened. No feature, worktree, workflow-context, budget, ledger or client-config write.

### Requirement Evidence

Original Request work 3–5, decision gate and verification; `.ai-factory/RULES.md`; ADR-005 §§2, 5–8; `docs/mcp.md`; V4-05 NO-GO is unchanged and unrelated to an editor read. The prerequisite questions and owner gate are explicit in the index.

### Error Handling and Logging

Expose only fixed statuses such as unavailable, selection changed, incompatible or the existing safe refusal code. No automatic retry even on `busy`; refresh requires new operator action. A valid business `failed` or `review_pending` is a displayed business state, never inferred from vendor signals. If approved, add optional local DEBUG timing/outcome category only (no raw IDs, paths, frames, plan/source or network logging).

### Tests

- For reuse/NO-GO, verify decision against the Phase 1–2 evidence and the unchanged product/approval surfaces. No new tests.
- After GO: use a pure fixture/fake for the verified client boundary in `examples/lem/lean-weave-view-tests.lisp` to exercise matching and mismatching response IDs (including nested result), availability/truncation, unknown/foreign ID, version mismatch, malformed/oversized payload, timeout while still outstanding, late settlement after reselect/close without repaint, and successful new read after confirmed settlement/reconnect. Also check editor restart with no selection, absent Herdr/OMP, forbidden requests and hostile path/control text. Run the exact bounded pinned Lisp invocation established by refinement, with a private temporary home and no network. Perform a real installed ncurses smoke against the packaged reviewed fixture and repeat the Phase 2 safety suite. Fakes demonstrate presentation contracts only; they do not prove actual Lem/MCP integration.

### Acceptance Criteria

Explicit audited disposition or explicit owner GO followed by verified runtime/value results. No runtime remains if the compatibility, safety or value proof fails. Document the exact versions for any positive support claim.

### Verification

For no-code closure, inspect the diff for only the approved docs/plan paths and verify no dependency or state schema change. For GO, verify absence of new grants/dependencies and prove fixture origin, checkpoints and usage ledger are unchanged by reads and view lifecycle, including negative cases. Formal V2 release evidence is outside this task.

## Phase Risks and Mitigations

- **Rollback:** Unload/close the optional view and stop only its read-only host via the client; remove the candidate files and opt-in instructions if the candidate is withdrawn. There is no migration, cache wipe, feature cancellation or user configuration change.
- **Estimated overhead:** No-code closure has no runtime overhead. Candidate: 0 added provider sends/tokens and $0 provider spend; one local call per explicit action; no recurring polling, ≤5 seconds of UI wait per read, ≤64 KiB per result. Budget at most two engineer-days for prototype plus tests and one half-day per supported version change; if the estimate is exceeded, re-evaluate instead of expanding scope.

## Phase Completion Checklist

- A truthful, evidenced terminal disposition is recorded; conditional code is either verified with approval or never retained.
- Update only Task 4 in `index.md` after verification.
