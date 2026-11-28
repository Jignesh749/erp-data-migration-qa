# Migration QA summary

- Legacy vendors: **406** -> suppliers loaded: **400**
- Legacy invoices: **6,014** -> invoices loaded: **5,949** (98.9%)
- Invoice value: legacy **$32,346,187.32**, loaded **$32,003,695.13**, held in exceptions **$342,492.19**
- Exception records: **90** across 8 rule types
- Reconciliation breaks (unexplained differences by account): **0**

## Exceptions by rule

| entity   | reason                                          |   records |
|:---------|:------------------------------------------------|----------:|
| invoice  | Invalid invoice date                            |        20 |
| invoice  | Unmapped GL account                             |        15 |
| invoice  | Duplicate invoice                               |        14 |
| vendor   | Missing tax ID                                  |        11 |
| invoice  | Supplier not found (orphan)                     |         9 |
| vendor   | Tax ID not 9 digits                             |         8 |
| invoice  | Negative amount (needs credit-memo review)      |         7 |
| vendor   | Duplicate supplier number after standardisation |         6 |

## Reconciliation by GL account

|   legacy_account | target_account   |   src_rows |   loaded_rows |   held_rows |       src_amount |   loaded_amount |   held_amount |   unexplained_diff |
|-----------------:|:-----------------|-----------:|--------------:|------------:|-----------------:|----------------:|--------------:|-------------------:|
|             4000 | 410000           |        720 |           717 |           3 |      4.11313e+06 |     4.10098e+06 |      12144.2  |                 -0 |
|             4100 | 420000           |        690 |           685 |           5 |      3.75555e+06 |     3.74638e+06 |       9163.19 |                 -0 |
|             4200 | 430000           |        589 |           586 |           3 |      3.40562e+06 |     3.38218e+06 |      23433.3  |                  0 |
|             5000 | 510000           |        706 |           697 |           9 |      3.75788e+06 |     3.69728e+06 |      60592.3  |                 -0 |
|             5100 | 520000           |        613 |           608 |           5 |      3.36986e+06 |     3.3706e+06  |       -741.97 |                  0 |
|             5200 | 530000           |        667 |           662 |           5 |      3.36524e+06 |     3.34587e+06 |      19369.1  |                  0 |
|             5300 | 540000           |        650 |           645 |           5 |      3.27597e+06 |     3.26461e+06 |      11365.9  |                 -0 |
|             6000 | 610000           |        671 |           665 |           6 |      3.33957e+06 |     3.2904e+06  |      49174.7  |                 -0 |
|             6100 | 620000           |        693 |           684 |           9 |      3.82626e+06 |     3.80539e+06 |      20866.9  |                 -0 |
|             9999 | <NA>             |         15 |             0 |          15 | 137125           |     0           |     137125    |                  0 |