"""Real receipts from CORD v2 (Park et al., 2019; CC BY 4.0) as a second, non-synthetic workload.

Each receipt's document is its real OCR text (CORD `valid_line` words, grouped by row, left to right),
under a short header we add for the record fields CORD does not label (id, vendor, date, currency).
Ground truth comes from CORD's human labels (`gt_parse`), converted to our invoice schema.

We keep only receipts whose labelled numbers fit the schema with every value printed on the receipt:
no discounts, service charges or tax-inclusive totals; a unit price is printed or the quantity is 1;
line amounts sum to the subtotal and subtotal + tax = total. Everything else is counted and excluded.

    python -m selfheal.receipts --raw data/cord_raw --out data/receipts.json
"""

from __future__ import annotations

import argparse
import copy
import glob
import json
import os
import re
from collections import Counter

from .schema import is_valid

VENDOR = "CORD Store"  # CORD has no store-name label; a fixed value, shown in the header
DATE = "2019-01-01"  # CORD has no date label; a fixed placeholder, shown in the header
CURRENCY = "IDR"
ALLOWED_SUBTOTAL = {"subtotal_price", "tax_price"}
ALLOWED_TOTAL = {"total_price", "cashprice", "changeprice", "creditcardprice", "emoneyprice", "menuqty_cnt",
                 "menutype_cnt", "total_etc"}

_THOUSANDS = re.compile(r"^-?\d{1,3}([.,]\d{3})+$")


def parse_amount(s: str) -> float | None:
    """Parse an Indonesian receipt number: '60.000' and '100,000' are thousands, '17500' is plain."""
    if not isinstance(s, str):
        return None
    t = re.sub(r"[^\d.,\-]", "", s).strip(".,")
    if not t:
        return None
    if re.fullmatch(r"-?\d+", t):
        return float(t)
    if _THOUSANDS.fullmatch(t):
        return float(re.sub(r"[.,]", "", t))
    if re.fullmatch(r"-?\d{1,3}(,\d{3})*\.\d{2}", t):
        return float(t.replace(",", ""))
    return None


def parse_qty(s: str | None) -> float | None:
    if s is None:
        return 1.0
    if not isinstance(s, str):
        return None
    m = re.fullmatch(r"\s*[xX]?\s*(\d+)(?:[.,]0+)?\s*[xX]?\s*", s)
    return float(m.group(1)) if m else None


def format_like(original: str, value: float) -> str:
    """Write value with the same separators and prefix as original (used to perturb the printed total)."""
    m = re.search(r"\d(?:[\d.,]*\d)?", original)
    num = m.group(0)
    v = int(round(value))
    if _THOUSANDS.fullmatch(num):
        sep = "." if "." in num else ","
        body = f"{v:,}".replace(",", sep)
    else:
        body = str(v)
    return original[: m.start()] + body + original[m.end():]


def _rows(gt: dict) -> tuple[list[list[str]], tuple[int, int] | None]:
    """OCR words grouped into rows (top to bottom, left to right) and the position of the total price."""
    words = []
    for vl in gt["valid_line"]:
        for w in vl["words"]:
            q = w["quad"]
            words.append((w["row_id"], q["x1"], w["text"], vl["category"]))
    by_row: dict[int, list] = {}
    for row_id, x, text, cat in words:
        by_row.setdefault(row_id, []).append((x, text, cat))
    rows, total_pos = [], None
    for r, row_id in enumerate(sorted(by_row)):
        items = sorted(by_row[row_id], key=lambda t: t[0])
        rows.append([t[1] for t in items])
        for c, (_, _, cat) in enumerate(items):
            if cat == "total.total_price" and re.search(r"\d", items[c][1]):
                total_pos = (r, c)  # the last numeric word labelled as the total
    return rows, total_pos


def convert(gt: dict, invoice_id: str) -> tuple[dict | None, str]:
    """CORD ground truth -> (invoice dict with _rows, reason). Returns (None, reason) if excluded."""
    p = gt["gt_parse"]
    sub = p.get("sub_total") or {}
    tot = p.get("total") or {}
    if isinstance(sub, list) or isinstance(tot, list):
        return None, "multiple subtotal/total blocks"
    if set(sub) - ALLOWED_SUBTOTAL:
        return None, "discount/service/other adjustment"
    if set(tot) - ALLOWED_TOTAL:
        return None, "other total fields"
    menu = p.get("menu")
    menu = [menu] if isinstance(menu, dict) else (menu or [])
    lines = []
    for m in menu:
        entries = [m] + ([m["sub"]] if isinstance(m.get("sub"), dict) else (m.get("sub") or []))
        for e in entries:
            if "price" not in e:
                if e is m:
                    return None, "item without price"
                continue
            if "discountprice" in e or "itemsubtotal" in e and e is not m:
                return None, "item discount"
            amount = parse_amount(e["price"])
            qty = parse_qty(e.get("cnt"))
            if amount is None or qty is None or not e.get("nm"):
                return None, "unparseable item"
            if "unitprice" in e:
                unit = parse_amount(e["unitprice"])
            elif qty == 1:
                unit = amount
            else:
                return None, "unit price not printed"
            if unit is None:
                return None, "unparseable item"
            lines.append({"description": " ".join(str(e["nm"]).split()), "quantity": qty,
                          "unit_price": unit, "amount": amount})
    if not lines:
        return None, "no items"
    total = parse_amount(tot.get("total_price", ""))
    if total is None:
        return None, "no total"
    tax = parse_amount(sub["tax_price"]) if "tax_price" in sub else 0.0
    if "subtotal_price" in sub:
        subtotal = parse_amount(sub["subtotal_price"])
    elif tax == 0:
        subtotal = total
    else:
        return None, "subtotal not printed"
    if tax is None or subtotal is None:
        return None, "unparseable totals"
    rows, total_pos = _rows(gt)
    if total_pos is None:
        return None, "total not in OCR text"
    rec = {"invoice_id": invoice_id, "vendor_name": VENDOR, "invoice_date": DATE, "currency": CURRENCY,
           "line_items": lines, "subtotal": subtotal, "tax": tax, "total": total}
    if not is_valid(rec):
        return None, "labels do not add up (e.g. tax-inclusive)"
    return {**rec, "_rows": rows, "_total_pos": list(total_pos)}, "kept"


def render_receipt(inv: dict) -> str:
    head = ["RECEIPT (scanned; header added, body is the receipt's OCR text)",
            f"Invoice No: {inv['invoice_id']}", f"Vendor: {inv['vendor_name']}", f"Date: {inv['invoice_date']}",
            f"Currency: {inv['currency']}", "Amounts are in Indonesian rupiah; '.' or ',' may separate thousands.",
            "---"]
    return "\n".join(head + [" ".join(r) for r in inv["_rows"]])


def perturb_receipt(inv: dict, seed: int) -> dict:
    """Change the printed total in the OCR text, so the receipt no longer adds up (ARITH)."""
    out = copy.deepcopy(inv)
    r, c = out["_total_pos"]
    factor = [1.1, 0.9, 1.2, 0.8][seed % 4]
    out["_rows"][r][c] = format_like(out["_rows"][r][c], out["total"] * factor)
    return out


def build(raw_dir: str, limit: int | None = None) -> tuple[list[dict], Counter]:
    rows = []
    for f in sorted(glob.glob(os.path.join(raw_dir, "test_*.json")), key=lambda p: int(re.findall(r"\d+", p)[-1])):
        rows += [r["row"] for r in json.load(open(f))["rows"]]
    kept, reasons = [], Counter()
    for i, row in enumerate(rows):
        inv, why = convert(json.loads(row["ground_truth"]), f"INV-{len(kept) + 1:04d}")
        reasons[why] += 1
        if inv:
            kept.append({**inv, "_source": f"cord-v2/test/{i}"})
        if limit and len(kept) >= limit:
            break
    return kept, reasons


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/cord_raw")
    ap.add_argument("--out", default="data/receipts.json")
    a = ap.parse_args()
    kept, reasons = build(a.raw)
    with open(a.out, "w") as f:
        json.dump(kept, f, indent=1, ensure_ascii=False)
    print(f"kept {len(kept)} receipts -> {a.out}")
    for k, v in reasons.most_common():
        print(f"  {v:3d}  {k}")


if __name__ == "__main__":
    main()
