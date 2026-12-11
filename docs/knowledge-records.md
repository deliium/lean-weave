# Knowledge records

`lean_weave.knowledge` is a small, opt-in Python-only interchange surface for
verified source declarations. It derives disposable records from the existing
strict retrieval scan and AST extractor. It is **not** a second source of truth,
a persistent store, a retrieval ranker, a prompt path, or a workflow authority.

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
- A future cache consumer would additionally require a new artifact kind/codec,
  a checkout-local key spanning schema/extractor/policy/evidence, fresh reproof,
  bounded retention, no stored authority, and no peer sharing.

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
