"""Preflight: verify everything needed to run experiments and the demo.

  uv run python scripts/preflight.py          # offline checks (free)
  uv run python scripts/preflight.py --live   # + one real fault-free run with the configured model
"""

from __future__ import annotations

import argparse
import asyncio
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from rich.console import Console

console = Console()
FAILS = []


def check(name: str, ok: bool, detail: str = "", fatal: bool = True) -> bool:
    mark = "[green]PASS[/]" if ok else ("[red]FAIL[/]" if fatal else "[yellow]WARN[/]")
    console.print(f"{mark}  {name}  [dim]{detail}[/]")
    if not ok and fatal:
        FAILS.append(name)
    return ok


async def main(live: bool) -> None:
    from selfheal.config import ROOT, git_commit, load_config
    from selfheal.gateway import make_gateway
    from selfheal.invoices import ensure_invoices
    from selfheal.llm import AnthropicLLM, MockLLM, SpendGuard
    from selfheal.matrix import RunSpec, build_runs
    from selfheal.runner import run_task

    check("python >= 3.11", sys.version_info >= (3, 11), sys.version.split()[0])
    cfg = load_config()
    check("config loads", True, f"model={cfg['llm']['model']} runs(all)={len(build_runs(cfg, 'all'))}")
    invs = {i["invoice_id"]: i for i in ensure_invoices(ROOT / cfg["data"]["invoices_path"])}
    check("invoice data", len(invs) == cfg["data"]["n_invoices"], f"{len(invs)} invoices")
    check("git repo (commit logged in traces)", git_commit() != "nogit", git_commit(), fatal=False)

    has_key = bool(os.getenv("ANTHROPIC_API_KEY")) and "replace-me" not in os.getenv("ANTHROPIC_API_KEY", "")
    if not has_key and shutil.which("ant"):
        st = subprocess.run(["ant", "auth", "status"], capture_output=True, text=True)
        has_key = st.returncode == 0 and "no active" not in (st.stdout + st.stderr).lower()
    check("Anthropic credentials (.env ANTHROPIC_API_KEY or `ant auth login`)", has_key,
          "needed only for real runs", fatal=live)

    tmp = Path(tempfile.mkdtemp(prefix="selfheal-preflight-"))
    kw = dict(db_path=str(tmp / "records.db"), invoices_path=str(ROOT / cfg["data"]["invoices_path"]),
              secret="preflight", fault_delay_s=cfg["timeouts"]["fault_delay_s"],
              deadline_s=cfg["timeouts"]["watchdog_deadline_s"])
    try:
        async with make_gateway("mcp", **kw) as gw:
            tools = await gw.tools_for_llm({"read_invoice", "validate_invoice", "write_record", "emergency_pullback"})
            check("MCP server starts + lists tools", len(tools) == 4, ", ".join(t["name"] for t in tools))
            for scen in ("fault_free", "timeout", "malformed_json", "inconsistent"):
                row = await run_task(RunSpec("preflight", "C", scen, 1, 0, "external", False, "mcp"),
                                     cfg, gw, MockLLM, invs, tmp / "traces")
                check(f"mock end-to-end over MCP: {scen}", row["success"],
                      f"status={row['status']} events={row['event_codes']} {row['latency_s']}s")
            if live:
                llm = cfg["llm"]
                client = AnthropicLLM(llm["model"], llm["max_tokens"], llm.get("effort"),
                                      SpendGuard(None, 1.0, llm["price_per_mtok"], llm["model"]))
                row = await run_task(RunSpec("preflight", "C", "fault_free", 1, 0, "external", False, "mcp"),
                                     cfg, gw, lambda: client, invs, tmp / "traces")
                usd = client.spend.state["usd"]
                check(f"LIVE run with {llm['model']}", row["status"] == "completed",
                      f"success={row['success']} tokens={row['input_tokens']}+{row['output_tokens']} "
                      f"cost=${usd:.4f} latency={row['latency_s']}s error={row.get('error')}")
                if not row["success"]:
                    console.print(f"[yellow]Trace: {tmp / 'traces'}[/]")
    except Exception as e:
        check("MCP / run checks", False, f"{type(e).__name__}: {e}")

    console.rule()
    if FAILS:
        console.print(f"[red]{len(FAILS)} check(s) failed:[/] {FAILS}")
        sys.exit(1)
    console.print("[green]All checks passed.[/]")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--live", action="store_true")
    asyncio.run(main(ap.parse_args().live))
