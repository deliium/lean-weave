# Phase 1: Establish what the pinned OMP RPC can do

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: none for the read-only audit; V4-01 GO and scoped V3 verification would be prerequisites for runtime work.

## Objective

Bind the installed executable to its upstream documentation and distinguish documented capabilities from behavior observed without submitting a task.

## Current-Code Evidence

| Path | Evidence |
|---|---|
| `docs/v4-execution-contracts.md` §§3, 4, 5.4 | V4-01 audit committed at the final audited HEAD: idle RPC observed; license binding, mediation, active termination and source parity were unverified in that earlier audit. |
| [Tag ref](https://api.github.com/repos/can1357/oh-my-pi/git/ref/tags/v19.4.9), [release assets](https://api.github.com/repos/can1357/oh-my-pi/releases/tags/v19.4.9), [tagged MIT license](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/LICENSE) | `v19.4.9` resolves to `67e3ac158b31c811b126d7e0e201ce62c60001b7`; the release asset digest for `omp-linux-x64` matches local SHA-256 `c75620e4733fb5d49cb2d0690c50758c2594bce64e6c30604b7adc3e9cb5c156`. The tagged coding-agent manifest also declares MIT and version `19.4.9`. |
| [Pinned `docs/rpc.md`](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/docs/rpc.md), [RPC types](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/packages/coding-agent/src/modes/rpc/rpc-types.ts), [RPC implementation](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/packages/coding-agent/src/modes/rpc/rpc-mode.ts) | Authoritative wire sources for this binary, plus its own `--version` and `--help`. |

## Files to Change

| Path | Action |
|---|---|
| `.ai-factory/plans/v4-02-omp-backend-adapter/phase-01-pinned-rpc-evidence.md` | Record the pin and bounded observations here. |
| `.ai-factory/plans/v4-02-omp-backend-adapter/index.md` | Link the evidence and record Task 1 completion. |

## Task 1: Bind and inspect the installed RPC surface

### Intent

Resolve the version/license question without inferring authorization, integration support or active execution from a matching release.

### Implementation Steps

1. Resolve `command -v omp`, run `sha256sum` on that executable, and read `--version` and `--help` with a cleared environment and an 8-second deadline. If missing, record `ABSENT`; no install, discovery at application startup, or runtime/config change.
2. Compare the executable digest, version, release asset, and tagged source/license. Read the pinned RPC docs, types and relevant dispatch. Treat a different hash or version as unverified until the same comparison is repeated.
3. In an empty scratch cwd/home with a cleared environment, no network and no repository bindings, start a single no-session RPC child with an inert model selection and dummy credential. Exercise only `get_state`, `get_session_stats`, one unknown command, and idle `abort`, each with a distinct string ID. Close stdin, drain stdout and stderr independently of application logs, and require exit within 12 seconds. Use only safe projections of the observed frames.

### Required Interfaces and Contracts

| Surface | Evidence at this pin and implication |
|---|---|
| Transport | Custom UTF-8 JSONL over stdio. Observed `ready`, `protocolVersion: 1`, `supportedProtocolVersions: [1, 2]`, `maxFrameBytes: 1048576`; the advertised peer cap is no guarantee of a host memory bound. Prefer v1 and a smaller verified host cap if reopened; do not implement v2 reassembly preemptively. |
| Correlation / session | Responses carry the supplied string `id` and `command`; parse failures can have no ID. `get_state`/`get_session_stats` identify the OMP session; its identity is process-local metadata for this usage, not route or approval authority. `get_state` can contain system prompts, so no raw projection. |
| Admission / completion | `response` success for `prompt` means admission. A local command can complete with `agentInvoked: false`; that is no coding result. A later same-ID `prompt_result` can say `completed`, `aborted`, or `error`; `sessionSettled` can be false. `agent_end` is not correlated task completion. `session_settled` is distinct from process exit, and no protocol frame can confer feature success. See `docs/rpc.md` lines 119–126 and 348–389. |
| Tool callbacks / interaction | `set_host_tools` registers host-owned tools; `host_tool_call` carries an `id` and `toolCallId`. This does not prove all native effects route through the host. `extension_ui_request` includes forms. Headless `--no-ui` fails closed for interactive approvals according to the docs; do not infer human consent from a dialog. On a future reviewed transport, reject unsupported calls with fixed errors or cancel the dialog with the exact ID; do not signal `timedOut: true` to refuse a form or ask prompt (the docs describe default/recommended answers on timeout). See lines 823–870, 1366–1454 and 1549–1557. |
| Accounting | Observed `get_session_stats.tokens` fields `input`, `output`, `cacheRead`, `cacheWrite`, `reasoning`, `total`. Treat as backend session observations; embedded totals and snapshots must not be summed; absent per-route/subagent/retry counters remain unknown unless separately attributable. `contextUsage.tokens` is a local estimate. `--max-cost` allows in-flight overshoot and `--offline` is not a firewall. |

### Requirement Evidence

Original Request work items 1–4 and 6; V4-01 §5.4. The upstream tag closes the earlier source/license binding gap for this binary. The idle run does not test a model turn, a form answer, built-in tool mediation, active cancellation, provider budgets, or descendant termination.

### Error Handling and Logging

At INFO record version, digest match, result category and exit status. DEBUG may include frame types, response IDs generated by the probe, counts and byte lengths. Do not print child stderr, raw frames, session handles, provider payloads, or inherited environment. An ID mismatch, malformed frame, nonzero exit or timeout is a failed probe; report unavailable coverage and retain runtime NO-GO.

### Tests and Verification

Observed on Linux with the installed executable at `$HOME/.local/bin/omp`. Reproduce using `bwrap --unshare-net --unshare-pid --die-with-parent --clearenv`, read-only `/usr`, `/etc` and the pinned executable, private `/tmp/home` and `/tmp/cwd`, and the standard Linux `/bin`, `/lib`, `/lib64` mappings. Use `--mode rpc --no-session --no-tools --no-extensions --no-skills --no-rules --no-context-files --offline --model openai/gpt-5.2` and `OPENAI_API_KEY=offline-placeholder` only in this isolated probe. Feed these JSONL records with EOF and a 12-second outer deadline:

```jsonl
{"id":"v402-state","type":"get_state"}
{"id":"v402-stats","type":"get_session_stats"}
{"id":"v402-unknown","type":"list_tools"}
{"id":"v402-idle-abort","type":"abort"}
```

Observed: all four replies correlated, `list_tools` returned failure, idle `abort` acknowledged, exit 0 after EOF, 31,763 stdout bytes (including unsolicited frames), and zero stderr bytes. Session identity was present in inspected state and stats, and both reported an idle context estimate of 2,631 tokens. No prompt was sent. No new test file or reusable launcher is introduced for this audit.

### Acceptance Criteria

The release pin, schema sources and observed frame outcomes are reproducible; an idle acknowledgement and clean EOF are never presented as active cancel or successful execution.

## Phase Risks and Mitigations

- Version strings are weaker than artifact digests; bind all findings to the exact binary. Keep OMP launch out of normal Lean Weave paths.
- Rollback: no repository runtime, session or user setting change. Probe scope is limited to the private namespace; exit discards it. Any report correction belongs in this bundle.
- Overhead: one startup, four control exchanges, zero model prompts or billable cost. The idle estimate and control wire bytes measure different things.

## Phase Completion Checklist

- Pin, RPC sources, observed outcomes and unverified behavior are recorded.
- Task 1 progress is recorded only in `index.md`.
