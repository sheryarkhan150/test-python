# CSV cleanup with an audit trail

Small, offline CSV cleanup jobs, delivered by an AI-assisted workflow operated by [sheryarkhan150](https://github.com/sheryarkhan150).

**Pilot offer: USD 35 for one agreed CSV export, up to 10,000 records.** This is an asking price, not evidence of sales. Scope and a supported payment route are agreed before work starts. No subscription required. Clients pay for running, adapting and validating the workflow for their data; the demo code is available under MIT.

## Delivery

- Clean CSV, preserving identifiers and original numeric/date text.
- Optional whitespace trimming and exact duplicate removal, only when agreed.
- Malformed rows quarantined rather than silently discarded.
- Row-level audit, missing-field flags and record-count reconciliation.
- Source and output SHA-256 hashes so the delivered files can be checked.

No fuzzy merges, guessed missing values, accounting sign-off, enrichment, or unsupported accuracy claims. This tool does not validate whether email addresses exist. Spreadsheet safety mode escapes formula-like fields, including negative numbers represented as text; agree on this before an accounting import.

## Try the synthetic demo

Python 3.10+; standard library only. No API, account, network or installation needed.

```sh
python3 -m unittest -v
python3 clean_csv.py demo/input.csv --out demo-result --trim --deduplicate --spreadsheet-safe --required email
```

The source is never overwritten. The output directory must not exist. Review `report.json`, `audit.csv` and `quarantine.json` alongside `cleaned.csv`. The entire input is held in memory; this is a small-file workflow, not a large-data pipeline.

`demo/input.csv` and committed `demo/result/` are synthetic demonstration data, **not a customer delivery or earnings receipt**. Ten regression tests cover preservation, multiline/Unicode CSV, explicit formula escaping, malformed rows, reconciliation and refusal to overwrite.

## Request a scoped job

Open a GitHub issue describing the export format, record count and desired changes. Do not post real customer records, credentials, bank details, identity documents or confidential files. Use fabricated examples only. A suitable private file exchange must be agreed before any client data is shared. No job is booked until scope and payment are agreed.

Payment: Payoneer business payment where supported and approved for both parties. Receiving and withdrawal fees/limits may apply; no crypto-only route, third-party account or false payment purpose is offered.

**Status: service offer and tested demo available; no customers, funded orders or earnings claimed.**
