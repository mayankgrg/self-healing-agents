# TA feedback and how it was addressed

Three written review rounds (Dec 2026). Round 1 raised six defense questions; round 2 corrected five
evidence claims in my answers; round 3 listed eight remaining issues. The detailed answers to rounds 1
and 2 are in [defense_ta_round2.md](defense_ta_round2.md). "No rerun" means the change uses the existing
runs; nothing was re-scored with different data.

## Round 1 and 2: claims and metrics

| # | Feedback | Change made | Where |
|---|---|---|---|
| 1 | Success counts a run that also saved a duplicate | Primary outcome is now **safe success** (correct record and no unsafe write); plain success is secondary | `experiments/analyze.py` (`derive`, `paired_c_vs_b`, `invoice_level`); README §6 |
| 2 | "Escalation" mixes policy holds, fault escalations and silent stops | Reported as three separate rates: hold, fault escalation, silent stop | `metrics_table`; defense doc Q2 |
| 3 | C is a composite package, not "typed recovery" alone | C described as the full package everywhere; estimand stated in the summary | config.yaml, README, summary.md |
| 4 | Budget comparison ignores supervisor calls | Supervisor calls reported (outside the agent budget, no LLM tokens) | `metrics_table` (`supervisor_calls_mean`) |
| 5 | Seeds are not sampling replications | Stated as a limitation; sampling-replication experiment planned | README §6 |
| 6 | "Detector accuracy" is circular (faults create the errors detectors map) | Renamed to an event-labelling consistency check | analyze.py, slides |
| 7 | EventBus has no subscriber, so "external event trigger" overclaims | Wording changed to supervisor-triggered pullback, same call path | `supervisor.py` docstrings, README |
| 8 | Trigger delay averaged over runs that never pulled back | Delay computed only over runs that pulled back, with `n_delay` | RQ(ii) table |
| 9 | Idempotency is per run, re-runs delete records | Both stated as limitations | README §6 |
| 10 | Five evidence corrections in my round-1 answers (holds, silent stops, "all faults cleared", pullback delay, LLM repair effect) | All five checked against the data and corrected | defense_ta_round2.md |

## Round 3: remaining blockers

| # | Feedback | Change made | Where |
|---|---|---|---|
| 1 | Figure and 2×2 table still use plain success; "C only enforces guardrails" | Figure, per-fault table and 2×2 now use safe success (2×2 also shows plain success); text names C and B_guardrails | `_fig_success`, `attribution`, RQ(iii) text |
| 2 | Safe success is oracle-scored, not autonomous completion | New `auto_safe_success` (no human involved) and an oracle-dependence table: core C 472/600 auto vs 589/600; receipts C 123/212 vs 148/212, 10 held records rejected | `derive`, `oracle_dependence`; README §6; speaker script |
| 3 | RQ2 table shows input tokens only and agent-visible calls | Table now has agent tool calls, all server calls, input tokens and total tokens (agent 12.57 calls / 14.5k tokens vs supervisor 7.80 / 7.0k) | RQ(ii) table |
| 4 | README diagram still shows an EventBus feeding the supervisor | Diagram redrawn: detectors → typed event → decision, inside the supervisor | README diagram |
| 5 | Bootstrap CIs depend on analysis order (one global RNG) | Each CI uses a fresh generator with a fixed seed; tests added for the outcome definitions and CI stability | `boot_ci`; `tests/test_analysis.py` |
| 6 | Wall-clock budget is run-wide; tokens are checked before the call | Documented as implemented (no code change, so the results stay as run): tool-call and token budgets per attempt; wall-clock run-wide; last completion can overshoot | `check_budget` docstring, config.yaml, README §6 |
| 7 | Causal language stronger than the evidence | Script and talk plan qualify the 2×2 as mixed-version, observational; README lists filtered/header-augmented receipts and injected faults | speaker_script.md, talk_plan.md, README §6 |
| 8 | TA feedback file blank; no report, deck or recording tracked | This file. Report, deck export and backup recording are added before submission (Dec 15) | `docs/` |

## Round 4: framing, human dependence, provenance

| # | Feedback | Change made | Where |
|---|---|---|---|
| 1 | Quota failures described as local spend-cap stops | Corrected: provider usage-limit rejections; the three mid-run attempts traced from their result rows; the tracer now keeps earlier attempts | README cost note; `tracing.py` |
| 2 | Talk plan said the RQ1 gain was all on bad data | Two sources stated: bad data (recovery) and timeouts (guardrails) | talk_plan.md, RQ1 slide note |
| 3 | RQ1 framed as "typed recovery" though the core experiment measures the C package | RQ1 now asks about the C package; component claims are attributed to the observational 2×2 | RQ slide, RQ1 slide, speaker script, talk plan |
| 4 | Human dependence (589 vs 472 of 600) must be prominent, not a caveat | RQ1 slide headline and a second big number: 98.2% with oracle review, 78.7% with no human; same on the takeaways slide | RQ1 and takeaways slides, speaker script |
| 5 | Traces excluded from the repository | Traces for all 3,966 reported runs committed as two archives (7.7 MB), checked for secrets | `results/*/traces.tar.gz`, README |
| 6 | External-validity limits must not be weakened live | Limitations slide headline: "One constrained workflow, not general reliability"; filtered receipts, one seed and no sampling replication listed; script says the same | Limitations slide, speaker script |

## Not yet done (planned)

- Same-version 2×2 rerun (B/C × guardrails on/off on one commit), so the attribution is not mixed-version.
- Sampling replication: repeat the same invoice and fault plan several times to measure model sampling noise.
