# Phase 4: Candidate regression and V3 readiness

Plan: [index.md](index.md)  
Tasks: 4  
Depends on: recorded dispositions for Tasks 1–3, including failed or blocked tasks. Passing them is a condition of `READY`, not a condition of publication.

## Objective

Publish a reproducible, evidence-linked V3 compatibility assessment for the selected candidate, including failures and limitations. Keep the V2 release verdict separate.

## Current-Code Evidence

| Path | Symbols / sections | Why it matters |
|---|---|---|
| `pyproject.toml`, `uv.lock`, `tests/test_dependency_policy.py`, `tests/test_cli_mcp.py` | Core vs `[mcp]`, two console aliases, SDK-free and lazy import checks | Re-run packaging and regression checks on this candidate. |
| `.ai-factory/plans/v3-03-mcp-server/phase-01-prerequisites-and-packaging.md` | Clean non-editable wheel lanes | Reuse the existing packaging procedure. |
| `docs/integration-api.md`, `docs/mcp.md`, `docs/opencode.md`, `docs/air-in-pycharm.md` | Contract, recovery and host guides | Link to authoritative operating instructions instead of duplicating policy. |
| `docs/v2-readiness.md`, `docs/v2-release-evidence.md` | Historical V2 disposition, independent release runbook | Candidate V3 evidence does not alter either. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `docs/v3-readiness.md` | Create | Outcome, compatibility matrix, command log, pinned evidence references, measurements and limitations. |
| `README.md` | Modify | Add one Documentation table link to the V3 assessment. |
| `$EVIDENCE/commands.log`, `$EVIDENCE/SHA256SUMS` | Finalize externally | Sanitize summaries and hash public evidence outputs; scratch packages/raw data are excluded. |

## Task 4: Publish the candidate readiness assessment

### Intent

Leave an operator with a reviewable verdict and the information needed to reproduce it without another test harness or release process.

### Implementation Steps

1. Separate draft validation from candidate acceptance. After executable test edits, identify one clean candidate commit/tree and start a fresh evidence directory. Re-run the executable lanes of Phases 1–3 or reuse receipts demonstrably tied to that same clean candidate and lock. If an upstream blocker prevents a lane or there is no eligible candidate, record exactly which checks are unevaluated and why; do not substitute a historical or dirty run. Continue to the report even if a validation task remains unchecked. After a docs-only change, link the tested commit/tree and record the changed documentation paths.
2. Run full offline pytest with the MCP and test-only spikes dependencies, and a separate SDK-free lane with a fresh environment. Run non-editable core/extra smoke using the v3-03 procedure below. On the locked wheels, use both aliases, verify core dependency absence and no SDK eager import on normal modules/help with the extra installed; run installed extra discovery plus a read-only `status` for a missing valid ID against a freshly prepared fixture.
3. Run the configured `/aif-docs` checkpoint for the two specified documentation paths. In `docs/v3-readiness.md`, include: headline disposition and scope, candidate/command provenance, compatibility matrix, cost/coverage, limits, and repeatable command log. Matrix rows: SDK-free CLI, CLI/MCP shared review, installed MCP and error/cancel/replay controls, OpenCode host (interactive separate), Air settings example via SDK, real Air, and independently the unmeasured production-provider path. Columns: scope/versions, observed statuses and effects, approvals/isolation, retries/accounting, evidence ID with anchor or retrievable URI, and status. Cross-reference existing operator docs and V2 release runbook.
4. Include fixture and mode details, matched oracle results, exact source numerators/denominators, and send/usage evidence including failures. Include directional MCP tool vs setup wire bytes, payload baseline and round-trip scope. Document SDK-free CLI differences, MCP bounds/no arbitrary tools, unsupported workspace-code checks without an isolation backend, timeout vs cancel, no durability after host death, and any UI/rendering/protocol limitations. Do not infer provider success or spend from mock HTTP/host events.
5. Apply verdict rules in order: `NOT READY` for any observed required incompatibility, safety or regression failure, failed check, or contradictory candidate binding; `UNKNOWN` if no such failure is established but a prerequisite, candidate binding, required lane or real-client observation is missing/unverified; `READY` only when all required CLI/MCP/OpenCode/PyCharm rows and packaging/workflow gates pass on the named candidate. External cost/live production-provider and formal V2 release are separate dispositions. For example, if Air is absent and all executed gates pass, report `UNKNOWN`; if Air is absent and the SDK gate failed, report `NOT READY`. Publish either outcome without checking validation tasks whose criteria did not pass. Do not edit the roadmap.

### Required Interfaces and Contracts

- The docs carry a self-contained redacted evidence excerpt and command log, even if external receipts are local-only. Use stable IDs such as `OFFLINE-PARITY`, `WIRE-USAGE`, `V2-WORKFLOW`, `OPENCODE`, `AIR`, `WHEEL-CORE`, `WHEEL-MCP`, `REGRESSION`. Bind each cited evidence file with SHA-256 and provide a retrievable URI when available, not a dangling absolute path into scratch.
- No V2 release/holdout protocol changes or release claim. V1 remains the default and supported fallback. The offline strategy comparison is a development gate; report historical V2 dispositions as dated, and mark current V2 release certification `NOT EVALUATED`.

### Requirement Evidence

All index rows; ADR-001–005, `RULES.md`, v3-03 packaging acceptance, v3-05 live evidence limitation, and `docs/v2-release-evidence.md`.

### Error Handling and Logging

Preserve nonzero exits and counts in the command log; explicit prerequisite lack is unverified, not a pass. Record tool versions, UTC timestamp, lane, fixed safe errors and hashes. Scan report and public receipts for fixture canaries and private IDs, paths, approval tokens, secrets and transcript fields before retaining or sharing.

### Tests

```bash
uv run --offline --locked --extra mcp --group spikes pytest -o addopts='' -q -ra -m 'not network'
uv run --offline --locked --isolated --group dev pytest -o addopts='' -q -ra \
  tests/test_cli_mcp.py::test_missing_extra_has_a_fixed_hint tests/test_dependency_policy.py
```

Repeat v3-03's exact non-editable core/extra build and lock-export install commands (phase 01, “Tests, Verification and Acceptance”), with fresh scratch below `$TMPDIR`. From the wheel scratch directory, with `PYTHONPATH` unset, run `wl --help` and `lean-weave --help` in each environment. In their Pythons verify `importlib.util.find_spec("mcp")` and `find_spec("mcp_types")` are absent in core; import `lean_weave`, `lean_weave.cli`, `lean_weave.integration` and `lean_weave.workflow` in both and check that neither SDK namespace nor `lean_weave.adapters.mcp` appears in `sys.modules`. For the extra smoke use the wheel's own `lean_weave.benchmark.offline.prepare_case("multi_file_feature", ...)`, SDK `Client`/`StdioServerParameters` and absolute extra `bin/wl mcp serve --workspace <fixture-origin>`. Require modern `2026-07-28`, the four read tools and fixed `not_found` on `status(feature_id="abc123")`, with no send or workflow creation. Do not run from the source checkout for the wheel exercises.

### Acceptance Criteria

- Required regression/packaging lanes pass with only documented skips (no required lane is silently skipped), or the report records exact failures and does not issue `READY`.
- Every matrix claim links to commands, counts and same-candidate evidence; the verdict follows the rules above. Docs and retained metrics contain no secret material and distinguish operation, transport, workflow, host and release evidence.

### Verification

Recompute `"$EVIDENCE/SHA256SUMS"` only over named public receipts; verify with `sha256sum -c` from the receipt directory. Validate all local Markdown links and the candidate-vs-docs delta; use `git diff --check` and review `git diff --name-only <candidate-base>` to ensure no release inputs, ADRs, defaults or deferred plan changed. Re-evaluate the verdict against the matrix before marking the task complete.

## Phase Risks and Mitigations

- Historical or mixed-revision evidence can produce a misleading verdict. Require candidate binding and separate historical context. Scope all claims to the tested host and configuration.
- Rollback: revert the report and README link or replace a superseded assessment with a dated successor; recover client support via the existing SDK opt-out and V1 fallback, with no data migration.

## Phase Completion Checklist

- Publish the scoped assessment and docs checkpoint, including blockers and cited evidence; update only the index checkbox.
