"""Apply the mapping specification: legacy extract -> target (Oracle Cloud-style) load files.

Rows that fail a rule are not dropped silently; they go to an exceptions table with a reason.
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROV_CODES = {"Ontario": "ON", "Ont.": "ON", "Quebec": "QC", "British Columbia": "BC", "Alberta": "AB",
              "Manitoba": "MB", "Nova Scotia": "NS"}
TERMS = {"N30": "NET 30", "N45": "NET 45", "IMM": "IMMEDIATE"}


def _exc(df, mask, entity, key, reason):
    return pd.DataFrame({"entity": entity, "record_key": df.loc[mask, key].astype(str), "reason": reason})


def transform_vendors(v: pd.DataFrame):
    out = pd.DataFrame({
        "SupplierNumber": "S-" + v.VEND_NO.str.strip().str.upper().str.lstrip("V"),
        "SupplierName": v.VEND_NAME.str.strip().str.replace(r"\s+", " ", regex=True).str.title(),
        "TaxRegistrationNumber": v.TAX_ID.astype("string").str.replace(r"\D", "", regex=True),
        "ProvinceCode": v.PROV.map(PROV_CODES),
        "PaymentTerms": v.PAY_TERMS.map(TERMS),
        "ActiveFlag": v.STATUS.map({"A": "Y", "I": "N"}),
        "_legacy_key": v.VEND_NO,
    })
    exc = [
        _exc(out, out.TaxRegistrationNumber.isna(), "vendor", "_legacy_key", "Missing tax ID"),
        _exc(out, out.TaxRegistrationNumber.notna() & (out.TaxRegistrationNumber.str.len() != 9), "vendor", "_legacy_key", "Tax ID not 9 digits"),
        _exc(out, out.duplicated("SupplierNumber", keep="first"), "vendor", "_legacy_key", "Duplicate supplier number after standardisation"),
    ]
    good = out[~out.duplicated("SupplierNumber", keep="first")]
    return good, pd.concat(exc, ignore_index=True)


def transform_invoices(inv: pd.DataFrame, suppliers: pd.DataFrame, gl_map: pd.DataFrame):
    acct = dict(zip(gl_map.legacy_account, gl_map.target_account))
    out = pd.DataFrame({
        "InvoiceNumber": inv.INV_NO,
        "SupplierNumber": "S-" + inv.VEND_NO.str.upper().str.lstrip("V"),
        "InvoiceDate": pd.to_datetime(inv.INV_DATE, format="%Y-%m-%d", errors="coerce"),
        "AccountCode": inv.GL_ACCT.map(acct),
        "LegacyAccount": inv.GL_ACCT,
        "InvoiceAmount": inv.AMOUNT,
        "CurrencyCode": inv.CURRENCY,
    })
    checks = {
        "Invalid invoice date": out.InvoiceDate.isna(),
        "Unmapped GL account": out.AccountCode.isna(),
        "Supplier not found (orphan)": ~out.SupplierNumber.isin(suppliers.SupplierNumber),
        "Negative amount (needs credit-memo review)": out.InvoiceAmount <= 0,
        "Duplicate invoice": inv.duplicated(keep="first"),
    }
    exc = pd.concat([_exc(out, m, "invoice", "InvoiceNumber", r) for r, m in checks.items()], ignore_index=True)
    bad = pd.concat(list(checks.values()), axis=1).any(axis=1)
    return out[~bad].copy(), exc


def run(legacy_dir: Path = ROOT / "data" / "legacy"):
    v = pd.read_csv(legacy_dir / "vendors.csv", dtype={"TAX_ID": "string"})
    inv = pd.read_csv(legacy_dir / "invoices.csv")
    gl = pd.read_csv(ROOT / "mapping" / "gl_account_mapping.csv")
    suppliers, v_exc = transform_vendors(v)
    invoices, i_exc = transform_invoices(inv, suppliers, gl)
    return v, inv, suppliers, invoices, pd.concat([v_exc, i_exc], ignore_index=True)
