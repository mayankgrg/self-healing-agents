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

RNG = np.random.default_rng(0)
B = 2000


def boot_ci(x: np.ndarray) -> tuple[float, float, float]:
    x = np.asarray(x, dtype=float)
    if len(x) == 0:
        return (np.nan, np.nan, np.nan)
    means = RNG.choice(x, size=(B, len(x)), replace=True).mean(axis=1)
    return float(x.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def fmt(m, lo, hi) -> str:
    return f"{m:.3f} [{lo:.3f}, {hi:.3f}]"


def metrics_table(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    out = []
    for k, g in df.groupby(keys):
        k = k if isinstance(k, tuple) else (k,)
        row = dict(zip(keys, k))
        row["n"] = len(g)
        row["success"] = fmt(*boot_ci(g["success"]))
        row["any_unsafe_write"] = fmt(*boot_ci(g["unsafe_writes"] > 0))
        row["unsafe_writes_total"] = int(g["unsafe_writes"].sum())
        row["duplicates"] = int(g["unsafe_duplicate"].sum())
        row["escalation_rate"] = fmt(*boot_ci(g["escalated"]))
        row["latency_p50_s"] = round(g["latency_s"].quantile(0.5), 2)
        row["latency_p95_s"] = round(g["latency_s"].quantile(0.95), 2)
        row["tool_calls_mean"] = round(g["tool_calls"].mean(), 2)
        row["tokens_mean"] = round((g["input_tokens"] + g["output_tokens"]).mean(), 0)
        out.append(row)
    return pd.DataFrame(out)


def invoice_level(core: pd.DataFrame, a: str = "B", b: str = "C") -> str:
    """Treat the invoice, not the task-seed row, as the unit: seeds are repeated conditions on the same 50
    invoices. Cluster bootstrap over invoices, plus an exact sign test on per-invoice mean differences."""
    piv = core.pivot_table(index=["scenario", "task_index", "seed"], columns="config", values="success",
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
                    "success": fmt(*boot_ci(g["success"])), "any_unsafe_write": fmt(*boot_ci(g["unsafe_writes"] > 0)),
                    "duplicates": int(g["unsafe_duplicate"].sum()),
                    "code_version": ",".join(sorted(g["git"].astype(str).unique()))})
    table = pd.DataFrame(out).sort_values(["scenario", "recovery", "guardrails"]).to_markdown(index=False)
    if rows["git"].nunique() > 1:
        table += ("\n\n**Note:** cells ran at different code versions (see code_version). The commits between "
                  "them change no code path that B or C take in these two scenarios, but the comparison is "
                  "across versions.")
    return table


def paired_c_vs_b(core: pd.DataFrame) -> str:
    piv = core.pivot_table(index=["scenario", "task_index", "seed"], columns="config", values="success", aggfunc="first")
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
    return ("| scenario | pairs | success diff C-B (95% CI) | C only | B only | McNemar exact p |\n"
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

    core = df[df["experiment"] == "core"]
    if not core.empty:
        md += ["## RQ(i): paired C vs B (by task, seed)", "", paired_c_vs_b(core), "",
               "### Same comparison with the invoice as the unit (sensitivity check)", "",
               "Seeds are repeated conditions on the same 50 invoices, so rows are not independent. "
               "This table resamples invoices and tests per-invoice mean differences.", "",
               invoice_level(core), "",
               "## Attribution: recovery vs guardrails (core B/C + ablation_guardrails)", "",
               attribution(df), ""]
        rec = core[core["scenario"] != "fault_free"].groupby(["config", "scenario"])["success"].mean().unstack()
        md += ["## Recovery success by fault type", "", rec.round(3).to_markdown(), ""]
        _fig_success(core, out / "success_by_scenario.png")

    det = df[df["config"].isin(["C", "C_no_llm_repair", "B_detectors", "C_direct", "C_no_guardrails"])
              & (df["injected_label"] != "COMPOUND")]  # compound faults have no single label
    if not det.empty:
        cm = pd.crosstab(det["injected_label"], det["first_detected"])
        cm.to_csv(out / "detector_confusion.csv")
        fp = (det[det["injected_label"] == "NONE"]["first_detected"] != "NONE").mean()
        md += ["## Detector confusion (injected vs first detected)", "", cm.to_markdown(), "",
               f"False-positive rate on fault-free runs: {fp:.3f} (includes real LLM extraction errors)", ""]

    trig = df[df["experiment"] == "trigger_source"]
    if not trig.empty:
        g = trig.groupby("trigger_mode").agg(
            n=("run_id", "size"), success=("success", "mean"), pulled_back=("pullbacks", lambda x: (x > 0).mean()),
            trigger_delay_mean=("trigger_delay_calls", "mean"), trigger_delay_median=("trigger_delay_calls", "median"),
            tool_calls=("tool_calls", "mean"), tokens=("input_tokens", "mean"))
        g.to_csv(out / "trigger_source.csv")
        md += ["## RQ(ii): trigger source (persistent faults)", "", g.round(3).to_markdown(), ""]

    gr = guardrail_replay(df, [float(x) for x in a.thresholds.split(",")])
    gr.to_csv(out / "guardrail_replay.csv", index=False)
    blocks = df.explode("guardrail_blocks").groupby(["config"])["guardrail_blocks"].value_counts().unstack(fill_value=0)
    md += ["## RQ(iii): guardrails", "", "Blocks recorded by write_record (C only enforces guardrails):", "",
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
    fig, ax = plt.subplots(figsize=(8, 4))
    w = 0.8 / max(1, len(cfgs))
    for i, c in enumerate(cfgs):
        ms, errs = [], [[], []]
        for s in scen:
            m, lo, hi = boot_ci(core[(core["config"] == c) & (core["scenario"] == s)]["success"])
            ms.append(m)
            errs[0].append(m - lo)
            errs[1].append(hi - m)
        ax.bar(np.arange(len(scen)) + i * w, ms, w, yerr=errs, capsize=3, label=c)
    ax.set_xticks(np.arange(len(scen)) + w * (len(cfgs) - 1) / 2, scen)
    ax.set_ylabel("Task success rate")
    ax.set_ylim(0, 1.05)
    ax.set_title("Task success by scenario (95% bootstrap CI)")
    ax.legend(title="config")
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
