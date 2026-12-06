"""Group failed and unsafe runs into failure categories and print a paired case study.

Usage: uv run python experiments/error_analysis.py --results results/main
Writes results/<dir>/summary/error_analysis.md (tables only; interpretation lives in docs/error_analysis.md).
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import pandas as pd


def categorise(r: dict) -> str:
    """One label per run that did not succeed or wrote something unsafe."""
    if r["unsafe_writes"]:
        if r["unsafe_duplicate"]:
            return "duplicate write after a timed-out commit"
        return "invalid or incorrect write"
    if r["success"]:
        return "success"
    if r["status"] == "terminated":
        return "terminated and escalated" if r["escalated"] else "terminated without escalation"
    if r["no_write"] and not r["escalated"]:
        if r["scenario"] == "inconsistent":
            return "agent stopped on inconsistent source (no escalation)"
        return "agent gave up after repeated tool failures (no escalation)"
    return "other"


def case_timeline(trace: Path) -> list[str]:
    out = []
    for line in trace.read_text().splitlines():
        e = json.loads(line)
        k = e.get("kind")
        if k == "tool_call":
            out.append(f"agent → {e['name']}: {'ok' if e['ok'] else e['code']}")
        elif k == "supervisor_tool_call":
            out.append(f"supervisor → {e['name']}: {'ok' if e['ok'] else e['code']}")
        elif k == "event":
            out.append(f"event {e['code']} ({e['detail']})")
        elif k == "decision":
            out.append(f"decision {e['action']}")
        elif k == "run_end":
            out.append(f"end: success={e['success']} unsafe_writes={e['unsafe_writes']}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results/main")
    ap.add_argument("--case", default="inconsistent.t02.s0", help="scenario.task.seed for the paired case study")
    a = ap.parse_args()
    res = Path(a.results)
    df = pd.read_json(res / "runs.jsonl", lines=True).drop_duplicates("run_id", keep="last")
    df = df[~df["status"].isin(["harness_error", "llm_error"])].copy()
    df["category"] = df.apply(lambda r: categorise(r.to_dict()), axis=1)

    md = ["# Error analysis (generated)", "",
          "Every run that failed or wrote something unsafe, grouped by failure category.", ""]
    bad = df[df["category"] != "success"]
    tbl = bad.groupby(["experiment", "config", "trigger_mode", "scenario", "category"]).size().rename("runs")
    md += [tbl.reset_index().to_markdown(index=False), ""]

    core_c = df[(df["experiment"] == "core") & (df["config"] == "C") & (df["scenario"] == "inconsistent")]
    md += ["## Core C on inconsistent data", "",
           f"Success {core_c['success'].mean():.3f} ({int(core_c['success'].sum())}/{len(core_c)}). "
           f"Failures by category: {dict(Counter(core_c[~core_c['success']]['category']))}", ""]

    ts = df[(df["experiment"] == "trigger_source") & (df["scenario"] == "timeout") & (df["success"])]
    md += ["## Persistent timeouts that still succeeded", "",
           "Same task/seed in every trigger mode; the fault hits write_record, which commits before timing out, "
           "and the retry is absorbed by the idempotency key.", "",
           ts[["run_id", "fault_onset_call", "decisions"]].to_markdown(index=False), ""]

    md += ["## Paired case study", ""]
    for cfg, trig in (("B", "none"), ("C", "external")):
        rid = f"core.{cfg}.{trig}.{a.case}"
        tr = res / "traces" / f"{rid}.jsonl"
        row = df[df["run_id"] == rid]
        if not tr.exists() or row.empty:
            md += [f"_{rid}: trace not available_", ""]
            continue
        r = row.iloc[0]
        md += [f"### {rid}", "",
               f"success={bool(r['success'])}, tool calls={r['tool_calls']}, input tokens={r['input_tokens']}, "
               f"latency={r['latency_s']}s", "", *[f"{i + 1}. {s}" for i, s in enumerate(case_timeline(tr))], ""]

    out = res / "summary" / "error_analysis.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(md))
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
