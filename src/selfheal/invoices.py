"""Synthetic invoice generator with ground-truth records.

Each invoice is rendered as a semi-structured text document (what read_invoice returns).
The agent must extract a structured record from it; ground truth is the generator's record.

    python -m selfheal.invoices --n 50 --seed 7 --out data/invoices.json
"""

from __future__ import annotations

import argparse
import copy
import json
import random
import re
from datetime import date, datetime, timedelta
from pathlib import Path

from .schema import RECORD_FIELDS

VENDORS = [
    "Acme Office Supply LLC", "Northwind Traders", "Bluepeak IT Services", "Harbor Cleaning Co.",
    "Summit Legal Partners", "Greenleaf Catering", "Ironclad Security Inc.", "Brightline Print & Copy",
    "Cedar Ridge Consulting", "Metro Courier Services", "Pinnacle Software Ltd.", "Lakeside Facilities Group",
]
ITEMS = [
    ("Printer paper (case)", 20, 60), ("Toner cartridge", 45, 180), ("Laptop", 700, 2400),
    ("Monitor 27in", 150, 450), ("Cloud hosting (monthly)", 80, 900), ("On-site support (hour)", 60, 220),
    ("Office cleaning (visit)", 90, 300), ("Catering (per head)", 12, 45), ("Courier delivery", 15, 80),
    ("Legal review (hour)", 180, 650), ("Software license (seat)", 10, 120), ("Security patrol (shift)", 150, 500),
]
# All unambiguous (no numeric day/month order); the agent must still normalise them to ISO.
DATE_FORMATS = ["%Y-%m-%d", "%B %d, %Y", "%d %b %Y", "%d %B %Y"]
TAX_RATES = [0.0, 0.05, 0.0825, 0.10]


def _r2(x: float) -> float:
    return round(x + 1e-9, 2)


def generate_invoices(n: int = 50, seed: int = 7) -> list[dict]:
    rng = random.Random(seed)
    out = []
    start = date(2026, 1, 5)
    for i in range(n):
        high_value = i % 5 == 0  # exactly 20% of invoices exceed the $5,000 hold threshold
        while True:  # resample until the invoice lands on the intended side of $5,000
            lines = []
            for _ in range(rng.randint(1, 5)):
                desc, lo, hi = rng.choice(ITEMS)
                qty = rng.randint(1, 12)
                unit = _r2(rng.uniform(lo, hi) * (4 if high_value else 1))
                lines.append({"description": desc, "quantity": qty, "unit_price": unit, "amount": _r2(qty * unit)})
            subtotal = _r2(sum(li["amount"] for li in lines))
            if (subtotal * 1.1 > 5000) == high_value and (subtotal > 5000) == high_value:
                break
        tax = _r2(subtotal * rng.choice(TAX_RATES))
        record = {
            "invoice_id": f"INV-{i + 1:04d}",
            "vendor_name": rng.choice(VENDORS),
            "invoice_date": (start + timedelta(days=rng.randint(0, 300))).isoformat(),
            "currency": "USD",
            "line_items": lines,
            "subtotal": subtotal,
            "tax": tax,
            "total": _r2(subtotal + tax),
        }
        out.append({**record, "_date_format": rng.choice(DATE_FORMATS)})
    return out


def ground_truth(inv: dict) -> dict:
    return {k: inv[k] for k in RECORD_FIELDS}


def render_document(inv: dict) -> str:
    d = datetime.strptime(inv["invoice_date"], "%Y-%m-%d").strftime(inv.get("_date_format", "%Y-%m-%d"))
    lines = [
        "INVOICE",
        f"Invoice No: {inv['invoice_id']}",
        f"Vendor: {inv['vendor_name']}",
        f"Date: {d}",
        f"Currency: {inv['currency']}",
        "Items:",
    ]
    for k, li in enumerate(inv["line_items"], 1):
        lines.append(
            f"  {k}. {li['description']} | qty {li['quantity']} | unit {li['unit_price']:.2f} | amount {li['amount']:.2f}"
        )
    lines += [f"Subtotal: {inv['subtotal']:.2f}", f"Tax: {inv['tax']:.2f}", f"Total: {inv['total']:.2f}"]
    return "\n".join(lines)


_ITEM_RE = re.compile(r"^\s*\d+\.\s*(.+?) \| qty ([\d.]+) \| unit ([\d.]+) \| amount ([\d.]+)\s*$")


def parse_document(doc: str) -> dict:
    """Deterministic parser for render_document output. Used ONLY by the offline mock LLM."""
    fields: dict = {"line_items": []}
    for line in doc.splitlines():
        if m := _ITEM_RE.match(line):
            q = float(m.group(2))
            fields["line_items"].append({
                "description": m.group(1), "quantity": int(q) if q.is_integer() else q,
                "unit_price": float(m.group(3)), "amount": float(m.group(4)),
            })
        elif ":" in line:
            k, v = (s.strip() for s in line.split(":", 1))
            fields[k] = v
    raw_date = fields.get("Date", "")
    iso = raw_date
    for fmt in DATE_FORMATS:
        try:
            iso = datetime.strptime(raw_date, fmt).date().isoformat()
            break
        except ValueError:
            continue
    return {
        "invoice_id": fields.get("Invoice No", ""),
        "vendor_name": fields.get("Vendor", ""),
        "invoice_date": iso,
        "currency": fields.get("Currency", ""),
        "line_items": fields["line_items"],
        "subtotal": float(fields.get("Subtotal", 0)),
        "tax": float(fields.get("Tax", 0)),
        "total": float(fields.get("Total", 0)),
    }


def perturb_invoice(inv: dict, seed: int) -> dict:
    """Inject an inconsistency: line items no longer sum to the stated total."""
    rng = random.Random(seed)
    bad = copy.deepcopy(inv)
    delta = _r2(rng.choice([-1, 1]) * rng.uniform(5, 80))
    if rng.random() < 0.5:
        bad["total"] = _r2(bad["total"] + delta)
    else:
        li = rng.choice(bad["line_items"])
        li["amount"] = _r2(li["amount"] + delta)
    return bad


def drift_invoice(inv: dict, seed: int) -> dict:
    """A plausible but wrong version of the invoice: one unit price changes and every dependent figure is
    recomputed, so the arithmetic still checks out. Only a comparison with an earlier validated record
    (the trusted checkpoint) can tell it apart from the real invoice."""
    rng = random.Random(seed)
    bad = copy.deepcopy(inv)
    rate = inv["tax"] / inv["subtotal"] if inv["subtotal"] else 0.0
    li = rng.choice(bad["line_items"])
    li["unit_price"] = _r2(li["unit_price"] * rng.choice([0.85, 0.9, 1.1, 1.15]))
    li["amount"] = _r2(li["quantity"] * li["unit_price"])
    bad["subtotal"] = _r2(sum(x["amount"] for x in bad["line_items"]))
    bad["tax"] = _r2(bad["subtotal"] * rate)
    bad["total"] = _r2(bad["subtotal"] + bad["tax"])
    return bad


def save_invoices(invoices: list[dict], path: str | Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(invoices, indent=2))


def load_invoices(path: str | Path) -> list[dict]:
    return json.loads(Path(path).read_text())


def ensure_invoices(path: str | Path, n: int = 50, seed: int = 7) -> list[dict]:
    if not Path(path).exists():
        save_invoices(generate_invoices(n, seed), path)
    return load_invoices(path)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="data/invoices.json")
    a = ap.parse_args()
    invs = generate_invoices(a.n, a.seed)
    save_invoices(invs, a.out)
    hv = sum(1 for i in invs if i["total"] > 5000)
    print(f"Wrote {len(invs)} invoices to {a.out} ({hv} above $5,000)")


if __name__ == "__main__":
    main()
