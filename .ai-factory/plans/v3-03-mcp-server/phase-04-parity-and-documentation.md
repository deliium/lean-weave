# Phase 04: Offline parity and documentation

Plan: [index.md](index.md)  
Tasks: 6  
Depends on: Phase 3 / Tasks 4–5

## Objective

Prove the installed surface adds no workflow costs or authority and document exactly what survives a local disconnect or process loss.

## Current-Code Evidence

| Path | Evidence |
|---|---|
| `tests/integration/test_cli_parity.py`, `src/lean_weave/benchmark/offline.py` | `prepare_case`, `ScriptedTransport`, and existing oracle; `install_gateway_transport` patches only its current process. The existing `_assert_required_context` searches across requests, so it cannot prove first-send, path-attributed coverage. |
| `src/lean_weave/benchmark/fixtures/manifests/multi_file_feature.json`, `src/lean_weave/metrics/analytics.py` | Installed representative fixture and settled attempt accounting; checkpoint observations alone are not complete token evidence. |
| `src/lean_weave/context/render.py::_render_excerpts`, `context/packing_tokens.py::render_source`, `src/lean_weave/metrics/models.py` | Actual V1/V2 provenance headers and attempt stage/task attribution supply the test anchors. |
| `docs/integration-api.md`, `docs/v2-release-evidence.md`, accepted ADR-005 §Governance changes | Existing scope, defaults, release proof criteria and required documentation consistency edits. |

## Files to Change

| Path | Action | Responsibility |
|---|---|---|
| `tests/adapters/mcp/test_parity.py` | Create | Paired complete workflow, repair and interrupted-run acceptance over installed fixture data. |
| `docs/mcp.md` | Create | Local install, launch, supported protocol, bounded tools, human approval, teardown/recovery and rollback. |
| `README.md`, `docs/cli.md`, `docs/integration-api.md`, `docs/architecture.md` | Update via documentation checkpoint | Link the operator guide and delimit the MVP/core prohibition from ADR-005's optional adapter. Add ADR-005 to architecture's ADR table. |
| `.ai-factory/ARCHITECTURE.md`, `.ai-factory/DESCRIPTION.md` | Update via documentation checkpoint | Add the edge and runtime boundary, scope the MVP wording, and add ADR-005 to the ADR table. No accepted ADR, rules, deferred plan, or roadmap edits. |

## Task 6: Prove parity and document the installed adapter

### Implementation Steps and Contracts

1. Reuse the installed `multi_file_feature` fixture, success/repair scripts, `prepare_case`, `ContentShadow`, `ScriptedTransport`, existing verification oracles and V3-02 parity accounting. Compare separate checkout pairs driven by direct strict `FeatureService` review versus actual MCP start and terminal approval using the same plan and execution scripts. Run default V1 (omit mode and assert the effective default), opt-in V2, and opt-in V2 with dependency coverage; also run a pair on `verify_then_repair` with its own marker-file oracle and a paired interrupted case.
2. In `test_parity.py`, run a test-only child wrapper via the selected test interpreter. Install the fixture's `install_gateway_transport` **inside** each child before invoking `lean_weave.cli.main`: serve child uses the plan-only step; approval child uses the remaining steps regenerated from the original fixture shadow. Invoke the actual protocol and terminal commands through their usual entry functions; the independent installed-wheel smoke still runs the real executable without an injection harness. Never have production code read a test flag or pass a patch through a parent-only monkeypatch. Under a normal child exit, export only ordered send counts and per-send coverage booleans over a dedicated inherited evidence pipe (not stdio, terminal, or log); drain it in the parent and reject missing or incomplete evidence for completed pairs. Keep prompts, source and scripts in child memory; a deliberately killed child need not export a complete report.
3. Check coverage in each child using V1 excerpt boundaries or V2 source-fragment headers and the actual pre-edit definition within the block attributed to `src/config.py` (`VERSION`) or `src/app.py` (`banner`). In the parent, correlate per-send booleans by ordinal with the matching segment of settled journal attempts and select the first `implement` send per attributed task. Assert an exact one-to-one match for completed fixture segments (configured provider retries disabled), and require 2/2 first-send path-and-source coverage for each `multi_file_feature` arm. Cover wrong-path, metadata-only and later-send matches as failing controls; do not apply the two-file count to the separate repair fixture. Compare changed paths/content and passing deterministic oracles, verifying source checkout HEAD/content is unchanged.
4. Compare stage order, sends, prompt/completion/reported total tokens, reasoning when supplied, booked charge and input estimates via the journal and `aggregate_usage`; require exact equality within each effective mode. Require full presence for values supplied by the script and equal absence for fields the fixture omits, such as reasoning counts in the stock success script. Do not fill an absent counter with zero. Require settled attempts and present estimates for complete runs; retain unfinished attempts as partial evidence in interrupted cases. Public result accounting must match the checkpoint projection separately. Assert zero extra sends on discovery, inspection, refusal, replay and cancellation, and zero provider imports/calls in the adapter itself.
5. Repeat the Phase 1 two-environment wheel build/smoke after the complete implementation. Outside the source tree, exercise both aliases, SDK-free CLI/help/imports and the actionable missing-extra failure, then launch the installed extra entrypoint and perform real SDK discovery/list/status. The separate core test lane deliberately excludes only the two SDK-dependent files and `tests/spikes/`; the focused extra and full repository lanes must run those SDK-dependent files. No skip on account of a missing SDK in either extra-enabled lane.
6. Run the required `/aif-docs` checkpoint. Give concrete `[mcp]` install and launch examples, grant matrix, review-mode keyed replay, service/transport version distinction, bounded pipe/request execution and no aggregate service deadline, output/error contracts, path-only diff, and human terminal trust boundary. Explain that `approval_status` describes a snapshot and does not establish present eligibility. Cover missing config, unsupported workspace checks without isolation, ambiguous timeout, abrupt process loss, explicit cooperative cancellation and how to inspect checkpoints safely. Document that **V3 stdio has no durable execution if the host dies**; existing feature checkpoints can still be inspected, and persistent queued jobs belong to V4. Roll back by stopping launch and omitting the extra, while retaining v3-02 mixed routing readers and existing state. Document only the modern revision actually supported by acceptance; don't claim live token savings or release certification.

### Requirement Evidence and Error Handling

Original Request Verification, exclusions and required work 6; ADR-005 §§3, 5, 8, 9 and Rollback; v3-02 Phase 4; `docs/v2-release-evidence.md`. Distinguish service refusal from feature outcome, and unknown response from durable cancellation. Log or summarize only fixed verdicts, safe coverage counts, outcome codes and aggregate token values. A missing estimate, scope drift or context mismatch is a regression, not evidence of savings.

### Tests, Verification and Acceptance

```sh
lanes=$(mktemp -d /tmp/opencode/lean-weave-v303-parity.XXXXXX)
unshare --user --map-root-user --net -- \
  env -u DEEPSEEK_API_KEY UV_PROJECT_ENVIRONMENT="$lanes/core" \
  uv run --offline --locked --exact --python 3.12 pytest -ra -o addopts='' \
  --ignore=tests/spikes \
  --ignore=tests/adapters/mcp/test_stdio.py \
  --ignore=tests/adapters/mcp/test_parity.py
unshare --user --map-root-user --net -- \
  env -u DEEPSEEK_API_KEY UV_PROJECT_ENVIRONMENT="$lanes/mcp" \
  uv run --offline --locked --exact --python 3.12 --extra mcp pytest -ra -o addopts='' \
  tests/adapters/mcp tests/integration tests/test_dependency_policy.py
unshare --user --map-root-user --net -- \
  env -u DEEPSEEK_API_KEY UV_PROJECT_ENVIRONMENT="$lanes/repo" \
  uv run --offline --locked --exact --python 3.12 --extra mcp --group spikes \
  pytest -ra -o addopts=''
uv lock --check
git diff --check
```

Zero failures across the three isolated source lanes (no skips in the targeted extra lane); both wheel smoke runs work as specified. If cached wheels are missing, obtain them before rerunning the exact offline checks; use the Phase 3 no-network fallback if user namespaces are unavailable. All complete paired arms have identical sends, complete supplied-field token evidence, expected first-send coverage and passing oracles. Interrupted fixtures have no false terminal/cancel claim. No change in V1/V2 defaults, release/holdout gates, accepted governance, planner/orchestrator, state or worktree formats. Docs describe actual launch and recoverable limits and link ADR-005. No live API keys, live runs, release claim, or holdout data are required for this acceptance.

## Phase Risks and Rollback

Mocked replies alone cannot establish installed protocol framing or context parity; require both real SDK subprocess tests and real fixture oracles. Do not patch missing evidence by relaxing gates. Roll back documentation/entrypoints with the adapter and omit its extra. Keep normal workflow state readable; stop launching before removing the optional component.

## Phase Completion Checklist

Both installed matrices and paired offline checks pass, documentation matches observed behavior, and [index.md](index.md) is updated after verification.
