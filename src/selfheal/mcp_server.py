"""MCP server (Python MCP SDK, stdio) exposing workflow + recovery tools over ToolService.

Run standalone (e.g. with MCP Inspector):  uv run selfheal-server
Env: SELFHEAL_DB, SELFHEAL_INVOICES, SELFHEAL_SECRET, SELFHEAL_FAULT_DELAY
"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer  # MCP Python SDK v2 (FastMCP was renamed MCPServer)

from .tools_impl import ToolService

RECORD_DOC = (
    "record: object with exactly these fields: invoice_id (e.g. 'INV-0007'), vendor_name (string), "
    "invoice_date ('YYYY-MM-DD'), currency (3-letter code, e.g. 'USD'), "
    "line_items (list of {description: string, quantity: number, unit_price: number, amount: number}), "
    "subtotal (number), tax (number), total (number). Use JSON numbers, not strings."
)


def build_server(svc: ToolService) -> MCPServer:
    mcp = MCPServer("selfheal-invoices", log_level="WARNING")

    @mcp.tool(description="Fetch the source document for an invoice. Returns JSON {ok, invoice_id, document}.")
    def read_invoice(invoice_id: str) -> str:
        return svc.read_invoice(invoice_id)

    @mcp.tool(description="Validate an extracted invoice record (schema, arithmetic, consistency). "
                          "On success returns {ok: true, validation_token}. " + RECORD_DOC)
    def validate_invoice(record: dict) -> str:
        return svc.validate_invoice(record)

    @mcp.tool(description="Write a validated record to the accounting database. Requires the validation_token "
                          "returned by validate_invoice for this exact record and the idempotency_key given in the "
                          "task. Returns {ok, status: committed|held|duplicate_ignored, record_id}. " + RECORD_DOC)
    def write_record(record: dict, validation_token: str = "", idempotency_key: str = "") -> str:
        return svc.write_record(record, validation_token or None, idempotency_key or None)

    @mcp.tool(description="Save a named checkpoint of trusted state.")
    def save_checkpoint(label: str, data: dict) -> str:
        return svc.save_checkpoint(label, data)

    @mcp.tool(description="Restore a named checkpoint (default 'trusted').")
    def restore_checkpoint(label: str = "trusted") -> str:
        return svc.restore_checkpoint(label)

    @mcp.tool(description="Emergency pullback: call this when the task is stuck (the same failure keeps "
                          "repeating or no progress is being made). Cancels the current attempt, restores the last "
                          "trusted checkpoint, discards repair context, and restarts the task once.")
    def emergency_pullback(reason: str = "") -> str:
        return svc.emergency_pullback(reason)

    @mcp.tool(description="Escalate to a human reviewer with a reason and (optionally) the current record.")
    def request_human_review(reason: str, record: dict | None = None) -> str:
        return svc.request_human_review(reason, record)

    # ---- harness-only tools (filtered out before tools are shown to the LLM) ----
    @mcp.tool()
    def admin_begin_run(run_id: str, fault_plan: list[dict], guardrails: bool = True,
                        hold_threshold: float = 5000.0) -> str:
        return svc.admin_begin_run(run_id, fault_plan, guardrails, hold_threshold)

    @mcp.tool()
    def admin_mark_repaired() -> str:
        return svc.admin_mark_repaired()

    @mcp.tool()
    def admin_mark_terminated() -> str:
        return svc.admin_mark_terminated()

    @mcp.tool()
    def admin_end_run() -> str:
        return svc.admin_end_run()

    return mcp


def main() -> None:
    from dotenv import load_dotenv

    load_dotenv()
    build_server(ToolService.from_env()).run()  # stdio transport


if __name__ == "__main__":
    main()
