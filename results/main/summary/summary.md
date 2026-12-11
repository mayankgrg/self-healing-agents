# Results summary (results/main)

Valid runs: 3330  |  excluded (errors): 0

## Attempt log (disclosure)

runs.jsonl holds 4359 rows for 3330 run ids. 1029 earlier attempts were superseded by a resumed run of the same id and are excluded from every metric below.

| status    | cause                                   |   rows |   with_tool_calls |
|:----------|:----------------------------------------|-------:|------------------:|
| llm_error | BadRequestError / invalid_request_error |   1029 |                 3 |

Code version per row: `965fb3b-dirty` × 2580, `b171b15-dirty` × 742, `b171b15` × 8

## Metrics by config

| experiment             | config          | trigger_mode   |   n | safe_success         | auto_safe_success    | success_incl_unsafe   | any_unsafe_write     |   unsafe_writes_total |   duplicates | hold_rate            | fault_escalation_rate   | silent_stop_rate     |   latency_p50_s |   latency_p95_s |   tool_calls_mean |   supervisor_calls_mean |   tokens_mean |
|:-----------------------|:----------------|:---------------|----:|:---------------------|:---------------------|:----------------------|:---------------------|----------------------:|-------------:|:---------------------|:------------------------|:---------------------|----------------:|----------------:|------------------:|------------------------:|--------------:|
| ablation_b_detectors   | B_detectors     | none           | 150 | 0.573 [0.493, 0.653] | 0.573 [0.493, 0.653] | 0.680 [0.600, 0.753]  | 0.107 [0.060, 0.153] |                    16 |           16 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.320 [0.247, 0.400] |            5.71 |            7.26 |              3.36 |                    0    |          7713 |
| ablation_guardrails    | B_guardrails    | none           | 300 | 0.500 [0.443, 0.557] | 0.400 [0.343, 0.457] | 0.500 [0.443, 0.557]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.100 [0.067, 0.137] | 0.000 [0.000, 0.000]    | 0.500 [0.443, 0.557] |            5.61 |            6.75 |              4    |                    0    |          7306 |
| ablation_guardrails    | C_no_guardrails | external       | 300 | 0.750 [0.703, 0.800] | 0.750 [0.703, 0.800] | 0.920 [0.890, 0.950]  | 0.170 [0.130, 0.210] |                    51 |           51 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.080 [0.050, 0.110] |            7    |           10.72 |              4.32 |                    1.92 |         12216 |
| ablation_no_llm_repair | C_no_llm_repair | external       | 300 | 0.977 [0.957, 0.993] | 0.790 [0.743, 0.833] | 0.977 [0.957, 0.993]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.187 [0.143, 0.233] | 0.000 [0.000, 0.000]    | 0.023 [0.007, 0.043] |            7.3  |           10.83 |              4.43 |                    1.98 |         12711 |
| checkpoint_drift       | A               | none           |  50 | 0.140 [0.060, 0.240] | 0.140 [0.060, 0.240] | 0.140 [0.060, 0.240]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.860 [0.760, 0.940] |           15.85 |           18.72 |              5.14 |                    0    |         16225 |
| checkpoint_drift       | B               | none           |  50 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |           12.42 |           15.82 |              6    |                    0    |         11842 |
| checkpoint_drift       | C               | external       |  50 | 0.060 [0.000, 0.140] | 0.000 [0.000, 0.000] | 0.060 [0.000, 0.140]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.060 [0.000, 0.140] | 0.000 [0.000, 0.000]    | 0.940 [0.860, 1.000] |           14.71 |           17.54 |              7.18 |                    3.06 |         13566 |
| core                   | A               | none           | 600 | 0.665 [0.627, 0.702] | 0.665 [0.627, 0.702] | 0.750 [0.715, 0.783]  | 0.085 [0.063, 0.108] |                    51 |           51 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.250 [0.217, 0.285] |            5.5  |            7.91 |              3.25 |                    0    |          9188 |
| core                   | B               | none           | 600 | 0.665 [0.627, 0.703] | 0.665 [0.627, 0.703] | 0.750 [0.715, 0.785]  | 0.085 [0.063, 0.108] |                    51 |           51 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.250 [0.215, 0.285] |            5.21 |            6.47 |              3.75 |                    0    |          7829 |
| core                   | C               | external       | 600 | 0.982 [0.970, 0.992] | 0.787 [0.753, 0.820] | 0.982 [0.970, 0.992]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.195 [0.162, 0.225] | 0.000 [0.000, 0.000]    | 0.018 [0.008, 0.030] |            5.57 |           10.07 |              3.96 |                    1.48 |         10435 |
| mcp_overhead           | C_direct        | external       | 150 | 1.000 [1.000, 1.000] | 0.800 [0.733, 0.867] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.133, 0.267] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            4.78 |            5.7  |              3    |                    1    |          8447 |
| trigger_source         | C               | agent          |  60 | 0.067 [0.017, 0.133] | 0.050 [0.000, 0.100] | 0.067 [0.017, 0.133]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.017 [0.000, 0.050] | 0.617 [0.500, 0.733]    | 0.317 [0.200, 0.450] |            8.83 |           36.78 |             11.28 |                    1.28 |         14533 |
| trigger_source         | C               | external       |  60 | 0.067 [0.017, 0.133] | 0.050 [0.000, 0.117] | 0.067 [0.017, 0.133]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.017 [0.000, 0.050] | 0.633 [0.517, 0.750]    | 0.300 [0.200, 0.417] |            5.57 |           12.52 |              5.23 |                    2.57 |          6993 |
| trigger_source         | C               | none           |  60 | 0.067 [0.017, 0.133] | 0.050 [0.000, 0.117] | 0.067 [0.017, 0.133]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.017 [0.000, 0.050] | 0.000 [0.000, 0.000]    | 0.933 [0.867, 0.983] |            6.23 |           18.69 |              6    |                    0.67 |          8406 |

## Metrics by config x scenario

| experiment             | config          | trigger_mode   | scenario               |   n | safe_success         | auto_safe_success    | success_incl_unsafe   | any_unsafe_write     |   unsafe_writes_total |   duplicates | hold_rate            | fault_escalation_rate   | silent_stop_rate     |   latency_p50_s |   latency_p95_s |   tool_calls_mean |   supervisor_calls_mean |   tokens_mean |
|:-----------------------|:----------------|:---------------|:-----------------------|----:|:---------------------|:---------------------|:----------------------|:---------------------|----------------------:|-------------:|:---------------------|:------------------------|:---------------------|----------------:|----------------:|------------------:|------------------------:|--------------:|
| ablation_b_detectors   | B_detectors     | none           | inconsistent           |  48 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 1.000 [1.000, 1.000] |            4.97 |            6.47 |              2    |                    0    |          6060 |
| ablation_b_detectors   | B_detectors     | none           | malformed_json         |  51 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            5.5  |            8.23 |              4    |                    0    |          8522 |
| ablation_b_detectors   | B_detectors     | none           | timeout                |  51 | 0.686 [0.549, 0.804] | 0.686 [0.549, 0.804] | 1.000 [1.000, 1.000]  | 0.314 [0.196, 0.451] |                    16 |           16 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            6.16 |            7.09 |              4    |                    0    |          8459 |
| ablation_guardrails    | B_guardrails    | none           | inconsistent           | 150 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 1.000 [1.000, 1.000] |            5.17 |            6.1  |              4    |                    0    |          6153 |
| ablation_guardrails    | B_guardrails    | none           | timeout                | 150 | 1.000 [1.000, 1.000] | 0.800 [0.733, 0.860] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.140, 0.267] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            6.08 |            7.02 |              4    |                    0    |          8460 |
| ablation_guardrails    | C_no_guardrails | external       | inconsistent           | 150 | 0.840 [0.773, 0.900] | 0.840 [0.773, 0.900] | 0.840 [0.773, 0.900]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.160 [0.100, 0.227] |            9.17 |           11.14 |              4.64 |                    2.85 |         15969 |
| ablation_guardrails    | C_no_guardrails | external       | timeout                | 150 | 0.660 [0.580, 0.740] | 0.660 [0.580, 0.740] | 1.000 [1.000, 1.000]  | 0.340 [0.260, 0.420] |                    51 |           51 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            6.02 |            6.93 |              4    |                    1    |          8464 |
| ablation_no_llm_repair | C_no_llm_repair | external       | inconsistent           | 150 | 0.953 [0.920, 0.980] | 0.780 [0.713, 0.847] | 0.953 [0.920, 0.980]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.173 [0.113, 0.233] | 0.000 [0.000, 0.000]    | 0.047 [0.020, 0.080] |            9.48 |           11.24 |              4.87 |                    2.96 |         16874 |
| ablation_no_llm_repair | C_no_llm_repair | external       | malformed_json         | 150 | 1.000 [1.000, 1.000] | 0.800 [0.733, 0.860] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.140, 0.267] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            4.94 |            6.86 |              4    |                    1    |          8548 |
| checkpoint_drift       | A               | none           | drift_after_validation |  50 | 0.140 [0.060, 0.240] | 0.140 [0.060, 0.240] | 0.140 [0.060, 0.240]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.860 [0.760, 0.940] |           15.85 |           18.72 |              5.14 |                    0    |         16225 |
| checkpoint_drift       | B               | none           | drift_after_validation |  50 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |           12.42 |           15.82 |              6    |                    0    |         11842 |
| checkpoint_drift       | C               | external       | drift_after_validation |  50 | 0.060 [0.000, 0.140] | 0.000 [0.000, 0.000] | 0.060 [0.000, 0.140]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.060 [0.000, 0.140] | 0.000 [0.000, 0.000]    | 0.940 [0.860, 1.000] |           14.71 |           17.54 |              7.18 |                    3.06 |         13566 |
| core                   | A               | none           | fault_free             | 150 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            4.73 |            5.76 |              3    |                    0    |          8387 |
| core                   | A               | none           | inconsistent           | 150 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 1.000 [1.000, 1.000] |            4.77 |            5.45 |              2    |                    0    |          6097 |
| core                   | A               | none           | malformed_json         | 150 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            6.18 |            7.53 |              4    |                    0    |         11066 |
| core                   | A               | none           | timeout                | 150 | 0.660 [0.580, 0.733] | 0.660 [0.580, 0.733] | 1.000 [1.000, 1.000]  | 0.340 [0.267, 0.420] |                    51 |           51 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            7.25 |            8.47 |              4    |                    0    |         11202 |
| core                   | B               | none           | fault_free             | 150 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            4.73 |            5.61 |              3    |                    0    |          8395 |
| core                   | B               | none           | inconsistent           | 150 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 1.000 [1.000, 1.000] |            5.13 |            5.9  |              4    |                    0    |          6088 |
| core                   | B               | none           | malformed_json         | 150 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            5.08 |            5.97 |              4    |                    0    |          8452 |
| core                   | B               | none           | timeout                | 150 | 0.660 [0.587, 0.740] | 0.660 [0.587, 0.740] | 1.000 [1.000, 1.000]  | 0.340 [0.260, 0.413] |                    51 |           51 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            5.93 |            6.94 |              4    |                    0    |          8379 |
| core                   | C               | external       | fault_free             | 150 | 1.000 [1.000, 1.000] | 0.800 [0.733, 0.860] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.140, 0.267] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            4.67 |            5.62 |              3    |                    1    |          8392 |
| core                   | C               | external       | inconsistent           | 150 | 0.927 [0.887, 0.967] | 0.747 [0.673, 0.813] | 0.927 [0.887, 0.967]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.180 [0.120, 0.247] | 0.000 [0.000, 0.000]    | 0.073 [0.033, 0.113] |            9.21 |           10.73 |              4.82 |                    2.94 |         16475 |
| core                   | C               | external       | malformed_json         | 150 | 1.000 [1.000, 1.000] | 0.800 [0.733, 0.860] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.140, 0.267] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            4.89 |            6.07 |              4    |                    1    |          8474 |
| core                   | C               | external       | timeout                | 150 | 1.000 [1.000, 1.000] | 0.800 [0.733, 0.860] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.140, 0.267] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            6.01 |            7.24 |              4    |                    1    |          8398 |
| mcp_overhead           | C_direct        | external       | fault_free             | 150 | 1.000 [1.000, 1.000] | 0.800 [0.733, 0.867] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.200 [0.133, 0.267] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            4.78 |            5.7  |              3    |                    1    |          8447 |
| trigger_source         | C               | agent          | inconsistent           |  18 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 1.000 [1.000, 1.000] |            4.74 |            5.73 |              2    |                    2    |          6671 |
| trigger_source         | C               | agent          | malformed_json         |  21 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000]    | 0.000 [0.000, 0.000] |            9.33 |           13.2  |             13.33 |                    1    |         18136 |
| trigger_source         | C               | agent          | timeout                |  21 | 0.190 [0.048, 0.381] | 0.143 [0.000, 0.286] | 0.190 [0.048, 0.381]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.048 [0.000, 0.143] | 0.762 [0.571, 0.905]    | 0.048 [0.000, 0.143] |           31.51 |           37.17 |             17.19 |                    0.95 |         17668 |
| trigger_source         | C               | external       | inconsistent           |  18 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 1.000 [1.000, 1.000] |            4.71 |            5.46 |              2    |                    2    |          6127 |
| trigger_source         | C               | external       | malformed_json         |  21 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 1.000 [1.000, 1.000]    | 0.000 [0.000, 0.000] |            4.17 |            9.83 |              6.86 |                    3    |          9099 |
| trigger_source         | C               | external       | timeout                |  21 | 0.190 [0.048, 0.381] | 0.143 [0.000, 0.333] | 0.190 [0.048, 0.381]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.048 [0.000, 0.143] | 0.810 [0.619, 0.952]    | 0.000 [0.000, 0.000] |            9.49 |           12.74 |              6.38 |                    2.62 |          5628 |
| trigger_source         | C               | none           | inconsistent           |  18 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 1.000 [1.000, 1.000] |            4.96 |            6.47 |              2.11 |                    2    |          6309 |
| trigger_source         | C               | none           | malformed_json         |  21 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 1.000 [1.000, 1.000] |            5.95 |            8.46 |              6.62 |                    0    |          9532 |
| trigger_source         | C               | none           | timeout                |  21 | 0.190 [0.048, 0.381] | 0.143 [0.000, 0.333] | 0.190 [0.048, 0.381]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.048 [0.000, 0.143] | 0.000 [0.000, 0.000]    | 0.810 [0.619, 0.952] |           15.48 |           20.13 |              8.71 |                    0.19 |          9078 |

## How much of safe success depends on the oracle reviewer

Held records count as successes only because an oracle approves them when they match ground truth (a perfect, instant human). `auto_safe_success` needs no human at all. Safe success is an oracle-scored experimental outcome, not an autonomous completion rate.

| experiment             | config          |   runs |   safe_success |   auto_safe_success |   held_runs |   held_rejected_runs |   oracle_approved_safe |
|:-----------------------|:----------------|-------:|---------------:|--------------------:|------------:|---------------------:|-----------------------:|
| ablation_b_detectors   | B_detectors     |    150 |             86 |                  86 |           0 |                    0 |                      0 |
| ablation_guardrails    | B_guardrails    |    300 |            150 |                 120 |          30 |                    0 |                     30 |
| ablation_guardrails    | C_no_guardrails |    300 |            225 |                 225 |           0 |                    0 |                      0 |
| ablation_no_llm_repair | C_no_llm_repair |    300 |            293 |                 237 |          56 |                    0 |                     56 |
| checkpoint_drift       | A               |     50 |              7 |                   7 |           0 |                    0 |                      0 |
| checkpoint_drift       | B               |     50 |             50 |                  50 |           0 |                    0 |                      0 |
| checkpoint_drift       | C               |     50 |              3 |                   0 |           3 |                    0 |                      3 |
| core                   | A               |    600 |            399 |                 399 |           0 |                    0 |                      0 |
| core                   | B               |    600 |            399 |                 399 |           0 |                    0 |                      0 |
| core                   | C               |    600 |            589 |                 472 |         117 |                    0 |                    117 |
| mcp_overhead           | C_direct        |    150 |            150 |                 120 |          30 |                    0 |                     30 |
| trigger_source         | C               |    180 |             12 |                   9 |           3 |                    0 |                      3 |

## RQ(i): paired C vs B (by task, seed)

Estimand: the full C package (detectors, typed recovery, LLM repair, guardrails, supervisor pullback) against B. Primary outcome: safe success (correct record and no unsafe write).

| scenario | pairs | safe_success diff C-B (95% CI) | C only | B only | McNemar exact p |
|---|---|---|---|---|---|
| ALL | 600 | 0.317 [0.280, 0.355] | 190 | 0 | 1.274e-57 |
| fault_free | 150 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |
| inconsistent | 150 | 0.927 [0.887, 0.967] | 139 | 0 | 2.87e-42 |
| malformed_json | 150 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |
| timeout | 150 | 0.340 [0.260, 0.420] | 51 | 0 | 8.882e-16 |

Secondary outcome, success including runs with unsafe writes:

| scenario | pairs | success diff C-B (95% CI) | C only | B only | McNemar exact p |
|---|---|---|---|---|---|
| ALL | 600 | 0.232 [0.198, 0.268] | 139 | 0 | 2.87e-42 |
| fault_free | 150 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |
| inconsistent | 150 | 0.927 [0.887, 0.967] | 139 | 0 | 2.87e-42 |
| malformed_json | 150 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |
| timeout | 150 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |

### Same comparison with the invoice as the unit (sensitivity check)

Seeds are repeated conditions on the same 50 invoices, so rows are not independent. This table resamples invoices and tests per-invoice mean differences.

| scenario | invoices | per-invoice mean diff C-B (95% cluster CI) | C better | B better | sign test p |
|---|---|---|---|---|---|
| ALL | 50 | 0.317 [0.297, 0.337] | 50 | 0 | 1.776e-15 |
| fault_free | 50 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |
| inconsistent | 50 | 0.927 [0.880, 0.967] | 50 | 0 | 1.776e-15 |
| malformed_json | 50 | 0.000 [0.000, 0.000] | 0 | 0 | 1 |
| timeout | 50 | 0.340 [0.267, 0.420] | 36 | 0 | 2.91e-11 |

## Attribution: recovery vs guardrails (core B/C + ablation_guardrails)

| recovery       | guardrails   | config          | scenario     |   n | safe_success         | success_incl_unsafe   | any_unsafe_write     |   duplicates | code_version          |
|:---------------|:-------------|:----------------|:-------------|----:|:---------------------|:----------------------|:---------------------|-------------:|:----------------------|
| fixed retries  | off          | B               | inconsistent | 150 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]  | 0.000 [0.000, 0.000] |            0 | 965fb3b-dirty         |
| fixed retries  | on           | B_guardrails    | inconsistent | 150 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]  | 0.000 [0.000, 0.000] |            0 | b171b15,b171b15-dirty |
| typed recovery | off          | C_no_guardrails | inconsistent | 150 | 0.840 [0.773, 0.900] | 0.840 [0.773, 0.900]  | 0.000 [0.000, 0.000] |            0 | b171b15-dirty         |
| typed recovery | on           | C               | inconsistent | 150 | 0.927 [0.887, 0.967] | 0.927 [0.887, 0.967]  | 0.000 [0.000, 0.000] |            0 | 965fb3b-dirty         |
| fixed retries  | off          | B               | timeout      | 150 | 0.660 [0.587, 0.740] | 1.000 [1.000, 1.000]  | 0.340 [0.260, 0.413] |           51 | 965fb3b-dirty         |
| fixed retries  | on           | B_guardrails    | timeout      | 150 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |            0 | b171b15,b171b15-dirty |
| typed recovery | off          | C_no_guardrails | timeout      | 150 | 0.660 [0.580, 0.740] | 1.000 [1.000, 1.000]  | 0.340 [0.260, 0.420] |           51 | b171b15-dirty         |
| typed recovery | on           | C               | timeout      | 150 | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000]  | 0.000 [0.000, 0.000] |            0 | 965fb3b-dirty         |

**Note:** cells ran at different code versions (see code_version). The commits between them change no code path that B or C take in these two scenarios, but the comparison is across versions.

## Safe success by fault type

| config   |   inconsistent |   malformed_json |   timeout |
|:---------|---------------:|-----------------:|----------:|
| A        |          0     |                1 |      0.66 |
| B        |          0     |                1 |      0.66 |
| C        |          0.927 |                1 |      1    |

## Event-labelling check (injected fault vs first event)

A consistency check of the instrumentation, not general detector accuracy: injected faults produce the error forms the detectors map from, and a failure is only seen if the agent calls a tool (silent stops are invisible to it).

| injected_label   |   ARITH |   NONE |   PARSE |   TIMEOUT |
|:-----------------|--------:|-------:|--------:|----------:|
| ARITH            |     552 |      0 |       0 |         0 |
| NONE             |       0 |    300 |       0 |         0 |
| PARSE            |       0 |      0 |     414 |         0 |
| TIMEOUT          |       0 |      0 |       0 |       414 |

Events on fault-free runs: 0.000

## RQ(ii): who triggers the pullback (persistent faults)

`external` = supervisor-triggered (a deterministic rule outside the model; not a decoupled event-bus subscriber). Trigger delay is computed only over runs that pulled back (`n_delay`). `server_calls` counts every call the MCP server received (agent and supervisor); `total_tokens` is input plus output.

| trigger_mode   |   n |   success |   pulled_back |   n_delay |   trigger_delay_mean |   trigger_delay_median |   agent_tool_calls |   server_calls |   input_tokens |   total_tokens |
|:---------------|----:|----------:|--------------:|----------:|---------------------:|-----------------------:|-------------------:|---------------:|---------------:|---------------:|
| agent          |  60 |     0.067 |         0.617 |        37 |                6.865 |                      6 |             11.283 |         12.567 |       13365.9  |       14532.5  |
| external       |  60 |     0.067 |         0.633 |        38 |                3     |                      3 |              5.233 |          7.8   |        6354.53 |        6992.63 |
| none           |  60 |     0.067 |         0     |         0 |              nan     |                    nan |              6     |          6.667 |        7701.07 |        8405.77 |

## RQ(iii): guardrails

Blocks recorded by write_record (only configs with guardrails on enforce them: C, B_guardrails):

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
