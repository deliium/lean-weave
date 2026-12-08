# Phase 1: Offline regression repair

Plan: [index.md](index.md)  
Tasks: 1–2  
Depends on: `v2-09-retrieval-generalization` development-only regression discipline and `v2-10-release-evidence` Phase 3.

## Objective

Make the existing offline tests reliable and make release ledger validation reflect actual pytest outcomes. Preserve shipped context behavior and exercise the exact symbol, both real search backends, and malformed-rg fallback.

## Current-Code Evidence

| Path | Symbols / observation at `8f88329` |
|---|---|
| `tests/context/test_end_to_end.py`, `src/lean_weave/app.py` | The exact-symbol builder test finds `lean_weave.app.create_llm_provider`. Independently reproduced the CLI `StopIteration` both with synthetic inventory growth (11,474 of 12,000 tokens before the target attempt) and directly in the planning checkout (11,993 tokens used with one excerpt for a different symbol). No missing product symbol. |
| `src/lean_weave/cli/commands/context.py`, `src/lean_weave/context/builder.py` | CLI `--path` is selection input, not inventory `scope_paths`. `ContextBuilder` budget admission considers map before excerpts. It is a fixture scoping problem under repository growth. |
| `tests/context/test_retrieval_search.py`, `tests/context/test_search.py` | Both `test_snapshot_backends_agree_on_masks` and `test_python_and_rg_are_equivalent` self-skip with installed `rg`: `_force_python` patches the one shared `shutil` module `_force_rg` probes. The snapshot module alone reproduces 9 pass/1 skip with rg and 8 pass/2 skips without it: `test_malformed_rg_discards_partial_before_python` unnecessarily requires the binary while stubbing execution. Simulated scoped patch/stub in the snapshot module: 10 pass with rg; 9 pass/1 genuine parity skip without it. |
| `tests/release_pytest_ledger.py`, `benchmarks/release_evidence.py` | `_ledger_covers_required` fails an actual phased `setup/call/teardown` all-pass shape as `offline_failed`; it reads only flat `outcome`/`status`. |
| `tests/benchmarks/test_retrieval.py` | `test_cases_are_well_formed` uses the development catalog for evaluation but directly reads archived catalog bytes just to assert a historical split. Assert archive presence without opening archived labels, consistent with the v2-10 plan. |
| `tests/context_cache/test_store.py`, `src/lean_weave/context_cache/{store,service}.py` | Full local baseline also failed `test_concurrent_processes_do_not_lose_writes`, reproduced in isolation. An instrumented run observed `SqliteCacheStore.inspect()` return `unavailable` with a transient rollback journal present. `_write_rows_once` returns `False` for that result before `_write_rows` can use its existing bounded retry path. |

## Files to Change

| Path | Action |
|---|---|
| `tests/context/test_end_to_end.py` | Fix the generated integration configuration’s inventory scope; keep all exact source assertions. |
| `tests/context/test_retrieval_search.py`, `tests/context/test_search.py` | Scope backend lookup stubs in both parity tests and remove the snapshot malformed-output test’s unnecessary real-rg dependency. |
| `tests/benchmarks/test_retrieval.py` | Retain development catalog checks and historical existence check; remove historical catalog byte read and unused imports. |
| `src/lean_weave/context_cache/service.py`, `tests/context_cache/test_store.py` | Route transient publish inspection failures into the existing bounded write retry; retain the multiprocess assertion and exercise the unavailable→ready transition. |
| `tests/release_pytest_ledger.py`, `benchmarks/release_evidence.py`, `tests/test_release_evidence.py` | Validate plugin-native ledger and exact collection/results; tighten the existing Linux namespace check in `verify_network_namespace`. |

## Task 1: Fix offline context and search test isolation

### Intent
Correct the test inputs causing unreliable selection and false skips while preserving what the tests assert.

### Implementation Steps
1. In `test_real_project_through_cli_with_generated_config`, keep a generated `AppConfig` and set only its context exclusions to ordered `["*", "!src/", "src/*", "!src/lean_weave/", "src/lean_weave/*", "!src/lean_weave/app.py"]`. This makes only the real `app.py` admissible. Use default stage budget (verified successful); remove the growth-dependent 12,000-token override and stale comment. Keep `context build`, real repository, level, requested path and qualified symbol, line/slice and digest checks. Improve the assertion diagnostic to show omissions if the expected excerpt is absent.
2. In `test_snapshot_backends_agree_on_masks` and `test_python_and_rg_are_equivalent` run Python fallback in its own `monkeypatch.context()`, then resolve the real `rg` path and use a separate scope for its lookup patch. `_force_rg` probes via a normal module-scope `shutil` import. In `test_malformed_rg_discards_partial_before_python`, give the already-mocked subprocess a stub executable path with an `rg`-specific lookup result; do not invoke or require the binary for this test. Do not alter production `search.py`.
3. Remove historical JSON loading from `test_cases_are_well_formed`; retain archive existence and every development invariant. An offline integrity test may check `Path.is_file()` for the archival artifact; no scoring, copying, or reading old labels. A guarded regression should fail if the development catalog loader tries to open the archive.
4. In `SqliteContextCache._write_rows_once`, turn `CacheHealth.UNAVAILABLE` during publish's shared-lease inspection into `CodeIndexError("storage_unavailable")`, which `_write_rows` already retries after the lease unwinds. A still-unavailable store returns `False` after the existing bounded retry and emits the current bypass diagnostic. Keep other health classifications and read-only inspection unchanged; never erase or accept a live or stale journal and do not change SQLite timeout, schema, retrieval or budgets. Retain the existing 20-publication multiprocess test and add a deterministic test with an injected `UNAVAILABLE` observation followed by a normal successful write. Check that a persistent unavailable result remains a bypass.

### Required Interfaces and Contracts
Use current CLI, ContextConfig, cache publication result and pytest interfaces. Cache publish reuses its existing failure and retry contract; no change to CLI path semantics, product context limits, V1/V2 selection algorithms, or retrieval tests' source goldens.

### Requirement Evidence
Request A.1–5/A.8 and v2-09 evaluation discipline; preserve the actual real-source path test. With rg present all nodes pass; genuine binary-dependent skips on an rg-free local environment cannot pass release-required coverage.

### Error Handling and Logging
Use assertion diagnostics (selected paths, omission codes, backend); reuse existing DEBUG cache bypass logging. No file/label contents in diagnostics.

### Tests
Exact nodes and modules below; also run an offline no-rg PATH variant with pinned Python and no rg binary on PATH, testing genuine parity skip versus mocked failure-path pass. Retain a run with system rg present for release.

### Acceptance Criteria
The CLI finds and verifies the exact real symbol under the shipped token budget; both reported search cases execute with rg present. The mocked malformed path runs without rg. Both processes publish all their entries under ordinary contention and all 20 entries can be read back.

### Verification
Run targeted nodes using the approved scratch location below and `tests/context/test_end_to_end.py tests/context/test_retrieval_search.py tests/context/test_search.py tests/benchmarks/test_retrieval.py tests/context_cache/test_store.py` — zero failures; the two named parity nodes do not skip when rg is installed.

## Task 2: Enforce full offline outcomes and required coverage

### Intent
Allow genuinely passing run ledgers and reject omissions, failed phases or skipped required nodes. Preserve source vs installed proof separation.

### Implementation Steps
1. Adapt existing ledger plugin/reader to use `lw-pytest-ledger-v1` collection, collection errors, `exitstatus` and exact per-node `setup`, `call`, `teardown`. Keep those fields; add explicit per-phase expected-failure metadata from pytest `wasxfail` so xpass/xfail cannot masquerade as passed. Clear run-local dictionaries on session start; detect duplicate reports/IDs and reject rather than overwrite. For required nodes require membership in both approved collection and executed ledger, exactly three passing normal phases, no duplicate/unknown node or status. Flag genuine preregistered optional skips explicitly; default is no optional skips. Check nonzero exit, collection errors, extra/missing selected outcomes and all unexpected skips or failed phases. Flat historical records may be inspected, not used in the release gate.
2. Preserve `--required-nodes-file` and `--ledger-path`; add `--collection-ledger` to `offline` and bind its bytes per Task 5. Check collect-only vs executed selected IDs with identical pytest options, plus enumerated required-node manifest from v2-10 Phase 3 Task 5 including the exact Phase A regression nodes. Do not derive approval from actual skips/failures or replace pinned approver inventory with post-run selection. Keep network isolation evidence and installed assertions separate.
3. Extend `verify_network_namespace` instead of treating a successful `true` exit as isolation proof. Use the pinned operator launcher for both the probe and actual workloads (pytest, installed benchmarks and capture). In each trusted child launch, check that the network namespace identity differs from the parent's, there are no external interfaces/routes, and the child cannot access a nonce-bearing loopback-only listener reachable in the parent. The listener uses synthetic data and no external destinations. Check filesystem ownership as seen by that child and require cache admission in the same runtime profile. Require private scratch and no provider credentials. Record launcher digest, namespace identity, invocation role, check outcomes and workload exit; bind each observation to its run and corresponding output hashes in Task 5. A standalone probe or launcher digest cannot vouch for a workload launched separately outside the isolation boundary.
4. Run the full offline suite after Phase 1 and after Phase 5. Use an empty private `$E` outside the checkout, a verified environment and pinned `rg` on `PATH`. Set both `TMPDIR` and pytest `--basetemp` under trusted ancestors. The approved namespace launcher `$L` accepts `-- command ...` and implements the checks above. On this host `unshare --user --map-root-user --net` maps host-root `/` and `/home` to UID 65534, producing `unsafe_cache`; `unshare --net` lacks permission. The operator supplies an ownership-compatible launcher. Run from candidate source; `$P` is the absolute test interpreter:

   ```sh
   env -u DEEPSEEK_API_KEY -u OPENAI_API_KEY TMPDIR="$E" PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1 \
     "$L" -- "$P" -B -m pytest -o addopts= \
     -m 'not network' -p no:cacheprovider -p tests.release_pytest_ledger \
     --basetemp "$E/pytest-collect" --collect-only --release-ledger-output "$E/collection-ledger.json"
   env -u DEEPSEEK_API_KEY -u OPENAI_API_KEY TMPDIR="$E" PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1 \
     "$L" -- "$P" -B -m pytest -o addopts= \
     -m 'not network' -p no:cacheprovider -p tests.release_pytest_ledger \
     --basetemp "$E/pytest-run" --release-ledger-output "$E/pytest-ledger.json" --junitxml="$E/offline.xml" -rs
   ```

### Required Interfaces and Contracts
Phase 2 consumes the strict collection/execution and workload-isolation checks and rehashes their records. A locally successful run is a source-regression result only. Required nodes must unambiguously pass. Namespace observations are specific to the run and workload role.

### Requirement Evidence
Request A.6–8 and v2-10 Phase 3 Task 5. Cover true phased pass, skip in setup or call, xfail/xpass, teardown failure, missing phase, collection error and missing required node.

### Error Handling and Logging
Keep `required_node_missing`, `offline_failed`, `schedule_incomplete`. DEBUG validated node phases, INFO aggregate counts, ERROR reason codes without raw collection traceback or secret-bearing inputs in public receipts.

### Tests
`tests/test_release_evidence.py`: pytest plugin-native records and a temporary pytest subprocess producing collection/pass/skip metadata; tamper collection and outcome shapes independently. Require the Phase A symbol, both parity and concurrent-publish nodes in the executed ledger. With synthetic probe telemetry, reject `true` as launcher, unchanged namespace, reachable parent listener, external route/interface, wrong launcher or role and incompatible cache ownership. Namespace-qualified execution is operator evidence; these developer tests must not demand elevated privileges.

### Acceptance Criteria
Zero failures across the full offline suite, zero skips of required tests, consistent collection and outcomes, and unchanged installed-product defaults and thresholds.

### Verification
`uv run --locked --offline --no-sync pytest -q tests/test_release_evidence.py -k 'offline or ledger'` — all selected tests pass; the two full-suite commands above exit 0 and ledger claims match.

## Phase Risks and Mitigations

- Narrow the test inventory only. Do not raise runtime budgets, modify ranking, or use a higher budget to mask the same failure.
- Missing pinned rg or namespace is an environment blocker for release evidence, never an excuse to weaken the required nodes.
- An operator-controlled isolated runner is a release prerequisite. If unavailable locally, run the same test selection with pytest's offline guard and the credentials removed, record developer results only, and leave the release isolation gate blocked.

## Phase Completion Checklist

- Tasks 1–2 focused and full offline verification recorded.
- Update progress only in `index.md`.
