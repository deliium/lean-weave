"""Retrieval-hit compatibility and fail-closed reproof tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from benchmarks.offline import (
    ScriptedTransport,
    bind_feature_session,
    install_gateway_transport,
    invoke_cli,
    parse_view,
    prepare_case,
    success_script,
)
from lean_weave.context.models import SymbolKind, content_digest, iter_lines
from lean_weave.context.python_index import extract_python_facts
from lean_weave.context.repository import FileSnapshot, Repository, SourceScan
from lean_weave.context.retrieval_models import RetrievalHit, RetrievalRequest, RetrievalResult
from lean_weave.context.retriever import ContextRetriever
from lean_weave.knowledge.contracts import (
    KnowledgeClaim,
    KnowledgeError,
    KnowledgeRecord,
    decode_record,
    encode_record,
)
from lean_weave.knowledge.projection import (
    KnowledgeSelector,
    project_hit,
    project_record,
    require_current,
)

IDENTITY = "src/lean_weave/code_index/identity.py"
DECORATED = "src/pkg/decorated.py"
PLAIN = "src/pkg/plain.py"
EMPTY = "src/pkg/empty.py"
TESTS = "tests/test_plain.py"

DECORATED_TEXT = (
    "def deco(func):\n"
    "    return func\n"
    "\n\n"
    "@deco\n"
    "def decorated_run() -> int:\n"
    "    return 1\n"
)
PLAIN_TEXT = "value = 1\n"
TEST_TEXT = "def test_value() -> None:\n    assert True\n"


def write_tree(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def make_repo(root: Path, files: dict[str, str]) -> Repository:
    write_tree(root, files)
    return Repository(root=root, strict_source=True)


def fixture_files() -> dict[str, str]:
    source = Path("src/lean_weave/code_index/identity.py").read_text(encoding="utf-8")
    return {
        IDENTITY: source,
        DECORATED: DECORATED_TEXT,
        PLAIN: PLAIN_TEXT,
        EMPTY: "",
        TESTS: TEST_TEXT,
    }


def paths() -> tuple[str, ...]:
    return (IDENTITY, DECORATED, PLAIN, EMPTY, TESTS)


def retrieve(repo: Repository, query: str, *, kind: str = "all") -> RetrievalResult:
    return ContextRetriever(repo).retrieve(
        RetrievalRequest(query=query, kind=kind, top_k=20)
    )


def find_hit(result: RetrievalResult, path: str, *, kind: str) -> RetrievalHit:
    for hit in result.hits:
        if hit.path == path and hit.kind == kind:
            return hit
    raise AssertionError(f"missing {kind} hit for {path}")


def test_project_real_symbol_hit_and_reprove(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, fixture_files())
    result = retrieve(repo, "resolve_checkout", kind="symbol")
    snapshot = result.model_dump_json()
    hit = find_hit(result, IDENTITY, kind="symbol")
    assert hit.source_kind == "live_definition"

    record = project_hit(repo, hit, source_paths=paths())
    assert record.subject.kind == "symbol"
    assert record.subject.local_name == "resolve_checkout"
    assert record.claims[0].value.startswith("def resolve_checkout(")
    assert decode_record(encode_record(record)) == record

    fresh = require_current(repo, record, source_paths=paths())
    assert fresh == record
    assert result.model_dump_json() == snapshot


def test_absent_v2_symbol_id_is_ignored(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, fixture_files())
    hit = find_hit(retrieve(repo, "resolve_checkout", kind="symbol"), IDENTITY, kind="symbol")
    data = hit.model_dump(mode="python")
    data["symbol_id"] = None
    detached = RetrievalHit(**data)
    record = project_hit(repo, detached, source_paths=paths())
    assert record.subject.symbol_id
    assert record.subject.symbol_id != detached.symbol_id


def test_decorated_hit_projects_v2_locator(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, fixture_files())
    hit = find_hit(
        retrieve(repo, "decorated_run", kind="symbol"), DECORATED, kind="symbol"
    )
    facts = extract_python_facts(
        FileSnapshot(DECORATED, DECORATED_TEXT, content_digest(DECORATED_TEXT), len(DECORATED_TEXT))
    )
    fact = next(item for item in facts.definitions if item.local_name == "decorated_run")
    assert hit.definition_start_line == fact.start_line
    record = project_hit(repo, hit, source_paths=paths())
    assert record.claims[0].value == "def decorated_run() -> int"
    assert record.evidence[0].span is not None
    assert record.evidence[0].span.start_line == fact.start_line
    assert "deco" not in record.claims[0].value.replace("decorated_run", "")


def test_lexical_file_hit_projects_whole_file(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, fixture_files())
    result = retrieve(repo, "value", kind="file")
    hit = find_hit(result, PLAIN, kind="file")
    assert hit.source_kind in {"lexical_window", "file_head"}
    record = project_hit(repo, hit, source_paths=paths())
    assert record.subject.kind == "file"
    assert record.evidence[0].span is not None
    assert record.evidence[0].span.end_line == len(iter_lines(PLAIN_TEXT))
    assert record.claims == ()


def test_empty_file_hit(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, fixture_files())
    hit = RetrievalHit(
        kind="file",
        path=EMPTY,
        source_digest=content_digest(""),
        source_kind="empty_file",
        relevance_score=1,
        estimated_token_cost=0,
    )
    record = project_hit(repo, hit, source_paths=paths())
    assert record.evidence[0].span is None
    assert decode_record(encode_record(record)) == record


def test_empty_file_hit_rejects_nonempty_source(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, fixture_files())
    hit = RetrievalHit(
        kind="file",
        path=PLAIN,
        source_digest=content_digest(PLAIN_TEXT),
        source_kind="empty_file",
        relevance_score=1,
        estimated_token_cost=0,
    )
    with pytest.raises(KnowledgeError) as error:
        project_hit(repo, hit, source_paths=paths())
    assert error.value.code == "evidence_stale"


def test_invalid_hit_variants(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, fixture_files())
    digest = content_digest(PLAIN_TEXT)
    invalid = [
        RetrievalHit(
            kind="file",
            path=PLAIN,
            source_digest=digest,
            source_kind="indexed_definition",
            relevance_score=1,
            estimated_token_cost=0,
            start_line=1,
            end_line=1,
        ),
        RetrievalHit(
            kind="file",
            path=PLAIN,
            source_digest=digest,
            source_kind="lexical_window",
            relevance_score=1,
            estimated_token_cost=0,
            start_line=0,
            end_line=0,
        ),
        RetrievalHit(
            kind="symbol",
            path=PLAIN,
            source_digest=digest,
            source_kind="live_definition",
            relevance_score=1,
            estimated_token_cost=0,
            definition_start_line=1,
            start_line=1,
            end_line=1,
        ),
        RetrievalHit(
            kind="symbol",
            path=PLAIN,
            source_digest="not-a-digest",
            source_kind="live_definition",
            relevance_score=1,
            estimated_token_cost=0,
            qualified_name="plain.value",
            definition_start_line=1,
            start_line=1,
            end_line=1,
        ),
    ]
    for hit in invalid:
        with pytest.raises(KnowledgeError) as error:
            project_hit(repo, hit, source_paths=paths())
        assert error.value.code == "invalid_input"


def test_old_hit_after_edit_is_stale(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, fixture_files())
    hit = find_hit(retrieve(repo, "resolve_checkout", kind="symbol"), IDENTITY, kind="symbol")
    write_tree(tmp_path, {IDENTITY: Path("src/lean_weave/code_index/identity.py").read_text() + "\n# edit\n"})
    repo.refresh()
    with pytest.raises(KnowledgeError) as error:
        project_hit(repo, hit, source_paths=paths())
    assert error.value.code == "evidence_stale"


def test_old_hit_after_rename_is_unknown(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, fixture_files())
    hit = find_hit(retrieve(repo, "resolve_checkout", kind="symbol"), IDENTITY, kind="symbol")
    renamed = "src/lean_weave/code_index/identity_moved.py"
    (tmp_path / IDENTITY).rename(tmp_path / renamed)
    repo.refresh()
    with pytest.raises(KnowledgeError) as error:
        project_hit(repo, hit, source_paths=(renamed, DECORATED, PLAIN, EMPTY, TESTS))
    assert error.value.code == "evidence_unknown"


def test_raw_only_edit_keeps_hit_but_stales_record(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {PLAIN: PLAIN_TEXT})
    hit = find_hit(retrieve(repo, "value", kind="file"), PLAIN, kind="file")
    record = project_hit(repo, hit, source_paths=(PLAIN,))
    write_tree(tmp_path, {PLAIN: PLAIN_TEXT.replace("\n", "\r\n")})
    repo.refresh()

    fresh = project_hit(repo, hit, source_paths=(PLAIN,))
    assert fresh.evidence[0].source_digest == record.evidence[0].source_digest
    assert fresh.evidence[0].raw_revision != record.evidence[0].raw_revision

    with pytest.raises(KnowledgeError) as error:
        require_current(repo, record, source_paths=(PLAIN,))
    assert error.value.code == "evidence_stale"


def test_forged_signature_is_unknown(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {PLAIN: "def run() -> int:\n    return 1\n"})
    result = retrieve(repo, "run", kind="symbol")
    hit = find_hit(result, PLAIN, kind="symbol")
    record = project_hit(repo, hit, source_paths=(PLAIN,))
    forged = KnowledgeRecord(
        schema_version=1,
        scope_key=record.scope_key,
        scope_revision=record.scope_revision,
        record_id=record.record_id,
        subject=record.subject,
        evidence=record.evidence,
        claims=(
            KnowledgeClaim(
                kind="declared_signature",
                value="def run() -> str",
                evidence_indices=(0,),
                state="verified",
            ),
        ),
        state="verified",
    )
    with pytest.raises(KnowledgeError) as error:
        require_current(repo, forged, source_paths=(PLAIN,))
    assert error.value.code == "evidence_unknown"


def test_forged_pointer_is_stale(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {PLAIN: "def run() -> int:\n    return 1\n"})
    hit = find_hit(retrieve(repo, "run", kind="symbol"), PLAIN, kind="symbol")
    record = project_hit(repo, hit, source_paths=(PLAIN,))
    evidence = record.evidence[0]
    forged_evidence = evidence.model_copy(
        update={"source_digest": "sha256:" + "9" * 64}
    )
    forged = KnowledgeRecord(
        schema_version=1,
        scope_key=record.scope_key,
        scope_revision=record.scope_revision,
        record_id=record.record_id,
        subject=record.subject,
        evidence=(forged_evidence,),
        claims=record.claims,
        state="verified",
    )
    with pytest.raises(KnowledgeError) as error:
        require_current(repo, forged, source_paths=(PLAIN,))
    assert error.value.code == "evidence_stale"


def test_inferred_and_stale_states_are_refused(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {PLAIN: PLAIN_TEXT})
    record = project_record(
        repo, KnowledgeSelector(path=PLAIN), source_paths=(PLAIN,)
    )
    inferred = KnowledgeRecord(
        schema_version=1,
        scope_key=record.scope_key,
        scope_revision=record.scope_revision,
        record_id=record.record_id,
        subject=record.subject,
        evidence=record.evidence,
        claims=(),
        state="inferred",
    )
    with pytest.raises(KnowledgeError) as error:
        require_current(repo, inferred, source_paths=(PLAIN,))
    assert error.value.code == "evidence_unknown"

    stale = KnowledgeRecord(
        schema_version=1,
        scope_key=record.scope_key,
        scope_revision=record.scope_revision,
        record_id=record.record_id,
        subject=record.subject,
        evidence=record.evidence,
        claims=(),
        state="stale",
    )
    with pytest.raises(KnowledgeError) as error:
        require_current(repo, stale, source_paths=(PLAIN,))
    assert error.value.code == "evidence_stale"


def test_changed_caller_filter_is_unknown(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {PLAIN: PLAIN_TEXT})
    record = project_record(
        repo, KnowledgeSelector(path=PLAIN), source_paths=(PLAIN,)
    )
    with pytest.raises(KnowledgeError) as error:
        require_current(
            repo, record, source_paths=(PLAIN,), read_filter=lambda path: False
        )
    assert error.value.code == "evidence_unknown"


def test_changed_checkout_is_unavailable(tmp_path: Path) -> None:
    first = make_repo(tmp_path / "first", {PLAIN: PLAIN_TEXT})
    second = make_repo(tmp_path / "second", {PLAIN: PLAIN_TEXT})
    record = project_record(
        first, KnowledgeSelector(path=PLAIN), source_paths=(PLAIN,)
    )
    with pytest.raises(KnowledgeError) as error:
        require_current(second, record, source_paths=(PLAIN,))
    assert error.value.code == "scope_unavailable"


def test_changed_scope_is_stale(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {PLAIN: PLAIN_TEXT, TESTS: TEST_TEXT})
    record = project_record(
        repo, KnowledgeSelector(path=PLAIN), source_paths=(PLAIN,)
    )
    with pytest.raises(KnowledgeError) as error:
        require_current(repo, record, source_paths=(PLAIN, TESTS))
    assert error.value.code == "evidence_stale"


def test_final_witness_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = make_repo(tmp_path, {PLAIN: "def run() -> int:\n    return 1\n"})
    result = retrieve(repo, "run", kind="symbol")
    hit = find_hit(result, PLAIN, kind="symbol")
    record = project_hit(repo, hit, source_paths=(PLAIN,))

    monkeypatch.setattr(SourceScan, "revalidate", lambda self: False)
    with pytest.raises(KnowledgeError) as error:
        require_current(repo, record, source_paths=(PLAIN,))
    assert error.value.code == "scope_unavailable"


def test_symbol_locator_without_live_definition_is_unknown(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {PLAIN: PLAIN_TEXT})
    hit = RetrievalHit(
        kind="symbol",
        path=PLAIN,
        source_digest=content_digest(PLAIN_TEXT),
        source_kind="live_definition",
        relevance_score=1,
        estimated_token_cost=0,
        qualified_name="plain.value",
        definition_start_line=1,
        start_line=1,
        end_line=1,
    )
    with pytest.raises(KnowledgeError) as error:
        project_hit(repo, hit, source_paths=(PLAIN,))
    assert error.value.code == "evidence_unknown"


def test_symbol_kind_is_reused_from_context_models() -> None:
    selector = KnowledgeSelector(
        path=PLAIN,
        local_name="run",
        symbol_kind=SymbolKind.FUNCTION,
        definition_start_line=1,
    )
    assert selector.symbol_kind is SymbolKind.FUNCTION


def test_default_and_opt_in_workflows_never_invoke_projection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("knowledge projection was invoked by a workflow path")

    monkeypatch.setattr(
        "lean_weave.knowledge.projection.project_record", forbidden
    )
    monkeypatch.setattr("lean_weave.knowledge.projection.require_current", forbidden)
    monkeypatch.setattr("lean_weave.knowledge.projection.project_hit", forbidden)
    monkeypatch.setattr(
        "lean_weave.knowledge.extraction.extract_evidence", forbidden
    )
    monkeypatch.setattr(
        "lean_weave.knowledge.store.KnowledgeStore.__init__", forbidden
    )
    monkeypatch.setattr(
        "lean_weave.knowledge.store.KnowledgeStore.query", forbidden
    )
    monkeypatch.setattr(
        "lean_weave.knowledge.store.KnowledgeStore.refresh", forbidden
    )
    monkeypatch.setattr(
        "lean_weave.knowledge.store.KnowledgeStore.prune", forbidden
    )
    monkeypatch.setattr(
        "lean_weave.knowledge.store.knowledge_store_location", forbidden
    )
    monkeypatch.setattr(
        "lean_weave.knowledge._sqlite_store.acquire_lease", forbidden
    )

    from lean_weave.context.packer import ContextPacker

    original = ContextPacker.open_scoped

    def spy(self, request, **kwargs):  # type: ignore[no-untyped-def]
        result, outcome, session = original(self, request, **kwargs)
        if request.level == "l1" and result.status == "ready" and result.pack is not None:
            observed.append(result.pack.dependency_coverage is not None)
        return result, outcome, session

    observed: list[bool] = []
    monkeypatch.setattr(ContextPacker, "open_scoped", spy)

    arms = [
        ("v1", None, None),
        ("v2", "v2", None),
        ("v2dep", "v2", {"dependency_coverage": {"enabled": True}}),
    ]
    seen: dict[str, list[bool]] = {}
    for mode, context_mode, context_extra in arms:
        observed.clear()
        case = prepare_case(
            "single_file_feature",
            tmp_path / mode,
            context_mode=context_mode,
            context_extra=context_extra,
        )
        transport = ScriptedTransport(success_script(case.manifest, case.shadow))
        install_gateway_transport(monkeypatch, transport)
        bind_feature_session(monkeypatch, case.origin)
        result = invoke_cli(
            "--config",
            str(case.config_path),
            "feature",
            case.manifest.request,
            "--auto",
        )
        assert result.exit_code == 0, result.stdout + result.stderr
        assert parse_view(result.stdout)["status"] == "success"
        seen[mode] = list(observed)

    assert seen["v1"] == []
    assert seen["v2"]
    assert not any(seen["v2"])
    assert seen["v2dep"]
    assert any(seen["v2dep"])
