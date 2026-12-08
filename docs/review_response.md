# Response to the pre-demo review (Dec 6, 2026)

Each point gives the finding, our check, and what we changed. Numbers come from `results/main`
(3,330 runs, $4.43). The new runs were made at code version `b171b15`.

| # | Finding | Valid? | Action | Result |
|---|---|---|---|---|
| 1 | Checkpoint restore never exercised | Yes: all 354 restores returned NO_CHECKPOINT | New `drift_after_validation` scenario plus `checkpoint_drift` experiment (150 runs) | Restore fires in 50/50 C runs, but C succeeds in only 3/50 because the model refuses to overwrite a fresh read. 0 unsafe writes. Negative result, reported. See docs/error_analysis.md E5 |
| 2 | Guardrails confounded with recovery | Yes | `ablation_guardrails` 2×2 (B+guardrails, C−guardrails; 600 runs) | Duplicates: 51 with guardrails off, 0 with them on, under either recovery. Bad-data success: 0% with fixed retries, 84–93% with typed recovery |
| 3 | "A = no retries" is mislabelled | Yes: the model retries on its own | Relabelled "no supervisor recovery" in config, analysis and slides | — |
| 4 | Faults are one-shot | Yes | Disclosed as a limitation. Persistent faults (trigger experiment) cover the other extreme | Intermittent faults are untested |
| 5 | Runs are not independent (same invoice × seeds) | Yes | Invoice-level cluster bootstrap plus sign test | C beats B on 50/50 invoices; sign test p ≈ 1.8×10⁻¹⁵; difference 0.232 [0.220, 0.242] |
| 6 | 1,029 errored runs omitted; "-dirty" commit | Partly | Attempt-log disclosure added to the summary | All were API spend-limit 400s (1,026 with zero tool calls). Not a system failure; resumed runs replaced them. Code diff 965fb3b→f7b71bb is empty for src/config; "-dirty" came from untracked outputs |
| 8 | Results rest on synthetic data only (follow-up review) | Yes | New real-document workload: 53 CORD v2 receipts (real OCR text, human labels), 636 runs. See docs/real_receipts.md | On bad data C succeeds on 22/53 receipts against 2/53 for A and B (20 pairs to 0, p = 1.9×10⁻⁶). Duplicate writes: 18 and 19 for A and B, 0 for C. C's bad-data success falls from 93% to 42% because the model often stops by itself before the supervisor sees an error. Faults are still injected |
| 7 | Deliverables missing | Not a flaw | — | The deck exists (a claude.ai artifact). The report (Dec 10–13) and backup recording (Dec 7) are scheduled |

## Open items
- The 84% vs 93% gap between C without and with guardrails on inconsistent data is not explained.
  All 24 vs 11 failures are the same mode (a silent stop with no write, never unsafe), spread over different
  invoices. Paired McNemar: 21 vs 8 discordant pairs, p = 0.024, uncorrected for the many comparisons.
  The two cells also ran days apart at different code versions. Treat it as weak evidence that guardrails
  help success, and do not claim it.
- Checkpoint conflict: change the policy to hold the run for review (future work; not rerun).
