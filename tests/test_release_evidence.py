"""Synthetic tests for the stdlib release-evidence driver."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from benchmarks import release_evidence as re


def _git(repo: Path, *args: str) -> str:
    completed = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    return completed.stdout.strip()


def _init_repo(root: Path) -> Path:
    repo = root / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "release@example.test")
    _git(repo, "config", "user.name", "Release Evidence")
    (repo / "README.md").write_text("# fixture\n", encoding="utf-8")
    (repo / "pyproject.toml").write_text(
        textwrap.dedent(
            """\
            [project]
            name = "lean-weave"
            version = "0.1.0"
            requires-python = ">=3.12"
            [build-system]
            requires = ["uv_build>=0.13.6,<0.14.0"]
            build-backend = "uv_build"
            """
        ),
        encoding="utf-8",
    )
    (repo / "uv.lock").write_text("# lock\n", encoding="utf-8")
    driver_src = Path(__file__).resolve().parents[1] / "benchmarks" / "release_evidence.py"
    dest = repo / "benchmarks"
    dest.mkdir()
    shutil.copy2(driver_src, dest / "release_evidence.py")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "seed")
    return repo


def _full_oid(repo: Path) -> str:
    return _git(repo, "rev-parse", "HEAD")


def _build_inputs(path: Path, *, payload_hex: str, filename: str = "lean_weave-0.1.0-py3-none-any.whl") -> Path:
    data = {
        "mode": "synthetic",
        "python": shutil.which("python3") or "python3",
        "git": shutil.which("git") or "git",
        "uv": shutil.which("uv") or "uv",
        "wheel_filename": filename,
        "synthetic_wheel_bytes": payload_hex,
    }
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def test_canonical_digest_matches_conditions():
    from lean_weave.benchmark.conditions import canonical_digest as product

    vectors = [
        "plain",
        {"b": 2, "a": 1},
        [{"z": 1}, {"a": [3, 2]}],
    ]
    for item in vectors:
        assert re.canonical_digest(item) == product(item)


def test_build_ignores_dirty_authoring_tree(tmp_path):
    repo = _init_repo(tmp_path)
    # Dirty authoring tree must not affect detached builds.
    (repo / "README.md").write_text("# dirty authoring\n", encoding="utf-8")
    commit = _full_oid(repo)
    inputs = _build_inputs(tmp_path / "inputs.json", payload_hex=b"wheel-a".hex())
    out = tmp_path / "evidence"
    out.mkdir()
    code = re.main(
        [
            "build",
            "--repo",
            str(repo),
            "--commit",
            commit,
            "--output",
            str(out),
            "--build-inputs",
            str(inputs),
        ]
    )
    assert code == 0
    proofs = list(out.glob("build-*/build-proof.json"))
    assert len(proofs) == 1
    proof = json.loads(proofs[0].read_text(encoding="utf-8"))
    assert proof["matching"] is True
    assert proof["wheel_sha256"] == re.sha256_bytes(b"wheel-a")
    assert all(item["before"]["clean"] and item["after"]["clean"] for item in proof["builds"])


def test_build_rejects_short_sha_and_ref(tmp_path):
    repo = _init_repo(tmp_path)
    commit = _full_oid(repo)
    inputs = _build_inputs(tmp_path / "inputs.json", payload_hex=b"x".hex())
    out = tmp_path / "evidence"
    out.mkdir()
    short = commit[:12]
    code = re.main(
        [
            "build",
            "--repo",
            str(repo),
            "--commit",
            short,
            "--output",
            str(out),
            "--build-inputs",
            str(inputs),
        ]
    )
    assert code == 1
    proof = json.loads(next(out.glob("build-*/build-proof.json")).read_text(encoding="utf-8"))
    assert re.REASON_COMMIT_INVALID in proof["errors"]


def test_build_records_wheel_mismatch(tmp_path, monkeypatch):
    repo = _init_repo(tmp_path)
    commit = _full_oid(repo)
    inputs = _build_inputs(tmp_path / "inputs.json", payload_hex=b"same".hex())
    out = tmp_path / "evidence"
    out.mkdir()

    original = re._write_synthetic_wheel
    calls = {"n": 0}

    def flaky(directory, filename, payload):
        calls["n"] += 1
        if calls["n"] == 2:
            payload = b"other"
        return original(directory, filename, payload)

    monkeypatch.setattr(re, "_write_synthetic_wheel", flaky)
    code = re.main(
        [
            "build",
            "--repo",
            str(repo),
            "--commit",
            commit,
            "--output",
            str(out),
            "--build-inputs",
            str(inputs),
        ]
    )
    assert code == 1
    proof = json.loads(next(out.glob("build-*/build-proof.json")).read_text(encoding="utf-8"))
    assert re.REASON_WHEEL_MISMATCH in proof["errors"]
    assert proof["matching"] is False


def _matching_proof(commit: str, tree: str, wheel: Path, evidence: Path) -> dict:
    digest = re.sha256_file(wheel)
    artifacts = evidence / "artifacts"
    artifacts.mkdir(parents=True, exist_ok=True)
    preserved = []
    for index in (1, 2):
        copy = artifacts / f"build{index}-{wheel.name}"
        copy.write_bytes(wheel.read_bytes())
        preserved.append(f"artifacts/{copy.name}")
    return {
        "schema": re.SCHEMA_BUILD_PROOF,
        "commit": commit,
        "tree": tree,
        "matching": True,
        "wheel_filename": wheel.name,
        "wheel_sha256": digest,
        "builds": [
            {
                "index": 1,
                "before": {"ok": True, "clean": True},
                "after": {"ok": True, "clean": True},
                "wheel_sha256": digest,
                "preserved_relative": preserved[0],
            },
            {
                "index": 2,
                "before": {"ok": True, "clean": True},
                "after": {"ok": True, "clean": True},
                "wheel_sha256": digest,
                "preserved_relative": preserved[1],
            },
        ],
        "errors": [],
    }


def test_binding_and_freeze_roundtrip(tmp_path):
    repo = _init_repo(tmp_path)
    commit = _full_oid(repo)
    tree = _git(repo, "rev-parse", f"{commit}^{{tree}}")
    evidence = tmp_path / "evidence"
    artifacts = evidence / "artifacts"
    artifacts.mkdir(parents=True)
    wheel = artifacts / "lean_weave-0.1.0-py3-none-any.whl"
    wheel.write_bytes(b"bound-wheel")
    lock_digest = re.sha256_bytes((repo / "uv.lock").read_bytes())
    py_digest = re.sha256_bytes((repo / "pyproject.toml").read_bytes())
    proof = _matching_proof(commit, tree, wheel, evidence)
    binding = re.build_artifact_binding(
        evidence_root=evidence,
        proof=proof,
        wheel_relative="artifacts/lean_weave-0.1.0-py3-none-any.whl",
        lock_digest=lock_digest,
        pyproject_digest=py_digest,
        tool={"mode": "synthetic"},
    )
    manifest = evidence / "artifact-binding.json"
    re._atomic_write_json(manifest, binding)
    result = re.verify_artifact_binding(manifest_path=manifest, repo=repo)
    assert result["ok"] is True

    # Mutated wheel fails.
    wheel.write_bytes(b"mutated")
    bad = re.verify_artifact_binding(manifest_path=manifest, repo=repo)
    assert bad["ok"] is False
    assert re.REASON_BINDING_MISMATCH in bad["errors"]
    wheel.write_bytes(b"bound-wheel")

    prereg = evidence / "prereg.json"
    prereg.write_text(
        json.dumps(
            {
                "policy_digest": "sha256:" + "a" * 64,
                "custodian": {
                    "key_fingerprint": "sha256:" + "b" * 64,
                    "approval_id": "approval-1",
                },
                "stages": [
                    {"id": "offline", "tool": "pytest"},
                    {"id": "blind", "tool": "blind-capture"},
                    {"id": "live", "tool": "live"},
                ],
            }
        ),
        encoding="utf-8",
    )
    freeze_out = evidence / "runs"
    freeze_out.mkdir()
    frozen = re.freeze_run(
        manifest_path=manifest,
        preregistration_path=prereg,
        output=freeze_out,
        run_nonce="fixed-nonce",
    )
    assert frozen["run_id"].startswith("sha256:")
    pin = json.loads((freeze_out / "run-id-pin.json").read_text(encoding="utf-8"))
    assert pin["run_id"] == frozen["run_id"]

    # Path escape rejected.
    with pytest.raises(ValueError, match="path_escape"):
        re._resolve_under(evidence, "../escape.whl")


def test_duplicate_publication_rejected(tmp_path):
    root = tmp_path / "out"
    root.mkdir()
    envelope = re.make_envelope(
        run_id="sha256:" + "c" * 64,
        stage_id="offline",
        artifact_id="sha256:" + "d" * 64,
        commit=None,
        wheel_sha256=None,
        config_digest=None,
        dataset_digest=None,
        runner_mode="source-regression",
        output_hashes={},
        status="pass",
        reason_codes=[],
    )
    re.publish_envelope(root, "offline-receipt.json", envelope)
    with pytest.raises(FileExistsError):
        re.publish_envelope(root, "offline-receipt.json", envelope)


def test_decide_missing_evidence_is_not_ready(tmp_path):
    repo = _init_repo(tmp_path)
    commit = _full_oid(repo)
    policy = tmp_path / "policy.json"
    policy.write_text(json.dumps({"live": "optional"}), encoding="utf-8")
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    out = tmp_path / "decisions"
    out.mkdir()
    decision, code = re.decide_release(
        repo=repo,
        commit=commit,
        evidence_root=evidence,
        policy_path=policy,
        output=out,
        manifest_path=None,
        expected_run_id=None,
    )
    assert code == 1
    assert decision["verdict"] == "Not ready"
    assert decision["gates"]["binding"]["status"] == "invalid"
    assert decision["gates"]["blind"]["status"] == "missing"
    assert decision["gates"]["live"]["status"] == "missing"
    assert decision["measured_token_savings_claimed"] is False


OPENSSL = shutil.which("openssl")


def _ed25519_keypair(tmp_path: Path) -> tuple[Path, Path]:
    if OPENSSL is None:
        pytest.skip("openssl unavailable")
    key = tmp_path / "custodian.pem"
    pub = tmp_path / "custodian.pub"
    generated = subprocess.run(
        [OPENSSL, "genpkey", "-algorithm", "Ed25519", "-out", str(key)],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if generated.returncode != 0:
        pytest.skip("openssl Ed25519 unavailable")
    subprocess.run(
        [OPENSSL, "pkey", "-in", str(key), "-pubout", "-out", str(pub)],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return key, pub


def _sign(openssl: str, key: Path, message: Path, signature: Path) -> None:
    subprocess.run(
        [
            openssl,
            "pkeyutl",
            "-sign",
            "-inkey",
            str(key),
            "-rawin",
            "-in",
            str(message),
            "-out",
            str(signature),
        ],
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def _release_fixture(tmp_path, monkeypatch, *, live: str = "optional"):
    repo, commit, inputs, out, proof = _bind_fixture(tmp_path, monkeypatch)
    binding = re.bind_artifact(
        repo=repo,
        commit=commit,
        evidence_root=out,
        proof_path=proof,
        build_inputs_path=inputs,
    )
    manifest = out / "artifact-binding.json"
    re.write_exclusive_json(manifest, binding)
    key, pub = _ed25519_keypair(tmp_path)
    algorithm, fingerprint = re.key_fingerprint(openssl=OPENSSL, public_key=pub)
    assert algorithm == "ed25519"

    prereg_dir = tmp_path / "prereg"
    prereg_dir.mkdir()
    files = {
        "config.yaml": b"frozen-config\n",
        "dataset.json": b'{"cases": []}\n',
        "schedule.json": b'{"schedule": []}\n',
        "required-nodes.json": b'["tests/test_contract.py::test_contract"]\n',
        "thresholds.json": b'{"gates": []}\n',
    }
    for name, content in files.items():
        (prereg_dir / name).write_bytes(content)
    digests = {name: re.sha256_bytes(content) for name, content in files.items()}
    custody = {
        "key_fingerprint": fingerprint,
        "approval_id": "custodian-approval-1",
        "independence": "independent-author-and-reviewer",
        "exposure": "sealed-no-development-access",
    }
    commitment = "sha256:" + "c" * 64
    stages = [
        {
            "id": "offline",
            "tool": "pytest",
            "runner_mode": "source+installed",
            "config": "config.yaml",
            "dataset": "dataset.json",
            "schedule": "schedule.json",
            "config_digest": digests["config.yaml"],
            "dataset_digest": digests["dataset.json"],
            "schedule_digest": digests["schedule.json"],
            "outputs": sorted(
                re.OFFLINE_BASE_OUTPUTS | re.OFFLINE_NAMESPACE_OUTPUTS
            ),
            "required_nodes": "required-nodes.json",
            "thresholds": "thresholds.json",
            "required_nodes_digest": digests["required-nodes.json"],
            "thresholds_digest": digests["thresholds.json"],
        },
        {
            "id": "blind",
            "tool": "blind",
            "runner_mode": "installed-wheel",
            "config": "config.yaml",
            "dataset": "dataset.json",
            "schedule": "schedule.json",
            "config_digest": digests["config.yaml"],
            "dataset_digest": digests["dataset.json"],
            "schedule_digest": digests["schedule.json"],
            "outputs": ["capture_index", "capture_seal", "score_result"],
            "capture_commitment": commitment,
            "oracle_commitment": "sha256:" + "e" * 64,
        },
        {
            "id": "live",
            "tool": "live",
            "runner_mode": "live",
            "config": "config.yaml",
            "dataset": "dataset.json",
            "schedule": "schedule.json",
            "config_digest": digests["config.yaml"],
            "dataset_digest": digests["dataset.json"],
            "schedule_digest": digests["schedule.json"],
            "outputs": [],
        },
    ]
    policy = {
        "owner": "release-board",
        "approval_id": "approval-1",
        "revision": "revision-7",
        "live": live,
        "custodian_pubkey": str(pub),
        "custodian_key_fingerprint": fingerprint,
        "custodian_approval_id": "custodian-approval-1",
        "openssl": OPENSSL,
    }
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(json.dumps(policy), encoding="utf-8")
    prereg = {
        "policy_owner": "release-board",
        "policy_approval_id": "approval-1",
        "run_nonce": "frozen-nonce",
        "stages": stages,
        "custodian": custody,
        "gates": {"required": ["offline", "blind"]},
        "tools": {
            "capture_sha256": "sha256:" + "1" * 64,
            "scorer_sha256": "sha256:" + "2" * 64,
        },
    }
    prereg_path = prereg_dir / "prereg.json"
    prereg_path.write_text(json.dumps(prereg), encoding="utf-8")
    runs = tmp_path / "runs"
    runs.mkdir()
    pin_path = tmp_path / "run-id-pin.json"
    frozen = re.freeze_run(
        manifest_path=manifest,
        preregistration_path=prereg_path,
        output=runs,
        repo=repo,
        policy_path=policy_path,
        build_inputs_path=inputs,
        pin_output=pin_path,
    )
    freeze_path = Path(frozen["run_dir"]) / "freeze.json"
    freeze_sig = tmp_path / "freeze.sig"
    _sign(OPENSSL, key, freeze_path, freeze_sig)

    # Receipt outputs live under the evidence root.
    source = out / "source.xml"
    installed = out / "installed.json"
    comparison = out / "comparison.json"
    smoke = out / "smoke.json"
    verify_before = out / "verify-before.json"
    verify_after = out / "verify-after.json"
    ledger = out / "ledger.json"
    collection_ledger = out / "collection-ledger.json"
    required_nodes = out / "required-nodes.json"
    thresholds = out / "thresholds.json"
    node = "tests/test_contract.py::test_contract"
    source.write_text("<tests/>", encoding="utf-8")
    installed.write_text(
        json.dumps(
            {
                "schema_version": 3,
                "rows": [
                    {
                        "arm_id": f"a-{repeat}-{variant}",
                        "case_id": "c1",
                        "variant": variant,
                        "repetition": repeat,
                    }
                    for repeat in (1, 2, 3)
                    for variant in ("v1", "v2")
                ],
            }
        ),
        encoding="utf-8",
    )
    comparison.write_text(
        json.dumps(
            {
                "axis": "strategy",
                "comparable": True,
                "pairs": 3,
                "baseline_variant": "v1",
                "candidate_variant": "v2",
                "baseline_correct": 3,
                "candidate_correct": 3,
                "failed_gates": [],
                "unevaluable_gates": [],
                "gates": [
                    {
                        "metric": "retrieval_hit_rate",
                        "provenance": "workflow-matrix",
                        "status": "passed",
                    }
                ],
                "metrics": {"incorrect_pairs": 0, "errors": 0, "not_started": 0},
            }
        ),
        encoding="utf-8",
    )
    smoke.write_text(json.dumps({"ok": True}), encoding="utf-8")
    verify_before.write_text(json.dumps({"ok": True}), encoding="utf-8")
    verify_after.write_text(json.dumps({"ok": True}), encoding="utf-8")
    ledger.write_text(
        json.dumps(
            {
                "schema": "lw-pytest-ledger-v1",
                "exitstatus": 0,
                "collection": [node],
                "collection_errors": [],
                "duplicate_reports": [],
                "outcomes": {
                    node: {"setup": "passed", "call": "passed", "teardown": "passed"}
                },
            }
        ),
        encoding="utf-8",
    )
    collection_ledger.write_text(
        json.dumps(
            {
                "schema": "lw-pytest-ledger-v1",
                "exitstatus": 0,
                "collection": [node],
                "collection_errors": [],
                "duplicate_reports": [],
                "outcomes": {},
            }
        ),
        encoding="utf-8",
    )
    required_nodes.write_bytes(files["required-nodes.json"])
    thresholds.write_bytes(files["thresholds.json"])
    observations = out / "observations"
    observations.mkdir()
    namespace_args: list[str] = []
    for role in sorted(re.OFFLINE_NAMESPACE_ROLES):
        observation_path = observations / f"{role}.json"
        observation_path.write_text(
            json.dumps(_isolation_observation(role=role)), encoding="utf-8"
        )
        namespace_args.extend(
            ["--namespace-observation", f"{role}={observation_path}"]
        )
    offline_args = [
        "offline",
        "--repo",
        str(repo),
        "--manifest",
        str(manifest),
        "--evidence-root",
        str(out),
        "--expected-run-id-file",
        str(pin_path),
        "--output",
        str(out),
        "--release-run",
        str(Path(frozen["run_dir"]) / "release-run.json"),
        "--preregistration",
        str(prereg_path),
        "--policy",
        str(policy_path),
        "--build-inputs",
        str(inputs),
        "--source-report",
        str(source),
        "--installed-report",
        str(installed),
        "--installed-comparison",
        str(comparison),
        "--installed-comparison-exit",
        "0",
        "--installed-smoke",
        str(smoke),
        "--installed-smoke-exit",
        "0",
        "--installed-verification-before",
        str(verify_before),
        "--installed-verification-after",
        str(verify_after),
        "--installed-thresholds",
        str(thresholds),
        "--required-nodes-file",
        str(required_nodes),
        "--ledger-path",
        str(ledger),
        "--collection-ledger",
        str(collection_ledger),
        *namespace_args,
    ]
    assert re.main(offline_args) == 0, (out / "offline-receipt.json").read_text(
        encoding="utf-8"
    )

    def envelope(stage: str, roles: dict[str, Path], status: str = "pass") -> dict:
        return re.make_envelope(
            run_id=frozen["run_id"],
            stage_id=stage,
            artifact_id=binding["artifact_id"],
            commit=commit,
            wheel_sha256=binding["wheel_sha256"],
            config_digest=digests["config.yaml"] if stage != "live" else None,
            dataset_digest=digests["dataset.json"] if stage != "live" else None,
            runner_mode="installed-wheel",
            output_hashes={role: re.sha256_file(path) for role, path in roles.items()},
            output_paths={role: path.relative_to(out).as_posix() for role, path in roles.items()},
            status=status,
            reason_codes=[] if status == "pass" else ["dependency_gate_failed"],
            schedule_digest=digests["schedule.json"] if stage != "live" else None,
            source_tree="clean",
        )

    index = out / "capture-index.json"
    index.write_text(
        json.dumps(
            {
                "schema": "lw-blind-capture-index-v1",
                "run_id": frozen["run_id"],
                "artifact_id": binding["artifact_id"],
                "commit": commit,
                "tree": binding["tree"],
                "wheel_sha256": binding["wheel_sha256"],
                "suite_digest": digests["dataset.json"],
                "schedule_digest": digests["schedule.json"],
                "config_digest": digests["config.yaml"],
                "cases": [],
            }
        ),
        encoding="utf-8",
    )
    seal = out / "capture-seal.json"
    seal.write_text(
        json.dumps(
            {
                "schema": "lw-blind-capture-seal-v1",
                "run_id": frozen["run_id"],
                "artifact_id": binding["artifact_id"],
                "commit": commit,
                "tree": binding["tree"],
                "wheel_sha256": binding["wheel_sha256"],
                "index_sha256": re.sha256_file(index),
                "suite_digest": digests["dataset.json"],
                "schedule_digest": digests["schedule.json"],
                "config_digest": digests["config.yaml"],
                "synthetic": False,
            }
        ),
        encoding="utf-8",
    )
    score_result = out / "score-result.json"
    score_result.write_text(
        json.dumps(
            {
                "schema": "lw-blind-score-v1",
                "ok": True,
                "suite_digest": digests["dataset.json"],
                "schedule_digest": digests["schedule.json"],
                "reason_codes": [],
                "gates": {"paired_delivery": True},
            }
        ),
        encoding="utf-8",
    )
    blind_receipt = out / "blind-receipt.json"
    blind_receipt.write_text(
        json.dumps(
            {
                "schema": "lw-blind-receipt-v1",
                "oracle_commitment": "sha256:" + "e" * 64,
                "envelope": envelope(
                    "blind",
                    {
                        "capture_index": index,
                        "capture_seal": seal,
                        "score_result": score_result,
                    },
                ),
            }
        )
        + "\n",
        encoding="utf-8",
    )
    blind_sig = tmp_path / "blind.sig"
    _sign(OPENSSL, key, blind_receipt, blind_sig)

    live_out = out / "live"
    live_out.mkdir()
    env = {
        "DEEPSEEK_API_KEY": os.environ.get("DEEPSEEK_API_KEY", ""),
    }
    monkeypatch.setenv("DEEPSEEK_API_KEY", env["DEEPSEEK_API_KEY"])
    assert (
        re.main(
            [
                "live",
                "--policy",
                str(policy_path),
                "--expected-run-id-file",
                str(pin_path),
                "--output",
                str(live_out),
            ]
        )
        == 0
    )
    (out / "live-receipt.json").write_bytes((live_out / "live-receipt.json").read_bytes())

    return {
        "repo": repo,
        "commit": commit,
        "binding": binding,
        "manifest": manifest,
        "out": out,
        "policy": policy_path,
        "prereg": prereg_path,
        "inputs": inputs,
        "pin": pin_path,
        "run": Path(frozen["run_dir"]) / "release-run.json",
        "freeze_sig": freeze_sig,
        "blind_sig": blind_sig,
        "blind_receipt": blind_receipt,
        "offline_args": offline_args,
    }


def _decide(fixture, tmp_path):
    out = tmp_path / "decisions"
    out.mkdir(exist_ok=True)
    expected = (
        re._load_json(fixture["pin"])["run_id"] if fixture["pin"].is_file() else None
    )
    return re.decide_release(
        repo=fixture["repo"],
        commit=fixture["commit"],
        evidence_root=fixture["out"],
        policy_path=fixture["policy"],
        output=out,
        manifest_path=fixture["manifest"],
        expected_run_id=expected,
        run_path=fixture["run"],
        pin_path=fixture["pin"],
        preregistration_path=fixture["prereg"],
        build_inputs_path=fixture["inputs"],
        blind_signature_path=fixture["blind_sig"],
        freeze_signature_path=fixture["freeze_sig"],
    )


def test_decide_failed_blind_and_optional_live(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    receipt = fixture["blind_receipt"]
    payload = json.loads(receipt.read_text(encoding="utf-8"))
    payload["envelope"]["status"] = "fail"
    payload["envelope"]["reason_codes"] = ["dependency_gate_failed"]
    receipt.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    _sign(OPENSSL, tmp_path / "custodian.pem", receipt, fixture["blind_sig"])
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["gates"]["offline"]["status"] == "pass"
    assert decision["gates"]["blind"]["status"] == "fail"
    assert decision["verdict"] == "Not ready"


def test_synthetic_evidence_cannot_become_ready(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    for name in ("offline-receipt.json", "live-receipt.json"):
        path = fixture["out"] / name
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["synthetic"] = True
        path.write_text(json.dumps(payload), encoding="utf-8")
    blind = fixture["blind_receipt"]
    payload = json.loads(blind.read_text(encoding="utf-8"))
    payload["synthetic"] = True
    blind.write_text(json.dumps(payload) + "\n", encoding="utf-8")
    _sign(OPENSSL, tmp_path / "custodian.pem", blind, fixture["blind_sig"])
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["verdict"] == "Not ready"
    assert "synthetic_not_eligible" in decision["unresolved_issues"]
    assert decision["gates"]["offline"]["status"] == "invalid"
    assert decision["gates"]["blind"]["status"] == "invalid"
    assert decision["measured_token_savings_claimed"] is False


def test_offline_release_rejects_missing_isolation_and_thresholds(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    filtered: list[str] = []
    skip_next = False
    for item in fixture["offline_args"]:
        if skip_next:
            skip_next = False
            continue
        if item in {"--namespace-observation", "--installed-thresholds"}:
            skip_next = True
            continue
        filtered.append(item)
    output_index = filtered.index("--output") + 1
    filtered[output_index] = str(fixture["out"] / "offline-missing")
    assert re.main(filtered) == 1
    receipt = json.loads(
        (fixture["out"] / "offline-missing" / "offline-receipt.json").read_text(
            encoding="utf-8"
        )
    )
    assert re.NAMESPACE_REASON_UNAVAILABLE in receipt["envelope"]["reason_codes"]
    assert re.REASON_PREREGISTRATION_INVALID in receipt["envelope"]["reason_codes"]


def test_release_validators_accept_complete_bound_records(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    context = re.validate_run(
        repo=fixture["repo"],
        manifest_path=fixture["manifest"],
        run_path=fixture["run"],
        pin_path=fixture["pin"],
        preregistration_path=fixture["prereg"],
        policy_path=fixture["policy"],
        build_inputs_path=fixture["inputs"],
    )
    assert context["errors"] == []
    for stage in ("offline", "blind"):
        validated = re.validate_receipt(
            stage=stage,
            receipt_path=fixture["out"] / f"{stage}-receipt.json",
            evidence_root=fixture["out"],
            context=context,
        )
        assert validated["ok"] is True, validated
    assert fixture["pin"].is_file()
    assert fixture["freeze_sig"].is_file()


def test_decide_required_live_missing(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch, live="required")
    (fixture["out"] / "live-receipt.json").unlink()
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["gates"]["live"]["status"] == "missing"
    assert decision["verdict"] == "Not ready"


def test_decide_rejects_missing_pin_and_reused_receipt(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    fixture["pin"].unlink()
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["verdict"] == "Not ready"
    assert re.REASON_RUN_PIN_MISSING in decision["unresolved_issues"]


def test_decide_rejects_tampered_offline_output(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    (fixture["out"] / "installed.json").write_text("{}", encoding="utf-8")
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["gates"]["offline"]["status"] == "invalid"
    assert re.REASON_OUTPUT_DIGEST_MISMATCH in decision["unresolved_issues"]


def test_decide_rejects_invalid_custody_signature(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    fixture["blind_sig"].write_bytes(b"not-a-signature")
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["verdict"] == "Not ready"
    assert "custody_signature_invalid" in decision["unresolved_issues"]


def test_decide_rejects_mutated_preregistration(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    prereg = json.loads(Path(fixture["prereg"]).read_text(encoding="utf-8"))
    prereg["run_nonce"] = "different-nonce"
    Path(fixture["prereg"]).write_text(json.dumps(prereg), encoding="utf-8")
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["verdict"] == "Not ready"
    assert (
        re.REASON_PREREGISTRATION_INVALID in decision["unresolved_issues"]
        or re.REASON_RUN_PIN_MISMATCH in decision["unresolved_issues"]
        or re.REASON_RUN_IDENTITY_MISMATCH in decision["unresolved_issues"]
    )


def test_live_optional_without_auth_is_not_evaluated(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    pin = tmp_path / "pin.json"
    pin.write_text(
        json.dumps({"run_id": "sha256:" + "e" * 64, "artifact_id": "sha256:" + "f" * 64}),
        encoding="utf-8",
    )
    policy = tmp_path / "policy.json"
    policy.write_text(json.dumps({"live": "optional", "digest": "sha256:" + "1" * 64}), encoding="utf-8")
    out = tmp_path / "live"
    code = re.main(
        [
            "live",
            "--policy",
            str(policy),
            "--expected-run-id-file",
            str(pin),
            "--output",
            str(out),
        ]
    )
    assert code == 0
    receipt = json.loads((out / "live-receipt.json").read_text(encoding="utf-8"))
    assert receipt["state"] == "not_evaluated"


def _write_minimal_wheel(path: Path, *, package_bytes: bytes = b"print(1)\n") -> Path:
    import base64
    import hashlib
    import zipfile

    record_hash = "sha256=" + base64.urlsafe_b64encode(
        hashlib.sha256(package_bytes).digest()
    ).decode("ascii").rstrip("=")
    record = (
        f"lean_weave/__init__.py,{record_hash},{len(package_bytes)}\n"
        "lean_weave-0.1.0.dist-info/RECORD,,\n"
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("lean_weave/__init__.py", package_bytes)
        archive.writestr("lean_weave-0.1.0.dist-info/RECORD", record)
    return path


def test_installed_wheel_rejects_shadow_and_editable(tmp_path):
    wheel = _write_minimal_wheel(tmp_path / "pkg.whl")
    digest = re.sha256_file(wheel)
    site = tmp_path / "site"
    site.mkdir()
    (site / "lean_weave.pth").write_text("shadow\n", encoding="utf-8")
    bad = re.verify_installed_wheel(
        wheel_path=wheel,
        expected_sha256=digest,
        site_packages=site,
    )
    assert bad["ok"] is False
    assert re.REASON_INSTALLED_UNVERIFIED in bad["errors"]

    ok = re.verify_installed_wheel(
        wheel_path=wheel,
        expected_sha256=digest,
        site_packages=None,
    )
    assert ok["ok"] is True
    editable = tmp_path / "lean_weave.egg-link"
    editable.write_text("x", encoding="utf-8")
    bad2 = re.verify_installed_wheel(
        wheel_path=wheel,
        expected_sha256=digest,
        editable_marker=editable,
    )
    assert bad2["ok"] is False


def test_installed_wheel_record_mismatch(tmp_path):
    wheel = _write_minimal_wheel(tmp_path / "pkg.whl", package_bytes=b"ok\n")
    digest = re.sha256_file(wheel)
    site = tmp_path / "site"
    pkg = site / "lean_weave"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_bytes(b"tampered\n")
    meta = site / "lean_weave-0.1.0.dist-info"
    meta.mkdir()
    (meta / "RECORD").write_text("x", encoding="utf-8")
    bad = re.verify_installed_wheel(
        wheel_path=wheel,
        expected_sha256=digest,
        site_packages=site,
    )
    assert bad["ok"] is False
    assert re.REASON_INSTALLED_UNVERIFIED in bad["errors"]


def test_binding_rejects_stale_lock(tmp_path):
    repo = _init_repo(tmp_path)
    commit = _full_oid(repo)
    tree = _git(repo, "rev-parse", f"{commit}^{{tree}}")
    evidence = tmp_path / "evidence"
    artifacts = evidence / "artifacts"
    artifacts.mkdir(parents=True)
    wheel = artifacts / "pkg.whl"
    wheel.write_bytes(b"wheel")
    binding = re.build_artifact_binding(
        evidence_root=evidence,
        proof=_matching_proof(commit, tree, wheel, evidence),
        wheel_relative="artifacts/pkg.whl",
        lock_digest=re.sha256_bytes(b"stale-lock"),
        pyproject_digest=re.sha256_bytes((repo / "pyproject.toml").read_bytes()),
        tool={},
    )
    manifest = evidence / "artifact-binding.json"
    re._atomic_write_json(manifest, binding)
    result = re.verify_artifact_binding(manifest_path=manifest, repo=repo)
    assert result["ok"] is False
    assert re.REASON_BINDING_MISMATCH in result["errors"]


def test_historical_baseline_not_release_schema():
    baseline = Path("benchmarks/baselines/v1-offline-baseline.json")
    assert baseline.is_file()
    payload = json.loads(baseline.read_text(encoding="utf-8"))
    assert payload.get("schema") != re.SCHEMA_RELEASE_DECISION


def test_release_binding_env_wheel_not_formal(tmp_path, monkeypatch):
    from lean_weave.benchmark import conditions

    wheel = tmp_path / "pkg-0.1-py3-none-any.whl"
    wheel.write_bytes(b"wheel-bytes")
    monkeypatch.setenv("LEAN_WEAVE_BENCHMARK_WHEEL", str(wheel))
    monkeypatch.setattr(conditions, "code_tree_dirty", lambda: False)
    binding = conditions.release_binding()
    assert binding["wheel_sha256"].startswith("sha256:")
    assert binding["release_eligible"] is False
    assert "formal_binding_required" in binding["reasons"]
    assert "source_tree_dirty" not in binding["reasons"]


def test_build_rejects_altered_driver(tmp_path):
    repo = _init_repo(tmp_path)
    # Commit a different driver blob than the running module.
    (repo / "benchmarks" / "release_evidence.py").write_text("# altered\n", encoding="utf-8")
    _git(repo, "add", "benchmarks/release_evidence.py")
    _git(repo, "commit", "-m", "alter-driver")
    commit = _full_oid(repo)
    inputs = _build_inputs(tmp_path / "inputs.json", payload_hex=b"wheel".hex())
    out = tmp_path / "evidence"
    out.mkdir()
    code = re.main(
        [
            "build",
            "--repo",
            str(repo),
            "--commit",
            commit,
            "--output",
            str(out),
            "--build-inputs",
            str(inputs),
        ]
    )
    assert code == 1
    proof = json.loads(next(out.glob("build-*/build-proof.json")).read_text(encoding="utf-8"))
    assert "driver_bytes_mismatch" in proof["errors"]
    assert proof["matching"] is False


def test_freeze_pin_create_once(tmp_path):
    repo = _init_repo(tmp_path)
    commit = _full_oid(repo)
    tree = _git(repo, "rev-parse", f"{commit}^{{tree}}")
    evidence = tmp_path / "evidence"
    artifacts = evidence / "artifacts"
    artifacts.mkdir(parents=True)
    wheel = artifacts / "pkg.whl"
    wheel.write_bytes(b"wheel")
    binding = re.build_artifact_binding(
        evidence_root=evidence,
        proof=_matching_proof(commit, tree, wheel, evidence),
        wheel_relative="artifacts/pkg.whl",
        lock_digest=re.sha256_bytes((repo / "uv.lock").read_bytes()),
        pyproject_digest=re.sha256_bytes((repo / "pyproject.toml").read_bytes()),
        tool={},
    )
    manifest = evidence / "artifact-binding.json"
    re._atomic_write_json(manifest, binding)
    prereg = evidence / "prereg.json"
    prereg.write_text(
        json.dumps(
            {
                "policy_digest": "sha256:" + "a" * 64,
                "custodian": {"key_fingerprint": "sha256:" + "b" * 64, "approval_id": "a1"},
                "stages": [{"id": "offline", "tool": "pytest"}],
            }
        ),
        encoding="utf-8",
    )
    freeze_out = evidence / "runs"
    freeze_out.mkdir()
    re.freeze_run(
        manifest_path=manifest,
        preregistration_path=prereg,
        output=freeze_out,
        run_nonce="n1",
    )
    with pytest.raises(FileExistsError, match="duplicate_run_id_pin"):
        re.freeze_run(
            manifest_path=manifest,
            preregistration_path=prereg,
            output=freeze_out,
            run_nonce="n2",
        )


def test_verify_binding_rejects_mismatched_build_digests(tmp_path):
    repo = _init_repo(tmp_path)
    commit = _full_oid(repo)
    tree = _git(repo, "rev-parse", f"{commit}^{{tree}}")
    evidence = tmp_path / "evidence"
    artifacts = evidence / "artifacts"
    artifacts.mkdir(parents=True)
    wheel = artifacts / "pkg.whl"
    wheel.write_bytes(b"wheel")
    proof = _matching_proof(commit, tree, wheel, evidence)
    proof["builds"][1]["wheel_sha256"] = re.sha256_bytes(b"other")
    (evidence / proof["builds"][1]["preserved_relative"]).write_bytes(b"other")
    binding = re.build_artifact_binding(
        evidence_root=evidence,
        proof=proof,
        wheel_relative="artifacts/pkg.whl",
        lock_digest=re.sha256_bytes((repo / "uv.lock").read_bytes()),
        pyproject_digest=re.sha256_bytes((repo / "pyproject.toml").read_bytes()),
        tool={},
    )
    # Force matching claim while digests disagree.
    binding["build_proof"]["matching"] = True
    binding["artifact_id"] = re.canonical_digest(
        {key: value for key, value in binding.items() if key != "artifact_id"}
    )
    manifest = evidence / "artifact-binding.json"
    re._atomic_write_json(manifest, binding)
    result = re.verify_artifact_binding(manifest_path=manifest, repo=repo)
    assert result["ok"] is False
    assert re.REASON_BINDING_MISMATCH in result["errors"]


def test_aggregate_measured_usage_rules():
    measured = re.aggregate_measured_usage(
        [
            {"dispatched": True, "success": True, "input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
            {"dispatched": True, "success": False, "input_tokens": 4, "output_tokens": 1, "total_tokens": 5},
            {"no_send": True, "dispatched": False, "input_tokens": 99, "output_tokens": 99, "total_tokens": 198},
            {"estimate_only": True, "dispatched": True, "input_tokens": 1, "output_tokens": 1, "total_tokens": 2},
        ]
    )
    assert measured["dispatched"] == 2
    assert measured["successes"] == 1
    assert measured["total_tokens"] == 20
    assert measured["tokens_per_success"] == 20.0
    incomplete = re.aggregate_measured_usage(
        [{"dispatched": True, "success": True, "input_tokens": 1}]
    )
    assert incomplete["coverage_complete"] is False
    assert incomplete["tokens_per_success"] is None


def test_offline_required_nodes_missing(tmp_path):
    repo = _init_repo(tmp_path)
    commit = _full_oid(repo)
    tree = _git(repo, "rev-parse", f"{commit}^{{tree}}")
    evidence = tmp_path / "evidence"
    artifacts = evidence / "artifacts"
    artifacts.mkdir(parents=True)
    wheel = artifacts / "pkg.whl"
    wheel.write_bytes(b"wheel")
    binding = re.build_artifact_binding(
        evidence_root=evidence,
        proof=_matching_proof(commit, tree, wheel, evidence),
        wheel_relative="artifacts/pkg.whl",
        lock_digest=re.sha256_bytes((repo / "uv.lock").read_bytes()),
        pyproject_digest=re.sha256_bytes((repo / "pyproject.toml").read_bytes()),
        tool={},
    )
    manifest = evidence / "artifact-binding.json"
    re._atomic_write_json(manifest, binding)
    pin = evidence / "pin.json"
    pin.write_text(
        json.dumps({"run_id": "sha256:" + "1" * 64, "artifact_id": binding["artifact_id"]}),
        encoding="utf-8",
    )
    source = evidence / "source.xml"
    installed = evidence / "installed.json"
    source.write_text("<tests/>", encoding="utf-8")
    installed.write_text("{}", encoding="utf-8")
    required = evidence / "required.json"
    required.write_text(json.dumps(["tests/workflow/test_orchestrator.py::test_a"]), encoding="utf-8")
    ledger = evidence / "ledger.json"
    ledger.write_text(
        json.dumps(
            {
                "schema": "lw-pytest-ledger-v1",
                "exitstatus": 0,
                "collection": [
                    "tests/workflow/test_orchestrator.py::test_a",
                    "tests/workflow/test_orchestrator.py::test_b",
                ],
                "collection_errors": [],
                "duplicate_reports": [],
                "outcomes": {
                    "tests/workflow/test_orchestrator.py::test_b": {
                        "setup": "passed",
                        "call": "passed",
                        "teardown": "passed",
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    out = evidence / "offline-out"
    code = re.main(
        [
            "offline",
            "--repo",
            str(repo),
            "--manifest",
            str(manifest),
            "--evidence-root",
            str(evidence),
            "--expected-run-id-file",
            str(pin),
            "--source-report",
            str(source),
            "--installed-report",
            str(installed),
            "--required-nodes-file",
            str(required),
            "--ledger-path",
            str(ledger),
            "--output",
            str(out),
        ]
    )
    assert code == 1
    receipt = json.loads((out / "offline-receipt.json").read_text(encoding="utf-8"))
    assert re.REASON_REQUIRED_NODE_MISSING in receipt["envelope"]["reason_codes"]


def test_validate_matrix_and_comparison_reports(tmp_path):
    matrix = {
        "schema_version": 3,
        "rows": [
            {
                "arm_id": f"a{repeat}-{variant}",
                "case_id": "c1",
                "variant": variant,
                "repetition": repeat,
            }
            for repeat in (1, 2, 3)
            for variant in ("v1", "v2")
        ],
    }
    path = tmp_path / "matrix.json"
    path.write_text(json.dumps(matrix), encoding="utf-8")
    assert re.validate_matrix_report(path) == []
    matrix["rows"].pop()
    path.write_text(json.dumps(matrix), encoding="utf-8")
    assert re.REASON_SCHEDULE_INCOMPLETE in re.validate_matrix_report(path)

    comparison = {
        "axis": "strategy",
        "comparable": True,
        "pairs": 3,
        "baseline_variant": "v1",
        "candidate_variant": "v2",
        "baseline_correct": 3,
        "candidate_correct": 3,
        "failed_gates": [],
        "unevaluable_gates": [],
        "gates": [
            {
                "metric": "retrieval_hit_rate",
                "provenance": "workflow-matrix",
                "status": "passed",
            }
        ],
        "metrics": {"incorrect_pairs": 0, "errors": 0, "not_started": 0},
    }
    cpath = tmp_path / "comparison.json"
    cpath.write_text(json.dumps(comparison), encoding="utf-8")
    assert re.validate_comparison_report(cpath) == []
    for mutation, expected in (
        (lambda p: p.update(comparable=False), re.REASON_OFFLINE_FAILED),
        (lambda p: p.update(failed_gates=["retrieval"]), re.REASON_OFFLINE_FAILED),
        (lambda p: p.update(axis="model"), re.REASON_SCHEDULE_INCOMPLETE),
        (lambda p: p.update(candidate_variant="v3"), re.REASON_SCHEDULE_INCOMPLETE),
        (lambda p: p["metrics"].update(incorrect_pairs=1), re.REASON_OFFLINE_FAILED),
    ):
        payload = json.loads(json.dumps(comparison))
        mutation(payload)
        cpath.write_text(json.dumps(payload), encoding="utf-8")
        assert expected in re.validate_comparison_report(cpath)

    verify = tmp_path / "verify.json"
    verify.write_text(json.dumps({"ok": True}), encoding="utf-8")
    assert re.validate_verification_report(verify) == []
    verify.write_text(json.dumps({"ok": False}), encoding="utf-8")
    assert re.validate_verification_report(verify) == [re.REASON_OFFLINE_FAILED]


def _bound_live_receipt(fixture, **overrides) -> None:
    run = re._load_json(fixture["run"])
    receipt = {
        "schema": re.SCHEMA_LIVE_RECEIPT,
        "state": "not_evaluated",
        "verified_no_dispatch": False,
        "blocking_regression": False,
        "safety_verified": False,
        "envelope": re.make_envelope(
            run_id=run["run_id"],
            stage_id="live",
            artifact_id=run["artifact_id"],
            commit=run["commit"],
            wheel_sha256=run["wheel_sha256"],
            config_digest=None,
            dataset_digest=None,
            runner_mode="live",
            output_hashes={},
            output_paths={},
            status=overrides.get("state", "not_evaluated"),
            reason_codes=[],
        ),
    }
    receipt.update(overrides)
    (fixture["out"] / "live-receipt.json").write_text(
        json.dumps(receipt), encoding="utf-8"
    )


def test_live_optional_no_dispatch_and_inconclusive(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    decision, code = _decide(fixture, tmp_path)
    assert decision["gates"]["live"]["status"] == "not_required"
    assert decision["live_label"] == "Live: Not evaluated"

    _bound_live_receipt(
        fixture,
        state="invalid_or_incomplete",
        safety_verified=True,
    )
    decision, code = _decide(fixture, tmp_path)
    assert code == 0
    assert decision["gates"]["live"]["status"] == "not_required"
    assert decision["live_label"] == "Live: Inconclusive"
    assert "live_inconclusive_no_savings_claim" in decision["unresolved_issues"]
    assert decision["measured_token_savings_claimed"] is False

    _bound_live_receipt(
        fixture,
        state="invalid_or_incomplete",
        safety_verified=False,
    )
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["gates"]["live"]["status"] == "invalid"


def test_live_blocking_regression_preserved(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    _bound_live_receipt(
        fixture,
        state="evaluated_fail",
        blocking_regression=True,
        safety_verified=True,
    )
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["gates"]["live"]["status"] == "fail"
    assert "live_blocking_regression" in decision["unresolved_issues"]

    # A blocking regression wins even when measured usage is incomplete.
    pin = re._load_json(fixture["pin"])
    policy = re._load_json(fixture["policy"])
    policy["live"] = "optional"
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(json.dumps(policy), encoding="utf-8")
    out = tmp_path / "live-out"
    disposition = tmp_path / "disposition.json"
    disposition.write_text(
        json.dumps(
            {
                "run_id": pin["run_id"],
                "artifact_id": pin["artifact_id"],
                "authorized": True,
                "dispatch_occurred": True,
                "runner_qualified": True,
                "blocking_regression": True,
                "safety_verified": True,
            }
        ),
        encoding="utf-8",
    )
    usage = tmp_path / "usage.json"
    usage.write_text(json.dumps({"dispatches": [{"dispatched": True, "success": True}]}), encoding="utf-8")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
    assert (
        re.main(
            [
                "live",
                "--policy",
                str(policy_path),
                "--expected-run-id-file",
                str(fixture["pin"]),
                "--output",
                str(out),
                "--disposition",
                str(disposition),
                "--usage-json",
                str(usage),
                "--usage-complete",
            ]
        )
        == 0
    )
    receipt = json.loads((out / "live-receipt.json").read_text(encoding="utf-8"))
    assert receipt["state"] == "evaluated_fail"
    assert receipt["dispatch_occurred"] is True


def test_live_synthetic_pass_is_ineligible(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    _bound_live_receipt(
        fixture,
        state="evaluated_pass",
        synthetic=True,
    )
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["gates"]["live"]["status"] == "invalid"
    assert "synthetic_not_eligible" in decision["unresolved_issues"]


def test_receipt_role_coverage_and_missing_output(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    installed = fixture["out"] / "installed.json"
    installed.unlink()
    decision, code = _decide(fixture, tmp_path)
    assert decision["gates"]["offline"]["status"] == "invalid"
    assert re.REASON_OUTPUT_MISSING in decision["unresolved_issues"]


def test_decide_rejects_substituted_frozen_inputs(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    dataset = Path(fixture["prereg"]).parent / "dataset.json"
    dataset.write_text('{"case": ["substituted"]}', encoding="utf-8")
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["verdict"] == "Not ready"
    assert re.REASON_PREREGISTRATION_INVALID in decision["unresolved_issues"]

    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    second = tmp_path / "second"
    second.mkdir()
    fixture = _release_fixture(second, monkeypatch)
    config = Path(fixture["prereg"]).parent / "config.yaml"
    config.write_text("substituted-config", encoding="utf-8")
    decision, code = _decide(fixture, second)
    assert code == 1
    assert re.REASON_PREREGISTRATION_INVALID in decision["unresolved_issues"]


def test_decide_rejects_swapped_wheel(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    wheel = fixture["out"] / fixture["binding"]["wheel_relative"]
    wheel.write_bytes(b"swapped-wheel-bytes")
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["verdict"] == "Not ready"
    assert decision["gates"]["binding"]["status"] == "fail"
    assert re.REASON_BINDING_MISMATCH in decision["unresolved_issues"]


def test_release_cli_help_forms():
    for command in (
        "build",
        "bind-artifact",
        "verify-binding",
        "freeze-run",
        "offline",
        "live",
        "decide",
    ):
        with pytest.raises(SystemExit) as excinfo:
            re.main([command, "--help"])
        assert excinfo.value.code == 0


def test_invalid_decisions_repeat_identically(tmp_path):
    repo = _init_repo(tmp_path)
    commit = _full_oid(repo)
    policy = tmp_path / "policy.json"
    policy.write_text(json.dumps({"live": "optional"}), encoding="utf-8")
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    results = []
    for index in range(2):
        out = tmp_path / f"decisions-{index}"
        out.mkdir()
        decision, code = re.decide_release(
            repo=repo,
            commit=commit,
            evidence_root=evidence,
            policy_path=policy,
            output=out,
            manifest_path=None,
            expected_run_id=None,
        )
        results.append(
            (
                code,
                decision["verdict"],
                {name: gate["status"] for name, gate in decision["gates"].items()},
                tuple(decision["unresolved_issues"]),
            )
        )
    assert results[0] == results[1]


def test_decide_missing_evidence_reports_holdout_missing(tmp_path):
    repo = _init_repo(tmp_path)
    commit = _full_oid(repo)
    policy = tmp_path / "policy.json"
    policy.write_text(json.dumps({"live": "optional"}), encoding="utf-8")
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    out = tmp_path / "decisions"
    out.mkdir()
    decision, code = re.decide_release(
        repo=repo,
        commit=commit,
        evidence_root=evidence,
        policy_path=policy,
        output=out,
        manifest_path=None,
        expected_run_id=None,
    )
    assert code == 1
    assert re.REASON_HOLDOUT_MISSING in decision["unresolved_issues"]


NODE_A = "tests/workflow/test_orchestrator.py::test_a"
NODE_B = "tests/workflow/test_orchestrator.py::test_b"


def _write_ledger(
    path: Path,
    *,
    outcomes: dict[str, dict],
    collection: list[str] | None = None,
    exitstatus: int = 0,
    collection_errors: list[str] | None = None,
    duplicate_reports: list[str] | None = None,
) -> Path:
    path.write_text(
        json.dumps(
            {
                "schema": "lw-pytest-ledger-v1",
                "exitstatus": exitstatus,
                "collection": collection
                if collection is not None
                else [NODE_A, NODE_B],
                "collection_errors": collection_errors or [],
                "duplicate_reports": duplicate_reports or [],
                "outcomes": outcomes,
            }
        ),
        encoding="utf-8",
    )
    return path


def _phases() -> dict[str, str]:
    return {"setup": "passed", "call": "passed", "teardown": "passed"}


def test_ledger_accepts_phased_pass(tmp_path):
    ledger = _write_ledger(tmp_path / "ledger.json", outcomes={NODE_A: _phases(), NODE_B: _phases()})
    collection = _write_ledger(
        tmp_path / "collection.json", outcomes={}, collection=[NODE_A, NODE_B]
    )
    assert (
        re._ledger_covers_required(
            ledger_path=ledger, required_nodes=[NODE_A], collection_path=collection
        )
        == []
    )


@pytest.mark.parametrize(
    "mutation,expected",
    [
        (lambda o: o[NODE_A].update(call="skipped"), re.REASON_OFFLINE_FAILED),
        (lambda o: o[NODE_A].update(setup="skipped"), re.REASON_OFFLINE_FAILED),
        (lambda o: o[NODE_A].update(teardown="failed"), re.REASON_OFFLINE_FAILED),
        (lambda o: o[NODE_A].update(wasxfail={"call": True}), re.REASON_OFFLINE_FAILED),
        (lambda o: o[NODE_A].pop("teardown"), re.REASON_SCHEDULE_INCOMPLETE),
        (lambda o: o.pop(NODE_A), re.REASON_REQUIRED_NODE_MISSING),
    ],
)
def test_ledger_rejects_partial_or_nonpassing(tmp_path, mutation, expected):
    outcomes = {NODE_A: _phases(), NODE_B: _phases()}
    mutation(outcomes)
    ledger = _write_ledger(tmp_path / "ledger.json", outcomes=outcomes)
    reasons = re._ledger_covers_required(ledger_path=ledger, required_nodes=[NODE_A])
    assert expected in reasons


def test_ledger_rejects_errors_and_collection_drift(tmp_path):
    ledger = _write_ledger(
        tmp_path / "ledger.json",
        outcomes={NODE_A: _phases(), NODE_B: _phases()},
        exitstatus=1,
        collection_errors=[NODE_B],
        duplicate_reports=[f"{NODE_A}:call"],
    )
    reasons = re._ledger_covers_required(ledger_path=ledger, required_nodes=[NODE_A])
    assert re.REASON_OFFLINE_FAILED in reasons
    assert re.REASON_SCHEDULE_INCOMPLETE in reasons

    drifted = _write_ledger(
        tmp_path / "drift.json",
        outcomes={NODE_A: _phases()},
        collection=[NODE_A, NODE_B],
    )
    assert re.REASON_SCHEDULE_INCOMPLETE in re._ledger_covers_required(
        ledger_path=drifted, required_nodes=[NODE_A]
    )

    collection = _write_ledger(
        tmp_path / "collection.json", outcomes={}, collection=[NODE_A]
    )
    assert re.REASON_SCHEDULE_INCOMPLETE in re._ledger_covers_required(
        ledger_path=tmp_path / "ledger.json",
        required_nodes=[NODE_A],
        collection_path=collection,
    )

    flat = tmp_path / "flat.json"
    flat.write_text(json.dumps({"outcomes": {NODE_A: {"outcome": "passed"}}}), encoding="utf-8")
    assert re.REASON_SCHEDULE_INCOMPLETE in re._ledger_covers_required(
        ledger_path=flat, required_nodes=[NODE_A]
    )


def test_pytest_ledger_plugin_records_phases(tmp_path):
    test_file = tmp_path / "test_sample.py"
    test_file.write_text(
        "import pytest\n\n"
        "def test_pass():\n    assert True\n\n"
        "def test_skip():\n    pytest.skip('optional')\n\n"
        "@pytest.mark.xfail(reason='expected')\n"
        "def test_xfail():\n    assert False\n",
        encoding="utf-8",
    )
    ledger = tmp_path / "ledger.json"
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-o",
            "addopts=",
            "-p",
            "no:cacheprovider",
            "-p",
            "tests.release_pytest_ledger",
            "--release-ledger-output",
            str(ledger),
            str(test_file),
        ],
        cwd=Path(__file__).resolve().parents[1],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert ledger.is_file(), completed.stderr
    payload = json.loads(ledger.read_text(encoding="utf-8"))
    assert payload["schema"] == "lw-pytest-ledger-v1"
    assert payload["collection"]
    pass_id = next(item for item in payload["collection"] if item.endswith("test_pass"))
    entry = payload["outcomes"][pass_id]
    assert entry["setup"] == "passed"
    assert entry["call"] == "passed"
    assert entry["teardown"] == "passed"
    skip_id = next(item for item in payload["collection"] if item.endswith("test_skip"))
    assert payload["outcomes"][skip_id]["call"] == "skipped"


def _isolation_observation(**overrides) -> dict:
    observation = {
        "role": "source-pytest",
        "launcher_digest": "sha256:" + "a" * 64,
        "parent_namespace": "net:[1]",
        "child_namespace": "net:[2]",
        "external_interfaces": [],
        "external_routes": [],
        "parent_listener_reachable": False,
        "cache_ownership_compatible": True,
        "private_scratch": True,
        "credentials_present": False,
        "workload_exit": 0,
    }
    observation.update(overrides)
    return observation


def test_isolation_observation_accepts_complete_evidence():
    result = re.validate_isolation_observation(
        _isolation_observation(),
        expected_role="source-pytest",
        expected_launcher_digest="sha256:" + "a" * 64,
    )
    assert result == {"ok": True, "errors": []}


@pytest.mark.parametrize(
    "overrides,expected",
    [
        ({"role": "other"}, re.NAMESPACE_REASON_ROLE),
        ({"launcher_digest": None}, re.NAMESPACE_REASON_LAUNCHER),
        ({"child_namespace": "net:[1]"}, re.NAMESPACE_REASON_UNCHANGED),
        ({"external_interfaces": ["eth0"]}, re.NAMESPACE_REASON_INTERFACE),
        ({"external_routes": ["0.0.0.0/0"]}, re.NAMESPACE_REASON_ROUTE),
        ({"parent_listener_reachable": True}, re.NAMESPACE_REASON_LISTENER),
        ({"parent_listener_reachable": None}, re.NAMESPACE_REASON_LISTENER),
        ({"cache_ownership_compatible": False}, re.NAMESPACE_REASON_OWNERSHIP),
        ({"private_scratch": False}, re.NAMESPACE_REASON_SCRATCH),
        ({"credentials_present": True}, re.NAMESPACE_REASON_CREDENTIALS),
        ({"workload_exit": 1}, re.NAMESPACE_REASON_WORKLOAD),
    ],
)
def test_isolation_observation_rejects_incomplete_evidence(overrides, expected):
    result = re.validate_isolation_observation(
        _isolation_observation(**overrides), expected_role="source-pytest"
    )
    assert result["ok"] is False
    assert expected in result["errors"]


def test_isolation_observation_rejects_wrong_pinned_launcher():
    result = re.validate_isolation_observation(
        _isolation_observation(),
        expected_role="source-pytest",
        expected_launcher_digest="sha256:" + "b" * 64,
    )
    assert re.NAMESPACE_REASON_LAUNCHER in result["errors"]


def test_namespace_probe_alone_is_not_isolation_proof(tmp_path):
    launcher = tmp_path / "launcher"
    launcher.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
    launcher.chmod(0o755)
    result = re.verify_network_namespace([str(launcher), "--", "true"])
    assert result["ok"] is False
    assert result["probe_exit"] == 0
    assert result["detail"] == "probe_cannot_prove_workload_isolation"


def _release_build_inputs(path: Path, *, payload_hex: str, wheelhouse: Path) -> Path:
    wheelhouse.mkdir(parents=True, exist_ok=True)
    constraints = path.parent / "constraints.txt"
    constraints.write_text("uv_build==0.13.6\n", encoding="utf-8")
    filename = "lean_weave-0.1.0-py3-none-any.whl"
    wheel = wheelhouse / filename
    wheel.write_bytes(bytes.fromhex(payload_hex))
    python = shutil.which("python3") or "python3"
    git = shutil.which("git") or "git"
    uv = shutil.which("uv") or "uv"
    data = {
        "mode": "real",
        "python": python,
        "git": git,
        "uv": uv,
        "tool_sha256": {
            "python": re.sha256_file(Path(python)),
            "git": re.sha256_file(Path(git)),
            "uv": re.sha256_file(Path(uv)),
        },
        "build_constraints": str(constraints),
        "build_constraints_sha256": re.sha256_file(constraints),
        "wheelhouse": str(wheelhouse),
        "wheelhouse_sha256": {filename: re.sha256_file(wheel)},
        "wheel_filename": filename,
        "build_requirement": "uv_build==0.13.6",
        "build_requirement_wheel": filename,
        "environment": {"timezone": "UTC", "source_date_epoch": "commit_author_time"},
    }
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return path


def _bind_fixture(tmp_path, monkeypatch):
    repo = _init_repo(tmp_path)
    commit = _full_oid(repo)
    payload = b"release-wheel"
    inputs = _release_build_inputs(
        tmp_path / "inputs.json",
        payload_hex=payload.hex(),
        wheelhouse=tmp_path / "wheelhouse",
    )

    def stub_build(*, worktree, out_dir, inputs, source_date_epoch):
        wheel = out_dir / inputs["wheel_filename"]
        wheel.write_bytes(payload)
        return 0, wheel, None

    monkeypatch.setattr(re, "_run_real_uv_build", stub_build)
    out = tmp_path / "evidence"
    out.mkdir()
    assert (
        re.main(
            [
                "build",
                "--repo",
                str(repo),
                "--commit",
                commit,
                "--output",
                str(out),
                "--build-inputs",
                str(inputs),
            ]
        )
        == 0
    )
    proof = next(out.glob("build-*/build-proof.json"))
    return repo, commit, inputs, out, proof


def test_bind_artifact_producer_and_verify(tmp_path, monkeypatch):
    repo, commit, inputs, out, proof = _bind_fixture(tmp_path, monkeypatch)
    code = re.main(
        [
            "bind-artifact",
            "--repo",
            str(repo),
            "--commit",
            commit,
            "--evidence-root",
            str(out),
            "--build-proof",
            str(proof),
            "--build-inputs",
            str(inputs),
        ]
    )
    assert code == 0
    manifest = out / "artifact-binding.json"
    binding = json.loads(manifest.read_text(encoding="utf-8"))
    assert binding["build_proof_raw_digest"] == re.sha256_file(proof)
    assert binding["build_proof_relative"] == proof.relative_to(out).as_posix()
    assert (
        re.main(
            [
                "verify-binding",
                "--manifest",
                str(manifest),
                "--repo",
                str(repo),
                "--build-inputs",
                str(inputs),
            ]
        )
        == 0
    )
    # Duplicate producer never overwrites.
    assert (
        re.main(
            [
                "bind-artifact",
                "--repo",
                str(repo),
                "--commit",
                commit,
                "--evidence-root",
                str(out),
                "--build-proof",
                str(proof),
                "--build-inputs",
                str(inputs),
            ]
        )
        == 1
    )


def test_verify_binding_rejects_forged_build_input_identity(tmp_path, monkeypatch):
    repo, commit, inputs, out, proof = _bind_fixture(tmp_path, monkeypatch)
    binding = re.bind_artifact(
        repo=repo,
        commit=commit,
        evidence_root=out,
        proof_path=proof,
        build_inputs_path=inputs,
    )
    binding["build_inputs_identity"]["build_constraints_sha256"] = "sha256:" + "0" * 64
    binding["build_inputs_identity"]["wheelhouse_sha256"] = {
        "evil.whl": "sha256:" + "9" * 64
    }
    binding["build_inputs_identity"]["environment"] = {
        "timezone": "Mars/Olympus",
        "source_date_epoch": "now",
    }
    binding["artifact_id"] = re.canonical_digest(
        re._binding_payload_without_id(binding)
    )
    manifest = out / "artifact-binding.json"
    manifest.write_text(json.dumps(binding), encoding="utf-8")
    result = re.verify_artifact_binding(
        manifest_path=manifest,
        repo=repo,
        build_inputs_path=inputs,
        require_release_provenance=True,
    )
    assert result["ok"] is False
    assert re.REASON_BINDING_MISMATCH in result["errors"]


def test_decide_rejects_swapped_signed_freeze(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    run_dir = Path(fixture["run"]).parent
    freeze = json.loads((run_dir / "freeze.json").read_text(encoding="utf-8"))
    freeze["config_digest"] = "sha256:" + "f" * 64
    (run_dir / "freeze.json").write_text(
        json.dumps(freeze, sort_keys=True, separators=(",", ":")) + "\n",
        encoding="utf-8",
    )
    _sign(
        OPENSSL,
        tmp_path / "custodian.pem",
        run_dir / "freeze.json",
        fixture["freeze_sig"],
    )
    decision, code = _decide(fixture, tmp_path)
    assert code == 1
    assert decision["verdict"] == "Not ready"
    assert "freeze_payload_mismatch" in decision["unresolved_issues"]


def test_freeze_rejects_partial_preregistration(tmp_path, monkeypatch):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    fixture = _release_fixture(tmp_path, monkeypatch)
    prereg = json.loads(Path(fixture["prereg"]).read_text(encoding="utf-8"))
    prereg["stages"][0]["outputs"] = ["source_report"]
    Path(fixture["prereg"]).write_text(json.dumps(prereg), encoding="utf-8")
    with pytest.raises(ValueError, match=re.REASON_PREREGISTRATION_INVALID):
        re.freeze_run(
            manifest_path=fixture["manifest"],
            preregistration_path=fixture["prereg"],
            output=tmp_path / "partial-runs",
            repo=fixture["repo"],
            policy_path=fixture["policy"],
            build_inputs_path=fixture["inputs"],
            pin_output=tmp_path / "partial-pin.json",
        )


def test_bind_artifact_rejects_swapped_wheel_and_wrong_commit(tmp_path, monkeypatch):
    repo, commit, inputs, out, proof = _bind_fixture(tmp_path, monkeypatch)
    builds = json.loads(proof.read_text(encoding="utf-8"))["builds"]
    first = proof.parent / builds[0]["preserved_relative"]
    original = first.read_bytes()
    first.write_bytes(b"swapped-wheel")
    with pytest.raises(ValueError, match=re.REASON_BINDING_MISMATCH):
        re.bind_artifact(
            repo=repo,
            commit=commit,
            evidence_root=out,
            proof_path=proof,
            build_inputs_path=inputs,
        )
    first.write_bytes(original)

    tree = _git(repo, "rev-parse", f"{commit}^{{tree}}")
    other = _git(repo, "commit-tree", tree, "-m", "other")
    _git(repo, "update-ref", "refs/heads/other", other)
    with pytest.raises(ValueError):
        re.bind_artifact(
            repo=repo,
            commit=other,
            evidence_root=out,
            proof_path=proof,
            build_inputs_path=inputs,
        )


def test_bind_artifact_rejects_missing_preserved_build(tmp_path, monkeypatch):
    repo, commit, inputs, out, proof = _bind_fixture(tmp_path, monkeypatch)
    payload = json.loads(proof.read_text(encoding="utf-8"))
    (proof.parent / payload["builds"][1]["preserved_relative"]).unlink()
    with pytest.raises(ValueError, match=re.REASON_BINDING_INCOMPLETE):
        re.bind_artifact(
            repo=repo,
            commit=commit,
            evidence_root=out,
            proof_path=proof,
            build_inputs_path=inputs,
        )


def test_verify_binding_detects_tampered_proof_and_inputs(tmp_path, monkeypatch):
    repo, commit, inputs, out, proof = _bind_fixture(tmp_path, monkeypatch)
    binding = re.bind_artifact(
        repo=repo,
        commit=commit,
        evidence_root=out,
        proof_path=proof,
        build_inputs_path=inputs,
    )
    manifest = out / "artifact-binding.json"
    re.write_exclusive_json(manifest, binding)
    assert re.verify_artifact_binding(
        manifest_path=manifest, repo=repo, build_inputs_path=inputs
    )["ok"] is True

    proof.write_text(proof.read_text(encoding="utf-8") + " ", encoding="utf-8")
    bad = re.verify_artifact_binding(
        manifest_path=manifest, repo=repo, build_inputs_path=inputs
    )
    assert bad["ok"] is False
    assert re.REASON_BINDING_MISMATCH in bad["errors"]

    # A changed build-inputs document no longer matches the embedded pin.
    data = json.loads(inputs.read_text(encoding="utf-8"))
    data["build_requirement"] = "uv_build==0.13.7"
    inputs.write_text(json.dumps(data), encoding="utf-8")
    bad_inputs = re.verify_artifact_binding(
        manifest_path=manifest, repo=repo, build_inputs_path=inputs
    )
    assert bad_inputs["ok"] is False
