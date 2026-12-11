# Defense: TA review, round 2 (Dec 10, 2026)

Every number below was recomputed from `results/main/runs.jsonl` and `results/receipts/runs.jsonl`.

## 1. Why does a run with a duplicate write count as a success?
It shouldn't, and we accept the point. Our "success" asks whether the correct record ended up in the
ledger; a user would also require that nothing wrong was written. We already computed the strict
version: the RQ1 slide shows "success with no unsafe write" next to plain success. Making the strict
version the headline *widens* C's lead, because only A and B write duplicates:

| Workload | A | B | C |
|---|---|---|---|
| Synthetic core: success | 75.0% | 75.0% | 98.2% |
| Synthetic core: **safe success** (correct and no unsafe write) | **66.5%** | **66.5%** | **98.2%** |
| Real receipts: success | 62.7% | 63.2% | 69.8% |
| Real receipts: **safe success** | **54.7%** | **54.7%** | **69.8%** |

**Fix (no new runs):** report safe success as the primary metric, with plain success as secondary.
With safe success, paired C-vs-B on core is 190 runs to 0 (+31.7 points). Per invoice, C is ahead on
50 of 50 (sign test p ≈ 1.8×10⁻¹⁵). On receipts, C is ahead on 26 receipts and behind on 2 (p ≈ 3×10⁻⁶).

## 2. Why are high-value holds labelled as escalation?
That was a naming error, and we accept the point. In core and on receipts, all of C's "escalations"
(117 and 35) are holds, and every one is an over-threshold hold ($5,000 or IDR 68,000). None of the held
runs had a repair or a pullback. The deck already describes these as review load from holds (tradeoff
and RQ3 slides), but the summary column is called `escalation_rate`.

Fault-driven escalation is exercised, just not in those two workloads. In the persistent-fault
experiment (trigger_source), 75 of 180 runs ended terminated with a human-review request: 38 with the
supervisor trigger and 37 with the agent trigger. In core there were no fault-driven terminations and no
human-review requests. That does not mean every fault was resolved: C still had 11 silent stops in
core.

**Fix (no new runs):** split the metric into three: hold rate, fault escalation rate (human-review
requests), and silent-stop rate (no write and no escalation). Silent stops by workload:

| Workload | A | B | C |
|---|---|---|---|
| Core | 150 | 150 | 11 |
| Receipts | 54 | 54 | 30 |

## 3. What is the causal estimand of C versus B?
The core comparison estimates the effect of the **full C package against B**: detectors, typed recovery,
LLM repair, guardrails and supervisor pullback, under one-shot injected faults on these invoices with
this model. The parts are separated only where an ablation exists:

| Component | Isolated by | Result |
|---|---|---|
| Guardrails | ablation_guardrails (2×2) | Removes all duplicates under either recovery; bad-data success unchanged within B (0%) |
| Detectors + typed recovery (as one bundle) | Same 2×2, recovery axis | Bad-data success 0% → 84–93% |
| Detectors alone (on B) | ablation_b_detectors | Do not prevent duplicates (31.4% unsafe vs 34.0%) |
| LLM repair | ablation_no_llm_repair | No evidence of a measurable effect. Paired on inconsistent data (150 pairs): C alone succeeds 7, the no-repair version alone succeeds 11, both succeed 132; two-sided McNemar p ≈ 0.48. On malformed JSON both succeed in all 150 |
| Pullback trigger | trigger_source (persistent faults) | Among runs that pulled back and terminated: supervisor-triggered delay 3 calls (n = 38) vs 6.86 for agent-triggered (n = 37) |

**Not isolated:** typed recovery without detectors (it cannot run without them). The 2×2 also mixes
code versions: the new cells ran at b171b15, the original ones at 965fb3b.

**Fix (about $0.50, about 600 runs):** re-run the original B and C cells at the current commit, so the
2×2 uses one version.

## 4. How do fault-plan seeds speak to LLM variability?
They don't, and we accept the point. The seed sets the fault plan (where the fault lands and how the
record is perturbed), not the model's sampling. Each run is a single draw from the model, so our
intervals mix invoice, fault-plan and sampling variation without separating them. The invoice-level
sign test (C ≥ B on 50 of 50 invoices) is robust to that, but it is not an estimate of sampling noise.

**Fix (about $0.15, about 100 runs):** a replication experiment. Run 10 invoices × 5 identical repeats
× B and C on the inconsistent scenario, with the same task, fault plan and seed. This measures
run-to-run variability directly.

## 5. Who subscribes to the event bus?
Nobody. `EventBus.subscribe` exists, but the supervisor detects, publishes and decides in one call
path, and its docstring wrongly says it "subscribes". The accurate term is **deterministic supervisor
control, outside the model**. RQ2 compares *who decides to pull back* (the supervisor's fixed rule
versus the model), not a decoupled pub/sub monitor.

**Fix (no new runs):** rename "external event trigger" to "supervisor-triggered pullback", correct the
docstring, and narrow the architecture slide. We would rather narrow the claim than add a token
subscriber.

## 6. Why is deleting prior records on a resumed run faithful enough?
It isn't a model of real resumption, and we don't claim it is. The deletion is harness hygiene: when
a crashed run is re-run under the same run_id, its half-finished attempt is wiped so the run is scored
once. Each run is meant to be an isolated trial. As you found, the three superseded attempts that made
tool calls wrote nothing, so no reported safety count changed. Idempotency is likewise scoped to
(run_id, idempotency_key) with no database constraint. The defensible claim is that C blocks the
injected retry-after-timeout duplicate *within a run*, not that it provides production idempotency.

**Fix (no new runs):** narrow the claim in the README, slides and report. We considered a database
UNIQUE constraint, but it would also block the duplicates the unguarded baselines A and B must be able
to write, so we only document the limit.

## Other points
- **Detector accuracy:** we agree it is an instrumentation-consistency check. Faults produce the error
  forms the detectors map from. We will rename it "event-labelling check" and state the dependency
  you note: the supervisor only sees failures the agent surfaces by calling a tool. The silent stops
  are exactly that gap: 11 in core, and 30 on receipts, 24 of them in the inconsistent-data scenario.
- **Unequal hidden work:** C's supervisor adds 1.49 tool calls per run on core (1.14 on receipts)
  outside the agent budget. These use no LLM tokens, so the token budget is equal; the tool-call budget
  is not. We will report total server calls and drop "equal budget" except for tokens.
- **Silent stops:** we agree. They number 11 in core and 30 on receipts for C (A and B: 150 and 54).
  "Escalate any run that ends with no record" is the first fix in our error analysis. It has not been
  applied to the reported runs.
- **Submission readiness:** the deck is a claude.ai artifact, the backup recording is being made on
  Dec 10, and the report is due Dec 15. TA_FEEDBACK.md is for your feedback; this file answers it.
