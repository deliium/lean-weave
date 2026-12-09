"""Lazy CLI wiring for the optional local MCP adapter."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import typer

from lean_weave.errors import ExitCode
from lean_weave.logging_setup import configure_logging, redact_console_message

mcp_app = typer.Typer(
    help="Optional local MCP stdio adapter (requires the mcp extra).",
    no_args_is_help=True,
)


class _AdapterLogFilter(logging.Filter):
    """Keep only fixed adapter/launcher records on the served stderr handler."""

    def filter(self, record: logging.LogRecord) -> bool:
        name = record.name
        return (
            name == "lean_weave.logging_setup"
            or name.startswith("lean_weave.adapters.mcp")
            or name.startswith("lean_weave.cli.commands.mcp")
        )


_AMBIGUOUS_DECISION_CODES = frozenset(
    {"state_unavailable", "operation_failed", "operation_uncertain", "not_found"}
)


def _report_approval_failure(code: str) -> None:
    if code == "declined":
        _fail("Approval declined; the pending review is unchanged.")
    if code == "decision_result_display_failed":
        _fail(
            "The approval decision returned but its result could not be displayed; "
            "inspect the feature status before acting again."
        )
    if code.startswith("service_"):
        reason = code[len("service_") :]
        if reason in _AMBIGUOUS_DECISION_CODES:
            _fail(
                f"MCP approval outcome could not be confirmed ({reason}); "
                "inspect the feature status."
            )
        _fail(f"MCP approval refused ({reason}).")
    _fail(f"MCP approval refused ({code}).")


def _fail(message: str, code: int = ExitCode.ERROR) -> None:
    typer.echo(f"Error: {redact_console_message(message)}", err=True)
    raise typer.Exit(code)


def _parent_config(ctx: typer.Context) -> Path | None:
    if ctx.obj is None:
        return None
    return ctx.obj.get("config_path")


def _configure_serve_logging(ctx: typer.Context) -> None:
    options = ctx.obj or {}
    configure_logging(
        level=options.get("log_level"),
        fmt=options.get("log_format") or "text",
        stream=sys.stderr,
    )
    for handler in logging.getLogger("lean_weave").handlers:
        handler.addFilter(_AdapterLogFilter())
    for name in ("mcp", "mcp_types", "anyio", "httpx", "httpcore", "uvicorn"):
        logger = logging.getLogger(name)
        logger.setLevel(logging.CRITICAL)
        logger.propagate = False


@mcp_app.command("approve")
def approve(
    ctx: typer.Context,
    feature_id: str = typer.Argument(...),
    workspace: Path = typer.Option(..., "--workspace"),
    operator_config: Path = typer.Option(..., "--operator-config"),
) -> None:
    """Decide one pending review from the operator's controlling terminal."""

    if _parent_config(ctx) is not None:
        _fail(
            "The MCP adapter does not accept the parent --config option; "
            "use --operator-config.",
            ExitCode.USAGE,
        )
    if not workspace.is_absolute():
        _fail("--workspace must be an absolute path.", ExitCode.USAGE)
    if not operator_config.is_absolute():
        _fail("--operator-config must be an absolute path.", ExitCode.USAGE)

    try:
        from lean_weave.adapters.mcp.approval import ApprovalError, run_approval
        from lean_weave.integration import (
            FeatureService,
            ServiceError,
            WorkspaceScope,
        )
    except ImportError:
        _fail("The local MCP approval command could not be loaded.")

    try:
        service = FeatureService(
            WorkspaceScope(
                workspace, frozenset({"approve", "resume"}), operator_config
            )
        )
    except ServiceError as exc:
        _fail(f"MCP approval scope rejected ({exc.code}).")

    try:
        status = run_approval(service, feature_id)
    except ApprovalError as exc:
        _report_approval_failure(exc.code)
    typer.echo(
        f"status={status.status} reason={status.reason} "
        f"next_action={status.next_action}"
    )


@mcp_app.command("serve")
def serve(
    ctx: typer.Context,
    workspace: Path = typer.Option(..., "--workspace"),
    operator_config: Path | None = typer.Option(None, "--operator-config"),
    allow_start: bool = typer.Option(False, "--allow-start"),
    allow_resume: bool = typer.Option(False, "--allow-resume"),
    allow_cancel: bool = typer.Option(False, "--allow-cancel"),
) -> None:
    """Serve the bounded local tool surface over stdio."""

    if _parent_config(ctx) is not None:
        _fail(
            "The MCP adapter does not accept the parent --config option; "
            "use --operator-config.",
            ExitCode.USAGE,
        )
    if not workspace.is_absolute():
        _fail("--workspace must be an absolute path.", ExitCode.USAGE)
    if operator_config is not None and not operator_config.is_absolute():
        _fail("--operator-config must be an absolute path.", ExitCode.USAGE)
    if (allow_start or allow_resume) and operator_config is None:
        _fail(
            "--operator-config is required when start or resume is allowed.",
            ExitCode.USAGE,
        )

    _configure_serve_logging(ctx)
    permissions = frozenset(
        {"read"}
        | ({"start_review"} if allow_start else set())
        | ({"resume"} if allow_resume else set())
        | ({"cancel"} if allow_cancel else set())
    )

    try:
        from lean_weave.adapters.mcp.server import run_stdio
        from lean_weave.integration import (
            FeatureService,
            ServiceError,
            WorkspaceScope,
        )
    except ModuleNotFoundError as exc:
        name = exc.name or ""
        if (
            name == "mcp"
            or name.startswith("mcp.")
            or name == "mcp_types"
            or name.startswith("mcp_types.")
        ):
            _fail(
                "The optional MCP SDK is not installed. "
                "Install it with: pip install 'lean-weave[mcp]'"
            )
        _fail("The local MCP adapter could not be loaded.")
    except ImportError:
        _fail("The local MCP adapter could not be loaded.")

    try:
        service = FeatureService(
            WorkspaceScope(workspace, permissions, operator_config)
        )
    except ServiceError as exc:
        _fail(f"MCP workspace scope rejected ({exc.code}).")

    try:
        run_stdio(service, permissions)
    except ServiceError as exc:
        _fail(f"MCP launch was rejected ({exc.code}).")
    except Exception:  # noqa: BLE001 - fixed failure; no traceback on the wire
        _fail("The local MCP adapter stopped unexpectedly.")
