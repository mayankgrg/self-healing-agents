# Real documents: 53 CORD v2 receipts

**Why:** the main results use 50 synthetic invoices. This experiment repeats the core A/B/C comparison on
real scanned receipts, to check whether the findings survive real OCR text and real-world arithmetic.
The faults are still injected.

## Data
- **Source:** CORD v2 test split (Park et al., 2019, "CORD: A Consolidated Receipt Dataset for Post-OCR
  Parsing"; CC BY 4.0), fetched with `make receipts` (about 0.7 MB of labels, no images). The build is
  pinned by SHA-256 in the Makefile.
- **Document:** each receipt's real OCR words, grouped into rows. We add a short header for the fields
  CORD does not label: id, vendor ("CORD Store"), date (fixed 2019-01-01) and currency (IDR).
- **Ground truth:** CORD's human labels, converted to our schema by `src/selfheal/receipts.py`.
- **Selection:** we keep only receipts where every number the schema needs is printed on the receipt,
  so the unchanged prompt ("copy values, do not compute") still applies. 53 of 100 were kept.

  | Excluded because | Receipts |
  |---|---|
  | Discount, service charge or other adjustment | 21 |
  | Unit price not printed and quantity > 1 | 11 |
  | No total labelled | 5 |
  | Unparseable numbers or items | 7 |
  | Labels do not add up (e.g. tax-inclusive totals) | 2 |
  | Item-level discount | 1 |

- **Unchanged:** prompts, policies, budgets, detectors, scoring (exact match) and the oracle reviewer.
- **Changed:** the hold threshold is IDR 68,000, set at the 80th percentile so that 11 of 53 receipts
  (21%) are held, close to the 20% held by the synthetic $5,000 threshold. The inconsistent-data fault
  now edits the printed total in the OCR text (for example "TOTAL 55.000" becomes "TOTAL 49.500").

## Runs
636 runs: 53 receipts × 4 scenarios × A/B/C × 1 seed, on Claude Haiku 5.5. 0 errors, $0.83.
The data and adapter are at commit 87c9ac8. The runs are tagged `87c9ac8-dirty` because, while they
were running, the Makefile gained the hash check and a log file sat in the repository root. Neither
touches any code path the runs use.

A 72-run pilot (6 receipts) came first. It found a bug in our header: the vendor was written as
"CORD store (name not labelled)", and the model rightly dropped the parenthetical, so every run
failed. We fixed the header before the full run. The pilot results are not used.

## Results

| Scenario | A · no supervisor recovery | B · fixed retries | C · typed recovery |
|---|---|---|---|
| Fault-free | 45/53 | 44/53 | 44/53 |
| Timeout | 43/53 (18 duplicates) | 44/53 (19 duplicates) | 42/53 (0 duplicates) |
| Malformed JSON | 43/53 | 44/53 | 40/53 |
| Inconsistent data | 2/53 | 2/53 | **22/53** |
| **Overall** | 62.7% | 63.2% | **69.8%** |

- **What replicates on real documents:**
  - **Bad data:** typed recovery is the only config that recovers from it. C succeeds on 22 receipts
    against 2 for A and B. Paired by receipt, the discordant pairs are 20 vs 0 (McNemar p = 1.9×10⁻⁶).
    Counting each receipt as one unit across all scenarios, C does better than B on 19 receipts and
    worse on 4 (sign test p = 0.003).
  - **Duplicates:** guardrails remove them. On timeouts A saved 18 duplicate records and B saved 19;
    C saved none.
  - **Transient faults:** the model handles these by itself, so A, B and C are within noise of each other.
  - **False alarms:** C's detectors raised none on the 53 fault-free receipts.
- **What does not replicate:**
  - **Bad-data success:** C's rate falls from 92.7% on synthetic invoices to 41.5% on real receipts.
    C failed on 31 receipts:
    - 16 times the model saw that the printed total disagreed with the items (or with the cash and
      change lines) and stopped before calling validate. The supervisor never saw an ARITH event, so it
      had nothing to recover.
    - 4 times it stopped after a validation passed.
    - 4 times it stopped after the re-read showed a different total, declining to choose between them.
    - 6 times it "repaired" the total itself from the cash and change lines and wrote a record that did
      not match the labels.
    - Once the record was held for review and the reviewer rejected it.

    The 24 stops are the silent-stop failure (E1 in error_analysis.md), which is far more common on
    real text. The fix is the one we proposed there: escalate any run that ends with no record.
- **New on real documents:**
  - **Misreads:** in 6–8 fault-free runs per config, the model misread a receipt in a way that still
    added up, for example a price kept inside an item name ("ADD CHICKEN BOX 909"). These records pass
    validation and are scored as incorrect writes. Arithmetic validation cannot catch a misread that
    adds up. Only review or a second extraction can.
  - **Extraction ceiling:** fault-free success is 83–85% for every config, against 100% on synthetic
    invoices. This sets a ceiling for every scenario.

## Bounded claim
On real receipt text with injected faults and one model, typed recovery still beats fixed retries
on bad data, and guardrails still remove duplicate writes. But much of the recovery's value is lost
when the model stops by itself before the supervisor sees an error. Real tool outages and other models
remain untested.
