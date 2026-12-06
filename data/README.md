# Data

`invoices.json` holds 50 synthetic invoices with ground-truth records, generated deterministically:

```bash
uv run python -m selfheal.invoices --n 50 --seed 7 --out data/invoices.json
```

- Fields: invoice_id, vendor_name, invoice_date (ISO), currency, line_items, subtotal, tax, total.
- `_date_format` controls how the date is rendered in the document (four formats), so the agent must normalise it.
- Exactly 10 invoices (every 5th) exceed the $5,000 review-hold threshold.
- No real or personal data. Faults are not stored here; they are generated per run from
  `(scenario, task, seed)` by `src/selfheal/faults.py`.
