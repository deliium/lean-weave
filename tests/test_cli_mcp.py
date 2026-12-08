"""SDK-free CLI tests for the optional MCP subcommands."""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.integration.support import make_config, make_parser, make_repo

CLI = [sys.executable, "-c", "from lean_weave.cli import main; main()"]
HAS_SDK = importlib.util.find_spec("mcp") is not None
FEATURE_ID = "api-" + "a" * 64


def _run(*args: str, env: dict | None = None):
    if env is None:
        env = {"PATH": "/usr/bin:/bin", "HOME": "/tmp"}
        if HAS_SDK and os.environ.get("PYTHONPATH"):
            env["PYTHONPATH"] = os.environ["PYTHONPATH"]
    return subprocess.run(
        [*CLI, *args],
        capture_output=True,
        text=True,
        env=env,
    )


def test_mcp_help_does_not_import_the_sdk():
    code = (
        "import contextlib, io, sys\n"
        "from lean_weave.cli import main\n"
        "with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):\n"
        "    try:\n"
        "        main(['mcp', 'serve', '--help'])\n"
        "    except SystemExit as exc:\n"
        "        assert exc.code == 0\n"
        "print('mcp' in sys.modules, 'mcp_types' in sys.modules)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env={"PATH": "/usr/bin:/bin", "HOME": "/tmp"},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "False False"


def test_parent_config_is_rejected(tmp_path: Path):
    result = _run(
        "--config",
        str(tmp_path / "operator.yaml"),
        "mcp",
        "serve",
        "--workspace",
        str(tmp_path),
    )
    assert result.returncode == 2
    assert "parent --config" in result.stderr
    assert result.stdout == ""


def test_relative_workspace_is_rejected():
    result = _run("mcp", "serve", "--workspace", "relative")
    assert result.returncode == 2
    assert "absolute path" in result.stderr
    assert result.stdout == ""


@pytest.mark.parametrize("flag", ["--allow-start", "--allow-resume"])
def test_start_or_resume_requires_operator_config(tmp_path: Path, flag: str):
    result = _run("mcp", "serve", "--workspace", str(tmp_path), flag)
    assert result.returncode == 2
    assert "operator-config is required" in result.stderr
    assert result.stdout == ""


@pytest.mark.skipif(HAS_SDK, reason="the MCP extra is installed in this lane")
def test_missing_extra_has_a_fixed_hint(tmp_path: Path):
    result = _run("mcp", "serve", "--workspace", str(tmp_path))
    assert result.returncode == 1
    assert "optional MCP SDK is not installed" in result.stderr
    assert "lean-weave[mcp]" in result.stderr
    assert result.stdout == ""


@pytest.mark.skipif(not HAS_SDK, reason="the MCP extra is not installed")
def test_invalid_workspace_scope_is_rejected(tmp_path: Path):
    result = _run("mcp", "serve", "--workspace", str(tmp_path))
    assert result.returncode == 1
    assert "workspace scope rejected" in result.stderr
    assert result.stdout == ""


@pytest.mark.skipif(not HAS_SDK, reason="the MCP extra is not installed")
def test_broken_extra_is_a_fixed_error(tmp_path: Path):
    broken = tmp_path / "broken" / "mcp"
    broken.mkdir(parents=True)
    (broken / "__init__.py").write_text(
        "raise ImportError('broken sdk')\n", encoding="utf-8"
    )
    repo = make_repo(tmp_path)
    env = {"PATH": "/usr/bin:/bin", "HOME": "/tmp", "PYTHONPATH": str(tmp_path / "broken")}
    if os.environ.get("PYTHONPATH"):
        env["PYTHONPATH"] += os.pathsep + os.environ["PYTHONPATH"]
    result = subprocess.run(
        [*CLI, "mcp", "serve", "--workspace", str(repo)],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 1
    assert "could not be loaded" in result.stderr
    assert "lean-weave[mcp]" not in result.stderr
    assert result.stdout == ""


@pytest.mark.skipif(not HAS_SDK, reason="the MCP extra is not installed")
def test_real_repository_help_smoke(tmp_path: Path):
    repo = make_repo(tmp_path)
    result = _run("mcp", "serve", "--help")
    assert result.returncode == 0
    assert "--workspace" in result.stdout
    assert repo.exists()


def test_mcp_approve_help_does_not_import_the_sdk():
    code = (
        "import contextlib, io, sys\n"
        "from lean_weave.cli import main\n"
        "with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):\n"
        "    try:\n"
        "        main(['mcp', 'approve', '--help'])\n"
        "    except SystemExit as exc:\n"
        "        assert exc.code == 0\n"
        "print('mcp' in sys.modules, 'mcp_types' in sys.modules)\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        env={"PATH": "/usr/bin:/bin", "HOME": "/tmp"},
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "False False"


def test_approve_rejects_parent_config(tmp_path: Path):
    result = _run(
        "--config",
        str(tmp_path / "operator.yaml"),
        "mcp",
        "approve",
        FEATURE_ID,
        "--workspace",
        str(tmp_path),
        "--operator-config",
        str(tmp_path / "config.yaml"),
    )
    assert result.returncode == 2
    assert "parent --config" in result.stderr


def test_approve_requires_absolute_paths(tmp_path: Path):
    result = _run(
        "mcp",
        "approve",
        FEATURE_ID,
        "--workspace",
        "relative",
        "--operator-config",
        str(tmp_path / "config.yaml"),
    )
    assert result.returncode == 2
    assert "absolute path" in result.stderr

    result = _run(
        "mcp",
        "approve",
        FEATURE_ID,
        "--workspace",
        str(tmp_path),
        "--operator-config",
        "relative.yaml",
    )
    assert result.returncode == 2
    assert "absolute path" in result.stderr


def test_approve_without_controlling_terminal_fails_closed(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = make_config(tmp_path, make_parser(tmp_path))
    result = subprocess.run(
        [
            *CLI,
            "mcp",
            "approve",
            FEATURE_ID,
            "--workspace",
            str(repo),
            "--operator-config",
            str(config),
        ],
        capture_output=True,
        text=True,
        start_new_session=True,
        env={"PATH": "/usr/bin:/bin", "HOME": "/tmp"},
    )
    assert result.returncode == 1
    assert "tty_unavailable" in result.stderr

