"""Bounded result and path-metadata tests for the integration service."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lean_weave.errors import GitOperationError, WorktreeError
from lean_weave.integration import (
    DiffRequest,
    FeatureService,
    ResultRequest,
    ServiceError,
    WorkspaceScope,
)
from lean_weave.integration.contracts import compact_json_bytes
from lean_weave.metrics.jsonl import JsonlMetricsCollector
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.schemas import (
    FeaturePlan,
    FeatureState,
    ImplementationTask,
    SCHEMA_VERSION,
    Stage,
    TokenCounters,
    VerificationResult,
    VerificationStatus,
)
from lean_weave.workflow.session import FeatureSession
from lean_weave.workflow.state import ControlRecord, JsonCheckpointStore
from lean_weave.worktree.git import GitStatusEntry, GitStatusResult
from lean_weave.worktree.manager import WorktreeManager

from .support import final_response, git, make_config, make_parser, make_repo, plan_response

PERMS = frozenset({"read", "start_auto", "start_review"})


def _service(repo: Path, config: Path | None = None, provider=None) -> FeatureService:
    return FeatureService(
        WorkspaceScope(repo, PERMS, config), llm_provider=provider
    )


def _config(tmp_path: Path) -> Path:
    return make_config(tmp_path, make_parser(tmp_path))


def _manager_feature(repo: Path):
    manager = WorktreeManager(repo)
    provisioned = manager.create()
    return manager, provisioned, Path(provisioned.record.worktree_root)


def _seed_checkpoint(
    root: Path,
    feature_id: str,
    *,
    stage: Stage = Stage.DONE,
    counters=None,
    verification=None,
    tasks: list[ImplementationTask] | None = None,
):
    plan = FeaturePlan(
        version=SCHEMA_VERSION,
        goal="fixture",
        settings={"testing": True},
        tasks=tasks or [],
    )
    state = FeatureState(
        feature_id=feature_id,
        stage=stage,
        request="request text must not leak",
        plan=plan,
        metrics=counters or TokenCounters(),
        verification=verification,
    )
    store = JsonCheckpointStore(root)
    store.create_checkpoint(state, ControlRecord(feature_id=feature_id, workspace=store.identity))


def test_diff_reports_staged_unstaged_and_untracked_path_metadata(tmp_path: Path):
    repo = make_repo(tmp_path)
    _manager, provisioned, root = _manager_feature(repo)
    (root / "src" / "a.py").write_text("value = 2\n", encoding="utf-8")
    git(root, "add", "src/a.py")
    (root / "src" / "b.py").write_text("banner = 'changed'\n", encoding="utf-8")
    (root / "new.txt").write_text("new\n", encoding="utf-8")

    diff = _service(repo).diff({"feature_id": provisioned.feature_id})
    assert diff.availability == "changes"
    entries = {entry.path: (entry.index, entry.worktree) for entry in diff.entries}
    assert entries["src/a.py"] == ("M", " ")
    assert entries["src/b.py"] == (" ", "M")
    assert entries["new.txt"] == ("?", "?")
    assert diff.truncated is False
    payload = json.dumps(diff.model_dump(mode="json"))
    assert str(root) not in payload
    assert "diff --git" not in payload
    assert "value = 2" not in payload


def test_diff_clean_and_archived_states_are_distinct(tmp_path: Path):
    repo = make_repo(tmp_path)
    _manager, provisioned, _root = _manager_feature(repo)
    clean = _service(repo).diff({"feature_id": provisioned.feature_id})
    assert clean.availability == "clean"
    assert clean.entries == []

    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    session = FeatureSession(source_cwd=repo, llm_provider=provider)
    view = session.start("edit a", mode="auto", config_path=config)
    session.cleanup_worktree(view.feature_id, confirm=True)
    archived = _service(repo).diff({"feature_id": view.feature_id})
    assert archived.availability == "archived"
    assert archived.entries == []


def test_diff_filters_policy_paths_without_leaking_counts(tmp_path: Path):
    repo = make_repo(tmp_path)
    _manager, provisioned, root = _manager_feature(repo)
    state = root / ".lean-weave" / "workflow" / "x.json"
    state.parent.mkdir(parents=True)
    state.write_text("{}\n", encoding="utf-8")
    (root / ".env").write_text("DEEPSEEK_API_KEY=abc\n", encoding="utf-8")
    (root / "operator.yaml").write_text("version: 1\n", encoding="utf-8")
    (root / "notes").mkdir()
    (root / "notes" / "api_key=AAAAAAAAAAAAAAAAAAAA.txt").write_text(
        "x\n", encoding="utf-8"
    )
    (root / "visible.txt").write_text("ok\n", encoding="utf-8")

    config = tmp_path / "operator.yaml"
    config.write_text("version: 1\n", encoding="utf-8")
    diff = _service(repo, config).diff({"feature_id": provisioned.feature_id})
    assert [entry.path for entry in diff.entries] == ["visible.txt"]
    assert diff.availability == "changes"
    assert diff.truncated is False


def test_diff_withholds_absolute_control_and_symlink_paths(tmp_path: Path, monkeypatch):
    repo = make_repo(tmp_path)
    _manager, provisioned, _root = _manager_feature(repo)

    def fake_status(*_args, **_kwargs):
        return GitStatusResult(
            entries=(
                GitStatusEntry(path="/etc/passwd", xy=" M"),
                GitStatusEntry(path="../escape", xy=" M"),
                GitStatusEntry(path="bad\x01name", xy=" M"),
                GitStatusEntry(path="src/a.py", xy=" M"),
            )
        )

    monkeypatch.setattr("lean_weave.integration.service.read_status", fake_status)
    diff = _service(repo).diff({"feature_id": provisioned.feature_id})
    assert [entry.path for entry in diff.entries] == ["src/a.py"]
    assert diff.availability == "changes"


def test_diff_requires_canonical_unicode_safe_path_spelling(tmp_path: Path, monkeypatch):
    repo = make_repo(tmp_path)
    _manager, provisioned, _root = _manager_feature(repo)

    def fake_status(*_args, **_kwargs):
        return GitStatusResult(
            entries=(
                GitStatusEntry(path="src/\u00e9.py", xy=" M"),
                GitStatusEntry(path="dir/", xy="??"),
                GitStatusEntry(path="src/a.py", xy=" M"),
                GitStatusEntry(path="bad\x85name", xy=" M"),
                GitStatusEntry(path="src/\u202eexe.py", xy=" M"),
                GitStatusEntry(path="./src/a.py", xy=" M"),
                GitStatusEntry(path="src\\a.py", xy=" M"),
            )
        )

    monkeypatch.setattr("lean_weave.integration.service.read_status", fake_status)
    diff = _service(repo).diff({"feature_id": provisioned.feature_id})
    assert [entry.path for entry in diff.entries] == [
        "dir",
        "src/a.py",
        "src/\u00e9.py",
    ]
    assert diff.availability == "changes"
    assert diff.truncated is False


def test_diff_fails_closed_on_git_capture_and_identity_errors(
    tmp_path: Path, monkeypatch
):
    repo = make_repo(tmp_path)
    _manager, provisioned, _root = _manager_feature(repo)

    def fail_status(*_args, **_kwargs):
        raise GitOperationError("status_failed")

    monkeypatch.setattr("lean_weave.integration.service.read_status", fail_status)
    unavailable = _service(repo).diff({"feature_id": provisioned.feature_id})
    assert unavailable.availability == "unavailable"
    assert unavailable.truncated is False

    monkeypatch.setattr(
        "lean_weave.integration.service.read_status",
        lambda *_args, **_kwargs: GitStatusResult(entries=()),
    )
    original = WorktreeManager.revalidate_scoped

    def drift(self, feature_id):
        raise WorktreeError("worktree_root_mismatch")

    monkeypatch.setattr(WorktreeManager, "revalidate_scoped", drift)
    drifted = _service(repo).diff({"feature_id": provisioned.feature_id})
    assert drifted.availability == "unavailable"
    monkeypatch.setattr(WorktreeManager, "revalidate_scoped", original)


def test_diff_honours_limit_and_serialized_byte_bound(tmp_path: Path):
    repo = make_repo(tmp_path)
    _manager, provisioned, root = _manager_feature(repo)
    for index in range(32):
        directory = root
        for _ in range(4):
            directory = directory / (f"{index:02d}" + "📁" * 48)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "file.txt").write_text("x\n", encoding="utf-8")

    diff = _service(repo).diff({"feature_id": provisioned.feature_id, "limit": 32})
    assert diff.availability == "changes"
    assert len(diff.entries) < 32
    assert diff.truncated is True
    assert len(compact_json_bytes(diff)) <= 65_536
    assert all(len(entry.path.encode("utf-8")) <= 1_024 for entry in diff.entries)


def test_result_projects_only_bounded_checkpoint_evidence(tmp_path: Path):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    view = _service(repo, config, provider).start(
        {"description": "edit a", "mode": "auto", "idempotency_key": "k" * 16}
    ).feature
    result = _service(repo).result({"feature_id": view.feature_id})
    assert result.feature.status == "success"
    assert result.usage is not None
    assert result.usage_source == "checkpoint_observed"
    assert result.usage.total == (
        result.usage.prompt_tokens + result.usage.completion_tokens
    )
    assert result.usage.llm_calls > 0
    assert result.verification is not None
    assert result.verification.status == "pass"
    assert result.verification.blockers == 0
    assert [task.id for task in result.tasks] == ["1"]
    payload = json.dumps(result.model_dump(mode="json"))
    assert "request text" not in payload
    assert "change a" not in payload
    assert "edit one file" not in payload


def test_result_legacy_default_counters_are_unavailable_and_do_not_read_journal(
    tmp_path: Path, monkeypatch
):
    repo = make_repo(tmp_path)
    _manager, provisioned, root = _manager_feature(repo)
    _seed_checkpoint(
        root,
        provisioned.feature_id,
        tasks=[ImplementationTask(id="1", title="edit")],
    )

    def fail_journal(*_args, **_kwargs):
        raise AssertionError("result must not consult the usage journal")

    monkeypatch.setattr(JsonlMetricsCollector, "reporting_snapshot", fail_journal)
    result = _service(repo).result({"feature_id": provisioned.feature_id})
    assert result.usage is None
    assert result.usage_source == "unavailable"
    assert result.feature.status == "success"


def test_result_terminal_counters_and_task_limit_are_bounded(tmp_path: Path):
    from lean_weave.schemas import TokenCounters

    repo = make_repo(tmp_path)
    _manager, provisioned, root = _manager_feature(repo)
    tasks = [
        ImplementationTask(id=f"t{index}", title="x" * 200)
        for index in range(40)
    ]
    _seed_checkpoint(
        root,
        provisioned.feature_id,
        counters=TokenCounters(
            prompt_tokens=10, completion_tokens=5, reasoning_tokens=2, llm_calls=1
        ),
        verification=VerificationResult(
            status=VerificationStatus.WARN,
            blocking=False,
            blockers=[{"kind": "x"}, {"kind": "y"}],
        ),
        tasks=tasks,
    )
    result = _service(repo).result(
        {"feature_id": provisioned.feature_id, "limit": 5}
    )
    assert result.usage is not None
    assert result.usage.total == 15
    assert result.usage.reasoning_tokens == 2
    assert result.verification is not None
    assert result.verification.status == "warn"
    assert result.verification.blockers == 2
    assert len(result.tasks) == 5
    assert result.truncated is True
    assert all(len(task.id) <= 128 for task in result.tasks)


def test_result_uses_checkpoint_counters_even_when_journal_is_ahead(
    tmp_path: Path,
):
    from lean_weave.metrics.jsonl import JsonlMetricsCollector
    from lean_weave.metrics.models import ReportedUsage, UsageCounters

    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    view = _service(repo, config, provider).start(
        {"description": "edit a", "mode": "auto", "idempotency_key": "k" * 16}
    ).feature
    record = FeatureSession(source_cwd=repo)._manager.lookup(view.feature_id)
    worktree = Path(record.worktree_root)
    journal = JsonlMetricsCollector((worktree / record.state_dir).resolve())
    reservation = journal.reserve_attempt(
        feature_id=view.feature_id,
        stage="implement",
        model_requested="deepseek-flash",
        request_id="seeded-request",
        attempt_id="seeded-attempt",
        attempt_ordinal=99,
        estimated_input_tokens=900,
        output_cap=256,
        budget_tokens=100_000,
    )
    journal.finalize_attempt(
        reservation,
        status="success",
        usage=ReportedUsage(
            raw={"prompt_tokens": 900, "completion_tokens": 100, "total_tokens": 1000},
            counters=UsageCounters(
                input_tokens=900,
                output_tokens=100,
                total_tokens=1000,
                reasoning_tokens=0,
            ),
        ),
    )

    result = _service(repo).result({"feature_id": view.feature_id})
    assert result.usage is not None
    assert result.usage.total < 1000
    assert result.usage_source == "checkpoint_observed"
    snapshot = journal.reporting_snapshot(view.feature_id)
    assert sum(
        (attempt.counters.input_tokens or 0) for attempt in snapshot.attempts
    ) > result.usage.prompt_tokens


def test_new_admission_rejects_configured_secret_description_but_replay_is_safe(
    tmp_path: Path, monkeypatch,
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    first = _service(repo, config, provider).start(
        {"description": "edit a", "mode": "auto", "idempotency_key": "k" * 16}
    )
    monkeypatch.setenv("DEEPSEEK_API_KEY", "edit a")

    replay = _service(repo, None, MockLLMProvider([])).start(
        {"description": "edit a", "mode": "auto", "idempotency_key": "k" * 16}
    )
    assert replay.disposition == "duplicate"
    assert replay.feature.feature_id == first.feature.feature_id
    assert len(provider.requests) == 2

    with pytest.raises(ServiceError) as refused:
        _service(repo, config).start(
            {"description": "edit a", "mode": "auto", "idempotency_key": "z" * 16}
        )
    assert refused.value.code == "invalid_request"


def test_result_omits_task_ids_matching_configured_secret_values(
    tmp_path: Path, monkeypatch,
):
    repo = make_repo(tmp_path)
    _manager, provisioned, root = _manager_feature(repo)
    canary = "task-canary-123456"
    _seed_checkpoint(
        root,
        provisioned.feature_id,
        tasks=[ImplementationTask(id=canary, title="edit")],
    )
    monkeypatch.setenv("CUSTOM_SECRET", canary)
    service = FeatureService(
        WorkspaceScope(repo, PERMS),
        secret_env_names=("CUSTOM_SECRET",),
    )
    result = service.result({"feature_id": provisioned.feature_id})
    assert result.tasks == []
    assert result.truncated is True
    assert canary not in json.dumps(result.model_dump(mode="json"))


def test_review_fields_matching_host_selected_secret_refuse_presentation(
    tmp_path: Path, monkeypatch,
):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    canary = "review-canary-value-123"
    monkeypatch.setenv("CUSTOM_REVIEW_SECRET", canary)
    provider = MockLLMProvider([plan_response(description=canary)])
    service = FeatureService(
        WorkspaceScope(
            repo,
            frozenset({"read", "start_review", "approve", "resume"}),
            config,
        ),
        llm_provider=provider,
        secret_env_names=("CUSTOM_REVIEW_SECRET",),
    )
    feature = service.start(
        {"description": "edit a", "mode": "review", "idempotency_key": "k" * 16}
    ).feature
    record = FeatureSession(source_cwd=repo)._manager.lookup(feature.feature_id)
    envelope = JsonCheckpointStore(
        Path(record.worktree_root), state_dir=record.state_dir
    ).load_checkpoint(feature.feature_id)
    token = envelope.control.review_gate.token
    with pytest.raises(ServiceError) as hidden:
        service.review_challenge({"feature_id": feature.feature_id})
    assert hidden.value.code == "review_unavailable"
    with pytest.raises(ServiceError) as refused:
        service.decide_review(
            {
                "feature_id": feature.feature_id,
                "decision": "approve",
                "plan_digest": envelope.control.review_gate.plan_digest,
                "token": token,
            }
        )
    assert refused.value.code == "review_unavailable"


def test_queries_never_construct_providers_or_write_state(tmp_path: Path, monkeypatch):
    repo = make_repo(tmp_path)
    config = _config(tmp_path)
    provider = MockLLMProvider([plan_response(), final_response()])
    view = _service(repo, config, provider).start(
        {"description": "edit a", "mode": "auto", "idempotency_key": "k" * 16}
    ).feature
    service = _service(repo)

    monkeypatch.setattr(
        "lean_weave.app.create_llm_provider",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("provider")),
    )
    monkeypatch.setattr(
        JsonCheckpointStore,
        "save_checkpoint",
        lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("write")),
    )
    assert service.result({"feature_id": view.feature_id}).feature.status == "success"
    assert service.status({"feature_id": view.feature_id}).status == "success"
    assert service.diff({"feature_id": view.feature_id}).availability in {
        "clean",
        "changes",
        "filtered",
    }
