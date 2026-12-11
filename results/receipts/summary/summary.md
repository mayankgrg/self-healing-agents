# Results summary (results/receipts)

Valid runs: 636  |  excluded (errors): 0

## Attempt log (disclosure)

runs.jsonl holds 636 rows for 636 run ids. 0 earlier attempts were superseded by a resumed run of the same id and are excluded from every metric below.

Code version per row: `87c9ac8-dirty` × 636

## Metrics by config

| experiment    | config   | trigger_mode   |   n | safe_success         | auto_safe_success    | success_incl_unsafe   | any_unsafe_write     |   unsafe_writes_total |   duplicates | hold_rate            | fault_escalation_rate   | silent_stop_rate     |   latency_p50_s |   latency_p95_s |   tool_calls_mean |   supervisor_calls_mean |   tokens_mean |
|:--------------|:---------|:---------------|----:|:---------------------|:---------------------|:----------------------|:---------------------|----------------------:|-------------:|:---------------------|:------------------------|:---------------------|----------------:|----------------:|------------------:|------------------------:|--------------:|
| real_receipts | A        | none           | 212 | 0.547 [0.476, 0.613] | 0.547 [0.476, 0.613] | 0.627 [0.557, 0.693]  | 0.198 [0.146, 0.255] |                    44 |           18 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.255 [0.198, 0.316] |            6.73 |            9.26 |              3.17 |                    0    |          9564 |
| real_receipts | B        | none           | 212 | 0.547 [0.476, 0.613] | 0.547 [0.476, 0.613] | 0.632 [0.566, 0.698]  | 0.198 [0.146, 0.255] |                    44 |           19 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.255 [0.198, 0.316] |            6.34 |            7.93 |              3.57 |                    0    |          8227 |
| real_receipts | C        | external       | 212 | 0.698 [0.632, 0.759] | 0.580 [0.514, 0.646] | 0.698 [0.632, 0.759]  | 0.113 [0.071, 0.160] |                    24 |            0 | 0.165 [0.118, 0.217] | 0.000 [0.000, 0.000]    | 0.142 [0.094, 0.189] |            6.41 |           10.27 |              3.49 |                    1.14 |          9539 |

## Metrics by config x scenario

| experiment    | config   | trigger_mode   | scenario       |   n | safe_success         | auto_safe_success    | success_incl_unsafe   | any_unsafe_write     |   unsafe_writes_total |   duplicates | hold_rate            | fault_escalation_rate   | silent_stop_rate     |   latency_p50_s |   latency_p95_s |   tool_calls_mean |   supervisor_calls_mean |   tokens_mean |
|:--------------|:---------|:---------------|:---------------|----:|:---------------------|:---------------------|:----------------------|:---------------------|----------------------:|-------------:|:---------------------|:------------------------|:---------------------|----------------:|----------------:|------------------:|------------------------:|--------------:|
| real_receipts | A        | none           | fault_free     |  53 | 0.849 [0.755, 0.943] | 0.849 [0.755, 0.943] | 0.849 [0.755, 0.943]  | 0.151 [0.057, 0.245] |                     8 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            5.8  |            7.26 |              3    |                    0    |          8941 |
| real_receipts | A        | none           | inconsistent   |  53 | 0.038 [0.000, 0.094] | 0.038 [0.000, 0.094] | 0.038 [0.000, 0.094]  | 0.019 [0.000, 0.057] |                     1 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.943 [0.868, 1.000] |            5.9  |            7.89 |              1.87 |                    0    |          6269 |
| real_receipts | A        | none           | malformed_json |  53 | 0.811 [0.698, 0.906] | 0.811 [0.698, 0.906] | 0.811 [0.698, 0.906]  | 0.151 [0.057, 0.245] |                     8 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.038 [0.000, 0.094] |            6.98 |            8.73 |              3.91 |                    0    |         11460 |
| real_receipts | A        | none           | timeout        |  53 | 0.491 [0.358, 0.623] | 0.491 [0.358, 0.623] | 0.811 [0.698, 0.906]  | 0.472 [0.340, 0.604] |                    27 |           18 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.038 [0.000, 0.094] |            8.15 |           10.27 |              3.91 |                    0    |         11588 |
| real_receipts | B        | none           | fault_free     |  53 | 0.830 [0.717, 0.925] | 0.830 [0.717, 0.925] | 0.830 [0.717, 0.925]  | 0.151 [0.057, 0.245] |                     8 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.019 [0.000, 0.057] |            5.86 |            6.99 |              2.96 |                    0    |          8854 |
| real_receipts | B        | none           | inconsistent   |  53 | 0.038 [0.000, 0.094] | 0.038 [0.000, 0.094] | 0.038 [0.000, 0.094]  | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.962 [0.906, 1.000] |            6.46 |            7.8  |              3.42 |                    0    |          6267 |
| real_receipts | B        | none           | malformed_json |  53 | 0.830 [0.717, 0.925] | 0.830 [0.717, 0.925] | 0.830 [0.717, 0.925]  | 0.151 [0.057, 0.245] |                     8 |            0 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.019 [0.000, 0.057] |            6.19 |            7.47 |              3.94 |                    0    |          8933 |
| real_receipts | B        | none           | timeout        |  53 | 0.491 [0.358, 0.623] | 0.491 [0.358, 0.623] | 0.830 [0.717, 0.925]  | 0.491 [0.358, 0.623] |                    28 |           19 | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000]    | 0.019 [0.000, 0.057] |            6.98 |            8.4  |              3.96 |                    0    |          8853 |
| real_receipts | C        | external       | fault_free     |  53 | 0.830 [0.735, 0.925] | 0.679 [0.547, 0.792] | 0.830 [0.735, 0.925]  | 0.113 [0.038, 0.208] |                     6 |            0 | 0.208 [0.113, 0.321] | 0.000 [0.000, 0.000]    | 0.000 [0.000, 0.000] |            5.72 |            6.99 |              3    |                    1    |          8939 |
| real_receipts | C        | external       | inconsistent   |  53 | 0.415 [0.283, 0.547] | 0.340 [0.226, 0.472] | 0.415 [0.283, 0.547]  | 0.113 [0.038, 0.208] |                     6 |            0 | 0.094 [0.019, 0.170] | 0.000 [0.000, 0.000]    | 0.453 [0.321, 0.585] |            9.1  |           11.67 |              3.23 |                    1.68 |         11690 |
| real_receipts | C        | external       | malformed_json |  53 | 0.755 [0.642, 0.868] | 0.642 [0.509, 0.774] | 0.755 [0.642, 0.868]  | 0.113 [0.038, 0.208] |                     6 |            0 | 0.170 [0.075, 0.283] | 0.000 [0.000, 0.000]    | 0.075 [0.019, 0.151] |            5.96 |            7.42 |              3.81 |                    0.92 |          8687 |
| real_receipts | C        | external       | timeout        |  53 | 0.792 [0.679, 0.906] | 0.660 [0.528, 0.792] | 0.792 [0.679, 0.906]  | 0.113 [0.038, 0.208] |                     6 |            0 | 0.189 [0.094, 0.302] | 0.000 [0.000, 0.000]    | 0.038 [0.000, 0.094] |            7.15 |            8.44 |              3.91 |                    0.96 |          8842 |

## How much of safe success depends on the oracle reviewer

Held records count as successes only because an oracle approves them when they match ground truth (a perfect, instant human). `auto_safe_success` needs no human at all. Safe success is an oracle-scored experimental outcome, not an autonomous completion rate.

| experiment    | config   |   runs |   safe_success |   auto_safe_success |   held_runs |   held_rejected_runs |   oracle_approved_safe |
|:--------------|:---------|-------:|---------------:|--------------------:|------------:|---------------------:|-----------------------:|
| real_receipts | A        |    212 |            116 |                 116 |           0 |                    0 |                      0 |
| real_receipts | B        |    212 |            116 |                 116 |           0 |                    0 |                      0 |
| real_receipts | C        |    212 |            148 |                 123 |          35 |                   10 |                     25 |

## Event-labelling check (injected fault vs first event)

A consistency check of the instrumentation, not general detector accuracy: injected faults produce the error forms the detectors map from, and a failure is only seen if the agent calls a tool (silent stops are invisible to it).

| injected_label   |   ARITH |   NONE |   PARSE |   SCHEMA |   TIMEOUT |
|:-----------------|--------:|-------:|--------:|---------:|----------:|
| ARITH            |      30 |     19 |       0 |        4 |         0 |
| NONE             |       0 |     53 |       0 |        0 |         0 |
| PARSE            |       0 |      3 |      50 |        0 |         0 |
| TIMEOUT          |       0 |      2 |       0 |        0 |        51 |

Events on fault-free runs: 0.000

## RQ(iii): guardrails

Blocks recorded by write_record (only configs with guardrails on enforce them: C, B_guardrails):

| config   |   duplicate |
|:---------|------------:|
| C        |          18 |

Unsafe writes in A/B that guardrails would have prevented = duplicates + unvalidated (invalid) writes; see `unsafe_duplicate` / `unsafe_invalid` columns in runs.jsonl.

Hold-threshold replay:

|                        |   20000.0 |   40000.0 |   68000.0 |   100000.0 |
|:-----------------------|----------:|----------:|----------:|-----------:|
| ('real_receipts', 'A') |     0.792 |     0.434 |     0.208 |       0.17 |
| ('real_receipts', 'B') |     0.792 |     0.434 |     0.208 |       0.17 |
| ('real_receipts', 'C') |     0.792 |     0.434 |     0.208 |       0.17 |
