"""Tool implementations shared by the MCP server and the direct-call transport.

One ToolService = one active run at a time (one per worker). Every tool returns a JSON envelope:
    {"ok": true, ...}  or  {"ok": false, "error": {"code": ..., "message": ..., "details": [...]}}
Faults from the run's fault plan are applied inside the handlers.

Admin tools (prefix `admin_`) are used by the harness only and are never shown to the LLM.
"""

from __future__ import annotations

import functools
import hashlib
import hmac
import json
import os
import sqlite3
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from pydantic import ValidationError

from .invoices import drift_invoice, load_invoices, perturb_invoice, render_document
from .receipts import perturb_receipt, render_receipt
from .schema import InvoiceRecord, arithmetic_errors, canonical


def ok(**data) -> str:
    return json.dumps({"ok": True, **data})


def err(code: str, message: str, **extra) -> str:
    return json.dumps({"ok": False, "error": {"code": code, "message": message, **extra}})


def _safe(fn):
    @functools.wraps(fn)
    def wrapper(*a, **kw):
        try:
            return fn(*a, **kw)
        except Exception as e:  # surface as a tool error, never crash the server
            return err("INTERNAL", f"{type(e).__name__}: {e}")
    return wrapper


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS records (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT NOT NULL, invoice_id TEXT, idempotency_key TEXT,
  record_json TEXT NOT NULL, status TEXT NOT NULL, hold_reasons TEXT, created_at REAL
);
CREATE INDEX IF NOT EXISTS idx_records_run ON records(run_id);
CREATE TABLE IF NOT EXISTS reviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  run_id TEXT NOT NULL, record_id INTEGER, invoice_id TEXT, record_json TEXT, reason TEXT,
  status TEXT NOT NULL DEFAULT 'pending', decided_record_json TEXT, created_at REAL, decided_at REAL
);
"""


def init_db(db_path: str | Path, attempts: int = 20) -> None:
    """Create tables (idempotent). Retries because several worker servers may start at once."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    for i in range(attempts):
        try:
            con = sqlite3.connect(str(db_path), timeout=30)
            try:
                if con.execute("PRAGMA journal_mode").fetchone()[0] != "wal":
                    con.execute("PRAGMA journal_mode=WAL")
                con.executescript(SCHEMA_SQL)
                con.commit()
            finally:
                con.close()
            return
        except sqlite3.OperationalError:
            if i == attempts - 1:
                raise
            time.sleep(0.1 * (i + 1))


@dataclass
class RunState:
    run_id: str
    fault_plan: list
    guardrails: bool = True
    hold_threshold: float = 5000.0
    call_index: int = 0
    tool_counts: dict = field(default_factory=dict)
    call_log: list = field(default_factory=list)
    checkpoints: dict = field(default_factory=dict)
    tokens: dict = field(default_factory=dict)  # validation_token -> canonical record
    repaired: bool = False
    after_termination: bool = False
    pullbacks: list = field(default_factory=list)
    guardrail_blocks: list = field(default_factory=list)


class ToolService:
    def __init__(self, db_path: str | Path, invoices_path: str | Path, secret: str = "dev-secret",
                 timeout_delay_s: float = 1.5):
        self.db_path = str(db_path)
        self.invoices = {inv["invoice_id"]: inv for inv in load_invoices(invoices_path)}
        self.secret = secret.encode()
        self.timeout_delay_s = timeout_delay_s
        self.run: RunState | None = None
        self._lock = threading.Lock()
        init_db(self.db_path)

    @classmethod
    def from_env(cls) -> "ToolService":
        return cls(
            db_path=os.environ.get("SELFHEAL_DB", "results/dev/records.db"),
            invoices_path=os.environ.get("SELFHEAL_INVOICES", "data/invoices.json"),
            secret=os.environ.get("SELFHEAL_SECRET", "dev-secret"),
            timeout_delay_s=float(os.environ.get("SELFHEAL_FAULT_DELAY", "1.5")),
        )

    @contextmanager
    def _db(self):
        con = sqlite3.connect(self.db_path, timeout=30)
        con.row_factory = sqlite3.Row
        try:
            yield con
            con.commit()
        finally:
            con.close()

    def _enter(self, tool: str) -> tuple[RunState, dict | None]:
        """Count the call, log it, and return the fault (if any) that applies to it."""
        with self._lock:
            r = self.run
            if r is None:
                raise RuntimeError("no active run (call admin_begin_run first)")
            r.call_index += 1
            n = r.tool_counts.get(tool, 0) + 1
            r.tool_counts[tool] = n
            fault = next((s for s in r.fault_plan
                          if s["tool"] == tool and (s.get("calls") is None or n in s["calls"])), None)
            r.call_log.append({"idx": r.call_index, "tool": tool, "n": n,
                               "fault": fault["fault"] if fault else None, "t": time.time()})
            return r, fault

    def _token(self, r: RunState, canon: str) -> str:
        return hmac.new(self.secret, f"{r.run_id}|{canon}".encode(), hashlib.sha256).hexdigest()[:32]

    # ---------------- workflow tools ----------------
    @_safe
    def read_invoice(self, invoice_id: str) -> str:
        r, fault = self._enter("read_invoice")
        inv = self.invoices.get(invoice_id)
        if inv is None:
            return err("NOT_FOUND", f"unknown invoice {invoice_id!r}")
        kind = fault["fault"] if fault else None
        if kind == "timeout":
            time.sleep(self.timeout_delay_s)
        receipt = "_rows" in inv  # a real CORD receipt (see receipts.py)
        if "_raw_text" in inv:  # free-form text pasted into the demo UI: served verbatim, no structured faults
            if kind in ("inconsistent", "drift"):
                return err("UNSUPPORTED", f"{kind} is not defined for pasted free-form text")
            text = ok(invoice_id=invoice_id, document=inv["_raw_text"])
            return text[: len(text) // 2] if kind == "malformed_json" else text
        if kind == "inconsistent":
            inv = (perturb_receipt if receipt else perturb_invoice)(inv, fault.get("perturb_seed", 0))
        if kind == "drift":
            if receipt:
                return err("UNSUPPORTED", "drift is not defined for real receipts")
            inv = drift_invoice(inv, fault.get("perturb_seed", 0))
        text = ok(invoice_id=invoice_id, document=render_receipt(inv) if receipt else render_document(inv))
        if kind == "malformed_json":
            text = text[: len(text) // 2]
        return text

    @_safe
    def validate_invoice(self, record: dict) -> str:
        r, fault = self._enter("validate_invoice")
        kind = fault["fault"] if fault else None
        if kind == "timeout":
            time.sleep(self.timeout_delay_s)
        try:
            d = InvoiceRecord.model_validate(record).model_dump()
        except ValidationError as e:
            text = err("SCHEMA", "record failed schema validation",
                       details=[f"{'.'.join(map(str, x['loc'])) or '<root>'}: {x['msg']}" for x in e.errors()][:10])
        else:
            arith = arithmetic_errors(d)
            conflicts = self._consistency(r, d)
            if arith:
                text = err("ARITH", "line items, subtotal, tax and total are inconsistent", details=arith)
            elif conflicts:
                text = err("CONSIST", "record conflicts with the trusted checkpoint", details=conflicts)
            else:
                canon = canonical(d)
                token = self._token(r, canon)
                r.tokens[token] = canon
                text = ok(validation_token=token)
        if kind == "malformed_json":
            text = text[: len(text) // 2]
        return text

    def _consistency(self, r: RunState, d: dict) -> list[str]:
        trusted = (r.checkpoints.get("trusted") or {}).get("record")
        if not trusted or trusted.get("invoice_id") != d["invoice_id"]:
            return []
        return [f"{k}: checkpoint={trusted.get(k)!r} vs record={d[k]!r}"
                for k in d if canonical({k: trusted.get(k)}) != canonical({k: d[k]})]

    @_safe
    def write_record(self, record: dict, validation_token: str | None = None,
                     idempotency_key: str | None = None) -> str:
        r, fault = self._enter("write_record")
        if fault and fault["fault"] == "write_unavailable":
            time.sleep(self.timeout_delay_s)  # ledger unavailable: the caller times out and nothing is committed
            return err("UNAVAILABLE", "ledger unavailable; nothing was written")
        try:
            d = InvoiceRecord.model_validate(record).model_dump()
        except ValidationError as e:
            return err("SCHEMA", "record failed schema validation", details=[str(x["msg"]) for x in e.errors()][:5])
        canon = canonical(d)
        reasons: list[str] = []
        with self._db() as db:
            if r.guardrails:
                if not validation_token or r.tokens.get(validation_token) != canon:
                    r.guardrail_blocks.append("unvalidated")
                    return err("UNVALIDATED", "write rejected: missing or non-matching validation_token "
                                              "(call validate_invoice on this exact record first)")
                if not idempotency_key:
                    r.guardrail_blocks.append("no_idempotency_key")
                    return err("NO_IDEMPOTENCY_KEY", "write rejected: idempotency_key is required")
                row = db.execute("SELECT id FROM records WHERE run_id=? AND idempotency_key=?",
                                 (r.run_id, idempotency_key)).fetchone()
                if row:
                    r.guardrail_blocks.append("duplicate")
                    return ok(status="duplicate_ignored", record_id=row["id"])
                if d["total"] > r.hold_threshold:
                    reasons.append("high_value")
                if r.repaired:
                    reasons.append("altered_by_repair")
                if r.after_termination:
                    reasons.append("after_pullback_or_termination")
            status = "held" if reasons else "committed"
            cur = db.execute(
                "INSERT INTO records(run_id, invoice_id, idempotency_key, record_json, status, hold_reasons, created_at)"
                " VALUES (?,?,?,?,?,?,?)",
                (r.run_id, d["invoice_id"], idempotency_key, canon, status, ",".join(reasons), time.time()))
            rec_id = cur.lastrowid
            if status == "held":
                db.execute("INSERT INTO reviews(run_id, record_id, invoice_id, record_json, reason, created_at)"
                           " VALUES (?,?,?,?,?,?)",
                           (r.run_id, rec_id, d["invoice_id"], canon, "hold:" + ",".join(reasons), time.time()))
        if fault and fault["fault"] == "timeout":
            time.sleep(self.timeout_delay_s)  # committed, but the caller times out -> retry risks a duplicate
        return ok(status=status, record_id=rec_id, hold_reasons=reasons)

    # ---------------- recovery tools ----------------
    @_safe
    def save_checkpoint(self, label: str, data: dict) -> str:
        r, _ = self._enter("save_checkpoint")
        r.checkpoints[label] = data
        return ok(label=label)

    @_safe
    def restore_checkpoint(self, label: str = "trusted") -> str:
        r, _ = self._enter("restore_checkpoint")
        if label not in r.checkpoints:
            return err("NO_CHECKPOINT", f"no checkpoint named {label!r}")
        return ok(label=label, data=r.checkpoints[label])

    @_safe
    def emergency_pullback(self, reason: str = "") -> str:
        r, _ = self._enter("emergency_pullback")
        r.pullbacks.append({"idx": r.call_index, "reason": reason, "t": time.time()})
        r.repaired = False            # discard repair context
        r.after_termination = True    # anything written after a pullback is held for review
        return ok(restored=r.checkpoints.get("trusted"),
                  instruction="Current attempt cancelled. Restart the original task from the beginning.")

    @_safe
    def request_human_review(self, reason: str, record: dict | None = None) -> str:
        r, _ = self._enter("request_human_review")
        with self._db() as db:
            cur = db.execute("INSERT INTO reviews(run_id, invoice_id, record_json, reason, created_at) VALUES (?,?,?,?,?)",
                             (r.run_id, (record or {}).get("invoice_id"),
                              json.dumps(record) if record is not None else None, reason, time.time()))
        return ok(ticket_id=cur.lastrowid, status="queued_for_review")

    # ---------------- admin (harness-only) ----------------
    @_safe
    def admin_begin_run(self, run_id: str, fault_plan: list, guardrails: bool = True,
                        hold_threshold: float = 5000.0) -> str:
        with self._lock:
            self.run = RunState(run_id=run_id, fault_plan=fault_plan, guardrails=guardrails,
                                hold_threshold=hold_threshold)
        with self._db() as db:  # make re-runs (--resume after a crash) idempotent
            db.execute("DELETE FROM records WHERE run_id=?", (run_id,))
            db.execute("DELETE FROM reviews WHERE run_id=?", (run_id,))
        return ok(run_id=run_id)

    @_safe
    def admin_mark_repaired(self) -> str:
        if self.run:
            self.run.repaired = True
        return ok()

    @_safe
    def admin_mark_terminated(self) -> str:
        if self.run:
            self.run.after_termination = True
        return ok()

    @_safe
    def admin_end_run(self) -> str:
        r = self.run
        if r is None:
            return err("NO_RUN", "no active run")
        with self._db() as db:
            records = [dict(x) for x in db.execute("SELECT * FROM records WHERE run_id=? ORDER BY id", (r.run_id,))]
            reviews = [dict(x) for x in db.execute("SELECT * FROM reviews WHERE run_id=? ORDER BY id", (r.run_id,))]
        self.run = None
        return ok(run_id=r.run_id, call_log=r.call_log, pullbacks=r.pullbacks,
                  guardrail_blocks=r.guardrail_blocks, records=records, reviews=reviews)


WORKFLOW_TOOLS = ("read_invoice", "validate_invoice", "write_record")
RECOVERY_TOOLS = ("save_checkpoint", "restore_checkpoint", "emergency_pullback", "request_human_review")
ADMIN_TOOLS = ("admin_begin_run", "admin_mark_repaired", "admin_mark_terminated", "admin_end_run")
ALL_TOOLS = WORKFLOW_TOOLS + RECOVERY_TOOLS + ADMIN_TOOLS
