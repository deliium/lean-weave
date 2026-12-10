# V4 internal engineering validation

**Verdict: internal GO for native CLI/Python and optional local MCP on this
candidate; live OMP cost comparison `NOT EVALUATED`; managed OMP/Herdr/ACP
runtime remains `NO-GO`.**

This is an internal development/compatibility assessment for personal use. It
is **not** formal V2 blind release certification, a live provider-cost proof,
or a claim that OMP or Herdr can execute Lean Weave features under managed
authority. Formal release tooling stays under
[V2 release evidence](v2-release-evidence.md).

## Candidate and runtime

| Field | Value |
|---|---|
| Candidate commit | `cb0c189f8d3d0bdc494c59a49cd79809f1d06a07` |
| Candidate tree | `c115c58820fabe79543f41ce20232177a38b1ec3` |
| Planning audit SHA | `f6db53500c8e7bcdc029ba47f419d2ef58601277` (docs-only plan delta afterward) |
| `uv.lock` SHA-256 | `b27e0f509afce66500f00669b9cfdc77ec7085aee96310c1e2782e01caefb9cb` |
| `pyproject.toml` SHA-256 | `154e3307dfc668b0a4bbf3de6fb5f6b49df582ee853a397842f13e05cf1aaaf8` |
| Wheel | `lean_weave-0.1.0-py3-none-any.whl` SHA-256 `e0c2032e10bbe741f44727e99f83de083d66732f87829c40a1fac21031b0b7dc` |
| Runtime | Linux, CPython 3.12.14, uv 0.13.12, Git 2.56.1, pytest 9.2.0, optional `mcp` 2.3.0 |
| Evidence directory | `/tmp/opencode/lw-v409.Ngu517` (outside the checkout; local-only) |
| Isolation | Bubblewrap `--unshare-net` for build, sync, tests, and installed smokes |
| Source suite tree | Disposable local clone detached at the candidate SHA (archive lacked `.git`) |
| Provider spend | **0** authorized live sends; **$0** observed billing |

V4-08 prerequisite: closed **NO-GO** for a custom ACP agent; plan digests
recorded in the evidence `candidate.txt`. Closure commit `f6db535`; earlier
audited source SHA `3e18166`.

## Path dispositions

| Path | Status | Evidence / limits |
|---|---|---|
| Native CLI / Python (installed core wheel) | **Internal GO** | Clean wheel; full offline suite; installed help + `multi_file_feature` smoke; V3 parity; paired toy matrix |
| Optional local MCP (installed extra) | **Internal GO** | Wheel+MCP install; SDK discovery/`status→not_found`; source MCP parity; no cross-worktree effects in required lanes |
| OpenCode host | **Historical / not rerun** | V3 receipt on earlier candidate; not re-executed here |
| JetBrains Air actual UI | **UNVERIFIED** | Settings/SDK path covered by source tests; live Air UI not exercised |
| OMP / Herdr existing-install smoke | **PRESENT_VERSION_ONLY** | Digests match V4-02/05 pins; `--version` only; no task, server, or provider access |
| OMP offline paired task | **NO-GO / NOT EVALUATED** | No verified deterministic OMP task harness at HEAD |
| OMP + WL live cost comparison | **NOT EVALUATED** | Spend not authorized; composition and full-route cost capture unverified |
| Managed OMP / Herdr / custom ACP runtime | **NO-GO** | Prior V4-02/05/06/07/08 dispositions retained |
| External / formal certification | **Out of scope** | V2 tooling unchanged; not required for this stage |

## Offline and installed gates

| Lane | Result |
|---|---|
| Full source offline (`not network`) | 1505 passed, 6 skipped (5 OpenCode opt-in + MCP-missing in extra lane) |
| Source no-extra MCP/policy | 12 passed |
| Installed core help + workflow smoke | `correct=true`, `oracle_ok=true`, `verification_status=pass`; changes `src/app.py`, `src/config.py` |
| Installed MCP read-only smoke | Tools `approval_status`, `diff`, `result`, `status`; `not_found` for missing ID; no `.lean-weave` created |
| V3 authority/parity selectors | JUnit 287 tests, 0 failures (6 optional skips); **6/6** `LW_V307_OFFLINE` profiles `PASS` |
| Context / dependency coverage lane | 21 passed, 0 skipped |

Required skips follow Phase 1 rules: OpenCode real-host tests stay unactivated;
MCP-missing skips only in the extra-equipped lane after the no-extra lane
passes.

## Scripted paired baselines (DEV / OFFLINE SCRIPTED)

Installed-core matrix: nine packaged workflow cases × `v1`/`v2` × three
repeats → **54** arms / **27** pairs.

| Check | Observation |
|---|---|
| Completeness | `incomplete=false`; all scheduled rows present |
| Correctness | 42/42 positives and 12/12 expected negatives `correct=true` |
| Compare | `comparable=true`; `failed_gates=[]`; baseline/candidate correct 27/27 |
| `multi_file_feature` | Exact changes `src/app.py`, `src/config.py` on both variants |
| `verify_then_repair` | Exact change `src/marker.py` on both variants |
| `insufficient_context` / `budget_exhaustion` | Correct refusals; empty workspace changes in this schedule |
| Read-tool exposure | Scripted success/repair paths: **NO READ-TOOL EXPOSURE**; comparative repeated tool reads **NOT EVALUATED** |
| Live / cached provider cost | Offline incremental provider spend **0**; real cost per success **NOT EVALUATED** |
| Label | `DEV / OFFLINE SCRIPTED` — not an internal holdout and not external independent evidence |

Native-only pairing must not be reported as an OMP efficiency result.

## Live cost gate

Default and observed stage outcome:

```text
NOT EVALUATED
  - provider_spend_not_authorized
  - omp_wl_composition_unverified
  - all_route_cost_capture_unverified
```

Reopening a live OMP-direct vs OMP+WL comparison requires separate owner
approval plus the Phase 4 gates (pinned OMP task probe, verified composition,
aggregate spend/stop ceiling over every provider route, held-aside tasks frozen
before results, and attributed observed charges). Missing any gate keeps
`NOT EVALUATED` and the managed-runtime `NO-GO`.

## Rollback (operator)

1. Stop the private/optional client launch under test; disable only its
   registration through an authorized operator action if previously adopted.
2. Return to V3 feature execution via `wl` or Python `FeatureService` on the
   original feature ID. Inspect with `wl status`, `wl result`, and
   `wl worktree inspect` before trusted resume/cancel.
3. Prefer V1/default for **new** runs if an opted-in V2 path is suspect. Do not
   reset authorized edits, force worktree cleanup, or delete routing/journal
   records as part of validation rollback.

Validation rollback is logical: stop selecting this candidate/client and retain
receipts. Report-only docs do not alter runtime state.

## Evidence binding

Recompute with `sha256sum -c SHA256SUMS` from the evidence directory. Selected
artifacts:

| Artifact | SHA-256 |
|---|---|
| Wheel | `e0c2032e10bbe741f44727e99f83de083d66732f87829c40a1fac21031b0b7dc` |
| `source-offline-ledger.json` | `177f5aa0f3756bcf8de584a80e96d678426ccf1cdfd70a7dc1474ab4ce67287d` |
| `installed-core.json` | `e47c97fb318b3841135266f66fd0bf556bceed0601f4e9aba81e9493bae2fa36` |
| `installed-mcp.json` | `c25c7c6eda40ecec5068464d88ac3427a520d7690e3b06c245c0f53bdd48597f` |
| `v3-parity.jsonl` | `9085ce3ba04529d6dd2d776779ce32528317d0cbd052bc8e971d188536842cbb` |
| `workflow.json` | `c9a5fc661dcc07ada641b29997b04b4b9a8ba35e63421aceb6216e62a1a1dbc6` |
| `workflow-compare.json` | `b85ecdf18c0bda5a0bfbf98cc5e4ca5f5e27d750c7c369a9f27043d8cce5c1b9` |
| `vendor-smoke.json` | `cca8169e16cba9d9c34c02be1d1175be4d2920d00cb7b86ec289754eda4162af` |
| `live-disposition.json` | `315f1b5a20e921aca281a9983f0060240657e3a195494f5497f200c42ccb145f` |

## Documentation delta

This report, the README docs-table link, and plan checkbox/status updates are
docs/plan-ledger only. No executable input, lockfile, ADR, default, or formal
V2 release threshold changed on the candidate under test.
