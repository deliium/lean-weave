# Phase 1: Freeze inputs and verify clean source and installed core

Plan: [index.md](index.md)  
Tasks: 1  
Depends on: V5-01 through V5-06 dispositions as applicable; no uncommitted input may be silently included. No task within this bundle precedes this phase.

## Objective

Bind the before/after comparison, full required source tests, installed-wheel tests and split case manifests to the same committed inputs.

## Current-Code Evidence

| Path | Symbols / sections | Why it matters |
|---|---|---|
| `pyproject.toml`, `uv.lock`, `src/lean_weave/__init__.py` | Locked environment and `lean_weave:main`; console scripts `wl`, `lean-weave` | Define the package and supported entry points. |
| `tests/conftest.py`, `tests/release_pytest_ledger.py` | `offline_network_guard`, `--release-ledger-output` | Test phase and node evidence; the fixture alone does not isolate subprocesses. |
| `docs/v3-readiness.md`, [V4-09 Phase 1](../v4-09-release-validation/phase-01-candidate-and-offline-suite.md), [V4-09 Phase 2](../v4-09-release-validation/phase-02-installed-and-v3-parity.md) | Existing offline and install/provenance recipes | Reuse the process; run this candidate and label it internal evidence. |
| `src/lean_weave/benchmark/offline.py`, `src/lean_weave/benchmark/fixtures/` | Packaged offline fixture, `installed_entry` | Prove an actual wheel run and preflight entry points to avoid implicit `uv run --locked` synchronization. |

## Files to Change

| Path | Action |
|---|---|
| `$E/manifest.json`, `$E/{before,after}/`, `$E/source/`, `$E/source-git/`, `$E/wheel/` | External provenance, snapshots and candidate build. |
| `$E/dev/cases.json`, `$E/holdout/{cases,oracle}.json`, `$E/{source-offline,source-core}.xml`, `$E/{source-offline,source-core}-ledger.json`, `$E/installed-core.json` | Separate fixture manifests and receipts. The holdout oracle is never part of the package, a prompt, or shared output. |
| `$E/installed_smoke.py`, `$E/installed-smoke/` | Scratch installed-knowledge smoke driver and pinned source copies. |
| `index.md` | Update only Task 1 progress after verification. No changes to product/tests/lock/governance or formal release files. |

## Execution Variables

Bind these once in the isolated shell, record the resolved values in the manifest, and reject any command whose value is unset or empty:

| Variable | Required binding |
|---|---|
| `$E` | `mktemp -d /tmp/opencode/lw-v507.XXXXXX`, mode `0700`; create `$E/source`, `$E/source-git`, `$E/wheel`, and the receipt directories before use. |
| `$SHA` | `git rev-parse HEAD`; must equal the frozen manifest commit. |
| `$PY` | Pre-provisioned source/test interpreter with dev, spikes and the pinned `mcp` extra; its import root resolves to `$E/source/src`. |
| `$PY_CORE` | Pre-provisioned source interpreter with dev only and no `mcp`. |
| `$PY_GIT` | Pre-provisioned interpreter bound to `$E/source-git`. |
| `$PY_BUILD` | Pre-provisioned interpreter with `uv_build>=0.13.6,<0.14.0`; required by `--no-build-isolation`. |
| `$WL` | Verified `bin/wl` console script matching `$PY`; `python -m lean_weave` is invalid because the package has no `__main__.py`. |
| `$CORE` | Verified installed environment `bin`; `$CORE/python` and `$CORE/wl` must resolve to the bound wheel. |

## Task 1: Freeze the candidate, test lanes and held-aside inputs

### Intent

Prevent provenance drift, checkout contamination and reuse of development data as holdout evidence.

### Implementation Steps

1. Create a private external root with `umask 077` and `E=$(mktemp -d /tmp/opencode/lw-v507.XXXXXX)`. Record commit/tree, lock, project and evaluator/procedure digests, interpreter/dependency/tool identifiers and applicable predecessor digests/dispositions. Include `procedure_sha256` over this bundle's `index.md` and every phase file (or commit the bundle at the execution SHA) so a local edit cannot change the procedure silently. Re-audit changed paths if execution HEAD differs from the index; the only known delta from the planning HEAD is the committed V5-06 bundle plus its 2026-12-11 patch. V5-04/05 audited NO-GOs are acceptable dependencies. V5-06 is committed at execution HEAD with status `Complete — audited ALREADY COVERED / runtime NO-GO`; hash its bundle, verify its external `binding.json`, `mutation.json` and `cost.json` against their referenced digests and audited source/tree, and record the accepted closure and evidence provenance in the manifest. If the final disposition, scope or receipt links cannot be verified, mark maintenance closure `BLOCKED` without editing the V5-06 bundle. Do not import its unequal-scope cost numbers into V5-07. Eligible independent lanes can run either way.
2. Capture before/after identity for the original checkout (read-only `GIT_OPTIONAL_LOCKS=0`, HEAD, index hash, status digest and tracked file manifest) and for the clean candidate/installed package. Use NUL-delimited Git path lists; record absence/symlink state without following links and emit only digests for original checkout status and data. Capture the fixture checkout's initial and final allowed paths and bytes per arm, separating prescribed mutation and worktree effects from unexpected writes. Material changes outside prescribed fixture scopes fail; if the user's checkout moves independently, qualify provenance and repeat from a fresh snapshot without touching their work.
3. With pipefail, use `git archive --format=tar "$SHA" | tar -xf - -C "$E/source"` into a fresh directory for the build and source tests. For the knowledge benchmarks that bind Git blobs/HEAD, prepare a scratch-local detached clone under `$E/source-git` at the same SHA and record it. Use that clone for source tests only if their execution needs `.git`, with a correspondingly bound prepared interpreter. Baseline/candidate comparison initially means *same SHA and toolchain* with explicit experiment off/on; no code delta is assumed. If an approved existing candidate revision is later selected, freeze both and repeat the source and installed lanes for both. Never use an editable original-checkout environment as a surrogate.
4. Freeze cases, expected checked facts/abstentions, required anchor/dependency intervals and digests, allowed edits, completion oracles and docs questions/rubric before measuring. Use existing packaged/dependency/knowledge cases and one pinned real-source path pair for development. An internal operator holds a separate private set (at least four and at most eight tasks, collectively covering repeatable fact lookup, dependency-sensitive completion, drift/abstention and docs lookup). Require disjoint stable IDs, task-text digests and source/fixture digest sets against development; adaptations of development cases are development. Record split hashes, tool/caps, ordering seed and scoring rules. Freeze the procedure and evaluator after development validation and before unsealing; only task/fixture inputs go to the runner, and only the scorer opens the oracle. No tuning/excluding after unsealing; keep all rows and use a new held-aside split for any tuned follow-up. If a genuine split or scorer is unavailable, mark the affected comparison `BLOCKED` rather than promoting shipped fixtures.
5. Preflight the V4-09 isolation recipe: private `HOME`, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME`, `TMPDIR` and Git configuration, unset credentials, live/OpenCode flags and `PYTHONPATH`, and enforce no egress for Python, Git and children. Set `PYTHONDONTWRITEBYTECODE=1` for source/fixture runs. Confirm pre-provisioned, lock-matched `$PY` (dev, test-only spikes and pinned MCP extra), `$PY_CORE` (dev, no MCP), `$PY_GIT` where needed, and `$PY_BUILD` with `uv_build>=0.13.6,<0.14.0` for the wheel. Confirm `$WL` is the matching `bin/wl` console script; no `python -m lean_weave` fallback exists because the package has no `__main__.py`. For each source lane assert `lean_weave.__file__` resolves to its frozen `src/lean_weave` tree from the actual test and child working directories. When a test uses `benchmark.offline.installed_entry`, assert it selects a one-element absolute script argv for each alias, inspect the resolved script/interpreter and verify its import root in a child, then smoke it with `--help`; reject `uv run --locked` or any path that imports the original checkout. The `.venv` alias alone proves neither script tenancy nor import origin. Block an unbound lane and run eligible lanes independently.
6. Use the existing offline wheel build with an already available matching backend. Require one wheel, SHA-256 and metadata. For installed tests use a pre-provisioned non-editable install whose bytes and `.dist-info/RECORD` reconcile to the wheel `RECORD`, and check interpreter/console script paths. Any package installation, even scratch or from cache, requires express approval; without an eligible install the installed lane is `BLOCKED`. From a neutral cwd, `"$CORE/python" -I` must import `lean_weave` from verified site-packages with no injected source path. Run both entry points and assert a packaged benchmark completes correctly. For the installed proof smoke create `$E/installed_smoke.py` and pin copies under `$E/installed-smoke/src/lean_weave/context/render.py` and `$E/installed-smoke/src/lean_weave/context/models.py`; use `Repository(Path("$E/installed-smoke"), strict_source=True)` with those two paths as sources and `render.py` as the sole entry. Run `extract_evidence`, require a verified declaration observation whose source span starts at the pinned `def render_system(constraints: Sequence[str]) -> str:` signature, and rerun with `read_filter=lambda _path: False`, requiring `KnowledgeError.code == "evidence_unknown"` with no returned batch. Test-produced files remain outside the clean package and source snapshot.

### Required Interfaces and Contracts

- Manifest binds each command to source SHA/tree, wheel SHA where available, dependency versions, procedure and split hashes, ordered lane IDs, time limits and before/after digests. Record process exit and test node counts; statuses distinguish `PASS`, `FAIL`, `BLOCKED`, `NOT APPLICABLE`. A missing install is not a passing wheel smoke. The current milestone rules require green eligible source plus installed evidence for internal readiness.
- Source and installed runs use existing default core behavior; no MCP SDK required in the installed core lane. Full source suite must cover adapter security where tests are required; actual IDE/client operations are optional and not invoked.

### Requirement Evidence

Original Request items 1 and 4; ADR-001/002/004/005; `docs/v3-readiness.md`, V4-09 phases 1–2. Verify same candidate, disjoint cohort binding and independent wheel identity for each lane.

### Error Handling and Logging

DEBUG: tool/version, input digest, lane, duration and node counts. INFO: exit and disposition. Log sanitized reason only for failed and blocked cases; never log environment dumps, user paths, private fixture/oracle text or proof bodies. No unexpected skips, xfails, stat-only wheel claims or empty test selections can pass.

### Tests

Using the isolated environment, from `$E/source`:

```sh
timeout 180s uv build --offline --no-python-downloads --no-build-isolation \
  --python "$PY_BUILD" --wheel --out-dir "$E/wheel"
timeout 1200s "$PY" -m pytest -p no:cacheprovider -o addopts='' -q -ra -m 'not network' \
  --basetemp="$E/source-tmp" --junitxml="$E/source-offline.xml" \
  -p tests.release_pytest_ledger --release-ledger-output "$E/source-offline-ledger.json"
timeout 120s "$PY_CORE" -m pytest -p no:cacheprovider -m 'not network' \
  --basetemp="$E/source-core-tmp" --junitxml="$E/source-core.xml" \
  -p tests.release_pytest_ledger --release-ledger-output "$E/source-core-ledger.json" \
  tests/test_cli_mcp.py::test_missing_extra_has_a_fixed_hint tests/test_dependency_policy.py
```

From a neutral scratch cwd, `$CORE` is the verified installed environment's `bin`:

```sh
timeout 30s "$CORE/wl" --help
timeout 30s "$CORE/lean-weave" --help
timeout 180s "$CORE/wl" benchmark run --suite workflow --variant v1 \
  --case multi_file_feature --repeats 1 --output "$E/installed-core.json"
```

Cap the installed `python -I` knowledge smoke at 30 seconds; require positive signature proof and negative denial. Require installed `multi_file_feature` to be correct, pass its oracle and verifier, and change only `src/app.py` and `src/config.py` in its workspace. Reconcile exact source nodes and exit statuses, applying V4-09's known optional live-host and missing-extra skip rules; other required skips block. Test that mismatched wheel/import origin or an overlapping split fails receipt admission.

### Acceptance Criteria

Reproducible candidate provenance, clean before/after evidence, genuine separated held-aside identities, green required source selectors and a real wheel smoke with expected authority. Record unmet prerequisites; no partial lane qualifies as green.

### Verification

Check all hashes and exits against the manifest, including `git rev-parse "$SHA^{tree}"`, wheel SHA, child executable/import evidence and source/installed import checks. Verify disjoint cohorts. Confirm the wheel contains the expected packaged benchmark fixtures/oracles for the installed smoke; prove no private V5 holdout fixture, oracle or receipt is included by checking wheel member inventory against frozen package inputs and held-aside artifact digests. Attest unchanged tracked source and no unexpected fixture effect.

## Phase Risks and Mitigations

- Source imports, cached dependencies, missing entry scripts or hidden sync can invalidate installed evidence. Reuse V4-09 isolation/preflight and bind imports by bytes.
- Rollback: stop the scratch process and stop using its candidate. Retain failed receipts; do not alter user configuration/environments or clean user worktrees.
- Estimated provider overhead: **0 live sends, 0 billed tokens, $0**. Record local build/test elapsed separately.

## Phase Completion Checklist

- Source, installed, fixture and prerequisite statuses are separately visible.
- Update Task 1 only when its acceptance criteria are met; capture any independently usable partial evidence for the disposition.
