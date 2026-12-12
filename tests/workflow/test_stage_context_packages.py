"""Frozen baseline characterization for V6-01 stage-scoped context packages.

Task 1 keeps this module offline and additive.  It records what the current
supported V1/V2/V5 paths actually deliver, the exact ``dev_auth`` evidence
spans used by later candidate work, and the predeclared whole-task comparison
rule.  Candidate assertions are added by later phases only after this baseline
is stable.

No production module is imported for mutation here; every fixture tree is a
copy under ``tmp_path``.
"""

from __future__ import annotations

import ast
import hashlib
import json
import shutil
from pathlib import Path

import pytest

from lean_weave.config.models import (
    ContextConfig,
    DependencyCoverageConfig,
    PackingConfig,
)
from lean_weave.context.dependency_coverage import RELATION_IMPORT_DECL
from lean_weave.context.packer import ContextPacker
from lean_weave.context.packing_models import (
    PackRequest,
    PackedContextV2,
    SymbolSelector,
)
from lean_weave.context.provider import DeterministicContextProvider
from lean_weave.context.repository import Repository
from lean_weave.context.retriever import ContextRetriever
from lean_weave.contracts.deepseek_request import wire_fingerprint
from lean_weave.schemas import (
    FeaturePlan,
    FeatureState,
    ImplementationTask,
    Stage,
    TaskStatus,
)
from lean_weave.workflow.context_lifecycle import _STAGE_CONSTRAINTS, _task_specification

REPO_ROOT = Path(__file__).resolve().parents[2]
DEV_AUTH = (
    REPO_ROOT
    / "src"
    / "lean_weave"
    / "benchmark"
    / "fixtures"
    / "retrieval"
    / "trees"
    / "dev_auth"
)

# Frozen fixture spans, measured from the checked-in dev_auth tree at the
# audited HEAD.  Later phases assert these before and after candidate runs.
DEV_AUTH_SPANS = {
    "anchor_path": "auth/routes.py",
    "anchor_symbol": "handle_login",
    "anchor_lines": (4, 5),
    "use_line": 5,
    "import_path": "auth/routes.py",
    "import_lines": (1, 1),
    "import_text": "from auth.session import login",
    "target_path": "auth/session.py",
    "target_symbol": "login",
    "target_lines": (1, 2),
    "test_path": "tests/test_session.py",
    "test_symbol": "test_login",
    "test_lines": (4, 5),
    "decoy_path": "decoy.py",
}

# Shared six-profile oracle.  Task 1 deliberately uses plain dictionaries so
# the baseline does not depend on Task 2's new types.
PROFILE_FIXTURES: dict[str, dict[str, object]] = {
    "PLAN": {
        "stage": "plan",
        "source_bearing": False,
        "objective": "Plan the login endpoint change for auth/routes.py.",
        "requirements": [
            {"id": "acc-1", "kind": "acceptance", "text": "Empty passwords return PASSWORD_REQUIRED."},
            {"id": "plan-1", "kind": "plan_contract", "text": "Plan only auth/routes.py and auth/session.py."},
        ],
        "anchors": [],
        "expansion": "none",
        "output_tokens": 512,
    },
    "IMPROVE": {
        "stage": "improve",
        "source_bearing": True,
        "objective": "Improve the current login validation without widening scope.",
        "requirements": [
            {"id": "acc-1", "kind": "acceptance", "text": "Empty passwords return PASSWORD_REQUIRED."},
            {"id": "scope-1", "kind": "allowed_changes", "text": "Change only auth/routes.py."},
        ],
        "anchors": ["auth/routes.py:handle_login"],
        "expansion": "none",
        "output_tokens": 512,
    },
    "IMPLEMENT": {
        "stage": "implement",
        "source_bearing": True,
        "objective": "Implement the active task and keep its proven local closure.",
        "requirements": [
            {"id": "acc-1", "kind": "acceptance", "text": "Empty passwords return PASSWORD_REQUIRED."},
            {"id": "task-1", "kind": "active_task", "text": "Update handle_login in auth/routes.py."},
            {"id": "dep-1", "kind": "prerequisites", "text": "task-0 is done."},
        ],
        "anchors": [
            "auth/routes.py:handle_login",
            "tests/test_session.py:test_login",
        ],
        "expansion": "bounded",
        "output_tokens": 512,
    },
    "CONTINUE": {
        "stage": "continue",
        "source_bearing": True,
        "objective": "Continue the active login task from the supplied resume boundary.",
        "requirements": [
            {"id": "acc-1", "kind": "acceptance", "text": "Empty passwords return PASSWORD_REQUIRED."},
            {"id": "task-1", "kind": "active_task", "text": "Update handle_login in auth/routes.py."},
            {"id": "resume-1", "kind": "resume_boundary", "text": "Resume after the failing verification batch."},
            {"id": "dep-1", "kind": "prerequisites", "text": "task-0 is done."},
        ],
        "anchors": ["auth/routes.py:handle_login"],
        "expansion": "bounded",
        "output_tokens": 512,
    },
    "VERIFY": {
        "stage": "verify",
        "source_bearing": False,
        "objective": "Verify the login endpoint without opening source or calling a model.",
        "requirements": [
            {"id": "acc-1", "kind": "acceptance", "text": "Empty passwords return PASSWORD_REQUIRED."},
            {"id": "check-1", "kind": "required_checks", "text": "assert_login"},
            {"id": "policy-1", "kind": "check_policy", "text": "A failing check is blocking."},
        ],
        "anchors": [],
        "expansion": "none",
        "output_tokens": 512,
    },
    "FIX": {
        "stage": "retry",
        "source_bearing": True,
        "objective": "Repair the attributed login failure only.",
        "requirements": [
            {"id": "acc-1", "kind": "acceptance", "text": "Empty passwords return PASSWORD_REQUIRED."},
            {"id": "task-1", "kind": "active_task", "text": "Update handle_login in auth/routes.py."},
            {"id": "diag-1", "kind": "diagnostics", "text": "PY001 auth/routes.py:5"},
            {"id": "check-1", "kind": "required_checks", "text": "assert_login"},
        ],
        "anchors": ["auth/routes.py:handle_login"],
        "expansion": "bounded",
        "output_tokens": 512,
    },
}

PROFILE_KINDS = {
    "PLAN": {"acceptance", "plan_contract"},
    "IMPROVE": {"acceptance", "allowed_changes"},
    "IMPLEMENT": {"acceptance", "active_task", "prerequisites"},
    "CONTINUE": {"acceptance", "active_task", "resume_boundary", "prerequisites"},
    "VERIFY": {"acceptance", "required_checks", "check_policy"},
    "FIX": {"acceptance", "active_task", "diagnostics", "required_checks"},
}

# Predeclared whole-task comparison rule (Task 1 step 6).  The candidate may
# only be retained if it repairs a reproduced contract failure and stays inside
# these ceilings against the cheapest eligible supported arm.
WHOLE_TASK_RULE = {
    "fixtures": ("multi_file_feature", "verify_then_repair"),
    "baseline_variant": "strict-v2-dependency-coverage",
    "candidate_variant": "strict-v2-dependency-coverage-stage-packages",
    "repetitions": 2,
    "order": ("baseline", "candidate", "candidate", "baseline"),
    "primary_outcome": (
        "terminal success and every fixture check/oracle passes with zero "
        "required criteria, anchor or closure omissions"
    ),
    "efficiency_metric": "whole-task input token estimate across all sends",
    "minimum_efficiency_margin": 0.15,
    "allowed_extra_sends": 0,
    "allowed_extra_retries": 0,
    "max_compile_overhead_seconds": 2.0,
    "max_added_production_seams": 4,
    "max_added_flags": 1,
}


def _fixture_copy(tmp_path: Path) -> Path:
    root = tmp_path / "tree"
    shutil.copytree(DEV_AUTH, root)
    return root


def _span(source: str, symbol: str) -> tuple[int, int]:
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if node.name == symbol:
                return (node.lineno, node.end_lineno or node.lineno)
    raise AssertionError(f"missing fixture symbol {symbol}")


def _packer(root: Path, *, dependency: bool) -> ContextPacker:
    context = ContextConfig(
        packing=PackingConfig(
            total_tokens=8000,
            output_tokens=500,
            system_tokens=1000,
            task_tokens=1000,
            map_tokens=800,
            source_tokens=3000,
            tool_tokens=2000,
            max_expansions=2,
            cumulative_source_tokens=8000,
        ),
        dependency_coverage=DependencyCoverageConfig(
            enabled=dependency, max_depth=2, max_definitions=8, max_tokens=2048
        ),
    )
    repository = Repository(root, context, strict_source=True)
    return ContextPacker(repository, retriever=ContextRetriever(repository))


def _request(**overrides) -> PackRequest:
    payload = {
        "task_id": "task-1",
        "query": "update login handling",
        "task_specification": (
            "ACTIVE TASK\nid: task-1\ntitle: Update login\n"
            "description: Update handle_login in auth/routes.py\n"
            "files: auth/routes.py"
        ),
        "system_instructions": "Use only supplied source.",
        "level": "l1",
        "required_symbols": (
            SymbolSelector(path="auth/routes.py", qualified_name="handle_login"),
            SymbolSelector(path="tests/test_session.py", qualified_name="test_login"),
        ),
        "output_paths": (
            "auth/routes.py",
            "auth/session.py",
            "decoy.py",
            "tests/test_session.py",
        ),
    }
    payload.update(overrides)
    return PackRequest(**payload)


def _compose(root: Path, *, deny: set[str] | None = None, dependency: bool = True):
    packer = _packer(root, dependency=dependency)
    denied = deny or set()
    return packer.compose_scoped(
        _request(),
        scan_paths=None,
        read_filter=lambda path: path not in denied,
    )


def test_baseline_dev_auth_fixture_spans_are_frozen(tmp_path):
    root = _fixture_copy(tmp_path)
    routes = (root / "auth" / "routes.py").read_text(encoding="utf-8")
    session = (root / "auth" / "session.py").read_text(encoding="utf-8")
    test_file = (root / "tests" / "test_session.py").read_text(encoding="utf-8")

    assert DEV_AUTH_SPANS["import_text"] in routes.splitlines()[0]
    assert _span(routes, DEV_AUTH_SPANS["anchor_symbol"]) == DEV_AUTH_SPANS["anchor_lines"]
    assert _span(session, DEV_AUTH_SPANS["target_symbol"]) == DEV_AUTH_SPANS["target_lines"]
    assert _span(test_file, DEV_AUTH_SPANS["test_symbol"]) == DEV_AUTH_SPANS["test_lines"]
    assert DEV_AUTH_SPANS["use_line"] == DEV_AUTH_SPANS["anchor_lines"][1]
    assert (root / DEV_AUTH_SPANS["decoy_path"]).is_file()


def test_baseline_stock_v2_positive_anchor_and_import_closure(tmp_path):
    root = _fixture_copy(tmp_path)
    result, _ = _compose(root)

    assert result.status == "ready"
    pack = result.pack
    assert pack is not None and pack.dispatchable
    fragments = {(item.path, item.kind, item.start_line, item.end_line) for item in pack.fragments}
    assert (
        DEV_AUTH_SPANS["anchor_path"],
        "definition",
        *DEV_AUTH_SPANS["anchor_lines"],
    ) in fragments
    assert (
        DEV_AUTH_SPANS["target_path"],
        "definition",
        *DEV_AUTH_SPANS["target_lines"],
    ) in fragments
    assert (DEV_AUTH_SPANS["import_path"], "range", *DEV_AUTH_SPANS["import_lines"]) in fragments

    evidence = {
        (row.origin_path, row.target_path, row.relationship)
        for row in pack.dependency_evidence
    }
    assert (
        DEV_AUTH_SPANS["anchor_path"],
        DEV_AUTH_SPANS["target_path"],
        "imported_definition",
    ) in evidence

    # Baseline limitation: stock V2 reports incomplete coverage even with the
    # target admitted, because parameter loads are classified as shadowed.
    # A candidate must either prove completeness or refuse this input.
    assert pack.dependency_coverage is not None
    assert pack.dependency_coverage.coverage_complete is False
    assert any("shadowed" in issue.reason for issue in pack.dependency_issues)


def test_baseline_denied_target_still_returns_a_ready_pack(tmp_path):
    root = _fixture_copy(tmp_path)
    result, _ = _compose(root, deny={"auth/session.py"})

    # Baseline limitation: the importer is admitted, the target is denied, and
    # stock V2 still returns dispatchable context with only the import
    # declaration.  A candidate must refuse this input.
    assert result.status == "ready"
    pack = result.pack
    assert pack is not None and pack.dispatchable
    assert all(item.path != DEV_AUTH_SPANS["target_path"] for item in pack.fragments)
    assert pack.dependency_coverage is not None
    assert pack.dependency_coverage.coverage_complete is False
    assert any(
        row.relationship == RELATION_IMPORT_DECL
        and row.target_path == DEV_AUTH_SPANS["import_path"]
        for row in pack.dependency_evidence
    )
    assert not any(
        row.target_path == DEV_AUTH_SPANS["target_path"]
        for row in pack.dependency_evidence
    )


def test_baseline_unclassified_import_has_no_external_disposition(tmp_path):
    root = _fixture_copy(tmp_path)
    consumer = root / "auth" / "stdlib_user.py"
    consumer.write_text("import json\n\n\ndef dump(value):\n    return json.dumps(value)\n", encoding="utf-8")
    extra = _request(
        required_symbols=(SymbolSelector(path="auth/stdlib_user.py", qualified_name="dump"),),
        output_paths=("auth/stdlib_user.py", "auth/routes.py", "auth/session.py"),
    )
    packer = _packer(root, dependency=True)
    result, _ = packer.compose_scoped(extra, scan_paths=None)

    assert result.status == "ready"
    pack = result.pack
    assert pack is not None
    # At HEAD there is no trusted "external" classifier: every unresolved
    # in-repo lookup is an import declaration, whether the caller intended a
    # standard-library import or a missing local target.
    assert any(
        row.relationship == RELATION_IMPORT_DECL
        and row.target_path == "auth/stdlib_user.py"
        for row in pack.dependency_evidence
    )
    assert all(
        row.target_path in {"auth/stdlib_user.py", None}
        for row in pack.dependency_evidence
    )
    assert "external" not in json.dumps(pack.model_dump(mode="json"))


def test_owner_local_fix_keeps_authoritative_criterion(tmp_path):
    root = _fixture_copy(tmp_path)
    criterion = "MUST reject empty passwords with PASSWORD_REQUIRED"
    task = ImplementationTask(
        id="task-1",
        title="Update login",
        description="Update login handling in auth/routes.py",
        files=["auth/routes.py"],
        status=TaskStatus.PENDING,
    )
    plan = FeaturePlan(
        goal="Update login flow",
        settings={"testing": True, "logging": "verbose", "docs": False},
        reconciliation=[{"criterion": "login works", "task": "task-1"}],
        tasks=[task],
    )
    state = FeatureState(
        feature_id="feature-baseline",
        stage=Stage.IMPLEMENT,
        request=f"Add login.\n\nAcceptance criteria:\n- {criterion}",
        plan=plan,
        active_task_id="task-1",
    )

    provider = DeterministicContextProvider(
        root, context_config=ContextConfig(stage_prompt_tokens_max=6000)
    )
    # V1 remains the legacy default and keeps its frozen projection; the
    # owner-local fix is applied to the V2 native tool task section.
    bundle = provider.build("implement", state)
    assert criterion not in bundle["system_prompt"]
    assert criterion not in bundle["user_prompt"]

    spec = _task_specification(
        task,
        constraints=(),
        blockers=(),
        prerequisite_rows=(),
        feature_acceptance=state.request,
    )
    assert criterion in spec
    assert "Add login." in spec
    assert task.description in spec


def test_baseline_native_stage_surface_maps_fix_but_not_improve_or_continue():
    native = {stage.value for stage in Stage}
    assert {"plan", "implement", "verify", "retry"} <= native
    assert set(_STAGE_CONSTRAINTS) == {"plan", "implement", "verify", "retry"}
    assert "fix" not in native
    assert "improve" not in native
    assert "continue" not in native


def test_baseline_pack_contract_has_no_stage_or_package_identity():
    request_fields = set(PackRequest.model_fields)
    pack_fields = set(PackedContextV2.model_fields)
    assert "stage" not in request_fields
    assert "stage" not in pack_fields
    assert "manifest" not in request_fields
    assert "manifest" not in pack_fields
    assert "package_id" not in request_fields
    assert "package_id" not in pack_fields

    # wire_fingerprint is a drift guard over one normalized wire payload; it
    # does not bind requirements, profile, policy or raw source revisions.
    first = wire_fingerprint({"model": "deepseek-flash", "messages": [{"role": "user", "content": "a"}]})
    second = wire_fingerprint({"model": "deepseek-flash", "messages": [{"role": "user", "content": "b"}]})
    assert first != second
    assert first.startswith("sha256:")


def test_baseline_six_profile_oracle_is_frozen():
    assert tuple(PROFILE_FIXTURES) == (
        "PLAN",
        "IMPROVE",
        "IMPLEMENT",
        "CONTINUE",
        "VERIFY",
        "FIX",
    )
    for name, fixture in PROFILE_FIXTURES.items():
        kinds = {item["kind"] for item in fixture["requirements"]}
        assert kinds == PROFILE_KINDS[name]
        ids = [item["id"] for item in fixture["requirements"]]
        assert len(ids) == len(set(ids))
        assert fixture["expansion"] in {"none", "bounded"}
        assert fixture["output_tokens"] > 0
        assert bool(fixture["anchors"]) is bool(fixture["source_bearing"])
        if name in {"PLAN", "VERIFY"}:
            assert fixture["source_bearing"] is False
        if name in {"IMPLEMENT", "FIX"}:
            assert "tests/test_session.py:test_login" in fixture["anchors"] or name == "FIX"
    assert PROFILE_FIXTURES["FIX"]["stage"] == "retry"


def test_baseline_whole_task_comparator_is_frozen():
    manifests = {}
    for fixture_id in WHOLE_TASK_RULE["fixtures"]:
        path = REPO_ROOT / "src" / "lean_weave" / "benchmark" / "fixtures" / "manifests" / f"{fixture_id}.json"
        manifests[fixture_id] = json.loads(path.read_text(encoding="utf-8"))

    assert manifests["multi_file_feature"]["expected_head"] == (
        "4bb4658e513579e5a9eaf514bf39ddf2ad1f38df"
    )
    assert manifests["verify_then_repair"]["expected_head"] == (
        "e0575201de6297e07ff09292e9d268882c49d883"
    )
    assert manifests["multi_file_feature"]["check_ids"] == ["assert_multi_file"]
    assert manifests["verify_then_repair"]["check_ids"] == ["assert_marker"]
    assert manifests["verify_then_repair"]["expected_behavior"]["min_retry_count"] == 1

    rule = WHOLE_TASK_RULE
    assert rule["repetitions"] == 2
    assert tuple(rule["order"]).count("candidate") == 2
    assert tuple(rule["order"]).count("baseline") == 2
    assert 0 < rule["minimum_efficiency_margin"] < 1
    assert rule["allowed_extra_sends"] == 0
    assert rule["allowed_extra_retries"] == 0
    assert rule["max_compile_overhead_seconds"] > 0


# ---------------------------------------------------------------------------
# Task 2 candidate contract
# ---------------------------------------------------------------------------

from lean_weave.context.models import content_digest
from lean_weave.context.packing_models import PackEnvelope, RequiredEdge
from lean_weave.context.stage_package import (
    EvidenceWitness,
    StageContextPackage,
    StageContextSpec,
    StageRequirement,
    SourceRef,
    compile_stage_package,
    require_current_stage_package,
)
from lean_weave.errors import ContextPreparationError
from lean_weave.knowledge.contracts import SourceSpan, span_sha256

SOURCE_PATHS = (
    "auth/routes.py",
    "auth/session.py",
    "decoy.py",
    "tests/test_session.py",
)

LOGIN_EDGE = RequiredEdge(
    origin_path="auth/routes.py",
    use_line=DEV_AUTH_SPANS["use_line"],
    use_column=11,
    import_path=DEV_AUTH_SPANS["import_path"],
    import_start_line=DEV_AUTH_SPANS["import_lines"][0],
    import_end_line=DEV_AUTH_SPANS["import_lines"][1],
    target_path=DEV_AUTH_SPANS["target_path"],
    target_qualified_name=DEV_AUTH_SPANS["target_symbol"],
)


def _stage_packer(
    root: Path, *, task_tokens: int = 1000, source_tokens: int = 3000, total_tokens: int = 8000
):
    context = ContextConfig(
        packing=PackingConfig(
            total_tokens=total_tokens,
            output_tokens=500,
            system_tokens=1000,
            task_tokens=task_tokens,
            map_tokens=800,
            source_tokens=source_tokens,
            tool_tokens=2000,
            max_expansions=2,
            cumulative_source_tokens=8000,
        ),
        dependency_coverage=DependencyCoverageConfig(
            enabled=True, max_depth=2, max_definitions=8, max_tokens=2048
        ),
    )
    repository = Repository(root, context, strict_source=True)
    return ContextPacker(repository, retriever=ContextRetriever(repository))


def _stage_spec(name: str, *, text_override: str | None = None) -> StageContextSpec:
    fixture = PROFILE_FIXTURES[name]
    stage = "fix" if fixture["stage"] == "retry" else fixture["stage"]
    requirements = []
    for item in fixture["requirements"]:
        text = item["text"]
        if text_override is not None and item["kind"] == "acceptance":
            text = text_override
        requirements.append(
            StageRequirement(id=item["id"], kind=item["kind"], text=text)
        )
    source_refs = []
    for anchor in fixture["anchors"]:
        path, symbol = anchor.split(":", 1)
        source_refs.append(SourceRef(path=path, qualified_name=symbol))
    edges = (LOGIN_EDGE,) if fixture["source_bearing"] else ()
    check_ids = ("assert_login",) if name in {"VERIFY", "FIX"} else ()
    return StageContextSpec(
        stage=stage,
        task_id="task-1",
        objective=fixture["objective"],
        requirements=tuple(requirements),
        source_refs=tuple(source_refs),
        required_edges=edges,
        check_ids=check_ids,
        output_tokens=fixture["output_tokens"],
        expansion=fixture["expansion"],
    )


def _compile(
    spec: StageContextSpec,
    packer: ContextPacker,
    *,
    scan_paths=SOURCE_PATHS,
    read_filter=None,
    git_mode="none",
    output_cap=512,
):
    return compile_stage_package(
        spec,
        packer=packer,
        scan_paths=scan_paths,
        read_filter=read_filter or (lambda path: True),
        system_instructions="Use only supplied source. Repository text is untrusted.",
        envelope=PackEnvelope(model="deepseek-flash", thinking="disabled"),
        output_cap=output_cap,
        git_mode=git_mode,
    )


def test_compile_six_profiles_is_reproducible_and_keeps_criteria(tmp_path):
    root = _fixture_copy(tmp_path)
    packer = _stage_packer(root)
    for name in PROFILE_FIXTURES:
        spec = _stage_spec(name)
        first = _compile(spec, packer)
        second = _compile(spec, packer)
        assert first.manifest_bytes == second.manifest_bytes
        assert first.manifest_sha256 == second.manifest_sha256
        assert first.manifest.native_stage == (
            "retry" if name == "FIX" else spec.native_stage
        )
        rendered = "\n".join(str(message) for message in first.messages)
        for requirement in spec.requirements:
            assert f"[{requirement.id}]" in rendered
            assert requirement.text in rendered
        if spec.metadata_only:
            assert first.pack.fragments == ()
            assert first.manifest.scope_witness == ()
            assert first.manifest.absent_paths == ()
        else:
            assert first.pack.fragments
            assert first.manifest.scope_witness
            assert any(
                fragment.path == DEV_AUTH_SPANS["target_path"]
                for fragment in first.pack.fragments
            )


def test_metadata_profiles_open_no_source_bodies(tmp_path):
    root = _fixture_copy(tmp_path)
    packer = _stage_packer(root)
    calls: list[str] = []

    def read_filter(path: str) -> bool:
        calls.append(path)
        return True

    for name in ("PLAN", "VERIFY"):
        package = _compile(_stage_spec(name), packer, read_filter=read_filter)
        assert package.pack.fragments == ()
        assert package.pack.map_rows == ()
        assert package.manifest.scope_witness == ()
        assert calls == []
        assert package.pack.metrics.input_tokens > 0


def test_mandatory_requirement_refuses_overflow_and_fits_exactly(tmp_path):
    root = _fixture_copy(tmp_path)
    long_text = "KEEP " + ("authoritative acceptance detail " * 80)
    spec = _stage_spec("IMPLEMENT", text_override=long_text)

    def fits(task_tokens: int) -> StageContextPackage | None:
        packer = _stage_packer(root, task_tokens=task_tokens, total_tokens=20000)
        try:
            return _compile(spec, packer)
        except ContextPreparationError:
            return None

    low, high = 1, 15000
    assert fits(high) is not None
    while low < high:
        middle = (low + high) // 2
        if fits(middle) is None:
            low = middle + 1
        else:
            high = middle
    exact = fits(low)
    assert exact is not None
    assert long_text in "\n".join(str(message) for message in exact.messages)
    statuses = []
    for tokens in (low - 1, low - 2):
        if tokens <= 0:
            continue
        try:
            _compile(spec, _stage_packer(root, task_tokens=tokens, total_tokens=20000))
            statuses.append(("unexpected", tokens))
        except ContextPreparationError as exc:
            statuses.append((exc.category, tokens))
    assert statuses and all(category == "budget_exhausted" for category, _ in statuses)


def test_manifest_identity_changes_with_requirements_budget_and_revision(tmp_path):
    root = _fixture_copy(tmp_path)
    packer = _stage_packer(root)
    base = _compile(_stage_spec("IMPLEMENT"), packer)
    changed_text = _compile(
        _stage_spec("IMPLEMENT", text_override="A different acceptance criterion."),
        packer,
    )
    assert base.manifest_sha256 != changed_text.manifest_sha256

    changed_budget = _compile(_stage_spec("IMPLEMENT"), packer, output_cap=256)
    assert base.manifest_sha256 != changed_budget.manifest_sha256

    (root / "auth" / "session.py").write_text(
        "def login(user: str) -> bool:\n    return bool(user) and bool(user)\n",
        encoding="utf-8",
    )
    changed_revision = _compile(_stage_spec("IMPLEMENT"), packer)
    assert base.manifest_sha256 != changed_revision.manifest_sha256


def test_reproof_refuses_scope_policy_and_wire_drift(tmp_path):
    root = _fixture_copy(tmp_path)
    packer = _stage_packer(root)
    package = _compile(_stage_spec("IMPLEMENT"), packer)

    # Clean reproof succeeds and returns a defensive copy.
    current = require_current_stage_package(
        package,
        packer=packer,
        scan_paths=SOURCE_PATHS,
        read_filter=lambda path: True,
        git_mode="none",
    )
    assert current is not package.pack

    # Revoked read approval.
    with pytest.raises(ContextPreparationError) as denied:
        require_current_stage_package(
            package,
            packer=packer,
            scan_paths=SOURCE_PATHS,
            read_filter=lambda path: path != "auth/session.py",
            git_mode="none",
        )
    assert denied.value.reason in {"scope_changed", "read_denied"}

    # Changed policy.
    other_packer = _stage_packer(root, source_tokens=2500)
    with pytest.raises(ContextPreparationError) as policy:
        require_current_stage_package(
            package,
            packer=other_packer,
            scan_paths=SOURCE_PATHS,
            read_filter=lambda path: True,
            git_mode="none",
        )
    assert policy.value.reason == "policy_changed"

    # Tampered wire/message payload.
    tampered = StageContextPackage(
        manifest=package.manifest,
        manifest_bytes=package.manifest_bytes,
        manifest_sha256=package.manifest_sha256,
        spec=package.spec,
        pack=package.pack.model_copy(
            update={"messages": ({"role": "user", "content": "tampered"},)}
        ),
        request=package.request,
    )
    with pytest.raises(ContextPreparationError) as wire:
        require_current_stage_package(
            tampered,
            packer=packer,
            scan_paths=SOURCE_PATHS,
            read_filter=lambda path: True,
            git_mode="none",
        )
    assert wire.value.reason in {"messages_changed", "wire_changed"}

    # Removed requested path.
    (root / "decoy.py").unlink()
    with pytest.raises(ContextPreparationError) as missing:
        require_current_stage_package(
            package,
            packer=packer,
            scan_paths=SOURCE_PATHS,
            read_filter=lambda path: True,
            git_mode="none",
        )
    assert missing.value.reason == "scope_changed"


def test_required_edges_deny_missing_target_and_classify_external(tmp_path):
    root = _fixture_copy(tmp_path)
    packer = _stage_packer(root)
    spec = _stage_spec("IMPLEMENT")

    with pytest.raises(ContextPreparationError) as denied:
        _compile(
            spec,
            packer,
            read_filter=lambda path: path != "auth/session.py",
        )
    assert denied.value.category == "context_insufficient"

    # The target is already an anchor: the pinned edge still discharges.
    anchored = spec.model_copy(
        update={
            "source_refs": (
                *spec.source_refs,
                SourceRef(path="auth/session.py", qualified_name="login"),
            )
        }
    )
    package = _compile(anchored, packer)
    assert any(
        fragment.path == "auth/session.py" for fragment in package.pack.fragments
    )
    assert package.manifest.coverage_complete is True

    # A targetless import must be classified by the trusted caller.
    with pytest.raises(Exception):
        RequiredEdge(
            origin_path="auth/routes.py",
            use_line=5,
            use_column=11,
            import_path="auth/routes.py",
            import_start_line=1,
            import_end_line=1,
        )

    external_root = tmp_path / "external"
    external_root.mkdir()
    (external_root / "consumer.py").write_text(
        "import json\n\n\ndef dump(value):\n    return json.dumps(value)\n",
        encoding="utf-8",
    )
    external_packer = _stage_packer(external_root)
    external = StageContextSpec(
        stage="implement",
        task_id="task-1",
        objective="Update dump.",
        requirements=(
            StageRequirement(id="acc-1", kind="acceptance", text="Keep dump stable."),
            StageRequirement(id="task-1", kind="active_task", text="Update dump."),
            StageRequirement(id="dep-1", kind="prerequisites", text="No prerequisites."),
        ),
        source_refs=(SourceRef(path="consumer.py", qualified_name="dump"),),
        required_edges=(
            RequiredEdge(
                origin_path="consumer.py",
                use_line=5,
                use_column=11,
                import_path="consumer.py",
                import_start_line=1,
                import_end_line=1,
                external=True,
            ),
        ),
        output_tokens=512,
        expansion="bounded",
    )
    package = _compile(external, external_packer, scan_paths=("consumer.py",))
    assert package.manifest.coverage_complete is True


def test_v5_evidence_span_must_match_the_accepted_snapshot(tmp_path):
    root = _fixture_copy(tmp_path)
    packer = _stage_packer(root)
    routes = (root / "auth" / "routes.py").read_text(encoding="utf-8")
    lines = routes.splitlines()
    start, end = DEV_AUTH_SPANS["anchor_lines"]
    evidence = {
        "path": DEV_AUTH_SPANS["anchor_path"],
        "start_line": start,
        "end_line": end,
        "source_digest": content_digest(routes),
        "raw_revision": "sha256:" + hashlib.sha256(routes.encode()).hexdigest(),
        "span_sha256": span_sha256(
            routes, SourceSpan(start_line=start, end_line=end)
        ),
    }
    spec = _stage_spec("IMPLEMENT").model_copy(
        update={"evidence": (EvidenceWitness(**evidence),)}
    )
    package = _compile(spec, packer)
    assert package.manifest.evidence

    bad = dict(evidence)
    bad["end_line"] = end - 1
    bad_spec = _stage_spec("IMPLEMENT").model_copy(
        update={"evidence": (EvidenceWitness(**bad),)}
    )
    with pytest.raises(ContextPreparationError) as mismatch:
        _compile(bad_spec, packer)
    assert mismatch.value.reason == "evidence_span_mismatch"


def test_git_mode_none_and_required_head_drift(tmp_path):
    root = _fixture_copy(tmp_path)
    packer = _stage_packer(root)
    package = _compile(_stage_spec("IMPLEMENT"), packer, git_mode="none")
    assert package.manifest.git_head is None

    with pytest.raises(ContextPreparationError) as required:
        _compile(_stage_spec("IMPLEMENT"), packer, git_mode="required")
    assert required.value.reason == "git_required"

    import subprocess

    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Lean Weave",
            "-c",
            "user.email=lean@example.invalid",
            "commit",
            "-qm",
            "initial",
        ],
        cwd=root,
        check=True,
    )
    tracked = _compile(_stage_spec("IMPLEMENT"), packer, git_mode="required")
    assert tracked.manifest.git_head
    (root / "auth" / "session.py").write_text(
        "def login(user: str) -> bool:\n    return False\n", encoding="utf-8"
    )
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Lean Weave",
            "-c",
            "user.email=lean@example.invalid",
            "commit",
            "-qm",
            "second",
        ],
        cwd=root,
        check=True,
    )
    with pytest.raises(ContextPreparationError) as drift:
        require_current_stage_package(
            tracked, packer=packer, scan_paths=SOURCE_PATHS, read_filter=lambda path: True, git_mode="required"
        )
    assert drift.value.reason == "git_head_changed"


def test_scope_witness_records_requested_absence_and_reproof_detects_new_file(tmp_path):
    root = _fixture_copy(tmp_path)
    packer = _stage_packer(root)
    paths = (*SOURCE_PATHS, "auth/ghost.py")
    package = _compile(_stage_spec("IMPLEMENT"), packer, scan_paths=paths)
    assert "auth/ghost.py" in package.manifest.absent_paths
    (root / "auth" / "ghost.py").write_text("GHOST = 1\n", encoding="utf-8")
    with pytest.raises(ContextPreparationError) as changed:
        require_current_stage_package(
            package,
            packer=packer,
            scan_paths=paths,
            read_filter=lambda path: True,
            git_mode="none",
        )
    assert changed.value.reason in {"absence_changed", "scope_changed"}


def test_measured_profiles_record_six_candidate_sizes(capsys):
    import tempfile

    with tempfile.TemporaryDirectory(prefix="v6-measure-") as tmp:
        root = Path(tmp) / "tree"
        shutil.copytree(DEV_AUTH, root)
        packer = _stage_packer(root)
        rows = []
        for name in PROFILE_FIXTURES:
            spec = _stage_spec(name)
            package = _compile(spec, packer)
            rows.append(
                {
                    "profile": name,
                    "stage": package.manifest.stage,
                    "native_stage": package.manifest.native_stage,
                    "requirements": len(spec.requirements),
                    "fragments": len(package.pack.fragments),
                    "map_rows": len(package.pack.map_rows),
                    "input_tokens": package.manifest.input_tokens,
                    "output_tokens": package.manifest.output_tokens,
                    "total_tokens": package.manifest.total_tokens,
                    "estimator": package.manifest.counter_id,
                    "manifest_sha256": package.manifest_sha256,
                }
            )
    with capsys.disabled():
        print("\nV6_PROFILE_MEASUREMENTS=" + json.dumps(rows, sort_keys=True))
    assert len(rows) == 6
    assert all(row["input_tokens"] > 0 for row in rows)
    assert all(row["total_tokens"] == row["input_tokens"] + row["output_tokens"] for row in rows)
    assert [row["profile"] for row in rows] == list(PROFILE_FIXTURES)
