"""Run an experiment from experiments/config.yaml.

Examples:
  uv run python experiments/run_matrix.py --experiment all --dry-run
  uv run python experiments/run_matrix.py --experiment core --provider mock --limit 24 --out results/smoke
  uv run python experiments/run_matrix.py --experiment core --out results/main --workers 4 --resume
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from collections import Counter
from pathlib import Path

from rich.console import Console
from rich.progress import BarColumn, MofNCompleteColumn, Progress, TextColumn, TimeElapsedColumn
from rich.table import Table

from selfheal.config import ROOT, load_config
from selfheal.llm import AnthropicLLM, MockLLM, SpendGuard
from selfheal.matrix import build_runs
from selfheal.runner import run_specs

console = Console()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "experiments" / "config.yaml"))
    ap.add_argument("--experiment", default="core",
                    help="core | trigger_source | ablation_no_llm_repair | ablation_b_detectors | mcp_overhead | all")
    ap.add_argument("--provider", choices=["anthropic", "mock"], default=None, help="override llm.provider")
    ap.add_argument("--out", default="results/main")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=None, help="only the first N runs (spread across configs)")
    ap.add_argument("--tasks", default=None, help="comma-separated task indices to keep, e.g. 1,2,7 (pilot)")
    ap.add_argument("--seeds", default=None, help="comma-separated seeds to keep, e.g. 0")
    ap.add_argument("--resume", action="store_true", help="skip run_ids already in <out>/runs.jsonl")
    ap.add_argument("--dry-run", action="store_true", help="print run counts and cost estimate, run nothing")
    a = ap.parse_args()

    cfg = load_config(a.config)
    if a.provider:
        cfg["llm"]["provider"] = a.provider
    specs = build_runs(cfg, a.experiment)
    if a.tasks:
        keep = {int(x) for x in a.tasks.split(",")}
        specs = [s for s in specs if s.task_index in keep]
    if a.seeds:
        keep = {int(x) for x in a.seeds.split(",")}
        specs = [s for s in specs if s.seed in keep]

    if a.dry_run:
        _print_plan(cfg, specs)
        return

    out = Path(a.out)
    if a.resume and (out / "runs.jsonl").exists():
        done = {json.loads(l)["run_id"] for l in (out / "runs.jsonl").read_text().splitlines() if l.strip()
                if json.loads(l).get("status") not in ("harness_error", "llm_error")}
        specs = [s for s in specs if s.run_id not in done]
        console.print(f"[dim]resume: {len(done)} runs already done[/]")
    if a.limit:
        # interleave so a small limit still covers every config/scenario
        specs = sorted(specs, key=lambda s: (s.task_index, s.seed))[: a.limit]
    if not specs:
        console.print("Nothing to run.")
        return

    llm_cfg = cfg["llm"]
    if llm_cfg["provider"] == "mock":
        factory = MockLLM
    else:
        spend = SpendGuard(out / "spend.json", llm_cfg["max_usd"], llm_cfg["price_per_mtok"], llm_cfg["model"])
        out.mkdir(parents=True, exist_ok=True)
        shared = AnthropicLLM(llm_cfg["model"], llm_cfg["max_tokens"], llm_cfg.get("effort"), spend)
        factory = lambda: shared  # noqa: E731  (stateless client shared by all runs)
    (out).mkdir(parents=True, exist_ok=True)
    (out / "config.snapshot.json").write_text(json.dumps(cfg, indent=2))

    console.print(f"Running [bold]{len(specs)}[/] runs ({a.experiment}) with provider=[bold]{llm_cfg['provider']}[/] "
                  f"model={llm_cfg['model']} workers={a.workers} -> {out}")
    stats = Counter()
    with Progress(TextColumn("{task.description}"), BarColumn(), MofNCompleteColumn(), TimeElapsedColumn(),
                  TextColumn("{task.fields[info]}"), console=console) as prog:
        task = prog.add_task("runs", total=len(specs), info="")

        def on_row(row: dict) -> None:
            stats["ok" if row.get("success") else "fail"] += 1
            stats[row.get("status", "?")] += 1
            prog.update(task, advance=1, info=f"success={stats['ok']} fail={stats['fail']} "
                                              f"errors={stats['llm_error'] + stats['harness_error']}")

        asyncio.run(run_specs(specs, cfg, out, factory, a.workers, on_row))
    if llm_cfg["provider"] != "mock":
        console.print(f"Spend so far in {out}: ${spend.state['usd']:.4f} "
                      f"({spend.state['input_tokens']:,} in / {spend.state['output_tokens']:,} out tokens)")
    console.print(f"Done. Next: uv run python experiments/analyze.py --results {out}")


def _print_plan(cfg: dict, specs) -> None:
    t = Table(title="Run plan")
    for c in ("experiment", "config", "trigger", "runs"):
        t.add_column(c)
    for (e, c, m), n in sorted(Counter((s.experiment, s.config, s.trigger_mode) for s in specs).items()):
        t.add_row(e, c, m, str(n))
    console.print(t)
    est, price = cfg["estimate"], cfg["llm"]["price_per_mtok"].get(cfg["llm"]["model"])
    tin, tout = len(specs) * est["input_tokens_per_run"], len(specs) * est["output_tokens_per_run"]
    console.print(f"Total runs: [bold]{len(specs)}[/]  est. tokens: {tin + tout:,} ({tin:,} in / {tout:,} out)")
    if price:
        usd = tin * price["input"] / 1e6 + tout * price["output"] / 1e6
        console.print(f"Est. cost on {cfg['llm']['model']}: [bold]${usd:.2f}[/] "
                      f"(cap: ${cfg['llm']['max_usd']}; real usage logged in <out>/spend.json)")


if __name__ == "__main__":
    sys.exit(main())
