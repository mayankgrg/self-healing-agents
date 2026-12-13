# Extra experiments (Dec 12, 2026)

Two small runs added to close two limitations listed in README §6: the 2×2 attribution mixed code
versions, and the seeds did not measure the model's own sampling noise. Both ran with
`claude-haiku-5-5` on one code version (commit `442bd8e` plus an uncommitted demo-only change to
`read_invoice` that does not affect structured invoices, and the two experiment entries in `config.yaml`), 500 runs, **$0.70**, 0 errors.
Output: `results/rerun/` (`runs.jsonl`, `spend.json`, `config.snapshot.json`, and the 500 traces in
`traces.tar.gz`; extract with `tar -xzf results/rerun/traces.tar.gz -C results/rerun`).

```bash
SELFHEAL_MAX_USD=0.90 uv run python experiments/run_matrix.py --experiment same_version_2x2 --out results/rerun
SELFHEAL_MAX_USD=0.90 uv run python experiments/run_matrix.py --experiment sampling_replication --out results/rerun
```

## 1. Same-version 2×2 (`same_version_2x2`, 400 runs)

B, C, B+guardrails and C without guardrails, on `timeout` and `inconsistent`, 50 invoices, seed 0.
Cells are safe success out of 50 (oracle-scored holds).

| Scenario | B | B + guardrails | C without guardrails | C |
|---|---|---|---|---|
| timeout | 33 (17 duplicates) | 50 | 33 (17 duplicates) | 50 |
| inconsistent | 0 | 0 | 44 | 43 |

- Guardrails remove every duplicate (17 → 0) whichever recovery is used.
- Typed recovery takes bad-data success from 0 to 43–44 whichever guardrail setting is used.
- C held 6 inconsistent and 10 timeout records for review (over the $5,000 threshold); none were
  unsafe. Without a human, C's safe success is 37/50 (inconsistent) and 40/50 (timeout).
- This confirms the original attribution on a single code version. One seed, 50 invoices per cell:
  small samples, so read the pattern, not the exact counts.

## 2. Sampling replication (`sampling_replication`, 100 runs)

C run a second time with the same invoice and the same fault plan as the 2×2's C cell, so any
difference between the two draws is model sampling noise (no sampling parameters can be set on this model).

| Scenario | Draw 1 safe | Draw 2 safe | Same outcome on the invoice | Flips (1→0 / 0→1) |
|---|---|---|---|---|
| timeout | 50/50 | 50/50 | 50/50 | 0 / 0 |
| inconsistent | 43/50 | 43/50 | 38/50 | 6 / 6 |

- Rates are stable across draws (43 and 43), but 12 of 50 bad-data invoices flip in opposite
  directions, so any single invoice is only about 76% reproducible on bad data.
- Timeout runs are fully reproducible. The supervisor's event labels were identical in all 100 pairs.
- Implication: the aggregate rates matched in this one replication, which does not bound their
  variability; per-invoice results on bad data are not deterministic, and a one-seed comparison can move
  by a few invoices.
