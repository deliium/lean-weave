"""Bounded extraction of syntax evidence and static relations."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

from lean_weave.config.models import ContextConfig
from lean_weave.context.dependency_coverage import (
    RELATION_SAME_FILE,
    DependencyLink,
    DependencyRef,
    DiscoveryResult,
    ProofGroup,
)
from lean_weave.context.models import SymbolKind, iter_lines
from lean_weave.context.repository import Repository, SourceScan, _StrictScanner
from lean_weave.knowledge.contracts import (
    KnowledgeError,
    SourceEvidence,
    span_sha256,
)
from lean_weave.knowledge.extraction import (
    EvidenceBatch,
    EvidenceObservation,
    extract_evidence,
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


def pointers(batch: EvidenceBatch) -> dict[int, tuple[str, int | None, int | None]]:
    return {
        index: (
            item.path,
            None if item.span is None else item.span.start_line,
            None if item.span is None else item.span.end_line,
        )
        for index, item in enumerate(batch.evidence)
    }


def kinds(batch: EvidenceBatch, kind: str) -> list[EvidenceObservation]:
    return [item for item in batch.observations if item.kind == kind]


def values(batch: EvidenceBatch, kind: str) -> set[str]:
    return {item.value for item in kinds(batch, kind) if item.value is not None}


def qualified(batch: EvidenceBatch) -> set[str]:
    return {
        item.qualified_name
        for item in kinds(batch, "declared_signature")
        if item.qualified_name is not None
    }


def source_text() -> dict[str, str]:
    return {
        "src/pkg/__init__.py": "",
        "src/pkg/widgets.py": (
            "class Widget:\n"
            "    def render(self) -> str:\n"
            '        return "w"\n'
        ),
        "src/pkg/constants.py": "NAME = 1\n",
        "src/pkg/entry.py": (
            "from pkg.widgets import Widget as W\n"
            "from pkg import constants\n\n"
            "class Runner:\n"
            "    def run(self) -> str:\n"
            "        return W().render() + str(constants.NAME)\n\n"
            "def run() -> str:\n"
            "    return Runner().run()\n"
        ),
        "tests/test_widgets.py": (
            "from pkg.entry import run\n"
            "from pkg.widgets import Widget\n\n"
            "def test_run() -> None:\n"
            "    assert run()\n\n"
            "class TestWidget:\n"
            "    def test_run(self) -> None:\n"
            "        assert run()\n"
        ),
        "tests/conftest.py": "import pytest\n",
    }


def entry_paths() -> tuple[str, ...]:
    return (
        "src/pkg/entry.py",
        "src/pkg/widgets.py",
        "src/pkg/constants.py",
        "src/pkg/__init__.py",
    )


def test_file_anchors_and_pointer_digests(tmp_path: Path) -> None:
    files = {
        "src/pkg/a.py": "def run() -> int:\n    return 1\n",
        "src/pkg/empty.py": "",
        "tests/test_a.py": "def test_run() -> None:\n    assert True\n",
    }
    repo = make_repo(tmp_path, files)
    batch = extract_evidence(
        repo,
        source_paths=("tests/test_a.py", "src/pkg/empty.py", "src/pkg/a.py"),
        entry_paths=("src/pkg/a.py",),
    )
    assert batch.entry_paths == ("src/pkg/a.py",)
    assert tuple(item.path for item in batch.evidence) == tuple(
        sorted(item.path for item in batch.evidence)
    )
    anchors = kinds(batch, "file_anchor")
    assert {pointers(batch)[item.origin][0] for item in anchors} == set(files)
    spans = pointers(batch)
    for item in batch.evidence:
        assert isinstance(item, SourceEvidence)
        if item.span is not None:
            lines = iter_lines(files[item.path])
            assert item.span.end_line <= len(lines)
            assert item.span_sha256 == span_sha256(files[item.path], item.span)
    assert spans[anchors[0].origin][1] in {None, 1}
    assert batch.scope_key and batch.scope_revision


def test_invalid_inputs_are_refused(tmp_path: Path) -> None:
    files = {"src/pkg/a.py": "def run() -> None:\n    return None\n"}
    repo = make_repo(tmp_path, files)
    cases = [
        {"source_paths": ["src/pkg/a.py"], "entry_paths": ("src/pkg/a.py",)},
        {"source_paths": "src/pkg/a.py", "entry_paths": ("src/pkg/a.py",)},
        {
            "source_paths": ("src/pkg/a.py", "src/pkg/a.py"),
            "entry_paths": ("src/pkg/a.py",),
        },
        {"source_paths": ("src/pkg/a.py",), "entry_paths": ("src/pkg/b.py",)},
        {"source_paths": ("../a.py",), "entry_paths": ("../a.py",)},
        {"source_paths": ("docs/readme.py",), "entry_paths": ("docs/readme.py",)},
        {"source_paths": (), "entry_paths": ()},
    ]
    for kwargs in cases:
        with pytest.raises(KnowledgeError) as error:
            extract_evidence(repo, **kwargs)
        assert error.value.code == "invalid_input"

    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            repo,
            source_paths=tuple(f"src/pkg/f{index}.py" for index in range(65)),
            entry_paths=("src/pkg/f0.py",),
        )
    assert error.value.code == "record_limit"


def test_excluded_body_is_not_opened(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = make_repo(
        tmp_path,
        {
            ".gitignore": "src/pkg/ignored.py\n",
            "src/pkg/mod.py": "def run() -> None:\n    return None\n",
            "src/pkg/ignored.py": "def hidden() -> None:\n    return None\n",
        },
    )
    opened: list[str] = []
    original = _StrictScanner._read_strict

    def spy(self, dir_fd, name, expected, rel):  # type: ignore[no-untyped-def]
        opened.append(rel)
        return original(self, dir_fd, name, expected, rel)

    monkeypatch.setattr(_StrictScanner, "_read_strict", spy)
    batch = extract_evidence(
        repo,
        source_paths=("src/pkg/mod.py",),
        entry_paths=("src/pkg/mod.py",),
    )
    assert "src/pkg/mod.py" in opened
    assert "src/pkg/ignored.py" not in opened
    assert batch.observations


def test_symlink_and_protected_paths_are_refused(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": "value = 1\n"})
    link = tmp_path / "src/pkg/link.py"
    link.symlink_to(tmp_path / "src/pkg/mod.py")
    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            repo,
            source_paths=("src/pkg/link.py",),
            entry_paths=("src/pkg/link.py",),
        )
    assert error.value.code in {"evidence_unknown", "invalid_input"}

    protected = make_repo(
        tmp_path / "protected",
        {"src/pkg/mod.py": "value = 1\n"},
        protected=("src/pkg/mod.py",),
    )
    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            protected,
            source_paths=("src/pkg/mod.py",),
            entry_paths=("src/pkg/mod.py",),
        )
    assert error.value.code == "evidence_unknown"


def test_read_filter_initial_denial_and_final_revocation(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": "def run() -> None:\n    return None\n"})
    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            repo,
            source_paths=("src/pkg/mod.py",),
            entry_paths=("src/pkg/mod.py",),
            read_filter=lambda _path: False,
        )
    assert error.value.code == "evidence_unknown"

    allowed = extract_evidence(
        repo,
        source_paths=("src/pkg/mod.py",),
        entry_paths=("src/pkg/mod.py",),
        read_filter=lambda _path: True,
    )
    assert allowed.observations

    calls = {"count": 0}

    def revoke(_path: str) -> bool:
        calls["count"] += 1
        return calls["count"] == 1

    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            repo,
            source_paths=("src/pkg/mod.py",),
            entry_paths=("src/pkg/mod.py",),
            read_filter=revoke,
        )
    assert error.value.code == "scope_unavailable"


def test_read_filter_failures_do_not_leak(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": "value = 1\n"})

    def raising(_path: str) -> bool:
        raise RuntimeError("secret detail")

    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            repo,
            source_paths=("src/pkg/mod.py",),
            entry_paths=("src/pkg/mod.py",),
            read_filter=raising,
        )
    assert error.value.code == "scope_unavailable"
    assert "secret detail" not in str(error.value)

    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            repo,
            source_paths=("src/pkg/mod.py",),
            entry_paths=("src/pkg/mod.py",),
            read_filter=lambda _path: 1,  # type: ignore[return-value]
        )
    assert error.value.code == "scope_unavailable"

    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            repo,
            source_paths=("src/pkg/mod.py",),
            entry_paths=("src/pkg/mod.py",),
            read_filter=1,  # type: ignore[arg-type]
        )
    assert error.value.code == "invalid_input"


def test_final_witness_failure_is_scope_unavailable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = make_repo(tmp_path, {"src/pkg/mod.py": "value = 1\n"})
    monkeypatch.setattr(SourceScan, "revalidate", lambda self: False)
    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            repo,
            source_paths=("src/pkg/mod.py",),
            entry_paths=("src/pkg/mod.py",),
        )
    assert error.value.code == "scope_unavailable"


def test_empty_and_symbol_less_files_keep_anchors(tmp_path: Path) -> None:
    files = {
        "src/pkg/a.py": "",
        "src/pkg/b.py": "",
        "src/pkg/c.py": "VALUE = 1\n",
    }
    repo = make_repo(tmp_path, files)
    batch = extract_evidence(
        repo,
        source_paths=tuple(files),
        entry_paths=("src/pkg/c.py",),
    )
    span_by_path = {
        pointers(batch)[item.origin][0]: pointers(batch)[item.origin]
        for item in kinds(batch, "file_anchor")
    }
    assert span_by_path["src/pkg/a.py"][1:] == (None, None)
    assert span_by_path["src/pkg/b.py"][1:] == (None, None)
    assert span_by_path["src/pkg/c.py"][1:] == (1, 1)
    assert qualified(batch) == set()


def test_declarations_exports_and_nested_exclusion(tmp_path: Path) -> None:
    files = {
        "src/pkg/exports.py": (
            '__all__ = ["public", "_hidden", "Public", "reexported"]\n\n'
            "def public() -> None:\n"
            "    return None\n\n"
            "def _hidden() -> None:\n"
            "    return None\n\n"
            "def other() -> None:\n"
            "    def nested() -> None:\n"
            "        return None\n"
            "    return None\n\n"
            "class Public:\n"
            "    def visible(self) -> None:\n"
            "        return None\n\n"
            "    def _private(self) -> None:\n"
            "        return None\n\n"
            "reexported = public\n"
        )
    }
    repo = make_repo(tmp_path, files)
    batch = extract_evidence(
        repo,
        source_paths=tuple(files),
        entry_paths=("src/pkg/exports.py",),
    )
    assert qualified(batch) == {
        "pkg.exports.public",
        "pkg.exports._hidden",
        "pkg.exports.Public",
        "pkg.exports.Public.visible",
    }
    assert values(batch, "export_name") == {
        "public",
        "_hidden",
        "Public",
        "reexported",
    }
    assert kinds(batch, "export_name")[0].origin in pointers(batch)


def test_dynamic_export_list_is_unknown(tmp_path: Path) -> None:
    files = {
        "src/pkg/mod.py": (
            '__all__ = [name for name in ("a",)]\n\n'
            "def a() -> None:\n"
            "    return None\n"
        )
    }
    repo = make_repo(tmp_path, files)
    batch = extract_evidence(
        repo,
        source_paths=tuple(files),
        entry_paths=("src/pkg/mod.py",),
    )
    assert {item.code for item in batch.issues} >= {"export_list_unknown"}
    assert "pkg.mod.a" in qualified(batch)
    assert not kinds(batch, "export_name")


def test_raise_observations_and_unknown_targets(tmp_path: Path) -> None:
    files = {
        "src/pkg/mod.py": (
            "def named() -> None:\n"
            "    raise ValueError\n\n"
            "def qualified() -> None:\n"
            "    raise errors.CustomError\n\n"
            "def called() -> None:\n"
            "    raise ValueError()\n\n"
            "def dynamic(exc: object) -> None:\n"
            "    raise exc\n"
        )
    }
    repo = make_repo(tmp_path, files)
    batch = extract_evidence(
        repo,
        source_paths=tuple(files),
        entry_paths=("src/pkg/mod.py",),
    )
    assert values(batch, "raise_expression") == {
        "ValueError",
        "errors.CustomError",
        "exc",
    }
    assert not any(item.code == "raise_target_unknown" for item in batch.issues)


def test_multiline_header_and_symbol_less_module(tmp_path: Path) -> None:
    files = {
        "src/pkg/__init__.py": "",
        "src/pkg/constants.py": "NAME = 1\n",
        "src/pkg/entry.py": (
            "from pkg import constants\n"
            "from pkg.constants import (\n"
            "    NAME,\n"
            ")\n\n"
            "def value() -> int:\n"
            "    return constants.NAME\n"
        ),
    }
    repo = make_repo(tmp_path, files)
    batch = extract_evidence(
        repo,
        source_paths=tuple(files),
        entry_paths=("src/pkg/entry.py",),
    )
    header_spans = {
        pointers(batch)[item.origin][1:] for item in kinds(batch, "import_header")
    }
    assert (2, 4) in header_spans
    imports = kinds(batch, "static_import")
    assert imports
    target_paths = {pointers(batch)[item.target or 0][0] for item in imports}
    assert "src/pkg/constants.py" in target_paths
    # ``NAME`` is not an indexed definition, so the member import stays
    # unresolved rather than being promoted by spelling.
    assert any(item.code == "import_unresolved" for item in batch.issues)


def test_static_relations_and_test_associations(tmp_path: Path) -> None:
    files = source_text()
    repo = make_repo(tmp_path, files)
    batch = extract_evidence(
        repo,
        source_paths=tuple(sorted(files)),
        entry_paths=entry_paths(),
    )
    spans = pointers(batch)
    headers = {
        spans[item.origin][:3]
        for item in kinds(batch, "import_header")
    }
    assert ("src/pkg/entry.py", 1, 1) in headers
    assert ("tests/test_widgets.py", 1, 1) in headers
    assert ("tests/test_widgets.py", 2, 2) in headers

    imports = kinds(batch, "static_import")
    assert imports
    targets = {spans[item.target or 0][0] for item in imports if item.target is not None}
    assert "src/pkg/widgets.py" in targets
    assert "src/pkg/entry.py" in targets

    candidates = kinds(batch, "static_reference_candidate")
    assert any(item.value == "imported_definition" for item in candidates)
    assert any(item.value == "import_declaration" for item in candidates)

    associations = kinds(batch, "test_association")
    origins = {spans[item.origin][1:] for item in associations}
    assert origins == {(4, 5), (8, 9)}
    assert {spans[item.target or 0][1:] for item in associations} == {(8, 9)}
    assert all(spans[item.target or 0][0] == "src/pkg/entry.py" for item in associations)


def test_conditional_binding_and_depth_frontier(tmp_path: Path) -> None:
    files = {
        "src/pkg/__init__.py": "",
        "src/pkg/a.py": (
            "from pkg.b import B\n\n"
            "if TYPE_CHECKING:\n"
            "    from pkg.c import C\n\n"
            "def use() -> None:\n"
            "    B()\n"
            "    C()\n"
        ),
        "src/pkg/b.py": (
            "from pkg.c import C\n\n"
            "class B:\n"
            "    def make(self) -> None:\n"
            "        C()\n"
        ),
        "src/pkg/c.py": (
            "from pkg.d import D\n\n"
            "class C:\n"
            "    def make(self) -> None:\n"
            "        D()\n"
        ),
        "src/pkg/d.py": "class D:\n    pass\n",
    }
    repo = make_repo(tmp_path, files)
    batch = extract_evidence(
        repo,
        source_paths=tuple(files),
        entry_paths=("src/pkg/a.py", "src/pkg/b.py", "src/pkg/c.py", "src/pkg/d.py"),
    )
    codes = {item.code for item in batch.issues}
    assert "dependency_uncertain:conditional" in codes
    assert "dependency_uncertain:depth_boundary" in codes
    spans = pointers(batch)
    use_span = spans[
        next(
            item.origin
            for item in kinds(batch, "declared_signature")
            if item.qualified_name == "pkg.a.use"
        )
    ]
    assert use_span == ("src/pkg/a.py", 6, 8)
    assert all(
        not (
            spans[item.origin] == use_span
            and item.target is not None
            and spans[item.target][0] == "src/pkg/d.py"
        )
        for item in kinds(batch, "static_reference_candidate")
    )


def _association_spans(
    batch: EvidenceBatch,
) -> list[tuple[tuple[str, int | None, int | None], tuple[str, int | None, int | None] | None, int | None]]:
    spans = pointers(batch)
    return [
        (
            spans[item.origin],
            None if item.target is None else spans[item.target],
            item.line,
        )
        for item in kinds(batch, "test_association")
    ]


def test_fixture_edit_changes_revision_not_outcomes(tmp_path: Path) -> None:
    files = source_text()
    repo = make_repo(tmp_path, files)
    before = extract_evidence(
        repo,
        source_paths=tuple(sorted(files)),
        entry_paths=entry_paths(),
    )
    associations = _association_spans(before)
    assert associations

    write_tree(tmp_path, {"tests/conftest.py": "import pytest\n\n# fixture edit\n"})
    repo.refresh()
    after = extract_evidence(
        repo,
        source_paths=tuple(sorted(files)),
        entry_paths=entry_paths(),
    )
    assert after.scope_revision != before.scope_revision
    assert _association_spans(after) == associations
    assert not any(item.kind.endswith("outcome") for item in after.observations)


def test_test_negatives_and_binding_unknown(tmp_path: Path) -> None:
    files = {
        "src/pkg/mod.py": "def run() -> int:\n    return 1\n",
        "tests/test_mod.py": (
            "from pkg.mod import run\n\n"
            "def test_default(value=run) -> None:\n"
            "    assert value\n\n"
            "def test_nested() -> None:\n"
            "    def helper() -> None:\n"
            "        assert run()\n"
            "    helper()\n\n"
            "def test_shadowed() -> None:\n"
            "    assert run()\n"
            "    run = 1\n"
        ),
    }
    repo = make_repo(tmp_path, files)
    batch = extract_evidence(
        repo,
        source_paths=tuple(files),
        entry_paths=("src/pkg/mod.py",),
    )
    associations = kinds(batch, "test_association")
    origin_spans = {
        pointers(batch)[item.origin][1] for item in associations
    }
    # Only the shadowed body has a direct load; it fails the binding gate.
    assert not origin_spans
    assert any(item.code == "test_binding_unknown" for item in batch.issues)


def test_unicode_normalized_nomination(tmp_path: Path) -> None:
    files = {
        "src/pkg/mod.py": "def Klass() -> int:\n    return 1\n",
        "tests/test_mod.py": (
            "from pkg.mod import Klass\n\n"
            "def test_k() -> None:\n"
            "    assert Klass()\n"
        ),
    }
    repo = make_repo(tmp_path, files)
    batch = extract_evidence(
        repo,
        source_paths=tuple(files),
        entry_paths=("src/pkg/mod.py",),
    )
    assert any(item.kind == "test_association" for item in batch.observations)


def test_rename_and_raw_newline_drift_change_scope_revision(tmp_path: Path) -> None:
    files = {"src/pkg/mod.py": "def run() -> int:\n    return 1\n"}
    repo = make_repo(tmp_path, files)
    before = extract_evidence(
        repo,
        source_paths=("src/pkg/mod.py",),
        entry_paths=("src/pkg/mod.py",),
    )
    assert "pkg.mod.run" in qualified(before)

    write_tree(tmp_path, {"src/pkg/mod.py": "def walk() -> int:\n    return 1\n"})
    repo.refresh()
    renamed = extract_evidence(
        repo,
        source_paths=("src/pkg/mod.py",),
        entry_paths=("src/pkg/mod.py",),
    )
    assert "pkg.mod.run" not in qualified(renamed)
    assert "pkg.mod.walk" in qualified(renamed)
    assert renamed.scope_revision != before.scope_revision

    (tmp_path / "src/pkg/mod.py").write_bytes(
        "def walk() -> int:\r\n    return 1\r\n".encode("utf-8")
    )
    repo.refresh()
    drifted = extract_evidence(
        repo,
        source_paths=("src/pkg/mod.py",),
        entry_paths=("src/pkg/mod.py",),
    )
    assert drifted.scope_revision != renamed.scope_revision


def test_config_keys_and_malformed_toml(tmp_path: Path) -> None:
    text = (
        "[project]\n"
        'requires-python = ">=3.12"\n'
        'dependencies = ["x"]\n'
        "[project.optional-dependencies]\n"
        'dev = ["pytest"]\n'
        "[project.scripts]\n"
        'wl = "lean_weave:main"\n'
        "[build-system]\n"
        'build-backend = "hatchling.build"\n'
        "[tool.other]\n"
        'secret = "not copied"\n'
    )
    repo = make_repo(tmp_path, {"pyproject.toml": text})
    batch = extract_evidence(
        repo,
        source_paths=("pyproject.toml",),
        entry_paths=("pyproject.toml",),
    )
    assert values(batch, "config_key") == {
        "project.requires-python",
        "project.dependencies",
        "project.optional-dependencies",
        "project.scripts",
        "build-system.build-backend",
    }
    assert all("not copied" not in (item.value or "") for item in batch.observations)

    broken = make_repo(tmp_path / "broken", {"pyproject.toml": "[project\n"})
    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            broken,
            source_paths=("pyproject.toml",),
            entry_paths=("pyproject.toml",),
        )
    assert error.value.code == "evidence_unknown"

    omitted = make_repo(tmp_path / "omitted", {"pyproject.toml": "[project]\n"})
    batch = extract_evidence(
        omitted,
        source_paths=("pyproject.toml",),
        entry_paths=("pyproject.toml",),
    )
    assert values(batch, "config_key") == set()


def test_invalid_relation_span_and_digest_are_refused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {"src/pkg/mod.py": "def run() -> int:\n    return 1\n"}
    repo = make_repo(tmp_path, files)

    def bad_span(self, seeds, *, covered=None, max_depth=1):  # type: ignore[no-untyped-def]
        seed = seeds[0]
        link = DependencyLink(
            origin=seed,
            reference_line=seed.start_line,
            reference_column=0,
            target=DependencyRef(
                path=seed.path,
                digest=seed.digest,
                start_line=999,
                end_line=999,
            ),
            relationship=RELATION_SAME_FILE,
            selection_reason="bad",
            depth=1,
        )
        return DiscoveryResult(
            groups=(ProofGroup(links=(link,)),),
            issues=(),
            blocked_frontier=(),
        )

    monkeypatch.setattr(
        "lean_weave.knowledge.extraction.DependencyAnalyzer.discover", bad_span
    )
    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            repo,
            source_paths=("src/pkg/mod.py",),
            entry_paths=("src/pkg/mod.py",),
        )
    assert error.value.code == "evidence_unknown"

    def bad_digest(self, seeds, *, covered=None, max_depth=1):  # type: ignore[no-untyped-def]
        seed = seeds[0]
        link = DependencyLink(
            origin=seed,
            reference_line=seed.start_line,
            reference_column=0,
            target=DependencyRef(
                path=seed.path,
                digest="sha256:" + "0" * 64,
                start_line=seed.start_line,
                end_line=seed.end_line,
            ),
            relationship=RELATION_SAME_FILE,
            selection_reason="bad",
            depth=1,
        )
        return DiscoveryResult(
            groups=(ProofGroup(links=(link,)),),
            issues=(),
            blocked_frontier=(),
        )

    monkeypatch.setattr(
        "lean_weave.knowledge.extraction.DependencyAnalyzer.discover", bad_digest
    )
    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            repo,
            source_paths=("src/pkg/mod.py",),
            entry_paths=("src/pkg/mod.py",),
        )
    assert error.value.code == "evidence_unknown"


def test_metadata_and_ast_caps_refuse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {"src/pkg/mod.py": "def run() -> int:\n    return 1\n"}
    repo = make_repo(tmp_path, files)
    monkeypatch.setattr("lean_weave.knowledge.extraction.MAX_METADATA_BYTES", 10)
    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            repo,
            source_paths=("src/pkg/mod.py",),
            entry_paths=("src/pkg/mod.py",),
        )
    assert error.value.code == "record_limit"

    monkeypatch.setattr("lean_weave.knowledge.extraction.MAX_METADATA_BYTES", 128 * 1024)
    monkeypatch.setattr("lean_weave.knowledge.extraction.MAX_AST_NODES", 1)
    with pytest.raises(KnowledgeError) as error:
        extract_evidence(
            repo,
            source_paths=("src/pkg/mod.py",),
            entry_paths=("src/pkg/mod.py",),
        )
    assert error.value.code == "record_limit"


def test_no_subprocess_backend_during_extraction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = {
        "src/pkg/mod.py": "def run() -> int:\n    return 1\n",
        "tests/test_mod.py": (
            "from pkg.mod import run\n\n"
            "def test_run() -> None:\n"
            "    assert run()\n"
        ),
    }
    repo = make_repo(tmp_path, files)

    def forbidden(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("rg subprocess was invoked by extraction")

    monkeypatch.setattr(
        "lean_weave.context.search._run_rg_literals", forbidden
    )
    batch = extract_evidence(
        repo,
        source_paths=tuple(files),
        entry_paths=("src/pkg/mod.py",),
    )
    assert any(item.kind == "test_association" for item in batch.observations)


def test_real_repository_extraction_is_repeatable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("provider was called by extraction")

    monkeypatch.setattr("lean_weave.app.create_llm_provider", forbidden)
    monkeypatch.setattr(
        "lean_weave.providers.deepseek.DeepSeekProvider.complete", forbidden
    )
    monkeypatch.setattr("lean_weave.providers.mock.MockLLMProvider.complete", forbidden)

    identity = "src/lean_weave/code_index/identity.py"
    tests = "tests/code_index/test_identity.py"
    paths = ("pyproject.toml", identity, tests)
    repo = Repository(root=Path.cwd(), strict_source=True)
    first = extract_evidence(
        repo,
        source_paths=paths,
        entry_paths=("pyproject.toml", identity),
    )
    second = extract_evidence(
        repo,
        source_paths=paths,
        entry_paths=("pyproject.toml", identity),
    )
    assert first == second
    assert "project.scripts" in values(first, "config_key")
    declarations = {
        item.qualified_name: item
        for item in kinds(first, "declared_signature")
        if item.qualified_name is not None
    }
    assert "lean_weave.code_index.identity.resolve_checkout" in declarations
    signature = declarations["lean_weave.code_index.identity.resolve_checkout"]
    assert signature.symbol_kind is SymbolKind.FUNCTION
    assert (signature.value or "").startswith("def resolve_checkout(")

    config_observation = next(
        item for item in kinds(first, "config_key") if item.value == "project.scripts"
    )
    config_pointer = first.evidence[config_observation.origin]
    assert config_pointer.path == "pyproject.toml"
    assert config_pointer.span is not None
    assert config_pointer.span.start_line == 1
    assert config_pointer.span.end_line == len(
        iter_lines(Path("pyproject.toml").read_text(encoding="utf-8"))
    )

    with repo.scan_retrieval_sources(paths=paths) as scan:
        snapshots = {item.path: item for item in scan.snapshots}
        for item in first.evidence:
            snapshot = snapshots[item.path]
            assert item.source_digest == snapshot.digest
            assert item.raw_revision == snapshot.raw_revision
            assert item.span_sha256 == span_sha256(snapshot.text, item.span)

    associations = kinds(first, "test_association")
    assert associations
    spans = pointers(first)
    target_paths = {spans[item.target or 0][0] for item in associations}
    assert identity in target_paths
    assert all(spans[item.origin][0] == tests for item in associations)

    tree = ast.parse(Path(tests).read_text(encoding="utf-8"))
    test_function = next(
        node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name == "test_checkout_identity_is_path_and_inode_bound"
    )
    start = min(
        [
            test_function.lineno,
            *(item.lineno for item in test_function.decorator_list),
        ]
    )
    end = test_function.end_lineno or start
    test_pointer = next(
        index
        for index, item in enumerate(first.evidence)
        if item.path == tests
        and item.span is not None
        and item.span.start_line == start
        and item.span.end_line == end
    )
    resolve = next(
        item
        for item in kinds(first, "declared_signature")
        if item.qualified_name == "lean_weave.code_index.identity.resolve_checkout"
    )
    assert any(
        item.origin == test_pointer and item.target == resolve.origin
        for item in associations
    )


def test_extraction_has_no_write_or_cache_effects(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    files = source_text()
    root = tmp_path / "scope"
    repo = make_repo(root, files)
    cache = tmp_path / "absent-cache"
    monkeypatch.setenv("XDG_CACHE_HOME", str(cache))

    before = sorted(
        (str(path.relative_to(root)), path.read_bytes())
        for path in root.rglob("*")
        if path.is_file()
    )
    batch = extract_evidence(
        repo,
        source_paths=tuple(sorted(files)),
        entry_paths=entry_paths(),
    )
    after = sorted(
        (str(path.relative_to(root)), path.read_bytes())
        for path in root.rglob("*")
        if path.is_file()
    )
    assert batch.observations
    assert before == after
    assert not cache.exists()


def test_private_checked_evidence_matches_public_extraction(tmp_path: Path) -> None:
    from lean_weave.knowledge.extraction import _checked_evidence

    repo = make_repo(
        tmp_path,
        {
            "src/pkg/mod.py": "def run(value: int) -> int:\n    return value\n",
            "src/pkg/other.py": "value = 1\n",
        },
    )
    paths = ("src/pkg/mod.py", "src/pkg/other.py")
    public = extract_evidence(repo, source_paths=paths, entry_paths=("src/pkg/mod.py",))
    with _checked_evidence(repo, paths, ("src/pkg/mod.py",), None) as private:
        assert private == public
