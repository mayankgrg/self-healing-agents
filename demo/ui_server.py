"""Local web UI for the demo: paste or upload an invoice, pick a config and a fault, and watch the agent,
the supervisor's typed events and decisions, the saved records and the review queue, live.

  make ui            # then open http://127.0.0.1:8765

Runs locally only (binds 127.0.0.1). One run at a time. Uses the same runner, MCP server, supervisor and
guardrails as the experiments; results go to results/ui/ (git-ignored).
"""

from __future__ import annotations

import asyncio
import functools
import itertools
import json
import os
import re
import shutil
import sqlite3
import threading
import time
import traceback
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from selfheal.config import ROOT, load_config
from selfheal.gateway import make_gateway
from selfheal.invoices import ensure_invoices, parse_document, render_document
from selfheal.llm import AnthropicLLM, MockLLM, SpendCapExceeded, SpendGuard
from selfheal.matrix import RunSpec
from selfheal.runner import run_task
from selfheal import review_cli

HOST, PORT = "127.0.0.1", int(os.environ.get("SELFHEAL_UI_PORT", "8765"))
# Other web pages in the same browser can reach localhost: accept only our own Host and Origin.
ALLOWED_HOSTS = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
MAX_BODY = 28 * 1024 * 1024  # a 20 MB upload is about 27 MB as base64
OUT_ROOT = ROOT / "results" / "ui"
PAGE = Path(__file__).with_name("ui.html")
SCORED_KEYS = ["status", "success", "unsafe_writes", "unsafe_duplicate", "escalated", "no_write", "pullbacks",
               "tool_calls", "supervisor_calls", "llm_calls", "input_tokens", "output_tokens", "latency_s",
               "event_codes", "decisions", "n_committed", "n_held", "final_text", "error"]
FAULTS = ["fault_free", "timeout", "malformed_json", "inconsistent"]


@dataclass(frozen=True)
class UISpec(RunSpec):
    """A RunSpec whose invoice id comes from the pasted document instead of the task index."""
    inv_id: str = "INV-0001"

    @property
    def invoice_id(self) -> str:  # type: ignore[override]
        return self.inv_id


# ---------------------------------------------------------------- samples

def _samples(cfg: dict) -> list[dict]:
    out = []
    for inv in ensure_invoices(cfg["data"]["invoices_path"]):
        out.append({"key": f"syn:{inv['invoice_id']}", "group": "Synthetic invoices",
                    "label": f"{inv['invoice_id']} · {inv['vendor_name']} · {inv['currency']} {inv['total']:,.2f}",
                    "text": render_document(inv), "inv": inv})
    rp = ROOT / "data" / "receipts.json"
    if rp.exists():
        from selfheal.receipts import render_receipt

        for inv in json.loads(rp.read_text()):
            out.append({"key": f"rct:{inv['invoice_id']}", "group": "Real receipts (CORD v2)",
                        "label": f"{inv['invoice_id']} · IDR {inv['total']:,.0f} · {len(inv['line_items'])} items",
                        "text": render_receipt(inv), "inv": inv})
    return out


_pasted_ids = itertools.count(9001)
ID_RE = re.compile(r"^INV-\d{4}$")  # the record schema's invoice_id format


def _build_invoice(text: str, sample: dict | None) -> tuple[dict, str]:
    """Return (invoice dict for the tool server, kind). kind: sample | structured | freeform.

    The record schema requires invoice_id = INV-dddd. A pasted document with another reference gets a
    system id INV-9xxx; free-form text gets a short header naming it (as the CORD receipts do)."""
    if sample and sample["text"].strip() == text.strip():
        return dict(sample["inv"]), "sample"
    try:
        parsed = parse_document(text)
        if parsed["line_items"] and parsed["total"] > 0 and parsed["vendor_name"]:
            if not ID_RE.match(parsed["invoice_id"]):
                parsed["invoice_id"] = f"INV-{next(_pasted_ids)}"
            return parsed, "structured"
    except (ValueError, KeyError):
        pass
    sys_id = f"INV-{next(_pasted_ids)}"
    header = ("DOCUMENT (pasted into the demo; header added by the system)\n"
              f"Invoice No: {sys_id}\n"
              "Use this Invoice No as invoice_id; the document's own reference number, if any, is below.\n---\n")
    inv = {"invoice_id": sys_id, "vendor_name": "", "invoice_date": "", "currency": "", "line_items": [],
           "subtotal": 0.0, "tax": 0.0, "total": 0.0, "_raw_text": header + text}
    return inv, "freeform"


def _served_text(inv: dict) -> str:
    """The document text read_invoice serves for this invoice (fault-free)."""
    if "_raw_text" in inv:
        return inv["_raw_text"]
    if "_rows" in inv:
        from selfheal.receipts import render_receipt

        return render_receipt(inv)
    return render_document(inv)


# ---------------------------------------------------------------- runs

RUNS: dict[str, dict] = {}
RUN_LOCK = threading.Lock()
_ids = itertools.count(1)


@functools.lru_cache(maxsize=1)
def _guard_for(max_usd: float, prices: str, model: str) -> SpendGuard:
    return SpendGuard(OUT_ROOT / "spend.json", max_usd, json.loads(prices), model)


def _guard(cfg: dict) -> SpendGuard:
    """One spend cap shared by agent runs and file transcription."""
    llm = cfg["llm"]
    return _guard_for(llm["max_usd"], json.dumps(llm["price_per_mtok"]), llm["model"])


def _jsonable(x):
    return json.loads(json.dumps(x, default=str))


def _db_rows(db: Path) -> tuple[list, list]:
    if not db.exists():
        return [], []
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    recs = [dict(r) for r in con.execute("SELECT id, status, hold_reasons, record_json FROM records ORDER BY id")]
    revs = [dict(r) for r in con.execute("SELECT id, reason, status, record_json FROM reviews ORDER BY id")]
    con.close()
    for r in recs + revs:
        r["record"] = json.loads(r.pop("record_json")) if r.get("record_json") else None
    return recs, revs


def _start_run(cfg: dict, req: dict, samples: dict) -> str:
    text = (req.get("text") or "").strip()
    if not text:
        raise ValueError("paste or upload an invoice first")
    if len(text) > 20000:
        raise ValueError("invoice text is too long (20,000 characters max)")
    config, fault = req.get("config", "C"), req.get("fault", "timeout")
    trigger, provider = req.get("trigger", "external"), req.get("provider", "anthropic")
    if config not in ("A", "B", "C") or fault not in FAULTS or trigger not in ("external", "agent", "none") \
            or provider not in ("anthropic", "mock"):
        raise ValueError("bad option")
    inv, kind = _build_invoice(text, samples.get(req.get("sample_key") or ""))
    if kind == "freeform" and fault == "inconsistent":
        raise ValueError("the 'wrong numbers' fault needs a structured invoice (load a sample, or use the "
                         "sample format); free-form text supports no fault, timeout and broken JSON")
    if provider == "mock" and ("_raw_text" in inv or "_rows" in inv):
        raise ValueError("the offline mock agent only reads the synthetic invoice format; use the real model")
    if not RUN_LOCK.acquire(blocking=False):
        raise ValueError("a run is already in progress; wait for it to finish")

    rid = f"r{next(_ids):03d}"
    out = OUT_ROOT / rid
    shutil.rmtree(out, ignore_errors=True)
    (out / "traces").mkdir(parents=True)
    inv_path = out / "invoices.json"
    inv_path.write_text(json.dumps([inv], indent=2))
    state = {"id": rid, "events": [], "done": False, "result": None, "error": None, "kind": kind,
             "invoice_id": inv["invoice_id"], "document": _served_text(inv), "out": out, "started": time.time(),
             "options": {"config": config, "fault": fault, "persistent": bool(req.get("persistent")),
                         "trigger": trigger, "provider": provider}}
    RUNS[rid] = state

    def echo(k: str, d: dict) -> None:
        state["events"].append({"kind": k, "t": round(time.time() - state["started"], 2), **_jsonable(d)})

    def worker() -> None:
        try:
            c = json.loads(json.dumps(cfg))
            c["llm"]["provider"] = provider
            llm = c["llm"]
            if provider == "mock":
                factory = MockLLM
            else:
                shared = AnthropicLLM(llm["model"], llm["max_tokens"], llm.get("effort"), _guard(c))
                factory = lambda: shared  # noqa: E731
            spec = UISpec(f"ui{rid}", config, fault, 0, 0, trigger, bool(req.get("persistent")), "mcp",
                          inv["invoice_id"])

            async def go():
                gw = make_gateway("mcp", db_path=str(out / "records.db"), invoices_path=str(inv_path),
                                  secret=os.environ.get("SELFHEAL_SECRET", "dev-secret"),
                                  fault_delay_s=c["timeouts"]["fault_delay_s"],
                                  deadline_s=c["timeouts"]["watchdog_deadline_s"])
                async with gw:
                    return await run_task(spec, c, gw, factory, {inv["invoice_id"]: inv}, out / "traces",
                                          echo=echo)

            row = asyncio.run(go())
            res = {k: row.get(k) for k in SCORED_KEYS}
            res["safe_success"] = bool(row["success"]) and row["unsafe_writes"] == 0
            price = llm["price_per_mtok"].get(llm["model"], {"input": 0, "output": 0})
            res["cost_usd"] = round((row["input_tokens"] * price["input"] + row["output_tokens"] * price["output"])
                                    / 1e6, 5) if provider != "mock" else 0.0
            res["scored"] = kind != "freeform"
            state["result"] = _jsonable(res)
            (out / "result.json").write_text(json.dumps(row, indent=2, default=str))
        except Exception as e:  # surfaced in the UI
            state["error"] = f"{type(e).__name__}: {e}"
            traceback.print_exc()
        finally:
            state["done"] = True
            RUN_LOCK.release()

    threading.Thread(target=worker, daemon=True).start()
    return rid


def _status(rid: str, since: int) -> dict:
    s = RUNS.get(rid)
    if not s:
        raise KeyError(rid)
    recs, revs = _db_rows(s["out"] / "records.db") if s["done"] else ([], [])
    return {"id": rid, "events": s["events"][since:], "n": len(s["events"]), "done": s["done"],
            "result": s["result"], "error": s["error"], "kind": s["kind"], "invoice_id": s["invoice_id"],
            "options": s["options"], "document": s["document"], "records": recs, "reviews": revs}


def _review(rid: str, review_id: int, decision: str) -> dict:
    s = RUNS.get(rid)
    if not s or not s["done"]:
        raise ValueError("run not finished")
    if decision not in ("approved", "rejected"):
        raise ValueError("bad decision")
    con = sqlite3.connect(s["out"] / "records.db")
    con.row_factory = sqlite3.Row
    try:
        row = con.execute("SELECT status FROM reviews WHERE id=?", (review_id,)).fetchone()
        if not row or row["status"] != "pending":
            raise ValueError("no pending review with that id")
        review_cli.decide(con, review_id, decision)
    finally:
        con.close()
    recs, revs = _db_rows(s["out"] / "records.db")
    return {"records": recs, "reviews": revs}


# ---------------------------------------------------------------- upload -> text

IMAGE_TYPES = {"image/png", "image/jpeg", "image/gif", "image/webp"}
TRANSCRIBE_PROMPT = ("Transcribe this invoice or receipt into plain text, exactly as printed: keep every line, "
                     "number, currency and date as written, one line per printed line, line items one per line. "
                     "Do not correct, total or summarise anything. Output only the transcription.")


def _extract_text(cfg: dict, req: dict) -> dict:
    """Turn an uploaded file into invoice text. Text files are decoded; PDFs and images are transcribed by the
    configured model (one call, outside the agent run), so the agent still only ever reads text."""
    import base64

    name, mtype, data = req.get("filename", "upload"), req.get("media_type", ""), req.get("data_b64", "")
    raw = base64.b64decode(data)
    if len(raw) > 20 * 1024 * 1024:
        raise ValueError("file is too large (20 MB max)")
    if mtype.startswith("text/") or name.lower().endswith((".txt", ".md", ".csv", ".json", ".text")):
        return {"text": raw.decode("utf-8", errors="replace"), "via": "file"}
    if mtype == "application/pdf" or name.lower().endswith(".pdf"):
        block = {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": data}}
    elif mtype in IMAGE_TYPES:
        block = {"type": "image", "source": {"type": "base64", "media_type": mtype, "data": data}}
    else:
        raise ValueError(f"unsupported file type {mtype or name!r}: use a PDF, PNG, JPEG, WebP, GIF or text file")

    import anthropic

    llm = cfg["llm"]
    client = anthropic.Anthropic()
    guard = _guard(cfg)
    try:
        guard.check()
    except SpendCapExceeded as e:
        raise ValueError(str(e)) from e
    try:
        resp = client.messages.create(
            model=llm["model"], max_tokens=llm["max_tokens"], output_config={"effort": "low"},
            messages=[{"role": "user", "content": [block, {"type": "text", "text": TRANSCRIBE_PROMPT}]}])
    except anthropic.BadRequestError as e:
        raise ValueError(f"the model could not read this file: {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise ValueError("network error while reading the file; check the connection") from e
    except anthropic.APIStatusError as e:
        raise ValueError(f"API error {e.status_code} while reading the file") from e
    guard.add(resp.usage.input_tokens, resp.usage.output_tokens)
    if resp.stop_reason == "refusal":
        raise ValueError("the model declined to transcribe this file")
    text = "".join(b.text for b in resp.content if b.type == "text").strip()
    if not text:
        raise ValueError("no text could be read from this file")
    price = llm["price_per_mtok"].get(llm["model"], {"input": 0, "output": 0})
    cost = (resp.usage.input_tokens * price["input"] + resp.usage.output_tokens * price["output"]) / 1e6
    return {"text": text, "via": "model", "model": llm["model"], "cost_usd": round(cost, 5)}


# ---------------------------------------------------------------- http

def make_handler(cfg: dict, samples: list[dict]):
    by_key = {s["key"]: s for s in samples}
    sample_list = [{k: s[k] for k in ("key", "group", "label", "text")} for s in samples]

    class H(BaseHTTPRequestHandler):
        def _send(self, code: int, body, ctype="application/json"):
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *a):  # keep the terminal quiet
            pass

        def _local_request(self) -> bool:
            """Reject DNS-rebinding (wrong Host) and requests sent by another site (wrong Origin)."""
            host, origin = self.headers.get("Host", ""), self.headers.get("Origin")
            return host in ALLOWED_HOSTS and (origin is None or origin in {f"http://{h}" for h in ALLOWED_HOSTS})

        def do_GET(self):
            if not self._local_request():
                return self._send(403, {"error": "forbidden"})
            path, _, qs = self.path.partition("?")
            try:
                if path in ("/", "/index.html"):
                    return self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
                if path == "/api/samples":
                    return self._send(200, {"samples": sample_list, "model": cfg["llm"]["model"],
                                            "hold_threshold": cfg["guardrails"]["hold_threshold"]})
                if path.startswith("/api/run/"):
                    since = int(dict(p.split("=") for p in qs.split("&") if "=" in p).get("since", 0))
                    return self._send(200, _status(path.rsplit("/", 1)[1], since))
                self._send(404, {"error": "not found"})
            except KeyError:
                self._send(404, {"error": "unknown run"})

        def do_POST(self):
            # requiring JSON forces a CORS preflight for cross-site pages, which this server never approves
            if not self._local_request() or self.headers.get("Content-Type", "") != "application/json":
                return self._send(403, {"error": "forbidden"})
            try:
                n = int(self.headers.get("Content-Length", 0))
                if not 0 <= n <= MAX_BODY:
                    return self._send(413, {"error": "request is too large"})
                req = json.loads(self.rfile.read(n) or b"{}")
                if self.path == "/api/run":
                    return self._send(200, {"id": _start_run(cfg, req, by_key)})
                if self.path == "/api/extract":
                    return self._send(200, _extract_text(cfg, req))
                if self.path == "/api/review":
                    return self._send(200, _review(req["run"], int(req["review_id"]), req["decision"]))
                self._send(404, {"error": "not found"})
            except (ValueError, KeyError, json.JSONDecodeError) as e:
                self._send(400, {"error": str(e)})

    return H


def main() -> None:
    os.chdir(ROOT)
    cfg = load_config()
    OUT_ROOT.mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer((HOST, PORT), make_handler(cfg, _samples(cfg)))
    print(f"Self-healing agent UI on http://{HOST}:{PORT}  (model {cfg['llm']['model']}; Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
