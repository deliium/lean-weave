"""Official low-level MCP server wiring for the local Lean Weave adapter."""

from __future__ import annotations

import importlib.metadata

import anyio
import mcp_types as types
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.shared.exceptions import MCPError

from lean_weave.adapters.mcp.stdio import (
    BoundedRequestStream,
    SanitizingWriteStream,
    TransportClosed,
    open_transport,
)
from lean_weave.adapters.mcp.tools import (
    ToolCallResult,
    ToolRegistry,
    error_result,
)
from lean_weave.logging_setup import get_logger

log = get_logger("adapters.mcp.server")

_EXECUTION_TOOLS = frozenset({"start", "resume"})
_INSPECTION_TOOLS = frozenset({"status", "result", "diff", "approval_status"})
_CANCEL_TOOLS = frozenset({"cancel"})


def _package_version() -> str:
    try:
        return importlib.metadata.version("lean-weave")
    except importlib.metadata.PackageNotFoundError:
        return "0.0.0"


def _tool_model(descriptor: dict) -> types.Tool:
    values = {
        "name": descriptor["name"],
        "description": descriptor.get("description"),
        "inputSchema": descriptor["inputSchema"],
    }
    if descriptor.get("outputSchema") is not None:
        values["outputSchema"] = descriptor["outputSchema"]
    return types.Tool(**values)


def _call_tool_result(outcome: ToolCallResult) -> types.CallToolResult:
    if outcome.is_error:
        message = str(outcome.structured_content.get("message", "Operation failed"))
        return types.CallToolResult(
            content=[types.TextContent(type="text", text=message)],
            structuredContent=outcome.structured_content,
            isError=True,
        )
    return types.CallToolResult(
        content=[],
        structuredContent=outcome.structured_content,
        isError=False,
    )


def build_server(service: object, grants: frozenset[str]) -> Server:
    registry = ToolRegistry.from_service(service, grants)
    tools = tuple(_tool_model(descriptor) for descriptor in registry.descriptors())
    execution_gate = anyio.CapacityLimiter(1)
    inspection_gate = anyio.CapacityLimiter(1)
    cancel_gate = anyio.CapacityLimiter(1)

    def gate_for(name: str):
        if name in _EXECUTION_TOOLS:
            return execution_gate
        if name in _INSPECTION_TOOLS:
            return inspection_gate
        if name in _CANCEL_TOOLS:
            return cancel_gate
        return None

    async def on_list_tools(ctx, params):
        if params is not None and getattr(params, "cursor", None) is not None:
            log.warning("[Mcp.server] op=list outcome=invalid_params")
            raise MCPError(types.INVALID_PARAMS, "Invalid params")
        return types.ListToolsResult(tools=list(tools))

    async def on_call_tool(ctx, params):
        if (
            getattr(params, "input_responses", None) is not None
            or getattr(params, "request_state", None) is not None
        ):
            log.warning("[Mcp.server] op=call outcome=continuation_refused")
            return _call_tool_result(error_result("invalid_request"))
        name = params.name
        gate = gate_for(name)
        if gate is not None:
            try:
                gate.acquire_nowait()
            except anyio.WouldBlock:
                log.warning("[Mcp.server] op=%s outcome=busy", name)
                return _call_tool_result(error_result("busy"))
        try:
            outcome = await anyio.to_thread.run_sync(
                registry.dispatch,
                name,
                params.arguments,
                abandon_on_cancel=False,
            )
        except Exception:  # noqa: BLE001 - fixed failure, no raw details
            log.warning("[Mcp.server] op=%s outcome=unexpected_failure", name)
            return _call_tool_result(error_result("operation_failed"))
        finally:
            if gate is not None:
                gate.release()
        return _call_tool_result(outcome)

    return Server(
        "lean-weave",
        version=_package_version(),
        on_list_tools=on_list_tools,
        on_call_tool=on_call_tool,
    )


async def _serve(service: object, grants: frozenset[str]) -> None:
    try:
        async with open_transport() as (stdin, stdout, state):
            async with stdio_server(stdin=stdin, stdout=stdout) as (
                read_stream,
                write_stream,
            ):
                requests = BoundedRequestStream(read_stream, state)
                writer = SanitizingWriteStream(write_stream, requests)
                server = build_server(service, grants)
                log.info("[Mcp.server] outcome=ready")
                await server.run(
                    requests,
                    writer,
                    server.create_initialization_options(),
                )
    except* TransportClosed as group:
        for exc in group.exceptions:
            code = getattr(exc, "code", "transport_closed")
            log.warning("[Mcp.server] outcome=closed code=%s", code)
    finally:
        log.info("[Mcp.server] outcome=stopped")


def run_stdio(service: object, grants: frozenset[str]) -> None:
    """Run the bounded stdio server until EOF or a fixed transport failure."""

    anyio.run(_serve, service, grants)


__all__ = ["build_server", "run_stdio"]
