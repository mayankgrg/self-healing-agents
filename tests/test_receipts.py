import json

from selfheal.config import ROOT, load_config
from selfheal.matrix import build_runs
from selfheal.receipts import format_like, parse_amount, perturb_receipt, render_receipt
from selfheal.schema import is_valid
from selfheal.tools_impl import ToolService

RECEIPTS = ROOT / "data" / "receipts.json"


def _receipts():
    return json.load(open(RECEIPTS))


def test_parse_indonesian_amounts():
    assert parse_amount("60.000") == 60000
    assert parse_amount("100,000") == 100000
    assert parse_amount("Rp. 111,000") == 111000
    assert parse_amount("17500") == 17500
    assert parse_amount("1,250.50") == 1250.5
    assert parse_amount(["1", "2"]) is None
    assert format_like("Rp. 111,000", 99000) == "Rp. 99,000"


def test_receipt_ground_truth_valid_and_total_printed():
    recs = _receipts()
    assert len(recs) == 53
    for inv in recs:
        gt = {k: inv[k] for k in ("invoice_id", "vendor_name", "invoice_date", "currency", "line_items",
                                  "subtotal", "tax", "total")}
        assert is_valid(gt)
        r, c = inv["_total_pos"]
        assert parse_amount(inv["_rows"][r][c]) == inv["total"]


def test_receipt_perturbation_changes_only_the_total_line():
    for inv in _receipts():
        a, b = render_receipt(inv).splitlines(), render_receipt(perturb_receipt(inv, 1)).splitlines()
        diff = [i for i, (x, y) in enumerate(zip(a, b)) if x != y]
        assert len(diff) == 1


def test_receipts_config_inherits_and_counts():
    cfg = load_config(ROOT / "experiments" / "config_receipts.yaml")
    assert cfg["data"]["invoices_path"] == "data/receipts.json"
    assert cfg["budgets"]["retry_attempts"] == 3          # inherited unchanged
    assert set(cfg["policies"]) >= {"A", "B", "C"}
    assert list(cfg["experiments"]) == ["real_receipts"]
    assert len(build_runs(cfg, "real_receipts")) == 636


def test_read_invoice_serves_real_text(tmp_path):
    svc = ToolService(tmp_path / "r.db", RECEIPTS)
    svc.admin_begin_run("t", [{"tool": "read_invoice", "fault": "inconsistent", "calls": [1], "perturb_seed": 0}])
    first = json.loads(svc.read_invoice("INV-0001"))["document"]
    second = json.loads(svc.read_invoice("INV-0001"))["document"]
    assert "J.STB PROMO 17500" in second and "TOTAL 91000" in second
    assert first != second and "TOTAL 100100" in first
