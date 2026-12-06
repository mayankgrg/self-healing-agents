import copy

import pytest

from selfheal.config import load_config
from selfheal.invoices import generate_invoices, save_invoices


@pytest.fixture
def cfg(tmp_path):
    c = copy.deepcopy(load_config())
    c["llm"]["provider"] = "mock"
    inv = tmp_path / "invoices.json"
    save_invoices(generate_invoices(10, 7), inv)
    c["data"]["invoices_path"] = str(inv)
    c["data"]["n_invoices"] = 10
    c["timeouts"] = {"watchdog_deadline_s": 0.2, "fault_delay_s": 0.35}  # keep tests fast
    c["budgets"]["backoff_s"] = 0.01
    return c
