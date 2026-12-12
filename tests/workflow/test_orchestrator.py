import json

import pytest

import lean_weave.workflow.tools as tools_module
import lean_weave.workflow.lifecycle as lifecycle
from lean_weave.config.models import AppConfig, ToolsConfig, WorkflowConfig
from lean_weave.errors import (
    BudgetExceededError,
    ConfigError,
    DependencyUnavailable,
    InvalidTransition,
    PlanValidationError,
    ProviderError,
    ReviewRefusal,
    StateError,
)
from lean_weave.executor.approval import approve_tools
from lean_weave.executor.models import file_revision
from lean_weave.providers.mock import MockLLMProvider
from lean_weave.schemas import (
    SCHEMA_VERSION,
    FeaturePlan,
    FeatureState,
    ImplementationTask,
    Stage,
    TaskStatus,
    TokenUsage,
    VerificationResult,
    VerificationStatus,
)
from lean_weave.schemas.models import TRANSITIONS
from lean_weave.verify.runner import ApprovedChecksRunner
from lean_weave.workflow.orchestrator import MinimalWorkflowOrchestrator
from lean_weave.workflow.planning import PlanPolicy, SingleTaskSpec
from lean_weave.workflow.results import WorkflowStatus
from lean_weave.workflow.stages import pending_dependency_failure, ready_task, transition
from lean_weave.workflow.state import (
    ControlRecord,
    EffectKind,
    JsonCheckpointStore,
    PendingEffect,
)
from lean_weave.workflow.tools import WorkflowTools


class FakeContext:
    def __init__(self):
        self.stages = []

    def build(self, stage, feature_state):
        self.stages.append(stage)
        return {
            "stage": stage,
            "messages": [
                {"role": "system", "content": f"system-{stage}"},
                {"role": "user", "content": f"user-{stage}"},
            ],
            "system_prompt": f"system-{stage}",
            "user_prompt": f"user-{stage}",
            "estimated_tokens": 10,
        }


class ScriptedRunner:
    def __init__(self, results):
        self.results = list(results)
        self.preflight_calls = 0
        self.run_calls = 0

    def preflight(self):
        self.preflight_calls += 1
        return None

    def run(self, feature_state):
        self.run_calls += 1
        return self.results.pop(0)


def _approval(tmp_path):
    root = tmp_path / "ws"
    (root / "src").mkdir(parents=True)
    (root / "src/a.py").write_text("value = 1\n", encoding="utf-8")
    config = AppConfig(tools=ToolsConfig(write_allow=["src/a.py"]))
    return approve_tools(root, config, allow_writes=True, allow_checks=True)


def _policy(paths=("src/a.py",), checks=("parse",)):
    return PlanPolicy(
        approved_paths=frozenset(paths),
        approved_check_ids=frozenset(checks),
    )


def _usage(total=10):
    return TokenUsage(prompt_tokens=4, completion_tokens=6, total_tokens=total)


def _final(content="done"):
    return {
        "message": {"role": "assistant", "content": content},
        "usage": _usage(),
        "usage_reported": True,
    }


def _plan_response(tasks=None):
    return {
        "message": {"role": "assistant", "content": None},
        "structured": {
            "version": SCHEMA_VERSION,
            "goal": "edit one file",
            "settings": {"testing": True, "logging": "verbose", "docs": True},
            "reconciliation": [],
            "tasks": tasks
            or [
                {
                    "id": "1",
                    "title": "edit",
                    "description": "change a",
                    "files": ["src/a.py"],
                    "depends_on": [],
                }
            ],
            "commit_checkpoints": [],
        },
        "usage": _usage(),
        "usage_reported": True,
    }


def _orchestrator(tmp_path, provider, runner, *, config=None, context=None):
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    tools = WorkflowTools(approval, task_files=[], checks_ready=True)
    return MinimalWorkflowOrchestrator(
        config=config or WorkflowConfig(max_retries=2),
        llm_provider=provider,
        context_provider=context or FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=tools,
        plan_policy=_policy(),
    ), store, approval


def _fresh_orchestrator(tmp_path, provider, runner, approval):
    store = JsonCheckpointStore(tmp_path)
    return (
        MinimalWorkflowOrchestrator(
            config=WorkflowConfig(max_retries=2),
            llm_provider=provider,
            context_provider=FakeContext(),
            state_store=store,
            verification_runner=runner,
            tools=WorkflowTools(approval, task_files=[], checks_ready=True),
            plan_policy=_policy(),
        ),
        store,
    )


def _seed(store, approval, state, control=None):
    store.create_checkpoint(
        state,
        control or ControlRecord(feature_id=state.feature_id, workspace=store.identity),
    )


def test_transition_table_is_enforced():
    for (previous, event), target in TRANSITIONS.items():
        state = FeatureState(feature_id="f", stage=previous)
        assert transition(state, event) is target
        assert state.stage is target
    with pytest.raises(InvalidTransition):
        transition(FeatureState(feature_id="f", stage=Stage.PLAN), "pass")
    with pytest.raises(InvalidTransition):
        transition(FeatureState(feature_id="f", stage=Stage.DONE), "planned")


def test_ready_task_and_failed_dependencies():
    plan = FeaturePlan(
        goal="g",
        tasks=[
            ImplementationTask(id="a", title="a", depends_on=[]),
            ImplementationTask(
                id="b", title="b", depends_on=["a"], status=TaskStatus.FAILED
            ),
            ImplementationTask(id="c", title="c", depends_on=["b"]),
        ],
    )
    assert ready_task(plan, None).id == "a"
    assert pending_dependency_failure(plan) is True
    plan.tasks[0].status = TaskStatus.DONE
    assert ready_task(plan, None) is None
    assert pending_dependency_failure(plan) is True


def test_detailed_run_success_uses_stage_scoped_messages(tmp_path):
    provider = MockLLMProvider([_plan_response(), _final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    state = orchestrator.run_feature("f", "edit a")
    assert state.stage is Stage.DONE
    assert state.verification.status is VerificationStatus.PASS
    assert len(provider.requests) == 2
    assert provider.requests[0]["stage"] == "plan"
    assert provider.requests[1]["stage"] == "implement"
    assert "user-plan" not in str(provider.requests[1]["messages"])
    assert "user-implement" in str(provider.requests[1]["messages"])
    result = orchestrator.result("f")
    assert result.status is WorkflowStatus.SUCCESS
    assert result.reason == "verification_passed"
    assert result.tasks[0].status is TaskStatus.DONE
    with pytest.raises(Exception):
        store.load_checkpoint("missing")


def test_simple_path_bypasses_planning_and_invalid_input_fails_before_state(tmp_path):
    provider = MockLLMProvider([_final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    spec = SingleTaskSpec(id="1", title="edit", file="src/a.py", check_ids=["parse"])
    state = orchestrator.run_simple("simple", "edit a", spec)
    assert state.stage is Stage.DONE
    assert len(provider.requests) == 1
    assert provider.requests[0]["stage"] == "implement"
    assert store.load_checkpoint("simple").control.plan_spend.calls == 0

    bad = spec.model_copy(update={"file": "outside.py"})
    with pytest.raises(PlanValidationError):
        orchestrator.run_simple("bad", "edit a", bad)
    assert not store.exists("bad")
    assert len(provider.requests) == 1


def test_run_feature_refuses_sensitive_request_before_checkpoint(tmp_path):
    provider = MockLLMProvider([])
    runner = ScriptedRunner([])
    orchestrator, store, _approval = _orchestrator(tmp_path, provider, runner)
    canary = "sk-" + "A" * 24
    with pytest.raises(ConfigError, match="sensitive_request"):
        orchestrator.run_feature("secret-request", f"fix the bug {canary}")
    assert provider.requests == []
    assert not store.exists("secret-request")


def test_run_simple_refuses_sensitive_plan_before_checkpoint(tmp_path):
    provider = MockLLMProvider([_final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    orchestrator, store, _approval = _orchestrator(tmp_path, provider, runner)
    canary = "sk-" + "B" * 24
    spec = SingleTaskSpec(
        id="1",
        title="edit",
        file="src/a.py",
        check_ids=["parse"],
        goal=canary,
    )
    with pytest.raises(PlanValidationError, match="sensitive_plan"):
        orchestrator.run_simple("secret-plan", "edit a", spec)
    assert provider.requests == []
    assert not store.exists("secret-plan")


def test_plan_stage_refusal_keeps_spend_and_publishes_no_gate(tmp_path):
    canary = "sk-" + "C" * 24
    response = _plan_response()
    response["structured"]["goal"] = canary
    provider = MockLLMProvider([response])
    runner = ScriptedRunner([])
    orchestrator, store, _approval = _orchestrator(tmp_path, provider, runner)
    state = orchestrator.run_feature("secret-generated-plan", "edit a")
    assert state.stage is Stage.FAILED
    assert state.plan is None
    envelope = store.load_checkpoint("secret-generated-plan")
    assert envelope.control.review_gate is None
    assert envelope.state.metrics.llm_calls == 1
    assert orchestrator.result("secret-generated-plan").reason == "invalid_plan"
    assert len(provider.requests) == 1
    checkpoint = tmp_path / ".lean-weave" / "workflow" / "secret-generated-plan.json"
    assert canary not in checkpoint.read_text(encoding="utf-8")


def test_resume_refuses_contaminated_checkpoint_without_writing(tmp_path):
    canary = "sk-" + "D" * 24
    plan = FeaturePlan(
        goal="edit a",
        tasks=[ImplementationTask(id="1", title="edit", files=["src/a.py"])],
    )
    provider = MockLLMProvider([])
    runner = ScriptedRunner([])
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    for feature_id, request, state_plan in (
        ("contaminated-request", canary, plan),
        ("contaminated-plan", "edit a", plan.model_copy(update={"goal": canary})),
    ):
        _seed(
            store,
            approval,
            FeatureState(
                feature_id=feature_id,
                stage=Stage.IMPLEMENT,
                request=request,
                plan=state_plan,
            ),
        )
        checkpoint = tmp_path / ".lean-weave" / "workflow" / f"{feature_id}.json"
        before = checkpoint.read_bytes()
        with pytest.raises(ConfigError, match="sensitive_checkpoint"):
            orchestrator.resume(feature_id)
        assert provider.requests == []
        assert runner.run_calls == 0
        assert checkpoint.read_bytes() == before


def test_terminal_checkpoint_with_sensitive_history_remains_readable(tmp_path):
    canary = "sk-" + "E" * 24
    provider = MockLLMProvider([])
    runner = ScriptedRunner([])
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    _seed(
        store,
        approval,
        FeatureState(feature_id="terminal", stage=Stage.DONE, request=canary),
    )
    state = orchestrator.resume("terminal")
    assert state.stage is Stage.DONE
    assert provider.requests == []
    assert store.load_checkpoint("terminal").state.request == canary


def test_configured_secret_environment_value_is_refused_and_name_is_usable(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("LEAN_WEAVE_CANARY_ENV", "exact-plain-canary-value")
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    tools = WorkflowTools(approval, task_files=[], checks_ready=True)
    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(max_retries=2),
        llm_provider=MockLLMProvider([_final()]),
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=ScriptedRunner(
            [VerificationResult(status=VerificationStatus.PASS)]
        ),
        tools=tools,
        plan_policy=_policy(),
        secret_env_names=("LEAN_WEAVE_CANARY_ENV",),
    )
    with pytest.raises(ConfigError, match="sensitive_request"):
        orchestrator.run_feature("env-secret", "use exact-plain-canary-value")
    assert not store.exists("env-secret")

    spec = SingleTaskSpec(
        id="1",
        title="edit",
        file="src/a.py",
        check_ids=["parse"],
    )
    state = orchestrator.run_simple("env-name", "use LEAN_WEAVE_CANARY_ENV", spec)
    assert state.stage is Stage.DONE


def test_retry_repairs_only_the_attributed_task(tmp_path):
    provider = MockLLMProvider([_final(), _final("fixed")])
    runner = ScriptedRunner(
        [
            VerificationResult(
                status=VerificationStatus.FAIL,
                blocking=True,
                blockers=[{"code": "E999", "path": "src/a.py", "line": 1}],
                affected_files=["src/a.py"],
            ),
            VerificationResult(status=VerificationStatus.PASS),
        ]
    )
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    spec = SingleTaskSpec(id="1", title="edit", file="src/a.py", check_ids=["parse"])
    state = orchestrator.run_simple("retry", "edit a", spec)
    assert state.stage is Stage.DONE
    assert state.retry_count == 1
    assert [request["stage"] for request in provider.requests] == ["implement", "retry"]
    envelope = store.load_checkpoint("retry")
    assert envelope.control.terminal_status is WorkflowStatus.SUCCESS


def test_retry_cap_and_ambiguous_diagnostics_fail_closed(tmp_path):
    provider = MockLLMProvider([_final(), _final("fixed")])
    failure = VerificationResult(
        status=VerificationStatus.FAIL,
        blocking=True,
        blockers=[{"code": "E999", "path": "src/a.py", "line": 1}],
        affected_files=["src/a.py"],
    )
    runner = ScriptedRunner([failure, failure])
    config = WorkflowConfig(max_retries=1)
    orchestrator, store, _approval_obj = _orchestrator(
        tmp_path, provider, runner, config=config
    )
    spec = SingleTaskSpec(id="1", title="edit", file="src/a.py", check_ids=["parse"])
    state = orchestrator.run_simple("cap", "edit a", spec)
    assert state.stage is Stage.FAILED
    result = orchestrator.result("cap")
    assert result.status is WorkflowStatus.FAILED
    assert result.reason == "retry_exhausted"

    ambiguous_provider = MockLLMProvider([_final()])
    ambiguous = VerificationResult(
        status=VerificationStatus.FAIL,
        blocking=True,
        blockers=[{"code": "E999"}],
        affected_files=[],
    )
    orchestrator2, _store2, _approval2 = _orchestrator(
        tmp_path / "ambiguous", ambiguous_provider, ScriptedRunner([ambiguous])
    )
    spec2 = SingleTaskSpec(id="1", title="edit", file="src/a.py", check_ids=["parse"])
    state2 = orchestrator2.run_simple("ambiguous", "edit a", spec2)
    assert state2.stage is Stage.FAILED
    assert orchestrator2.result("ambiguous").reason == "verification_failed"


def test_budget_exhaustion_is_a_separate_status(tmp_path):
    provider = MockLLMProvider([_final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    config = WorkflowConfig(max_task_tokens=1, feature_token_budget=100)
    orchestrator, _store, _approval_obj = _orchestrator(
        tmp_path, provider, runner, config=config
    )
    spec = SingleTaskSpec(id="1", title="edit", file="src/a.py", check_ids=["parse"])
    state = orchestrator.run_simple("budget", "edit a", spec)
    assert state.stage is Stage.FAILED
    result = orchestrator.result("budget")
    assert result.status is WorkflowStatus.BUDGET_EXHAUSTED
    assert provider.requests == []


def test_gateway_budget_denial_terminates_budget_exhausted(tmp_path):
    provider = MockLLMProvider([BudgetExceededError("gateway denied the call")])
    runner = ScriptedRunner([])
    orchestrator, store, _approval_obj = _orchestrator(tmp_path, provider, runner)
    spec = SingleTaskSpec(id="1", title="edit", file="src/a.py", check_ids=["parse"])

    state = orchestrator.run_simple("gateway-budget", "edit a", spec)

    assert state.stage is Stage.FAILED
    assert len(provider.requests) == 1
    result = orchestrator.result("gateway-budget")
    assert result.status is WorkflowStatus.BUDGET_EXHAUSTED
    assert result.reason == "gateway_budget_denied"
    control = store.load_checkpoint("gateway-budget").control
    assert control.terminal_status is WorkflowStatus.BUDGET_EXHAUSTED
    assert control.pending_effect is None


def test_plan_stage_reported_overage_terminates_budget_exhausted(tmp_path):
    plan = _plan_response()
    plan["usage"] = TokenUsage(
        prompt_tokens=2500, completion_tokens=2500, total_tokens=5000
    )
    provider = MockLLMProvider([plan])
    runner = ScriptedRunner([])
    orchestrator, _store, _approval_obj = _orchestrator(
        tmp_path,
        provider,
        runner,
        config=WorkflowConfig(feature_token_budget=2500, max_plan_tokens=10000),
    )

    state = orchestrator.run_feature("plan-budget", "edit a")

    assert state.stage is Stage.FAILED
    assert len(provider.requests) == 1
    result = orchestrator.result("plan-budget")
    assert result.status is WorkflowStatus.BUDGET_EXHAUSTED
    assert result.reason == "feature_token_overage"


def test_warn_verification_without_blocking_reaches_done(tmp_path):
    provider = MockLLMProvider([_final()])
    runner = ScriptedRunner(
        [VerificationResult(status=VerificationStatus.WARN, blocking=False)]
    )
    orchestrator, _store, _approval_obj = _orchestrator(tmp_path, provider, runner)
    spec = SingleTaskSpec(id="1", title="edit", file="src/a.py", check_ids=["parse"])

    state = orchestrator.run_simple("warn", "edit a", spec)

    assert state.stage is Stage.DONE
    assert orchestrator.result("warn").status is WorkflowStatus.SUCCESS
    assert len(provider.requests) == 1


def test_terminal_resume_returns_without_dispatch(tmp_path):
    provider = MockLLMProvider([])
    runner = ScriptedRunner([])
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    state = FeatureState(feature_id="done", stage=Stage.DONE)
    control = ControlRecord(feature_id="done", workspace=store.identity)
    control.terminal_status = WorkflowStatus.SUCCESS
    control.terminal_reason = "verification_passed"
    _seed(store, approval, state, control)
    resumed = orchestrator.resume("done")
    assert resumed.stage is Stage.DONE
    assert provider.requests == []
    assert runner.run_calls == 0


def test_pending_effect_interrupts_and_never_replays(tmp_path):
    provider = MockLLMProvider([])
    runner = ScriptedRunner([])
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    state = FeatureState(feature_id="effect", stage=Stage.IMPLEMENT)
    control = ControlRecord(feature_id="effect", workspace=store.identity)
    control.pending_effect = PendingEffect(
        kind=EffectKind.PATCH,
        operation_id="patch-1",
        paths=["src/a.py"],
        confirmed=False,
    )
    _seed(store, approval, state, control)
    resumed = orchestrator.resume("effect")
    assert resumed.stage is Stage.INTERRUPTED
    assert resumed.interrupt["reason"] == "unresolved_effect"
    assert store.load_checkpoint("effect").control.pending_effect is not None
    assert provider.requests == []
    assert runner.run_calls == 0


def test_provider_error_interrupts_and_resume_continues(tmp_path):
    provider = MockLLMProvider([ProviderError("transport failed"), _final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    state = FeatureState(
        feature_id="resume",
        stage=Stage.IMPLEMENT,
        plan=FeaturePlan(
            goal="g",
            tasks=[
                ImplementationTask(
                    id="1", title="edit", files=["src/a.py"]
                )
            ],
        ),
        active_task_id="1",
    )
    _seed(store, approval, state)
    first = orchestrator.resume("resume")
    assert first.stage is Stage.INTERRUPTED
    assert first.interrupt["reason"] == "provider_error"
    second = orchestrator.resume("resume")
    assert second.stage is Stage.DONE
    assert [request["stage"] for request in provider.requests] == ["implement", "implement"]
    assert orchestrator.result("resume").status is WorkflowStatus.SUCCESS


def test_failed_dependency_is_terminal(tmp_path):
    provider = MockLLMProvider([])
    runner = ScriptedRunner([])
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    state = FeatureState(
        feature_id="dep",
        stage=Stage.IMPLEMENT,
        plan=FeaturePlan(
            goal="g",
            tasks=[
                ImplementationTask(id="a", title="a", status=TaskStatus.FAILED),
                ImplementationTask(id="b", title="b", depends_on=["a"]),
            ],
        ),
    )
    _seed(store, approval, state)
    result = orchestrator.resume("dep")
    assert result.stage is Stage.FAILED
    assert orchestrator.result("dep").reason == "failed_dependency"
    assert provider.requests == []


def test_resume_revalidates_approval(tmp_path):
    provider = MockLLMProvider([])
    runner = ScriptedRunner([])
    store = JsonCheckpointStore(tmp_path)
    state = FeatureState(feature_id="approval", stage=Stage.IMPLEMENT)
    _seed(store, None, state)
    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=None,
        plan_policy=_policy(),
    )
    result = orchestrator.resume("approval")
    assert result.stage is Stage.INTERRUPTED
    assert result.interrupt["reason"] == "approval_required"
    assert provider.requests == []


def test_review_mode_pauses_before_implementation(tmp_path):
    provider = MockLLMProvider([_plan_response(), _final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    tools = WorkflowTools(approval, task_files=[], checks_ready=True)
    from lean_weave.workflow.lifecycle import ExecutionMode

    fingerprint = "sha256:" + "a" * 64
    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=tools,
        plan_policy=_policy(),
        mode=ExecutionMode.REVIEW,
        pinned_head="a" * 40,
        baseline_fingerprint=lambda: fingerprint,
        binding_extra=lambda: {"policy": "frozen"},
    )
    state = orchestrator.run_feature("review", "edit a")
    assert state.stage is Stage.INTERRUPTED
    assert state.interrupt["reason"] == "review_pending"
    assert state.plan is not None
    envelope = store.load_checkpoint("review")
    assert envelope.control.review_gate is not None
    assert envelope.control.review_gate.accepted is False
    token = envelope.control.review_gate.token
    assert token
    assert len(provider.requests) == 1
    assert provider.requests[0]["stage"] == "plan"
    assert runner.run_calls == 0
    assert (tmp_path / "ws" / "src" / "a.py").read_text(encoding="utf-8") == "value = 1\n"

    # Resume without token keeps the gate.
    blocked = orchestrator.resume("review")
    assert blocked.stage is Stage.INTERRUPTED
    assert blocked.interrupt["reason"] == "review_pending"
    assert len(provider.requests) == 1

    # Wrong token is rejected.
    wrong = orchestrator.resume("review", {"kind": "approve_review", "token": "deadbeef" * 2})
    assert wrong.stage is Stage.INTERRUPTED
    assert wrong.interrupt["reason"] == "invalid_review_token"
    assert len(provider.requests) == 1

    # Valid approval unlocks implementation exactly once.
    done = orchestrator.resume("review", {"kind": "approve_review", "token": token})
    assert done.stage is Stage.DONE
    assert [request["stage"] for request in provider.requests] == ["plan", "implement"]
    assert store.load_checkpoint("review").control.review_gate.accepted is True
    assert store.load_checkpoint("review").control.review_gate.token is None


def test_review_stale_binding_and_baseline_drift(tmp_path):
    from lean_weave.workflow.lifecycle import ExecutionMode

    provider = MockLLMProvider([_plan_response()])
    runner = ScriptedRunner([])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    tools = WorkflowTools(approval, task_files=[], checks_ready=True)
    baseline = {"value": "sha256:" + "1" * 64}

    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=tools,
        plan_policy=_policy(),
        mode=ExecutionMode.REVIEW,
        pinned_head="b" * 40,
        baseline_fingerprint=lambda: baseline["value"],
        binding_extra=lambda: {"k": "v1"},
    )
    paused = orchestrator.run_feature("stale", "edit a")
    assert paused.interrupt["reason"] == "review_pending"
    token = store.load_checkpoint("stale").control.review_gate.token

    baseline["value"] = "sha256:" + "2" * 64
    stale = orchestrator.resume("stale", {"kind": "approve_review", "token": token})
    assert stale.interrupt["reason"] in {"stale_baseline", "stale_binding"}
    assert len(provider.requests) == 1
    assert runner.run_calls == 0


@pytest.mark.parametrize(
    ("late_outcome", "category"),
    [("requested", "approval_conflict"), ("error", "inspection_required")],
)
def test_strict_acceptance_rechecks_cancellation_probe(
    tmp_path, late_outcome: str, category: str
):
    from lean_weave.workflow.lifecycle import ExecutionMode

    provider = MockLLMProvider([_plan_response(), _final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    tools = WorkflowTools(approval, task_files=[], checks_ready=True)
    fingerprint = "sha256:" + "d" * 64
    armed = {"on": False, "count": 0}

    def probe() -> bool:
        if not armed["on"]:
            return False
        armed["count"] += 1
        # 1 = strict precheck, 2 = last acceptance check.
        if armed["count"] == 1:
            return False
        if late_outcome == "error":
            raise RuntimeError("probe unavailable")
        return True

    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=tools,
        plan_policy=_policy(),
        mode=ExecutionMode.REVIEW,
        pinned_head="d" * 40,
        baseline_fingerprint=lambda: fingerprint,
        cancel_check=probe,
    )
    paused = orchestrator.run_feature("cancel-check", "edit a")
    assert paused.interrupt["reason"] == "review_pending"
    armed["on"] = True
    envelope = store.load_checkpoint("cancel-check")
    token = envelope.control.review_gate.token
    digest = envelope.control.review_gate.plan_digest

    with pytest.raises(ReviewRefusal) as refused:
        orchestrator.resume(
            "cancel-check",
            {
                "kind": "approve_review",
                "token": token,
                "expected_plan_digest": digest,
            },
        )
    assert refused.value.category == category
    after = store.load_checkpoint("cancel-check")
    assert after.control.review_gate.accepted is False
    assert after.control.review_gate.token == token
    assert len(provider.requests) == 1
    assert runner.run_calls == 0


def test_strict_acceptance_rechecks_expiry_at_the_cutoff(tmp_path, monkeypatch):
    from lean_weave.workflow.lifecycle import ExecutionMode

    clock = {"now": 1_700_000_000}
    monkeypatch.setattr(lifecycle, "_review_now_seconds", lambda: clock["now"])
    provider = MockLLMProvider([_plan_response(), _final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    tools = WorkflowTools(approval, task_files=[], checks_ready=True)
    fingerprint = "sha256:" + "e" * 64
    armed = {"on": False, "count": 0}

    def probe() -> bool:
        if not armed["on"]:
            return False
        armed["count"] += 1
        if armed["count"] >= 2:
            clock["now"] += lifecycle.REVIEW_TOKEN_LIFETIME_SECONDS
        return False

    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=tools,
        plan_policy=_policy(),
        mode=ExecutionMode.REVIEW,
        pinned_head="e" * 40,
        baseline_fingerprint=lambda: fingerprint,
        cancel_check=probe,
    )
    paused = orchestrator.run_feature("expiry-check", "edit a")
    assert paused.interrupt["reason"] == "review_pending"
    envelope = store.load_checkpoint("expiry-check")
    token = envelope.control.review_gate.token
    digest = envelope.control.review_gate.plan_digest
    path = tmp_path / ".lean-weave" / "workflow" / "expiry-check.json"
    before = path.read_bytes()
    armed["on"] = True

    with pytest.raises(ReviewRefusal) as refused:
        orchestrator.resume(
            "expiry-check",
            {
                "kind": "approve_review",
                "token": token,
                "expected_plan_digest": digest,
            },
        )
    assert refused.value.category == "approval_conflict"
    after = store.load_checkpoint("expiry-check")
    assert after.control.review_gate.accepted is False
    assert after.control.review_gate.token == token
    assert path.read_bytes() == before
    assert len(provider.requests) == 1
    assert runner.run_calls == 0


def test_legacy_expired_review_keeps_the_single_pause_write(tmp_path, monkeypatch):
    from lean_weave.workflow.lifecycle import ExecutionMode

    clock = {"now": 1_700_000_000}
    monkeypatch.setattr(lifecycle, "_review_now_seconds", lambda: clock["now"])
    provider = MockLLMProvider([_plan_response(), _final()])
    runner = ScriptedRunner([])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    tools = WorkflowTools(approval, task_files=[], checks_ready=True)
    fingerprint = "sha256:" + "f" * 64
    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=tools,
        plan_policy=_policy(),
        mode=ExecutionMode.REVIEW,
        pinned_head="f" * 40,
        baseline_fingerprint=lambda: fingerprint,
    )
    paused = orchestrator.run_feature("legacy-expiry", "edit a")
    assert paused.interrupt["reason"] == "review_pending"
    token = store.load_checkpoint("legacy-expiry").control.review_gate.token
    writes = {"count": 0}
    original_save = JsonCheckpointStore.save_checkpoint

    def counting_save(self, state, control):
        writes["count"] += 1
        return original_save(self, state, control)

    monkeypatch.setattr(JsonCheckpointStore, "save_checkpoint", counting_save)
    clock["now"] += lifecycle.REVIEW_TOKEN_LIFETIME_SECONDS

    expired = orchestrator.resume(
        "legacy-expiry", {"kind": "approve_review", "token": token}
    )
    assert expired.stage is Stage.INTERRUPTED
    assert expired.interrupt["reason"] == "review_expired"
    assert writes["count"] == 1
    after = store.load_checkpoint("legacy-expiry")
    assert after.control.review_gate.accepted is False
    assert after.control.review_gate.token == token
    assert len(provider.requests) == 1
    assert runner.run_calls == 0


def test_review_publication_clock_failure_stops_after_planning(
    tmp_path, monkeypatch
):
    from lean_weave.workflow.lifecycle import ExecutionMode

    def unavailable() -> int:
        raise DependencyUnavailable("review_clock_unavailable")

    monkeypatch.setattr(lifecycle, "_review_now_seconds", unavailable)
    provider = MockLLMProvider([_plan_response(), _final()])
    runner = ScriptedRunner([])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    tools = WorkflowTools(approval, task_files=[], checks_ready=True)
    fingerprint = "sha256:" + "a" * 64
    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=tools,
        plan_policy=_policy(),
        mode=ExecutionMode.REVIEW,
        pinned_head="a" * 40,
        baseline_fingerprint=lambda: fingerprint,
    )
    failed = orchestrator.run_feature("clock-fail", "edit a")
    assert failed.stage is Stage.FAILED
    envelope = store.load_checkpoint("clock-fail")
    assert envelope.control.review_gate is None
    assert envelope.control.terminal_reason == "review_clock_unavailable"
    assert len(envelope.control.closed_attempts) == 1
    assert envelope.control.closed_attempts[0].stage == "plan"
    assert len(provider.requests) == 1
    assert provider.requests[0]["stage"] == "plan"
    assert runner.run_calls == 0
    assert (tmp_path / "ws" / "src" / "a.py").read_text(encoding="utf-8") == "value = 1\n"


def test_accepted_review_continues_after_token_expiry(tmp_path, monkeypatch):
    from lean_weave.workflow.lifecycle import ExecutionMode

    clock = {"now": 1_700_000_000}
    monkeypatch.setattr(lifecycle, "_review_now_seconds", lambda: clock["now"])
    provider = MockLLMProvider([_plan_response(), _final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    tools = WorkflowTools(approval, task_files=[], checks_ready=True)
    fingerprint = "sha256:" + "b" * 64
    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=tools,
        plan_policy=_policy(),
        mode=ExecutionMode.REVIEW,
        pinned_head="b" * 40,
        baseline_fingerprint=lambda: fingerprint,
    )
    paused = orchestrator.run_feature("accepted-expiry", "edit a")
    assert paused.interrupt["reason"] == "review_pending"
    token = store.load_checkpoint("accepted-expiry").control.review_gate.token
    assert orchestrator._accept_review(
        {"kind": "approve_review", "token": token}
    )

    clock["now"] += lifecycle.REVIEW_TOKEN_LIFETIME_SECONDS
    done = orchestrator.resume("accepted-expiry")
    assert done.stage is Stage.DONE
    assert [request["stage"] for request in provider.requests] == [
        "plan",
        "implement",
    ]
    assert store.load_checkpoint("accepted-expiry").control.review_gate.accepted is True


def test_review_gate_survives_accepted_crash_before_implement(tmp_path):
    from lean_weave.workflow.lifecycle import ExecutionMode

    provider = MockLLMProvider([_plan_response(), _final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    tools = WorkflowTools(approval, task_files=[], checks_ready=True)
    fingerprint = "sha256:" + "c" * 64
    orch = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=tools,
        plan_policy=_policy(),
        mode=ExecutionMode.REVIEW,
        pinned_head="c" * 40,
        baseline_fingerprint=lambda: fingerprint,
    )
    paused = orch.run_feature("crash", "edit a")
    assert paused.stage is Stage.INTERRUPTED
    token = store.load_checkpoint("crash").control.review_gate.token
    assert orch._accept_review({"kind": "approve_review", "token": token}) is True
    envelope = store.load_checkpoint("crash")
    assert envelope.control.review_gate.accepted is True
    assert envelope.control.review_gate.token is None
    assert envelope.state.stage is Stage.INTERRUPTED
    assert len(provider.requests) == 1

    # Fresh process: accepted gate is durable; resume must not replan.
    fresh = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=tools,
        plan_policy=_policy(),
        mode=ExecutionMode.REVIEW,
        pinned_head="c" * 40,
        baseline_fingerprint=lambda: fingerprint,
    )
    done = fresh.resume("crash")
    assert done.stage is Stage.DONE
    assert [request["stage"] for request in provider.requests] == ["plan", "implement"]


def test_cancel_before_dispatch_is_terminal_cancelled(tmp_path):
    provider = MockLLMProvider([_final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    tools = WorkflowTools(approval, task_files=[], checks_ready=True)
    cancelled = {"flag": True}
    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=tools,
        plan_policy=_policy(),
        cancel_check=lambda: cancelled["flag"],
    )
    spec = SingleTaskSpec(id="1", title="edit", file="src/a.py", check_ids=["parse"])
    state = orchestrator.run_simple("cancel", "edit a", spec)
    assert state.stage is Stage.FAILED
    result = orchestrator.result("cancel")
    assert result.status is WorkflowStatus.CANCELLED
    assert result.reason == "cancelled"
    assert provider.requests == []
    assert runner.run_calls == 0


def test_pending_effect_wins_over_cancel(tmp_path):
    provider = MockLLMProvider([])
    runner = ScriptedRunner([])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    state = FeatureState(feature_id="fx", stage=Stage.IMPLEMENT)
    control = ControlRecord(feature_id="fx", workspace=store.identity)
    control.pending_effect = PendingEffect(
        kind=EffectKind.PATCH,
        operation_id="patch-1",
        paths=["src/a.py"],
        confirmed=False,
    )
    _seed(store, approval, state, control)
    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=WorkflowTools(approval, task_files=[], checks_ready=True),
        plan_policy=_policy(),
        cancel_check=lambda: True,
    )
    resumed = orchestrator.resume("fx")
    assert resumed.stage is Stage.INTERRUPTED
    assert resumed.interrupt["reason"] == "unresolved_effect"
    assert store.load_checkpoint("fx").control.pending_effect is not None
    assert orchestrator.result("fx").status is not WorkflowStatus.CANCELLED


def test_continuation_restores_implement_without_replan(tmp_path):
    provider = MockLLMProvider([ProviderError("transport failed"), _final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    state = FeatureState(
        feature_id="cont",
        stage=Stage.IMPLEMENT,
        plan=FeaturePlan(
            goal="g",
            tasks=[ImplementationTask(id="1", title="edit", files=["src/a.py"])],
        ),
        active_task_id="1",
    )
    _seed(store, approval, state)
    first = orchestrator.resume("cont")
    assert first.stage is Stage.INTERRUPTED
    envelope = store.load_checkpoint("cont")
    assert envelope.control.continuation is not None
    assert envelope.control.continuation.stage is Stage.IMPLEMENT
    second = orchestrator.resume("cont")
    assert second.stage is Stage.DONE
    assert [request["stage"] for request in provider.requests] == ["implement", "implement"]


def test_resume_after_process_death_in_plan_fails_closed(tmp_path):
    provider = MockLLMProvider([])
    runner = ScriptedRunner([])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    state = FeatureState(feature_id="dead-plan", stage=Stage.PLAN)
    control = ControlRecord(feature_id="dead-plan", workspace=store.identity)
    control.inflight_stage = "plan"
    _seed(store, approval, state, control)

    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=WorkflowTools(approval, task_files=[], checks_ready=True),
        plan_policy=_policy(),
    )
    result = orchestrator.resume("dead-plan")
    assert result.stage is Stage.FAILED
    assert orchestrator.result("dead-plan").reason == "manual_inspection"
    assert provider.requests == []


def test_resume_with_committed_patch_outcome_missing_fails_closed(tmp_path):
    provider = MockLLMProvider([])
    runner = ScriptedRunner([])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    state = FeatureState(
        feature_id="dead-edit",
        stage=Stage.IMPLEMENT,
        plan=FeaturePlan(
            goal="g",
            tasks=[ImplementationTask(id="1", title="edit", files=["src/a.py"])],
        ),
        active_task_id="1",
    )
    control = ControlRecord(feature_id="dead-edit", workspace=store.identity)
    control.applied_effect = PendingEffect(
        kind=EffectKind.PATCH,
        operation_id="patch-1",
        task_id="1",
        paths=["src/a.py"],
        confirmed=True,
    )
    _seed(store, approval, state, control)

    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=WorkflowTools(approval, task_files=[], checks_ready=True),
        plan_policy=_policy(),
    )
    result = orchestrator.resume("dead-edit")
    assert result.stage is Stage.FAILED
    assert orchestrator.result("dead-edit").reason == "manual_inspection"
    assert provider.requests == []


def _patch_call(call_id, revision, *, old="value = 1", new="value = 2"):
    diff = (
        "--- a/src/a.py\n+++ b/src/a.py\n"
        f"@@ -1,1 +1,1 @@\n-{old}\n+{new}\n"
    )
    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": "apply_patch",
            "arguments": json.dumps(
                {
                    "path": "src/a.py",
                    "expected_revision": revision,
                    "diff": diff,
                }
            ),
        },
    }


def _read_call(call_id):
    return {
        "id": call_id,
        "type": "function",
        "function": {
            "name": "read_range",
            "arguments": json.dumps({"path": "src/a.py", "start_line": 1, "end_line": 1}),
        },
    }


def _tool_calls_response(calls):
    return {
        "message": {"role": "assistant", "content": None, "tool_calls": calls},
        "usage": _usage(),
        "usage_reported": True,
    }


def _install_confirmation_fault(
    store,
    *,
    after_real_save: bool,
    persistent: bool,
    fail_on_promotion: int = 1,
):
    """Fail only when a committed patch guard is promoted to applied."""

    original = store.save_checkpoint
    promotions = 0
    failed = False
    last_pending = None
    captured = {}

    def save(state, control):
        nonlocal promotions, failed, last_pending
        applied = control.applied_effect
        if (
            control.pending_effect is not None
            and control.pending_effect.confirmed is False
        ):
            last_pending = control.pending_effect.operation_id
        promoting = (
            applied is not None
            and applied.confirmed
            and control.pending_effect is None
        )
        if promoting and not failed:
            promotions += 1
            if promotions == fail_on_promotion:
                captured["pending_operation_id"] = last_pending
                captured["operation_id"] = applied.operation_id
                captured["plan_spend"] = control.plan_spend.model_copy(deep=True)
                captured["task_spend"] = {
                    key: value.model_copy(deep=True)
                    for key, value in control.task_spend.items()
                }
                if after_real_save:
                    original(state, control)
                failed = True
                raise StateError("injected confirmation fault")
        if failed and persistent:
            raise StateError("injected persistent save fault")
        return original(state, control)

    store.save_checkpoint = save  # type: ignore[method-assign]
    return original, captured


def _assert_capture_preserved(store, feature_id, captured):
    assert captured["operation_id"] == captured["pending_operation_id"]
    envelope = store.load_checkpoint(feature_id)
    assert envelope.control.plan_spend == captured["plan_spend"]
    assert envelope.control.task_spend == captured["task_spend"]
    return envelope


@pytest.mark.parametrize("after_real_save", [False, True])
@pytest.mark.parametrize("persistent", [False, True])
def test_patch_confirmation_failure_stops_before_next_tool_and_round(
    tmp_path, monkeypatch, after_real_save, persistent
):
    revision = file_revision(b"value = 1\n")
    provider = MockLLMProvider(
        [
            _plan_response(),
            _tool_calls_response([_patch_call("c1", revision), _read_call("c2")]),
            _final("spare"),
        ]
    )
    runner = ScriptedRunner([])
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    calls = {"patch": 0, "read": 0}
    original_patch = tools_module.apply_patch
    original_read = tools_module.read_range

    def patch_spy(approval, request):
        calls["patch"] += 1
        return original_patch(approval, request)

    def read_spy(approval, request):
        calls["read"] += 1
        return original_read(approval, request)

    monkeypatch.setattr(tools_module, "apply_patch", patch_spy)
    monkeypatch.setattr(tools_module, "read_range", read_spy)
    original_save, captured = _install_confirmation_fault(
        store, after_real_save=after_real_save, persistent=persistent
    )

    if persistent:
        with pytest.raises(StateError):
            orchestrator.run_feature("fault", "edit a")
        store.save_checkpoint = original_save  # type: ignore[method-assign]
        envelope = _assert_capture_preserved(store, "fault", captured)
        if after_real_save:
            assert envelope.control.applied_effect is not None
            assert envelope.control.applied_effect.operation_id == captured["operation_id"]
            assert envelope.control.pending_effect is None
        else:
            assert envelope.control.pending_effect is not None
            assert envelope.control.pending_effect.operation_id == captured["operation_id"]
            assert envelope.control.pending_effect.confirmed is False
            assert envelope.control.applied_effect is None
    else:
        state = orchestrator.run_feature("fault", "edit a")
        assert state.stage is Stage.INTERRUPTED
        assert state.interrupt["reason"] == "committed_unconfirmed"
        envelope = _assert_capture_preserved(store, "fault", captured)
        assert envelope.control.pending_effect is not None
        assert envelope.control.pending_effect.operation_id == captured["operation_id"]
        assert envelope.control.pending_effect.confirmed is False
        assert envelope.control.applied_effect is None

    assert calls == {"patch": 1, "read": 0}
    assert [request["stage"] for request in provider.requests] == ["plan", "implement"]
    assert provider.remaining == 1
    assert runner.run_calls == 0
    assert (tmp_path / "ws/src/a.py").read_text(encoding="utf-8") == "value = 2\n"

    resumed_provider = MockLLMProvider([])
    resumed_runner = ScriptedRunner([])
    resumed, _fresh_store = _fresh_orchestrator(
        tmp_path, resumed_provider, resumed_runner, approval
    )
    resumed_state = resumed.resume("fault")
    assert resumed_provider.requests == []
    assert resumed_runner.run_calls == 0
    assert (tmp_path / "ws/src/a.py").read_text(encoding="utf-8") == "value = 2\n"
    if persistent and after_real_save:
        assert resumed_state.stage is Stage.FAILED
        assert resumed.result("fault").reason == "manual_inspection"
    else:
        assert resumed_state.stage is Stage.INTERRUPTED
        assert resumed_state.interrupt["reason"] in {
            "unresolved_effect",
        }


def test_second_patch_confirmation_failure_preserves_distinct_guards(tmp_path, monkeypatch):
    first_revision = file_revision(b"value = 1\n")
    second_revision = file_revision(b"value = 2\n")
    provider = MockLLMProvider(
        [
            _plan_response(),
            _tool_calls_response(
                [
                    _patch_call("c1", first_revision),
                    _patch_call("c2", second_revision, old="value = 2", new="value = 3"),
                    _read_call("c3"),
                ]
            ),
            _final("spare"),
        ]
    )
    runner = ScriptedRunner([])
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    calls = {"patch": 0, "read": 0}
    original_patch = tools_module.apply_patch
    original_read = tools_module.read_range

    def patch_spy(approval, request):
        calls["patch"] += 1
        return original_patch(approval, request)

    def read_spy(approval, request):
        calls["read"] += 1
        return original_read(approval, request)

    monkeypatch.setattr(tools_module, "apply_patch", patch_spy)
    monkeypatch.setattr(tools_module, "read_range", read_spy)
    _original_save, captured = _install_confirmation_fault(
        store,
        after_real_save=False,
        persistent=False,
        fail_on_promotion=2,
    )

    state = orchestrator.run_feature("two", "edit a")

    assert state.stage is Stage.INTERRUPTED
    assert state.interrupt["reason"] == "committed_unconfirmed"
    envelope = _assert_capture_preserved(store, "two", captured)
    applied = envelope.control.applied_effect
    pending = envelope.control.pending_effect
    assert applied is not None and pending is not None
    assert applied.operation_id != pending.operation_id
    assert pending.operation_id == captured["operation_id"]
    assert applied.confirmed is True
    assert pending.confirmed is False
    assert calls == {"patch": 2, "read": 0}
    assert [request["stage"] for request in provider.requests] == ["plan", "implement"]
    assert provider.remaining == 1
    assert runner.run_calls == 0
    assert (tmp_path / "ws/src/a.py").read_text(encoding="utf-8") == "value = 3\n"

    resumed_provider = MockLLMProvider([])
    resumed_runner = ScriptedRunner([])
    resumed, _fresh_store = _fresh_orchestrator(
        tmp_path, resumed_provider, resumed_runner, approval
    )
    resumed_state = resumed.resume("two")
    assert resumed_state.stage is Stage.INTERRUPTED
    assert resumed_state.interrupt["reason"] == "unresolved_effect"
    assert resumed_provider.requests == []
    assert resumed_runner.run_calls == 0
    assert (tmp_path / "ws/src/a.py").read_text(encoding="utf-8") == "value = 3\n"


def test_verification_result_save_failure_preserves_check_guard(tmp_path):
    provider = MockLLMProvider([_final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    orchestrator, store, approval = _orchestrator(tmp_path, provider, runner)
    original = store.save_checkpoint
    observed = {}

    def save(state, control):
        if (
            control.pending_effect is not None
            and control.pending_effect.kind is EffectKind.CHECK
        ):
            observed["check"] = control.pending_effect.operation_id
        if state.stage is Stage.DONE and state.verification is not None:
            raise StateError("injected verification result save fault")
        return original(state, control)

    store.save_checkpoint = save  # type: ignore[method-assign]
    spec = SingleTaskSpec(id="1", title="edit", file="src/a.py", check_ids=["parse"])
    with pytest.raises(StateError):
        orchestrator.run_simple("verify-fault", "edit a", spec)
    store.save_checkpoint = original  # type: ignore[method-assign]

    envelope = store.load_checkpoint("verify-fault")
    assert envelope.state.stage is Stage.VERIFY
    assert envelope.state.verification is None
    assert envelope.control.pending_effect is not None
    assert envelope.control.pending_effect.kind is EffectKind.CHECK
    assert envelope.control.pending_effect.operation_id == observed["check"]
    assert runner.run_calls == 1

    resumed_provider = MockLLMProvider([])
    resumed_runner = ScriptedRunner([])
    resumed, _fresh_store = _fresh_orchestrator(
        tmp_path, resumed_provider, resumed_runner, approval
    )
    resumed_state = resumed.resume("verify-fault")
    assert resumed_state.stage is Stage.INTERRUPTED
    assert resumed_state.interrupt["reason"] == "unresolved_effect"
    assert resumed_provider.requests == []
    assert resumed_runner.run_calls == 0
    assert resumed.result("verify-fault").reason == "unresolved_effect"


def test_verification_outcome_and_marker_clear_in_one_checkpoint(tmp_path):
    provider = MockLLMProvider([_final()])
    runner = ScriptedRunner([VerificationResult(status=VerificationStatus.PASS)])
    store = JsonCheckpointStore(tmp_path)
    approval = _approval(tmp_path)
    orchestrator = MinimalWorkflowOrchestrator(
        config=WorkflowConfig(),
        llm_provider=provider,
        context_provider=FakeContext(),
        state_store=store,
        verification_runner=runner,
        tools=WorkflowTools(approval, task_files=[], checks_ready=True),
        plan_policy=_policy(),
    )
    captures = []
    original = store.save_checkpoint

    def spy(state, control):
        captures.append(
            (
                state.stage,
                state.verification is not None,
                control.pending_effect,
            )
        )
        return original(state, control)

    store.save_checkpoint = spy  # type: ignore[method-assign]
    spec = SingleTaskSpec(id="1", title="edit", file="src/a.py", check_ids=["parse"])
    state = orchestrator.run_simple("atomic", "edit a", spec)
    assert state.stage is Stage.DONE
    assert (Stage.DONE, True, None) in captures
