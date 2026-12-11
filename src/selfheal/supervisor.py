"""Deterministic supervisor: sits between the agent and the tools, classifies each tool result into typed
events (recorded on the EventBus for tracing; nothing else subscribes), and maps each event code to a
bounded recovery action in the same call path. The agent never decides when to pull back (unless the
trigger mode is `agent`, which is the comparison condition for RQ ii).

Policy knobs (experiments/config.yaml -> policies):
  retry_attempts, retry_on (all | detected | typed), detectors, typed_recovery, llm_repair, pullback
Recovery map for typed_recovery (config C):
  TIMEOUT          -> exponential backoff retry
  PARSE            -> retry the call (deterministic), then one LLM re-prompt
  SCHEMA           -> deterministic repair of the record, then one LLM re-prompt
  CONSIST          -> restore the trusted checkpoint (a record that already passed validation) and hand it back
  ARITH            -> no trusted record exists yet, so re-read the source; the LLM re-extracts once
  BUDGET / NO_PROGRESS -> emergency pullback, triggered by this supervisor (trigger mode label "external")
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field

from .events import Detectors, Event, EventBus
from .gateway import Gateway, ToolOutcome
from .repair import deterministic_repair


class PullbackRequested(Exception):
    def __init__(self, source: str, code: str, already_called: bool = False):
        super().__init__(f"{source}:{code}")
        self.source, self.code, self.already_called = source, code, already_called


class Terminate(Exception):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass
class RunContext:
    run_id: str
    invoice_id: str
    idempotency_key: str
    budgets: dict
    t0: float = field(default_factory=time.time)
    # per-attempt counters (reset after a pullback re-run)
    attempt_tool_calls: int = 0
    attempt_tokens: int = 0
    llm_reprompts: int = 0
    reextracts: int = 0
    # run totals
    tool_calls: int = 0
    supervisor_calls: int = 0
    llm_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    retries: int = 0
    repairs: int = 0
    pullbacks: int = 0
    last_record: dict | None = None
    decisions: list = field(default_factory=list)

    def reset_attempt(self) -> None:
        self.attempt_tool_calls = self.attempt_tokens = self.llm_reprompts = self.reextracts = 0

    def add_usage(self, tin: int, tout: int) -> None:
        self.llm_calls += 1
        self.input_tokens += tin
        self.output_tokens += tout
        self.attempt_tokens += tin + tout


class Supervisor:
    RETRYABLE = {"TIMEOUT", "PARSE"}

    def __init__(self, policy: dict, gw: Gateway, bus: EventBus, ctx: RunContext, tracer, trigger_mode: str,
                 allowed: set[str] | None = None):
        self.p, self.gw, self.bus, self.ctx, self.tracer = policy, gw, bus, ctx, tracer
        self.trigger_mode = trigger_mode
        self.allowed = allowed  # tools the LLM may call this run; anything else is refused
        self.det = Detectors(ctx.budgets["no_progress_window"])

    # ---------------- helpers ----------------
    def _decide(self, action: str, **why) -> None:
        d = {"action": action, "step": self.ctx.tool_calls, **why}
        self.ctx.decisions.append(d)
        self.tracer.log("decision", **d)

    def _publish(self, evs: list[Event]) -> None:
        for e in evs:
            self.bus.publish(e)
            self.tracer.log("event", code=e.code, source=e.source, detail=e.detail, step=e.step)

    def _escalate_trigger(self, code: str) -> None:
        """Soft trigger (retry cap / NO_PROGRESS). External mode pulls back now; in `none` and `agent` modes the
        error goes back to the agent, and only the budget (check_budget) terminates the run."""
        if self.trigger_mode == "external":
            self._decide("emergency_pullback", code=code)
            raise PullbackRequested("external", code)

    def check_budget(self) -> None:
        """Called before each LLM call. Tool-call and token counters are per attempt (reset after a pullback);
        wall-clock is measured from run start (t0 is never reset), so it is a run-wide limit. Tokens are
        checked before a completion, so the last completion can overshoot the token budget."""
        b, c = self.ctx.budgets, self.ctx
        over = (c.attempt_tool_calls >= b["max_tool_calls"] or c.attempt_tokens >= b["max_tokens"]
                or time.time() - c.t0 >= b["max_wall_s"])
        if not over:
            return
        self._publish([Event("BUDGET", "monitor", "per-attempt tool-call/token/wall-clock budget exhausted",
                             c.tool_calls)])
        if self.trigger_mode == "external":
            self._decide("emergency_pullback", code="BUDGET")
            raise PullbackRequested("external", "BUDGET")
        raise Terminate("BUDGET")

    async def supervisor_call(self, name: str, args: dict) -> ToolOutcome:
        self.ctx.supervisor_calls += 1
        out = await self.gw.call(name, args)
        self.tracer.log("supervisor_tool_call", args=args, **out.summary())
        return out

    # ---------------- main entry ----------------
    async def execute(self, name: str, args: dict) -> ToolOutcome:
        c, p = self.ctx, self.p
        if self.allowed is not None and name not in self.allowed:
            c.tool_calls += 1
            self.tracer.log("refused_tool_call", name=name)
            return ToolOutcome(name, args, False, "", None, "UNKNOWN_TOOL", f"tool {name!r} is not available")
        if name == "emergency_pullback":  # agent-invoked pullback (trigger_mode == agent)
            out = await self.gw.call(name, args)
            c.tool_calls += 1
            self.tracer.log("tool_call", args=args, **out.summary())
            self._decide("emergency_pullback", code="AGENT", reason=args.get("reason", ""))
            raise PullbackRequested("agent", "AGENT", already_called=True)

        attempt, repaired = 0, False
        while True:
            attempt += 1
            self.check_budget()
            c.tool_calls += 1
            c.attempt_tool_calls += 1
            out = await self.gw.call(name, args)
            self.tracer.log("tool_call", args=args, attempt=attempt, **out.summary(),
                            error_message=out.error_message, details=out.details)
            if name in ("validate_invoice", "write_record") and isinstance(args.get("record"), dict):
                c.last_record = args["record"]

            code = None
            if p["detectors"]:
                evs = self.det.inspect(out, c.tool_calls)
                self._publish(evs)
                code = EventBus.top(evs)
                if any(e.code == "NO_PROGRESS" for e in evs) and p["typed_recovery"]:
                    self._escalate_trigger("NO_PROGRESS")

            if out.ok:
                if name == "validate_invoice" and p["typed_recovery"]:
                    # trusted checkpoint is saved only after validation passes
                    await self.supervisor_call("save_checkpoint", {"label": "trusted", "data": {
                        "record": args.get("record"), "validation_token": out.data.get("validation_token")}})
                return out

            # ---------- A / B / B_detectors: failure-agnostic or detector-gated fixed retries ----------
            if not p["typed_recovery"]:
                if p["retry_on"] == "all":
                    retryable = True
                else:  # "detected": only codes the detectors classify as transient
                    retryable = code in self.RETRYABLE
                if attempt < p["retry_attempts"] and retryable:
                    c.retries += 1
                    self._decide("retry", code=out.error_code, attempt=attempt)
                    await asyncio.sleep(c.budgets["backoff_s"])
                    continue
                return out

            # ---------- C: failure-type-aware recovery ----------
            if attempt >= p["retry_attempts"]:
                self._publish([Event("BUDGET", "monitor", f"retry cap reached on {name}", c.tool_calls)])
                self._escalate_trigger("BUDGET")
                return out

            if code == "TIMEOUT":
                c.retries += 1
                delay = c.budgets["backoff_s"] * 2 ** (attempt - 1)
                self._decide("backoff_retry", code=code, delay_s=delay)
                await asyncio.sleep(delay)
                continue

            if code == "PARSE":
                if attempt == 1:
                    c.retries += 1
                    self._decide("retry_call", code=code)
                    continue
                return self._llm_reprompt(out, "The tool response was malformed. Call the same tool again "
                                               "with the same arguments.")

            if code == "SCHEMA" and isinstance(args.get("record"), dict) and not repaired:
                fixed = deterministic_repair(args["record"])
                if fixed != args["record"]:
                    repaired = True
                    c.repairs += 1
                    args = {**args, "record": fixed}
                    await self.gw.admin("admin_mark_repaired")
                    self._decide("deterministic_repair", code=code)
                    continue
            if code == "SCHEMA":
                return self._llm_reprompt(out, "Fix the record so it matches the schema in the error details, "
                                               "then call validate_invoice again.")

            if code in ("ARITH", "CONSIST"):
                if c.reextracts >= 1:
                    return out
                c.reextracts += 1
                restored = await self.supervisor_call("restore_checkpoint", {"label": "trusted"})
                trusted = ((restored.data or {}).get("data") or {}).get("record") if restored.ok else None
                if code == "CONSIST" and trusted:
                    # The record contradicts one that already passed validation: go back to the checkpoint.
                    await self.gw.admin("admin_mark_repaired")  # a substituted record is always held for review
                    self._decide("restore_checkpoint", code=code)
                    out.recovery = {"action": "restore_checkpoint",
                                    "instruction": "This record conflicts with the record that already passed "
                                                   "validation (the trusted checkpoint). Discard it, call "
                                                   "validate_invoice with the trusted record below exactly as "
                                                   "given, then write it.",
                                    "trusted_record": trusted}
                    return out
                # ARITH, or no checkpoint yet: nothing trusted to restore, so re-read the source instead.
                fresh = await self.supervisor_call("read_invoice", {"invoice_id": c.invoice_id})
                self._decide("restore_and_reextract", code=code, reread_ok=fresh.ok)
                if fresh.ok:
                    out.recovery = {"action": "re_extract",
                                    "instruction": "The source was re-read. Re-extract the record from this "
                                                   "document exactly as written and call validate_invoice again.",
                                    "document": fresh.data.get("document")}
                return out

            return out  # other codes (UNVALIDATED, NOT_FOUND, TRANSPORT, ...) go to the agent as-is

    def _llm_reprompt(self, out: ToolOutcome, instruction: str) -> ToolOutcome:
        c = self.ctx
        if self.p["llm_repair"] and c.llm_reprompts < c.budgets["max_llm_reprompts"]:
            c.llm_reprompts += 1
            out.recovery = {"action": "llm_repair", "instruction": instruction}
            self._decide("llm_reprompt", code=out.error_code)
        else:
            self._decide("no_llm_repair_available", code=out.error_code)
        return out
