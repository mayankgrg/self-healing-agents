"""Tool gateways: how the harness reaches the tools.

- MCPGateway: real MCP client over stdio to `python -m selfheal.mcp_server` (default).
- DirectGateway: same ToolService called in-process (used for the MCP-overhead experiment and as a
  fallback if MCP integration misbehaves).

Both apply the same watchdog deadline and normalise results into a ToolOutcome.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from contextlib import AsyncExitStack
from dataclasses import dataclass, field

from .tools_impl import ADMIN_TOOLS, ALL_TOOLS, ToolService


@dataclass
class ToolOutcome:
    name: str
    args: dict
    ok: bool
    text: str = ""
    data: dict | None = None
    error_code: str | None = None
    error_message: str = ""
    details: list = field(default_factory=list)
    latency_s: float = 0.0
    timed_out: bool = False
    recovery: dict | None = None  # guidance added by the supervisor for the LLM

    def as_tool_result(self, tool_use_id: str) -> dict:
        if self.ok:
            content = self.text
        else:
            body = {"ok": False, "error": {"code": self.error_code, "message": self.error_message}}
            if self.details:
                body["error"]["details"] = self.details
            if self.recovery:
                body["recovery"] = self.recovery
            content = json.dumps(body)
        res = {"type": "tool_result", "tool_use_id": tool_use_id, "content": content}
        if not self.ok:
            res["is_error"] = True
        return res

    def summary(self) -> dict:
        return {"name": self.name, "ok": self.ok, "code": self.error_code, "latency_s": round(self.latency_s, 4),
                "timed_out": self.timed_out}


def interpret(name: str, args: dict, text: str, is_error: bool, latency: float) -> ToolOutcome:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as e:
        return ToolOutcome(name, args, False, text, None, "PARSE", f"tool returned malformed JSON ({e.msg})",
                           latency_s=latency)
    if is_error or not isinstance(data, dict):
        return ToolOutcome(name, args, False, text, None, "TOOL_EXCEPTION", text[:500], latency_s=latency)
    if not data.get("ok"):
        e = data.get("error", {})
        return ToolOutcome(name, args, False, text, data, e.get("code", "UNKNOWN"), e.get("message", ""),
                           e.get("details", []), latency)
    return ToolOutcome(name, args, True, text, data, latency_s=latency)


class Gateway:
    transport = "base"

    def __init__(self, deadline_s: float = 1.0):
        self.deadline_s = deadline_s
        self._tools = None

    async def _list_tools(self):  # -> list[mcp.types.Tool]
        raise NotImplementedError

    async def _raw_call(self, name: str, args: dict) -> tuple[str, bool]:
        raise NotImplementedError

    async def tools_for_llm(self, visible: set[str]) -> list[dict]:
        if self._tools is None:
            self._tools = await self._list_tools()
        return [{"name": t.name, "description": t.description or "", "input_schema": t.input_schema}
                for t in self._tools if t.name in visible and t.name not in ADMIN_TOOLS]

    async def call(self, name: str, args: dict, deadline_s: float | None = None) -> ToolOutcome:
        deadline = deadline_s or self.deadline_s
        if name in ADMIN_TOOLS or name not in ALL_TOOLS:  # admin tools are reachable only via admin()
            return ToolOutcome(name, args, False, "", None, "UNKNOWN_TOOL", f"tool {name!r} is not available")
        t0 = time.perf_counter()
        try:
            text, is_error = await asyncio.wait_for(self._raw_call(name, args), timeout=deadline)
        except TimeoutError:
            return ToolOutcome(name, args, False, "", None, "TIMEOUT", f"no response within {deadline}s (watchdog)",
                               latency_s=time.perf_counter() - t0, timed_out=True)
        except Exception as e:
            return ToolOutcome(name, args, False, "", None, "TRANSPORT", f"{type(e).__name__}: {e}",
                               latency_s=time.perf_counter() - t0)
        return interpret(name, args, text, is_error, time.perf_counter() - t0)

    async def admin(self, name: str, **args) -> dict:
        if name not in ADMIN_TOOLS:
            raise ValueError(f"{name!r} is not an admin tool")
        text, _ = await self._raw_call(name, args)
        return json.loads(text)


class MCPGateway(Gateway):
    transport = "mcp"

    def __init__(self, env: dict, deadline_s: float = 1.0):
        super().__init__(deadline_s)
        self.env = env

    async def __aenter__(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        self._stack = AsyncExitStack()
        params = StdioServerParameters(command=sys.executable, args=["-m", "selfheal.mcp_server"],
                                       env={**os.environ, **{k: str(v) for k, v in self.env.items()}})
        read, write = await self._stack.enter_async_context(stdio_client(params))
        self.session = await self._stack.enter_async_context(ClientSession(read, write))
        try:  # a server that crashes on startup would otherwise leave us waiting forever
            await asyncio.wait_for(self.session.initialize(), timeout=30)
        except BaseException:
            await self._stack.aclose()
            raise RuntimeError("MCP server failed to start (see its stderr above)")
        return self

    async def __aexit__(self, *exc):
        await self._stack.aclose()

    async def _list_tools(self):
        return (await self.session.list_tools()).tools

    async def _raw_call(self, name: str, args: dict) -> tuple[str, bool]:
        res = await self.session.call_tool(name, args)
        text = "".join(getattr(c, "text", "") for c in res.content)
        return text, bool(getattr(res, "is_error", False))


class DirectGateway(Gateway):
    transport = "direct"

    def __init__(self, svc: ToolService, deadline_s: float = 1.0):
        super().__init__(deadline_s)
        from .mcp_server import build_server

        self.svc = svc
        self._server = build_server(svc)  # only used to expose identical tool schemas
        self._handlers = {n: getattr(svc, n) for n in ALL_TOOLS}  # explicit dispatch table, no getattr on input

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return None

    async def _list_tools(self):
        return await self._server.list_tools()

    async def _raw_call(self, name: str, args: dict) -> tuple[str, bool]:
        fn = self._handlers.get(name)
        if fn is None:
            raise ValueError(f"unknown tool {name!r}")
        return await asyncio.to_thread(fn, **args), False


def make_gateway(transport: str, *, db_path, invoices_path, secret: str, fault_delay_s: float, deadline_s: float):
    if transport == "direct":
        svc = ToolService(db_path, invoices_path, secret, fault_delay_s)
        return DirectGateway(svc, deadline_s)
    env = {"SELFHEAL_DB": db_path, "SELFHEAL_INVOICES": invoices_path, "SELFHEAL_SECRET": secret,
           "SELFHEAL_FAULT_DELAY": fault_delay_s}
    return MCPGateway(env, deadline_s)
