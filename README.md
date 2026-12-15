# Self-Healing AI Agents: Fault-Tolerant Tool Use with Adaptive Error Recovery

CSCI-GA 3033-091, Fall 2026 final project (Mayank Garg, mg8948).

A tool-using LLM agent processes invoices through an MCP server. Faults (timeouts, malformed JSON,
inconsistent data) are injected inside the tool handlers. A **deterministic supervisor** outside the model
classifies each tool result into a typed event and decides when to retry, repair, restore a checkpoint, or
**pull back**. Write guardrails (validation tokens, idempotency keys, review holds) and a human-review CLI
stop unsafe writes.

```
           ┌──────────── LLM agent (Claude, function calling) ────────────┐
           │ read_invoice → extract → validate_invoice → write_record     │
           └───────────────┬───────────────────────────────▲──────────────┘
                tool calls │                               │ tool results (+ recovery guidance)
           ┌───────────────▼───────────────────────────────┴──────────────┐
           │ Supervisor (deterministic): detectors → typed event → decision│
           │ TIMEOUT→backoff  PARSE/SCHEMA→repair, 1 LLM re-prompt         │
           │ ARITH/CONSIST→restore checkpoint + re-extract                 │
           │ BUDGET/NO_PROGRESS→emergency_pullback → re-run once → escalate│
           └───────────────┬──────────────────────────────────────────────┘
                MCP (stdio) │  or direct calls (overhead experiment)
           ┌───────────────▼──────────────────────────────────────────────┐
           │ MCP server: workflow + recovery tools, seeded fault injector, │
           │ guardrails (token, idempotency, holds), SQLite records/reviews│
           └──────────────────────────────────────────────────────────────┘
```

## 1. Prerequisites

| Need | Version / note |
|---|---|
| macOS or Linux | tested on macOS (Apple silicon) |
| [uv](https://docs.astral.sh/uv/) | installs Python 3.12 and all deps |
| Anthropic API key | only for real runs; tests, smoke runs and demo rehearsal are offline |
| Disk / hardware | < 500 MB, any laptop; no GPU |

**API cost.** Default model `claude-haiku-5-5` ($0.10 / $0.50 per M input/output tokens).
The reported results are **3,966 valid runs**: 3,330 synthetic-invoice runs in `results/main`
(**$4.43**, 29.5M input + 3.0M output tokens) and 636 real-receipt runs in `results/receipts` (**$0.83**).
Total about **$5.26**, plus about $0.22 of pilots and **$0.70** for the Dec 12 extra experiments (500 runs in `results/rerun`, reported separately in [docs/extra_experiments.md](docs/extra_experiments.md)). Separately, 1,029 attempts failed as `llm_error`
because the **provider** rejected requests (HTTP 400, "reached your specified API usage limits"); this is
the account's usage limit at Anthropic, not this project's `SELFHEAL_MAX_USD` cap, which never fired.
1,026 were rejected on their first LLM call (no usage). Three `core.C.external.timeout.t29` attempts were
already mid-run: s0 and s1 had made 2 LLM calls (a TIMEOUT, one backoff retry, one supervisor call) and
s2 one call, before the next call was rejected. Together they used 7,702 input + 540 output tokens
(about $0.001), which is inside the $4.43. Their history comes from their `runs.jsonl` rows; their
per-call trace files were overwritten by the re-runs (the tracer now keeps `*.attemptN.jsonl` instead). All 1,029 were re-run to completion, are disclosed in
`summary.md`, and are excluded from every metric. The project's own cap (`SELFHEAL_MAX_USD`, default
$15) stops a run once reached; actual spend is in `<results>/spend.json`.

## 2. Setup (one time)

```bash
git clone https://github.com/mayankgrg/self-healing-agents.git
```
```bash
cd self-healing-agents
```
```bash
make setup
```
Then edit `.env` and set `ANTHROPIC_API_KEY` (or run `ant auth login` and leave it unset).
Also set `SELFHEAL_SECRET` to any random string.

```bash
make data
```
```bash
make test
```
```bash
make preflight
```
`make preflight` checks deps, data, the MCP server handshake, and one offline run per fault type.
When your key is set, run one real call (costs a fraction of a cent):
```bash
make preflight-live
```

## 3. Run the experiments

See the plan and cost first (the estimate assumes 4,000 tokens per run; measured use was higher, so the
3,330 runs cost $4.43 rather than the estimated $2.00):
```bash
make dry-run
```
Offline rehearsal of the full pipeline with the scripted mock agent (numbers are **not** results):
```bash
make smoke
```
Real runs (resumable; re-running skips completed run_ids):
```bash
make core
```
```bash
make trigger
```
```bash
make ablations
```
```bash
make overhead
```
Or all 3,330 synthetic-invoice runs at once (`WORKERS=4` by default; ~1 hour at 4 workers):
```bash
make all
```
Analyse:
```bash
make analyze
```
The real-receipt experiment (`make receipts` rebuilds the data, which is also committed):
```bash
make real
```
The two follow-up experiments (same-version 2×2 and sampling replication) run only by name:
```bash
uv run python experiments/run_matrix.py --experiment same_version_2x2 --out results/rerun --workers 4 --resume
```
```bash
uv run python experiments/run_matrix.py --experiment sampling_replication --out results/rerun --workers 4 --resume
```
Outputs in `results/main/summary/`: `summary.md` (all tables), `metrics_by_*.csv`,
`detector_confusion.csv`, `trigger_source.csv`, `guardrail_replay.csv`, `success_by_scenario.png`.

| Experiment | Configs | Runs | Answers |
|---|---|---|---|
| `core` | A, B, C × 4 scenarios × 50 tasks × 3 seeds | 1,800 | RQ i |
| `trigger_source` | C with pullback `none` / `agent` / `external`, persistent faults, 20 tasks × 3 seeds | 180 | RQ ii |
| `ablation_no_llm_repair` | C without LLM re-prompt | 300 | contribution of LLM repair |
| `ablation_b_detectors` | B's fixed retries gated by C's detectors | 150 | detectors vs typed recovery |
| `mcp_overhead` | C over direct Python calls, fault-free | 150 | cost of MCP |
| `ablation_guardrails` | B with guardrails, C without, on timeout and inconsistent (added after review) | 600 | recovery vs guardrails (2×2 with core B/C) |
| `checkpoint_drift` | A, B, C; source changes after validation (added after review) | 150 | checkpoint restore |
| **Total in `results/main`** | | **3,330** | |
| `real_receipts` (`make real`, `results/receipts`) | A, B, C × 4 scenarios × 53 CORD receipts × 1 seed | 636 | real documents |

All settings (budgets, thresholds, policies, run counts) live in [experiments/config.yaml](experiments/config.yaml).

## 4. Demo

```bash
make demo
```
Injects a **persistent** timeout on invoice INV-0003 and streams: tool calls → `TIMEOUT` events → backoff
retries → `NO_PROGRESS` trigger → **emergency pullback** → re-run → second pullback → escalation, then opens
the review queue (approve / edit / reject). Rehearse offline with `make demo-mock`. More scenarios:
[demo/sample_inputs.json](demo/sample_inputs.json). Review queue on its own:
```bash
make review
```

**Expected output.** `make demo-mock` needs no key and ends with a result like this:
```
"status": "terminated", "success": false, "unsafe_writes": 0, "escalated": true,
"pullbacks": 2, "trigger_delay_calls": 3, "tool_calls": 8
```
`success: false` is the intended outcome: the fault never clears, so the right behaviour is to write nothing
unsafe and hand the invoice to a person. In the review queue, `a` approves, `e` edits and `r` rejects (see
the prompt on screen).

A transient fault that typed recovery fixes:
```bash
uv run python demo/demo.py --fault inconsistent --transient
```

**Web page.** The same runner with a browser front end, on this computer only:
```bash
make ui
```
Open http://127.0.0.1:8765, pick a sample invoice (or paste one), choose a configuration and a fault, and
press Run. The page shows the tool calls, typed events, supervisor decisions, saved records and review
queue. Choose the mock provider to use it without a key (synthetic samples only). Uploading a PDF or image
calls the real model to transcribe it; that upload path has no automated test. Pasted text goes to the
model as it is, so paste only documents you trust.

**If the demo fails.** A network or key problem prints `Model API error`; run `make demo-mock` instead.
Each run starts by clearing `results/demo`.

## 5. Repository map

| Path | What |
|---|---|
| `src/selfheal/tools_impl.py` | Tool handlers, fault application, guardrails, SQLite store |
| `src/selfheal/mcp_server.py` | MCP server (Python MCP SDK v2, stdio) |
| `src/selfheal/gateway.py` | MCP client / direct-call transports + watchdog deadline |
| `src/selfheal/events.py` | Event codes, precedence, EventBus, detectors (incl. NO_PROGRESS) |
| `src/selfheal/supervisor.py` | Recovery policy per code; budgets; supervisor-triggered pullback |
| `src/selfheal/runner.py` | Agent loop, pullback / re-run / escalation, parallel workers |
| `src/selfheal/llm.py` | Anthropic client, offline MockLLM, spend cap |
| `src/selfheal/scoring.py` | Success, unsafe writes, trigger delay, detector labels (oracle reviewer) |
| `src/selfheal/review_cli.py` | Human-review CLI |
| `src/selfheal/schema.py`, `invoices.py`, `receipts.py`, `prompts.py` | Record schema and checks, data builders, all prompts |
| `demo/` | CLI demo, web page, sample inputs |
| `data/` | Synthetic invoices and CORD receipts, with `README.md` |
| `results/` | Raw results, summaries, figures and trace archives |
| `report/` | IEEE report (LaTeX source and PDF) |
| `docs/` | [Architecture and interfaces](docs/architecture.md), [TA feedback](docs/ta_feedback.md), error analysis, real receipts, extra experiments |
| `experiments/` | Run matrix, config, analysis |
| `tests/` | Unit, integration (incl. real MCP transport) and demo smoke tests; `make test`, offline |

Every run writes a JSONL trace (`results/<dir>/traces/<run_id>.jsonl`) with the fault plan, prompts,
LLM turns, tool calls, events, decisions, the Git commit and config hash. The loose trace folders are
git-ignored, but the traces behind every reported run are committed as archives so the case studies and
failure narratives can be checked without re-running paid experiments:
`results/main/traces.tar.gz` (3,330 traces, 6.2 MB), `results/receipts/traces.tar.gz` (636, 1.5 MB) and
`results/rerun/traces.tar.gz` (500).
They were checked for the API key, `SELFHEAL_SECRET` and local paths before committing. Unpack with:
```bash
tar -xzf results/main/traces.tar.gz -C results/main
```
The 1,029 superseded quota-failed attempts have no surviving traces (see the cost note above).

## 6. Reproducibility notes and known limitations

- **Temperature.** The proposal specifies temperature 0, but current Claude models reject non-default
  sampling parameters, so none is sent. Reproducibility relies on seeded fault plans, logged prompts/model/
  config, and paired comparisons (same task + seed across configs). Report this in the methodology.
- **Mock agent.** `--provider mock` is a scripted parser for testing the harness. Never report its numbers.
- **Oracle reviewer.** In experiments a held record is approved iff it equals ground truth; this overstates
  human accuracy. Human-in-the-loop load is reported as three separate rates: holds (a policy rule,
  mostly the value threshold), fault escalations (human-review requests after termination), and silent
  stops (no record and no escalation).
- **Primary outcome** is safe success: the correct record is in the ledger and nothing unsafe was written.
  Plain success (correct record present, possibly alongside a duplicate) is secondary. Safe success is
  **oracle-scored**: a held record counts only because the oracle approves it. `auto_safe_success` (no
  human involved) is reported next to it: core C 472/600 auto vs 589/600 oracle-scored; receipts C
  123/212 vs 148/212 (10 more held records were rejected by the oracle). It is not an autonomous
  completion rate.
- **Attribution (2×2)** in the core runs mixes code versions (core B/C and the guardrail ablation ran on
  different commits). A same-version rerun (400 runs, one seed, [docs/extra_experiments.md](docs/extra_experiments.md))
  shows the same pattern: guardrails remove all duplicates (17 → 0 on timeouts) and typed recovery lifts
  bad-data success from 0 to 43–44 of 50. It is still one seed and 50 invoices per cell, so it supports
  which part of C does what, not precise effect sizes.
- **Budgets.** Tool-call and token budgets are per attempt (reset after a pullback); the wall-clock budget
  is measured from run start and is not reset. Tokens are checked before each LLM call, so the last
  completion can overshoot. Supervisor calls are outside the agent budget; RQ2 reports server calls and
  input+output tokens.
- **Real receipts** are a filtered subset (53 of 100 CORD receipts that fit the schema) with an added
  header; faults on them are still injected.
- **Seeds** vary the fault plan, not the model's sampling. Each run is one draw from the model; intervals
  do not separate sampling noise from invoice and fault-plan variation. A replication of C with the same
  fault plan (100 runs, [docs/extra_experiments.md](docs/extra_experiments.md)) measured it directly: the
  rate was identical (43/50 and 43/50 on bad data, 50/50 on timeouts), but 12 of 50 bad-data invoices
  changed outcome between draws, so per-invoice results on bad data are about 76% reproducible.
- **Idempotency** is checked within a run, keyed on (run_id, idempotency_key), with no database constraint.
  It shows the injected retry-after-timeout duplicate is blocked, not production idempotency.
- **Re-runs** of a crashed run_id delete that run's earlier records (harness hygiene so each run is scored
  once); this is not a model of real resumption.
- **Injected faults** may not match real API failures (limitation), on synthetic and real documents alike.
- **Timeouts** are simulated with a 1.5 s delay against a 1.0 s watchdog; timeouts on `write_record`
  happen *after* commit, which is how duplicates arise without idempotency keys.
- **Writes after a pullback are held** for review (conservative reading of "follows a terminated run").

## 7. Troubleshooting

| Symptom | Fix |
|---|---|
| `MCP server failed to start` | run `uv run selfheal-server` directly to see the error; check `data/invoices.json` exists (`make data`) |
| `spend cap reached` | raise `SELFHEAL_MAX_USD` in `.env` or use a new `OUT=` dir |
| Many `llm_error` rows (429s) | lower `WORKERS=2`; then re-run the same make target (resume retries errored runs) |
| Interrupted run | re-run the same command; `--resume` skips completed run_ids |
| Want a clean slate | delete the results dir (`rm -rf results/main`) |
| Fallback if MCP misbehaves | set `transport: direct` on a policy in `config.yaml` (same tools, no MCP) |
