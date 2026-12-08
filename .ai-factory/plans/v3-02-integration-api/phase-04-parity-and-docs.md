# Phase 4: CLI parity, evidence, and documentation

Plan: [index.md](index.md)  
Tasks: 7–8  
Depends on: Phase 3 / Tasks 5–6

## Objective

Prove that the Python API and CLI drive the same workflow, with no additional calls, context loss or cumulative token cost, then document the installed public contract.

## Current-Code Evidence

| Path | Symbols | Why it matters |
|---|---|---|
| `src/lean_weave/cli/commands/feature.py`, `src/lean_weave/cli/app.py` | feature commands, `_print_view`, `SafeGroup` | CLI and API share behavior via `FeatureSession`; CLI formatting and exit status are distinct contracts. |
| `src/lean_weave/benchmark/offline.py` | `prepare_case`, `ScriptedTransport`, `install_gateway_transport`, `bind_feature_session`, `journal_for` | Existing installed fixtures and test wiring support identical scenario setup for two clients. |
| `src/lean_weave/benchmark/runner.py`, `tests/benchmarks/test_workflow_context.py` | `run_offline_arm`, `test_multi_file_fixture_strictly_reduces_estimated_input` | Existing end-to-end journal and estimate evidence can be reused without changing the benchmark engine. |
| `src/lean_weave/metrics/{jsonl,analytics}.py` | `reporting_snapshot`, `aggregate_usage` | Settled attempt accounting and measurement coverage; checkpoint counters are a different projection. |
| `tests/cli/test_feature_context_e2e.py` | paired V1/V2 and review-resume scenarios | Run existing safety checks as regression tests. |
| `docs/{cli,worktree-workflow,v2-readiness,v2-release-evidence}.md` | Legacy contract and release protocol | New internal parity evidence does not change release status. |

## Files to Change

| Path | Action | Required change |
|---|---|---|
| `tests/integration/test_cli_parity.py` | create | Cross-client and matched offline parity on existing fixtures. |
| `docs/integration-api.md` | create | Public API, scope, limits, errors and examples. |
| `docs/{architecture,cli}.md` | modify | Link the shared session seam and Python API guide; preserve legacy CLI docs and entrance. |

## Task 7: Prove cross-client and complete-workflow parity

### Intent

Show that both entry points exercise one implementation while retaining their respective admission and output contracts.

### Implementation Steps

1. Keep `cli/commands/feature.py` on `FeatureSession` as the trusted local adapter. The API calls the same session and lower-level paths directly; do not round-trip through Typer, call subprocess `wl`, or reimplement a review/cancel/verification behavior in either adapter. Preserve `key=value`, existing exit codes, bare help, `--worktree` adoption, aliases and local inspect/cleanup. API-only keyed admission, strict review preconditions, and metadata allowlists are explicit differences, not expected differences in workflow semantics.
2. In `tests/integration/test_cli_parity.py`, prepare separate real fixture repos using the installed `src/lean_weave/benchmark/fixtures/manifests/multi_file_feature.json` through `prepare_case`. Use existing `ScriptedTransport`/gateway injection and oracles. Run matched CLI and service auto arms for default V1 (verify config default), explicit V2, and V2 with dependency coverage enabled through trusted config where supported. Separately run a review case in each direction: CLI starts → service challenge/approve, service starts → CLI `resume --approve`. Inspect the same resulting feature from both clients; match plan digest when authorized, statuses, final edits, verification, and cumulative accounting. Include one matched `verify_then_repair` run and cancellation/interruption cases; use the existing fixture scripts rather than another execution harness.
3. For each matched successful arm compare within the **same** effective context mode: zero delta in transport sends, journal stage sequence, settled complete-workflow prompt/completion/reasoning counters, workflow charge and summed input estimate. Use `journal_for(...).reporting_snapshot(feature_id)` and `aggregate_usage` for aggregates and coverage as `benchmark/runner.py::run_offline_arm` does. Use recorded per-attempt estimates, with no filling missing values from the public DTO, and require complete coverage for the fields the scripted fixture supplies. Unresolved attempts or missing required measures fail the complete-fixture assertion; interrupted tests instead assert correct partial outcomes and no added charges. Separately compare the public observed counters to the checkpoint snapshot, never to assumed-complete journal values.
4. For required context, use the multi-file fixture's two declared edit targets and `ContentShadow` pre-edit text (`VERSION` definition and `banner` definition). For the first implementation send per task inspect `ScriptedTransport.requests` and match required text in the source excerpt/block attributed to that path using the V1 `context/render.py::_render_excerpts` and V2 `packing_tokens.render_source` formats. Match actual source text, not a path mention in task metadata or a map row; compare matched coverage fractions within each mode. Use the existing journal for stage labels and order; persisted `ContextObservation` intentionally has counts rather than source paths. Require all declared targets and no regression in delivered context; run existing dependency-coverage development tests for proof-specific scenarios. Preserve explicit V2 fallback/refusal behavior with existing v2-06 regression tests. Keep captured payloads in memory; assertions/logs report only counts, stages and verdicts.
5. Verify default V1, strict V2, explicit fallback and opt-in dependency checks continue through the same `create_orchestrator` and context lifecycle. Review/resume cannot repeat planning, terminal inspection adds zero sends, and run histories have no extra telemetry store or charges. Compare source checkout HEAD/index/content before and after and run all fixture oracles against the managed worktree.

### Required Interfaces and Contracts

- Same workflow effect, status, review/cancel semantics and budget accounting under the same authorized operating conditions. The CLI remains the shell adapter; the installed Python contract is the future transport adapter seam. No equality required between CLI text and public JSON fields.
- Acceptance data is `offline_scripted`; local input estimates are separate from scripted reported usage. Any V1/V2 release comparison remains owned by existing evidence protocol.

### Requirement Evidence

Original Request items 5–6 and Verification; v1-08 offline fixture validation; v2-06 Phase 4, v2-07 token telemetry, v2-09 dependency coverage development gates; `docs/v2-release-evidence.md`.

### Error Handling and Logging

Assert safe code equivalence after normalization. Tests may fail with operation/stage, counts and fixture IDs; do not emit sources, raw prompts, tokens or unredacted exception text.

### Tests

New parity module as above, existing CLI feature/help/stats, workflow, worktree, benchmark and dependency-coverage suites. Test no adapter SDK import in core and no new runtime dependency.

### Acceptance Criteria

Every matched successful arm passes oracles and adapter parity. Required-context coverage is 100% on the declared multi-file implementation targets in matched fixture arms, with equal complete-workflow counts, scripted totals and local estimates per same-mode pair from the settled journal. Interrupted results preserve the distinction between observed checkpoint counters and incomplete ledger evidence. Zero additional sends on review replay, status, result, diff, and cancel. Source checkout unchanged. Complete offline regression suite passes.

### Verification

```sh
UV_OFFLINE=1 uv run --locked pytest tests/integration tests/cli tests/workflow \
  tests/worktree tests/benchmarks tests/retrieval_dependencies
UV_OFFLINE=1 uv run --locked pytest -ra
```

Both commands pass with zero failures or unexpected skips. Existing baseline count at planning is 1,251; new coverage may increase it.

## Task 8: Document the installed API contract

### Intent

Let an authorized local Python caller integrate without relying on CLI output, private types, or unsupported timing guarantees.

### Implementation Steps

1. At the mandatory `/aif-docs` checkpoint, create `docs/integration-api.md` with a short example: grant checkout scope, discover capabilities, generate a fresh host-scoped start key, start in review mode, display the challenge's descriptions and effective testing choice to a human, submit the decision explicitly, inspect bounded result/diff, and perform safe retry/status after an ambiguous response. Use placeholders for paths and tokens. Document version/limits, operation permission and stable error tables, synchronous semantics, approved config/backend ownership, read-only scope, V1/V2 options and idempotency retention/downgrade. Explain pre-checkpoint cancellation intent versus terminal cancellation, and checkpoint-observed usage versus the existing journal-backed `wl stats` view. Document no patch bodies and how to use the existing trusted CLI for local adoption, detailed inspection and cleanup. Link from `docs/architecture.md` and `docs/cli.md`.
2. Verify a fresh non-editable wheel on Linux outside the checkout. Stage lock-pinned wheels in the offline cache before this check; cache misses are environment failures, not evidence of API failure. Check lock freshness, build the wheel, create a separate environment from locked production dependencies, install the local package wheel without deps, and smoke-test installed import, version, and both console aliases:

   ```sh
   out=$(mktemp -d /tmp/opencode/lean-weave-v3-02-wheel.XXXXXX)
   uv lock --check --offline
   uv build --offline --wheel --out-dir "$out"
   UV_PROJECT_ENVIRONMENT="$out/venv" uv sync --offline --locked --no-dev \
     --no-install-project --python 3.12
   uv pip install --offline --no-deps --python "$out/venv/bin/python" "$out"/*.whl
   (cd "$out" && "$out/venv/bin/wl" --help && "$out/venv/bin/lean-weave" --help && \
     "$out/venv/bin/python" -c 'import sys; from pathlib import Path; import lean_weave.integration as api; assert api.API_VERSION == 1; assert Path(api.__file__).is_relative_to(sys.prefix)')
   ```

3. Keep docs and package smoke gates independent of release certification. Preserve source release/holdout rules and existing links; report parity as internal only.

### Required Interfaces and Contracts

Examples use the exact Phase 1–3 API names, versions and scopes. V4 durable job IDs, server auth, transports and automatic retries are not exposed. MCP needs a separate explicit ADR/RULES decision before any v3-03 implementation.

### Requirement Evidence

Original Request governance, roles, and out-of-scope list; ADR-001/002/004 and `.ai-factory/RULES.md`; installed CLI contract in `docs/cli.md`.

### Error Handling and Logging

Docs show stable error code examples with fixed messages and no secret-bearing values. No runtime logging changes in this task.

### Tests

Execute matching examples in the parity test scenarios, verify Markdown links, and run the installed import/aliases smoke above with networking disabled.

### Acceptance Criteria

The guide is linked and matches the installed interface; examples show explicit approval and same-key recovery and cannot imply independent release certification. Both aliases and package import succeed outside the checkout using the non-editable wheel.

### Verification

Run the smoke commands above, `git diff --check` for implementation changes, and the Phase 4 test commands. An absent dependency artifact must be staged before calling installed acceptance complete.

## Phase Risks and Mitigations

- Scripted input savings can be mistaken for live evidence: label both measures and compare same-mode adapter overhead only.
- CLI compatibility can drift by moving client policy into workflow: retain the session entry points and assert legacy output/error codes.
- Rollback: withdraw the new integration guide/entry points without changing legacy CLI behavior or existing workflow data; retain the keyed route reader wherever keyed records were published.

## Phase Completion Checklist

- Tasks 7–8 satisfy the parity, safety, docs, and installed-wheel criteria.
- Update only the corresponding checkboxes in [index.md](index.md).
