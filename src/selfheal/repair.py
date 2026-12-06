"""Deterministic (non-LLM) record repair, tried before the single LLM re-prompt.

Any record changed here is flagged `altered_by_repair`, so write_record holds it for review.
"""

from __future__ import annotations

import copy
import re
from datetime import datetime

from .invoices import DATE_FORMATS
from .schema import RECORD_FIELDS

ALIASES = {
    "vendor": "vendor_name", "supplier": "vendor_name", "date": "invoice_date",
    "items": "line_items", "lines": "line_items", "invoice_number": "invoice_id", "invoice_no": "invoice_id",
}
LINE_ALIASES = {"qty": "quantity", "price": "unit_price", "unit": "unit_price", "line_total": "amount"}
NUMERIC = {"subtotal", "tax", "total"}
LINE_NUMERIC = {"quantity", "unit_price", "amount"}


def _to_num(v):
    if isinstance(v, str):
        s = re.sub(r"[,$\s]", "", v)
        try:
            f = float(s)
            return int(f) if f.is_integer() and "." not in s else f
        except ValueError:
            return v
    return v


def _to_iso(v):
    if not isinstance(v, str):
        return v
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(v.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return v


def deterministic_repair(record) -> dict:
    if not isinstance(record, dict):
        return record
    r = {ALIASES.get(k, k): v for k, v in copy.deepcopy(record).items()}
    r = {k: v for k, v in r.items() if k in RECORD_FIELDS}
    for k in NUMERIC & r.keys():
        r[k] = _to_num(r[k])
    if "invoice_date" in r:
        r["invoice_date"] = _to_iso(r["invoice_date"])
    if isinstance(r.get("currency"), str):
        c = r["currency"].strip().upper()
        r["currency"] = "USD" if c in {"$", "US$", "US DOLLARS"} else c
    if isinstance(r.get("line_items"), list):
        fixed = []
        for li in r["line_items"]:
            if isinstance(li, dict):
                li = {LINE_ALIASES.get(k, k): v for k, v in li.items()}
                li = {k: (_to_num(v) if k in LINE_NUMERIC else v) for k, v in li.items()
                      if k in {"description", *LINE_NUMERIC}}
            fixed.append(li)
        r["line_items"] = fixed
    return r
