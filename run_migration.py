"""End-to-end migration QA: generate legacy extract -> profile -> transform -> validate -> reconcile.

Usage:  python run_migration.py
Outputs in reports/: profile.csv, exceptions.csv, exception_summary.csv, reconciliation.csv, summary.md, chart
"""
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from src.generate_legacy import generate
from src.transform import run

ROOT = Path(__file__).resolve().parent
REPORTS = ROOT / "reports"


def profile(df: pd.DataFrame, name: str) -> pd.DataFrame:
    return pd.DataFrame({
        "table": name,
        "column": df.columns,
        "rows": len(df),
        "null_pct": (df.isna().mean() * 100).round(2).values,
        "distinct": df.nunique().values,
        "example": [str(df[c].dropna().iloc[0]) if df[c].notna().any() else "" for c in df.columns],
    })


def main():
    REPORTS.mkdir(exist_ok=True)
    generate()
    v, inv, suppliers, invoices, exc = run()

    prof = pd.concat([profile(v, "legacy_vendors"), profile(inv, "legacy_invoices")])
    prof.to_csv(REPORTS / "profile.csv", index=False)
    exc.to_csv(REPORTS / "exceptions.csv", index=False)
    summary = exc.groupby(["entity", "reason"]).size().rename("records").reset_index().sort_values("records", ascending=False)
    summary.to_csv(REPORTS / "exception_summary.csv", index=False)

    # Reconciliation in SQL
    con = duckdb.connect()
    keyed = inv.reset_index().rename(columns={"index": "row_id"})
    con.register("legacy_invoices", inv)
    con.register("legacy_invoices_keyed", keyed)
    con.register("target_invoices", invoices)
    con.register("loaded_row_ids", pd.DataFrame({"row_id": invoices.index}))
    con.register("gl_map", pd.read_csv(ROOT / "mapping" / "gl_account_mapping.csv"))
    recon = con.execute((ROOT / "sql" / "reconcile_by_account.sql").read_text()).df()
    recon.to_csv(REPORTS / "reconciliation.csv", index=False)

    total_src, total_loaded = inv.AMOUNT.sum(), invoices.InvoiceAmount.sum()
    breaks = (recon.unexplained_diff.abs() > 0.01).sum()
    md = [
        "# Migration QA summary",
        "",
        f"- Legacy vendors: **{len(v):,}** -> suppliers loaded: **{len(suppliers):,}**",
        f"- Legacy invoices: **{len(inv):,}** -> invoices loaded: **{len(invoices):,}** "
        f"({100 * len(invoices) / len(inv):.1f}%)",
        f"- Invoice value: legacy **${total_src:,.2f}**, loaded **${total_loaded:,.2f}**, "
        f"held in exceptions **${total_src - total_loaded:,.2f}**",
        f"- Exception records: **{len(exc):,}** across {exc.reason.nunique()} rule types",
        f"- Reconciliation breaks (unexplained differences by account): **{breaks}**",
        "",
        "## Exceptions by rule",
        "",
        summary.to_markdown(index=False),
        "",
        "## Reconciliation by GL account",
        "",
        recon.to_markdown(index=False),
    ]
    (REPORTS / "summary.md").write_text("\n".join(md))
    print("\n".join(md[:8]))

    fig, ax = plt.subplots(figsize=(7, 3.8))
    s = summary.sort_values("records")
    ax.barh(s.reason, s.records, color="#c0392b")
    ax.set_title("Records held back by validation rule")
    ax.set_xlabel("Records")
    fig.tight_layout()
    fig.savefig(REPORTS / "exceptions_by_rule.png", dpi=110)


if __name__ == "__main__":
    main()
