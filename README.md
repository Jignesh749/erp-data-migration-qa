# ERP Data Migration QA: Profiling, Mapping, Validation and Reconciliation

A reusable framework for the unglamorous part of an ERP implementation (e.g. a move to **Oracle Cloud Financials**): proving that legacy finance data was mapped, cleansed and loaded **completely and correctly**, and that every dollar is accounted for.

![Exceptions by rule](reports/exceptions_by_rule.png)

## Scenario

A municipality is moving its supplier master and two years of AP invoices (2024–2025) from a legacy system to a cloud ERP. Finance needs evidence that:
1. the data was profiled and its quality issues documented,
2. every field followed an agreed **mapping specification**,
3. bad records were caught and routed to an exceptions list rather than silently loaded or dropped, and
4. **control totals reconcile** by GL account: legacy total = loaded + held in exceptions, with zero unexplained difference.

> Real ERP data is confidential, so `src/generate_legacy.py` creates a seeded, reproducible synthetic extract (406 vendors, 6,014 invoices, $32.3M). It **deliberately injects** defects that are common in real migrations: missing or malformed tax IDs, messy names, non-standard province codes, duplicate vendors, invalid dates, unmapped GL accounts, orphan supplier references, negative amounts and duplicate invoices.

## Pipeline

```
legacy extract ─► profile (nulls, distinct values, examples)
              ─► transform via mapping/ specs (vendor fields, GL account crosswalk)
              ─► validate (9 rules) ─► exceptions.csv with record key + reason
              ─► load files (suppliers, invoices)
              ─► SQL reconciliation by GL account (DuckDB) ─► summary.md
```

**Mapping specs** (`mapping/`) are plain CSVs that business and technical teams can review and sign off. They include the field-level vendor rules and the legacy → target GL account crosswalk (e.g. `5100 → 520000 Contracted Services`).

## Results

| Check | Result |
|---|---|
| Suppliers | 406 legacy → **400 loaded** (6 duplicates merged after standardising vendor numbers) |
| Invoices | 6,014 legacy → **5,949 loaded (98.9%)** |
| Invoice value | $32,346,187 legacy = $32,003,695 loaded + **$342,492 held in exceptions** |
| Exception records | **90** across 8 rules (an invoice can fail more than one rule) |
| Reconciliation breaks | **0 unexplained differences** across all 10 GL accounts |

| Validation rule | Records |
|---|---|
| Invalid invoice date (e.g. 31/02/2024) | 20 |
| Unmapped GL account (legacy 9999) | 15 |
| Duplicate invoice | 14 |
| Missing supplier tax ID | 11 |
| Supplier not found (orphan reference) | 9 |
| Tax ID not 9 digits | 8 |
| Negative amount (needs credit-memo review) | 7 |
| Duplicate supplier after standardisation | 6 |

The largest single hold is **$137K on unmapped account 9999**, the first thing to resolve with Finance before cut-over. Vendor-level issues (tax IDs) are flagged for data-steward review. Invoice-level failures are held back from the load.

The full outputs are in `reports/`: `summary.md`, `reconciliation.csv`, `exceptions.csv`, `exception_summary.csv`, `profile.csv`.

## Run it

```bash
pip install -r requirements.txt
python run_migration.py   # generate -> profile -> transform -> validate -> reconcile
pytest -q                 # unit tests: standardisation, every injected defect caught, totals reconcile
```

## Skills demonstrated

Data profiling · source-to-target mapping · data cleansing rules · validation and exception management · SQL reconciliation and control totals · documentation for finance stakeholders · test-driven data QA

## Tech stack

Python · pandas · SQL (DuckDB) · Matplotlib · pytest

---
Built by **Jignesh Vaghela** · [LinkedIn](https://www.linkedin.com/in/jigneshvaghela0205)
