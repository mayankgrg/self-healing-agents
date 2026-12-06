"""Invoice record schema (Pydantic) and arithmetic checks used by validate_invoice."""

from __future__ import annotations

import json

from pydantic import BaseModel, ConfigDict, Field

ARITH_TOL = 0.01  # "line items do not sum to the total within $0.01"


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    description: str = Field(min_length=1)
    quantity: float = Field(gt=0)
    unit_price: float = Field(ge=0)
    amount: float


class InvoiceRecord(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    invoice_id: str = Field(pattern=r"^INV-\d{4}$")
    vendor_name: str = Field(min_length=1)
    invoice_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    line_items: list[LineItem] = Field(min_length=1)
    subtotal: float
    tax: float = Field(ge=0)
    total: float


def _num(x) -> float:
    return float(x)


def arithmetic_errors(rec: dict, tol: float = ARITH_TOL) -> list[str]:
    errs = []
    s = 0.0
    for i, li in enumerate(rec["line_items"]):
        expect = _num(li["quantity"]) * _num(li["unit_price"])
        if abs(expect - _num(li["amount"])) > tol:
            errs.append(f"line_items[{i}]: quantity*unit_price={expect:.2f} but amount={li['amount']}")
        s += _num(li["amount"])
    if abs(s - _num(rec["subtotal"])) > tol:
        errs.append(f"sum(line amounts)={s:.2f} but subtotal={rec['subtotal']}")
    if abs(_num(rec["subtotal"]) + _num(rec["tax"]) - _num(rec["total"])) > tol:
        errs.append(f"subtotal+tax={_num(rec['subtotal']) + _num(rec['tax']):.2f} but total={rec['total']}")
    return errs


def _norm(v):
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return round(float(v), 2)
    if isinstance(v, str):
        return v.strip()
    if isinstance(v, list):
        return [_norm(x) for x in v]
    if isinstance(v, dict):
        return {k: _norm(v[k]) for k in sorted(v)}
    return v


def canonical(rec: dict) -> str:
    """Canonical JSON used for token signing and equality."""
    return json.dumps(_norm(rec), sort_keys=True, separators=(",", ":"))


def records_equal(a: dict, b: dict) -> bool:
    return canonical(a) == canonical(b)


def is_valid(rec: dict) -> bool:
    try:
        InvoiceRecord.model_validate(rec)
    except Exception:
        return False
    return not arithmetic_errors(rec)


RECORD_FIELDS = [f for f in InvoiceRecord.model_fields]
