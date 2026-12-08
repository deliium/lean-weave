[← Benchmarks](benchmarks.md) · [Back to README](../README.md)

# V2 Release Evidence Protocol

Plan: `v2-10-release-evidence` (hardened by `v2-11-evidence-integrity`)  
Audience: release operators and independent custodians  
Tools: `benchmarks/release_evidence.py`, `benchmarks/release_blind_capture.py`,
`benchmarks/release_blind_score.py` (stdlib or developer tooling)

This protocol produces fail-closed release evidence bound to one clean Git commit
and one verified wheel. It does not change product defaults, publish tags, or
authorize live DeepSeek calls by itself.

## Principles

1. Evidence is collected from a **named full commit OID** with a clean detached
   worktree, never from a dirty authoring checkout.
2. Build twice; accept only identical wheel bytes from the same pinned inputs.
3. Bind evidence to the installed wheel via `artifact-binding.json`; an
   environment-variable wheel path is observational only.
4. Freeze a `run_id` and publish an independent pin before any blind, offline or
   live stage.
5. Missing, synthetic, ambiguous or invalid required evidence yields **Not ready**.
6. Known historical holdouts stay archival; blind evaluation uses a custodian
   sealed corpus outside the repository.

## Approved candidate record (operated outside the checkout)

Record and approve, outside this repository: approval identity and revision,
full commit and tree OIDs, exported driver/capture/scorer byte hashes, `uv.lock`
and `pyproject.toml` digests, artifact ID and wheel SHA-256, pinned build-input
byte digest, and the private evidence root. The post-build approval record
completes this identity before `freeze-run`; do not invent a separate signing or
policy system.

## Pinned build inputs

`build-inputs.json` must pin, for release mode (`mode: real`):

- `python`, `git`, `uv` executable paths and their `tool_sha256` file digests;
- `build_constraints` plus `build_constraints_sha256`;
- `wheelhouse` plus an exact `wheelhouse_sha256` filename→digest inventory;
- `wheel_filename`, the exact hashed `build_requirement` (for example
  `uv_build==0.13.6`) and its `build_requirement_wheel`;
- `environment: {timezone: "UTC", source_date_epoch: "commit_author_time"}`.

`synthetic` mode remains for tooling tests only and is never release eligible.

## Clean double build and binding

```bash
<pinned-python> -I -B <external>/release_evidence.py build \
  --repo <object-source-repo> --commit <FULL_OID> \
  --output <evidence-root> --build-inputs <pinned-build-inputs.json>

<pinned-python> -I -B <external>/release_evidence.py bind-artifact \
  --repo <object-source-repo> --commit <FULL_OID> \
  --evidence-root <evidence-root> \
  --build-proof <evidence-root>/build-*/build-proof.json \
  --build-inputs <pinned-build-inputs.json>
```

`bind-artifact` validates the commit/tree, four clean observations, the exact
two preserved build wheels, committed lock/`pyproject.toml`/driver identities and
the pinned inputs, then publishes `artifact-binding.json` create-once. It embeds
the proof unaltered, records its raw digest and the normalized preserved-wheel
references, and never overwrites evidence.

```bash
<pinned-python> -I -B <external>/release_evidence.py verify-binding \
  --manifest <evidence-root>/artifact-binding.json \
  --repo <object-source-repo> \
  --build-inputs <pinned-build-inputs.json> \
  --installed-python <verified-env>/bin/python
```

`verify-binding` rehashes the external proof and wheels, rechecks committed
identities and pins, and (with `--installed-python`) resolves the isolated
`site-packages` layout and validates `RECORD`-backed package and metadata files.
Reject editable installs, `lean_weave.pth` or import shadowing.

## Freeze the run and policy

```bash
<pinned-python> -I -B <external>/release_evidence.py freeze-run \
  --manifest <evidence-root>/artifact-binding.json \
  --preregistration <prereg-dir>/prereg.json \
  --repo <object-source-repo> \
  --policy <approved-policy.json> \
  --build-inputs <pinned-build-inputs.json> \
  --output <evidence-root>/runs \
  --pin-output <external-control>/run-id-pin.json
```

The policy must define `owner`, `approval_id`, `revision`, `live`
(`optional` or `required`), the pinned `custodian_pubkey`,
`custodian_key_fingerprint` (SHA-256 of DER SubjectPublicKeyInfo, Ed25519) and
`openssl`. The preregistration must define `policy_owner`,
`policy_approval_id`, a fresh `run_nonce`, custodian identity/approval,
independence and exposure dispositions, and exactly three ordered stages
(`offline`, `blind`, `live`). Each stage names its tool, runner mode, config/
dataset/schedule files and their raw digests, its exact required output roles, and —
where applicable — the required-node and threshold digest paths, capture
commitment and oracle commitment. Config/dataset/schedule plus the offline
`required_nodes` and `thresholds` paths resolve relative to the preregistration
directory and must remain read-only. The offline role set is the ten base roles
below plus one `network_namespace:<role>` entry for each of `collect`,
`source-pytest`, `installed-smoke`, `installed-matrix` and `installed-compare`.

`freeze-run` validates all inputs before publication, writes the run record and
an unsigned canonical `freeze.json`, then publishes the pin at the explicit
external path. The custodian verifies the intended inputs and signs the exact
`freeze.json` bytes. An interrupted or duplicate pin leaves the attempt
ineligible; never derive the pin from receipts.

## Blind evaluation (custodian)

Helpers: `benchmarks/release_blind_capture.py`,
`benchmarks/release_blind_score.py`. The label-free suite must have ≥12 unique
tasks, ≥3 independently sourced pinned snapshots and ≥8 dependency-heavy cases
with ≥2 unique required references, plus origin/licence and independence
attestations. Labels stay in a separate owner-only store with an access log.

```bash
# 1. Preflight suite + private oracle.
release_blind_score.py validate-suite --suite suite.json --labels labels.json

# 2. Capture three paired repeats per case through the checked workload launcher.
release_blind_capture.py --mode installed --python <verified-env>/bin/python \
  --spec case-spec.json --suite suite.json --config config.json \
  --schedule schedule.json --cases-root <evidence-root>/cases \
  --wheel <candidate.whl> --wheel-sha256 <sha256:...> \
  --output <unused-path> \
  --namespace-observation capture:v1:r1:o1=<obs-v1-r1-o1.json> \
  --namespace-observation capture:v1:r1:o2=<obs-v1-r1-o2.json> \
  --namespace-observation capture:v2:r1:o1=<obs-v2-r1-o1.json> \
  --namespace-observation capture:v2:r1:o2=<obs-v2-r1-o2.json> \
  --namespace-observation capture:v2:r2:o1=<obs-v2-r2-o1.json> \
  --namespace-observation capture:v2:r2:o2=<obs-v2-r2-o2.json>

# 3. Seal the ordered capture index before opening labels.
release_blind_capture.py --seal-index \
  --cases-root <evidence-root>/cases --suite suite.json --schedule schedule.json \
  --run-id <RUN_ID> --artifact-id <ARTIFACT_ID> \
  --commit <FULL_OID> --tree <TREE_OID> \
  --wheel-sha256 <sha256:...> --config-digest <sha256:...> \
  --output <evidence-root>/capture-index.json \
  --capture-seal <evidence-root>/capture-seal.json

# 4. Score once; the custodian signs the receipt bytes externally.
release_blind_score.py score \
  --capture <evidence-root>/capture-index.json \
  --labels labels.json --suite suite.json --schedule schedule.json \
  --seal <evidence-root>/capture-seal.json \
  --score-output <evidence-root>/score-result.json \
  --evidence-root <evidence-root> --config-digest <sha256:...> \
  --oracle-nonce <private-nonce> \
  --expected-oracle-commitment <sha256:...> \
  --run-id <RUN_ID> --artifact-id <ARTIFACT_ID> \
  --commit <FULL_OID> --tree <TREE_OID> --wheel-sha256 <sha256:...> \
  --suite-digest <sha256:...> --schedule-digest <sha256:...> \
  --output <evidence-root>/blind-receipt.json
```

The schedule is `{schema, repeats: 3, cases: [{case_id, start_arm}]}`; for each
case the controller emits exactly six `(repeat, ordinal, arm)` slots with the
approved alternating order. Capture verifies the label-free spec against the
suite, materializes a fresh read-only fixture per slot, validates source spans
and rendered-message correspondence, enforces allowed scope, byte/token caps and
per-launch isolation observations, and records canonical message bytes, context
bytes and timings. Same-arm repeats must agree; timings are attempt-specific.
Every attempt must contain the rendered messages and a recomputed conservative
token count. Synthetic captures are marked and cannot be sealed; the legacy
single-pair capture/scoring entry points are diagnostic only and cannot publish
release evidence.

Scoring validates the suite and labels, rehashes the sealed index and every
capture, requires all six slots and deterministic repeats, verifies the oracle
commitment, and applies the approved gates (paired delivery, edit anchors on both
arms, zero V2 required misses, no per-case file/symbol Recall@5 loss,
scope/budget compliance). On failure preserve the receipt, report **Not ready**,
retire the corpus (`retire-corpus`), and require a new development cycle plus a
fresh holdout. Never re-score after revelation.

Implementation agents must not author, inspect or tune against the sealed
holdout. Synthetic dry-runs use public fixtures only and stay ineligible.
Automatic pytest regressions use the development catalog only; the packaged
historical catalog remains on disk for audit and is never opened as evidence.

## Offline verification

From a verified detached worktree with a pinned toolchain, run collection and
execution separately through the approved workload launcher `$L` (which must
write a per-invocation isolation observation):

```bash
env -u DEEPSEEK_API_KEY -u OPENAI_API_KEY TMPDIR="$E" \
  PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1 \
  "$L" -- "$P" -B -m pytest -o addopts= -m 'not network' -p no:cacheprovider \
  -p tests.release_pytest_ledger --basetemp "$E/collect" --collect-only \
  --release-ledger-output "$E/collection-ledger.json"

env -u DEEPSEEK_API_KEY -u OPENAI_API_KEY TMPDIR="$E" \
  PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONDONTWRITEBYTECODE=1 \
  "$L" -- "$P" -B -m pytest -o addopts= -m 'not network' -p no:cacheprovider \
  -p tests.release_pytest_ledger --basetemp "$E/run" \
  --release-ledger-output "$E/pytest-ledger.json" --junitxml="$E/offline.xml" -rs
```

The ledger is `lw-pytest-ledger-v1`: exact collection, collection errors,
duplicate reports and per-node `setup`/`call`/`teardown` outcomes. Required nodes
(from `required-nodes.json`) must appear in both ledgers with exactly three
passing phases; any skip, xfail/xpass, failure, missing phase, collection error
or nonzero exit fails. A successful probe alone never proves workload isolation.

Then run the installed smoke, the paired workflow matrix, and
`wl benchmark compare` against the checked-in
`benchmarks/validation/v2-08-workflow-thresholds.json`, and publish:

```bash
... release_evidence.py offline --repo ... --manifest ... --evidence-root ... \
  --release-run <runs>/run-*/release-run.json \
  --preregistration <prereg-dir>/prereg.json --policy policy.json \
  --build-inputs <pinned-build-inputs.json> \
  --expected-run-id-file <external-control>/run-id-pin.json \
  --source-report <offline.xml> --collection-ledger <collection-ledger.json> \
  --ledger-path <pytest-ledger.json> --required-nodes-file <required-nodes.json> \
  --installed-report <matrix.json> --installed-comparison <comparison.json> \
  --installed-comparison-exit 0 --installed-smoke <smoke.json> \
  --installed-smoke-exit 0 \
  --installed-verification-before <verify-before.json> \
  --installed-verification-after <verify-after.json> \
  --installed-thresholds benchmarks/validation/v2-08-workflow-thresholds.json \
  --namespace-observation collect=<obs-collect.json> \
  --namespace-observation source-pytest=<obs-source.json> \
  --namespace-observation installed-smoke=<obs-smoke.json> \
  --namespace-observation installed-matrix=<obs-matrix.json> \
  --namespace-observation installed-compare=<obs-compare.json> \
  --output <evidence-root>
```

Release mode requires the exact preregistered output role set, the pinned
threshold file, the required-node manifest, and a distinct isolation observation
for each workload role. Missing roles, mismatched required-node/threshold
digests, non-comparable matrices, failed/unevaluable gates, nonzero recorded
exits, missing verification reports or invalid isolation observations fail the
receipt. Source and installed evidence stay separately labelled.

## Live disposition

Live evaluation is optional unless the approved policy says `required`. It needs
explicit operator authorization and credentials; this plan authorizes none.

```bash
... release_evidence.py live --policy policy.json \
  --expected-run-id-file <external-control>/run-id-pin.json \
  --output <evidence-root> --disposition <external>/disposition.json
```

Without authorization or dispatch the receipt records **Live: Not evaluated** and
claims no savings. Optional incomplete usage is **Inconclusive** only with
separately verified safety and no blocking issue; a blocking regression is
preserved even when usage is incomplete. Required live needs a verified
`evaluated_pass`. Usage aggregation uses provider counters only; missing coverage
yields an unavailable per-success ratio, never zero or an estimate.

## Decision

```bash
... release_evidence.py decide --repo ... --commit <FULL_OID> \
  --evidence-root ... --policy policy.json --output ... \
  --manifest <evidence-root>/artifact-binding.json \
  --release-run <runs>/run-*/release-run.json \
  --expected-run-id-file <external-control>/run-id-pin.json \
  --preregistration <prereg-dir>/prereg.json \
  --build-inputs <pinned-build-inputs.json> \
  --freeze-signature <external>/freeze.sig \
  --blind-signature <external>/blind-receipt.sig
```

`decide` recomputes the run identity from the approved files, verifies both
custody signatures against the pinned key/fingerprint, rehashes every receipt
output and gate, and emits JSON/Markdown. Exit `0` only for **Ready (for
opt-in)**; `1` for a reproducible **Not ready**; `2` for malformed invocation or
unpublishable decisions. A legacy, synthetic, stale, swapped or partially
missing receipt cannot obtain Ready. Historical `docs/v2-readiness.md` remains
an audit record and is not rewritten as new evidence.

## Authority boundaries

Developer tooling can enforce structure and reject invalid bundles. It cannot
supply the approved candidate, policy, custodian key, seam of custody, sealed
holdout labels, isolation attestations, live admission or release certification.
Those remain external approvals; missing them yields **Not ready**, never an
invented result. No automatic publishing, tagging or push is part of this
protocol.

## Logging and redaction

Control verbosity with `LEAN_WEAVE_LOG_LEVEL` / `LOG_LEVEL`. Evidence logs must
not emit credentials, absolute developer paths, fixture labels, or raw source.
Reason codes and aggregate counts are safe to publish; signed bodies, private
labels and host-identifying paths are not.
