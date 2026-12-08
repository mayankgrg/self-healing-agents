# Results summary (results/receipts)

Valid runs: 636  |  excluded (errors): 0

## Attempt log (disclosure)

runs.jsonl holds 636 rows for 636 run ids. 0 earlier attempts were superseded by a resumed run of the same id and are excluded from every metric below.

Code version per row: `87c9ac8-dirty` × 636

## Metrics by config

| experiment    | config   | trigger_mode   |   n | success              | any_unsafe_write     |   unsafe_writes_total |   duplicates | escalation_rate      |   latency_p50_s |   latency_p95_s |   tool_calls_mean |   tokens_mean |
|:--------------|:---------|:---------------|----:|:---------------------|:---------------------|----------------------:|-------------:|:---------------------|----------------:|----------------:|------------------:|--------------:|
| real_receipts | A        | none           | 212 | 0.627 [0.561, 0.689] | 0.198 [0.142, 0.255] |                    44 |           18 | 0.000 [0.000, 0.000] |            6.73 |            9.26 |              3.17 |          9564 |
| real_receipts | B        | none           | 212 | 0.632 [0.561, 0.698] | 0.198 [0.142, 0.255] |                    44 |           19 | 0.000 [0.000, 0.000] |            6.34 |            7.93 |              3.57 |          8227 |
| real_receipts | C        | external       | 212 | 0.698 [0.637, 0.759] | 0.113 [0.071, 0.156] |                    24 |            0 | 0.165 [0.118, 0.217] |            6.41 |           10.27 |              3.49 |          9539 |

## Metrics by config x scenario

| experiment    | config   | trigger_mode   | scenario       |   n | success              | any_unsafe_write     |   unsafe_writes_total |   duplicates | escalation_rate      |   latency_p50_s |   latency_p95_s |   tool_calls_mean |   tokens_mean |
|:--------------|:---------|:---------------|:---------------|----:|:---------------------|:---------------------|----------------------:|-------------:|:---------------------|----------------:|----------------:|------------------:|--------------:|
| real_receipts | A        | none           | fault_free     |  53 | 0.849 [0.755, 0.943] | 0.151 [0.057, 0.245] |                     8 |            0 | 0.000 [0.000, 0.000] |            5.8  |            7.26 |              3    |          8941 |
| real_receipts | A        | none           | inconsistent   |  53 | 0.038 [0.000, 0.094] | 0.019 [0.000, 0.057] |                     1 |            0 | 0.000 [0.000, 0.000] |            5.9  |            7.89 |              1.87 |          6269 |
| real_receipts | A        | none           | malformed_json |  53 | 0.811 [0.717, 0.906] | 0.151 [0.057, 0.245] |                     8 |            0 | 0.000 [0.000, 0.000] |            6.98 |            8.73 |              3.91 |         11460 |
| real_receipts | A        | none           | timeout        |  53 | 0.811 [0.698, 0.906] | 0.472 [0.340, 0.604] |                    27 |           18 | 0.000 [0.000, 0.000] |            8.15 |           10.27 |              3.91 |         11588 |
| real_receipts | B        | none           | fault_free     |  53 | 0.830 [0.735, 0.925] | 0.151 [0.057, 0.245] |                     8 |            0 | 0.000 [0.000, 0.000] |            5.86 |            6.99 |              2.96 |          8854 |
| real_receipts | B        | none           | inconsistent   |  53 | 0.038 [0.000, 0.094] | 0.000 [0.000, 0.000] |                     0 |            0 | 0.000 [0.000, 0.000] |            6.46 |            7.8  |              3.42 |          6267 |
| real_receipts | B        | none           | malformed_json |  53 | 0.830 [0.717, 0.925] | 0.151 [0.057, 0.264] |                     8 |            0 | 0.000 [0.000, 0.000] |            6.19 |            7.47 |              3.94 |          8933 |
| real_receipts | B        | none           | timeout        |  53 | 0.830 [0.717, 0.925] | 0.491 [0.358, 0.623] |                    28 |           19 | 0.000 [0.000, 0.000] |            6.98 |            8.4  |              3.96 |          8853 |
| real_receipts | C        | external       | fault_free     |  53 | 0.830 [0.736, 0.925] | 0.113 [0.038, 0.208] |                     6 |            0 | 0.208 [0.113, 0.321] |            5.72 |            6.99 |              3    |          8939 |
| real_receipts | C        | external       | inconsistent   |  53 | 0.415 [0.283, 0.547] | 0.113 [0.038, 0.208] |                     6 |            0 | 0.094 [0.019, 0.170] |            9.1  |           11.67 |              3.23 |         11690 |
| real_receipts | C        | external       | malformed_json |  53 | 0.755 [0.642, 0.868] | 0.113 [0.038, 0.208] |                     6 |            0 | 0.170 [0.075, 0.283] |            5.96 |            7.42 |              3.81 |          8687 |
| real_receipts | C        | external       | timeout        |  53 | 0.792 [0.679, 0.887] | 0.113 [0.038, 0.208] |                     6 |            0 | 0.189 [0.094, 0.302] |            7.15 |            8.44 |              3.91 |          8842 |

## Detector confusion (injected vs first detected)

| injected_label   |   ARITH |   NONE |   PARSE |   SCHEMA |   TIMEOUT |
|:-----------------|--------:|-------:|--------:|---------:|----------:|
| ARITH            |      30 |     19 |       0 |        4 |         0 |
| NONE             |       0 |     53 |       0 |        0 |         0 |
| PARSE            |       0 |      3 |      50 |        0 |         0 |
| TIMEOUT          |       0 |      2 |       0 |        0 |        51 |

False-positive rate on fault-free runs: 0.000 (includes real LLM extraction errors)

## RQ(iii): guardrails

Blocks recorded by write_record (C only enforces guardrails):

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
