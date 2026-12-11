# Demo talk plan: 15-minute slot including Q&A (Dec 11, 2026)

Target: about 10:30 of talk and demo, then about 4:30 for questions. Speaker notes are in each slide's notes.

| # | Slide | Time | Ends by | One line to land |
|---|---|---|---|---|
| 1 | Cover | 0:20 | 0:20 | A supervisor that types the failure, guards the writes and can pull back beats blind retries, in one invoice workflow. |
| 2 | Problem | 1:00 | 1:20 | Three failure kinds need three responses: transient, bad data, side effects. |
| 3 | Research questions | 0:45 | 2:05 | RQ1 the C package vs fixed retries, RQ2 who triggers, RQ3 guardrails; each a hypothesis we could get wrong. |
| 4 | Architecture | 1:00 | 3:05 | One LLM, one MCP server; faults injected inside tools; the supervisor decides, not the model. |
| 5 | Recovery map | 0:45 | 3:50 | Each event type maps to one action, with a hard limit. |
| 6 | Experiment design | 0:40 | 4:30 | 3,330 real-model runs, paired across A/B/C. |
| 7 | RQ1 results | 1:00 | 5:30 | Safe success 66.5% → 98.2% with an oracle reviewer, 78.7% with no human (19.5% of runs held). Two sources: bad data (0% → 93%, recovery) and timeouts (66% → 100%, guardrails block duplicates). Malformed JSON the model fixes itself. |
| 8 | RQ2 results | 0:35 | 6:05 | The supervisor pulls back in 3 calls against 6.9, at half the tokens. |
| 9 | Attribution | 0:35 | 6:40 | In the 2×2 ablation (mixed versions, observational), guardrails account for duplicates and recovery for the bad-data gain. |
| 10 | Real receipts | 0:45 | 7:25 | On 53 real receipts both effects hold, but recovery wins less: 42% against 93% on synthetic. |
| 11 | **Live demo** (`make demo`) | 2:20 | 9:45 | TIMEOUT → backoff → pullback → re-run → escalate → approve in the CLI. |
| 12 | Limitations | 0:30 | 10:15 | One constrained workflow, not general reliability: one model, injected one-shot faults, filtered receipts, no sampling replication, oracle reviewer. |
| 13 | Takeaways | 0:20 | 10:35 | Type the failure, trigger from outside, guard the writes. Then questions. |

## Demo fallback (decide within 20 s)
1. `make demo` (live API). Run `make preflight-live` the morning of the demo.
2. If the API or network fails: `make demo-mock` (scripted agent, no key).
3. Last resort: the backup recording, **announced as a recording** (the rubric requires the label).

## Likely questions → backup slide
| Question | Slide |
|---|---|
| How does this relate to prior work? | sota |
| Who is this for? | audience |
| How do the guardrails work? / do holds block good records? | guardrails, rq3 |
| How do you score success and safety? | metrics |
| Does the LLM repair step matter? Is MCP slow? | extras |
| What does it cost? How does it scale? | tradeoff |
| Show one run end to end | case |
| Why did runs fail? | errors |
| Was the checkpoint restore ever tested? | drift |
| Are 3 seeds × 50 invoices independent? | limits (invoice-level sign test, p ≈ 2×10⁻¹⁵) |
| Did C win only because of guardrails? | attribution |
| Is this only synthetic? | real (docs/real_receipts.md) |
