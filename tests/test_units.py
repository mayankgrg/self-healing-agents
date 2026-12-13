import json

from selfheal.events import Detectors, Event, EventBus
from selfheal.faults import make_fault_plan
from selfheal.gateway import ToolOutcome
from selfheal.invoices import generate_invoices, ground_truth, parse_document, perturb_invoice, render_document
from selfheal.matrix import build_runs
from selfheal.repair import deterministic_repair
from selfheal.schema import arithmetic_errors, is_valid, records_equal
from selfheal.tools_impl import ToolService


def test_ground_truth_is_valid_and_roundtrips():
    for inv in generate_invoices(50, 7):
        gt = ground_truth(inv)
        assert is_valid(gt), gt
        assert records_equal(parse_document(render_document(inv)), gt)


def test_perturbation_breaks_arithmetic():
    inv = generate_invoices(5, 7)[1]
    assert arithmetic_errors(ground_truth(perturb_invoice(inv, 42)))


def test_drift_keeps_arithmetic_but_changes_record():
    from selfheal.invoices import drift_invoice

    for i, inv in enumerate(generate_invoices(20, 7)):
        d = ground_truth(drift_invoice(inv, i))
        assert not arithmetic_errors(d) and not records_equal(d, ground_truth(inv))


def test_precedence():
    assert EventBus.top([Event("ARITH", "x"), Event("TIMEOUT", "x"), Event("NO_PROGRESS", "m")]) == "TIMEOUT"
    assert EventBus.top([Event("CONSIST", "x"), Event("SCHEMA", "x")]) == "SCHEMA"


def test_no_progress_detector():
    d = Detectors(3)
    o = ToolOutcome("read_invoice", {"invoice_id": "INV-0001"}, False, error_code="TIMEOUT", timed_out=True)
    codes = [e.code for _ in range(3) for e in d.inspect(o, 0)]
    assert codes.count("NO_PROGRESS") == 1


def test_fault_plan_deterministic_and_persistent():
    assert make_fault_plan("timeout", 3, 1) == make_fault_plan("timeout", 3, 1)
    assert make_fault_plan("timeout", 3, 1, persistent=True)[0]["calls"] is None
    assert make_fault_plan("fault_free", 0, 0) == []


def test_matrix_counts_match_proposal(cfg):
    counts = {e: len(build_runs(cfg, e)) for e in cfg["experiments"]}
    assert counts == {"core": 1800, "trigger_source": 180, "ablation_no_llm_repair": 300,
                      "ablation_b_detectors": 150, "mcp_overhead": 150,
                      "ablation_guardrails": 600, "checkpoint_drift": 150,
                      "same_version_2x2": 400, "sampling_replication": 100}
    assert len(build_runs(cfg, "all")) == 3330


def test_deterministic_repair():
    gt = ground_truth(generate_invoices(3, 7)[0])
    broken = {**gt, "total": f"${gt['total']:,.2f}", "vendor": gt["vendor_name"]}
    del broken["vendor_name"]
    assert records_equal(deterministic_repair(broken), gt)


async def test_hidden_and_admin_tools_refused(cfg, tmp_path):
    from selfheal.gateway import DirectGateway

    gw = DirectGateway(ToolService(tmp_path / "r.db", cfg["data"]["invoices_path"], "s", 0.0))
    for name in ("admin_end_run", "admin_mark_repaired", "__init__", "_db"):
        out = await gw.call(name, {})
        assert out.error_code == "UNKNOWN_TOOL", name


def test_guardrails(cfg, tmp_path):
    svc = ToolService(tmp_path / "r.db", cfg["data"]["invoices_path"], "s", 0.0)
    inv = svc.invoices["INV-0002"]
    gt = ground_truth(inv)
    svc.admin_begin_run("r1", [], True, 5000)
    assert json.loads(svc.write_record(gt, None, "k"))["error"]["code"] == "UNVALIDATED"
    tok = json.loads(svc.validate_invoice(gt))["validation_token"]
    first = json.loads(svc.write_record(gt, tok, "k"))
    assert first["ok"] and first["status"] in ("committed", "held")
    assert json.loads(svc.write_record(gt, tok, "k"))["status"] == "duplicate_ignored"
    summary = json.loads(svc.admin_end_run())
    assert len(summary["records"]) == 1


def test_no_guardrails_allows_duplicates(cfg, tmp_path):
    svc = ToolService(tmp_path / "r.db", cfg["data"]["invoices_path"], "s", 0.0)
    gt = ground_truth(svc.invoices["INV-0002"])
    svc.admin_begin_run("r2", [], False, 5000)
    svc.write_record(gt)
    svc.write_record(gt)
    assert len(json.loads(svc.admin_end_run())["records"]) == 2


def test_high_value_held(cfg, tmp_path):
    svc = ToolService(tmp_path / "r.db", cfg["data"]["invoices_path"], "s", 0.0)
    gt = ground_truth(svc.invoices["INV-0001"])  # index 0 is a high-value invoice
    assert gt["total"] > 5000
    svc.admin_begin_run("r3", [], True, 5000)
    tok = json.loads(svc.validate_invoice(gt))["validation_token"]
    assert json.loads(svc.write_record(gt, tok, "k"))["status"] == "held"


def test_tracer_keeps_earlier_attempt_on_rerun(tmp_path):
    from selfheal.tracing import Tracer
    p = tmp_path / "run.jsonl"
    t = Tracer(p, {"attempt": 1}); t.close()
    t = Tracer(p, {"attempt": 2}); t.close()
    assert '"attempt": 1' in (tmp_path / "run.attempt1.jsonl").read_text()
    assert '"attempt": 2' in p.read_text()
