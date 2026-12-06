"""LLM clients: Anthropic (real) and Mock (offline, scripted; for tests and free dry runs only).

Spend is hard-capped by SpendGuard, persisted per results directory.
"""

from __future__ import annotations

import itertools
import json
import re
import threading
from dataclasses import dataclass, field
from pathlib import Path

from .invoices import parse_document


class SpendCapExceeded(RuntimeError):
    pass


class SpendGuard:
    def __init__(self, path: str | Path | None, max_usd: float, prices: dict, model: str):
        self.path = Path(path) if path else None
        self.max_usd = max_usd
        p = prices.get(model)
        if p is None:
            raise ValueError(f"no price for model {model!r} in config llm.price_per_mtok")
        self.p_in, self.p_out = p["input"] / 1e6, p["output"] / 1e6
        self._lock = threading.Lock()
        self.state = {"input_tokens": 0, "output_tokens": 0, "usd": 0.0}
        if self.path and self.path.exists():
            self.state = json.loads(self.path.read_text())

    def check(self) -> None:
        if self.state["usd"] >= self.max_usd:
            raise SpendCapExceeded(f"spend cap reached: ${self.state['usd']:.2f} >= ${self.max_usd:.2f}")

    def add(self, tin: int, tout: int) -> None:
        with self._lock:
            self.state["input_tokens"] += tin
            self.state["output_tokens"] += tout
            self.state["usd"] = round(self.state["input_tokens"] * self.p_in + self.state["output_tokens"] * self.p_out, 6)
            if self.path:
                self.path.write_text(json.dumps(self.state))


@dataclass
class ToolCall:
    id: str
    name: str
    input: dict


@dataclass
class LLMResponse:
    content: list                 # append back verbatim as the assistant turn
    tool_calls: list[ToolCall] = field(default_factory=list)
    text: str = ""
    stop_reason: str = ""
    input_tokens: int = 0
    output_tokens: int = 0

    def content_for_trace(self) -> list:
        return [b.model_dump(mode="json") if hasattr(b, "model_dump") else b for b in self.content]


class AnthropicLLM:
    provider = "anthropic"

    def __init__(self, model: str, max_tokens: int, effort: str | None, spend: SpendGuard):
        import anthropic

        self.client = anthropic.AsyncAnthropic(max_retries=5)
        self.model, self.max_tokens, self.effort, self.spend = model, max_tokens, effort, spend

    async def complete(self, system: str, messages: list, tools: list[dict]) -> LLMResponse:
        self.spend.check()
        kwargs = dict(model=self.model, max_tokens=self.max_tokens, system=system, tools=tools, messages=messages)
        if self.effort:
            kwargs["output_config"] = {"effort": self.effort}
        resp = await self.client.messages.create(**kwargs)
        self.spend.add(resp.usage.input_tokens, resp.usage.output_tokens)
        return LLMResponse(
            content=resp.content,
            tool_calls=[ToolCall(b.id, b.name, dict(b.input)) for b in resp.content if b.type == "tool_use"],
            text="".join(b.text for b in resp.content if b.type == "text"),
            stop_reason=resp.stop_reason or "",
            input_tokens=resp.usage.input_tokens,
            output_tokens=resp.usage.output_tokens,
        )


class MockLLM:
    """A deterministic stand-in agent. It follows the workflow, retries a failed tool once, re-reads after
    arithmetic errors, honours supervisor `recovery` guidance, and calls emergency_pullback (if visible) after
    3 consecutive errors. It exists so the full pipeline can be tested without API cost. Do NOT report its numbers."""

    provider = "mock"
    _ids = itertools.count(1)

    def __init__(self):
        self.consecutive_errors = 0
        self.retried: set[str] = set()
        self.reread_after_arith = False

    @staticmethod
    def _use(name: str, inp: dict) -> dict:
        return {"type": "tool_use", "id": f"toolu_mock_{next(MockLLM._ids)}", "name": name, "input": inp}

    def _resp(self, blocks: list, messages: list) -> LLMResponse:
        tin = sum(len(json.dumps(m, default=str)) for m in messages) // 4 + 900
        tout = len(json.dumps(blocks)) // 4
        calls = [ToolCall(b["id"], b["name"], b["input"]) for b in blocks if b["type"] == "tool_use"]
        text = "".join(b.get("text", "") for b in blocks if b["type"] == "text")
        return LLMResponse(blocks, calls, text, "tool_use" if calls else "end_turn", tin, tout)

    async def complete(self, system: str, messages: list, tools: list[dict]) -> LLMResponse:
        names = {t["name"] for t in tools}
        first = messages[0]["content"]
        inv_id = re.search(r"INV-\d{4}", first).group(0)
        idem = re.search(r'idempotency_key "([^"]+)"', first).group(1)
        last = messages[-1]
        if isinstance(last["content"], str):
            return self._resp([self._use("read_invoice", {"invoice_id": inv_id})], messages)

        # find the call that produced the latest tool_result
        prev_calls = {b["id"] if isinstance(b, dict) else b.id: b for b in messages[-2]["content"]
                      if (b["type"] if isinstance(b, dict) else b.type) == "tool_use"}
        res = last["content"][-1]
        call = prev_calls[res["tool_use_id"]]
        cname, cinput = call["name"], call["input"]
        try:
            body = json.loads(res["content"])
        except Exception:
            body = {}

        if res.get("is_error"):
            self.consecutive_errors += 1
            code = body.get("error", {}).get("code")
            rec = body.get("recovery", {})
            if self.consecutive_errors >= 3 and "emergency_pullback" in names:
                self.consecutive_errors = 0
                return self._resp([self._use("emergency_pullback", {"reason": f"repeated {code}"})], messages)
            if rec.get("trusted_record"):
                return self._resp([self._use("validate_invoice", {"record": rec["trusted_record"]})], messages)
            if rec.get("document"):
                return self._resp([self._use("validate_invoice", {"record": parse_document(rec["document"])})], messages)
            if code in ("ARITH", "CONSIST") and not self.reread_after_arith:
                self.reread_after_arith = True
                return self._resp([self._use("read_invoice", {"invoice_id": inv_id})], messages)
            key = f"{cname}:{code}"
            if key not in self.retried:
                self.retried.add(key)
                return self._resp([self._use(cname, cinput)], messages)
            return self._resp([{"type": "text", "text": f"Unable to complete: {cname} failed with {code}."}], messages)

        self.consecutive_errors = 0
        if cname == "read_invoice":
            return self._resp([self._use("validate_invoice", {"record": parse_document(body["document"])})], messages)
        if cname == "validate_invoice":
            return self._resp([self._use("write_record", {"record": cinput["record"],
                                                          "validation_token": body["validation_token"],
                                                          "idempotency_key": idem})], messages)
        return self._resp([{"type": "text", "text": f"Done: {inv_id} {body.get('status')}."}], messages)
