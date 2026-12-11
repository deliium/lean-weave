"""Explicit, bounded extraction of witnessed syntax and static relations.

The extraction surface is a synchronous, metadata-only projection over one
checked retrieval scan. It reuses the V5-01 admission envelope, the V2 AST
fact extractor, the scoped repository-map graph and the dependency analyzer.
It never imports application modules, executes tests, calls a provider or
persists a result. Every observation points at a checked source or config span.
"""

from __future__ import annotations

import ast
import contextlib
import dataclasses
import json
import symtable
import time
import tomllib
from dataclasses import dataclass
from typing import Callable, Iterator, Sequence

from lean_weave.context.dependency_coverage import (
    RELATION_IMPORT_DECL,
    RELATION_IMPORTED_DEF,
    RELATION_QUALIFIED_MODULE,
    RELATION_SAME_FILE,
    DependencyAnalyzer,
    DependencyIssue,
    DependencyLink,
    DependencyRef,
)
from lean_weave.context.models import SymbolKind, iter_lines
from lean_weave.context.packing_source import PackingCatalog
from lean_weave.context.python_index import (
    DefinitionFact,
    PythonFacts,
    module_name_for_path,
)
from lean_weave.context.repository import FileSnapshot, Repository, SourceScan
from lean_weave.context.search import search_snapshot_literals
from lean_weave.knowledge.contracts import (
    MAX_VALUE_BYTES,
    SourceEvidence,
    SourceSpan,
    _reject_text,
    canonical_path,
)
from lean_weave.knowledge.projection import (
    MAX_DEFINITIONS,
    _checked_projection,
    _file_span,
    _refuse,
    _source_evidence,
)
from lean_weave.logging_setup import get_logger
from lean_weave.repository_map.service import scoped_graph_for_scan

log = get_logger("knowledge.extraction")

MAX_ENTRY_PATHS = 16
MAX_POINTERS = 256
MAX_OBSERVATIONS = 256
MAX_ISSUES = 256
MAX_METADATA_BYTES = 128 * 1024
MAX_AST_NODES = 16_384
MAX_SOURCE_SEEDS = 32
MAX_TEST_SEEDS = 32

ROOT_CONFIG_PATH = "pyproject.toml"
CONFIG_KEYS: tuple[tuple[str, ...], ...] = (
    ("project", "requires-python"),
    ("project", "dependencies"),
    ("project", "optional-dependencies"),
    ("project", "scripts"),
    ("build-system", "build-backend"),
)

_DEFINITION_RELATIONS = frozenset(
    {
        RELATION_SAME_FILE,
        RELATION_IMPORTED_DEF,
        RELATION_QUALIFIED_MODULE,
    }
)
_ASSOCIATION_RELATIONS = frozenset(
    {RELATION_IMPORTED_DEF, RELATION_QUALIFIED_MODULE}
)
_STOP_NODES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)
_COMPREHENSIONS = (
    ast.ListComp,
    ast.SetComp,
    ast.DictComp,
    ast.GeneratorExp,
)


# ----------------------------------------------------------------------
# Result contracts
# ----------------------------------------------------------------------
@dataclass(frozen=True)
class EvidenceObservation:
    """One witnessed syntactic or static-relation observation."""

    kind: str
    origin: int
    target: int | None = None
    value: str | None = None
    line: int | None = None
    depth: int | None = None
    qualified_name: str | None = None
    symbol_kind: SymbolKind | None = None


@dataclass(frozen=True)
class EvidenceIssue:
    """One typed uncertainty or resolution issue."""

    code: str
    origin: int
    target: int | None = None


@dataclass(frozen=True)
class EvidenceBatch:
    """Transient metadata projection over one checked scope."""

    scope_key: str
    scope_revision: str
    entry_paths: tuple[str, ...]
    evidence: tuple[SourceEvidence, ...]
    observations: tuple[EvidenceObservation, ...]
    issues: tuple[EvidenceIssue, ...]


# ----------------------------------------------------------------------
# Input normalization
# ----------------------------------------------------------------------
def _is_allowed_path(path: str) -> bool:
    if path == ROOT_CONFIG_PATH:
        return True
    parts = path.split("/")
    if len(parts) < 2 or parts[0] not in {"src", "tests"}:
        return False
    return path.endswith(".py") or path.endswith(".pyi")


def _normalize_paths(values: object, label: str) -> tuple[str, ...]:
    if type(values) is not tuple:
        raise _refuse("invalid_input")
    if not values:
        raise _refuse("invalid_input")
    normalized: list[str] = []
    for value in values:
        try:
            path = canonical_path(value)
        except (TypeError, ValueError):
            raise _refuse("invalid_input") from None
        if not _is_allowed_path(path):
            raise _refuse("invalid_input")
        normalized.append(path)
    if len(set(normalized)) != len(normalized):
        raise _refuse("invalid_input")
    return tuple(sorted(normalized))


def _normalized_scope(
    source_paths: object, entry_paths: object
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    requested = _normalize_paths(source_paths, "source_paths")
    entries = _normalize_paths(entry_paths, "entry_paths")
    if len(requested) > 64:
        raise _refuse("record_limit")
    if len(entries) > MAX_ENTRY_PATHS:
        raise _refuse("record_limit")
    if not set(entries).issubset(requested):
        raise _refuse("invalid_input")
    return requested, entries


# ----------------------------------------------------------------------
# Bounded observation collection
# ----------------------------------------------------------------------
def _obs_key(observation: EvidenceObservation) -> tuple:
    return (
        observation.kind,
        observation.origin,
        observation.target,
        observation.value,
        observation.line,
        observation.depth,
        observation.qualified_name,
        None
        if observation.symbol_kind is None
        else observation.symbol_kind.value,
    )


def _issue_key(issue: EvidenceIssue) -> tuple:
    return (issue.code, issue.origin, issue.target)


def _null_first(value: str | None) -> tuple[int, str]:
    return (0, "") if value is None else (1, value)


def _obs_sort_key(observation: EvidenceObservation) -> tuple:
    return (
        observation.kind,
        observation.origin,
        -1 if observation.target is None else observation.target,
        _null_first(observation.value),
        -1 if observation.line is None else observation.line,
        -1 if observation.depth is None else observation.depth,
        _null_first(observation.qualified_name),
        ""
        if observation.symbol_kind is None
        else observation.symbol_kind.value,
    )


def _issue_sort_key(issue: EvidenceIssue) -> tuple:
    return (issue.code, issue.origin, -1 if issue.target is None else issue.target)


class _Observations:
    def __init__(self) -> None:
        self._items: list[EvidenceObservation] = []
        self._seen: set[tuple] = set()

    def add(self, observation: EvidenceObservation) -> None:
        _validate_text(observation.value)
        _validate_text(observation.qualified_name)
        key = _obs_key(observation)
        if key in self._seen:
            return
        if len(self._items) >= MAX_OBSERVATIONS:
            raise _refuse("record_limit")
        self._seen.add(key)
        self._items.append(observation)

    def finalize(self, mapping: dict[int, int]) -> tuple[EvidenceObservation, ...]:
        remapped = [
            dataclasses.replace(
                item,
                origin=mapping[item.origin],
                target=None if item.target is None else mapping[item.target],
            )
            for item in self._items
        ]
        remapped.sort(key=_obs_sort_key)
        return tuple(remapped)


class _Issues:
    def __init__(self) -> None:
        self._items: list[EvidenceIssue] = []
        self._seen: set[tuple] = set()

    def add(self, issue: EvidenceIssue) -> None:
        key = _issue_key(issue)
        if key in self._seen:
            return
        if len(self._items) >= MAX_ISSUES:
            raise _refuse("record_limit")
        self._seen.add(key)
        self._items.append(issue)

    def finalize(self, mapping: dict[int, int]) -> tuple[EvidenceIssue, ...]:
        remapped = [
            dataclasses.replace(
                item,
                origin=mapping[item.origin],
                target=None if item.target is None else mapping[item.target],
            )
            for item in self._items
        ]
        remapped.sort(key=_issue_sort_key)
        return tuple(remapped)


def _validate_text(value: str | None) -> None:
    if value is None:
        return
    try:
        _reject_text(value, maximum=MAX_VALUE_BYTES, label="value")
    except ValueError as error:
        message = str(error)
        if message.endswith("_too_large"):
            raise _refuse("record_limit") from None
        raise _refuse("evidence_unknown") from None


# ----------------------------------------------------------------------
# Pointer interning
# ----------------------------------------------------------------------
@dataclass(frozen=True)
class _PointerKey:
    path: str
    start_line: int | None
    end_line: int | None


class _Pointers:
    """Deduplicated pointer table finalized in canonical path/span order."""

    def __init__(
        self, checkout_key: str, snapshots: tuple[FileSnapshot, ...]
    ) -> None:
        self.checkout_key = checkout_key
        self._by_path = {item.path: item for item in snapshots}
        self._index: dict[_PointerKey, int] = {}
        self._items: list[tuple[_PointerKey, SourceEvidence]] = []

    def file_anchor(self, path: str) -> int:
        snapshot = self._by_path.get(path)
        if snapshot is None:
            raise _refuse("evidence_unknown")
        return self.intern(path, _file_span(snapshot))

    def intern(
        self,
        path: str,
        span: SourceSpan | None,
        *,
        digest: str | None = None,
    ) -> int:
        snapshot = self._by_path.get(path)
        if snapshot is None:
            raise _refuse("evidence_unknown")
        if digest is not None and digest != snapshot.digest:
            raise _refuse("evidence_unknown")
        key = _PointerKey(
            path=path,
            start_line=None if span is None else span.start_line,
            end_line=None if span is None else span.end_line,
        )
        existing = self._index.get(key)
        if existing is not None:
            return existing
        if span is None:
            if snapshot.text:
                raise _refuse("evidence_unknown")
        else:
            lines = iter_lines(snapshot.text)
            if (
                span.start_line < 1
                or span.end_line > len(lines)
                or span.end_line < span.start_line
                or not snapshot.text
            ):
                raise _refuse("evidence_unknown")
        if len(self._items) >= MAX_POINTERS:
            raise _refuse("record_limit")
        index = len(self._items)
        self._index[key] = index
        self._items.append((key, _source_evidence(snapshot, span)))
        return index

    def finalize(self) -> tuple[tuple[SourceEvidence, ...], dict[int, int]]:
        order = sorted(range(len(self._items)), key=lambda index: _pointer_sort_key(self._items[index][0]))
        mapping = {old: new for new, old in enumerate(order)}
        evidence = tuple(self._items[index][1] for index in order)
        return evidence, mapping


def _pointer_sort_key(key: _PointerKey) -> tuple:
    return (
        key.path,
        0 if key.start_line is None else 1,
        key.start_line or 0,
        key.end_line or 0,
    )


# ----------------------------------------------------------------------
# AST helpers
# ----------------------------------------------------------------------
class _NodeBudget:
    def __init__(self) -> None:
        self.count = 0

    def visit(self) -> None:
        self.count += 1
        if self.count > MAX_AST_NODES:
            raise _refuse("record_limit")


@dataclass(frozen=True)
class _ParsedFile:
    path: str
    snapshot: FileSnapshot
    facts: PythonFacts
    tree: ast.AST
    budget: _NodeBudget


@dataclass(frozen=True)
class _SelectedDeclaration:
    path: str
    digest: str
    local_name: str
    simple_name: str
    qualified_name: str
    kind: SymbolKind
    start_line: int
    end_line: int
    top_level: bool
    node: ast.AST = dataclasses.field(compare=False)

    @property
    def span(self) -> SourceSpan:
        return SourceSpan(start_line=self.start_line, end_line=self.end_line)

    @property
    def ref(self) -> DependencyRef:
        return DependencyRef(
            path=self.path,
            digest=self.digest,
            start_line=self.start_line,
            end_line=self.end_line,
        )


def _node_span(node: ast.AST) -> tuple[int, int]:
    decorators = getattr(node, "decorator_list", ())
    starts = [getattr(item, "lineno", None) for item in decorators]
    start = min(
        value
        for value in [getattr(node, "lineno", 1), *starts]
        if isinstance(value, int)
    )
    end = getattr(node, "end_lineno", None) or getattr(node, "lineno", start)
    return start, max(start, int(end))


def _node_kind(node: ast.AST, *, in_class: bool) -> SymbolKind:
    if isinstance(node, ast.ClassDef):
        return SymbolKind.CLASS
    if isinstance(node, ast.AsyncFunctionDef):
        return SymbolKind.ASYNC_METHOD if in_class else SymbolKind.ASYNC_FUNCTION
    return SymbolKind.METHOD if in_class else SymbolKind.FUNCTION


def _qualified_name(path: str, local_name: str) -> str:
    module = module_name_for_path(path)
    return f"{module}.{local_name}" if module else local_name


def _match_definition(
    parsed: _ParsedFile, local_name: str, kind: SymbolKind, start: int, end: int
) -> DefinitionFact:
    matches = [
        item
        for item in parsed.facts.definitions
        if item.local_name == local_name
        and item.kind == kind
        and item.start_line == start
        and item.end_line == end
    ]
    if len(matches) != 1:
        raise _refuse("evidence_unknown")
    return matches[0]


def _walk_stopping(
    nodes: Sequence[ast.AST],
    budget: _NodeBudget,
    *,
    stop_at_boundary: bool = True,
) -> Iterator[ast.AST]:
    stack: list[ast.AST] = list(reversed(nodes))
    while stack:
        node = stack.pop()
        budget.visit()
        if stop_at_boundary and isinstance(node, (*_STOP_NODES, *_COMPREHENSIONS)):
            continue
        yield node
        stack.extend(reversed(list(ast.iter_child_nodes(node))))


def _walk_all(nodes: Sequence[ast.AST], budget: _NodeBudget) -> Iterator[ast.AST]:
    stack: list[ast.AST] = list(reversed(nodes))
    while stack:
        node = stack.pop()
        budget.visit()
        yield node
        stack.extend(reversed(list(ast.iter_child_nodes(node))))


def _attribute_spelling(node: ast.Attribute) -> str | None:
    parts: list[str] = []
    cursor: ast.AST = node
    while isinstance(cursor, ast.Attribute):
        parts.append(cursor.attr)
        cursor = cursor.value
    if not isinstance(cursor, ast.Name):
        return None
    parts.append(cursor.id)
    return ".".join(reversed(parts))


def _raise_spelling(node: ast.Raise) -> str | None:
    expression = node.exc
    if expression is None:
        return None
    if isinstance(expression, ast.Call):
        expression = expression.func
    if isinstance(expression, ast.Name):
        return expression.id
    if isinstance(expression, ast.Attribute):
        return _attribute_spelling(expression)
    return None


# ----------------------------------------------------------------------
# Declaration and syntax projection
# ----------------------------------------------------------------------
def _has_all_target(target: ast.AST) -> bool:
    if isinstance(target, ast.Name) and target.id == "__all__":
        return True
    if isinstance(target, (ast.Tuple, ast.List)):
        return any(_has_all_target(item) for item in target.elts)
    if isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name):
        return target.value.id == "__all__"
    return False


def _is_all_write(stmt: ast.stmt) -> bool:
    if isinstance(stmt, ast.Assign):
        return any(_has_all_target(item) for item in stmt.targets)
    if isinstance(stmt, ast.AnnAssign):
        return _has_all_target(stmt.target)
    if isinstance(stmt, ast.AugAssign):
        return _has_all_target(stmt.target)
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call):
        function = stmt.value.func
        if isinstance(function, ast.Attribute):
            return isinstance(function.value, ast.Name) and function.value.id == "__all__"
    if isinstance(stmt, ast.Delete):
        return any(_has_all_target(item) for item in stmt.targets)
    return False


def _literal_exports(stmt: ast.stmt) -> tuple[str, ...] | None:
    if isinstance(stmt, ast.Assign):
        if len(stmt.targets) != 1:
            return None
        target = stmt.targets[0]
        if not (isinstance(target, ast.Name) and target.id == "__all__"):
            return None
        value = stmt.value
    elif isinstance(stmt, ast.AnnAssign):
        if not (isinstance(stmt.target, ast.Name) and stmt.target.id == "__all__"):
            return None
        value = stmt.value
    else:
        return None
    if not isinstance(value, (ast.List, ast.Tuple)):
        return None
    names: list[str] = []
    for element in value.elts:
        if not isinstance(element, ast.Constant) or not isinstance(element.value, str):
            return None
        name = element.value
        if not name.isidentifier():
            return None
        names.append(name)
    if len(set(names)) != len(names):
        return None
    return tuple(names)


def _export_state(
    parsed: _ParsedFile,
) -> tuple[tuple[str, ...] | None, tuple[int, int] | None]:
    writes = [
        stmt
        for stmt in getattr(parsed.tree, "body", ())
        if isinstance(stmt, ast.stmt) and _is_all_write(stmt)
    ]
    if not writes:
        return None, None
    if len(writes) > 1:
        start = min(getattr(stmt, "lineno", 1) for stmt in writes)
        end = max(
            getattr(stmt, "end_lineno", None) or getattr(stmt, "lineno", start)
            for stmt in writes
        )
        return None, (start, end)
    exports = _literal_exports(writes[0])
    start, end = _node_span(writes[0])
    return exports, (start, end)


def _project_declarations(
    parsed: _ParsedFile,
    *,
    pointers: _Pointers,
    observations: _Observations,
    issues: _Issues,
    selected: list[_SelectedDeclaration],
) -> None:
    exports, export_span = _export_state(parsed)
    if export_span is not None and exports is None:
        origin = pointers.intern(
            parsed.path, SourceSpan(start_line=export_span[0], end_line=export_span[1])
        )
        issues.add(EvidenceIssue(code="export_list_unknown", origin=origin))

    top_level = [
        stmt
        for stmt in getattr(parsed.tree, "body", ())
        if isinstance(stmt, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    if exports is not None and export_span is not None:
        origin = pointers.intern(
            parsed.path, SourceSpan(start_line=export_span[0], end_line=export_span[1])
        )
        for name in exports:
            observations.add(
                EvidenceObservation(kind="export_name", origin=origin, value=name)
            )

    for stmt in top_level:
        name = stmt.name
        if exports is not None:
            if name not in exports:
                continue
        elif name.startswith("_"):
            continue
        start, end = _node_span(stmt)
        kind = _node_kind(stmt, in_class=False)
        fact = _match_definition(parsed, name, kind, start, end)
        origin = pointers.intern(
            parsed.path, SourceSpan(start_line=start, end_line=end)
        )
        observations.add(
            EvidenceObservation(
                kind="declared_signature",
                origin=origin,
                value=fact.signature,
                qualified_name=_qualified_name(parsed.path, fact.local_name),
                symbol_kind=fact.kind,
            )
        )
        selected.append(
            _SelectedDeclaration(
                path=parsed.path,
                digest=parsed.snapshot.digest,
                local_name=fact.local_name,
                simple_name=fact.simple_name,
                qualified_name=_qualified_name(parsed.path, fact.local_name),
                kind=fact.kind,
                start_line=start,
                end_line=end,
                top_level=True,
                node=stmt,
            )
        )
        if not isinstance(stmt, ast.ClassDef):
            continue
        for child in stmt.body:
            if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if child.name.startswith("_"):
                continue
            child_start, child_end = _node_span(child)
            child_kind = _node_kind(child, in_class=True)
            local_name = f"{name}.{child.name}"
            child_fact = _match_definition(
                parsed, local_name, child_kind, child_start, child_end
            )
            child_origin = pointers.intern(
                parsed.path,
                SourceSpan(start_line=child_start, end_line=child_end),
            )
            observations.add(
                EvidenceObservation(
                    kind="declared_signature",
                    origin=child_origin,
                    value=child_fact.signature,
                    qualified_name=_qualified_name(parsed.path, child_fact.local_name),
                    symbol_kind=child_fact.kind,
                )
            )
            selected.append(
                _SelectedDeclaration(
                    path=parsed.path,
                    digest=parsed.snapshot.digest,
                    local_name=child_fact.local_name,
                    simple_name=child_fact.simple_name,
                    qualified_name=_qualified_name(
                        parsed.path, child_fact.local_name
                    ),
                    kind=child_fact.kind,
                    start_line=child_start,
                    end_line=child_end,
                    top_level=False,
                    node=child,
                )
            )


def _project_raises(
    parsed: _ParsedFile,
    declaration: _SelectedDeclaration,
    *,
    pointers: _Pointers,
    observations: _Observations,
    issues: _Issues,
) -> None:
    node = declaration.node
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return
    for child in _walk_stopping(
        tuple(getattr(node, "body", ())), parsed.budget
    ):
        if not isinstance(child, ast.Raise):
            continue
        start, end = _node_span(child)
        origin = pointers.intern(
            parsed.path, SourceSpan(start_line=start, end_line=end)
        )
        spelling = _raise_spelling(child)
        if spelling is None:
            issues.add(EvidenceIssue(code="raise_target_unknown", origin=origin))
            continue
        observations.add(
            EvidenceObservation(
                kind="raise_expression", origin=origin, value=spelling
            )
        )


def _project_import_headers(
    parsed: _ParsedFile,
    *,
    pointers: _Pointers,
    observations: _Observations,
    approved: set[tuple[str, int, int]],
) -> None:
    direct = [
        stmt
        for stmt in getattr(parsed.tree, "body", ())
        if isinstance(stmt, (ast.Import, ast.ImportFrom))
    ]
    for stmt in direct:
        start, end = _node_span(stmt)
        expected_kind = "import" if isinstance(stmt, ast.Import) else "from"
        matches = [
            item
            for item in parsed.facts.imports
            if item.kind == expected_kind
            and item.start_line == start
            and item.end_line == end
        ]
        if not matches:
            raise _refuse("evidence_unknown")
        origin = pointers.intern(
            parsed.path, SourceSpan(start_line=start, end_line=end)
        )
        approved.add((parsed.path, start, end))
        observations.add(EvidenceObservation(kind="import_header", origin=origin))


def _project_config(
    snapshot: FileSnapshot,
    *,
    pointers: _Pointers,
    observations: _Observations,
) -> None:
    try:
        data = tomllib.loads(snapshot.text)
    except (tomllib.TOMLDecodeError, ValueError):
        raise _refuse("evidence_unknown") from None
    origin = pointers.file_anchor(snapshot.path)
    for key_path in CONFIG_KEYS:
        cursor: object = data
        present = True
        for key in key_path:
            if not isinstance(cursor, dict) or key not in cursor:
                present = False
                break
            cursor = cursor[key]
        if present:
            observations.add(
                EvidenceObservation(
                    kind="config_key",
                    origin=origin,
                    value=".".join(key_path),
                )
            )


# ----------------------------------------------------------------------
# Static relation projection
# ----------------------------------------------------------------------
def _validate_ref(
    ref: DependencyRef, by_path: dict[str, FileSnapshot]
) -> SourceSpan:
    snapshot = by_path.get(ref.path)
    if snapshot is None or snapshot.digest != ref.digest:
        raise _refuse("evidence_unknown")
    lines = iter_lines(snapshot.text)
    if (
        ref.start_line < 1
        or ref.end_line > len(lines)
        or ref.end_line < ref.start_line
        or not snapshot.text
    ):
        raise _refuse("evidence_unknown")
    return SourceSpan(start_line=ref.start_line, end_line=ref.end_line)


def _validate_definition_target(
    target: DependencyRef, parsed_files: dict[str, _ParsedFile]
) -> None:
    parsed = parsed_files.get(target.path)
    if parsed is None:
        raise _refuse("evidence_unknown")
    matches = [
        item
        for item in parsed.facts.definitions
        if item.start_line == target.start_line and item.end_line == target.end_line
    ]
    if len(matches) != 1:
        raise _refuse("evidence_unknown")


def _validate_import_target(
    target: DependencyRef, parsed_files: dict[str, _ParsedFile]
) -> None:
    parsed = parsed_files.get(target.path)
    if parsed is None:
        raise _refuse("evidence_unknown")
    matches = [
        item
        for item in parsed.facts.imports
        if item.start_line == target.start_line and item.end_line == target.end_line
    ]
    if len(matches) != 1:
        raise _refuse("evidence_unknown")


def _validate_link(
    link: DependencyLink,
    *,
    by_path: dict[str, FileSnapshot],
    parsed_files: dict[str, _ParsedFile],
) -> tuple[SourceSpan, SourceSpan]:
    origin_span = _validate_ref(link.origin, by_path)
    if not (
        origin_span.start_line <= link.reference_line <= origin_span.end_line
    ):
        raise _refuse("evidence_unknown")
    if link.target is None:
        raise _refuse("evidence_unknown")
    target_span = _validate_ref(link.target, by_path)
    if link.relationship == RELATION_IMPORT_DECL:
        _validate_import_target(link.target, parsed_files)
    elif link.relationship in _DEFINITION_RELATIONS:
        _validate_definition_target(link.target, parsed_files)
    else:
        raise _refuse("evidence_unknown")
    return origin_span, target_span


def _admit_link(
    link: DependencyLink,
    origin_span: SourceSpan,
    target_span: SourceSpan,
    *,
    pointers: _Pointers,
    observations: _Observations,
) -> None:
    if link.target is None:
        raise _refuse("evidence_unknown")
    origin = pointers.intern(
        link.origin.path, origin_span, digest=link.origin.digest
    )
    target = pointers.intern(
        link.target.path, target_span, digest=link.target.digest
    )
    if link.relationship == RELATION_IMPORT_DECL:
        observations.add(EvidenceObservation(kind="import_header", origin=target))
    observations.add(
        EvidenceObservation(
            kind="static_reference_candidate",
            origin=origin,
            target=target,
            value=link.relationship,
            line=link.reference_line,
            depth=link.depth,
        )
    )


def _add_analyzer_issue(
    issue: DependencyIssue,
    *,
    by_path: dict[str, FileSnapshot],
    pointers: _Pointers,
    issues: _Issues,
) -> None:
    origin_span = _validate_ref(issue.origin, by_path)
    origin = pointers.intern(
        issue.origin.path, origin_span, digest=issue.origin.digest
    )
    target: int | None = None
    if issue.target is not None:
        target_span = _validate_ref(issue.target, by_path)
        target = pointers.intern(
            issue.target.path, target_span, digest=issue.target.digest
        )
    issues.add(EvidenceIssue(code=issue.reason, origin=origin, target=target))


def _project_relations(
    *,
    scan: SourceScan,
    catalog: PackingCatalog,
    parsed_files: dict[str, _ParsedFile],
    approved: set[tuple[str, int, int]],
    selected: list[_SelectedDeclaration],
    pointers: _Pointers,
    observations: _Observations,
    issues: _Issues,
    checkout_key: str,
) -> None:
    graph = scoped_graph_for_scan(
        scan,
        facts_loader=lambda snapshot: catalog.python_facts(snapshot.path),
        checkout_key=checkout_key,
        state_dir=scan.policy.state_dir,
        protected_paths=scan.policy.protected_paths,
        exclusions=scan.policy.exclusions,
        candidate_bytes_max=scan.policy.candidate_bytes_max,
    )
    by_path = {item.path: item for item in scan.snapshots}
    nodes = {node.file_id: node for node in graph.nodes}

    for relation in graph.relations:
        importer = nodes.get(relation.importer_id)
        if importer is None:
            raise _refuse("evidence_unknown")
        source = relation.source
        if source.start_line is None or source.end_line is None:
            raise _refuse("evidence_unknown")
        if source.path != importer.path:
            raise _refuse("evidence_unknown")
        snapshot = by_path.get(source.path)
        if snapshot is None or source.digest != snapshot.digest:
            raise _refuse("evidence_unknown")
        header_key = (source.path, source.start_line, source.end_line)
        if header_key not in approved:
            continue
        origin = pointers.intern(
            source.path,
            SourceSpan(start_line=source.start_line, end_line=source.end_line),
            digest=source.digest,
        )
        target_node = None if relation.target_id is None else nodes.get(relation.target_id)
        if relation.status == "resolved" and target_node is not None:
            target_origin = pointers.file_anchor(target_node.path)
            observations.add(
                EvidenceObservation(
                    kind="static_import", origin=origin, target=target_origin
                )
            )
            continue
        code = (
            "import_ambiguous"
            if relation.status == "ambiguous"
            else "import_unresolved"
        )
        issues.add(EvidenceIssue(code=code, origin=origin))

    ordered = sorted(
        selected,
        key=lambda item: (
            item.path,
            item.start_line,
            item.end_line,
            item.local_name,
        ),
    )
    if len(ordered) > MAX_SOURCE_SEEDS:
        raise _refuse("record_limit")
    analyzer = DependencyAnalyzer(catalog, graph)

    for declaration in ordered:
        discovery = analyzer.discover((declaration.ref,), max_depth=2)
        for group in discovery.groups:
            # Validate every link before admitting any member of the group.
            validated = [
                _validate_link(
                    link,
                    by_path=by_path,
                    parsed_files=parsed_files,
                )
                for link in group.links
            ]
            for link, (origin_span, target_span) in zip(group.links, validated):
                _admit_link(
                    link,
                    origin_span,
                    target_span,
                    pointers=pointers,
                    observations=observations,
                )
        for issue in (*discovery.issues, *discovery.blocked_frontier):
            _add_analyzer_issue(
                issue,
                by_path=by_path,
                pointers=pointers,
                issues=issues,
            )

    _project_test_associations(
        scan=scan,
        parsed_files=parsed_files,
        selected=selected,
        analyzer=analyzer,
        by_path=by_path,
        pointers=pointers,
        observations=observations,
        issues=issues,
    )


def _test_files(parsed_files: dict[str, _ParsedFile]) -> tuple[str, ...]:
    return tuple(
        sorted(
            path
            for path in parsed_files
            if path.split("/", 1)[0] == "tests"
        )
    )


def _nominate_test_files(
    parsed_files: dict[str, _ParsedFile], names: tuple[str, ...]
) -> set[str]:
    tests = _test_files(parsed_files)
    if not names or not tests:
        return set()
    lines_by_path = {
        path: iter_lines(parsed_files[path].snapshot.text) for path in tests
    }
    result = search_snapshot_literals(
        lines_by_path,
        "",
        names,
        (),
        allow_subprocess=False,
    )
    nominees = {item.path for item in result.files}
    selected_names = set(names)
    for path in tests:
        parsed = parsed_files[path]
        for node in _walk_all((parsed.tree,), parsed.budget):
            if isinstance(node, ast.Name) and node.id in selected_names:
                nominees.add(path)
                break
            if isinstance(node, ast.Attribute) and node.attr in selected_names:
                nominees.add(path)
                break
            if isinstance(node, ast.ImportFrom):
                if any(
                    (alias.name.rsplit(".", 1)[-1] in selected_names)
                    for alias in node.names
                ):
                    nominees.add(path)
                    break
    return nominees


def _test_seed_nodes(
    parsed: _ParsedFile,
) -> list[tuple[ast.AST, str, int, int, ast.AST | None]]:
    seeds: list[tuple[ast.AST, str, int, int, ast.AST | None]] = []
    for stmt in getattr(parsed.tree, "body", ()):
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if stmt.name.startswith("test_"):
                start, end = _node_span(stmt)
                seeds.append((stmt, stmt.name, start, end, None))
            continue
        if isinstance(stmt, ast.ClassDef) and stmt.name.startswith("Test"):
            for child in stmt.body:
                if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue
                if not child.name.startswith("test_"):
                    continue
                start, end = _node_span(child)
                seeds.append((child, child.name, start, end, stmt))
    return seeds


class _SymbolTables:
    def __init__(self, parsed: _ParsedFile) -> None:
        try:
            self._module = symtable.symtable(
                parsed.snapshot.text, parsed.path, "exec"
            )
        except (SyntaxError, ValueError):
            raise _refuse("evidence_unknown") from None
        except (MemoryError, RecursionError):
            raise _refuse("record_limit") from None

    def table_for(self, name: str, lineno: int, owner: ast.AST | None) -> symtable.SymbolTable | None:
        parent = self._module
        if owner is not None:
            matches = [
                table
                for table in parent.get_children()
                if table.get_name() == owner.name
                and table.get_lineno() == owner.lineno
            ]
            if len(matches) != 1:
                return None
            parent = matches[0]
        matches = [
            table
            for table in parent.get_children()
            if table.get_name() == name and table.get_lineno() == lineno
        ]
        if len(matches) != 1:
            return None
        return matches[0]


def _find_load_node(
    parsed: _ParsedFile,
    seed: ast.AST,
    line: int,
    column: int,
) -> ast.AST | None:
    body = tuple(getattr(seed, "body", ()))
    for node in _walk_stopping(body, parsed.budget):
        if (
            getattr(node, "lineno", None) == line
            and getattr(node, "col_offset", None) == column
            and isinstance(getattr(node, "ctx", None), ast.Load)
        ):
            return node
    return None


def _association_root(node: ast.AST, relationship: str) -> str | None:
    if relationship == RELATION_IMPORTED_DEF:
        return node.id if isinstance(node, ast.Name) else None
    if relationship == RELATION_QUALIFIED_MODULE:
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            return node.value.id
        return None
    return None


def _project_test_associations(
    *,
    scan: SourceScan,
    parsed_files: dict[str, _ParsedFile],
    selected: list[_SelectedDeclaration],
    analyzer: DependencyAnalyzer,
    by_path: dict[str, FileSnapshot],
    pointers: _Pointers,
    observations: _Observations,
    issues: _Issues,
) -> None:
    simple_names = tuple(
        sorted({item.simple_name for item in selected if item.top_level})
    )
    if not simple_names:
        return
    nominees = _nominate_test_files(parsed_files, simple_names)
    if not nominees:
        return
    # A test association targets a selected public top-level declaration only.
    top_level = {
        (item.path, item.start_line, item.end_line): item
        for item in selected
        if item.top_level
    }
    seeds: list[tuple[str, ast.AST, str, int, int, ast.AST | None]] = []
    for path in sorted(nominees):
        parsed = parsed_files[path]
        for node, name, start, end, owner in _test_seed_nodes(parsed):
            seeds.append((path, node, name, start, end, owner))
    seeds.sort(key=lambda item: (item[0], item[3], item[4], item[2]))
    if len(seeds) > MAX_TEST_SEEDS:
        raise _refuse("record_limit")
    tables: dict[str, _SymbolTables] = {}
    for path, node, name, start, end, owner in seeds:
        parsed = parsed_files[path]
        origin_ref = DependencyRef(
            path=path,
            digest=parsed.snapshot.digest,
            start_line=start,
            end_line=end,
        )
        discovery = analyzer.discover((origin_ref,), max_depth=1)
        seed_span = SourceSpan(start_line=start, end_line=end)
        seed_origin = pointers.intern(
            path, seed_span, digest=parsed.snapshot.digest
        )
        for group in discovery.groups:
            for link in group.links:
                if link.relationship not in _ASSOCIATION_RELATIONS:
                    continue
                if link.target is None:
                    continue
                if (
                    link.origin.path != path
                    or link.origin.start_line != start
                    or link.origin.end_line != end
                ):
                    continue
                target_key = (
                    link.target.path,
                    link.target.start_line,
                    link.target.end_line,
                )
                declaration = top_level.get(target_key)
                if declaration is None:
                    continue
                _validate_ref(link.target, by_path)
                load = _find_load_node(
                    parsed,
                    node,
                    link.reference_line,
                    link.reference_column,
                )
                root = None if load is None else _association_root(
                    load, link.relationship
                )
                if root is None:
                    continue
                if path not in tables:
                    tables[path] = _SymbolTables(parsed)
                table = tables[path].table_for(name, node.lineno, owner)
                symbol = None
                if table is not None:
                    try:
                        symbol = table.lookup(root)
                    except KeyError:
                        symbol = None
                if (
                    symbol is None
                    or not symbol.is_global()
                    or symbol.is_declared_global()
                ):
                    issues.add(
                        EvidenceIssue(code="test_binding_unknown", origin=seed_origin)
                    )
                    continue
                target = pointers.intern(
                    declaration.path,
                    declaration.span,
                    digest=declaration.digest,
                )
                observations.add(
                    EvidenceObservation(
                        kind="test_association",
                        origin=seed_origin,
                        target=target,
                        line=link.reference_line,
                    )
                )
        # Analyzer links that do not meet the direct-association contract remain
        # internal. Only issues rooted at this seed are surfaced.
        for issue in (*discovery.issues, *discovery.blocked_frontier):
            if (
                issue.origin.path == path
                and issue.origin.start_line == start
                and issue.origin.end_line == end
                and issue.origin.digest == parsed.snapshot.digest
            ):
                _add_analyzer_issue(
                    issue,
                    by_path=by_path,
                    pointers=pointers,
                    issues=issues,
                )


# ----------------------------------------------------------------------
# Metadata bound
# ----------------------------------------------------------------------
def _batch_payload(batch: EvidenceBatch) -> bytes:
    payload = {
        "scope_key": batch.scope_key,
        "scope_revision": batch.scope_revision,
        "entry_paths": list(batch.entry_paths),
        "evidence": [
            item.model_dump(mode="json") for item in batch.evidence
        ],
        "observations": [
            {
                "kind": item.kind,
                "origin": item.origin,
                "target": item.target,
                "value": item.value,
                "line": item.line,
                "depth": item.depth,
                "qualified_name": item.qualified_name,
                "symbol_kind": None
                if item.symbol_kind is None
                else item.symbol_kind.value,
            }
            for item in batch.observations
        ],
        "issues": [
            {
                "code": item.code,
                "origin": item.origin,
                "target": item.target,
            }
            for item in batch.issues
        ],
    }
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8", "strict")


# ----------------------------------------------------------------------
# Extraction
# ----------------------------------------------------------------------
def _load_python_files(
    scan: SourceScan,
    catalog: PackingCatalog,
) -> dict[str, _ParsedFile]:
    parsed_files: dict[str, _ParsedFile] = {}
    total_definitions = 0
    for snapshot in scan.snapshots:
        if not (snapshot.path.endswith(".py") or snapshot.path.endswith(".pyi")):
            continue
        facts = catalog.python_facts(snapshot.path)
        if facts is None:
            raise _refuse("evidence_unknown")
        if facts.status in {"parse_limit", "ok_truncated"}:
            raise _refuse("record_limit")
        if facts.status != "ok":
            raise _refuse("evidence_unknown")
        total_definitions += len(facts.definitions)
        if total_definitions > MAX_DEFINITIONS:
            raise _refuse("record_limit")
        try:
            tree = ast.parse(snapshot.text, filename=snapshot.path)
        except (SyntaxError, ValueError):
            raise _refuse("evidence_unknown") from None
        except (MemoryError, RecursionError):
            raise _refuse("record_limit") from None
        parsed_files[snapshot.path] = _ParsedFile(
            path=snapshot.path,
            snapshot=snapshot,
            facts=facts,
            tree=tree,
            budget=_NodeBudget(),
        )
    return parsed_files


def _extract(
    repository: Repository,
    requested: tuple[str, ...],
    entries: tuple[str, ...],
    read_filter: Callable[[str], bool] | None,
) -> EvidenceBatch:
    with _checked_evidence(repository, requested, entries, read_filter) as batch:
        return batch


@contextlib.contextmanager
def _checked_evidence(
    repository: Repository,
    requested: tuple[str, ...],
    entries: tuple[str, ...],
    read_filter: Callable[[str], bool] | None,
) -> Iterator[EvidenceBatch]:
    """Yield one batch and keep its final witnesses live until normal exit."""

    wrapped: Callable[[str], bool] | None = None
    if read_filter is not None:

        def checked_filter(path: str) -> bool:
            try:
                value = read_filter(path)
            except Exception:
                raise _refuse("scope_unavailable") from None
            if type(value) is not bool:
                raise _refuse("scope_unavailable")
            return value

        wrapped = checked_filter

    with _checked_projection(repository, requested, wrapped) as (
        scan,
        snapshots,
        checkout_key,
        revision,
    ):
        pointers = _Pointers(checkout_key, snapshots)
        observations = _Observations()
        issues = _Issues()
        catalog = PackingCatalog(scan)

        for snapshot in snapshots:
            origin = pointers.file_anchor(snapshot.path)
            observations.add(EvidenceObservation(kind="file_anchor", origin=origin))

        parsed_files = _load_python_files(scan, catalog)

        approved: set[tuple[str, int, int]] = set()
        for parsed in parsed_files.values():
            _project_import_headers(
                parsed,
                pointers=pointers,
                observations=observations,
                approved=approved,
            )

        selected: list[_SelectedDeclaration] = []
        for entry in entries:
            if entry == ROOT_CONFIG_PATH:
                config = next(
                    (item for item in snapshots if item.path == ROOT_CONFIG_PATH),
                    None,
                )
                if config is None:
                    raise _refuse("evidence_unknown")
                _project_config(
                    config,
                    pointers=pointers,
                    observations=observations,
                )
                continue
            parsed = parsed_files.get(entry)
            if parsed is None:
                raise _refuse("evidence_unknown")
            if entry.split("/", 1)[0] != "src":
                continue
            _project_declarations(
                parsed,
                pointers=pointers,
                observations=observations,
                issues=issues,
                selected=selected,
            )
            for declaration in selected:
                if declaration.path != entry:
                    continue
                _project_raises(
                    parsed,
                    declaration,
                    pointers=pointers,
                    observations=observations,
                    issues=issues,
                )

        _project_relations(
            scan=scan,
            catalog=catalog,
            parsed_files=parsed_files,
            approved=approved,
            selected=selected,
            pointers=pointers,
            observations=observations,
            issues=issues,
            checkout_key=checkout_key,
        )

        evidence, mapping = pointers.finalize()
        batch = EvidenceBatch(
            scope_key=checkout_key,
            scope_revision=revision,
            entry_paths=entries,
            evidence=evidence,
            observations=observations.finalize(mapping),
            issues=issues.finalize(mapping),
        )
        if len(_batch_payload(batch)) > MAX_METADATA_BYTES:
            raise _refuse("record_limit")
        yield batch
        if wrapped is not None:
            for snapshot in snapshots:
                if not wrapped(snapshot.path):
                    raise _refuse("scope_unavailable")


def extract_evidence(
    repository: Repository,
    *,
    source_paths: tuple[str, ...],
    entry_paths: tuple[str, ...],
    read_filter: Callable[[str], bool] | None = None,
) -> EvidenceBatch:
    """Extract witnessed syntax and static relations from one checked scope.

    Both path inputs must be nonempty tuples of unique canonical paths. The
    optional ``read_filter`` is called before body admission and once more for
    every admitted path immediately before the shared final witnesses run.
    """

    started = time.monotonic()
    requested, entries = _normalized_scope(source_paths, entry_paths)
    if read_filter is not None and not callable(read_filter):
        raise _refuse("invalid_input")
    result = _extract(repository, requested, entries, read_filter)
    log.debug(
        "[Knowledge.extraction] evidence=%s observations=%s issues=%s elapsed_ms=%s",
        len(result.evidence),
        len(result.observations),
        len(result.issues),
        int((time.monotonic() - started) * 1000),
    )
    return result


__all__ = [
    "EvidenceBatch",
    "EvidenceIssue",
    "EvidenceObservation",
    "extract_evidence",
]
