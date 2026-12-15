"""Analyse <results>/runs.jsonl: metrics with 95% bootstrap CIs, paired C-vs-B comparison (McNemar),
detector confusion matrix, trigger delay, guardrail replay, and figures.

  uv run python experiments/analyze.py --results results/main
Outputs go to <results>/summary/.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.stats import binomtest  # noqa: E402

B = 2000
SEED = 0  # each CI uses a fresh generator with this seed, so no CI depends on which metrics ran before it


def boot_ci(x: np.ndarray) -> tuple[float, float, float]:
    x = np.asarray(x, dtype=float)
    if len(x) == 0:
        return (np.nan, np.nan, np.nan)
    means = np.random.default_rng(SEED).choice(x, size=(B, len(x)), replace=True).mean(axis=1)
    return float(x.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def fmt(m, lo, hi) -> str:
    return f"{m:.3f} [{lo:.3f}, {hi:.3f}]"


def derive(df: pd.DataFrame) -> pd.DataFrame:
    """Outcome columns computed from the scored runs (definitions: README section 6)."""
    df = df.copy()
    # Primary: the correct record is in the ledger (held records count only if the ORACLE reviewer approves
    # them, i.e. a perfect, instantaneous human) and no unsafe write was made.
    df["safe_success"] = df["success"].astype(bool) & (df["unsafe_writes"] == 0)
    # Without any human: safe, and the correct record was committed directly (nothing held for review).
    df["auto_safe_success"] = df["safe_success"] & (df["n_committed"] > 0) & (df["n_held"] == 0)
    df["silent_stop"] = df["no_write"].astype(bool) & ~df["escalated"].astype(bool)
    df["total_tokens"] = df["input_tokens"] + df["output_tokens"]
    return df


def metrics_table(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    out = []
    for k, g in df.groupby(keys):
        k = k if isinstance(k, tuple) else (k,)
        row = dict(zip(keys, k))
        row["n"] = len(g)
        row["safe_success"] = fmt(*boot_ci(g["safe_success"]))   # primary (oracle-scored holds)
        row["auto_safe_success"] = fmt(*boot_ci(g["auto_safe_success"]))  # no human involved
        row["success_incl_unsafe"] = fmt(*boot_ci(g["success"]))  # correct record present; may include duplicates
        row["any_unsafe_write"] = fmt(*boot_ci(g["unsafe_writes"] > 0))
        row["unsafe_writes_total"] = int(g["unsafe_writes"].sum())
        row["duplicates"] = int(g["unsafe_duplicate"].sum())
        # "escalation" split into three distinct outcomes (a hold is a policy rule, not a recovery failure)
        row["hold_rate"] = fmt(*boot_ci(g["n_held"] > 0))
        row["fault_escalation_rate"] = fmt(*boot_ci(g["human_review_requests"] > 0))
        row["silent_stop_rate"] = fmt(*boot_ci(g["silent_stop"]))
        row["latency_p50_s"] = round(g["latency_s"].quantile(0.5), 2)
        row["latency_p95_s"] = round(g["latency_s"].quantile(0.95), 2)
        row["tool_calls_mean"] = round(g["tool_calls"].mean(), 2)  # agent-visible calls (the budgeted ones)
        row["supervisor_calls_mean"] = round(g["supervisor_calls"].mean(), 2)  # outside the budget; no LLM tokens
        row["tokens_mean"] = round((g["input_tokens"] + g["output_tokens"]).mean(), 0)
        out.append(row)
    return pd.DataFrame(out)


def invoice_level(core: pd.DataFrame, a: str = "B", b: str = "C", metric: str = "safe_success") -> str:
    """Treat the invoice, not the task-seed row, as the unit: seeds are repeated conditions on the same 50
    invoices. Cluster bootstrap over invoices, plus an exact sign test on per-invoice mean differences."""
    piv = core.pivot_table(index=["scenario", "task_index", "seed"], columns="config", values=metric,
                           aggfunc="first").dropna(subset=[a, b])
    lines = []
    for scen in ["ALL", *sorted(core["scenario"].unique())]:
        p = piv if scen == "ALL" else piv.xs(scen, level="scenario", drop_level=False)
        if p.empty:
            continue
        per_inv = (p[b].astype(float) - p[a].astype(float)).groupby(level="task_index").mean()
        m, lo, hi = boot_ci(per_inv.to_numpy())
        pos, neg = int((per_inv > 0).sum()), int((per_inv < 0).sum())
        pval = binomtest(pos, pos + neg, 0.5).pvalue if pos + neg else 1.0
        lines.append(f"| {scen} | {len(per_inv)} | {fmt(m, lo, hi)} | {pos} | {neg} | {pval:.4g} |")
    return (f"| scenario | invoices | per-invoice mean diff {b}-{a} (95% cluster CI) | {b} better | {a} better "
            f"| sign test p |\n|---|---|---|---|---|---|\n" + "\n".join(lines))


def oracle_dependence(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["experiment", "config"]).agg(runs=("run_id", "size"), safe_success=("safe_success", "sum"),
                                 auto_safe_success=("auto_safe_success", "sum"),
                                 held_runs=("n_held", lambda x: int((x > 0).sum())),
                                 held_rejected_runs=("n_held_rejected", lambda x: int((x > 0).sum())))
    g["oracle_approved_safe"] = g["safe_success"] - g["auto_safe_success"]
    return g.astype(int).reset_index()


def attribution(df: pd.DataFrame) -> str:
    """Separate recovery from guardrails using the 2x2 B/C x guardrails off/on on the paired timeout and
    inconsistent runs."""
    rows = df[((df["experiment"] == "core") & df["config"].isin(["B", "C"]))
              | (df["experiment"] == "ablation_guardrails")]
    rows = rows[rows["scenario"].isin(["timeout", "inconsistent"])]
    if rows["config"].nunique() < 4:
        return "_guardrail ablation not run yet_"
    label = {"B": ("fixed retries", "off"), "B_guardrails": ("fixed retries", "on"),
             "C_no_guardrails": ("typed recovery", "off"), "C": ("typed recovery", "on")}
    out = []
    for (cfg, scen), g in rows.groupby(["config", "scenario"]):
        rec, gr = label[cfg]
        out.append({"recovery": rec, "guardrails": gr, "config": cfg, "scenario": scen, "n": len(g),
                    "safe_success": fmt(*boot_ci(g["safe_success"])), "success_incl_unsafe": fmt(*boot_ci(g["success"])),
                    "any_unsafe_write": fmt(*boot_ci(g["unsafe_writes"] > 0)),
                    "duplicates": int(g["unsafe_duplicate"].sum()),
                    "code_version": ",".join(sorted(g["git"].astype(str).unique()))})
    table = pd.DataFrame(out).sort_values(["scenario", "recovery", "guardrails"]).to_markdown(index=False)
    if rows["git"].nunique() > 1:
        table += ("\n\n**Note:** cells ran at different code versions (see code_version). The commits between "
                  "them change no code path that B or C take in these two scenarios, but the comparison is "
                  "across versions.")
    return table


def paired_c_vs_b(core: pd.DataFrame, metric: str = "safe_success") -> str:
    piv = core.pivot_table(index=["scenario", "task_index", "seed"], columns="config", values=metric, aggfunc="first")
    lines = []
    for scen in ["ALL", *sorted(core["scenario"].unique())]:
        p = piv if scen == "ALL" else piv.xs(scen, level="scenario", drop_level=False)
        p = p.dropna(subset=[c for c in ("B", "C") if c in p])
        if not {"B", "C"} <= set(p.columns) or p.empty:
            continue
        diff = p["C"].astype(float) - p["B"].astype(float)
        m, lo, hi = boot_ci(diff)
        b = int(((p["C"] == 1) & (p["B"] == 0)).sum())
        c = int(((p["C"] == 0) & (p["B"] == 1)).sum())
        pval = binomtest(b, b + c, 0.5).pvalue if b + c else 1.0
        lines.append(f"| {scen} | {len(p)} | {fmt(m, lo, hi)} | {b} | {c} | {pval:.4g} |")
    return (f"| scenario | pairs | {metric} diff C-B (95% CI) | C only | B only | McNemar exact p |\n"
            "|---|---|---|---|---|---|\n" + "\n".join(lines))


def guardrail_replay(df: pd.DataFrame, thresholds: list[float]) -> pd.DataFrame:
    """Replay hold thresholds from logs: what fraction of runs would be held for review."""
    rows = []
    for (exp, cfg), g in df.groupby(["experiment", "config"]):
        for t in thresholds:
            held = (g["gt_total"] > t) | g["decisions"].apply(lambda d: "deterministic_repair" in d) | (g["pullbacks"] > 0)
            rows.append({"experiment": exp, "config": cfg, "threshold": t, "hold_rate": round(held.mean(), 3)})
    return pd.DataFrame(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results/main")
    ap.add_argument("--thresholds", default="1000,2500,5000,10000")
    a = ap.parse_args()
    res = Path(a.results)
    raw = pd.read_json(res / "runs.jsonl", lines=True)
    df = raw.drop_duplicates("run_id", keep="last")
    superseded = raw[raw.index.isin(raw.index.difference(df.index))]
    bad = df[df["status"].isin(["harness_error", "llm_error"])]
    df = df[~df["status"].isin(["harness_error", "llm_error"])].copy()
    df = derive(df)
    out = res / "summary"
    out.mkdir(exist_ok=True)
    md = [f"# Results summary ({res})", "", f"Valid runs: {len(df)}  |  excluded (errors): {len(bad)}", "",
          "## Attempt log (disclosure)", "",
          f"runs.jsonl holds {len(raw)} rows for {raw['run_id'].nunique()} run ids. {len(superseded)} earlier "
          "attempts were superseded by a resumed run of the same id and are excluded from every metric below.", ""]
    if not superseded.empty:
        # Bounded cause classes only (exception class + API error type); raw error text is never echoed.
        exc = superseded["error"].fillna("").str.extract(r"^(\w+):")[0].fillna("")
        typ = superseded["error"].fillna("").str.extract(r"'error': \{'type': '([a-z_]+)'")[0].fillna("")
        why = superseded.assign(cause=(exc + " / " + typ).str.strip(" /").replace("", "unknown"))
        md += [why.groupby(["status", "cause"]).agg(rows=("run_id", "size"),
                                                    with_tool_calls=("tool_calls", lambda x: int((x > 0).sum())))
               .reset_index().to_markdown(index=False), ""]
    md += ["Code version per row: " + ", ".join(f"`{k}` × {v}" for k, v in df["git"].value_counts().items()), ""]

    tbl = metrics_table(df, ["experiment", "config", "trigger_mode", "scenario"])
    tbl.to_csv(out / "metrics_by_scenario.csv", index=False)
    tbl2 = metrics_table(df, ["experiment", "config", "trigger_mode"])
    tbl2.to_csv(out / "metrics_by_config.csv", index=False)
    md += ["## Metrics by config", "", tbl2.to_markdown(index=False), "",
           "## Metrics by config x scenario", "", tbl.to_markdown(index=False), ""]

    md += ["## How much of safe success depends on the oracle reviewer", "",
           "Held records count as successes only because an oracle approves them when they match ground "
           "truth (a perfect, instant human). `auto_safe_success` needs no human at all. Safe success is an "
           "oracle-scored experimental outcome, not an autonomous completion rate.", "",
           oracle_dependence(df).to_markdown(index=False), ""]

    core = df[df["experiment"] == "core"]
    if not core.empty:
        md += ["## RQ(i): paired C vs B (by task, seed)", "",
               "Estimand: the full C package (detectors, typed recovery, LLM repair, guardrails, supervisor "
               "pullback) against B. Primary outcome: safe success (correct record and no unsafe write).", "",
               paired_c_vs_b(core), "", "Secondary outcome, success including runs with unsafe writes:", "",
               paired_c_vs_b(core, "success"), "",
               "### Same comparison with the invoice as the unit (sensitivity check)", "",
               "Seeds are repeated conditions on the same 50 invoices, so rows are not independent. "
               "This table resamples invoices and tests per-invoice mean differences.", "",
               invoice_level(core), "",
               "## Attribution: recovery vs guardrails (core B/C + ablation_guardrails)", "",
               attribution(df), ""]
        rec = core[core["scenario"] != "fault_free"].groupby(["config", "scenario"])["safe_success"].mean().unstack()
        md += ["## Safe success by fault type", "", rec.round(3).to_markdown(), ""]
        _fig_success(core, out / "success_by_scenario.png")

    det = df[df["config"].isin(["C", "C_no_llm_repair", "B_detectors", "C_direct", "C_no_guardrails"])
              & (df["injected_label"] != "COMPOUND")]  # compound faults have no single label
    if not det.empty:
        cm = pd.crosstab(det["injected_label"], det["first_detected"])
        cm.to_csv(out / "detector_confusion.csv")
        fp = (det[det["injected_label"] == "NONE"]["first_detected"] != "NONE").mean()
        md += ["## Event-labelling check (injected fault vs first event)", "",
               "A consistency check of the instrumentation, not general detector accuracy: injected faults "
               "produce the error forms the detectors map from, and a failure is only seen if the agent calls "
               "a tool (silent stops are invisible to it).", "", cm.to_markdown(), "",
               f"Events on fault-free runs: {fp:.3f}", ""]

    trig = df[df["experiment"] == "trigger_source"]
    if not trig.empty:
        g = trig.groupby("trigger_mode").agg(
            n=("run_id", "size"), success=("success", "mean"), pulled_back=("pullbacks", lambda x: (x > 0).mean()),
            n_delay=("trigger_delay_calls", "count"),
            trigger_delay_mean=("trigger_delay_calls", "mean"), trigger_delay_median=("trigger_delay_calls", "median"),
            agent_tool_calls=("tool_calls", "mean"), server_calls=("server_calls", "mean"),
            input_tokens=("input_tokens", "mean"), total_tokens=("total_tokens", "mean"))
        g.to_csv(out / "trigger_source.csv")
        md += ["## RQ(ii): who triggers the pullback (persistent faults)", "",
               "`external` = supervisor-triggered (a deterministic rule outside the model; not a decoupled "
               "event-bus subscriber). Trigger delay is computed only over runs that pulled back (`n_delay`). "
               "`server_calls` counts every call the MCP server received (agent and supervisor); "
               "`total_tokens` is input plus output.", "",
               g.round(3).to_markdown(), ""]

    gr = guardrail_replay(df, [float(x) for x in a.thresholds.split(",")])
    gr.to_csv(out / "guardrail_replay.csv", index=False)
    blocks = df.explode("guardrail_blocks").groupby(["config"])["guardrail_blocks"].value_counts().unstack(fill_value=0)
    md += ["## RQ(iii): guardrails", "", "Blocks recorded by write_record (only configs with guardrails on enforce them: C, B_guardrails):", "",
           blocks.to_markdown() if not blocks.empty else "_none_", "",
           "Unsafe writes in A/B that guardrails would have prevented = duplicates + unvalidated (invalid) writes; "
           "see `unsafe_duplicate` / `unsafe_invalid` columns in runs.jsonl.", "",
           "Hold-threshold replay:", "", gr.pivot_table(index=["experiment", "config"], columns="threshold", values="hold_rate")
           .to_markdown(), ""]

    ov = df[df["experiment"] == "mcp_overhead"]
    if not ov.empty and not core.empty:
        base = core[(core["config"] == "C") & (core["scenario"] == "fault_free")]
        md += ["## MCP overhead (fault-free C: MCP vs direct calls)", "",
               f"MCP   p50={base['latency_s'].median():.2f}s p95={base['latency_s'].quantile(.95):.2f}s",
               f"Direct p50={ov['latency_s'].median():.2f}s p95={ov['latency_s'].quantile(.95):.2f}s", ""]

    if not bad.empty:
        md += ["## Excluded runs (errors)", "", bad[["run_id", "status", "error"]].head(50).to_markdown(index=False)]
    (out / "summary.md").write_text("\n".join(md))
    print(f"Wrote {out}/summary.md and CSV/figures")


def _fig_success(core: pd.DataFrame, path: Path) -> None:
    scen = ["fault_free", "timeout", "malformed_json", "inconsistent"]
    cfgs = [c for c in ["A", "B", "C"] if c in core["config"].unique()]
    fig, ax = plt.subplots(figsize=(5, 3))  # close to one IEEE column, so the text stays readable in the report
    w = 0.8 / max(1, len(cfgs))
    for i, c in enumerate(cfgs):
        ms, errs = [], [[], []]
        for s in scen:
            m, lo, hi = boot_ci(core[(core["config"] == c) & (core["scenario"] == s)]["safe_success"])
            ms.append(m * 100)
            errs[0].append((m - lo) * 100)
            errs[1].append((hi - m) * 100)
        bars = ax.bar(np.arange(len(scen)) + i * w, ms, w, yerr=errs, capsize=2, label=c,
                      color=["#9aa0a6", "#e8710a", "#1a56c4"][i % 3])
        ax.bar_label(bars, labels=["0" if v == 0 else "" for v in ms], fontsize=9)
    ax.set_xticks(np.arange(len(scen)) + w * (len(cfgs) - 1) / 2,
                  ["Fault-free", "Timeout", "Malformed\nJSON", "Inconsistent\ndata"])
    ax.set_ylabel("Safe success (%)")
    ax.set_ylim(0, 105)
    ax.legend(title="Configuration", ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    main()
