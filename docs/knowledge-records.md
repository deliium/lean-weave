# Knowledge records

`lean_weave.knowledge` is a small, opt-in Python-only interchange surface for
verified source declarations. It derives disposable records from the existing
strict retrieval scan and AST extractor, and it contains one explicit, opt-in
local observation store. It is **not** a second source of truth, a default
persistence layer, a retrieval ranker, a prompt path, or a workflow authority.

## Authority and limits

- `src/`, `tests/` and accepted ADRs remain authoritative.
- A record is a derivative. A serialized `"state": "verified"` is only a claim;
  trust is established by `project_record` or `require_current` against live
  bytes at the synchronous publication boundary.
- Historical ADR rationale is immutable. `AdrReference` is an external citation
  (identifier, commit, blob hash, section label) and never bypasses the runtime
  hard-deny policy, substitutes for evidence, or creates an assertion.
- Only exact AST-declared signatures are verifiable in schema version 1. Tests,
  imports, ranking hints and retrieval relatedness do not prove behavior.
- No default hook exists in `wl`, `lean_weave:main`, `FeatureService`, the
  packer, the retriever or the orchestrator. Callers invoke projection
  explicitly with an existing `Repository`.

## API

```python
from pathlib import Path

from lean_weave.context.repository import Repository
from lean_weave.knowledge.contracts import decode_record, encode_record
from lean_weave.knowledge.projection import (
    KnowledgeSelector,
    project_hit,
    project_record,
    require_current,
)

repo = Repository(Path("."), strict_source=True)
selector = KnowledgeSelector(
    path="src/lean_weave/context/models.py",
    local_name="content_digest",
    symbol_kind="function",
    definition_start_line=70,
)
record = project_record(
    repo,
    selector,
    source_paths=("src/lean_weave/context/models.py",),
)
payload = encode_record(record)
record = decode_record(payload)          # still only a claim
record = require_current(repo, record, source_paths=("src/lean_weave/context/models.py",))
```

- `project_record` derives one verified file or symbol record from exactly the
  caller's declared path set.
- `require_current` revalidates a wire record and returns a freshly derived
  object; it never returns the serialized object as proof.
- `project_hit` adapts one untrusted `RetrievalHit` into a fresh record without
  editing the V2 retrieval DTOs.

`source_paths` is always supplied by the trusted host. It is never resolved from
a record, hit, model, configuration or protocol input.

## Deterministic extraction

`extract_evidence` is a separate explicit call over trusted source and entry
paths. It returns one transient `EvidenceBatch` built from a single checked
retrieval scan; it is not a v1 `KnowledgeRecord`, a wire format, a cache entry or
a workflow hook.

```python
from pathlib import Path

from lean_weave.context.repository import Repository
from lean_weave.knowledge.extraction import extract_evidence

repo = Repository(Path("."), strict_source=True)
batch = extract_evidence(
    repo,
    source_paths=(
        "pyproject.toml",
        "src/lean_weave/code_index/identity.py",
        "tests/code_index/test_identity.py",
    ),
    entry_paths=(
        "pyproject.toml",
        "src/lean_weave/code_index/identity.py",
    ),
)
```

- `source_paths` is the exact admitted scope: `.py`/`.pyi` under `src/` or
  `tests/`, plus the root `pyproject.toml`. At most 64 paths.
- `entry_paths` selects the files whose public declarations are inventoried. It
  is a subset of `source_paths` and is capped at 16.
- `read_filter` is optional. It must be side-effect free and return an actual
  `bool`; it is applied before body admission and once more to every admitted
  path immediately before the final witnesses run. A raised exception or a
  non-Boolean return refuses with `scope_unavailable`.

### Evidence kinds

| Kind | Meaning |
|---|---|
| `file_anchor` | one whole-file pointer, or a null-span pointer for an empty file |
| `declared_signature` | a selected public top-level declaration or direct public method, with the V2 signature, qualified name and symbol kind |
| `export_name` | one identifier from a literal module-level `__all__`; it does not prove a resolved export |
| `import_header` | the complete direct module-level import statement range |
| `raise_expression` | the callee or name spelling of one selected function's `raise Name`, `raise qualified.Name` or direct call form |
| `config_key` | presence of one fixed `pyproject.toml` key; values are never copied |
| `static_import` | one resolved map relation from a whole import header to the target module's file anchor |
| `static_reference_candidate` | one representative checked analyzer candidate, with relation label, use line and depth |
| `test_association` | a direct test-body use that also passes the AST and symbol-table binding checks |

Qualified names are `module.local_name` (or just the local name when the module
is empty) and describe syntax only, not an import guarantee. `declared_signature`
uses `SymbolKind` values (`class`, `function`, `async_function`, `method`,
`async_method`). A file with no definitions still contributes a `file_anchor`.

`pyproject.toml` uses the whole-file anchor because `tomllib` exposes no source
positions. Only `project.requires-python`, `project.dependencies`,
`project.optional-dependencies`, `project.scripts` and
`build-system.build-backend` are reported. Runtime YAML, `.env` and
`.lean-weave` stay outside the scope.

### Candidates versus direct associations

The V2 dependency analyzer is deliberately partial. A
`static_reference_candidate` reports a representative candidate with checked
coordinates; it is not a guaranteed binding and is not an exhaustive reference
list. A `test_association` requires a link from exactly that test seed to a
selected public top-level declaration, an exact AST load at the analyzer's
line/column, and a unique `symtable` table where the root is an implicit global.
Parameters, closure locals, any function-local assignment, defaults, decorators,
nested definitions and comprehension boundaries do not qualify. Missing or
non-unique bindings for an otherwise plausible use produce
`test_binding_unknown`.

Lexical nomination for tests is in-process (`allow_subprocess=False`); extraction
never invokes `rg` or another subprocess. Nomination does not prove a test
association. Analyzer uncertainty (`dependency_uncertain:*`,
`dependency_analysis_limit`, `import_unresolved`, `import_ambiguous`,
`raise_target_unknown`, `export_list_unknown`) is returned as typed issues and
never promoted by name, rank or spelling.

### Semantics that remain unknown

Every observation asserts only that the witnessed syntax or relation appears in
the checked scope at the reported coordinates. Extraction does not establish
runtime behavior, exception identity or propagation, reachability, invariants,
side effects, dependency resolution at runtime, test collection or test
outcomes, rationale, or release readiness. Claims that require synthesis stay
unverified until a separate source-backed review. Extraction never calls a
provider, executes workspace code or runs tests.

### Retry and limits

Re-run `extract_evidence` after any source, test, config or fixture change; that
produces a new `scope_revision`. A changed raw newline also changes the
revision, and a rename changes the qualified names. The batch is never updated
in place or relabeled as current.

Caps are 2 MiB of admitted raw scope bytes, 4,096 definition facts, 256 unique
pointers, 256 observations, 256 issues, 16,384 visited AST nodes per Python
file, 32 source seeds, 32 test seeds and 128 KiB of compact result metadata.
Required items are never trimmed: exceeding a cap refuses atomically with
`record_limit`. A denied/missing path or inconsistent derived span is
`evidence_unknown`; a lost checkout witness, incomplete scan or changed policy
is `scope_unavailable`; malformed public inputs are `invalid_input`.

This is implementation and development evidence only. It is not a benchmark,
a provider billing receipt, an independent evaluation or a release
certification. Normal V1 and opt-in V2 behavior does not import or call
extraction.

## Scope and caps

- Only explicit checkout-relative `.py`/`.pyi` paths under `src/` or `tests/` in
  one checked checkout. No Git repository is required.
- `Repository(strict_source=True)` is required. The caller's `read_filter` is
  passed through to the existing scanner and re-applied on every later call.
- At most 64 unique paths, 2 MiB of admitted raw bytes, 4,096 AST definitions
  and a 4,096-byte wire record.
- Effective repository limits may not exceed the current defaults (128 KiB per
  candidate, 8 MiB scan bytes, 20,000 visited entries); lower caller limits are
  retained.
- A complete scan, equality of the requested and admitted path sets, live raw
  revisions and both final witness checks are required. Partial views never
  publish.

## Identity

- `file_id = SHA-256(["lw-knowledge-file-v1", scope_key, raw_revision])`
- `symbol_id = SHA-256(["lw-knowledge-symbol-v1", scope_key, local_name,
  kind, span_sha256])`

`scope_key` is the existing checkout key from `code_index.identity.resolve_checkout`
(path, device, inode namespace). Consequences:

- A byte-identical file move inside one checkout retains `file_id`; unchanged
  symbols retain `symbol_id`.
- A symbol selector must resolve its declaration in the selector's own `path`;
  a same-name declaration in another admitted file is refused as
  `evidence_unknown` and is never substituted.
- An exact symbol-span move retains `symbol_id` even when the file's raw bytes
  change and `file_id` changes.
- Editing raw bytes changes `file_id`; editing canonical span bytes, local name
  or kind changes `symbol_id`.
- Another checkout, an ambiguous copy, a duplicate symbol identity or a changed
  declared comparison set is outside the continuity guarantee. Ambiguity is
  refused with `identity_conflict`; it is never resolved by rank or occurrence.

Evidence always describes the current observation. Old records never follow a
move, and reprojection at a new location is explicit.

## States and refusal codes

| Code | Meaning |
|---|---|
| `invalid_input` | malformed schema, linkage, version type, path alias or shape |
| `unsupported_version` | an integer schema version other than `1` |
| `scope_unavailable` | missing/replaced root, incomplete scan, failed witness |
| `evidence_unknown` | absent/denied member, unknown symbol, inferred record |
| `evidence_stale` | changed digests, scope revision, span or stale state |
| `identity_conflict` | duplicate or ambiguous selected identity |
| `record_limit` | wire, path, label/value, count or scan budget exceeded |

Wire and direct-construction versions are checked with an exact integer test:
`true`, `1.0`, `"1"` and a missing version are `invalid_input`; `2` is
`unsupported_version`. Decoding performs no I/O and grants no scope.

## Retrieval compatibility

`project_hit` accepts the shapes V2 actually emits:

- file hits: `file_head`, `lexical_window`, `empty_file`
- symbol hits: `indexed_definition`, `live_definition`

It ignores `symbol_id`, ranking, costs and dependency hints. A hit supplies only
the canonical digest, so a raw-only newline edit may still project a new record
from an old hit, while an old complete knowledge record fails `require_current`
because raw revisions are rechecked. Existing `RetrievalHit`/`RetrievalResult`
bytes and dependency/anchor outcomes are unchanged.

## Storage disposition

- Strict **code index** record storage: **NO-GO**. It owns replaceable Python
  facts, not knowledge authority.
- **Context cache physical fit: conditional.** A small recomputable payload fits
  the typed proof-keyed API, but integration is **NO-GO** for this plan: there is
  no production consumer to justify invalidation, retention and fresh reproof.
- No vector database, no schema migration, no writes to a production store.
- **V5-03 explicit observation store:** a separate opt-in SQLite namespace exists
  for one trusted local caller. It is checkout-bound, owner-scoped and not used by
  any default workflow path. Its recorded local disposition is **NO-GO for
  rollout** because the absolute Phase 4 timing ceilings were missed; see the
  dedicated section below.
- A future cache consumer would additionally require a new artifact kind/codec,
  a checkout-local key spanning schema/extractor/policy/evidence, fresh reproof,
  bounded retention, no stored authority, and no peer sharing.

## Explicit observation store (V5-03)

`lean_weave.knowledge.store.KnowledgeStore` is the only runtime consumer of the
V5-03 private store. It answers one question with live reproof: *did this owner
record the currently provable observation in an earlier process?* Stored data is
evidence of prior observation, not a trust decision or source authority.

```python
from pathlib import Path

from lean_weave.context.repository import Repository
from lean_weave.knowledge.store import FactSelector, KnowledgeStore

repo = Repository(Path("."), strict_source=True)
store = KnowledgeStore(
    repo,
    cache_base=Path("/home/me/.cache"),  # must exist, be owner-only (0700), outside the checkout
    owner=b"\x01" * 32,  # 32-byte host ID, stable for this checkout incarnation
)
selector = FactSelector(
    "declared_signature",
    "src/lean_weave/context/render.py",
    start_line=25,
)
source_paths = (
    "src/lean_weave/context/render.py",
    "src/lean_weave/context/models.py",
)
result = store.query(selector, source_paths=source_paths, entry_paths=(source_paths[0],))
if result.state == "missing":
    result = store.refresh(selector, source_paths=source_paths, entry_paths=(source_paths[0],))
```

Supported selectors are `file_anchor`, `declared_signature`, `static_import` and
`static_reference_candidate`. Paths must be exact canonical `src/` or `tests/`
members of the caller's host-supplied scope. A static-reference candidate is
always `inferred`; the other supported kinds may be `verified`.

- Construction performs no I/O. `owner` must be 32 bytes supplied by the trusted
  local host. Rotate it when the checkout is recreated or continuity is
  uncertain; a path/device/inode key is not a permanent generation identifier.
- `cache_base` must already exist, be absolute, canonical, caller-owned and
  owner-only (no group/other bits), and stay outside the checkout. A missing,
  relative, symlinked or non-private base is refused with `unsafe_storage` or
  `storage_unavailable`; the store never creates or broadens the base.
- `query` never writes. `refresh` writes only for a unique live candidate that
  requires an insert or replacement. `changed=True` means a committed write.
- Outcomes are `verified`, `inferred`, `stale`, `missing` and `conflict`.
  `stale`, `missing` and `conflict` never return a retained payload.
- Storage lives in `${XDG_CACHE_HOME:-~/.cache}/lean-weave/knowledge-store/
  <checkout-key>/cache.sqlite3`. It is disposable, checkout-bound, private,
  4 KiB pages, at most 8 MiB and 1,024 current rows, with one compact row per
  selector slot.
- `store.prune(keep_latest=N)` deletes only this owner's rows outside its newest
  `N` rows (`0..1024`) under the same exclusive lease. It never touches another
  owner, checkout, V2 cache, workflow state or Git data.
- Storage refusals are fixed: `busy`, `unsafe_storage`, `storage_unavailable`,
  `incompatible_store`, `corrupt_store`, `capacity`, `publication_uncertain`.
  A corrupt or unsupported database is never overwritten. An abandoned journal
  or pending file fails closed; choose a new private base and re-derive facts.
- External editors do not take the lease. A query always reproves the current
  source; a row is never accepted on disk evidence alone.
- The default `wl` CLI, `FeatureService`, orchestrator, retriever, packer,
  index, context cache and repository map never construct or call the store.
- Opting out and rolling back means omitting the explicit `extract_evidence` /
  `KnowledgeStore` call: there is no product config toggle. Existing retained
  observations may be left unused; an owner may clear its own namespace with
  `prune(keep_latest=0)` without touching user caches, workflow state or Git.

### V5-03 offline disposition

Command (from the repository root; the receipt directory must already exist,
be caller-owned/private and be outside the checkout):

```bash
receipt_dir=$(mktemp -d /tmp/opencode/lw-v503.XXXXXX)
PYTHONDONTWRITEBYTECODE=1 timeout 120s .venv/bin/python \
  -m benchmarks.knowledge_store --output "$receipt_dir/knowledge-store.json"
```

The harness binds the local HEAD commit/tree, the pinned fixture blobs, loaded
first-party source and harness digests, `uv.lock`, runtime versions and caps. It
records 120 matched timing pairs (cold query, first refresh, warm query and
update for file-anchor, signature and import selectors), storage size/write
accounting, a staged-journal sample, and two-process, no-op, prune and lease
contention controls. It makes no provider calls or package installs.

Recorded host: CPython 3.12.14, Linux x86_64, SQLite 3.53.1, Pydantic 2.14.3,
HEAD `9bee3ac` (the V5-02 commit). The final candidate-bound pair, regenerated
after the last runtime edit, passed every correctness control. The measured p95
for every arm was roughly 265–435 ms across the two runs, dominated by the
pre-existing V5-02 dependency analysis; the store's incremental cost stayed
near the matched direct extraction (ratio approximately 1.0), but the plan's
absolute ceilings (100 ms warm/cold, 150 ms refresh/update) were missed. The
receipts are retained in the external private receipt directory as
`knowledge-store.json` and `knowledge-store-rerun.json`.

Disposition: **NO-GO for rollout** on the recorded host/corpus. The opt-in
runtime remains available for explicit local use under the limits above, but no
GO claim, product default, workflow hook, provider saving or release
certification follows from this evidence. This is internal engineering evidence
only; it is not provider billing or independent evaluation.

## Offline overhead receipt

Command (run from the repository root; the output directory must already exist,
be caller-owned/private, and be outside the checkout):

```bash
receipt_dir=$(mktemp -d /tmp/opencode/lw-v501.XXXXXX)
PYTHONDONTWRITEBYTECODE=1 timeout 120s .venv/bin/python \
  -m benchmarks.knowledge_overhead --output "$receipt_dir/knowledge-overhead.json"
```

The harness binds the local HEAD commit/tree, five fixture blobs and declaration
lines, harness/projection source digests (including direct runtime dependencies
and uncommitted inputs), `uv.lock`, runtime versions and caps. It emits a compact
JSON receipt, publishes once with a no-replace hard link and makes no provider
calls.

Recorded host: CPython 3.12.14, Linux x86_64, SQLite 3.53.1, Pydantic 2.14.3,
16 CPUs, audited HEAD `27c0ac70779c60ebe95ec57f1d40d3eeea1329ee` (tree
`778aab74ec926b7277872053b9e9ce843661d8d5`).

| Measure | Baseline locator | Candidate record |
|---|---:|---:|
| 75-pair p50 | 3.756 ms | 13.614 ms |
| 75-pair p95 | 6.212 ms | 14.261 ms |
| File stratum p95 | 2.418 ms | 2.622 ms |
| Symbol stratum p95 | 6.216 ms | 15.084 ms |
| Wire p95 | — | 1,149 B |
| Canonical encode p95 | — | 89.379 µs |
| Canonical decode p95 | — | 53.761 µs |
| `tracemalloc` peak | 1,648,829 B | 1,709,228 B |
| SQLite marginal page bytes (15 rows) | 0 B | 16,384 B |

Disposition: **GO** for the explicit local call path. Both strata clear the
100 ms p95 ceiling and the 3× same-stratum baseline ratio. Forged pointer,
stale state, denied read and duplicate copy controls were all refused with the
expected codes.

The fix-verification run passed on the first attempt (symbol ratio 2.43×). The
earlier implementation campaign produced a valid timing miss and one passing
identical rerun (symbol ratios 3.19× and 2.58×); both of those candidate-bound
receipts were retained in the same external private receipt directory.

This is internal development evidence on the recorded host; it is not provider
billing, independent evaluation, broad-use readiness or release certification.

## Security and logging

Records omit absolute roots, device/inode, Git routes and V2 symbol IDs. Paths,
labels and values are bounded, control-free and filtered by the existing
credential canary. Logs contain stable codes, counts and local timings only,
never source bodies, rejected values, absolute paths, hashes or ADR prose.

## See also

- `docs/context-retrieval.md`
- `docs/code-index.md`
- `docs/context-cache.md`
- `.ai-factory/adr/ADR-004-context-isolation-and-state.md`
