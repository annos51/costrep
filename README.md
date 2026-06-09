# costrep

Small CLI that reads a JSONL usage log and a JSON price table, then prints
per-day and per-model token totals with the dollar cost of each bucket.
Prices are given per million tokens, so the numbers line up with provider
invoices.

```
python -m src.costrep usage.jsonl --prices prices.json
```

Add `--json` for machine readable output, or `--model` to narrow the report.
Run the tests with `python -m unittest discover -s tests`.
