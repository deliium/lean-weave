import ast
import re
import socket
import tomllib
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parents[1]
CORE_SOURCE = PROJECT_ROOT / "src" / "lean_weave"
CORE_FORBIDDEN_ROOTS = {"langgraph", "mcp", "acp", "docker"}
PROTOCOL_ROOTS = {"mcp", "acp", "langgraph"}
OPTIONAL_ADAPTER_EXTRAS = {"mcp", "acp", "integrations"}


def _dependency_names(entries: list[str]) -> set[str]:
    return {
        re.split(r"[<>=!~;\[]", dep)[0].lower().replace("_", "-")
        for dep in entries
    }


def _is_forbidden_core_dependency(name: str) -> bool:
    return name in CORE_FORBIDDEN_ROOTS or name.startswith(
        ("langgraph-", "mcp-", "acp-", "docker-")
    )


def _imported_roots(tree: ast.AST):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name.split(".", 1)[0]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.module.split(".", 1)[0]


def test_core_runtime_dependency_policy():
    project = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text())
    names = _dependency_names(project["project"]["dependencies"])
    # Narrow runtime exception: the DeepSeek gateway uses the OpenAI-compatible
    # SDK. MCP, ACP, Docker, and orchestration frameworks are not core runtime
    # dependencies; ADR-005 permits only optional external adapter extras.
    assert "openai" in names
    # Deterministic .gitignore matching for context eligibility.
    assert "pathspec" in names
    forbidden = {name for name in names if _is_forbidden_core_dependency(name)}
    assert not forbidden, f"Forbidden core runtime dependencies: {sorted(forbidden)}"
    assert project["dependency-groups"]["spikes"]
    assert project["project"]["optional-dependencies"]["spikes"]


def test_optional_adapter_dependency_policy():
    project = tomllib.loads((PROJECT_ROOT / "pyproject.toml").read_text())
    core = _dependency_names(project["project"]["dependencies"])
    assert not {"mcp", "acp"} & core
    optional = project["project"].get("optional-dependencies", {})
    for extra, entries in optional.items():
        names = _dependency_names(entries)
        protocol = {
            name
            for name in names
            if name in {"mcp", "acp"}
            or name.startswith(("mcp-", "acp-"))
        }
        if protocol:
            assert extra in OPTIONAL_ADAPTER_EXTRAS, (
                "MCP/ACP dependencies must live in a dedicated optional extra "
                f"({sorted(OPTIONAL_ADAPTER_EXTRAS)}), not {extra!r}: "
                f"{sorted(protocol)}"
            )


def test_core_package_does_not_import_protocol_or_graph_sdks():
    offenders: list[str] = []
    for path in sorted(CORE_SOURCE.rglob("*.py")):
        relative = path.relative_to(CORE_SOURCE)
        if relative.parts and relative.parts[0] == "adapters":
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for root in _imported_roots(tree):
            if root in PROTOCOL_ROOTS:
                offenders.append(f"{relative.as_posix()}: import {root}")
    assert not offenders, (
        "Core package must not import MCP, ACP, or LangGraph: "
        + "; ".join(offenders)
    )


@pytest.mark.parametrize("family", [socket.AF_INET, socket.AF_INET6])
@pytest.mark.parametrize("method", ["connect", "connect_ex"])
def test_socket_guard(family, method):
    with socket.socket(family) as sock:
        with pytest.raises(RuntimeError, match="network marker"):
            getattr(sock, method)(("127.0.0.1" if family == socket.AF_INET else "::1", 9))


def test_create_connection_guard():
    with pytest.raises(RuntimeError, match="network marker"):
        socket.create_connection(("localhost", 9))


@pytest.mark.parametrize("method", ["connect", "connect_ex"])
def test_unix_socket_compatible(tmp_path, method):
    address = str(tmp_path / "socket")
    with socket.socket(socket.AF_UNIX) as server:
        server.bind(address)
        server.listen()
        with socket.socket(socket.AF_UNIX) as client:
            result = getattr(client, method)(address)
            assert result in (None, 0)
            connection, _ = server.accept()
            connection.close()
