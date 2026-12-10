# Phase 1: Bind the candidate and run the required offline suite

- Plan: [index.md](index.md)
- Tasks: 1
- Depends on: ordered V4-01–08 dispositions and the current V3 baseline recorded in the index. A candidate that differs from the audited HEAD needs the prerequisite and path inventory rechecked.

## Objective

Produce one clean Linux candidate wheel and a full source-suite receipt tied to the same source inputs; distinguish preparation gaps from product failures.

## Current-Code Evidence

| Path | Symbols / sections | Use |
|---|---|---|
| `pyproject.toml`, `uv.lock`, `.python-version` | Package `lean-weave` 0.1.0, `uv_build` backend, both entry points, optional `mcp==2.3.0`, pytest/dev and spikes groups | Candidate and offline dependency identities. |
| `tests/conftest.py` | `offline_network_guard` | Protects in-process test networking only; neither subprocesses nor collection are isolated by this fixture. |
| `tests/release_pytest_ledger.py` | `--release-ledger-output`, collection and test phase outcomes | Existing exact node ledger; reuse internally without claiming formal release evidence. |
| `tests/test_dependency_policy.py`, `tests/test_cli_mcp.py` | Core/optional import policy; `test_missing_extra_has_a_fixed_hint` | A no-extra run complements the extra-equipped suite. |
| `docs/v3-readiness.md` | Reproduction commands, `REGRESSION` and wheel rows | Known source suite and install procedure; old receipts are provenance, not current results. |
| `docs/v2-release-evidence.md`, `benchmarks/release_evidence.py` | Formal build, bind and decide procedure | External protocol remains separate and unmodified. |

## Files to Change

| Path | Action |
|---|---|
| Bundle `index.md` | Update Task 1 only after verification. |
| `$E/build.log`, `$E/source-offline.xml`, `$E/source-no-extra.xml`, `$E/source-offline-ledger.json`, `$E/source-no-extra-ledger.json`, `$E/candidate.txt`, `$E/wheel/lean_weave-*.whl` | Create in a private evidence directory outside the checkout. No product, test, lock or formal-tool changes. |

## Task 1: Bind the wheel and full offline suite

### Intent

Bind a clean build and independent source-suite receipts to the committed candidate without capturing working-tree edits.

### Implementation Steps

1. Freeze source SHA/tree and the SHA-256s of `uv.lock`, `pyproject.toml` and each predecessor disposition used. Record V4-08's committed plan and phase digests, closure status, commit containing the disposition and earlier audited source SHA. A missing, contradictory or unreviewed disposition blocks final sequential closure. Retain read-only snapshots of original checkout status, HEAD, index and tracked-file hashes for the final before/after check; use `GIT_OPTIONAL_LOCKS=0` for the original Git status checks.
2. Use a fresh owner-only scratch root under `/tmp/opencode` (`umask 077`; `E=$(mktemp -d /tmp/opencode/lw-v409.XXXXXX)`). Create `$E/source` and extract only the chosen commit (`git archive --format=tar "$SHA" | tar -xf - -C "$E/source"` with shell pipefail). Confirm its lock and project digests against the selected Git blobs. If a test genuinely requires VCS metadata for the source checkout, use a disposable local clone detached at the same SHA under `$E` for the source suite only and record that deviation. Never substitute the original dirty checkout.
3. Set private `HOME`, `XDG_CONFIG_HOME`, `XDG_CACHE_HOME`, `TMPDIR` and Git config isolation for the run; unset provider keys, `LW_OPENCODE_SMOKE`, `LW_OPENCODE_INTERACTIVE` and `PYTHONPATH`. Use an OS-level no-egress environment covering build, Python, Git and children, with only required tool/cache inputs exposed read-only and scratch writable. Verify that isolation works before proceeding; if unavailable, record `BLOCKED`. Record interpreter, pytest, `uv`, Git, `rg`, OpenSSL and lock-matched dependency versions.
4. Attempt the clean wheel build before attaching any test environment to the source directory. Confirm the prepared interpreter `$PY_BUILD` has an `uv_build` version matching the project's backend constraint. From the clean source run `timeout 180 uv build --offline --no-python-downloads --no-build-isolation --python "$PY_BUILD" --wheel --out-dir "$E/wheel"` within the no-egress boundary. If the build needs any installation, including from cache, that lane is `BLOCKED` pending express approval. Require one resulting wheel and record SHA-256, metadata name/version and actual backend identity; do not call it a formal double-build.
5. Independently preflight candidate-bound source test environments (`PY_EXTRA` with dev, MCP and test-only spikes; `PY_CORE` with dev and no MCP SDK). Both must import from `$E/source/src` even in subprocesses launched from neutral scratch without inherited `PYTHONPATH`. Expose the prepared extra environment at `$E/source/.venv` (a scratch-local alias is sufficient). `benchmark/offline.py::installed_entry` falls back to a syncing `uv run --locked` when the desired console script is missing; verify both actual entry points resolve to the candidate before running any dependent pytest lane, and never invoke that fallback. If the required source bindings are unavailable, block the affected source lane pending explicit provisioning approval; do not substitute an original-checkout editable environment or wait for Task 2 to install the wheel. Run eligible source checks even when the wheel build is blocked. Capture exits, exact selected and executed node IDs, outcome counts and sanitized diagnostics.

### Required Interfaces and Contracts

- Inputs: immutable source SHA/tree, digested lock/project metadata, prepared offline tools, and predecessor receipts. Output: a single wheel and candidate-bound command/exit/identity receipts. Hash the exact wheel consumed by Phase 2, with no editable install or source substitution.
- Set explicit timeout and freshness for every lane. A missing required tool, unexpected skip, timeout or partial report cannot yield a green gate. Report the absence of evidence separately from a failed product assertion.

### Requirement Evidence

- Original Request items 1 and 4, ADR-001/002/004/005, and the source/installed lane split in `docs/v3-readiness.md`. V2 formal scripts may be exercised by their existing offline tests; no formal production release command or signed custody claim belongs to this stage.

### Error Handling and Logging

Log UTC time, candidate and artifact digests, tool versions, command label, duration and test counts at DEBUG/INFO; record setup failures or skips with reasons at WARN and observed required assertion failures at ERROR. Do not capture environment dumps, credentials, approval material, model payloads, user paths or raw terminal streams in a published report.

### Tests

From the frozen source and within the isolated environment (fresh, previously nonexistent pytest base directories):

```sh
timeout 1200 "$PY_EXTRA" -m pytest -p no:cacheprovider -o addopts='' -q -ra \
  -m 'not network' --basetemp="$E/source-offline-tmp" \
  --junitxml="$E/source-offline.xml" -p tests.release_pytest_ledger \
  --release-ledger-output "$E/source-offline-ledger.json"
timeout 120 "$PY_CORE" -m pytest -p no:cacheprovider -o addopts='' -q -ra \
  -m 'not network' --basetemp="$E/source-no-extra-tmp" \
  --junitxml="$E/source-no-extra.xml" -p tests.release_pytest_ledger \
  --release-ledger-output "$E/source-no-extra-ledger.json" \
  tests/test_cli_mcp.py::test_missing_extra_has_a_fixed_hint tests/test_dependency_policy.py
```

The full suite includes the current dependency/anchor, scope, review, isolation and recovery tests. Use the internal ledgers to reconcile collected IDs with setup/call/teardown outcomes; no collection errors, duplicate reports, unaccounted nodes, or required skips/xfails. Explicitly unactivated real-OpenCode tests are optional; the MCP-missing test may skip in the extra-equipped lane only if it passes in the no-extra lane. Require `rg`, OpenSSL/Ed25519 and the checked-in dependency baseline for the full lane. Keep source results separate from the wheel build result.

### Acceptance Criteria

One hashed wheel from the frozen candidate and both reports with zero required failures or skips. Confirm source and original-checkout identity and archive all command return codes. If the wheel or offline suite is incomplete, preserve the partial receipt and prevent a native/installed readiness GO.

### Verification

Check `git rev-parse "$SHA^{tree}"`, `sha256sum "$WHEEL"` and the JUnit totals against `$E/candidate.txt`; ensure both processes exited zero, required selectors were executed, the network boundary was observed, and neither original checkout inputs nor dependencies changed.

## Phase Risks and Mitigations

- Running against an existing source venv can load the original checkout via editable metadata. Confirm source tests resolve `lean_weave` under `$E/source/src`, never under the original checkout. Use strict installed import checks in Phase 2.
- UID/ancestor, Git and cache requirements can differ in a sandbox. Start from the private-root Bubblewrap recipe in [V4-06 Phase 1](../v4-06-orchestration-evaluation/phase-01-native-lifecycle-evidence.md#offline-matrix-and-verification), substituting the frozen source and prepared runtime plus the required private writable mounts. Do not loosen admission checks or relabel setup failures as product passes.
- Rollback: retain or stop using this candidate and its private evidence. No user config, installed environment, routing, or worktree needs changing. Do not force cleanup.
- Estimated provider overhead: **0 sends, 0 billed tokens, $0**. Build and test time are local engineering measurements.

## Phase Completion Checklist

- Candidate identities and lane dispositions are available to Phases 2–4.
- Update Task 1 only for a verified candidate/required suite; a blocked or failed attempt remains visible in the final disposition.
