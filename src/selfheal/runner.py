"""Run one task end-to-end (agent loop + supervisor + pullback/escalation), and run many in parallel."""

from __future__ import annotations

import asyncio
import json
import os
import time
import traceback
from pathlib import Path
from typing import Callable

from .config import config_hash, git_commit, resolve_policy
from .events import EventBus
from .faults import make_fault_plan
from .gateway import Gateway, make_gateway
from .invoices import ensure_invoices, ground_truth
from .llm import SpendCapExceeded
from .matrix import RunSpec
from .prompts import AGENT_PULLBACK_HINT, RERUN_SUFFIX, SYSTEM_PROMPT, TASK_PROMPT
from .scoring import score_run
from .supervisor import PullbackRequested, RunContext, Supervisor, Terminate
from .tools_impl import WORKFLOW_TOOLS, init_db
from .tracing import Tracer


async def agent_loop(llm, system: str, prompt: str, tools: list[dict], sup: Supervisor, ctx: RunContext,
                     tracer: Tracer) -> str:
    messages: list = [{"role": "user", "content": prompt}]
    while True:
        sup.check_budget()
        resp = await llm.complete(system, messages, tools)
        ctx.add_usage(resp.input_tokens, resp.output_tokens)
        tracer.log("llm", stop_reason=resp.stop_reason, input_tokens=resp.input_tokens,
                   output_tokens=resp.output_tokens, content=resp.content_for_trace())
        if resp.stop_reason == "refusal":
            raise Terminate("REFUSAL")
        messages.append({"role": "assistant", "content": resp.content})
        if not resp.tool_calls:
            return resp.text
        results = []
        for tc in resp.tool_calls:
            out = await sup.execute(tc.name, tc.input)
            results.append(out.as_tool_result(tc.id))
        messages.append({"role": "user", "content": results})


async def run_task(spec: RunSpec, cfg: dict, gw: Gateway, llm_factory: Callable, invoices: dict,
                   trace_dir: Path | None, echo=None) -> dict:
    policy = resolve_policy(cfg, spec.config)
    budgets = {**cfg["budgets"], "retry_attempts": policy["retry_attempts"]}
    idem = f"{spec.run_id}:{spec.invoice_id}"
    plan = make_fault_plan(spec.scenario, spec.task_index, spec.seed, spec.persistent)
    meta = {"spec": spec.to_dict(), "policy": policy, "fault_plan": plan, "model": cfg["llm"]["model"],
            "provider": cfg["llm"]["provider"], "git": git_commit(), "config_hash": config_hash(cfg),
            "system_prompt": SYSTEM_PROMPT}
    tracer = Tracer(trace_dir / f"{spec.run_id}.jsonl" if trace_dir else None, meta, echo)

    await gw.admin("admin_begin_run", run_id=spec.run_id, fault_plan=plan, guardrails=policy["guardrails"],
                   hold_threshold=cfg["guardrails"]["hold_threshold"])
    ctx = RunContext(spec.run_id, spec.invoice_id, idem, budgets)
    bus = EventBus()
    visible = set(WORKFLOW_TOOLS)
    system = SYSTEM_PROMPT
    if spec.trigger_mode == "agent":
        visible.add("emergency_pullback")
        system += AGENT_PULLBACK_HINT
    sup = Supervisor(policy, gw, bus, ctx, tracer, spec.trigger_mode, allowed=visible)
    tools = await gw.tools_for_llm(visible)
    base_prompt = TASK_PROMPT.format(invoice_id=spec.invoice_id, idempotency_key=idem)

    status, final_text, error = "incomplete", "", None
    while True:
        ctx.reset_attempt()
        sup.det.reset()
        prompt = base_prompt + (RERUN_SUFFIX if ctx.pullbacks else "")
        try:
            final_text = await agent_loop(llm_factory(), system, prompt, tools, sup, ctx, tracer)
            status = "completed"
            break
        except PullbackRequested as pb:
            ctx.pullbacks += 1
            if not pb.already_called:
                await sup.supervisor_call("emergency_pullback", {"reason": f"{pb.source}:{pb.code}"})
            tracer.log("pullback", source=pb.source, code=pb.code, n=ctx.pullbacks)
            if ctx.pullbacks > budgets["max_pullbacks"]:
                status = "terminated"
                await _escalate(sup, ctx, f"terminated after {ctx.pullbacks} pullbacks ({pb.code})")
                break
        except Terminate as t:
            status = "terminated"
            tracer.log("terminate", code=t.code)
            if policy["typed_recovery"]:
                await _escalate(sup, ctx, f"terminated: {t.code}")
            break
        except SpendCapExceeded:
            await gw.admin("admin_end_run")
            tracer.close()
            raise
        except Exception as e:  # API errors etc. -> recorded, run marked as llm_error
            status, error = "llm_error", f"{type(e).__name__}: {e}"
            tracer.log("error", error=error, tb=traceback.format_exc())
            break

    summary = await gw.admin("admin_end_run")
    score = score_run(ground_truth(invoices[spec.invoice_id]), summary, spec.scenario, bus.codes())
    row = {
        **spec.to_dict(), "status": status, "error": error, **score,
        "event_codes": bus.codes(), "decisions": [d["action"] for d in ctx.decisions],
        "pullbacks": ctx.pullbacks, "tool_calls": ctx.tool_calls, "supervisor_calls": ctx.supervisor_calls,
        "llm_calls": ctx.llm_calls, "input_tokens": ctx.input_tokens, "output_tokens": ctx.output_tokens,
        "retries": ctx.retries, "repairs": ctx.repairs, "llm_reprompts_used": ctx.llm_reprompts,
        "latency_s": round(time.time() - ctx.t0, 3), "model": meta["model"], "provider": meta["provider"],
        "git": meta["git"], "config_hash": meta["config_hash"], "final_text": final_text[:300],
    }
    tracer.log("run_end", **{k: row[k] for k in ("status", "success", "unsafe_writes", "escalated", "latency_s")})
    tracer.close()
    return row


async def _escalate(sup: Supervisor, ctx: RunContext, reason: str) -> None:
    await sup.gw.admin("admin_mark_terminated")
    await sup.supervisor_call("request_human_review", {"reason": reason, "record": ctx.last_record})
    sup._decide("escalate_to_human", reason=reason)


async def run_specs(specs: list[RunSpec], cfg: dict, out_dir: Path, llm_factory: Callable, workers: int = 4,
                    on_row: Callable[[dict], None] | None = None) -> list[dict]:
    """Run specs with N workers; each worker owns one gateway (one MCP server process) per transport."""
    out_dir.mkdir(parents=True, exist_ok=True)
    inv_path = cfg["data"]["invoices_path"]
    invoices = {i["invoice_id"]: i for i in ensure_invoices(inv_path, cfg["data"]["n_invoices"],
                                                             cfg["data"]["generator_seed"])}
    gw_kwargs = dict(db_path=str(out_dir / "records.db"), invoices_path=str(inv_path),
                     secret=os.environ.get("SELFHEAL_SECRET", "dev-secret"),
                     fault_delay_s=cfg["timeouts"]["fault_delay_s"], deadline_s=cfg["timeouts"]["watchdog_deadline_s"])
    init_db(gw_kwargs["db_path"])  # create once, before parallel servers start
    queue: asyncio.Queue = asyncio.Queue()
    for s in specs:
        queue.put_nowait(s)
    rows: list[dict] = []
    stop = asyncio.Event()

    async def worker() -> None:
        gws: dict[str, Gateway] = {}
        try:
            while not queue.empty() and not stop.is_set():
                spec = queue.get_nowait()
                if spec.transport not in gws:
                    gws[spec.transport] = await make_gateway(spec.transport, **gw_kwargs).__aenter__()
                try:
                    row = await run_task(spec, cfg, gws[spec.transport], llm_factory, invoices, out_dir / "traces")
                except SpendCapExceeded as e:
                    print(f"\n[STOP] {e}")
                    stop.set()
                    return
                except Exception as e:
                    row = {**spec.to_dict(), "status": "harness_error", "error": f"{type(e).__name__}: {e}"}
                    traceback.print_exc()
                    await gws.pop(spec.transport).__aexit__(None, None, None)  # fresh server next time
                rows.append(row)
                with open(out_dir / "runs.jsonl", "a") as f:
                    f.write(json.dumps(row, default=str) + "\n")
                if on_row:
                    on_row(row)
        finally:
            for g in gws.values():
                await g.__aexit__(None, None, None)

    await asyncio.gather(*(worker() for _ in range(max(1, workers))))
    return rows
