# TA feedback and how it was addressed

Suggestions from the TA at the proposal discussion, and how the final system addresses each.

| Suggestion | What was done |
|---|---|
| Serve workflow and recovery tools from one MCP server | `src/selfheal/mcp_server.py`; overhead measured against direct calls |
| Drive recovery by external typed events with a fixed precedence | `events.py`, `supervisor.py`; the model never classifies failures |
| Compare external triggers with the agent calling the same pullback | `trigger_source` experiment, 180 runs |
| Add write guardrails and human escalation, and measure them | Validation token, idempotency key, holds, review CLI; threshold replay |
| Report detector labels, trigger delay, escalation rate; paired tests | `results/main/summary/summary.md` |
| Ablate LLM repair and B with C's detectors; measure MCP overhead | `ablation_no_llm_repair`, `ablation_b_detectors`, `mcp_overhead` |
| State the oracle reviewer and synthetic faults as risks | Results also reported without the reviewer; real-receipt replication; limitations |
| Stretch goal: prompt the reviewer through MCP elicitation | Not built; review uses the CLI (`make review`) and web page (`make ui`) |
