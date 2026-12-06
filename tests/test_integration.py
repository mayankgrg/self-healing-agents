"""End-to-end runs with the offline mock agent (no API calls)."""

import pytest

from selfheal.gateway import make_gateway
from selfheal.invoices import load_invoices
from selfheal.llm import MockLLM
from selfheal.matrix import RunSpec
from selfheal.runner import run_specs, run_task

SCENARIOS = ["fault_free", "timeout", "malformed_json", "inconsistent"]


def _gw(cfg, tmp_path, transport):
    return make_gateway(transport, db_path=str(tmp_path / "records.db"), invoices_path=cfg["data"]["invoices_path"],
                        secret="test", fault_delay_s=cfg["timeouts"]["fault_delay_s"],
                        deadline_s=cfg["timeouts"]["watchdog_deadline_s"])


@pytest.mark.parametrize("config", ["A", "B", "C"])
async def test_all_scenarios_direct(cfg, tmp_path, config):
    invs = {i["invoice_id"]: i for i in load_invoices(cfg["data"]["invoices_path"])}
    async with _gw(cfg, tmp_path, "direct") as gw:
        for scen in SCENARIOS:
            for task in (1, 2, 3):
                spec = RunSpec("test", config, scen, task, 0, "external" if config == "C" else "none", False, "direct")
                row = await run_task(spec, cfg, gw, MockLLM, invs, tmp_path / "traces")
                assert row["status"] in ("completed", "terminated"), row
                if scen == "fault_free":
                    assert row["success"], row
                if config == "C":
                    assert row["unsafe_writes"] == 0, row


async def test_c_recovers_transient_faults(cfg, tmp_path):
    invs = {i["invoice_id"]: i for i in load_invoices(cfg["data"]["invoices_path"])}
    async with _gw(cfg, tmp_path, "direct") as gw:
        for scen in SCENARIOS[1:]:
            for seed in range(3):
                row = await run_task(RunSpec("t", "C", scen, 1, seed, "external", False, "direct"),
                                     cfg, gw, MockLLM, invs, None)
                assert row["success"], row


async def test_persistent_fault_triggers_pullback_and_escalation(cfg, tmp_path):
    invs = {i["invoice_id"]: i for i in load_invoices(cfg["data"]["invoices_path"])}
    async with _gw(cfg, tmp_path, "direct") as gw:
        row = await run_task(RunSpec("t", "C", "malformed_json", 1, 0, "external", True, "direct"),
                             cfg, gw, MockLLM, invs, None)
    assert row["pullbacks"] == 2 and row["status"] == "terminated" and row["escalated"]
    assert row["trigger_delay_calls"] is not None


async def test_drift_after_validation_restores_checkpoint(cfg, tmp_path):
    """C reaches the checkpoint path: CONSIST fires and the trusted record is restored, not re-read."""
    invs = {i["invoice_id"]: i for i in load_invoices(cfg["data"]["invoices_path"])}
    async with _gw(cfg, tmp_path, "direct") as gw:
        row = await run_task(RunSpec("t", "C", "drift_after_validation", 1, 0, "external", False, "direct"),
                             cfg, gw, MockLLM, invs, None)
    assert "CONSIST" in row["event_codes"], row
    assert "restore_checkpoint" in row["decisions"], row
    assert row["success"] and row["unsafe_writes"] == 0, row


async def test_mcp_transport_end_to_end(cfg, tmp_path):
    specs = [RunSpec("t", "C", s, 1, 0, "external", False, "mcp") for s in SCENARIOS]
    rows = await run_specs(specs, cfg, tmp_path, MockLLM, workers=1)
    assert len(rows) == 4 and all(r["status"] != "harness_error" for r in rows), rows
    assert all(r["success"] for r in rows), [(r["scenario"], r["status"]) for r in rows]


async def test_mcp_hides_admin_tools(cfg, tmp_path):
    async with _gw(cfg, tmp_path, "mcp") as gw:
        names = {t["name"] for t in await gw.tools_for_llm({"read_invoice", "admin_end_run"})}
    assert names == {"read_invoice"}
