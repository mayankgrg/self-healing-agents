# Architecture and interfaces

## Flow of one run
1. `runner.run_task` starts a run: it builds the fault plan from `(scenario, task, seed)`, registers it with the
   tool server and sends the model the system and task prompts (`prompts.py`).
2. The model asks for a tool. `gateway` sends the call (MCP over stdio, or a direct Python call) under a
   1.0 s watchdog and parses the JSON reply.
3. `events` labels a failed reply with one code. `supervisor` maps the code to a bounded recovery and puts
   guidance into the tool result the model reads.
4. On `BUDGET` or `NO_PROGRESS`, the run is pulled back once, then terminated and sent to review.
5. `scoring` compares the ledger with the ground truth.

## Tools the model sees (`mcp_server.py`, implemented in `tools_impl.py`)
| Tool | Returns |
|---|---|
| `read_invoice(invoice_id)` | the source document text |
| `validate_invoice(record)` | `validation_token` (HMAC of this exact record) or an error |
| `write_record(record, validation_token, idempotency_key)` | `committed`, `held` or `duplicate_ignored` |
| `save_checkpoint(label, data)` / `restore_checkpoint(label)` | stored validated state |
| `emergency_pullback(reason)` | cancels the attempt; later writes are held |
| `request_human_review(reason, record)` | a review ticket |

Tools named `admin_*` are for the harness only: they are not shown to the model and are refused if called.

## Non-obvious choices
- **The supervisor is called directly** after each tool result; it is not a separate event-bus subscriber.
- **Precedence** (`TIMEOUT > PARSE > SCHEMA > ARITH > CONSIST > BUDGET > NO_PROGRESS`) gives one result one label.
- **Only validated records become checkpoints**, so a restore never brings back unchecked data.
- **Budgets** reset after a pullback, except the wall-clock limit, which covers the whole run.
- **Write timeouts happen after the commit**, which is the case that produces duplicates.
- **Temperature is not sent:** current Claude models reject non-default sampling parameters.

## Extending it
- New fault: add it to `faults.py` and apply it in the matching handler in `tools_impl.py`.
- New event or recovery: add the code and precedence in `events.py`, then the action in `supervisor.py`.
- New configuration or experiment: add it to `experiments/config.yaml`; no code change is needed to combine
  existing recovery options.
