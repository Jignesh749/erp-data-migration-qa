"""Generate a realistic legacy finance extract with known, documented data-quality issues.

Real ERP data can't be published, so this script creates synthetic vendor and invoice
extracts (seeded, reproducible) and injects the kinds of defects found in real migrations.
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data" / "legacy"
PROVINCES = ["Ontario", "Quebec", "British Columbia", "Alberta", "Manitoba", "Nova Scotia"]
ACCOUNTS = [4000, 4100, 4200, 5000, 5100, 5200, 5300, 6000, 6100]
WORDS = ["Northern", "Maple", "Lakeshore", "Summit", "Pioneer", "Granite", "Cedar", "Harbour", "Metro", "Prairie"]
KINDS = ["Construction", "Paving", "Engineering", "Supplies", "Consulting", "Electric", "Water Services", "Fleet"]


def generate(seed: int = 7, n_vendors: int = 400, n_invoices: int = 6000):
    rng = np.random.default_rng(seed)
    vendors = pd.DataFrame({
        "VEND_NO": [f"v{1000 + i}" for i in range(n_vendors)],
        "VEND_NAME": [f"{rng.choice(WORDS)} {rng.choice(KINDS)} Ltd" for _ in range(n_vendors)],
        "TAX_ID": [f"{rng.integers(100_000_000, 999_999_999)}" for _ in range(n_vendors)],
        "PROV": rng.choice(PROVINCES, n_vendors, p=[0.6, 0.1, 0.1, 0.1, 0.05, 0.05]),
        "PAY_TERMS": rng.choice(["N30", "N45", "IMM"], n_vendors, p=[0.7, 0.2, 0.1]),
        "STATUS": rng.choice(["A", "I"], n_vendors, p=[0.85, 0.15]),
    })
    # --- injected vendor defects ---
    vendors.loc[rng.choice(n_vendors, 12, replace=False), "TAX_ID"] = None                  # missing tax IDs
    vendors.loc[rng.choice(n_vendors, 8, replace=False), "TAX_ID"] = "12-345"               # malformed
    vendors.loc[rng.choice(n_vendors, 10, replace=False), "VEND_NAME"] = "  " + vendors.VEND_NAME.iloc[0].lower() + "   "  # messy text
    vendors.loc[rng.choice(n_vendors, 5, replace=False), "PROV"] = "Ont."                  # non-standard value
    dupes = vendors.sample(6, random_state=seed).assign(VEND_NO=lambda d: d.VEND_NO.str.upper())  # duplicate vendors
    vendors = pd.concat([vendors, dupes], ignore_index=True)

    dates = pd.to_datetime("2024-01-01") + pd.to_timedelta(rng.integers(0, 730, n_invoices), unit="D")
    inv = pd.DataFrame({
        "INV_NO": [f"INV{200000 + i}" for i in range(n_invoices)],
        "VEND_NO": rng.choice(vendors.VEND_NO[:n_vendors], n_invoices),
        "INV_DATE": dates.strftime("%Y-%m-%d"),
        "GL_ACCT": rng.choice(ACCOUNTS, n_invoices),
        "AMOUNT": np.round(rng.lognormal(8, 1.1, n_invoices), 2),
        "CURRENCY": "CAD",
    })
    # --- injected invoice defects ---
    inv.loc[rng.choice(n_invoices, 15, replace=False), "GL_ACCT"] = 9999                    # unmapped account
    inv.loc[rng.choice(n_invoices, 20, replace=False), "INV_DATE"] = "31/02/2024"            # invalid date
    inv.loc[rng.choice(n_invoices, 9, replace=False), "VEND_NO"] = "v9999"                   # orphan vendor
    inv.loc[rng.choice(n_invoices, 7, replace=False), "AMOUNT"] *= -1                        # negative amounts
    inv = pd.concat([inv, inv.sample(14, random_state=1)], ignore_index=True)               # duplicate invoices

    OUT.mkdir(parents=True, exist_ok=True)
    vendors.to_csv(OUT / "vendors.csv", index=False)
    inv.to_csv(OUT / "invoices.csv", index=False)
    return vendors, inv


if __name__ == "__main__":
    v, i = generate()
    print(f"Wrote {len(v)} vendors and {len(i)} invoices to {OUT}")
