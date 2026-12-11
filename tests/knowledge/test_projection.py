"""Scoped projection, identity continuity and admission refusal tests."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from lean_weave.config.models import ContextConfig
from lean_weave.context.models import SymbolKind
from lean_weave.context.python_index import (
    PythonFacts,
    extract_python_facts,
)
from lean_weave.context.repository import FileSnapshot, Repository, _StrictScanner
from lean_weave.knowledge.contracts import (
    KnowledgeError,
    SourceEvidence,
    SourceSpan,
)
from lean_weave.knowledge.projection import (
    KnowledgeSelector,
    project_record,
)


def write_tree(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")


def make_repo(
    root: Path,
    files: dict[str, str],
    *,
    config: ContextConfig | None = None,
    protected: tuple[str, ...] = (),
) -> Repository:
    write_tree(root, files)
    return Repository(
        root=root,
        config=config,
        strict_source=True,
        protected_paths=protected,
    )


def file_paths(*paths: str) -> tuple[str, ...]:
    return tuple(paths)


def symbol_selector(
    path: str,
    text: str,
    name: str,
    kind: SymbolKind,
) -> KnowledgeSelector:
    facts = extract_python_facts(FileSnapshot(path, text, "sha256:" + "0" * 64, len(text)))
    matches = [item for item in facts.definitions if item.local_name == name and item.kind == kind]
    assert len(matches) == 1
    return KnowledgeSelector(
        path=path,
        local_name=name,
        symbol_kind=kind,
        definition_start_line=matches[0].start_line,
    )


SOURCE = "def run(value: int) -> int:\n    return value + 1\n"
OTHER = "value = 1\n"


def test_file_projection(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": SOURCE, "tests/test_mod.py": OTHER})
    record = project_record(
        repo,
        KnowledgeSelector(path="src/pkg/mod.py"),
        source_paths=file_paths("src/pkg/mod.py", "tests/test_mod.py"),
    )
    assert record.state == "verified"
    assert record.subject.kind == "file"
    assert record.evidence[0].kind == "source"
    assert record.evidence[0].span == SourceSpan(start_line=1, end_line=2)
    assert record.claims == ()
    assert record.scope_key and record.scope_revision


def test_test_paths_are_test_evidence(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"tests/test_mod.py": OTHER})
    record = project_record(
        repo,
        KnowledgeSelector(path="tests/test_mod.py"),
        source_paths=file_paths("tests/test_mod.py"),
    )
    assert isinstance(record.evidence[0], SourceEvidence)
    assert record.evidence[0].kind == "test"


def test_pyi_projection(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.pyi": "def run(value: int) -> int: ...\n"})
    selector = symbol_selector(
        "src/pkg/mod.pyi",
        "def run(value: int) -> int: ...\n",
        "run",
        SymbolKind.FUNCTION,
    )
    record = project_record(
        repo, selector, source_paths=file_paths("src/pkg/mod.pyi")
    )
    assert record.claims[0].value == "def run(value: int) -> int"


def test_empty_file_has_null_span(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/empty.py": ""})
    record = project_record(
        repo,
        KnowledgeSelector(path="src/pkg/empty.py"),
        source_paths=file_paths("src/pkg/empty.py"),
    )
    assert record.evidence[0].span is None


def test_byte_identical_rename_retains_file_id(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/a.py": SOURCE})
    before = project_record(
        repo,
        KnowledgeSelector(path="src/pkg/a.py"),
        source_paths=file_paths("src/pkg/a.py"),
    )
    (tmp_path / "src/pkg/a.py").rename(tmp_path / "src/pkg/b.py")
    repo.refresh()
    after = project_record(
        repo,
        KnowledgeSelector(path="src/pkg/b.py"),
        source_paths=file_paths("src/pkg/b.py"),
    )
    assert before.record_id == after.record_id
    assert before.scope_revision != after.scope_revision

    other_root = tmp_path / "other"
    other = make_repo(other_root, {"src/pkg/b.py": SOURCE})
    elsewhere = project_record(
        other,
        KnowledgeSelector(path="src/pkg/b.py"),
        source_paths=file_paths("src/pkg/b.py"),
    )
    assert elsewhere.record_id != after.record_id


def test_copy_conflict_is_refused(tmp_path: Path) -> None:
    repo = make_repo(
        tmp_path,
        {"src/pkg/a.py": SOURCE, "src/pkg/b.py": SOURCE},
    )
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            KnowledgeSelector(path="src/pkg/a.py"),
            source_paths=file_paths("src/pkg/a.py", "src/pkg/b.py"),
        )
    assert error.value.code == "identity_conflict"


def test_exact_symbol_span_move_retains_symbol_id(tmp_path: Path) -> None:
    body = "def run(value: int) -> int:\n    return value + 1\n"
    repo = make_repo(tmp_path, {"src/pkg/a.py": body})
    before = project_record(
        repo,
        symbol_selector("src/pkg/a.py", body, "run", SymbolKind.FUNCTION),
        source_paths=file_paths("src/pkg/a.py"),
    )
    (tmp_path / "src/pkg/a.py").unlink()
    write_tree(tmp_path, {"src/pkg/b.py": "# moved\n\n" + body})
    repo.refresh()
    after = project_record(
        repo,
        symbol_selector("src/pkg/b.py", "# moved\n\n" + body, "run", SymbolKind.FUNCTION),
        source_paths=file_paths("src/pkg/b.py"),
    )
    assert before.subject.symbol_id == after.subject.symbol_id
    assert before.subject.file_id != after.subject.file_id

    other_root = tmp_path / "other"
    other = make_repo(other_root, {"src/pkg/b.py": "# moved\n\n" + body})
    elsewhere = project_record(
        other,
        symbol_selector("src/pkg/b.py", "# moved\n\n" + body, "run", SymbolKind.FUNCTION),
        source_paths=file_paths("src/pkg/b.py"),
    )
    assert elsewhere.subject.symbol_id != after.subject.symbol_id


def test_local_name_and_kind_change_symbol_id(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": SOURCE})
    run = project_record(
        repo,
        symbol_selector("src/pkg/mod.py", SOURCE, "run", SymbolKind.FUNCTION),
        source_paths=file_paths("src/pkg/mod.py"),
    )
    repo.refresh()
    renamed = SOURCE.replace("run", "walk")
    write_tree(tmp_path, {"src/pkg/mod.py": renamed})
    repo.refresh()
    walk = project_record(
        repo,
        symbol_selector("src/pkg/mod.py", renamed, "walk", SymbolKind.FUNCTION),
        source_paths=file_paths("src/pkg/mod.py"),
    )
    assert run.record_id != walk.record_id


def test_newline_drift_changes_file_id_but_not_symbol_id(tmp_path: Path) -> None:
    lf_root = tmp_path / "lf"
    crlf_root = tmp_path / "crlf"
    lf = make_repo(lf_root, {"src/pkg/mod.py": SOURCE})
    crlf = make_repo(crlf_root, {"src/pkg/mod.py": SOURCE.replace("\n", "\r\n")})
    lf_file = project_record(
        lf,
        KnowledgeSelector(path="src/pkg/mod.py"),
        source_paths=file_paths("src/pkg/mod.py"),
    )
    crlf_file = project_record(
        crlf,
        KnowledgeSelector(path="src/pkg/mod.py"),
        source_paths=file_paths("src/pkg/mod.py"),
    )
    assert lf_file.evidence[0].source_digest == crlf_file.evidence[0].source_digest
    assert lf_file.evidence[0].raw_revision != crlf_file.evidence[0].raw_revision
    assert lf_file.record_id != crlf_file.record_id


def test_unrelated_source_change_keeps_identity(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": SOURCE, "src/pkg/other.py": OTHER})
    first = project_record(
        repo,
        KnowledgeSelector(path="src/pkg/mod.py"),
        source_paths=file_paths("src/pkg/mod.py", "src/pkg/other.py"),
    )
    repo.refresh()
    write_tree(tmp_path, {"src/pkg/other.py": "value = 2\n"})
    repo.refresh()
    second = project_record(
        repo,
        KnowledgeSelector(path="src/pkg/mod.py"),
        source_paths=file_paths("src/pkg/mod.py", "src/pkg/other.py"),
    )
    assert first.record_id == second.record_id
    assert first.scope_revision != second.scope_revision


def test_duplicate_symbol_definitions_conflict(tmp_path: Path) -> None:
    text = SOURCE + "\n" + SOURCE
    repo = make_repo(tmp_path, {"src/pkg/mod.py": text})
    facts = extract_python_facts(FileSnapshot("src/pkg/mod.py", text, "sha256:" + "0" * 64, len(text)))
    matches = [item for item in facts.definitions if item.local_name == "run"]
    assert len(matches) == 2
    selector = KnowledgeSelector(
        path="src/pkg/mod.py",
        local_name="run",
        symbol_kind=SymbolKind.FUNCTION,
        definition_start_line=matches[0].start_line,
    )
    with pytest.raises(KnowledgeError) as error:
        project_record(repo, selector, source_paths=file_paths("src/pkg/mod.py"))
    assert error.value.code == "identity_conflict"


def test_symbol_selector_must_be_complete() -> None:
    with pytest.raises(KnowledgeError) as error:
        KnowledgeSelector(path="src/pkg/mod.py", local_name="run")
    assert error.value.code == "invalid_input"


def test_scope_path_rules(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": SOURCE, "docs/readme.py": SOURCE})
    for paths in (
        ("../mod.py",),
        ("/src/pkg/mod.py",),
        ("docs/readme.py",),
        ("src/pkg/mod.txt",),
        (),
    ):
        with pytest.raises(KnowledgeError) as error:
            project_record(
                repo,
                KnowledgeSelector(path="src/pkg/mod.py"),
                source_paths=paths,
            )
        assert error.value.code == "invalid_input"

    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            KnowledgeSelector(path="src/pkg/mod.py"),
            source_paths=tuple(f"src/pkg/f{index}.py" for index in range(65)),
        )
    assert error.value.code == "record_limit"


def test_selector_path_must_be_in_scope(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/a.py": SOURCE, "src/pkg/b.py": OTHER})
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            KnowledgeSelector(path="src/pkg/b.py"),
            source_paths=file_paths("src/pkg/a.py"),
        )
    assert error.value.code == "invalid_input"


def test_missing_from_scope_is_evidence_unknown(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": SOURCE})
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            KnowledgeSelector(path="src/pkg/mod.py"),
            source_paths=file_paths("src/pkg/mod.py", "src/pkg/missing.py"),
        )
    assert error.value.code == "evidence_unknown"


def test_secret_content_and_path_are_refused(tmp_path: Path) -> None:
    secret = 'TOKEN = "sk-' + "a" * 30 + '"\n'
    repo = make_repo(tmp_path, {"src/pkg/secret.py": secret})
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            KnowledgeSelector(path="src/pkg/secret.py"),
            source_paths=file_paths("src/pkg/secret.py"),
        )
    assert error.value.code == "evidence_unknown"

    with pytest.raises(KnowledgeError) as error:
        KnowledgeSelector(path="src/sk-" + "a" * 30 + ".py")
    assert error.value.code == "invalid_input"


def test_excluded_candidate_bodies_are_not_opened(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = make_repo(
        tmp_path,
        {
            ".gitignore": "src/pkg/ignored.py\n",
            "src/pkg/mod.py": SOURCE,
            "src/pkg/ignored.py": OTHER,
        },
    )
    opened: list[str] = []
    original = _StrictScanner._read_strict

    def spy(self, dir_fd, name, expected, rel):  # type: ignore[no-untyped-def]
        opened.append(rel)
        return original(self, dir_fd, name, expected, rel)

    monkeypatch.setattr(_StrictScanner, "_read_strict", spy)
    record = project_record(
        repo,
        KnowledgeSelector(path="src/pkg/mod.py"),
        source_paths=file_paths("src/pkg/mod.py"),
    )
    assert record.state == "verified"
    assert ".gitignore" in opened
    assert "src/pkg/mod.py" in opened
    assert "src/pkg/ignored.py" not in opened


def test_protected_path_is_refused(tmp_path: Path) -> None:
    repo = make_repo(
        tmp_path,
        {"src/pkg/mod.py": SOURCE, "src/pkg/protected.py": OTHER},
        protected=("src/pkg/protected.py",),
    )
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            KnowledgeSelector(path="src/pkg/protected.py"),
            source_paths=file_paths("src/pkg/mod.py", "src/pkg/protected.py"),
        )
    assert error.value.code == "evidence_unknown"


def test_symlink_and_hardlink_are_refused(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": SOURCE})
    link = tmp_path / "src/pkg/link.py"
    link.symlink_to(tmp_path / "src/pkg/mod.py")
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            KnowledgeSelector(path="src/pkg/link.py"),
            source_paths=file_paths("src/pkg/link.py"),
        )
    assert error.value.code in {"evidence_unknown", "invalid_input"}

    hard = tmp_path / "src/pkg/hard.py"
    os.link(tmp_path / "src/pkg/mod.py", hard)
    repo.refresh()
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            KnowledgeSelector(path="src/pkg/hard.py"),
            source_paths=file_paths("src/pkg/hard.py"),
        )
    assert error.value.code in {"evidence_unknown", "invalid_input"}


def test_read_filter_denial_is_refused(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": SOURCE})
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            KnowledgeSelector(path="src/pkg/mod.py"),
            source_paths=file_paths("src/pkg/mod.py"),
            read_filter=lambda path: False,
        )
    assert error.value.code == "evidence_unknown"


def test_incomplete_scan_is_scope_unavailable(tmp_path: Path) -> None:
    repo = make_repo(
        tmp_path,
        {"src/pkg/mod.py": SOURCE, "src/pkg/other.py": OTHER},
        config=ContextConfig(visited_entries_max=1),
    )
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            KnowledgeSelector(path="src/pkg/mod.py"),
            source_paths=file_paths("src/pkg/mod.py", "src/pkg/other.py"),
        )
    assert error.value.code == "scope_unavailable"


def test_prescan_limit_is_refused(tmp_path: Path) -> None:
    repo = make_repo(
        tmp_path,
        {"src/pkg/mod.py": SOURCE},
        config=ContextConfig(candidate_bytes_max=131_073),
    )
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            KnowledgeSelector(path="src/pkg/mod.py"),
            source_paths=file_paths("src/pkg/mod.py"),
        )
    assert error.value.code == "record_limit"


def test_postscan_scope_byte_cap_is_refused(tmp_path: Path) -> None:
    body = "# " + "x" * 129_000 + "\n"
    files = {f"src/pkg/f{index}.py": body for index in range(17)}
    repo = make_repo(tmp_path, files)
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            KnowledgeSelector(path="src/pkg/f0.py"),
            source_paths=tuple(sorted(files)),
        )
    assert error.value.code == "record_limit"


def test_parse_resource_refusal(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": SOURCE})

    def parse_limit(_snapshot: FileSnapshot) -> PythonFacts:
        return PythonFacts(status="parse_limit")

    monkeypatch.setattr(
        "lean_weave.knowledge.projection.extract_python_facts", parse_limit
    )
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            symbol_selector("src/pkg/mod.py", SOURCE, "run", SymbolKind.FUNCTION),
            source_paths=file_paths("src/pkg/mod.py"),
        )
    assert error.value.code == "record_limit"


def test_syntax_error_is_evidence_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": SOURCE})

    def syntax(_snapshot: FileSnapshot) -> PythonFacts:
        return PythonFacts(status="syntax")

    monkeypatch.setattr(
        "lean_weave.knowledge.projection.extract_python_facts", syntax
    )
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            symbol_selector("src/pkg/mod.py", SOURCE, "run", SymbolKind.FUNCTION),
            source_paths=file_paths("src/pkg/mod.py"),
        )
    assert error.value.code == "evidence_unknown"


def test_decorated_definition_uses_v2_locator(tmp_path: Path) -> None:
    text = "def deco(func):\n    return func\n\n\n@deco\ndef run() -> int:\n    return 1\n"
    repo = make_repo(tmp_path, {"src/pkg/mod.py": text})
    selector = symbol_selector("src/pkg/mod.py", text, "run", SymbolKind.FUNCTION)
    record = project_record(
        repo, selector, source_paths=file_paths("src/pkg/mod.py")
    )
    assert record.claims[0].value == "def run() -> int"
    assert record.evidence[0].span is not None
    # The V2 locator begins at the decorator, not at the ``def`` line.
    assert record.evidence[0].span.start_line == selector.definition_start_line
    assert "deco" not in record.claims[0].value


def test_projects_real_resolve_checkout_definition(tmp_path: Path) -> None:
    source = Path("src/lean_weave/code_index/identity.py").read_text(encoding="utf-8")
    target = "src/lean_weave/code_index/identity.py"
    repo = make_repo(tmp_path, {target: source})
    selector = symbol_selector(target, source, "resolve_checkout", SymbolKind.FUNCTION)
    record = project_record(repo, selector, source_paths=file_paths(target))
    assert record.subject.local_name == "resolve_checkout"
    assert record.claims[0].value.startswith("def resolve_checkout(")
    assert record.evidence[0].path == target


def test_no_git_required(tmp_path: Path) -> None:
    assert not (tmp_path / ".git").exists()
    repo = make_repo(tmp_path, {"src/pkg/mod.py": SOURCE})
    record = project_record(
        repo,
        KnowledgeSelector(path="src/pkg/mod.py"),
        source_paths=file_paths("src/pkg/mod.py"),
    )
    assert record.state == "verified"


def test_symbol_selector_must_resolve_in_selected_path(tmp_path: Path) -> None:
    repo = make_repo(
        tmp_path,
        {
            "src/pkg/a.py": "line1 = 1\nline2 = 2\n",
            "src/pkg/b.py": SOURCE,
        },
    )
    selector = KnowledgeSelector(
        path="src/pkg/a.py",
        local_name="run",
        symbol_kind=SymbolKind.FUNCTION,
        definition_start_line=1,
    )
    with pytest.raises(KnowledgeError) as error:
        project_record(
            repo,
            selector,
            source_paths=file_paths("src/pkg/a.py", "src/pkg/b.py"),
        )
    assert error.value.code == "evidence_unknown"


def test_newline_drift_in_same_checkout_keeps_symbol_id(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": SOURCE})
    selector = symbol_selector("src/pkg/mod.py", SOURCE, "run", SymbolKind.FUNCTION)
    before = project_record(
        repo, selector, source_paths=file_paths("src/pkg/mod.py")
    )
    (tmp_path / "src/pkg/mod.py").write_bytes(
        SOURCE.replace("\n", "\r\n").encode("utf-8")
    )
    repo.refresh()
    after = project_record(
        repo, selector, source_paths=file_paths("src/pkg/mod.py")
    )
    assert before.subject.file_id != after.subject.file_id
    assert before.subject.symbol_id == after.subject.symbol_id
    assert before.record_id == after.record_id


def test_oversized_symbol_label_is_record_limit(tmp_path: Path) -> None:
    name = "f" * 300
    text = f"def {name}():\n    return 1\n"
    repo = make_repo(tmp_path, {"src/pkg/mod.py": text})
    selector = KnowledgeSelector(
        path="src/pkg/mod.py",
        local_name=name,
        symbol_kind=SymbolKind.FUNCTION,
        definition_start_line=1,
    )
    with pytest.raises(KnowledgeError) as error:
        project_record(repo, selector, source_paths=file_paths("src/pkg/mod.py"))
    assert error.value.code == "record_limit"
