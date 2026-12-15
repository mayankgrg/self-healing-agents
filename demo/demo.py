"""Live CLI demo: inject a (persistent) fault, watch the external trigger fire, the supervisor pull back,
and the run escalate to the human-review queue.

  uv run python demo/demo.py --fault timeout --review              # real LLM
  uv run python demo/demo.py --fault timeout --provider mock       # offline rehearsal
  uv run python demo/demo.py --fault inconsistent --transient      # transient fault -> typed recovery succeeds
"""

from __future__ import annotations

import argparse
import asyncio
import json
import shutil
from pathlib import Path

from rich.console import Console
from rich.panel import Panel

from selfheal.config import ROOT, load_config
from selfheal.invoices import ensure_invoices
from selfheal.llm import AnthropicLLM, MockLLM, SpendGuard
from selfheal.matrix import RunSpec
from selfheal.runner import run_task

console = Console()
STYLE = {"event": "bold yellow", "decision": "bold cyan", "pullback": "bold magenta", "terminate": "bold red"}


def echo(kind: str, d: dict) -> None:
    if kind == "llm":
        calls = [b.get("name") for b in d["content"] if b.get("type") == "tool_use"]
        console.print(f"[dim]LLM[/]  → {', '.join(calls) or 'final answer'}  "
                      f"[dim]({d['input_tokens']} in / {d['output_tokens']} out tok)[/]")
    elif kind in ("tool_call", "supervisor_tool_call"):
        who = "agent" if kind == "tool_call" else "supervisor"
        status = "[green]ok[/]" if d["ok"] else f"[red]{d['code']}[/]"
        console.print(f"  tool [{who}] {d['name']:<22} {status}  [dim]{d['latency_s']:.2f}s[/]")
    elif kind == "event":
        console.print(f"  [{STYLE['event']}]EVENT {d['code']}[/] from {d['source']}: {d['detail']}")
    elif kind == "decision":
        extra = {k: v for k, v in d.items() if k not in ("action", "step")}
        console.print(f"  [{STYLE['decision']}]SUPERVISOR → {d['action']}[/] {extra}")
    elif kind == "pullback":
        console.print(Panel(f"EMERGENCY PULLBACK #{d['n']} ({d['source']} trigger, code {d['code']}): cancelled step, "
                            f"restored trusted checkpoint, discarded repair context, re-running task",
                            style=STYLE["pullback"]))
    elif kind == "terminate":
        console.print(f"[{STYLE['terminate']}]TERMINATED: {d['code']}[/]")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fault", default="timeout", choices=["fault_free", "timeout", "malformed_json", "inconsistent"])
    ap.add_argument("--transient", action="store_true", help="fault only on first call (default: persistent)")
    ap.add_argument("--task", type=int, default=2, help="invoice index (0-based)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--trigger", default="external", choices=["external", "agent", "none"])
    ap.add_argument("--provider", choices=["anthropic", "mock"], default=None)
    ap.add_argument("--out", default="results/demo")
    ap.add_argument("--review", action="store_true", help="open the review queue after the run")
    ap.add_argument("--recording", action="store_true",
                    help="label the output as a backup recording (the course requires recordings to be labelled)")
    a = ap.parse_args()

    if a.recording:
        import datetime

        label = (f"BACKUP RECORDING · recorded {datetime.date.today():%B %d, %Y} · "
                 "not a live run")
        console.print(Panel(label, style="bold white on red", expand=True))

    cfg = load_config()
    if a.provider:
        cfg["llm"]["provider"] = a.provider
    out = Path(a.out)
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)

    invs = {i["invoice_id"]: i for i in ensure_invoices(cfg["data"]["invoices_path"])}
    spec = RunSpec("demo", "C", a.fault, a.task, a.seed, a.trigger, not a.transient, "mcp")
    llm = cfg["llm"]
    if llm["provider"] == "mock":
        factory = MockLLM
    else:
        shared = AnthropicLLM(llm["model"], llm["max_tokens"], llm.get("effort"),
                              SpendGuard(out / "spend.json", llm["max_usd"], llm["price_per_mtok"], llm["model"]))
        factory = lambda: shared  # noqa: E731

    console.print(Panel(f"Invoice {spec.invoice_id} | fault: {a.fault} ({'transient' if a.transient else 'persistent'}) "
                        f"| config C | trigger: {a.trigger} | model: {llm['model']} ({llm['provider']})",
                        title="Self-Healing Agent demo"))

    async def go():
        from selfheal.gateway import make_gateway
        import os

        gw = make_gateway("mcp", db_path=str(out / "records.db"), invoices_path=cfg["data"]["invoices_path"],
                          secret=os.environ.get("SELFHEAL_SECRET", "dev-secret"),
                          fault_delay_s=cfg["timeouts"]["fault_delay_s"],
                          deadline_s=cfg["timeouts"]["watchdog_deadline_s"])
        async with gw:
            return await run_task(spec, cfg, gw, factory, invs, out / "traces", echo=echo)

    row = asyncio.run(go())
    keys = ["status", "success", "unsafe_writes", "escalated", "pullbacks", "trigger_delay_calls",
            "tool_calls", "input_tokens", "output_tokens", "latency_s"]
    console.print(Panel(json.dumps({k: row[k] for k in keys}, indent=2), title="Run result"))
    (out / "demo_result.json").write_text(json.dumps(row, indent=2, default=str))
    if row["status"] == "llm_error":
        console.print(Panel(f"{row.get('error')}\n\nThe model API could not be used. Check the network and "
                            "ANTHROPIC_API_KEY, or run the offline rehearsal: make demo-mock",
                            title="Model API error", style="bold red"))
        raise SystemExit(1)

    if a.review:
        from selfheal import review_cli

        con = review_cli._con(str(out / "records.db"))
        review_cli.interactive(con, out / "traces")
    else:
        console.print(f"Review queue: uv run selfheal-review --db {out}/records.db")
    if a.recording:
        console.print(Panel(label, style="bold white on red", expand=True))


if __name__ == "__main__":
    main()
