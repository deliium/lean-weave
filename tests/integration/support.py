"""Shared offline fixtures for integration-service tests."""

from __future__ import annotations

import subprocess
from pathlib import Path

from lean_weave.schemas import SCHEMA_VERSION, TokenUsage


def _run(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={
            "PATH": "/usr/bin:/bin",
            "GIT_AUTHOR_NAME": "Fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_NAME": "Fixture",
            "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
            "HOME": str(root),
        },
    )


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env={
            "PATH": "/usr/bin:/bin",
            "GIT_AUTHOR_NAME": "Fixture",
            "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
            "GIT_COMMITTER_NAME": "Fixture",
            "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
            "HOME": str(root),
        },
    ).stdout.strip()


def make_repo(tmp_path: Path, *, name: str = "origin") -> Path:
    root = tmp_path / name
    root.mkdir()
    _run(root, "init", "-q", "-b", "main")
    _run(root, "config", "user.email", "fixture@example.invalid")
    _run(root, "config", "user.name", "Fixture")
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text("value = 1\n", encoding="utf-8")
    (root / "src" / "b.py").write_text("banner = 'hello'\n", encoding="utf-8")
    _run(root, "add", "src/a.py", "src/b.py")
    _run(root, "commit", "-qm", "base")
    return root


def make_parser(tmp_path: Path) -> Path:
    path = tmp_path / "parse.sh"
    path.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    path.chmod(0o755)
    return path


def make_config(
    tmp_path: Path,
    parser: Path,
    *,
    state_dir: str | None = None,
    write_allow: tuple[str, ...] = ("src/a.py",),
    extra: tuple[str, ...] = (),
) -> Path:
    path = tmp_path / "operator.yaml"
    lines = [
        "version: 1",
        "tools:",
        "  write_allow:",
    ]
    lines.extend(f"    - {item}" for item in write_allow)
    lines.extend(
        [
            "  checks:",
            "    - id: parse",
            f"      executable: {parser}",
            "      argv:",
            f"        - {parser}",
            "      timeout_s: 5",
            "      output_bytes_max: 65536",
            "      runs_workspace_code: false",
        ]
    )
    if state_dir is not None:
        lines += ["workflow:", f"  state_dir: {state_dir}"]
    lines.extend(extra)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def plan_response(*, description: str = "change a", task_id: str = "1"):
    return {
        "message": {"role": "assistant", "content": None},
        "structured": {
            "version": SCHEMA_VERSION,
            "goal": "edit one file",
            "settings": {"testing": True, "logging": "verbose", "docs": True},
            "reconciliation": [],
            "tasks": [
                {
                    "id": task_id,
                    "title": "edit",
                    "description": description,
                    "files": ["src/a.py"],
                    "depends_on": [],
                }
            ],
            "commit_checkpoints": [],
        },
        "usage": TokenUsage(prompt_tokens=4, completion_tokens=6, total_tokens=10),
        "usage_reported": True,
    }


def final_response():
    return {
        "message": {"role": "assistant", "content": "done"},
        "usage": TokenUsage(prompt_tokens=4, completion_tokens=6, total_tokens=10),
        "usage_reported": True,
    }
