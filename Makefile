PY := uv run python
OUT ?= results/main
WORKERS ?= 4

.PHONY: setup data preflight preflight-live test smoke pilot dry-run core trigger ablations overhead all analyze demo demo-record demo-mock ui review clean receipts real

setup:            ## Install deps into .venv and create .env from the template
	uv sync
	@test -f .env || cp .env.example .env
	@echo "Edit .env and set ANTHROPIC_API_KEY (or run: ant auth login)"

data:             ## Generate the 50 synthetic invoices + ground truth
	$(PY) -m selfheal.invoices --n 50 --seed 7 --out data/invoices.json

preflight:        ## Offline checks: deps, data, MCP server handshake, mock end-to-end run
	$(PY) scripts/preflight.py

preflight-live:   ## Same + one real LLM run (costs well under $0.01)
	$(PY) scripts/preflight.py --live

test:
	uv run pytest -q

smoke:            ## 24 core runs with the offline mock LLM (no API cost)
	$(PY) experiments/run_matrix.py --experiment core --provider mock --limit 24 --out results/smoke --workers 2

pilot:            ## ~45 real runs spread over configs, faults and trigger modes (~$0.10)
	$(PY) experiments/run_matrix.py --experiment core --tasks 1,2,7 --seeds 0 --out results/pilot --workers $(WORKERS)
	$(PY) experiments/run_matrix.py --experiment trigger_source --tasks 0,1,2 --seeds 0 --out results/pilot --workers $(WORKERS)
	$(PY) experiments/analyze.py --results results/pilot

dry-run:          ## Print run counts and cost estimate for the full matrix
	$(PY) experiments/run_matrix.py --experiment all --dry-run

core:
	$(PY) experiments/run_matrix.py --experiment core --out $(OUT) --workers $(WORKERS) --resume
trigger:
	$(PY) experiments/run_matrix.py --experiment trigger_source --out $(OUT) --workers $(WORKERS) --resume
ablations:
	$(PY) experiments/run_matrix.py --experiment ablation_no_llm_repair --out $(OUT) --workers $(WORKERS) --resume
	$(PY) experiments/run_matrix.py --experiment ablation_b_detectors --out $(OUT) --workers $(WORKERS) --resume
	$(PY) experiments/run_matrix.py --experiment ablation_guardrails --out $(OUT) --workers $(WORKERS) --resume
	$(PY) experiments/run_matrix.py --experiment checkpoint_drift --out $(OUT) --workers $(WORKERS) --resume
overhead:
	$(PY) experiments/run_matrix.py --experiment mcp_overhead --out $(OUT) --workers $(WORKERS) --resume
all:
	$(PY) experiments/run_matrix.py --experiment all --out $(OUT) --workers $(WORKERS) --resume

analyze:
	$(PY) experiments/analyze.py --results $(OUT)

demo:             ## Live demo: persistent fault -> trigger -> pullback -> human review
	$(PY) demo/demo.py --fault timeout --review
demo-record:      ## Same as demo, but labelled on screen as a backup recording
	$(PY) demo/demo.py --fault timeout --review --recording
ui:               ## Web UI demo: paste/upload an invoice, pick config + fault, watch it live (http://127.0.0.1:8765)
	$(PY) demo/ui_server.py
demo-mock:
	$(PY) demo/demo.py --fault timeout --provider mock

review:
	uv run selfheal-review --db results/demo/records.db

clean:
	rm -rf results/smoke results/demo .pytest_cache

RECEIPTS_SHA256 := 63b378ce7373ed2aad3354e8bc14909d2c8c02a9e0a79d57add9743ecc88c429
receipts:         ## Fetch CORD v2 test labels (~0.7 MB JSON, no images) and build data/receipts.json
	mkdir -p data/cord_raw
	for off in 0 10 20 30 40 50 60 70 80 90; do \
	  curl -sSf -o data/cord_raw/test_$$off.json "https://datasets-server.huggingface.co/rows?dataset=naver-clova-ix%2Fcord-v2&config=default&split=test&offset=$$off&length=10"; done
	$(PY) -m selfheal.receipts --raw data/cord_raw --out data/receipts.new.json
	@# Untrusted upstream data reaches the model's prompt: accept it only if it matches the reviewed build.
	@echo "$(RECEIPTS_SHA256)  data/receipts.new.json" | shasum -a 256 -c - \
	  && mv data/receipts.new.json data/receipts.json \
	  || (echo "receipts differ from the reviewed build; inspect data/receipts.new.json before using it"; exit 1)
real:             ## Real-receipt experiment (636 runs)
	$(PY) experiments/run_matrix.py --config experiments/config_receipts.yaml --experiment real_receipts --out results/receipts --workers $(WORKERS) --resume
	$(PY) experiments/analyze.py --results results/receipts --thresholds 20000,40000,68000,100000
