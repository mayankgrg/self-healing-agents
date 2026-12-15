"""Smoke tests for the two demo front ends (offline: scripted mock agent, no API calls)."""

import json
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "demo"))
import ui_server  # noqa: E402


def _demo(tmp_path, *args, env=None):
    return subprocess.run([sys.executable, str(ROOT / "demo" / "demo.py"), "--out", str(tmp_path / "out"), *args],
                          cwd=ROOT, capture_output=True, text=True, timeout=120, env=env)


def test_cli_demo_persistent_fault_escalates(tmp_path):
    p = _demo(tmp_path, "--fault", "timeout", "--provider", "mock")
    assert p.returncode == 0, p.stderr
    row = json.loads((tmp_path / "out" / "demo_result.json").read_text())
    assert row["escalated"] and row["pullbacks"] == 2 and row["unsafe_writes"] == 0


def test_cli_demo_explains_api_failure(tmp_path):
    import os

    env = {**os.environ, "ANTHROPIC_API_KEY": "invalid", "ANTHROPIC_BASE_URL": "http://127.0.0.1:9"}
    p = _demo(tmp_path, "--fault", "fault_free", "--provider", "anthropic", env=env)
    assert p.returncode == 1
    assert "make demo-mock" in p.stdout


@pytest.fixture
def ui(cfg, tmp_path, monkeypatch):
    monkeypatch.setattr(ui_server, "OUT_ROOT", tmp_path)
    samples = ui_server._samples(cfg)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), ui_server.make_handler(cfg, samples))
    host = f"127.0.0.1:{srv.server_address[1]}"
    monkeypatch.setattr(ui_server, "ALLOWED_HOSTS", {host})
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    def call(path, body=None, headers=None):
        data = None if body is None else json.dumps(body).encode()
        head = {"Content-Type": "application/json", **(headers or {})}
        try:
            with urllib.request.urlopen(urllib.request.Request(f"http://{host}{path}", data, head), timeout=30) as r:
                raw = r.read()
                return r.status, json.loads(raw) if raw.startswith(b"{") else raw
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    yield call, samples
    srv.shutdown()
    srv.server_close()


def test_ui_serves_page_and_runs_a_sample(ui):
    call, samples = ui
    assert call("/")[0] == 200
    status, run = call("/api/run", {"text": samples[0]["text"], "sample_key": samples[0]["key"],
                                    "config": "C", "fault": "fault_free", "provider": "mock"})
    assert status == 200
    for _ in range(300):
        state = call(f"/api/run/{run['id']}")[1]
        if state["done"]:
            break
        time.sleep(0.1)
    assert state["done"] and state["error"] is None
    assert state["result"]["success"] and state["result"]["unsafe_writes"] == 0


def test_ui_rejects_bad_requests(ui):
    call, _ = ui
    assert call("/api/run", {"text": ""})[0] == 400
    assert call("/api/run", {"text": "x", "fault": "nope"})[0] == 400
    assert call("/api/run", {"text": "x"}, {"Origin": "http://example.com"})[0] == 403
    assert call("/api/run", {"text": "x"}, {"Content-Type": "text/plain"})[0] == 403
    assert call("/api/run/unknown")[0] == 404
