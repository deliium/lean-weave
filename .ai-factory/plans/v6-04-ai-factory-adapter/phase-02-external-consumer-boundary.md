# Phase 2: Test the external consumer boundary

Plan: [index.md](index.md)
Tasks: 2
Depends on: Phase 1 / Task 1.

## Objective

Identify whether an actual external consumer needs more than direct artifact access and test the smallest advisory input boundary. Do not ship or activate an executor.

## Current-Code Evidence

| Path | Symbol or section | Relevance |
|---|---|---|
| `src/lean_weave/workflow/instructions.py` | `STAGE_FRAGMENTS`, `load_instructions` | Existing bounded stage instruction order and selection. |
| `src/lean_weave/context/stage_package.py` | `compile_stage_package`, `require_current_stage_package` | Explicit, unwired PLAN/IMPROVE/IMPLEMENT/CONTINUE/VERIFY/FIX mapping precedent; no new compiler or activation. |
| `src/lean_weave/integration/service.py`, `src/lean_weave/workflow/session.py` | `FeatureService`, `FeatureSession` | All existing Lean Weave controls keep their original authority. |
| `src/lean_weave/workflow/planning.py`, `src/lean_weave/schemas/models.py` | `parse_plan_response`, `FeaturePlan`, `FeatureState`, `VerificationResult` | Provider-plan parsing and workflow truth are separate from external artifact observations. |
| `docs/opencode.md`, `docs/v4-execution-contracts.md` | OpenCode optionally calls native service; audited conceptual task seams | Supported V3 client is a comparison surface, not an external implementation plug-in. |
| `src/lean_weave/knowledge/projection.py` | `require_current` | Source reproof precedent; its Python declaration domain does not include AI Factory plans. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `$AUDIT_DIR/test_external_consumer.py` | Create in scratch after Task 1 | Fake host reader and external consumer, comparison oracle, zero-effect assertions. |
| `.ai-factory/plans/v6-04-ai-factory-adapter/index.md` | Record whether a named consumer has a reproducible unmet need | Update Task 2 only after the boundary checks. |
| `src/lean_weave/`, `.opencode/`, `docs/examples/`, config, lockfiles | None | No imports, registration, product integration, tool execution, or persisted adapter. |

## Task 2: Test advisory handoff without granting execution authority

### Implementation Steps

1. Choose the cheapest eligible reuse arm: an operator or existing host uses native AI Factory discovery/continuation and reads the explicit plan and native gate output directly. A caller needing Lean Weave status uses existing `FeatureService` or already-configured OpenCode/MCP; historical V3 evidence establishes that client path, not an AI Factory integration. Document one named consumer, frequency and reproducible task the reuse arm cannot safely satisfy. If none is available, record `no_consumer`; run the refusal and fake-consumer tests anyway, but do not treat a fake as value evidence.
2. Verify Task 1's scratch manifest, then test a pure, synchronous metadata handoff with already-admitted bytes. A trusted host supplies the explicit action, checkout scope and canonical artifact identities; no artifact may supply new paths to read. A fake reader asserts every open is within the host set. For an ultra bundle, validate the ordered links against this set before reading details; refuse symlinks, traversal, aliases, drift or unapproved members. Read at most 32 phase files, 256 KiB per artifact, 2 MiB total, 256 task rows, and 64 KiB of gate output for the experiment. Strict UTF-8, no partial projection, no fallback to a wider scope. Bounds are experiment limits, not claims about AI Factory's native limits.
3. Test that a caller-selected label maps to existing stage categories for display: PLAN → plan; IMPROVE/IMPLEMENT/CONTINUE → implement; VERIFY → verify. Do not infer IMPROVE from incomplete tasks, append VERIFY when all checkboxes are checked, or add a FIX/retry rule. Project a deterministic order only: explicit profile label, selected plan identity and snapshot, recorded task progress and unmet recorded dependencies, then separately supplied gate observation. Return no prompt bodies and no actual provider payload. Context construction and mandatory closure stay with existing V1/V2 paths; the existing V6-01 compiler is a comparison only.
4. Model two separate host inputs: the expected Verify invocation and the capture the host obtains directly from that invocation's completed final output. The simulated capture binds `(checkout_identity, plan_id, snapshot_digest, source_revision, checked_input_digest, invocation_id, output_sha256)`; hash the exact received output bytes and compare against the independently supplied capture. `checked_input_digest` covers the host-admitted Verify inputs and their current bytes, not paths asserted by gate JSON. Compare the invocation's pinned inputs before and after the run and again at publication, so a same-HEAD worktree edit is drift. An incomplete checked-input set or lack of independently captured completed output leaves the observation `unbound`; a mismatched capture, output digest, invocation or current snapshot leaves it `stale` and non-positive. A synthetic host proves these comparisons only. The observation may describe a native result if a real host provides corresponding evidence; it never authorizes work or establishes independent correctness.

### Required Interfaces and Contracts

- Scratch contract only: `inspect_artifacts(selection, admitted_snapshot, gate_input=None) -> ArtifactView | Refusal`. Selection is caller-supplied; admitted snapshot contains exact path identities and bounded bytes. Gate input carries optional output bytes and independently supplied host invocation/capture evidence. `ArtifactView` contains mode, snapshot digest, ordered stable task keys, checked/unchecked state, unmet recorded dependencies, stage label and optional gate observation. No provider object, process handle, filesystem path disclosure, raw Markdown, gate summary or executable action.
- A fake external plug-in is a caller of this function, receiving data only on success. Identity, invocation, cancellation, approval and verification stay with their existing owners. Lean Weave does not load, spawn, supervise or trust the plug-in, nor import the scratch contract. Direct external tooling remains under its own authority and is not reported as managed execution.
- If the external tool is absent, the helper (if ever approved) is optional and returns `unavailable`. Missing/invalid optional gate input yields no positive gate outcome; test both absent verification and malformed supplied verification. None of these paths changes normal `wl`, V1 fallback or opt-in V2.

### Requirement Evidence

Original Request items 2–4 and 6–7; ADR-001/002/004, RULES, the scope and approval rules of ADR-005 for any existing transport use, V6-01's unwired prototype and V6-02's existing continuation. Include positive mock input, a cross-plan result carrying the same task number, and an external agent's apparent success with no native gate binding.

### Tests

Use the real fixtures and scratch mutations from Phase 1. Assert same IDs across checkbox-only updates but stale old bindings; unmet recorded dependencies and no synthetic next stage when all tasks are checked; deterministic profile/metadata order; positive mock capture and rejection of a substituted valid pass under identical invocation metadata, an agent-supplied digest, incomplete capture, same-HEAD source drift, or wrong worktree, plan, revision or run ID. Cover path escape, oversized input, unavailable installation and malformed gate; assert no CLI/process, write, network, provider, approval, or workflow-state calls. For the supported reuse lane, use existing offline tests, not a live external host.

### Error Handling and Logging

DEBUG fixture ID and projected counts; WARN fixed refusal category. Do not log checkout identity, raw paths, gate text, request text or capability values. Keep fake consumer outputs separate from a native gate run and from native Lean Weave outcomes.

### Acceptance and Verification

- `timeout 90s env PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -o addopts='' -q -p no:cacheprovider --basetemp "$AUDIT_DIR/pytest-02" "$AUDIT_DIR/test_external_consumer.py" tests/integration/test_control.py tests/test_dependency_policy.py`. Fixtures pass, the fake consumer's effects counters are zero, and existing review/control behavior is unchanged.
- Absence of a real consumer or producer binding is admissible audit evidence. A passing synthetic handoff is insufficient for a GO. Any unexpected effect or foreign/stale acceptance blocks the candidate regardless of convenience.

## Phase Risks and Mitigations

- A normalized task appears dispatchable: expose progress/dependency facts, never intent, authorization or transition instructions.
- A valid fence looks authoritative: distinguish wire validity, actual host provenance, and Lean Weave's independently required checks.

## Rollback and Estimated Overhead

Discard only this phase's scratch driver and observations; no state or package rollback. Estimated one engineer session (45–90 minutes), checks under 90 seconds, zero model tokens and sends, $0 provider spend. Update only the index progress checkbox after verification.
