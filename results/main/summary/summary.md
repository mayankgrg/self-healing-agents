# Results summary (results/main)

Valid runs: 3330  |  excluded (errors): 0

## Attempt log (disclosure)

runs.jsonl holds 4359 rows for 3330 run ids. 1029 earlier attempts were superseded by a resumed run of the same id and are excluded from every metric below.

| status    | cause                                   |   rows |   with_tool_calls |
|:----------|:----------------------------------------|-------:|------------------:|
| llm_error | BadRequestError / invalid_request_error |   1029 |                 3 |

Code version per row: `965fb3b-dirty` × 2580, `b171b15-dirty` × 742, `b171b15` × 8

## Metrics by config

| experiment             | config          | trigger_mode   |   n | success              | any_unsafe_write     |   unsafe_writes_total |   duplicates | escalation_rate      |   latency_p50_s |   latency_p95_s |   tool_calls_mean |   tokens_mean |
|:-----------------------|:----------------|:---------------|----:|:---------------------|:---------------------|----------------------:|-------------:|:---------------------|----------------:|----------------:|------------------:|--------------:|
| ablation_b_detectors   | B_detectors     | none           | 150 | 0.680 [0.607, 0.753] | 0.107 [0.060, 0.153] |                    16 |           16 | 0.000 [0.000, 0.000] |            5.71 |            7.26 |              3.36 |          7713 |
| ablation_guardrails    | B_guardrails    | none           | 300 | 0.500 [0.443, 0.557] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.100 [0.067, 0.137] |            5.61 |            6.75 |              4    |          7306 |
| ablation_guardrails    | C_no_guardrails | external       | 300 | 0.920 [0.890, 0.950] | 0.170 [0.130, 0.213] |                    51 |           51 | 0.000 [0.000, 0.000] |            7    |           10.72 |              4.32 |         12216 |
| ablation_no_llm_repair | C_no_llm_repair | external       | 300 | 0.977 [0.957, 0.993] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.187 [0.147, 0.230] |            7.3  |           10.83 |              4.43 |         12711 |
| checkpoint_drift       | A               | none           |  50 | 0.140 [0.060, 0.240] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |           15.85 |           18.72 |              5.14 |         16225 |
| checkpoint_drift       | B               | none           |  50 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |           12.42 |           15.82 |              6    |         11842 |
| checkpoint_drift       | C               | external       |  50 | 0.060 [0.000, 0.140] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.060 [0.000, 0.140] |           14.71 |           17.54 |              7.18 |         13566 |
| core                   | A               | none           | 600 | 0.750 [0.715, 0.785] | 0.085 [0.065, 0.107] |                    51 |           51 | 0.000 [0.000, 0.000] |            5.5  |            7.91 |              3.25 |          9188 |
| core                   | B               | none           | 600 | 0.750 [0.715, 0.785] | 0.085 [0.063, 0.107] |                    51 |           51 | 0.000 [0.000, 0.000] |            5.21 |            6.47 |              3.75 |          7829 |
| core                   | C               | external       | 600 | 0.982 [0.970, 0.992] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.195 [0.162, 0.225] |            5.57 |           10.07 |              3.96 |         10435 |
| mcp_overhead           | C_direct        | external       | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.140, 0.267] |            4.78 |            5.7  |              3    |          8447 |
| trigger_source         | C               | agent          |  60 | 0.067 [0.017, 0.133] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.633 [0.517, 0.750] |            8.83 |           36.78 |             11.28 |         14533 |
| trigger_source         | C               | external       |  60 | 0.067 [0.017, 0.133] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.650 [0.533, 0.767] |            5.57 |           12.52 |              5.23 |          6993 |
| trigger_source         | C               | none           |  60 | 0.067 [0.017, 0.133] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.017 [0.000, 0.050] |            6.23 |           18.69 |              6    |          8406 |

## Metrics by config x scenario

| experiment             | config          | trigger_mode   | scenario               |   n | success              | any_unsafe_write     |   unsafe_writes_total |   duplicates | escalation_rate      |   latency_p50_s |   latency_p95_s |   tool_calls_mean |   tokens_mean |
|:-----------------------|:----------------|:---------------|:-----------------------|----:|:---------------------|:---------------------|----------------------:|-------------:|:---------------------|----------------:|----------------:|------------------:|--------------:|
| ablation_b_detectors   | B_detectors     | none           | inconsistent           |  48 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            4.97 |            6.47 |              2    |          6060 |
| ablation_b_detectors   | B_detectors     | none           | malformed_json         |  51 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            5.5  |            8.23 |              4    |          8522 |
| ablation_b_detectors   | B_detectors     | none           | timeout                |  51 | 1.000 [1.000, 1.000] | 0.314 [0.196, 0.451] |                    16 |           16 | 0.000 [0.000, 0.000] |            6.16 |            7.09 |              4    |          8459 |
| ablation_guardrails    | B_guardrails    | none           | inconsistent           | 150 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            5.17 |            6.1  |              4    |          6153 |
| ablation_guardrails    | B_guardrails    | none           | timeout                | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.133, 0.267] |            6.08 |            7.02 |              4    |          8460 |
| ablation_guardrails    | C_no_guardrails | external       | inconsistent           | 150 | 0.840 [0.780, 0.893] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            9.17 |           11.14 |              4.64 |         15969 |
| ablation_guardrails    | C_no_guardrails | external       | timeout                | 150 | 1.000 [1.000, 1.000] | 0.340 [0.260, 0.413] |                    51 |           51 | 0.000 [0.000, 0.000] |            6.02 |            6.93 |              4    |          8464 |
| ablation_no_llm_repair | C_no_llm_repair | external       | inconsistent           | 150 | 0.953 [0.920, 0.987] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.173 [0.113, 0.240] |            9.48 |           11.24 |              4.87 |         16874 |
| ablation_no_llm_repair | C_no_llm_repair | external       | malformed_json         | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.140, 0.267] |            4.94 |            6.86 |              4    |          8548 |
| checkpoint_drift       | A               | none           | drift_after_validation |  50 | 0.140 [0.060, 0.240] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |           15.85 |           18.72 |              5.14 |         16225 |
| checkpoint_drift       | B               | none           | drift_after_validation |  50 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |           12.42 |           15.82 |              6    |         11842 |
| checkpoint_drift       | C               | external       | drift_after_validation |  50 | 0.060 [0.000, 0.140] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.060 [0.000, 0.140] |           14.71 |           17.54 |              7.18 |         13566 |
| core                   | A               | none           | fault_free             | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            4.73 |            5.76 |              3    |          8387 |
| core                   | A               | none           | inconsistent           | 150 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            4.77 |            5.45 |              2    |          6097 |
| core                   | A               | none           | malformed_json         | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            6.18 |            7.53 |              4    |         11066 |
| core                   | A               | none           | timeout                | 150 | 1.000 [1.000, 1.000] | 0.340 [0.267, 0.413] |                    51 |           51 | 0.000 [0.000, 0.000] |            7.25 |            8.47 |              4    |         11202 |
| core                   | B               | none           | fault_free             | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            4.73 |            5.61 |              3    |          8395 |
| core                   | B               | none           | inconsistent           | 150 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            5.13 |            5.9  |              4    |          6088 |
| core                   | B               | none           | malformed_json         | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            5.08 |            5.97 |              4    |          8452 |
| core                   | B               | none           | timeout                | 150 | 1.000 [1.000, 1.000] | 0.340 [0.267, 0.420] |                    51 |           51 | 0.000 [0.000, 0.000] |            5.93 |            6.94 |              4    |          8379 |
| core                   | C               | external       | fault_free             | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.140, 0.267] |            4.67 |            5.62 |              3    |          8392 |
| core                   | C               | external       | inconsistent           | 150 | 0.927 [0.880, 0.967] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.180 [0.120, 0.240] |            9.21 |           10.73 |              4.82 |         16475 |
| core                   | C               | external       | malformed_json         | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.140, 0.267] |            4.89 |            6.07 |              4    |          8474 |
| core                   | C               | external       | timeout                | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.133, 0.267] |            6.01 |            7.24 |              4    |          8398 |
| mcp_overhead           | C_direct        | external       | fault_free             | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.133, 0.267] |            4.78 |            5.7  |              3    |          8447 |
| trigger_source         | C               | agent          | inconsistent           |  18 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            4.74 |            5.73 |              2    |          6671 |
| trigger_source         | C               | agent          | malformed_json         |  21 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 1.000 [1.000, 1.000] |            9.33 |           13.2  |             13.33 |         18136 |
| trigger_source         | C               | agent          | timeout                |  21 | 0.190 [0.048, 0.381] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.810 [0.619, 0.952] |           31.51 |           37.17 |             17.19 |         17668 |
| trigger_source         | C               | external       | inconsistent           |  18 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            4.71 |            5.46 |              2    |          6127 |
| trigger_source         | C               | external       | malformed_json         |  21 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 1.000 [1.000, 1.000] |            4.17 |            9.83 |              6.86 |          9099 |
| trigger_source         | C               | external       | timeout                |  21 | 0.190 [0.048, 0.381] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.857 [0.714, 1.000] |            9.49 |           12.74 |              6.38 |          5628 |
| trigger_source         | C               | none           | inconsistent           |  18 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            4.96 |            6.47 |              2.11 |          6309 |
| trigger_source         | C               | none           | malformed_json         |  21 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            5.95 |            8.46 |              6.62 |          9532 |
| trigger_source         | C               | none           | timeout                |  21 | 0.190 [0.048, 0.381] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.048 [0.000, 0.190] |           15.48 |           20.13 |              8.71 |          9078 |

## RQ(i): paired C vs B (by task, seed)

| scenario | pairs | success diff C-B (95% CI) | C only | B only | McNemar exact p |
|---|---|---|---|---|---|
| ALL | 600 | 0.232 [0.198, 0.265] | 139 | 0 | 2.87e-42 |
| fault_free | 150 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |
| inconsistent | 150 | 0.927 [0.880, 0.967] | 139 | 0 | 2.87e-42 |
| malformed_json | 150 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |
| timeout | 150 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |

### Same comparison with the invoice as the unit (sensitivity check)

Seeds are repeated conditions on the same 50 invoices, so rows are not independent. This table resamples invoices and tests per-invoice mean differences.

| scenario | invoices | per-invoice mean diff C-B (95% cluster CI) | C better | B better | sign test p |
|---|---|---|---|---|---|
| ALL | 50 | 0.232 [0.222, 0.242] | 50 | 0 | 1.776e-15 |
| fault_free | 50 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |
| inconsistent | 50 | 0.927 [0.887, 0.967] | 50 | 0 | 1.776e-15 |
| malformed_json | 50 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |
| timeout | 50 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |

## Attribution: recovery vs guardrails (core B/C + ablation_guardrails)

| recovery       | guardrails   | config          | scenario     |   n | success              | any_unsafe_write     |   duplicates | code_version          |
|:---------------|:-------------|:----------------|:-------------|----:|:---------------------|:---------------------|-------------:|:----------------------|
| fixed retries  | off          | B               | inconsistent | 150 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |            0 | 965fb3b-dirty         |
| fixed retries  | on           | B_guardrails    | inconsistent | 150 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] |            0 | b171b15,b171b15-dirty |
| typed recovery | off          | C_no_guardrails | inconsistent | 150 | 0.840 [0.780, 0.900] | 0.000 [0.000, 0.000] |            0 | b171b15-dirty         |
| typed recovery | on           | C               | inconsistent | 150 | 0.927 [0.880, 0.967] | 0.000 [0.000, 0.000] |            0 | 965fb3b-dirty         |
| fixed retries  | off          | B               | timeout      | 150 | 1.000 [1.000, 1.000] | 0.340 [0.260, 0.420] |           51 | 965fb3b-dirty         |
| fixed retries  | on           | B_guardrails    | timeout      | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |            0 | b171b15,b171b15-dirty |
| typed recovery | off          | C_no_guardrails | timeout      | 150 | 1.000 [1.000, 1.000] | 0.340 [0.267, 0.420] |           51 | b171b15-dirty         |
| typed recovery | on           | C               | timeout      | 150 | 1.000 [1.000, 1.000] | 0.000 [0.000, 0.000] |            0 | 965fb3b-dirty         |

**Note:** cells ran at different code versions (see code_version). The commits between them change no code path that B or C take in these two scenarios, but the comparison is across versions.

## Recovery success by fault type

| config   |   inconsistent |   malformed_json |   timeout |
|:---------|---------------:|-----------------:|----------:|
| A        |          0     |                1 |         1 |
| B        |          0     |                1 |         1 |
| C        |          0.927 |                1 |         1 |

## Detector confusion (injected vs first detected)

| injected_label   |   ARITH |   NONE |   PARSE |   TIMEOUT |
|:-----------------|--------:|-------:|--------:|----------:|
| ARITH            |     552 |      0 |       0 |         0 |
| NONE             |       0 |    300 |       0 |         0 |
| PARSE            |       0 |      0 |     414 |         0 |
| TIMEOUT          |       0 |      0 |       0 |       414 |

False-positive rate on fault-free runs: 0.000 (includes real LLM extraction errors)

## RQ(ii): trigger source (persistent faults)

| trigger_mode   |   n |   success |   pulled_back |   trigger_delay_mean |   trigger_delay_median |   tool_calls |   tokens |
|:---------------|----:|----------:|--------------:|---------------------:|-----------------------:|-------------:|---------:|
| agent          |  60 |     0.067 |         0.617 |                6.865 |                      6 |       11.283 | 13365.9  |
| external       |  60 |     0.067 |         0.633 |                3     |                      3 |        5.233 |  6354.53 |
| none           |  60 |     0.067 |         0     |              nan     |                    nan |        6     |  7701.07 |

## RQ(iii): guardrails

Blocks recorded by write_record (C only enforces guardrails):

| config       |   duplicate |
|:-------------|------------:|
| B_guardrails |          51 |
| C            |          63 |

Unsafe writes in A/B that guardrails would have prevented = duplicates + unvalidated (invalid) writes; see `unsafe_duplicate` / `unsafe_invalid` columns in runs.jsonl.

Hold-threshold replay:

|                                               |   1000.0 |   2500.0 |   5000.0 |   10000.0 |
|:----------------------------------------------|---------:|---------:|---------:|----------:|
| ('ablation_b_detectors', 'B_detectors')       |     0.74 |    0.42  |    0.2   |     0.16  |
| ('ablation_guardrails', 'B_guardrails')       |     0.74 |    0.42  |    0.2   |     0.16  |
| ('ablation_guardrails', 'C_no_guardrails')    |     0.74 |    0.42  |    0.2   |     0.16  |
| ('ablation_no_llm_repair', 'C_no_llm_repair') |     0.74 |    0.42  |    0.2   |     0.16  |
| ('checkpoint_drift', 'A')                     |     0.74 |    0.42  |    0.2   |     0.16  |
| ('checkpoint_drift', 'B')                     |     0.74 |    0.42  |    0.2   |     0.16  |
| ('checkpoint_drift', 'C')                     |     1    |    1     |    1     |     1     |
| ('core', 'A')                                 |     0.74 |    0.42  |    0.2   |     0.16  |
| ('core', 'B')                                 |     0.74 |    0.42  |    0.2   |     0.16  |
| ('core', 'C')                                 |     0.74 |    0.42  |    0.2   |     0.16  |
| ('mcp_overhead', 'C_direct')                  |     0.74 |    0.42  |    0.2   |     0.16  |
| ('trigger_source', 'C')                       |     0.75 |    0.544 |    0.528 |     0.528 |

## MCP overhead (fault-free C: MCP vs direct calls)

MCP   p50=4.67s p95=5.62s
Direct p50=4.78s p95=5.70s
