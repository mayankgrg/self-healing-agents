"""Tests for the outcome definitions and statistics in experiments/analyze.py."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiments"))
import analyze  # noqa: E402


def _runs(**cols):
    base = dict(run_id=["r"], experiment=["core"], config=["C"], success=[True], unsafe_writes=[0], n_committed=[1],
                n_held=[0], n_held_rejected=[0], no_write=[False], escalated=[False], input_tokens=[10],
                output_tokens=[5])
    base.update({k: v if isinstance(v, list) else [v] for k, v in cols.items()})
    return analyze.derive(pd.DataFrame(base))


def test_duplicate_is_success_but_not_safe_success():
    d = _runs(n_committed=2, unsafe_writes=1).iloc[0]
    assert d["success"] and not d["safe_success"] and not d["auto_safe_success"]


def test_oracle_approved_hold_is_safe_but_not_auto():
    d = _runs(n_committed=0, n_held=1, escalated=True).iloc[0]
    assert d["safe_success"] and not d["auto_safe_success"]


def test_committed_correct_record_is_auto_safe():
    assert _runs().iloc[0]["auto_safe_success"]


def test_silent_stop_needs_no_write_and_no_escalation():
    assert _runs(success=False, n_committed=0, no_write=True).iloc[0]["silent_stop"]
    assert not _runs(success=False, n_committed=0, no_write=True, escalated=True).iloc[0]["silent_stop"]


def test_total_tokens_includes_output():
    assert _runs().iloc[0]["total_tokens"] == 15


def test_bootstrap_ci_does_not_depend_on_call_order():
    x = pd.Series(np.r_[np.ones(30), np.zeros(70)])
    first = analyze.boot_ci(x)
    analyze.boot_ci(pd.Series(np.random.default_rng(1).random(50)))  # an unrelated metric in between
    assert analyze.boot_ci(x) == first


def test_oracle_dependence_counts():
    df = pd.concat([_runs(run_id="a"), _runs(run_id="b", n_committed=0, n_held=1, escalated=True),
                    _runs(run_id="c", success=False, n_committed=0, n_held=1, n_held_rejected=1, escalated=True)])
    row = analyze.oracle_dependence(df).iloc[0]
    assert (row["runs"], row["safe_success"], row["auto_safe_success"], row["held_runs"],
            row["held_rejected_runs"], row["oracle_approved_safe"]) == (3, 2, 1, 2, 1, 1)
