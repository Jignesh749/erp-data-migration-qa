-- Control-total reconciliation by legacy GL account:
-- legacy total = loaded total + total held in exceptions. Any difference is an unexplained break.
WITH src AS (
    SELECT GL_ACCT AS legacy_account, COUNT(*) AS src_rows, SUM(AMOUNT) AS src_amount
    FROM legacy_invoices GROUP BY 1
),
loaded AS (
    SELECT LegacyAccount AS legacy_account, COUNT(*) AS loaded_rows, SUM(InvoiceAmount) AS loaded_amount
    FROM target_invoices GROUP BY 1
),
held AS (
    SELECT l.GL_ACCT AS legacy_account, COUNT(*) AS held_rows, SUM(l.AMOUNT) AS held_amount
    FROM legacy_invoices_keyed l
    WHERE l.row_id NOT IN (SELECT row_id FROM loaded_row_ids)
    GROUP BY 1
)
SELECT
    s.legacy_account,
    m.target_account,
    s.src_rows,
    COALESCE(ld.loaded_rows, 0)                  AS loaded_rows,
    COALESCE(h.held_rows, 0)                     AS held_rows,
    ROUND(s.src_amount, 2)                       AS src_amount,
    ROUND(COALESCE(ld.loaded_amount, 0), 2)      AS loaded_amount,
    ROUND(COALESCE(h.held_amount, 0), 2)         AS held_amount,
    ROUND(s.src_amount - COALESCE(ld.loaded_amount, 0) - COALESCE(h.held_amount, 0), 2) AS unexplained_diff
FROM src s
LEFT JOIN loaded ld USING (legacy_account)
LEFT JOIN held h USING (legacy_account)
LEFT JOIN gl_map m ON m.legacy_account = s.legacy_account
ORDER BY s.legacy_account;
