import pandas as pd

from src.generate_legacy import generate
from src.transform import run, transform_vendors


def test_vendor_standardisation():
    v = pd.DataFrame({"VEND_NO": [" v100", "V100"], "VEND_NAME": ["  acme   paving ltd ", "Acme Paving Ltd"],
                      "TAX_ID": ["123-456-789", None], "PROV": ["Ont.", "Ontario"], "PAY_TERMS": ["N30", "IMM"],
                      "STATUS": ["A", "I"]})
    good, exc = transform_vendors(v)
    assert good.SupplierNumber.tolist() == ["S-100"]
    assert good.SupplierName.iloc[0] == "Acme Paving Ltd"
    assert good.TaxRegistrationNumber.iloc[0] == "123456789"
    assert good.ProvinceCode.iloc[0] == "ON"
    assert set(exc.reason) == {"Missing tax ID", "Duplicate supplier number after standardisation"}


def test_every_injected_invoice_defect_is_caught():
    generate()
    _, inv, _, invoices, exc = run()
    reasons = set(exc.reason)
    for r in ["Invalid invoice date", "Unmapped GL account", "Supplier not found (orphan)",
              "Negative amount (needs credit-memo review)", "Duplicate invoice"]:
        assert r in reasons
    assert invoices.AccountCode.notna().all()
    assert (invoices.InvoiceAmount > 0).all()


def test_totals_reconcile():
    generate()
    _, inv, _, invoices, exc = run()
    held = inv.loc[~inv.index.isin(invoices.index), "AMOUNT"].sum()
    assert abs(inv.AMOUNT.sum() - invoices.InvoiceAmount.sum() - held) < 0.01
