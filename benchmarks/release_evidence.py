#!/usr/bin/env python3
"""Developer-only V2 release evidence driver.

Stdlib-only so an operator can extract this file as a committed blob and launch
it with ``<pinned-python> -I -B <external>/release_evidence.py``. Never put the
authoring tree on the installed worker's module search path. Product CLI and
wheel packaging defaults are unchanged.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import logging
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import uuid
import zipfile
from pathlib import Path
from typing import Any, Mapping, Sequence

SCHEMA_BUILD_PROOF = "lw-build-proof-v1"
SCHEMA_ARTIFACT_BINDING = "lw-artifact-binding-v1"
SCHEMA_RELEASE_RUN = "lw-release-run-v1"
SCHEMA_RUN_ID_PIN = "lw-run-id-pin-v1"
SCHEMA_BLIND_FREEZE = "lw-blind-freeze-v1"
SCHEMA_EVIDENCE_ENVELOPE = "lw-evidence-envelope-v1"
SCHEMA_OFFLINE_RECEIPT = "lw-offline-receipt-v1"
SCHEMA_LIVE_RECEIPT = "lw-live-receipt-v1"
SCHEMA_RELEASE_DECISION = "lw-release-decision-v1"

STAGE_ORDER = ("offline", "blind", "live")
STAGE_DIGEST_FIELDS = ("config_digest", "dataset_digest", "schedule_digest")
OFFLINE_BASE_OUTPUTS = frozenset(
    {
        "source_report",
        "collection_ledger",
        "ledger",
        "required_nodes",
        "installed_report",
        "installed_comparison",
        "installed_smoke",
        "installed_verification_before",
        "installed_verification_after",
        "workflow_thresholds",
    }
)
OFFLINE_NAMESPACE_ROLES = frozenset(
    {
        "collect",
        "source-pytest",
        "installed-smoke",
        "installed-matrix",
        "installed-compare",
    }
)
OFFLINE_NAMESPACE_OUTPUTS = frozenset(
    f"network_namespace:{role}" for role in OFFLINE_NAMESPACE_ROLES
)
BLIND_REQUIRED_OUTPUTS = frozenset(
    {"capture_index", "capture_seal", "score_result"}
)
REQUIRED_STAGE_OUTPUTS = {
    "offline": OFFLINE_BASE_OUTPUTS | OFFLINE_NAMESPACE_OUTPUTS,
    "blind": BLIND_REQUIRED_OUTPUTS,
    "live": frozenset(),
}

DRIVER_RELATIVE = "benchmarks/release_evidence.py"
FULL_OID_RE = re.compile(r"^[0-9a-f]{40}$")

REASON_COMMIT_INVALID = "commit_invalid"
REASON_STATUS_FAILED = "status_failed"
REASON_SOURCE_TREE_DIRTY = "source_tree_dirty"
REASON_BUILD_FAILED = "build_failed"
REASON_WHEEL_MISMATCH = "wheel_mismatch"
REASON_BINDING_INCOMPLETE = "binding_incomplete"
REASON_BINDING_MISMATCH = "binding_mismatch"
REASON_INSTALLED_UNVERIFIED = "installed_wheel_unverified"
REASON_OFFLINE_FAILED = "offline_failed"
REASON_REQUIRED_NODE_MISSING = "required_node_missing"
REASON_SCHEDULE_INCOMPLETE = "schedule_incomplete"
REASON_ARTIFACT_CHANGED = "artifact_changed"
REASON_HOLDOUT_MISSING = "holdout_missing"
REASON_HOLDOUT_INVALID = "holdout_invalid"
REASON_RUN_PIN_MISSING = "run_pin_missing"
REASON_RUN_PIN_MISMATCH = "run_pin_mismatch"
REASON_RUN_IDENTITY_MISMATCH = "run_identity_mismatch"
REASON_PREREGISTRATION_INVALID = "preregistration_invalid"
REASON_RECEIPT_MISMATCH = "receipt_mismatch"
REASON_OUTPUT_MISSING = "output_missing"
REASON_OUTPUT_DIGEST_MISMATCH = "output_digest_mismatch"
REASON_PAIR_INCOMPLETE = "pair_incomplete"
REASON_CAPTURE_NONDETERMINISTIC = "capture_nondeterministic"
REASON_SCOPE_BUDGET = "scope_or_budget_violation"
REASON_FIXTURE_CHANGED = "fixture_changed"
REASON_LIVE_INCONCLUSIVE = "live_inconclusive"

log = logging.getLogger("lean_weave.release_evidence")


def _configure_logging() -> None:
    selected = (
        os.getenv("LEAN_WEAVE_LOG_LEVEL") or os.getenv("LOG_LEVEL") or "INFO"
    ).upper()
    level = getattr(logging, selected, logging.INFO)
    if not isinstance(level, int):
        level = logging.INFO
    logging.basicConfig(
        level=level,
        format="%(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )


def sha256_bytes(payload: bytes) -> str:
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def canonical_digest(payload: Mapping[str, Any] | list[Any] | str) -> str:
    """Match ``lean_weave.benchmark.conditions.canonical_digest`` exactly."""

    if isinstance(payload, str):
        encoded = payload.encode("utf-8")
    else:
        encoded = json.dumps(
            payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
        ).encode("utf-8")
    return sha256_bytes(encoded)


def _redact_path(path: Path | str) -> str:
    name = Path(path).name
    return f"<path>/{name}"


def _atomic_write_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_text(
            json.dumps(payload, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)


def _load_json(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("json_root_not_object")
    return raw


def _load_json_list(path: Path) -> list[Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, list):
        raise ValueError("json_root_not_list")
    return raw


def write_exclusive_json(path: Path, payload: Mapping[str, Any]) -> Path:
    """Create-once publication: never overwrite an existing evidence file.

    A same-directory hard link provides no-replace semantics on supported
    Linux filesystems; a filesystem without them fails closed instead of
    silently falling back to a racy ``exists`` + ``replace`` sequence.
    """

    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(tmp, path)
        except FileExistsError:
            raise
        except OSError as exc:
            raise RuntimeError("exclusive_publication_unsupported") from exc
        try:
            directory_fd = os.open(path.parent, os.O_RDONLY)
        except OSError:
            return path
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        return path
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)


def _git(
    repo: Path,
    *args: str,
    git_exe: str,
    env: Mapping[str, str] | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    cleaned = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("GIT_") and key not in {"HOME", "XDG_CONFIG_HOME"}
    }
    if env:
        cleaned.update(env)
    cleaned["GIT_CONFIG_GLOBAL"] = "/dev/null"
    cleaned["GIT_CONFIG_SYSTEM"] = "/dev/null"
    cleaned["GIT_TERMINAL_PROMPT"] = "0"
    cleaned["GIT_OPTIONAL_LOCKS"] = "0"
    log.debug(
        "git_exec stage=%s args=%s",
        args[0] if args else "?",
        list(args[:6]),
    )
    return subprocess.run(
        [git_exe, "-C", str(repo), *args],
        check=check,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=cleaned,
    )


def _require_full_commit(repo: Path, commit: str, git_exe: str) -> str:
    if not FULL_OID_RE.fullmatch(commit):
        raise ValueError(REASON_COMMIT_INVALID)
    try:
        resolved = _git(
            repo, "rev-parse", "--verify", f"{commit}^{{commit}}", git_exe=git_exe
        ).stdout.strip()
    except subprocess.CalledProcessError as exc:
        raise ValueError(REASON_COMMIT_INVALID) from exc
    if resolved != commit:
        raise ValueError(REASON_COMMIT_INVALID)
    # Reject tags / annotated objects that happen to resolve to the same OID.
    kind = _git(repo, "cat-file", "-t", commit, git_exe=git_exe).stdout.strip()
    if kind != "commit":
        raise ValueError(REASON_COMMIT_INVALID)
    return commit


def _commit_tree(repo: Path, commit: str, git_exe: str) -> str:
    return _git(repo, "rev-parse", f"{commit}^{{tree}}", git_exe=git_exe).stdout.strip()


def _status_z(repo: Path, git_exe: str) -> bytes:
    completed = subprocess.run(
        [
            git_exe,
            "-C",
            str(repo),
            "status",
            "--porcelain=v1",
            "-z",
            "--untracked-files=all",
            "--ignored=matching",
        ],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={
            **{
                key: value
                for key, value in os.environ.items()
                if not key.startswith("GIT_")
            },
            "GIT_CONFIG_GLOBAL": "/dev/null",
            "GIT_CONFIG_SYSTEM": "/dev/null",
            "GIT_TERMINAL_PROMPT": "0",
        },
    )
    if completed.returncode != 0:
        raise RuntimeError(REASON_STATUS_FAILED)
    return completed.stdout


def _observe_clean(repo: Path, git_exe: str) -> dict[str, Any]:
    try:
        status = _status_z(repo, git_exe)
    except RuntimeError:
        return {"ok": False, "clean": False, "reason": REASON_STATUS_FAILED}
    clean = status == b""
    return {
        "ok": True,
        "clean": clean,
        "reason": None if clean else REASON_SOURCE_TREE_DIRTY,
        "status_digest": sha256_bytes(status),
    }


def _verify_tracked_bytes(repo: Path, commit: str, git_exe: str) -> None:
    """Compare worktree tracked bytes against ls-tree/raw blobs."""

    listing = _git(
        repo, "ls-tree", "-r", "-z", commit, git_exe=git_exe
    ).stdout.encode("utf-8")
    entries = [item for item in listing.split(b"\0") if item]
    for entry in entries:
        # mode SP type SP sha TAB path
        meta, path_bytes = entry.split(b"\t", 1)
        parts = meta.split(b" ")
        if len(parts) != 3:
            raise RuntimeError("tree_entry_invalid")
        mode, kind, blob = parts
        path = path_bytes.decode("utf-8", errors="surrogateescape")
        if kind != b"blob":
            raise RuntimeError("unsupported_tree_entry")
        if mode not in {b"100644", b"100755"}:
            raise RuntimeError("unsupported_tree_mode")
        target = repo / path
        if not target.is_file() or target.is_symlink():
            raise RuntimeError("tracked_path_missing_or_link")
        blob_bytes = subprocess.run(
            [git_exe, "-C", str(repo), "cat-file", "blob", blob.decode("ascii")],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ).stdout
        actual = target.read_bytes()
        if actual != blob_bytes:
            raise RuntimeError("tracked_bytes_mismatch")
        executable = bool(target.stat().st_mode & stat.S_IXUSR)
        if mode == b"100755" and not executable:
            raise RuntimeError("tracked_mode_mismatch")
        if mode == b"100644" and executable:
            raise RuntimeError("tracked_mode_mismatch")


def _driver_blob_id(repo: Path, commit: str, git_exe: str) -> tuple[str, str]:
    listing = _git(
        repo, "ls-tree", "-r", commit, "--", DRIVER_RELATIVE, git_exe=git_exe
    ).stdout.strip()
    if not listing:
        raise RuntimeError("driver_missing_from_commit")
    # mode type sha\tpath
    meta = listing.split("\t", 1)[0].split()
    blob_id = meta[2]
    digest = sha256_bytes(
        subprocess.run(
            [git_exe, "-C", str(repo), "cat-file", "blob", blob_id],
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ).stdout
    )
    return blob_id, digest


def _self_check(repo: Path, commit: str, git_exe: str) -> dict[str, Any]:
    """Fail closed when the running driver bytes differ from the committed blob."""

    blob_id, digest = _driver_blob_id(repo, commit, git_exe)
    here = Path(__file__).resolve()
    if here.is_file():
        local = sha256_file(here)
        if local != digest:
            log.error(
                "driver_bytes_mismatch blob=%s",
                blob_id[:12],
            )
            raise RuntimeError("driver_bytes_mismatch")
    return {"blob_id": blob_id, "digest": digest, "relative": DRIVER_RELATIVE}


def _commit_source_date_epoch(repo: Path, commit: str, git_exe: str) -> str:
    """Return SOURCE_DATE_EPOCH seconds derived from the commit author time."""

    value = _git(
        repo, "show", "-s", "--format=%ct", commit, git_exe=git_exe
    ).stdout.strip()
    if not value.isdigit():
        raise RuntimeError("commit_time_invalid")
    return value


BUILD_INPUT_LEGACY_KEYS = ("python", "git", "uv", "mode")
BUILD_INPUT_RELEASE_KEYS = (
    "tool_sha256",
    "build_constraints",
    "build_constraints_sha256",
    "wheelhouse",
    "wheelhouse_sha256",
    "wheel_filename",
    "build_requirement",
    "build_requirement_wheel",
    "environment",
)
BUILD_TOOL_NAMES = ("python", "git", "uv")


def _resolve_tool(name: str, value: str) -> Path | None:
    candidate = Path(value)
    if candidate.is_file():
        return candidate
    found = shutil.which(value)
    return Path(found) if found else None


def _validate_tool_pins(inputs: Mapping[str, Any]) -> None:
    pins = inputs.get("tool_sha256")
    if not isinstance(pins, Mapping):
        raise ValueError("build_inputs_missing:tool_sha256")
    for name in BUILD_TOOL_NAMES:
        if name not in pins:
            raise ValueError(f"build_inputs_missing:tool_sha256.{name}")
        executable = _resolve_tool(name, str(inputs[name]))
        if executable is None or not executable.is_file():
            raise ValueError(f"build_inputs_tool_missing:{name}")
        if sha256_file(executable) != str(pins[name]):
            raise ValueError(f"build_inputs_tool_mismatch:{name}")


def _validate_wheelhouse(inputs: Mapping[str, Any]) -> None:
    wheelhouse = Path(str(inputs["wheelhouse"]))
    pins = inputs.get("wheelhouse_sha256")
    if not wheelhouse.is_dir():
        raise ValueError("build_inputs_missing:wheelhouse")
    if not isinstance(pins, Mapping) or not pins:
        raise ValueError("build_inputs_missing:wheelhouse_sha256")
    actual = {item.name: sha256_file(item) for item in sorted(wheelhouse.glob("*.whl"))}
    if set(actual) != set(pins):
        raise ValueError("build_inputs_wheelhouse_inventory_mismatch")
    for name, digest in pins.items():
        if actual.get(name) != str(digest):
            raise ValueError(f"build_inputs_wheel_mismatch:{name}")
    requirement_wheel = str(inputs.get("build_requirement_wheel") or "")
    if not requirement_wheel or requirement_wheel not in actual:
        raise ValueError("build_inputs_missing:build_requirement_wheel")


def _validate_build_inputs_strict(inputs: Mapping[str, Any]) -> None:
    if str(inputs.get("mode")) != "real":
        raise ValueError("build_inputs_mode_not_release")
    for key in BUILD_INPUT_RELEASE_KEYS:
        if key not in inputs or inputs[key] in (None, "", {}, []):
            raise ValueError(f"build_inputs_missing:{key}")
    _validate_tool_pins(inputs)
    constraints = Path(str(inputs["build_constraints"]))
    if not constraints.is_file():
        raise ValueError("build_inputs_missing:build_constraints")
    if sha256_file(constraints) != str(inputs["build_constraints_sha256"]):
        raise ValueError("build_inputs_constraints_mismatch")
    requirement = str(inputs["build_requirement"])
    if not re.fullmatch(r"[A-Za-z0-9_.-]+==[A-Za-z0-9_.+-]+", requirement):
        raise ValueError("build_inputs_requirement_invalid")
    environment = inputs.get("environment")
    if not isinstance(environment, Mapping):
        raise ValueError("build_inputs_missing:environment")
    if environment.get("timezone") != "UTC":
        raise ValueError("build_inputs_environment_invalid")
    if environment.get("source_date_epoch") not in {"commit_author_time"}:
        raise ValueError("build_inputs_environment_invalid")
    _validate_wheelhouse(inputs)


def _build_inputs_identity(inputs: Mapping[str, Any]) -> dict[str, Any]:
    """Return the normalized identity copied into an artifact binding."""

    return {
        "tool_sha256": dict(inputs["tool_sha256"]),
        "build_constraints_sha256": str(inputs["build_constraints_sha256"]),
        "wheelhouse_sha256": dict(inputs["wheelhouse_sha256"]),
        "wheel_filename": str(inputs["wheel_filename"]),
        "build_requirement": str(inputs["build_requirement"]),
        "build_requirement_wheel": str(inputs["build_requirement_wheel"]),
        "environment": dict(inputs["environment"]),
    }


def _load_build_inputs(path: Path, *, strict: bool = False) -> dict[str, Any]:
    data = _load_json(path)
    for key in BUILD_INPUT_LEGACY_KEYS:
        if key not in data:
            raise ValueError(f"build_inputs_missing:{key}")
    if strict:
        _validate_build_inputs_strict(data)
    return data


def _new_attempt_dir(output: Path) -> Path:
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    attempt = output / f"build-{stamp}-{uuid.uuid4().hex[:8]}"
    attempt.mkdir(parents=True, exist_ok=False)
    return attempt


def _write_synthetic_wheel(directory: Path, filename: str, payload: bytes) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / filename
    path.write_bytes(payload)
    return path


def _run_real_uv_build(
    *,
    worktree: Path,
    out_dir: Path,
    inputs: Mapping[str, Any],
    source_date_epoch: str,
) -> tuple[int, Path | None, str | None]:
    python = str(inputs["python"])
    uv = str(inputs["uv"])
    wheelhouse = Path(str(inputs["wheelhouse"]))
    constraints = Path(str(inputs["build_constraints"]))
    expected_name = inputs.get("wheel_filename")
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith("UV_")
    }
    env.update(
        {
            "HOME": str(inputs["home"]),
            "TMPDIR": str(inputs["tmpdir"]),
            "XDG_CACHE_HOME": str(inputs["cache"]),
            "SOURCE_DATE_EPOCH": source_date_epoch,
            "TZ": "UTC",
            "LC_ALL": "C",
            "LANG": "C",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    argv = [
        uv,
        "--no-config",
        "--offline",
        "build",
        "--force-pep517",
        "--wheel",
        "--python",
        python,
        "--no-python-downloads",
        "--no-index",
        "--find-links",
        str(wheelhouse),
        "--build-constraints",
        str(constraints),
        "--require-build-hashes",
        "--out-dir",
        str(out_dir),
        str(worktree),
    ]
    log.debug(
        "uv_build argv_digest=%s source_date_epoch=%s",
        canonical_digest(argv),
        source_date_epoch,
    )
    completed = subprocess.run(
        argv,
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env=env,
        cwd=str(inputs["external_cwd"]),
    )
    if completed.returncode != 0:
        log.error("build_failed code=%s", completed.returncode)
        return completed.returncode, None, REASON_BUILD_FAILED
    wheels = sorted(out_dir.glob("*.whl"))
    if len(wheels) != 1:
        return completed.returncode, None, REASON_BUILD_FAILED
    if expected_name and wheels[0].name != str(expected_name):
        return completed.returncode, None, REASON_BUILD_FAILED
    return 0, wheels[0], None


def _add_worktree(
    repo: Path,
    commit: str,
    target: Path,
    git_exe: str,
) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    _git(
        repo,
        "worktree",
        "add",
        "--detach",
        str(target),
        commit,
        git_exe=git_exe,
    )


def _remove_worktree(repo: Path, target: Path, git_exe: str) -> None:
    if not target.exists():
        return
    try:
        _git(repo, "worktree", "remove", str(target), git_exe=git_exe)
        return
    except subprocess.CalledProcessError:
        log.debug("worktree_remove_retry path=%s", _redact_path(target))
    try:
        _git(repo, "worktree", "remove", "--force", str(target), git_exe=git_exe)
    except subprocess.CalledProcessError:
        shutil.rmtree(target, ignore_errors=True)
        try:
            _git(repo, "worktree", "prune", git_exe=git_exe, check=False)
        except Exception:  # noqa: BLE001 — best-effort cleanup
            log.debug("worktree_prune_failed path=%s", _redact_path(target))


def cmd_build(args: argparse.Namespace) -> int:
    started = time.monotonic()
    repo = Path(args.repo).resolve()
    output = Path(args.output).resolve()
    inputs_path = Path(args.build_inputs).resolve()
    attempt = _new_attempt_dir(output)
    log.info("build_start commit=%s attempt=%s", args.commit[:12], attempt.name)

    errors: list[str] = []
    proof: dict[str, Any] = {
        "schema": SCHEMA_BUILD_PROOF,
        "commit": None,
        "tree": None,
        "driver": None,
        "builds": [],
        "matching": False,
        "errors": errors,
        "tool": {},
        "inputs_digest": None,
    }
    try:
        inputs = _load_build_inputs(inputs_path)
        git_exe = str(inputs["git"])
        commit = _require_full_commit(repo, args.commit, git_exe)
        tree = _commit_tree(repo, commit, git_exe)
        proof["commit"] = commit
        proof["tree"] = tree
        proof["driver"] = _self_check(repo, commit, git_exe)
        proof["inputs_digest"] = sha256_file(inputs_path)
        proof["tool"] = {
            "python": str(inputs["python"]),
            "git": git_exe,
            "uv": str(inputs.get("uv", "")),
            "mode": str(inputs["mode"]),
        }
        mode = str(inputs["mode"])
        expected_name = str(inputs.get("wheel_filename", "lean_weave-0.1.0-py3-none-any.whl"))
        synthetic_payload = inputs.get("synthetic_wheel_bytes")
        if "source_date_epoch" in inputs and inputs["source_date_epoch"] is not None:
            source_date_epoch = str(inputs["source_date_epoch"])
        else:
            source_date_epoch = _commit_source_date_epoch(repo, commit, git_exe)
        proof["tool"]["source_date_epoch"] = source_date_epoch
        digests: list[str] = []
        names: list[str] = []

        for index in (1, 2):
            build_root = attempt / f"worktree-{index}"
            wheel_dir = attempt / f"wheels-{index}"
            wheel_dir.mkdir(parents=True, exist_ok=True)
            build_record: dict[str, Any] = {
                "index": index,
                "before": None,
                "after": None,
                "exit_status": None,
                "wheel_filename": None,
                "wheel_sha256": None,
                "preserved_relative": None,
                "reason": None,
            }
            try:
                _add_worktree(repo, commit, build_root, git_exe)
                before = _observe_clean(build_root, git_exe)
                build_record["before"] = before
                if not before["ok"] or not before["clean"]:
                    reason = before.get("reason") or REASON_SOURCE_TREE_DIRTY
                    build_record["reason"] = reason
                    errors.append(reason)
                    proof["builds"].append(build_record)
                    continue
                if mode != "synthetic":
                    _verify_tracked_bytes(build_root, commit, git_exe)
                if mode == "synthetic":
                    if not isinstance(synthetic_payload, str):
                        raise RuntimeError("synthetic_payload_missing")
                    payload = bytes.fromhex(synthetic_payload)
                    wheel = _write_synthetic_wheel(wheel_dir, expected_name, payload)
                    build_record["exit_status"] = 0
                else:
                    code, wheel, reason = _run_real_uv_build(
                        worktree=build_root,
                        out_dir=wheel_dir,
                        inputs={
                            **inputs,
                            "home": str(attempt / f"home-{index}"),
                            "tmpdir": str(attempt / f"tmp-{index}"),
                            "cache": str(attempt / f"cache-{index}"),
                            "external_cwd": str(attempt / "cwd"),
                        },
                        source_date_epoch=source_date_epoch,
                    )
                    build_record["exit_status"] = code
                    if reason:
                        build_record["reason"] = reason
                        errors.append(reason)
                        after = _observe_clean(build_root, git_exe)
                        build_record["after"] = after
                        proof["builds"].append(build_record)
                        continue
                assert wheel is not None
                after = _observe_clean(build_root, git_exe)
                build_record["after"] = after
                if not after["ok"] or not after["clean"]:
                    reason = after.get("reason") or REASON_SOURCE_TREE_DIRTY
                    build_record["reason"] = reason
                    errors.append(reason)
                digest = sha256_file(wheel)
                build_record["wheel_filename"] = wheel.name
                build_record["wheel_sha256"] = digest
                # Keep a stable copy under artifacts/
                artifacts = attempt / "artifacts"
                artifacts.mkdir(exist_ok=True)
                preserved = artifacts / f"build{index}-{wheel.name}"
                shutil.copy2(wheel, preserved)
                build_record["preserved_relative"] = f"artifacts/{preserved.name}"
                digests.append(digest)
                names.append(wheel.name)
            except Exception as exc:  # noqa: BLE001 — record and continue second build
                reason = str(exc) or REASON_BUILD_FAILED
                log.error("build_exception index=%s reason=%s", index, reason)
                build_record["reason"] = reason
                errors.append(reason)
            finally:
                _remove_worktree(repo, build_root, git_exe)
            proof["builds"].append(build_record)

        if (
            len(digests) == 2
            and digests[0] == digests[1]
            and names[0] == names[1]
            and not errors
        ):
            proof["matching"] = True
            proof["wheel_filename"] = names[0]
            proof["wheel_sha256"] = digests[0]
        else:
            if len(digests) == 2 and digests[0] != digests[1]:
                errors.append(REASON_WHEEL_MISMATCH)
            proof["matching"] = False
    except Exception as exc:  # noqa: BLE001
        reason = str(exc) or REASON_BUILD_FAILED
        log.error("build_aborted reason=%s", reason)
        errors.append(reason)
        proof["matching"] = False

    proof["errors"] = list(dict.fromkeys(errors))
    proof["duration_ms"] = int((time.monotonic() - started) * 1000)
    _atomic_write_json(attempt / "build-proof.json", proof)
    log.info(
        "build_done matching=%s errors=%s duration_ms=%s",
        proof["matching"],
        proof["errors"],
        proof["duration_ms"],
    )
    print(json.dumps({"attempt": attempt.name, "matching": proof["matching"]}, sort_keys=True))
    return 0 if proof["matching"] else 1


def _resolve_under(root: Path, relative: str) -> Path:
    if Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise ValueError("path_escape")
    target = (root / relative).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError("path_escape") from exc
    return target


def _binding_payload_without_id(manifest: Mapping[str, Any]) -> dict[str, Any]:
    payload = {key: value for key, value in manifest.items() if key != "artifact_id"}
    return payload


def build_artifact_binding(
    *,
    evidence_root: Path,
    proof: Mapping[str, Any],
    wheel_relative: str,
    lock_digest: str,
    pyproject_digest: str,
    tool: Mapping[str, Any],
) -> dict[str, Any]:
    wheel_path = _resolve_under(evidence_root, wheel_relative)
    if not wheel_path.is_file():
        raise ValueError(REASON_BINDING_INCOMPLETE)
    wheel_hash = sha256_file(wheel_path)
    if proof.get("wheel_sha256") not in {None, wheel_hash}:
        # When proof carries the matching digest it must equal the file.
        if proof.get("matching") and proof.get("wheel_sha256") != wheel_hash:
            raise ValueError(REASON_BINDING_MISMATCH)
    body = {
        "schema": SCHEMA_ARTIFACT_BINDING,
        "commit": proof.get("commit"),
        "tree": proof.get("tree"),
        "wheel_relative": wheel_relative,
        "wheel_sha256": wheel_hash,
        "lock_digest": lock_digest,
        "pyproject_digest": pyproject_digest,
        "tool": dict(tool),
        "build_proof": dict(proof),
        "build_proof_digest": canonical_digest(dict(proof)),
    }
    artifact_id = canonical_digest(body)
    return {**body, "artifact_id": artifact_id}


def _proof_clean_observations(proof: Mapping[str, Any]) -> bool:
    builds = proof.get("builds")
    if not isinstance(builds, list) or len(builds) != 2:
        return False
    seen_indexes: set[int] = set()
    for item in builds:
        if not isinstance(item, dict):
            return False
        if not isinstance(item.get("before"), dict) or not isinstance(item.get("after"), dict):
            return False
        if item.get("exit_status") not in (0, None):
            return False
        index = item.get("index")
        if index not in (1, 2) or index in seen_indexes:
            return False
        seen_indexes.add(index)
        for key in ("before", "after"):
            obs = item.get(key) or {}
            if not obs.get("ok") or not obs.get("clean"):
                return False
    return seen_indexes == {1, 2}


def _proof_preserved_references(
    *,
    evidence_root: Path,
    proof_path: Path,
    proof: Mapping[str, Any],
) -> list[str]:
    """Resolve preserved builds to normalized evidence-root-relative references."""

    builds = proof.get("builds")
    if not isinstance(builds, list) or len(builds) != 2:
        raise ValueError(REASON_BINDING_INCOMPLETE)
    references: list[str] = []
    for item in builds:
        if not isinstance(item, dict):
            raise ValueError(REASON_BINDING_INCOMPLETE)
        relative = item.get("preserved_relative")
        if not isinstance(relative, str) or not relative:
            raise ValueError(REASON_BINDING_INCOMPLETE)
        resolved = None
        for base in (proof_path.parent, evidence_root):
            try:
                candidate = _resolve_under(base, relative)
            except ValueError:
                continue
            if candidate.is_file():
                resolved = candidate
                break
        if resolved is None:
            raise ValueError(REASON_BINDING_INCOMPLETE)
        try:
            normalized = resolved.relative_to(evidence_root.resolve()).as_posix()
        except ValueError:
            raise ValueError(REASON_BINDING_INCOMPLETE) from None
        references.append(normalized)
    return references


def _recheck_preserved_wheels(
    *,
    evidence_root: Path,
    proof: Mapping[str, Any],
    expected_sha256: str,
    normalized_references: Sequence[str] | None = None,
) -> list[str]:
    errors: list[str] = []
    builds = proof.get("builds")
    if not isinstance(builds, list) or len(builds) != 2:
        return [REASON_BINDING_INCOMPLETE]
    references: list[str] = list(normalized_references or [])
    if not references:
        for item in builds:
            if isinstance(item, Mapping) and isinstance(item.get("preserved_relative"), str):
                references.append(str(item["preserved_relative"]))
    if len(references) != 2:
        return [REASON_BINDING_INCOMPLETE]
    expected_digests = [
        item.get("wheel_sha256") if isinstance(item, Mapping) else None for item in builds
    ]
    seen: set[str] = set()
    for index, relative in enumerate(references):
        digest = expected_digests[index]
        if digest != expected_sha256:
            errors.append(REASON_BINDING_MISMATCH)
        try:
            path = _resolve_under(evidence_root, relative)
        except ValueError:
            errors.append(REASON_BINDING_INCOMPLETE)
            continue
        if relative in seen or not path.is_file() or path.is_symlink():
            errors.append(REASON_BINDING_MISMATCH)
            continue
        seen.add(relative)
        if sha256_file(path) != expected_sha256:
            errors.append(REASON_BINDING_MISMATCH)
    if len(seen) != 2:
        errors.append(REASON_BINDING_INCOMPLETE)
    return list(dict.fromkeys(errors))


def bind_artifact(
    *,
    repo: Path,
    commit: str,
    evidence_root: Path,
    proof_path: Path,
    build_inputs_path: Path,
    git_exe: str | None = None,
) -> dict[str, Any]:
    """Validate a build proof and publish the create-once artifact binding."""

    inputs = _load_build_inputs(build_inputs_path, strict=True)
    git = git_exe or str(inputs.get("git") or shutil.which("git") or "git")
    commit = _require_full_commit(repo, commit, git)
    tree = _commit_tree(repo, commit, git)
    proof = _load_json(proof_path)
    if proof.get("schema") != SCHEMA_BUILD_PROOF:
        raise ValueError(REASON_BINDING_INCOMPLETE)
    if proof.get("commit") != commit or proof.get("tree") != tree:
        raise ValueError(REASON_BINDING_MISMATCH)
    if not proof.get("matching") or proof.get("errors"):
        raise ValueError(REASON_BUILD_FAILED)
    if not _proof_clean_observations(proof):
        raise ValueError(REASON_BINDING_INCOMPLETE)
    expected_name = str(inputs["wheel_filename"])
    wheel_digest = proof.get("wheel_sha256")
    if not isinstance(wheel_digest, str) or not wheel_digest.startswith("sha256:"):
        raise ValueError(REASON_BINDING_INCOMPLETE)
    if proof.get("wheel_filename") != expected_name:
        raise ValueError(REASON_BINDING_MISMATCH)
    references = _proof_preserved_references(
        evidence_root=evidence_root, proof_path=proof_path, proof=proof
    )
    for relative in references:
        path = _resolve_under(evidence_root, relative)
        if not path.is_file() or path.is_symlink():
            raise ValueError(REASON_BINDING_INCOMPLETE)
        if path.name != expected_name and not path.name.endswith(expected_name):
            raise ValueError(REASON_BINDING_MISMATCH)
        if sha256_file(path) != wheel_digest:
            raise ValueError(REASON_BINDING_MISMATCH)
    tool = proof.get("tool") or {}
    for name in BUILD_TOOL_NAMES:
        if str(tool.get(name)) != str(inputs[name]):
            raise ValueError(REASON_BINDING_MISMATCH)
    lock_digest, pyproject_digest, driver = _committed_identity(
        repo=repo, commit=commit, git_exe=git
    )
    inputs_digest = sha256_file(build_inputs_path)
    body = {
        "schema": SCHEMA_ARTIFACT_BINDING,
        "commit": commit,
        "tree": tree,
        "wheel_relative": references[0],
        "wheel_sha256": wheel_digest,
        "lock_digest": lock_digest,
        "pyproject_digest": pyproject_digest,
        "driver": driver,
        "tool": {
            "python": str(inputs["python"]),
            "git": git,
            "uv": str(inputs["uv"]),
            "mode": str(inputs["mode"]),
            "build_requirement": str(inputs["build_requirement"]),
            "environment": dict(inputs["environment"]),
        },
        "build_proof": dict(proof),
        "build_proof_digest": canonical_digest(dict(proof)),
        "build_proof_relative": proof_path.resolve().relative_to(evidence_root.resolve()).as_posix(),
        "build_proof_raw_digest": sha256_file(proof_path),
        "preserved_relative_root": list(references),
        "build_inputs_digest": inputs_digest,
        "build_inputs_identity": _build_inputs_identity(inputs),
    }
    artifact_id = canonical_digest(body)
    return {**body, "artifact_id": artifact_id}


def _committed_identity(*, repo: Path, commit: str, git_exe: str) -> tuple[str, str, dict[str, Any]]:
    lock = subprocess.run(
        [git_exe, "-C", str(repo), "show", f"{commit}:uv.lock"],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout
    pyproject = subprocess.run(
        [git_exe, "-C", str(repo), "show", f"{commit}:pyproject.toml"],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout
    driver = _driver_blob_id(repo, commit, git_exe)
    return (
        sha256_bytes(lock),
        sha256_bytes(pyproject),
        {"blob_id": driver[0], "digest": driver[1], "relative": DRIVER_RELATIVE},
    )


def verify_artifact_binding(
    *,
    manifest_path: Path,
    repo: Path,
    git_exe: str | None = None,
    build_inputs_path: Path | None = None,
    require_release_provenance: bool = False,
) -> dict[str, Any]:
    log.info("verify_binding_start manifest=%s", _redact_path(manifest_path))
    manifest = _load_json(manifest_path)
    errors: list[str] = []
    if manifest.get("schema") != SCHEMA_ARTIFACT_BINDING:
        errors.append(REASON_BINDING_INCOMPLETE)
    evidence_root = manifest_path.parent.resolve()
    try:
        wheel_rel = str(manifest["wheel_relative"])
        wheel_path = _resolve_under(evidence_root, wheel_rel)
    except (KeyError, ValueError):
        errors.append(REASON_BINDING_INCOMPLETE)
        wheel_path = None
    expected_id = manifest.get("artifact_id")
    recomputed = canonical_digest(_binding_payload_without_id(manifest))
    if expected_id != recomputed:
        errors.append(REASON_BINDING_MISMATCH)
    if wheel_path is not None and wheel_path.is_file():
        actual = sha256_file(wheel_path)
        if actual != manifest.get("wheel_sha256"):
            errors.append(REASON_BINDING_MISMATCH)
    else:
        errors.append(REASON_BINDING_INCOMPLETE)
    commit = manifest.get("commit")
    tree = manifest.get("tree")
    git = git_exe or shutil.which("git") or "git"
    if isinstance(commit, str) and FULL_OID_RE.fullmatch(commit):
        try:
            _require_full_commit(repo, commit, git)
            actual_tree = _commit_tree(repo, commit, git)
            if tree != actual_tree:
                errors.append(REASON_BINDING_MISMATCH)
            lock_digest, pyproject_digest, driver = _committed_identity(
                repo=repo, commit=commit, git_exe=git
            )
            if lock_digest != manifest.get("lock_digest"):
                errors.append(REASON_BINDING_MISMATCH)
            if pyproject_digest != manifest.get("pyproject_digest"):
                errors.append(REASON_BINDING_MISMATCH)
            recorded_driver = manifest.get("driver")
            if isinstance(recorded_driver, Mapping):
                if recorded_driver.get("digest") != driver["digest"]:
                    errors.append(REASON_BINDING_MISMATCH)
            elif require_release_provenance:
                errors.append(REASON_BINDING_INCOMPLETE)
        except (subprocess.CalledProcessError, ValueError, RuntimeError):
            errors.append(REASON_BINDING_MISMATCH)
    else:
        errors.append(REASON_BINDING_INCOMPLETE)
    proof = manifest.get("build_proof")
    if not isinstance(proof, dict) or not proof.get("matching"):
        errors.append(REASON_BINDING_INCOMPLETE)
    else:
        if manifest.get("build_proof_digest") != canonical_digest(proof):
            errors.append(REASON_BINDING_MISMATCH)
        if proof.get("commit") != manifest.get("commit") or proof.get("tree") != manifest.get("tree"):
            errors.append(REASON_BINDING_MISMATCH)
        if proof.get("wheel_sha256") != manifest.get("wheel_sha256"):
            errors.append(REASON_BINDING_MISMATCH)
        recorded_name = proof.get("wheel_filename")
        identity = manifest.get("build_inputs_identity")
        if isinstance(identity, Mapping) and recorded_name != identity.get("wheel_filename"):
            errors.append(REASON_BINDING_MISMATCH)
        if not _proof_clean_observations(proof):
            errors.append(REASON_BINDING_INCOMPLETE)
        errors.extend(
            _recheck_preserved_wheels(
                evidence_root=evidence_root,
                proof=proof,
                expected_sha256=str(manifest.get("wheel_sha256") or ""),
                normalized_references=manifest.get("preserved_relative_root"),
            )
        )
        if "build_proof_relative" in manifest or require_release_provenance:
            proof_relative = manifest.get("build_proof_relative")
            if not isinstance(proof_relative, str) or not proof_relative:
                errors.append(REASON_BINDING_INCOMPLETE)
            else:
                try:
                    proof_path = _resolve_under(evidence_root, proof_relative)
                except ValueError:
                    errors.append(REASON_BINDING_INCOMPLETE)
                else:
                    if not proof_path.is_file():
                        errors.append(REASON_BINDING_INCOMPLETE)
                    elif sha256_file(proof_path) != manifest.get("build_proof_raw_digest"):
                        errors.append(REASON_BINDING_MISMATCH)
    inputs_digest = manifest.get("build_inputs_digest")
    if build_inputs_path is not None:
        try:
            inputs = _load_build_inputs(build_inputs_path, strict=True)
        except (ValueError, OSError):
            errors.append(REASON_BINDING_MISMATCH)
        else:
            if sha256_file(build_inputs_path) != inputs_digest:
                errors.append(REASON_BINDING_MISMATCH)
            identity = manifest.get("build_inputs_identity")
            if not isinstance(identity, Mapping) or dict(identity) != _build_inputs_identity(inputs):
                errors.append(REASON_BINDING_MISMATCH)
    elif require_release_provenance:
        errors.append(REASON_BINDING_INCOMPLETE)
    result = {
        "ok": not errors,
        "artifact_id": expected_id,
        "errors": list(dict.fromkeys(errors)),
        "schema": SCHEMA_ARTIFACT_BINDING,
        "commit": commit,
        "tree": tree,
        "wheel_sha256": manifest.get("wheel_sha256"),
        "build_inputs_digest": inputs_digest,
    }
    log.info("verify_binding_done ok=%s errors=%s", result["ok"], result["errors"])
    return result


def _parse_wheel_record(wheel_path: Path) -> list[tuple[str, str | None, str | None]]:
    """Return RECORD rows as (path, hash_algo_digest, size)."""

    rows: list[tuple[str, str | None, str | None]] = []
    with zipfile.ZipFile(wheel_path) as archive:
        record_name = next(
            (
                name
                for name in archive.namelist()
                if name.endswith(".dist-info/RECORD")
            ),
            None,
        )
        if record_name is None:
            raise ValueError("wheel_record_missing")
        text = archive.read(record_name).decode("utf-8")
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = line.split(",")
        path = parts[0]
        digest = parts[1] if len(parts) > 1 and parts[1] else None
        size = parts[2] if len(parts) > 2 and parts[2] else None
        rows.append((path, digest, size))
    return rows


def _record_digest_matches(payload: bytes, recorded: str) -> bool:
    if not recorded.startswith("sha256="):
        return False
    encoded = recorded.split("=", 1)[1]
    padding = "=" * (-len(encoded) % 4)
    expected = base64.urlsafe_b64decode(encoded + padding)
    return hashlib.sha256(payload).digest() == expected


def verify_installed_wheel(
    *,
    wheel_path: Path,
    expected_sha256: str,
    site_packages: Path | None = None,
    editable_marker: Path | None = None,
) -> dict[str, Any]:
    """Revalidate a local wheel and optional installed layout (no network)."""

    log.debug("verify_installed_wheel path=%s", _redact_path(wheel_path))
    errors: list[str] = []
    if not wheel_path.is_file() or wheel_path.suffix != ".whl":
        errors.append(REASON_INSTALLED_UNVERIFIED)
    elif sha256_file(wheel_path) != expected_sha256:
        errors.append(REASON_BINDING_MISMATCH)
    if editable_marker is not None and editable_marker.exists():
        errors.append(REASON_INSTALLED_UNVERIFIED)
    if site_packages is not None:
        shadow = site_packages / "lean_weave.pth"
        if shadow.exists():
            errors.append(REASON_INSTALLED_UNVERIFIED)
        pkg = site_packages / "lean_weave"
        if pkg.exists() and pkg.is_symlink():
            errors.append(REASON_INSTALLED_UNVERIFIED)
        if wheel_path.is_file() and wheel_path.suffix == ".whl" and not errors:
            try:
                rows = _parse_wheel_record(wheel_path)
            except (ValueError, KeyError, zipfile.BadZipFile, OSError):
                errors.append(REASON_INSTALLED_UNVERIFIED)
                rows = []
            for relative, digest, _size in rows:
                is_pkg = relative.startswith("lean_weave/")
                is_meta = relative.startswith("lean_weave-") and ".dist-info/" in relative
                if not (is_pkg or is_meta):
                    continue
                target = site_packages / relative
                if not target.is_file() or target.is_symlink():
                    errors.append(REASON_INSTALLED_UNVERIFIED)
                    continue
                if digest and not _record_digest_matches(target.read_bytes(), digest):
                    errors.append(REASON_INSTALLED_UNVERIFIED)
    return {
        "ok": not errors,
        "errors": list(dict.fromkeys(errors)),
        "wheel_sha256": expected_sha256,
    }


def build_install_plan(
    *,
    python: str,
    uv: str,
    worktree: Path,
    wheelhouse: Path,
    export_path: Path,
    wheel_path: Path,
) -> dict[str, Any]:
    """Return offline uv export/sync/install argv without executing them."""

    cleared = [key for key in os.environ if key.startswith("UV_")]
    export_argv = [
        uv,
        "--no-config",
        "--offline",
        "export",
        "--project",
        str(worktree),
        "--locked",
        "--no-default-groups",
        "--no-emit-project",
        "--format",
        "requirements-txt",
    ]
    sync_argv = [
        uv,
        "--no-config",
        "--offline",
        "pip",
        "sync",
        "--python",
        python,
        "--no-index",
        "--find-links",
        str(wheelhouse),
        "--require-hashes",
        str(export_path),
    ]
    install_argv = [
        uv,
        "--no-config",
        "--offline",
        "pip",
        "install",
        "--python",
        python,
        "--no-deps",
        str(wheel_path),
    ]
    return {
        "clear_uv_env": cleared,
        "export_argv": export_argv,
        "sync_argv": sync_argv,
        "install_argv": install_argv,
        "wheel_sha256": sha256_file(wheel_path) if wheel_path.is_file() else None,
    }


NAMESPACE_REASON_UNAVAILABLE = "namespace_unavailable"
NAMESPACE_REASON_ROLE = "namespace_role_mismatch"
NAMESPACE_REASON_LAUNCHER = "namespace_launcher_mismatch"
NAMESPACE_REASON_UNCHANGED = "namespace_unchanged"
NAMESPACE_REASON_INTERFACE = "namespace_external_interface"
NAMESPACE_REASON_ROUTE = "namespace_external_route"
NAMESPACE_REASON_LISTENER = "namespace_parent_listener_reachable"
NAMESPACE_REASON_OWNERSHIP = "namespace_ownership_incompatible"
NAMESPACE_REASON_SCRATCH = "namespace_scratch_unsafe"
NAMESPACE_REASON_CREDENTIALS = "namespace_credentials_present"
NAMESPACE_REASON_WORKLOAD = "namespace_workload_failed"


def validate_isolation_observation(
    observation: Mapping[str, Any],
    *,
    expected_role: str,
    expected_launcher_digest: str | None = None,
) -> dict[str, Any]:
    """Validate one launcher-produced isolation observation.

    A successful ``true`` probe, a matching launcher path, or a report written
    outside the workload boundary is insufficient. Each workload role must
    supply its own observation for the exact invocation that produced it.
    """

    errors: list[str] = []
    if not isinstance(observation, Mapping):
        return {"ok": False, "errors": [NAMESPACE_REASON_UNAVAILABLE]}
    if observation.get("role") != expected_role:
        errors.append(NAMESPACE_REASON_ROLE)
    launcher_digest = observation.get("launcher_digest")
    if not isinstance(launcher_digest, str) or not launcher_digest:
        errors.append(NAMESPACE_REASON_LAUNCHER)
    elif expected_launcher_digest and launcher_digest != expected_launcher_digest:
        errors.append(NAMESPACE_REASON_LAUNCHER)
    parent_ns = observation.get("parent_namespace")
    child_ns = observation.get("child_namespace")
    if not isinstance(parent_ns, str) or not isinstance(child_ns, str):
        errors.append(NAMESPACE_REASON_UNCHANGED)
    elif parent_ns == child_ns:
        errors.append(NAMESPACE_REASON_UNCHANGED)
    if observation.get("external_interfaces"):
        errors.append(NAMESPACE_REASON_INTERFACE)
    if observation.get("external_routes"):
        errors.append(NAMESPACE_REASON_ROUTE)
    if observation.get("parent_listener_reachable") is not False:
        errors.append(NAMESPACE_REASON_LISTENER)
    if observation.get("cache_ownership_compatible") is not True:
        errors.append(NAMESPACE_REASON_OWNERSHIP)
    if observation.get("private_scratch") is not True:
        errors.append(NAMESPACE_REASON_SCRATCH)
    if observation.get("credentials_present"):
        errors.append(NAMESPACE_REASON_CREDENTIALS)
    if observation.get("workload_exit") != 0:
        errors.append(NAMESPACE_REASON_WORKLOAD)
    return {"ok": not errors, "errors": list(dict.fromkeys(errors))}


def verify_network_namespace(
    launcher: Sequence[str] | None = None,
    *,
    role: str = "probe",
    observation_path: Path | None = None,
    expected_launcher_digest: str | None = None,
) -> dict[str, Any]:
    """Validate a launcher-written isolation observation; never invent success."""

    if observation_path is not None:
        try:
            observation = _load_json(observation_path)
        except (ValueError, OSError):
            return {"ok": False, "reason": NAMESPACE_REASON_UNAVAILABLE}
        result = validate_isolation_observation(
            observation,
            expected_role=role,
            expected_launcher_digest=expected_launcher_digest,
        )
        result.update(
            {
                "reason": result["errors"][0] if result["errors"] else None,
                "role": role,
                "observation_digest": sha256_file(observation_path),
            }
        )
        return result

    argv = list(launcher) if launcher is not None else [
        "unshare",
        "--user",
        "--map-root-user",
        "--net",
        "--",
        "true",
    ]
    if not argv:
        return {"ok": False, "reason": NAMESPACE_REASON_UNAVAILABLE}
    exe = shutil.which(str(argv[0]))
    if exe is None:
        return {"ok": False, "reason": NAMESPACE_REASON_UNAVAILABLE}
    try:
        completed = subprocess.run(
            [exe, *argv[1:]],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
    except OSError:
        return {"ok": False, "reason": NAMESPACE_REASON_UNAVAILABLE}
    if completed.returncode != 0:
        return {"ok": False, "reason": NAMESPACE_REASON_UNAVAILABLE}
    # A capability probe alone cannot vouch for a separate workload invocation.
    return {
        "ok": False,
        "reason": NAMESPACE_REASON_UNAVAILABLE,
        "probe_exit": 0,
        "launcher_digest": canonical_digest(list(argv)),
        "detail": "probe_cannot_prove_workload_isolation",
    }


def verify_ed25519_detached(
    *,
    openssl: str,
    public_key: Path,
    message: Path,
    signature: Path,
) -> bool:
    """Verify a detached Ed25519 signature with a pinned openssl binary."""

    completed = subprocess.run(
        [
            openssl,
            "pkeyutl",
            "-verify",
            "-pubin",
            "-inkey",
            str(public_key),
            "-rawin",
            "-in",
            str(message),
            "-sigfile",
            str(signature),
        ],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return completed.returncode == 0


def aggregate_measured_usage(dispatches: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Aggregate provider-reported usage; never substitute estimates."""

    total_input = 0
    total_output = 0
    total_tokens = 0
    dispatched = 0
    successes = 0
    incomplete = False
    for row in dispatches:
        if row.get("no_send") or row.get("estimate_only"):
            continue
        if not row.get("dispatched"):
            continue
        dispatched += 1
        try:
            inp = int(row["input_tokens"])
            out = int(row["output_tokens"])
            tot = int(row.get("total_tokens", inp + out))
        except (KeyError, TypeError, ValueError):
            incomplete = True
            continue
        if tot != inp + out and "total_tokens" in row:
            # Prefer explicit total when provided; still book components.
            pass
        total_input += inp
        total_output += out
        total_tokens += tot
        if row.get("success"):
            successes += 1
    coverage_complete = dispatched > 0 and not incomplete
    per_success = None
    if coverage_complete and successes > 0:
        per_success = total_tokens / float(successes)
    return {
        "dispatched": dispatched,
        "successes": successes,
        "input_tokens": total_input if coverage_complete else None,
        "output_tokens": total_output if coverage_complete else None,
        "total_tokens": total_tokens if coverage_complete else None,
        "tokens_per_success": per_success,
        "coverage_complete": coverage_complete,
    }


def resolve_installed_site_packages(python: str) -> dict[str, Any]:
    """Resolve one installed interpreter's layout without importing lean_weave."""

    code = (
        "import json, site, sys\n"
        "print(json.dumps({'prefix': sys.prefix, 'base_prefix': sys.base_prefix, "
        "'executable': sys.executable, 'site_packages': site.getsitepackages()}))\n"
    )
    completed = subprocess.run(
        [python, "-I", "-B", "-c", code],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    if completed.returncode != 0:
        raise ValueError(REASON_INSTALLED_UNVERIFIED)
    try:
        layout = json.loads(completed.stdout)
    except json.JSONDecodeError:
        raise ValueError(REASON_INSTALLED_UNVERIFIED) from None
    if layout.get("prefix") != layout.get("base_prefix"):
        raise ValueError(REASON_INSTALLED_UNVERIFIED)
    paths = layout.get("site_packages")
    if not isinstance(paths, list) or not paths:
        raise ValueError(REASON_INSTALLED_UNVERIFIED)
    return layout


def cmd_bind_artifact(args: argparse.Namespace) -> int:
    evidence_root = Path(args.evidence_root).resolve()
    try:
        binding = bind_artifact(
            repo=Path(args.repo).resolve(),
            commit=args.commit,
            evidence_root=evidence_root,
            proof_path=Path(args.build_proof).resolve(),
            build_inputs_path=Path(args.build_inputs).resolve(),
            git_exe=args.git,
        )
    except (ValueError, OSError, RuntimeError, subprocess.CalledProcessError) as exc:
        code = str(exc) or REASON_BINDING_INCOMPLETE
        log.error("bind_artifact_failed reason=%s", code)
        print(json.dumps({"ok": False, "error": code}, sort_keys=True))
        return 1
    target = evidence_root / "artifact-binding.json"
    try:
        write_exclusive_json(target, binding)
    except FileExistsError:
        log.error("bind_artifact_duplicate")
        return 1
    except RuntimeError:
        log.error("bind_artifact_unsupported")
        return 2
    print(json.dumps({"ok": True, "artifact_id": binding["artifact_id"]}, sort_keys=True))
    return 0


def cmd_verify_binding(args: argparse.Namespace) -> int:
    manifest_path = Path(args.manifest).resolve()
    result = verify_artifact_binding(
        manifest_path=manifest_path,
        repo=Path(args.repo).resolve(),
        git_exe=args.git,
        build_inputs_path=(
            Path(args.build_inputs).resolve() if args.build_inputs else None
        ),
        require_release_provenance=bool(args.build_inputs),
    )
    if args.installed_python:
        try:
            layout = resolve_installed_site_packages(args.installed_python)
        except ValueError:
            result["ok"] = False
            result["errors"] = list(
                dict.fromkeys([*result["errors"], REASON_INSTALLED_UNVERIFIED])
            )
        else:
            manifest = _load_json(manifest_path)
            wheel_rel = manifest.get("wheel_relative")
            site = Path(str(layout["site_packages"][0]))
            if not isinstance(wheel_rel, str):
                result["ok"] = False
                result["errors"] = list(
                    dict.fromkeys([*result["errors"], REASON_BINDING_INCOMPLETE])
                )
            else:
                installed = verify_installed_wheel(
                    wheel_path=_resolve_under(manifest_path.parent.resolve(), wheel_rel),
                    expected_sha256=str(manifest.get("wheel_sha256") or ""),
                    site_packages=site,
                )
                result["installed"] = installed
                if not installed["ok"]:
                    result["ok"] = False
                    result["errors"] = list(
                        dict.fromkeys([*result["errors"], *installed["errors"]])
                    )
    print(json.dumps(result, sort_keys=True))
    return 0 if result["ok"] else 1


def canonical_bytes(payload: Mapping[str, Any]) -> bytes:
    """Canonical signable bytes: sorted keys, compact, ASCII, one trailing LF."""

    return (
        json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("utf-8")
        + b"\n"
    )


def write_exclusive_bytes(path: Path, payload: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        with open(tmp, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(tmp, path)
        return path
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)


def _load_policy(path: Path) -> dict[str, Any]:
    policy = _load_json(path)
    errors: list[str] = []
    if not isinstance(policy.get("owner"), str) or not policy.get("owner"):
        errors.append("policy_owner_missing")
    if not isinstance(policy.get("approval_id"), str) or not policy.get("approval_id"):
        errors.append("policy_approval_missing")
    if not isinstance(policy.get("revision"), str) or not policy.get("revision"):
        errors.append("policy_revision_missing")
    if policy.get("live") not in {"optional", "required"}:
        errors.append("policy_live_invalid")
    if not isinstance(policy.get("custodian_pubkey"), str) or not policy.get("custodian_pubkey"):
        errors.append("policy_custodian_pubkey_missing")
    fingerprint = policy.get("custodian_key_fingerprint")
    if not _is_sha256(fingerprint):
        errors.append("policy_custodian_fingerprint_invalid")
    if not isinstance(policy.get("custodian_approval_id"), str) or not policy.get(
        "custodian_approval_id"
    ):
        errors.append("policy_custodian_approval_missing")
    if not isinstance(policy.get("openssl"), str) or not policy.get("openssl"):
        errors.append("policy_openssl_missing")
    if errors:
        raise ValueError(",".join(errors))
    return policy


def _validate_policy_binding(
    preregistration: Mapping[str, Any], policy: Mapping[str, Any]
) -> list[str]:
    errors: list[str] = []
    if preregistration.get("policy_owner") != policy.get("owner"):
        errors.append(REASON_PREREGISTRATION_INVALID)
    if preregistration.get("policy_approval_id") != policy.get("approval_id"):
        errors.append(REASON_PREREGISTRATION_INVALID)
    custodian = preregistration.get("custodian")
    if not isinstance(custodian, Mapping):
        errors.append(REASON_PREREGISTRATION_INVALID)
        return errors
    if custodian.get("key_fingerprint") != policy.get("custodian_key_fingerprint"):
        errors.append(REASON_PREREGISTRATION_INVALID)
    if custodian.get("approval_id") != policy.get("custodian_approval_id"):
        errors.append(REASON_PREREGISTRATION_INVALID)
    return errors


def _validate_preregistration(prereg: Mapping[str, Any]) -> list[dict[str, Any]]:
    stages = prereg.get("stages")
    if not isinstance(stages, list) or len(stages) != len(STAGE_ORDER):
        raise ValueError("preregistration_invalid")
    if not isinstance(prereg.get("run_nonce"), str) or not prereg.get("run_nonce"):
        raise ValueError("preregistration_invalid")
    ordered: list[dict[str, Any]] = []
    for index, stage in enumerate(stages):
        if not isinstance(stage, dict):
            raise ValueError("preregistration_invalid")
        expected_id = STAGE_ORDER[index]
        if stage.get("id") != expected_id:
            raise ValueError("preregistration_invalid")
        for key in ("tool", "runner_mode", *STAGE_DIGEST_FIELDS):
            if not isinstance(stage.get(key), str) or not stage.get(key):
                raise ValueError("preregistration_invalid")
        outputs = stage.get("outputs")
        if (
            not isinstance(outputs, list)
            or any(not isinstance(item, str) or not item for item in outputs)
            or len(set(outputs)) != len(outputs)
        ):
            raise ValueError("preregistration_invalid")
        if set(outputs) != set(REQUIRED_STAGE_OUTPUTS[expected_id]):
            raise ValueError("preregistration_invalid")
        for digest_key in STAGE_DIGEST_FIELDS:
            if not _is_sha256(stage.get(digest_key)):
                raise ValueError("preregistration_invalid")
        if expected_id == "offline":
            for key in ("required_nodes", "thresholds"):
                if not isinstance(stage.get(key), str) or not stage.get(key):
                    raise ValueError("preregistration_invalid")
            if not _is_sha256(stage.get("required_nodes_digest")):
                raise ValueError("preregistration_invalid")
            if not _is_sha256(stage.get("thresholds_digest")):
                raise ValueError("preregistration_invalid")
        if expected_id == "blind":
            if not _is_sha256(stage.get("capture_commitment")):
                raise ValueError("preregistration_invalid")
            if not _is_sha256(stage.get("oracle_commitment")):
                raise ValueError("preregistration_invalid")
        ordered.append(dict(stage))
    owner = prereg.get("policy_owner")
    approval = prereg.get("policy_approval_id")
    if not isinstance(owner, str) or not owner:
        raise ValueError("preregistration_invalid")
    if not isinstance(approval, str) or not approval:
        raise ValueError("preregistration_invalid")
    custodian = prereg.get("custodian")
    if not isinstance(custodian, Mapping):
        raise ValueError("preregistration_invalid")
    for key in ("key_fingerprint", "approval_id", "independence", "exposure"):
        if not isinstance(custodian.get(key), str) or not custodian.get(key):
            raise ValueError("preregistration_invalid")
    return ordered


def build_run_identity(
    *,
    artifact_id: str,
    commit: str,
    tree: str,
    wheel_sha256: str,
    policy_digest: str,
    preregistration: Mapping[str, Any],
    stages: Sequence[Mapping[str, Any]],
) -> tuple[dict[str, Any], str]:
    custodian = preregistration.get("custodian") or {}
    payload = {
        "schema_version": SCHEMA_RELEASE_RUN,
        "run_nonce": str(preregistration.get("run_nonce") or ""),
        "artifact_id": artifact_id,
        "commit": commit,
        "tree": tree,
        "wheel_sha256": wheel_sha256,
        "policy_digest": policy_digest,
        "custodian_key_fingerprint": custodian.get("key_fingerprint"),
        "custodian_approval_id": custodian.get("approval_id"),
        "stages": [dict(item) for item in stages],
    }
    return payload, canonical_digest(payload)


def _stage_file_digest(preregistration_dir: Path, stage: Mapping[str, Any], key: str) -> str:
    relative = stage.get(key.replace("_digest", ""))
    if not isinstance(relative, str) or not relative:
        raise ValueError("preregistration_invalid")
    path = _resolve_under(preregistration_dir, relative)
    if not path.is_file():
        raise ValueError("preregistration_invalid")
    return sha256_file(path)


def _expected_stage_outputs(stages: Sequence[Mapping[str, Any]]) -> dict[str, list[str]]:
    return {str(stage["id"]): list(stage["outputs"]) for stage in stages}


def validate_run(
    *,
    repo: Path,
    manifest_path: Path,
    run_path: Path,
    pin_path: Path,
    preregistration_path: Path,
    policy_path: Path,
    build_inputs_path: Path,
    git_exe: str | None = None,
) -> dict[str, Any]:
    """Recompute the frozen run identity from approved inputs and its pin."""

    errors: list[str] = []
    context: dict[str, Any] = {"errors": errors}
    binding = verify_artifact_binding(
        manifest_path=manifest_path,
        repo=repo,
        git_exe=git_exe,
        build_inputs_path=build_inputs_path,
        require_release_provenance=True,
    )
    context["binding"] = binding
    if not binding["ok"]:
        errors.extend(binding["errors"] or [REASON_BINDING_MISMATCH])
    try:
        run = _load_json(run_path)
        pin = _load_json(pin_path)
        preregistration = _load_json(preregistration_path)
        policy = _load_policy(policy_path)
    except (ValueError, OSError):
        errors.append(REASON_RUN_PIN_MISSING)
        return context
    context.update(
        {"run": run, "pin": pin, "preregistration": preregistration, "policy": policy}
    )
    if run.get("schema") != SCHEMA_RELEASE_RUN:
        errors.append(REASON_RUN_IDENTITY_MISMATCH)
    if pin.get("schema") != SCHEMA_RUN_ID_PIN:
        errors.append(REASON_RUN_PIN_MISSING)
    if run.get("source_tree") != "clean":
        errors.append(REASON_SOURCE_TREE_DIRTY)
    try:
        stages = _validate_preregistration(preregistration)
    except ValueError:
        errors.append(REASON_PREREGISTRATION_INVALID)
        return context
    errors.extend(_validate_policy_binding(preregistration, policy))
    policy_digest = sha256_file(policy_path)
    prereg_digest = sha256_file(preregistration_path)
    manifest_digest = sha256_file(manifest_path)
    inputs_digest = sha256_file(build_inputs_path)
    created_from = pin.get("created_from")
    if not isinstance(created_from, Mapping):
        errors.append(REASON_RUN_PIN_MISSING)
        created_from = {}
    expected_created = {
        "manifest_digest": manifest_digest,
        "preregistration_digest": prereg_digest,
        "policy_digest": policy_digest,
        "build_inputs_digest": inputs_digest,
    }
    if created_from != expected_created:
        errors.append(REASON_RUN_PIN_MISMATCH)
    payload, recomputed = build_run_identity(
        artifact_id=str(binding.get("artifact_id") or ""),
        commit=str(binding.get("commit") or ""),
        tree=str(binding.get("tree") or ""),
        wheel_sha256=str(binding.get("wheel_sha256") or ""),
        policy_digest=policy_digest,
        preregistration=preregistration,
        stages=stages,
    )
    if run.get("run_id") != recomputed or pin.get("run_id") != recomputed:
        errors.append(REASON_RUN_IDENTITY_MISMATCH)
    if pin.get("artifact_id") != binding.get("artifact_id"):
        errors.append(REASON_RUN_PIN_MISMATCH)
    for key in ("commit", "tree", "wheel_sha256"):
        if run.get(key) != payload.get(key):
            errors.append(REASON_RUN_IDENTITY_MISMATCH)
    if run.get("artifact_id") != payload.get("artifact_id"):
        errors.append(REASON_RUN_IDENTITY_MISMATCH)
    if run.get("policy_digest") != policy_digest:
        errors.append(REASON_RUN_IDENTITY_MISMATCH)
    if run.get("manifest_digest") != manifest_digest:
        errors.append(REASON_RUN_IDENTITY_MISMATCH)
    if run.get("preregistration_digest") != prereg_digest:
        errors.append(REASON_RUN_IDENTITY_MISMATCH)
    if preregistration.get("policy_digest") not in {None, policy_digest}:
        errors.append(REASON_RUN_IDENTITY_MISMATCH)
    if preregistration.get("policy_owner") != policy.get("owner"):
        errors.append(REASON_PREREGISTRATION_INVALID)
    if preregistration.get("policy_approval_id") != policy.get("approval_id"):
        errors.append(REASON_PREREGISTRATION_INVALID)
    if policy.get("live") not in {"optional", "required"}:
        errors.append(REASON_PREREGISTRATION_INVALID)
    prereg_dir = preregistration_path.parent
    for stage in stages:
        digest_keys = list(STAGE_DIGEST_FIELDS)
        if stage.get("id") == "offline":
            digest_keys.extend(("required_nodes_digest", "thresholds_digest"))
        for key in digest_keys:
            try:
                observed = _stage_file_digest(prereg_dir, stage, key)
            except ValueError:
                errors.append(REASON_PREREGISTRATION_INVALID)
                continue
            if observed != stage[key]:
                errors.append(REASON_PREREGISTRATION_INVALID)
    if isinstance(run.get("stages"), list) and run["stages"] != stages:
        errors.append(REASON_RUN_IDENTITY_MISMATCH)
    context.update(
        {
            "run_id": recomputed,
            "artifact_id": binding.get("artifact_id"),
            "commit": binding.get("commit"),
            "tree": binding.get("tree"),
            "wheel_sha256": binding.get("wheel_sha256"),
            "policy_digest": policy_digest,
            "preregistration_digest": prereg_digest,
            "manifest_digest": manifest_digest,
            "build_inputs_digest": inputs_digest,
            "source_tree": run.get("source_tree"),
            "stages": stages,
            "stage_outputs": _expected_stage_outputs(stages),
        }
    )
    return context


def _build_freeze_payload(
    *,
    run: Mapping[str, Any],
    preregistration: Mapping[str, Any],
    policy_digest: str,
    stages: Sequence[Mapping[str, Any]],
    captured_at: str,
) -> dict[str, Any]:
    blind_stage = next((item for item in stages if item.get("id") == "blind"), {})
    tools = preregistration.get("tools") or {}
    return {
        "schema": SCHEMA_BLIND_FREEZE,
        "run_id": run.get("run_id"),
        "artifact_id": run.get("artifact_id"),
        "commit": run.get("commit"),
        "tree": run.get("tree"),
        "wheel_sha256": run.get("wheel_sha256"),
        "policy_digest": policy_digest,
        "preregistration_digest": run.get("preregistration_digest"),
        "config_digest": blind_stage.get("config_digest"),
        "dataset_digest": blind_stage.get("dataset_digest"),
        "schedule_digest": blind_stage.get("schedule_digest"),
        "capture_commitment": blind_stage.get("capture_commitment"),
        "oracle_commitment": blind_stage.get("oracle_commitment"),
        "gates": preregistration.get("gates"),
        "custodian": dict(preregistration.get("custodian") or {}),
        "capture_tool_sha256": tools.get("capture_sha256"),
        "scorer_tool_sha256": tools.get("scorer_sha256"),
        "captured_at": captured_at,
    }


def freeze_run(
    *,
    manifest_path: Path,
    preregistration_path: Path,
    output: Path,
    run_nonce: str | None = None,
    repo: Path | None = None,
    policy_path: Path | None = None,
    build_inputs_path: Path | None = None,
    pin_output: Path | None = None,
    git_exe: str | None = None,
) -> dict[str, Any]:
    log.info("freeze_run_start output=%s", _redact_path(output))
    manifest = _load_json(manifest_path)
    prereg = _load_json(preregistration_path)
    if manifest.get("schema") != SCHEMA_ARTIFACT_BINDING:
        raise ValueError(REASON_BINDING_INCOMPLETE)
    artifact_id = manifest.get("artifact_id")
    if not artifact_id:
        raise ValueError(REASON_BINDING_INCOMPLETE)
    release_mode = policy_path is not None or repo is not None or build_inputs_path is not None
    if release_mode:
        if repo is None or policy_path is None or build_inputs_path is None:
            raise ValueError("freeze_release_inputs_incomplete")
        binding = verify_artifact_binding(
            manifest_path=manifest_path,
            repo=repo,
            git_exe=git_exe,
            build_inputs_path=build_inputs_path,
            require_release_provenance=True,
        )
        if not binding["ok"]:
            raise ValueError(REASON_BINDING_MISMATCH)
        policy = _load_policy(policy_path)
        stages = _validate_preregistration(prereg)
        binding_errors = _validate_policy_binding(prereg, policy)
        if binding_errors:
            raise ValueError(binding_errors[0])
        prereg_dir = preregistration_path.parent
        for stage in stages:
            digest_keys = list(STAGE_DIGEST_FIELDS)
            if stage.get("id") == "offline":
                digest_keys.extend(("required_nodes_digest", "thresholds_digest"))
            for key in digest_keys:
                if _stage_file_digest(prereg_dir, stage, key) != stage[key]:
                    raise ValueError(REASON_PREREGISTRATION_INVALID)
        policy_digest = sha256_file(policy_path)
        prereg.setdefault("run_nonce", run_nonce or uuid.uuid4().hex)
        payload, run_id = build_run_identity(
            artifact_id=str(binding["artifact_id"]),
            commit=str(binding["commit"]),
            tree=str(binding["tree"]),
            wheel_sha256=str(binding["wheel_sha256"]),
            policy_digest=policy_digest,
            preregistration=prereg,
            stages=stages,
        )
    else:
        nonce = run_nonce or uuid.uuid4().hex
        stages = prereg.get("stages")
        if not isinstance(stages, list) or not stages:
            raise ValueError("preregistration_stages_missing")
        policy_digest = prereg.get("policy_digest")
        custodian = prereg.get("custodian") or {}
        payload = {
            "schema_version": SCHEMA_RELEASE_RUN,
            "run_nonce": nonce,
            "artifact_id": artifact_id,
            "policy_digest": policy_digest,
            "custodian_key_fingerprint": custodian.get("key_fingerprint"),
            "custodian_approval_id": custodian.get("approval_id"),
            "stages": stages,
        }
        run_id = canonical_digest(payload)
    run_dir = output / f"run-{run_id[-12:]}"
    run_dir.mkdir(parents=True, exist_ok=False)
    record = {
        "schema": SCHEMA_RELEASE_RUN,
        "run_id": run_id,
        "artifact_id": artifact_id,
        "commit": manifest.get("commit"),
        "tree": manifest.get("tree"),
        "wheel_sha256": manifest.get("wheel_sha256"),
        "policy_digest": policy_digest,
        "custodian": {
            "key_fingerprint": (prereg.get("custodian") or {}).get("key_fingerprint"),
            "approval_id": (prereg.get("custodian") or {}).get("approval_id"),
        },
        "stages": stages,
        "run_nonce": payload["run_nonce"],
        "manifest_digest": sha256_file(manifest_path),
        "preregistration_digest": sha256_file(preregistration_path),
        "source_tree": "clean",
    }
    write_exclusive_json(run_dir / "release-run.json", record)
    if release_mode:
        freeze = _build_freeze_payload(
            run=record,
            preregistration=prereg,
            policy_digest=policy_digest,
            stages=stages,
            captured_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )
        write_exclusive_bytes(run_dir / "freeze.json", canonical_bytes(freeze))
    pin = {
        "schema": SCHEMA_RUN_ID_PIN,
        "run_id": run_id,
        "artifact_id": artifact_id,
        "created_from": {
            "manifest_digest": record["manifest_digest"],
            "preregistration_digest": record["preregistration_digest"],
            "policy_digest": policy_digest,
            "build_inputs_digest": (
                sha256_file(build_inputs_path) if build_inputs_path is not None else None
            ),
        },
    }
    pin_path = pin_output if pin_output is not None else output / "run-id-pin.json"
    if pin_path.exists():
        raise FileExistsError("duplicate_run_id_pin")
    write_exclusive_json(pin_path, pin)
    log.info("freeze_run_done run_id=%s", run_id)
    return {
        "run_id": run_id,
        "run_dir": str(run_dir),
        "pin": pin,
        "freeze": str(run_dir / "freeze.json") if release_mode else None,
    }


def cmd_freeze_run(args: argparse.Namespace) -> int:
    try:
        result = freeze_run(
            manifest_path=Path(args.manifest).resolve(),
            preregistration_path=Path(args.preregistration).resolve(),
            output=Path(args.output).resolve(),
            repo=Path(args.repo).resolve() if args.repo else None,
            policy_path=Path(args.policy).resolve() if args.policy else None,
            build_inputs_path=(
                Path(args.build_inputs).resolve() if args.build_inputs else None
            ),
            pin_output=Path(args.pin_output).resolve() if args.pin_output else None,
            git_exe=args.git,
        )
    except Exception as exc:  # noqa: BLE001
        log.error("freeze_run_failed reason=%s", exc)
        print(json.dumps({"ok": False, "error": str(exc)}, sort_keys=True))
        return 1
    print(json.dumps({"ok": True, **result}, sort_keys=True))
    return 0


def make_envelope(
    *,
    run_id: str,
    stage_id: str,
    artifact_id: str,
    commit: str | None,
    wheel_sha256: str | None,
    config_digest: str | None,
    dataset_digest: str | None,
    runner_mode: str,
    output_hashes: Mapping[str, str],
    status: str,
    reason_codes: Sequence[str],
    output_paths: Mapping[str, str] | None = None,
    schedule_digest: str | None = None,
    source_tree: str | None = None,
) -> dict[str, Any]:
    return {
        "schema": SCHEMA_EVIDENCE_ENVELOPE,
        "run_id": run_id,
        "stage_id": stage_id,
        "artifact_id": artifact_id,
        "commit": commit,
        "wheel_sha256": wheel_sha256,
        "config_digest": config_digest,
        "dataset_digest": dataset_digest,
        "schedule_digest": schedule_digest,
        "source_tree": source_tree,
        "runner_mode": runner_mode,
        "output_hashes": dict(output_hashes),
        "output_paths": dict(output_paths or {}),
        "status": status,
        "reason_codes": list(reason_codes),
    }


def publish_envelope(root: Path, relative: str, envelope: Mapping[str, Any]) -> Path:
    target = _resolve_under(root, relative)
    return write_exclusive_json(target, envelope)


def _is_sha256(value: Any) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"sha256:[0-9a-f]{64}", value))


def validate_matrix_report(path: Path) -> list[str]:
    """Validate an installed benchmark matrix run without re-executing it."""

    errors: list[str] = []
    try:
        payload = _load_json(path)
    except (ValueError, OSError):
        return [REASON_SCHEDULE_INCOMPLETE]
    if payload.get("schema_version") is None:
        errors.append(REASON_SCHEDULE_INCOMPLETE)
    rows = payload.get("rows")
    if not isinstance(rows, list) or not rows:
        return list(dict.fromkeys([*errors, REASON_SCHEDULE_INCOMPLETE]))
    seen: set[str] = set()
    slots: dict[tuple[str, int], set[str]] = {}
    variants: set[str] = set()
    for row in rows:
        if not isinstance(row, Mapping):
            errors.append(REASON_SCHEDULE_INCOMPLETE)
            continue
        arm_id = row.get("arm_id")
        if not isinstance(arm_id, str) or arm_id in seen:
            errors.append(REASON_SCHEDULE_INCOMPLETE)
            continue
        seen.add(arm_id)
        variant = row.get("variant")
        case_id = row.get("case_id")
        repetition = row.get("repetition")
        if not isinstance(variant, str) or not isinstance(case_id, str):
            errors.append(REASON_SCHEDULE_INCOMPLETE)
            continue
        if not isinstance(repetition, int) or repetition not in {1, 2, 3}:
            errors.append(REASON_SCHEDULE_INCOMPLETE)
            continue
        variants.add(variant)
        slots.setdefault((case_id, repetition), set()).add(variant)
    if variants != {"v1", "v2"}:
        errors.append(REASON_SCHEDULE_INCOMPLETE)
    if not slots:
        errors.append(REASON_SCHEDULE_INCOMPLETE)
    for pair in slots.values():
        if pair != {"v1", "v2"}:
            errors.append(REASON_SCHEDULE_INCOMPLETE)
            break
    case_repetitions: dict[str, set[int]] = {}
    for case_id, repetition in slots:
        case_repetitions.setdefault(case_id, set()).add(repetition)
    for repetitions in case_repetitions.values():
        if repetitions != {1, 2, 3}:
            errors.append(REASON_SCHEDULE_INCOMPLETE)
            break
    return list(dict.fromkeys(errors))


def validate_comparison_report(path: Path) -> list[str]:
    """Validate a ``wl benchmark compare`` payload and its recorded outcome."""

    errors: list[str] = []
    try:
        payload = _load_json(path)
    except (ValueError, OSError):
        return [REASON_SCHEDULE_INCOMPLETE]
    if payload.get("axis") != "strategy":
        errors.append(REASON_SCHEDULE_INCOMPLETE)
    if payload.get("comparable") is not True:
        errors.append(REASON_OFFLINE_FAILED)
    if payload.get("failed_gates") or payload.get("unevaluable_gates"):
        errors.append(REASON_OFFLINE_FAILED)
    if not isinstance(payload.get("pairs"), int) or int(payload["pairs"]) <= 0:
        errors.append(REASON_SCHEDULE_INCOMPLETE)
    variants = {payload.get("baseline_variant"), payload.get("candidate_variant")}
    if variants != {"v1", "v2"}:
        errors.append(REASON_SCHEDULE_INCOMPLETE)
    for key in ("baseline_correct", "candidate_correct"):
        if not isinstance(payload.get(key), int):
            errors.append(REASON_SCHEDULE_INCOMPLETE)
    gates = payload.get("gates")
    if not isinstance(gates, list) or not gates:
        errors.append(REASON_SCHEDULE_INCOMPLETE)
    else:
        for gate in gates:
            if not isinstance(gate, Mapping):
                errors.append(REASON_SCHEDULE_INCOMPLETE)
                continue
            if gate.get("status") != "passed":
                errors.append(REASON_OFFLINE_FAILED)
            if not gate.get("metric") or not gate.get("provenance"):
                errors.append(REASON_SCHEDULE_INCOMPLETE)
    metrics = payload.get("metrics") or {}
    if not isinstance(metrics, Mapping):
        errors.append(REASON_SCHEDULE_INCOMPLETE)
    elif metrics.get("incorrect_pairs") or metrics.get("errors") or metrics.get("not_started"):
        errors.append(REASON_OFFLINE_FAILED)
    return list(dict.fromkeys(errors))


def validate_verification_report(path: Path) -> list[str]:
    try:
        payload = _load_json(path)
    except (ValueError, OSError):
        return [REASON_OFFLINE_FAILED]
    if payload.get("ok") is not True:
        return [REASON_OFFLINE_FAILED]
    return []


def _validate_offline_outputs(
    *,
    outputs: Mapping[str, Path],
    stage_expectation: Mapping[str, Any],
) -> list[str]:
    errors: list[str] = []
    required_path = outputs.get("required_nodes")
    ledger_path = outputs.get("ledger")
    collection_path = outputs.get("collection_ledger")
    thresholds_path = outputs.get("workflow_thresholds")
    if required_path is None or ledger_path is None or collection_path is None:
        return [REASON_SCHEDULE_INCOMPLETE]
    if thresholds_path is None:
        return [REASON_SCHEDULE_INCOMPLETE]
    try:
        required_nodes = _load_json_list(required_path)
    except (ValueError, OSError):
        return [REASON_SCHEDULE_INCOMPLETE]
    if sha256_file(required_path) != stage_expectation.get("required_nodes_digest"):
        errors.append(REASON_PREREGISTRATION_INVALID)
    if sha256_file(thresholds_path) != stage_expectation.get("thresholds_digest"):
        errors.append(REASON_PREREGISTRATION_INVALID)
    errors.extend(
        _ledger_covers_required(
            ledger_path=ledger_path,
            required_nodes=required_nodes,
            collection_path=collection_path,
        )
    )
    for role, validator in (
        ("installed_report", validate_matrix_report),
        ("installed_comparison", validate_comparison_report),
        ("installed_smoke", validate_verification_report),
        ("installed_verification_before", validate_verification_report),
        ("installed_verification_after", validate_verification_report),
    ):
        path = outputs.get(role)
        if path is None:
            errors.append(REASON_SCHEDULE_INCOMPLETE)
        else:
            errors.extend(validator(path))
    return list(dict.fromkeys(errors))


def _validate_blind_outputs(
    *,
    outputs: Mapping[str, Path],
    context: Mapping[str, Any],
    stage_expectation: Mapping[str, Any],
) -> list[str]:
    errors: list[str] = []
    index_path = outputs.get("capture_index")
    seal_path = outputs.get("capture_seal")
    score_path = outputs.get("score_result")
    if index_path is None or seal_path is None or score_path is None:
        return [REASON_RECEIPT_MISMATCH]
    try:
        seal = _load_json(seal_path)
        score = _load_json(score_path)
    except (ValueError, OSError):
        return [REASON_RECEIPT_MISMATCH]
    if seal.get("schema") != "lw-blind-capture-seal-v1":
        errors.append(REASON_RECEIPT_MISMATCH)
    if seal.get("synthetic") is True:
        errors.append(REASON_HOLDOUT_INVALID)
    if seal.get("index_sha256") != sha256_file(index_path):
        errors.append(REASON_RECEIPT_MISMATCH)
    if seal.get("run_id") != context.get("run_id"):
        errors.append(REASON_RECEIPT_MISMATCH)
    if seal.get("artifact_id") != context.get("artifact_id"):
        errors.append(REASON_RECEIPT_MISMATCH)
    if seal.get("suite_digest") != stage_expectation.get("dataset_digest"):
        errors.append(REASON_HOLDOUT_INVALID)
    if seal.get("schedule_digest") != stage_expectation.get("schedule_digest"):
        errors.append(REASON_HOLDOUT_INVALID)
    if score.get("schema") != "lw-blind-score-v1":
        errors.append(REASON_RECEIPT_MISMATCH)
    if score.get("ok") is not True:
        errors.append(REASON_OFFLINE_FAILED)
    if score.get("suite_digest") != stage_expectation.get("dataset_digest"):
        errors.append(REASON_HOLDOUT_INVALID)
    if score.get("schedule_digest") != stage_expectation.get("schedule_digest"):
        errors.append(REASON_HOLDOUT_INVALID)
    if score.get("reason_codes"):
        errors.append(REASON_OFFLINE_FAILED)
    gates = score.get("gates")
    if not isinstance(gates, Mapping) or not gates or not all(bool(value) for value in gates.values()):
        errors.append(REASON_OFFLINE_FAILED)
    return list(dict.fromkeys(errors))


def validate_receipt(
    *,
    stage: str,
    receipt_path: Path,
    evidence_root: Path,
    context: Mapping[str, Any],
) -> dict[str, Any]:
    """Cross-check one stage receipt and rehash every referenced output."""

    errors: list[str] = []
    try:
        receipt = _load_json(receipt_path)
    except (ValueError, OSError):
        return {"ok": False, "errors": [REASON_RECEIPT_MISMATCH], "receipt": None}
    envelope = receipt.get("envelope")
    if not isinstance(envelope, Mapping):
        return {"ok": False, "errors": [REASON_RECEIPT_MISMATCH], "receipt": receipt}
    if envelope.get("schema") != SCHEMA_EVIDENCE_ENVELOPE:
        errors.append(REASON_RECEIPT_MISMATCH)
    if envelope.get("stage_id") != stage:
        errors.append(REASON_RECEIPT_MISMATCH)
    for key in ("run_id", "artifact_id", "commit", "wheel_sha256"):
        if envelope.get(key) != context.get(key):
            errors.append(REASON_RECEIPT_MISMATCH)
    stage_expectation = next(
        (item for item in context.get("stages") or [] if item.get("id") == stage), {}
    )
    if envelope.get("runner_mode") != stage_expectation.get("runner_mode"):
        errors.append(REASON_RECEIPT_MISMATCH)
    if envelope.get("source_tree") != context.get("source_tree"):
        errors.append(REASON_SOURCE_TREE_DIRTY)
    for key in STAGE_DIGEST_FIELDS:
        if envelope.get(key) != stage_expectation.get(key):
            errors.append(REASON_RECEIPT_MISMATCH)
    expected_roles = set((context.get("stage_outputs") or {}).get(stage, []))
    hashes = envelope.get("output_hashes")
    paths = envelope.get("output_paths")
    if not isinstance(hashes, Mapping) or not isinstance(paths, Mapping):
        errors.append(REASON_RECEIPT_MISMATCH)
        hashes = hashes if isinstance(hashes, Mapping) else {}
        paths = paths if isinstance(paths, Mapping) else {}
    if expected_roles and (set(hashes) != expected_roles or set(paths) != expected_roles):
        errors.append(REASON_RECEIPT_MISMATCH)
    if not expected_roles and set(hashes) != set(paths):
        errors.append(REASON_RECEIPT_MISMATCH)
    resolved_outputs: dict[str, Path] = {}
    for role in sorted(set(hashes) | set(paths)):
        relative = paths.get(role)
        digest = hashes.get(role)
        if not isinstance(relative, str) or not _is_sha256(digest):
            errors.append(REASON_RECEIPT_MISMATCH)
            continue
        try:
            target = _resolve_under(evidence_root, relative)
        except ValueError:
            errors.append(REASON_RECEIPT_MISMATCH)
            continue
        if not target.is_file() or target.is_symlink():
            errors.append(REASON_OUTPUT_MISSING)
            continue
        resolved_outputs[role] = target
        if sha256_file(target) != digest:
            errors.append(REASON_OUTPUT_DIGEST_MISMATCH)
        if role == "capture_index":
            try:
                index = _load_json(target)
            except (ValueError, OSError):
                errors.append(REASON_OUTPUT_DIGEST_MISMATCH)
                continue
            for entry in index.get("cases") or []:
                if not isinstance(entry, Mapping):
                    errors.append(REASON_OUTPUT_DIGEST_MISMATCH)
                    continue
                nested = entry.get("relative")
                nested_hash = entry.get("sha256")
                if not isinstance(nested, str) or not _is_sha256(nested_hash):
                    errors.append(REASON_OUTPUT_DIGEST_MISMATCH)
                    continue
                try:
                    nested_path = _resolve_under(evidence_root, nested)
                except ValueError:
                    errors.append(REASON_OUTPUT_DIGEST_MISMATCH)
                    continue
                if not nested_path.is_file() or sha256_file(nested_path) != nested_hash:
                    errors.append(REASON_OUTPUT_DIGEST_MISMATCH)
    if stage == "offline":
        errors.extend(
            _validate_offline_outputs(
                outputs=resolved_outputs, stage_expectation=stage_expectation
            )
        )
        if receipt.get("required_nodes_digest") != stage_expectation.get(
            "required_nodes_digest"
        ):
            errors.append(REASON_RECEIPT_MISMATCH)
        if receipt.get("thresholds_digest") != stage_expectation.get("thresholds_digest"):
            errors.append(REASON_RECEIPT_MISMATCH)
        exits = receipt.get("exits")
        if not isinstance(exits, Mapping) or any(
            exits.get(key) != 0 for key in ("installed_comparison", "installed_smoke")
        ):
            errors.append(REASON_OFFLINE_FAILED)
    elif stage == "blind":
        errors.extend(
            _validate_blind_outputs(
                outputs=resolved_outputs,
                context=context,
                stage_expectation=stage_expectation,
            )
        )
    return {"ok": not errors, "errors": list(dict.fromkeys(errors)), "receipt": receipt}


def key_fingerprint(*, openssl: str, public_key: Path) -> tuple[str, str]:
    """Return (expected algorithm, sha256 of DER SubjectPublicKeyInfo)."""

    completed = subprocess.run(
        [openssl, "pkey", "-pubin", "-in", str(public_key), "-outform", "DER"],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if completed.returncode != 0:
        return "", ""
    der = completed.stdout
    # Ed25519 SubjectPublicKeyInfo algorithm OID 1.3.101.112.
    algorithm = "ed25519" if b"\x06\x03\x2b\x65\x70" in der else "unknown"
    return algorithm, sha256_bytes(der)


def verify_custody_signature(
    *,
    openssl: str,
    public_key: Path,
    message: Path,
    signature: Path,
    expected_fingerprint: str,
    expected_algorithm: str = "ed25519",
) -> dict[str, Any]:
    algorithm, fingerprint = key_fingerprint(openssl=openssl, public_key=public_key)
    errors: list[str] = []
    if algorithm != expected_algorithm:
        errors.append("custody_key_algorithm_invalid")
    if not expected_fingerprint or fingerprint != expected_fingerprint:
        errors.append("custody_key_fingerprint_mismatch")
    if not errors and not verify_ed25519_detached(
        openssl=openssl,
        public_key=public_key,
        message=message,
        signature=signature,
    ):
        errors.append("custody_signature_invalid")
    return {"ok": not errors, "errors": errors, "fingerprint": fingerprint}


def _load_ledger(path: Path) -> dict[str, Any]:
    try:
        ledger = _load_json(path)
    except (ValueError, OSError):
        raise ValueError(REASON_SCHEDULE_INCOMPLETE) from None
    if ledger.get("schema") != "lw-pytest-ledger-v1":
        raise ValueError(REASON_SCHEDULE_INCOMPLETE)
    collection = ledger.get("collection")
    if not isinstance(collection, list) or not collection:
        raise ValueError(REASON_SCHEDULE_INCOMPLETE)
    if len(set(collection)) != len(collection):
        raise ValueError(REASON_SCHEDULE_INCOMPLETE)
    return ledger


def _ledger_covers_required(
    *,
    ledger_path: Path,
    required_nodes: Sequence[str],
    collection_path: Path | None = None,
) -> list[str]:
    """Return reason codes when required pytest nodes are missing or non-passing."""

    try:
        ledger = _load_ledger(ledger_path)
    except ValueError:
        return [REASON_SCHEDULE_INCOMPLETE]
    reasons: list[str] = []
    if int(ledger.get("exitstatus", 1)) != 0:
        reasons.append(REASON_OFFLINE_FAILED)
    if ledger.get("collection_errors"):
        reasons.append(REASON_OFFLINE_FAILED)
    if ledger.get("duplicate_reports"):
        reasons.append(REASON_SCHEDULE_INCOMPLETE)
    collection = list(ledger.get("collection") or [])
    collection_set = set(collection)
    if collection_path is not None:
        try:
            collection_ledger = _load_ledger(collection_path)
        except ValueError:
            return list(dict.fromkeys([*reasons, REASON_SCHEDULE_INCOMPLETE]))
        if int(collection_ledger.get("exitstatus", 1)) != 0:
            reasons.append(REASON_OFFLINE_FAILED)
        if collection_ledger.get("collection_errors"):
            reasons.append(REASON_OFFLINE_FAILED)
        if list(collection_ledger.get("collection") or []) != collection:
            reasons.append(REASON_SCHEDULE_INCOMPLETE)
        if collection_ledger.get("outcomes"):
            # A collect-only run must not execute tests.
            reasons.append(REASON_SCHEDULE_INCOMPLETE)
    outcomes = ledger.get("outcomes")
    if not isinstance(outcomes, dict) or not outcomes:
        return list(dict.fromkeys([*reasons, REASON_SCHEDULE_INCOMPLETE]))
    executed = set(outcomes)
    if executed != collection_set:
        reasons.append(REASON_SCHEDULE_INCOMPLETE)
    for nodeid, entry in outcomes.items():
        if not isinstance(entry, dict):
            reasons.append(REASON_SCHEDULE_INCOMPLETE)
            continue
        phases = {key for key in entry if key in {"setup", "call", "teardown"}}
        if phases != {"setup", "call", "teardown"}:
            reasons.append(REASON_SCHEDULE_INCOMPLETE)
            continue
        for phase in ("setup", "call", "teardown"):
            if str(entry.get(phase)) != "passed":
                reasons.append(REASON_OFFLINE_FAILED)
        if entry.get("wasxfail"):
            reasons.append(REASON_OFFLINE_FAILED)
    for nodeid in required_nodes:
        item = outcomes.get(nodeid)
        if item is None or nodeid not in collection_set:
            reasons.append(REASON_REQUIRED_NODE_MISSING)
            continue
        if str(item.get("call")) != "passed":
            reasons.append(REASON_OFFLINE_FAILED)
        if item.get("wasxfail"):
            reasons.append(REASON_OFFLINE_FAILED)
    return list(dict.fromkeys(reasons))


def cmd_offline(args: argparse.Namespace) -> int:
    """Record an offline evidence envelope from operator-supplied receipts.

    Release mode requires a verified frozen run, approved pin and build inputs.
    Without them the command still records a diagnostic receipt, which can
    never satisfy the release gate.
    """

    evidence_root = Path(args.evidence_root).resolve()
    manifest_path = Path(args.manifest).resolve()
    reason_codes: list[str] = []
    status = "pass"
    context: dict[str, Any] | None = None
    if args.release_run and args.preregistration and args.policy and args.build_inputs:
        context = validate_run(
            repo=Path(args.repo).resolve(),
            manifest_path=manifest_path,
            run_path=Path(args.release_run).resolve(),
            pin_path=Path(args.expected_run_id_file).resolve(),
            preregistration_path=Path(args.preregistration).resolve(),
            policy_path=Path(args.policy).resolve(),
            build_inputs_path=Path(args.build_inputs).resolve(),
            git_exe=args.git,
        )
        if context.get("errors"):
            status = "fail"
            reason_codes.extend(context["errors"])
        run_id = context.get("run_id")
    else:
        pin = _load_json(Path(args.expected_run_id_file).resolve())
        run_id = pin.get("run_id")
        binding = verify_artifact_binding(
            manifest_path=manifest_path,
            repo=Path(args.repo).resolve(),
            git_exe=args.git,
        )
        if not binding["ok"]:
            status = "fail"
            reason_codes.extend(binding["errors"] or [REASON_BINDING_MISMATCH])
        if pin.get("schema") != SCHEMA_RUN_ID_PIN:
            status = "fail"
            reason_codes.append(REASON_RUN_PIN_MISSING)

    outputs: dict[str, Path] = {}
    for role, value in (
        ("source_report", args.source_report),
        ("collection_ledger", args.collection_ledger),
        ("ledger", args.ledger_path),
        ("required_nodes", args.required_nodes_file),
        ("installed_report", args.installed_report),
        ("installed_comparison", args.installed_comparison),
        ("installed_smoke", args.installed_smoke),
        ("installed_verification_before", args.installed_verification_before),
        ("installed_verification_after", args.installed_verification_after),
        ("workflow_thresholds", args.installed_thresholds),
    ):
        if value:
            outputs[role] = Path(value).resolve()

    collection_path = outputs.get("collection_ledger")
    required_path = outputs.get("required_nodes")
    threshold_path = outputs.get("workflow_thresholds")
    offline_stage = {}
    if context is not None:
        offline_stage = next(
            (item for item in context.get("stages") or [] if item.get("id") == "offline"),
            {},
        )
    if args.required_nodes_missing:
        status = "fail"
        reason_codes.append(REASON_REQUIRED_NODE_MISSING)
    if required_path is not None:
        required_nodes = json.loads(required_path.read_text(encoding="utf-8"))
        if not isinstance(required_nodes, list):
            status = "fail"
            reason_codes.append(REASON_SCHEDULE_INCOMPLETE)
            required_nodes = []
        if collection_path is not None and not collection_path.is_file():
            status = "fail"
            reason_codes.append(REASON_SCHEDULE_INCOMPLETE)
            collection_path = None
        ledger_path = outputs.get("ledger")
        if ledger_path is None:
            status = "fail"
            reason_codes.append(REASON_SCHEDULE_INCOMPLETE)
        else:
            reason_codes.extend(
                _ledger_covers_required(
                    ledger_path=ledger_path,
                    required_nodes=[str(item) for item in required_nodes],
                    collection_path=collection_path,
                )
            )
        if context is not None:
            if sha256_file(required_path) != offline_stage.get("required_nodes_digest"):
                status = "fail"
                reason_codes.append(REASON_PREREGISTRATION_INVALID)
            if threshold_path is None or sha256_file(threshold_path) != offline_stage.get(
                "thresholds_digest"
            ):
                status = "fail"
                reason_codes.append(REASON_PREREGISTRATION_INVALID)
    elif context is not None:
        status = "fail"
        reason_codes.append(REASON_REQUIRED_NODE_MISSING)

    namespace_records: dict[str, Any] = {}
    for spec in args.namespace_observation or []:
        role, _, raw_path = str(spec).partition("=")
        if not role or not raw_path:
            status = "fail"
            reason_codes.append(NAMESPACE_REASON_UNAVAILABLE)
            continue
        observation_path = Path(raw_path).resolve()
        if not observation_path.is_file():
            status = "fail"
            reason_codes.append(NAMESPACE_REASON_UNAVAILABLE)
            continue
        observation = verify_network_namespace(
            role=role,
            observation_path=observation_path,
            expected_launcher_digest=args.namespace_launcher_digest,
        )
        outputs[f"network_namespace:{role}"] = observation_path
        namespace_records[role] = {
            "ok": observation["ok"],
            "digest": observation.get("observation_digest"),
            "errors": observation.get("errors") or [],
        }
        if not observation["ok"]:
            status = "fail"
            reason_codes.extend(observation.get("errors") or [NAMESPACE_REASON_UNAVAILABLE])
    if context is not None:
        expected_namespace_roles = {
            role
            for role in offline_stage.get("outputs") or []
            if role.startswith("network_namespace:")
        }
        for role in sorted(expected_namespace_roles):
            if role.removeprefix("network_namespace:") not in namespace_records:
                status = "fail"
                reason_codes.append(NAMESPACE_REASON_UNAVAILABLE)
    if (context is not None or args.require_network_namespace) and not namespace_records:
        status = "fail"
        reason_codes.append(NAMESPACE_REASON_UNAVAILABLE)

    before = args.artifact_sha_before
    after = args.artifact_sha_after
    if before is not None and after is not None and before != after:
        status = "fail"
        reason_codes.append(REASON_ARTIFACT_CHANGED)

    output_paths: dict[str, str] = {}
    output_hashes: dict[str, str] = {}
    for role, path in outputs.items():
        if not path.is_file():
            status = "fail"
            reason_codes.append(REASON_OUTPUT_MISSING)
            continue
        try:
            output_paths[role] = path.relative_to(evidence_root).as_posix()
        except ValueError:
            status = "fail"
            reason_codes.append(REASON_OUTPUT_MISSING)
            continue
        output_hashes[role] = sha256_file(path)

    if "source_report" not in outputs:
        status = "fail"
        reason_codes.append(REASON_OFFLINE_FAILED)
    if "installed_report" not in outputs:
        status = "fail"
        reason_codes.append(REASON_SCHEDULE_INCOMPLETE)

    if context is not None:
        installed_report = outputs.get("installed_report")
        if installed_report is not None:
            reason_codes.extend(validate_matrix_report(installed_report))
        comparison = outputs.get("installed_comparison")
        if comparison is None:
            reason_codes.append(REASON_SCHEDULE_INCOMPLETE)
        else:
            reason_codes.extend(validate_comparison_report(comparison))
        smoke = outputs.get("installed_smoke")
        if smoke is None:
            reason_codes.append(REASON_SCHEDULE_INCOMPLETE)
        else:
            reason_codes.extend(validate_verification_report(smoke))
        for role in (
            "installed_verification_before",
            "installed_verification_after",
        ):
            report = outputs.get(role)
            if report is None:
                reason_codes.append(REASON_INSTALLED_UNVERIFIED)
            else:
                reason_codes.extend(validate_verification_report(report))
        if args.installed_comparison_exit != 0:
            reason_codes.append(REASON_OFFLINE_FAILED)
        if args.installed_smoke_exit != 0:
            reason_codes.append(REASON_OFFLINE_FAILED)
        if reason_codes:
            status = "fail"

    envelope = make_envelope(
        run_id=str(run_id),
        stage_id="offline",
        artifact_id="",
        commit=None,
        wheel_sha256=None,
        config_digest=args.config_digest,
        dataset_digest=args.dataset_digest,
        runner_mode="installed-wheel" if "installed_report" in outputs else "source-regression",
        output_hashes=output_hashes,
        output_paths=output_paths,
        status=status,
        reason_codes=list(dict.fromkeys(reason_codes)),
    )
    if context:
        envelope.update(
            {
                "artifact_id": context.get("artifact_id"),
                "commit": context.get("commit"),
                "wheel_sha256": context.get("wheel_sha256"),
                "config_digest": args.config_digest
                or next(
                    (
                        stage.get("config_digest")
                        for stage in context.get("stages") or []
                        if stage.get("id") == "offline"
                    ),
                    None,
                ),
                "dataset_digest": args.dataset_digest
                or next(
                    (
                        stage.get("dataset_digest")
                        for stage in context.get("stages") or []
                        if stage.get("id") == "offline"
                    ),
                    None,
                ),
                "schedule_digest": next(
                    (
                        stage.get("schedule_digest")
                        for stage in context.get("stages") or []
                        if stage.get("id") == "offline"
                    ),
                    None,
                ),
                "runner_mode": next(
                    (
                        stage.get("runner_mode")
                        for stage in context.get("stages") or []
                        if stage.get("id") == "offline"
                    ),
                    "source+installed",
                ),
                "source_tree": context.get("source_tree") or "clean",
            }
        )
        expected_roles = set(
            (context.get("stage_outputs") or {}).get("offline", [])
        )
        if expected_roles != set(output_hashes):
            status = "fail"
            envelope["status"] = "fail"
            envelope["reason_codes"] = list(
                dict.fromkeys([*envelope["reason_codes"], REASON_RECEIPT_MISMATCH])
            )
            reason_codes.append(REASON_RECEIPT_MISMATCH)
    else:
        manifest = _load_json(manifest_path)
        envelope.update(
            {
                "artifact_id": manifest.get("artifact_id"),
                "commit": manifest.get("commit"),
                "wheel_sha256": manifest.get("wheel_sha256"),
            }
        )

    receipt = {
        "schema": SCHEMA_OFFLINE_RECEIPT,
        "envelope": envelope,
        "source_runtime": "source-regression",
        "installed_runtime": "installed-wheel",
        "required_nodes_digest": (
            sha256_file(required_path) if required_path is not None else args.required_nodes_digest
        ),
        "thresholds_digest": (
            sha256_file(threshold_path) if threshold_path is not None else None
        ),
        "exits": {
            "installed_comparison": args.installed_comparison_exit,
            "installed_smoke": args.installed_smoke_exit,
        },
        "namespace_observations": namespace_records,
        "release_bound": bool(context),
    }
    out = Path(args.output).resolve()
    try:
        publish_envelope(out, "offline-receipt.json", receipt)
    except FileExistsError:
        log.error("offline_duplicate")
        return 1
    print(json.dumps({"ok": envelope["status"] == "pass", "status": envelope["status"]}, sort_keys=True))
    return 0 if envelope["status"] == "pass" else 1


def cmd_live(args: argparse.Namespace) -> int:
    """Record live disposition without inventing usage."""

    policy = _load_json(Path(args.policy).resolve())
    live_mode = policy.get("live")
    pin = _load_json(Path(args.expected_run_id_file).resolve())
    disposition: dict[str, Any] = {}
    if args.disposition:
        try:
            disposition = _load_json(Path(args.disposition).resolve())
        except (ValueError, OSError):
            disposition = {"invalid": True}
    authorized = bool(disposition.get("authorized", args.authorized))
    dispatch_occurred = bool(disposition.get("dispatch_occurred", args.dispatch_occurred))
    runner_qualified = bool(
        disposition.get("runner_qualified", args.runner_qualified)
    )
    blocking = bool(disposition.get("blocking_regression", args.blocking_regression))
    safety_verified = bool(
        disposition.get("safety_verified", args.safety_verified)
    )
    usage_json = disposition.get("usage_json") or args.usage_json
    has_key = bool(os.environ.get("DEEPSEEK_API_KEY", "").strip())
    reason_codes: list[str] = []
    state = "not_evaluated"
    measured = {
        "dispatched": 0,
        "successes": 0,
        "input_tokens": None,
        "output_tokens": None,
        "total_tokens": None,
        "tokens_per_success": None,
        "coverage_complete": False,
    }
    if disposition.get("invalid"):
        state = "invalid_or_incomplete"
        reason_codes.append("live_disposition_invalid")
    elif disposition and (
        disposition.get("run_id") != pin.get("run_id")
        or disposition.get("artifact_id") != pin.get("artifact_id")
    ):
        state = "invalid_or_incomplete"
        reason_codes.append("live_disposition_unbound")
    if usage_json:
        usage_path = Path(str(usage_json)).resolve()
        payload = _load_json(usage_path)
        rows = payload.get("dispatches") if isinstance(payload, dict) else None
        if not isinstance(rows, list):
            state = "invalid_or_incomplete"
            reason_codes.append("live_usage_incomplete")
            rows = []
        measured = aggregate_measured_usage(rows)
    if state == "invalid_or_incomplete":
        pass
    elif live_mode not in {"optional", "required"}:
        state = "invalid_or_incomplete"
        reason_codes.append("live_policy_invalid")
    elif not authorized or not has_key:
        state = "not_evaluated"
        reason_codes.append("live_not_authorized" if not authorized else "live_key_missing")
    elif not runner_qualified:
        state = "not_evaluated"
        reason_codes.append("live_runner_not_qualified")
    elif blocking:
        state = "evaluated_fail"
        reason_codes.append("live_blocking_regression")
    elif dispatch_occurred and (
        args.usage_complete is False or not measured.get("coverage_complete")
    ):
        state = "invalid_or_incomplete"
        reason_codes.append("live_usage_incomplete")
    elif dispatch_occurred and args.usage_complete and measured.get("coverage_complete"):
        state = "evaluated_pass"
    else:
        state = "not_evaluated"
        reason_codes.append("live_not_dispatched")

    if live_mode == "required" and state != "evaluated_pass":
        # Required live cannot pass without a complete measured run.
        if state == "not_evaluated":
            reason_codes.append("live_required_unevaluated")

    verified_no_dispatch = (
        state == "not_evaluated" and not dispatch_occurred and not usage_json
    )
    receipt = {
        "schema": SCHEMA_LIVE_RECEIPT,
        "envelope": make_envelope(
            run_id=str(pin.get("run_id")),
            stage_id="live",
            artifact_id=str(pin.get("artifact_id")),
            commit=None,
            wheel_sha256=None,
            config_digest=policy.get("digest"),
            dataset_digest=None,
            runner_mode="live",
            output_hashes={},
            status=state,
            reason_codes=list(dict.fromkeys(reason_codes)),
        ),
        "policy_live": live_mode,
        "state": state,
        "measured_usage_available": bool(
            measured.get("coverage_complete") and state == "evaluated_pass"
        ),
        "dispatch_occurred": dispatch_occurred,
        "verified_no_dispatch": verified_no_dispatch,
        "blocking_regression": blocking,
        "safety_verified": safety_verified,
        "measured_usage": measured,
    }
    out = Path(args.output).resolve()
    try:
        publish_envelope(out, "live-receipt.json", receipt)
    except FileExistsError:
        return 1
    print(json.dumps({"ok": True, "state": state, "Live": _live_label(state, live_mode)}, sort_keys=True))
    return 0


def _live_label(state: str, live_mode: str | None) -> str:
    if state == "not_evaluated":
        return "Not evaluated"
    if state == "invalid_or_incomplete":
        return "Inconclusive"
    if state == "evaluated_fail":
        return "Failed"
    if state == "evaluated_pass":
        return "Pass"
    return "Not evaluated"


def _gate(
    *,
    status: str,
    detail: str | None = None,
) -> dict[str, Any]:
    return {"status": status, "detail": detail}


def decide_release(
    *,
    repo: Path,
    commit: str,
    evidence_root: Path,
    policy_path: Path,
    output: Path,
    manifest_path: Path | None,
    expected_run_id: str | None,
    git_exe: str | None = None,
    run_path: Path | None = None,
    pin_path: Path | None = None,
    preregistration_path: Path | None = None,
    build_inputs_path: Path | None = None,
    blind_signature_path: Path | None = None,
    freeze_signature_path: Path | None = None,
) -> tuple[dict[str, Any], int]:
    log.info("decide_start commit=%s", commit[:12] if commit else "?")
    gates: dict[str, dict[str, Any]] = {
        "build": _gate(status="missing"),
        "binding": _gate(status="missing"),
        "offline": _gate(status="missing"),
        "blind": _gate(status="missing"),
        "live": _gate(status="missing"),
    }
    issues: list[str] = []
    context: dict[str, Any] | None = None
    verified_commit = None
    wheel_hash = None
    artifact_id = None

    policy: dict[str, Any] = {}
    try:
        policy = _load_policy(policy_path)
    except (ValueError, OSError):
        gates["live"] = _gate(status="invalid", detail="policy_invalid")
        issues.append("policy_invalid")

    release_inputs = (
        run_path is not None
        and pin_path is not None
        and preregistration_path is not None
        and build_inputs_path is not None
        and manifest_path is not None
    )
    if release_inputs:
        context = validate_run(
            repo=repo,
            manifest_path=manifest_path,
            run_path=run_path,
            pin_path=pin_path,
            preregistration_path=preregistration_path,
            policy_path=policy_path,
            build_inputs_path=build_inputs_path,
            git_exe=git_exe,
        )
        binding = context.get("binding") or {}
        if binding.get("ok") and not context.get("errors"):
            gates["binding"] = _gate(status="pass")
            gates["build"] = _gate(status="pass")
            verified_commit = binding.get("commit")
            wheel_hash = binding.get("wheel_sha256")
            artifact_id = binding.get("artifact_id")
        else:
            codes = list(context.get("errors") or binding.get("errors") or [])
            gates["binding"] = _gate(status="fail", detail=",".join(codes))
            gates["build"] = _gate(status="invalid", detail="binding_failed")
            issues.extend(codes)
        if expected_run_id and context.get("run_id") != expected_run_id:
            gates["binding"] = _gate(status="fail", detail=REASON_RUN_PIN_MISMATCH)
            issues.append(REASON_RUN_PIN_MISMATCH)
    else:
        gates["binding"] = _gate(status="invalid", detail="release_run_missing")
        gates["build"] = _gate(status="invalid", detail="release_run_missing")
        issues.append("release_run_missing")
        if manifest_path is not None and manifest_path.is_file():
            binding = verify_artifact_binding(
                manifest_path=manifest_path, repo=repo, git_exe=git_exe
            )
            verified_commit = binding.get("commit")
            wheel_hash = binding.get("wheel_sha256")
            artifact_id = binding.get("artifact_id")

    if verified_commit and commit and verified_commit != commit:
        gates["binding"] = _gate(status="fail", detail="commit_mismatch")
        issues.append("commit_mismatch")

    if context is not None and not context.get("errors"):
        freeze_ok = False
        if freeze_signature_path is not None:
            openssl = str(policy.get("openssl") or shutil.which("openssl") or "openssl")
            pubkey = policy.get("custodian_pubkey")
            fingerprint = policy.get("custodian_key_fingerprint")
            freeze_path = Path(str(run_path)).parent / "freeze.json"
            if not pubkey or not fingerprint or not freeze_path.is_file():
                issues.append("freeze_signature_missing")
            else:
                custody = verify_custody_signature(
                    openssl=openssl,
                    public_key=Path(str(pubkey)),
                    message=freeze_path,
                    signature=freeze_signature_path,
                    expected_fingerprint=str(fingerprint),
                )
                freeze_ok = custody["ok"]
                if not freeze_ok:
                    issues.extend(custody["errors"])
                if freeze_ok:
                    try:
                        freeze_payload = _load_json(freeze_path)
                    except (ValueError, OSError):
                        freeze_payload = {}
                    expected_freeze = _build_freeze_payload(
                        run=context.get("run") or {},
                        preregistration=context.get("preregistration") or {},
                        policy_digest=str(context.get("policy_digest") or ""),
                        stages=context.get("stages") or [],
                        captured_at=freeze_payload.get("captured_at"),
                    )
                    if freeze_payload != expected_freeze:
                        freeze_ok = False
                        issues.append("freeze_payload_mismatch")
        else:
            issues.append("freeze_signature_missing")
        if not freeze_ok:
            gates["binding"] = _gate(status="invalid", detail="freeze_custody_invalid")

    offline_path = evidence_root / "offline-receipt.json"
    if context is not None and offline_path.is_file():
        validated = validate_receipt(
            stage="offline",
            receipt_path=offline_path,
            evidence_root=evidence_root,
            context=context,
        )
        envelope = (validated.get("receipt") or {}).get("envelope") or {}
        if (validated.get("receipt") or {}).get("synthetic") is True:
            gates["offline"] = _gate(status="invalid", detail="synthetic_not_eligible")
            issues.append("synthetic_not_eligible")
        elif not validated["ok"]:
            gates["offline"] = _gate(status="invalid", detail=",".join(validated["errors"]))
            issues.extend(validated["errors"])
        elif envelope.get("status") == "pass":
            gates["offline"] = _gate(status="pass")
        else:
            gates["offline"] = _gate(
                status="fail", detail=",".join(envelope.get("reason_codes") or [])
            )
            issues.append("offline_failed")
    else:
        gates["offline"] = _gate(status="missing")
        issues.append("offline_missing")

    blind_path = evidence_root / "blind-receipt.json"
    if context is not None and blind_path.is_file():
        validated = validate_receipt(
            stage="blind",
            receipt_path=blind_path,
            evidence_root=evidence_root,
            context=context,
        )
        envelope = (validated.get("receipt") or {}).get("envelope") or {}
        synthetic = (validated.get("receipt") or {}).get("synthetic") is True
        custody_ok = False
        openssl = str(policy.get("openssl") or shutil.which("openssl") or "openssl")
        pubkey = policy.get("custodian_pubkey")
        fingerprint = policy.get("custodian_key_fingerprint")
        if blind_signature_path is None or not pubkey or not fingerprint:
            issues.append("custody_signature_missing")
        else:
            custody = verify_custody_signature(
                openssl=openssl,
                public_key=Path(str(pubkey)),
                message=blind_path,
                signature=blind_signature_path,
                expected_fingerprint=str(fingerprint),
            )
            custody_ok = custody["ok"]
            if not custody_ok:
                issues.extend(custody["errors"])
        if synthetic:
            gates["blind"] = _gate(status="invalid", detail="synthetic_not_eligible")
            issues.append("synthetic_not_eligible")
        elif (
            next(
                (
                    item.get("oracle_commitment")
                    for item in context.get("stages") or []
                    if item.get("id") == "blind"
                ),
                None,
            )
            and (validated.get("receipt") or {}).get("oracle_commitment")
            != next(
                item.get("oracle_commitment")
                for item in context.get("stages") or []
                if item.get("id") == "blind"
            )
        ):
            gates["blind"] = _gate(status="invalid", detail=REASON_HOLDOUT_INVALID)
            issues.append(REASON_HOLDOUT_INVALID)
        elif not validated["ok"]:
            gates["blind"] = _gate(status="invalid", detail=",".join(validated["errors"]))
            issues.extend(validated["errors"])
        elif not custody_ok:
            gates["blind"] = _gate(status="invalid", detail="custody_signature_invalid")
        elif envelope.get("status") == "pass":
            gates["blind"] = _gate(status="pass")
        else:
            gates["blind"] = _gate(
                status="fail", detail=",".join(envelope.get("reason_codes") or [])
            )
            issues.append("blind_failed")
    else:
        gates["blind"] = _gate(status="missing", detail=REASON_HOLDOUT_MISSING)
        issues.append(REASON_HOLDOUT_MISSING)

    live_policy = policy.get("live")
    live_path = evidence_root / "live-receipt.json"
    if context is not None and live_path.is_file():
        try:
            live = _load_json(live_path)
        except (ValueError, OSError):
            live = {}
        state = live.get("state") or (live.get("envelope") or {}).get("status")
        verified_no_dispatch = live.get("verified_no_dispatch") is True
        blocking = live.get("blocking_regression") is True
        safety_verified = live.get("safety_verified") is True
        bound = (live.get("envelope") or {}).get("run_id") == context.get("run_id")
        if not bound:
            gates["live"] = _gate(status="invalid", detail="run_id_mismatch")
            issues.append("live_run_mismatch")
        elif live.get("synthetic") is True:
            gates["live"] = _gate(status="invalid", detail="synthetic_not_eligible")
            issues.append("synthetic_not_eligible")
        elif blocking:
            gates["live"] = _gate(status="fail", detail="blocking_regression")
            issues.append("live_blocking_regression")
        elif live_policy == "required":
            if state == "evaluated_pass":
                gates["live"] = _gate(status="pass")
            else:
                gates["live"] = _gate(status="fail", detail=str(state))
                issues.append("live_required_unsatisfied")
        elif live_policy == "optional":
            if state == "not_evaluated" and verified_no_dispatch:
                gates["live"] = _gate(status="not_required", detail="Live: Not evaluated")
            elif state in {"invalid_or_incomplete", "not_evaluated"} and safety_verified:
                gates["live"] = _gate(status="not_required", detail="Live: Inconclusive")
                issues.append("live_inconclusive_no_savings_claim")
            else:
                gates["live"] = _gate(status="invalid", detail=str(state))
                issues.append("live_unsafe_or_unknown")
        else:
            gates["live"] = _gate(status="invalid", detail="policy_invalid")
            issues.append("live_policy_invalid")
    else:
        gates["live"] = _gate(status="missing", detail="live_receipt_missing")
        issues.append("live_receipt_missing")

    required_ok = all(
        gates[name]["status"] in {"pass", "not_required"}
        for name in ("build", "binding", "offline", "blind", "live")
    )
    verdict = "Ready (for opt-in)" if required_ok else "Not ready"
    decision = {
        "schema": SCHEMA_RELEASE_DECISION,
        "requested_commit": commit or None,
        "verified_commit": verified_commit,
        "wheel_sha256": wheel_hash,
        "artifact_id": artifact_id,
        "run_id": (context or {}).get("run_id") or expected_run_id,
        "gates": gates,
        "live_label": (
            (gates["live"].get("detail") if gates["live"]["status"] == "not_required" else gates["live"]["status"])
        ),
        "unresolved_issues": list(dict.fromkeys(issues)),
        "verdict": verdict,
        "measured_token_savings_claimed": False,
    }
    attempt = output / f"decision-{uuid.uuid4().hex[:8]}"
    attempt.mkdir(parents=True, exist_ok=False)
    _atomic_write_json(attempt / "release-decision.json", decision)
    md = _decision_markdown(decision)
    (attempt / "release-decision.md").write_text(md, encoding="utf-8")
    log.info("decide_done verdict=%s", verdict)
    return decision, (0 if verdict.startswith("Ready") else 1)


def _decision_markdown(decision: Mapping[str, Any]) -> str:
    lines = [
        "# V2 Release Decision",
        "",
        f"Verdict: **{decision['verdict']}**",
        "",
        f"- Requested commit: `{decision.get('requested_commit')}`",
        f"- Verified commit: `{decision.get('verified_commit')}`",
        f"- Wheel: `{decision.get('wheel_sha256')}`",
        f"- Artifact ID: `{decision.get('artifact_id')}`",
        f"- Run ID: `{decision.get('run_id')}`",
        "",
        "## Gates",
        "",
    ]
    for name, gate in (decision.get("gates") or {}).items():
        lines.append(f"- {name}: `{gate.get('status')}` ({gate.get('detail')})")
    lines.extend(
        [
            "",
            "## Unresolved issues",
            "",
        ]
    )
    issues = decision.get("unresolved_issues") or []
    if not issues:
        lines.append("- none")
    else:
        for item in issues:
            lines.append(f"- {item}")
    lines.extend(
        [
            "",
            f"Measured token savings claimed: `{decision.get('measured_token_savings_claimed')}`",
            "",
        ]
    )
    return "\n".join(lines)


def cmd_decide(args: argparse.Namespace) -> int:
    manifest = Path(args.manifest).resolve() if args.manifest else None
    expected = args.expected_run_id
    if args.expected_run_id_file:
        pin = Path(args.expected_run_id_file)
        if pin.is_file():
            expected = _load_json(pin.resolve()).get("run_id")
        elif expected is None:
            expected = None
    try:
        decision, code = decide_release(
            repo=Path(args.repo).resolve(),
            commit=args.commit,
            evidence_root=Path(args.evidence_root).resolve(),
            policy_path=Path(args.policy).resolve(),
            output=Path(args.output).resolve(),
            manifest_path=manifest,
            expected_run_id=expected,
            git_exe=args.git,
            run_path=Path(args.release_run).resolve() if args.release_run else None,
            pin_path=(
                Path(args.expected_run_id_file).resolve()
                if args.expected_run_id_file
                else None
            ),
            preregistration_path=(
                Path(args.preregistration).resolve() if args.preregistration else None
            ),
            build_inputs_path=(
                Path(args.build_inputs).resolve() if args.build_inputs else None
            ),
            blind_signature_path=(
                Path(args.blind_signature).resolve() if args.blind_signature else None
            ),
            freeze_signature_path=(
                Path(args.freeze_signature).resolve() if args.freeze_signature else None
            ),
        )
    except Exception as exc:  # noqa: BLE001
        log.error("decide_malformed reason=%s", exc)
        return 2
    print(json.dumps({"verdict": decision["verdict"], "gates": decision["gates"]}, sort_keys=True))
    return code


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="release_evidence")
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="Double-build from a clean full commit OID")
    build.add_argument("--repo", required=True)
    build.add_argument("--commit", required=True)
    build.add_argument("--output", required=True)
    build.add_argument("--build-inputs", required=True)
    build.set_defaults(func=cmd_build)

    bind = sub.add_parser(
        "bind-artifact", help="Publish artifact-binding.json from a verified build proof"
    )
    bind.add_argument("--repo", required=True)
    bind.add_argument("--commit", required=True)
    bind.add_argument("--evidence-root", required=True)
    bind.add_argument("--build-proof", required=True)
    bind.add_argument("--build-inputs", required=True)
    bind.add_argument("--git", default=None)
    bind.set_defaults(func=cmd_bind_artifact)

    verify = sub.add_parser("verify-binding", help="Revalidate artifact-binding.json")
    verify.add_argument("--manifest", required=True)
    verify.add_argument("--repo", required=True)
    verify.add_argument("--git", default=None)
    verify.add_argument("--build-inputs", default=None)
    verify.add_argument("--installed-python", default=None)
    verify.set_defaults(func=cmd_verify_binding)

    freeze = sub.add_parser("freeze-run", help="Create ReleaseRunV1 before evidence")
    freeze.add_argument("--manifest", required=True)
    freeze.add_argument("--preregistration", required=True)
    freeze.add_argument("--output", required=True)
    freeze.add_argument("--repo", default=None)
    freeze.add_argument("--policy", default=None)
    freeze.add_argument("--build-inputs", default=None)
    freeze.add_argument("--pin-output", default=None)
    freeze.add_argument("--git", default=None)
    freeze.set_defaults(func=cmd_freeze_run)

    offline = sub.add_parser("offline", help="Publish OfflineReceiptV1")
    offline.add_argument("--repo", required=True)
    offline.add_argument("--manifest", required=True)
    offline.add_argument("--evidence-root", required=True)
    offline.add_argument("--expected-run-id-file", required=True)
    offline.add_argument("--output", required=True)
    offline.add_argument("--source-report", default=None)
    offline.add_argument("--installed-report", default=None)
    offline.add_argument("--installed-comparison", default=None)
    offline.add_argument("--installed-smoke", default=None)
    offline.add_argument("--installed-verification-before", default=None)
    offline.add_argument("--installed-verification-after", default=None)
    offline.add_argument("--installed-thresholds", default=None)
    offline.add_argument("--installed-comparison-exit", type=int, default=None)
    offline.add_argument("--installed-smoke-exit", type=int, default=None)
    offline.add_argument("--config-digest", default=None)
    offline.add_argument("--dataset-digest", default=None)
    offline.add_argument("--release-run", default=None)
    offline.add_argument("--preregistration", default=None)
    offline.add_argument("--policy", default=None)
    offline.add_argument("--build-inputs", default=None)
    offline.add_argument("--required-nodes-digest", default=None)
    offline.add_argument("--required-nodes-missing", action="store_true")
    offline.add_argument("--required-nodes-file", default=None)
    offline.add_argument("--ledger-path", default=None)
    offline.add_argument("--collection-ledger", default=None)
    offline.add_argument("--require-network-namespace", action="store_true")
    offline.add_argument("--namespace-launcher", default=None)
    offline.add_argument("--namespace-launcher-digest", default=None)
    offline.add_argument(
        "--namespace-observation",
        action="append",
        default=[],
        metavar="ROLE=PATH",
        help="Launcher-written isolation observation for one workload role",
    )
    offline.add_argument("--artifact-sha-before", default=None)
    offline.add_argument("--artifact-sha-after", default=None)
    offline.add_argument("--git", default=None)
    offline.set_defaults(func=cmd_offline)

    live = sub.add_parser("live", help="Publish LiveReceiptV1 disposition")
    live.add_argument("--policy", required=True)
    live.add_argument("--expected-run-id-file", required=True)
    live.add_argument("--output", required=True)
    live.add_argument("--authorized", action="store_true")
    live.add_argument("--runner-qualified", action=argparse.BooleanOptionalAction, default=False)
    live.add_argument("--dispatch-occurred", action="store_true")
    live.add_argument("--usage-complete", action="store_true")
    live.add_argument("--blocking-regression", action="store_true")
    live.add_argument("--usage-json", default=None)
    live.add_argument("--disposition", default=None)
    live.add_argument("--safety-verified", action="store_true")
    live.set_defaults(func=cmd_live)

    decide = sub.add_parser("decide", help="Fail-closed release eligibility verdict")
    decide.add_argument("--repo", required=True)
    decide.add_argument("--commit", required=True)
    decide.add_argument("--evidence-root", required=True)
    decide.add_argument("--policy", required=True)
    decide.add_argument("--output", required=True)
    decide.add_argument("--manifest", default=None)
    decide.add_argument("--expected-run-id", default=None)
    decide.add_argument("--expected-run-id-file", default=None)
    decide.add_argument("--release-run", default=None)
    decide.add_argument("--preregistration", default=None)
    decide.add_argument("--build-inputs", default=None)
    decide.add_argument("--blind-signature", default=None)
    decide.add_argument("--freeze-signature", default=None)
    decide.add_argument("--git", default=None)
    decide.set_defaults(func=cmd_decide)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    _configure_logging()
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    log.debug("command=%s", args.command)
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
