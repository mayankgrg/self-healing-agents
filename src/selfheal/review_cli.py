"""Human-review queue CLI: shows held/escalated items with their trace and accepts approve / edit / reject.

  uv run selfheal-review --db results/demo/records.db            # interactive
  uv run selfheal-review --db results/demo/records.db list
  uv run selfheal-review --db results/demo/records.db approve 3
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import time
from pathlib import Path

from rich.console import Console
from rich.prompt import Prompt
from rich.syntax import Syntax
from rich.table import Table

console = Console()


def _con(db: str) -> sqlite3.Connection:
    if not Path(db).exists():
        raise SystemExit(f"no database at {db} (run the demo or an experiment first)")
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    return con


def list_pending(con) -> list[sqlite3.Row]:
    return con.execute("SELECT * FROM reviews WHERE status='pending' ORDER BY id").fetchall()


def show(con, rid: int, trace_dir: Path | None) -> None:
    r = con.execute("SELECT * FROM reviews WHERE id=?", (rid,)).fetchone()
    if not r:
        console.print(f"[red]no review {rid}[/]")
        return
    console.rule(f"Review #{r['id']}  run={r['run_id']}")
    console.print(f"[bold]Reason:[/] {r['reason']}   [bold]Invoice:[/] {r['invoice_id']}   [bold]Status:[/] {r['status']}")
    if r["record_json"]:
        console.print(Syntax(json.dumps(json.loads(r["record_json"]), indent=2), "json"))
    tf = (trace_dir / f"{r['run_id']}.jsonl") if trace_dir else None
    if tf and tf.exists():
        console.print("[bold]Trace (events and decisions):[/]")
        for line in tf.read_text().splitlines():
            e = json.loads(line)
            if e["kind"] in ("event", "decision", "pullback", "terminate", "tool_call", "supervisor_tool_call"):
                desc = {k: v for k, v in e.items() if k in ("code", "action", "name", "ok", "source", "detail", "reason")}
                console.print(f"  [dim]{e['kind']:<22}[/] {desc}")


def decide(con, rid: int, decision: str, record: dict | None = None) -> None:
    r = con.execute("SELECT * FROM reviews WHERE id=?", (rid,)).fetchone()
    if not r:
        raise SystemExit(f"no review {rid}")
    con.execute("UPDATE reviews SET status=?, decided_record_json=?, decided_at=? WHERE id=?",
                (decision, json.dumps(record) if record else None, time.time(), rid))
    if r["record_id"]:
        new = {"approved": "approved_by_review", "edited": "approved_by_review", "rejected": "rejected_by_review"}[decision]
        if record:
            con.execute("UPDATE records SET status=?, record_json=? WHERE id=?", (new, json.dumps(record), r["record_id"]))
        else:
            con.execute("UPDATE records SET status=? WHERE id=?", (new, r["record_id"]))
    elif decision in ("approved", "edited") and (record or r["record_json"]):
        rec = record or json.loads(r["record_json"])
        con.execute("INSERT INTO records(run_id, invoice_id, idempotency_key, record_json, status, hold_reasons, created_at)"
                    " VALUES (?,?,?,?,?,?,?)", (r["run_id"], rec.get("invoice_id"), f"review:{rid}", json.dumps(rec),
                                                 "approved_by_review", "", time.time()))
    con.commit()
    console.print(f"[green]Review #{rid}: {decision}[/]")


def interactive(con, trace_dir: Path | None) -> None:
    pending = list_pending(con)
    if not pending:
        console.print("Review queue is empty.")
        return
    for r in pending:
        show(con, r["id"], trace_dir)
        choice = Prompt.ask("[a]pprove / [e]dit / [r]eject / [s]kip", choices=["a", "e", "r", "s"], default="s")
        if choice == "a":
            decide(con, r["id"], "approved")
        elif choice == "r":
            decide(con, r["id"], "rejected")
        elif choice == "e":
            rec = json.loads(r["record_json"] or "{}")
            while True:
                field = Prompt.ask("field to change (blank to finish)", default="")
                if not field:
                    break
                val = Prompt.ask(f"new value for {field} (JSON)")
                try:
                    rec[field] = json.loads(val)
                except json.JSONDecodeError:
                    rec[field] = val
            decide(con, r["id"], "edited", rec)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--db", default="results/demo/records.db")
    ap.add_argument("--traces", default=None, help="trace dir (default: <db dir>/traces)")
    ap.add_argument("cmd", nargs="?", default="interactive", choices=["interactive", "list", "show", "approve", "reject"])
    ap.add_argument("id", nargs="?", type=int)
    a = ap.parse_args()
    con = _con(a.db)
    trace_dir = Path(a.traces) if a.traces else Path(a.db).parent / "traces"
    if a.cmd == "list":
        t = Table("id", "run_id", "invoice", "reason", "status")
        for r in list_pending(con):
            t.add_row(str(r["id"]), r["run_id"], str(r["invoice_id"]), r["reason"], r["status"])
        console.print(t)
    elif a.cmd == "show":
        show(con, a.id, trace_dir)
    elif a.cmd in ("approve", "reject"):
        decide(con, a.id, a.cmd + "d" if a.cmd == "approve" else "rejected")
    else:
        interactive(con, trace_dir)


if __name__ == "__main__":
    main()
