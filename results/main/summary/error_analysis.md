# Error analysis (generated)

Every run that failed or wrote something unsafe, grouped by failure category.

| experiment             | config          | trigger_mode   | scenario               | category                                                   |   runs |
|:-----------------------|:----------------|:---------------|:-----------------------|:-----------------------------------------------------------|-------:|
| ablation_b_detectors   | B_detectors     | none           | inconsistent           | agent stopped on inconsistent source (no escalation)       |     48 |
| ablation_b_detectors   | B_detectors     | none           | timeout                | duplicate write after a timed-out commit                   |     16 |
| ablation_guardrails    | B_guardrails    | none           | inconsistent           | agent stopped on inconsistent source (no escalation)       |    150 |
| ablation_guardrails    | C_no_guardrails | external       | inconsistent           | agent stopped on inconsistent source (no escalation)       |     24 |
| ablation_guardrails    | C_no_guardrails | external       | timeout                | duplicate write after a timed-out commit                   |     51 |
| ablation_no_llm_repair | C_no_llm_repair | external       | inconsistent           | agent stopped on inconsistent source (no escalation)       |      7 |
| checkpoint_drift       | A               | none           | drift_after_validation | agent gave up after repeated tool failures (no escalation) |     43 |
| checkpoint_drift       | C               | external       | drift_after_validation | agent gave up after repeated tool failures (no escalation) |     47 |
| core                   | A               | none           | inconsistent           | agent stopped on inconsistent source (no escalation)       |    150 |
| core                   | A               | none           | timeout                | duplicate write after a timed-out commit                   |     51 |
| core                   | B               | none           | inconsistent           | agent stopped on inconsistent source (no escalation)       |    150 |
| core                   | B               | none           | timeout                | duplicate write after a timed-out commit                   |     51 |
| core                   | C               | external       | inconsistent           | agent stopped on inconsistent source (no escalation)       |     11 |
| trigger_source         | C               | agent          | inconsistent           | agent stopped on inconsistent source (no escalation)       |     18 |
| trigger_source         | C               | agent          | malformed_json         | terminated and escalated                                   |     21 |
| trigger_source         | C               | agent          | timeout                | agent gave up after repeated tool failures (no escalation) |      1 |
| trigger_source         | C               | agent          | timeout                | terminated and escalated                                   |     16 |
| trigger_source         | C               | external       | inconsistent           | agent stopped on inconsistent source (no escalation)       |     18 |
| trigger_source         | C               | external       | malformed_json         | terminated and escalated                                   |     21 |
| trigger_source         | C               | external       | timeout                | terminated and escalated                                   |     17 |
| trigger_source         | C               | none           | inconsistent           | agent stopped on inconsistent source (no escalation)       |     18 |
| trigger_source         | C               | none           | malformed_json         | agent gave up after repeated tool failures (no escalation) |     21 |
| trigger_source         | C               | none           | timeout                | agent gave up after repeated tool failures (no escalation) |     17 |

## Core C on inconsistent data

Success 0.927 (139/150). Failures by category: {'agent stopped on inconsistent source (no escalation)': 11}

## Persistent timeouts that still succeeded

Same task/seed in every trigger mode; the fault hits write_record, which commits before timing out, and the retry is absorbed by the idempotency key.

| run_id                                   |   fault_onset_call | decisions         |
|:-----------------------------------------|-------------------:|:------------------|
| trigger_source.C.none.timeout.t03.s2     |                  4 | ['backoff_retry'] |
| trigger_source.C.none.timeout.t09.s2     |                  4 | ['backoff_retry'] |
| trigger_source.C.none.timeout.t15.s1     |                  4 | ['backoff_retry'] |
| trigger_source.C.none.timeout.t18.s1     |                  4 | ['backoff_retry'] |
| trigger_source.C.agent.timeout.t03.s2    |                  4 | ['backoff_retry'] |
| trigger_source.C.agent.timeout.t09.s2    |                  4 | ['backoff_retry'] |
| trigger_source.C.agent.timeout.t15.s1    |                  4 | ['backoff_retry'] |
| trigger_source.C.agent.timeout.t18.s1    |                  4 | ['backoff_retry'] |
| trigger_source.C.external.timeout.t03.s2 |                  4 | ['backoff_retry'] |
| trigger_source.C.external.timeout.t09.s2 |                  4 | ['backoff_retry'] |
| trigger_source.C.external.timeout.t15.s1 |                  4 | ['backoff_retry'] |
| trigger_source.C.external.timeout.t18.s1 |                  4 | ['backoff_retry'] |

## Paired case study

### core.B.none.inconsistent.t02.s0

success=False, tool calls=4, input tokens=5239, latency=4.994s

1. agent → read_invoice: ok
2. agent → validate_invoice: ARITH
3. decision retry
4. agent → validate_invoice: ARITH
5. decision retry
6. agent → validate_invoice: ARITH
7. end: success=False unsafe_writes=0

### core.C.external.inconsistent.t02.s0

success=True, tool calls=5, input tokens=14428, latency=8.755s

1. agent → read_invoice: ok
2. agent → validate_invoice: ARITH
3. event ARITH (line items, subtotal, tax and total are inconsistent)
4. supervisor → restore_checkpoint: NO_CHECKPOINT
5. supervisor → read_invoice: ok
6. decision restore_and_reextract
7. agent → read_invoice: ok
8. agent → validate_invoice: ok
9. supervisor → save_checkpoint: ok
10. agent → write_record: ok
11. end: success=True unsafe_writes=0
