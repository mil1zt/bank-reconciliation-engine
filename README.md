# Automated Bank Reconciliation Engine (Python)

A reconciliation a junior accountant does by hand every month, automated end to end: it reads a bank statement and the cash ledger, matches the two, explains every difference, writes the bank reconciliation statement and proposes the journal entries.

Run on a quarter of data for a fictional trading company, it matches 153 of 154 ledger lines automatically, finds all six reconciling items, and ties to zero.

![Generated bank reconciliation statement](images/brs.png)

## What it finds

| Item | How the engine knows | Entry needed? |
|---|---|---|
| Deposit in transit (₹4,05,330) | In the books on 31 Dec; matched to a bank credit on 2 Jan | No, timing |
| Cheque not yet presented (₹32,400) | In the books on 30 Dec; cleared on 4 Jan | No, timing |
| Supplier paid twice in the books (₹5,74,424) | Two ledger lines, same party, amount and date; the bank shows one | Yes |
| Customer receipt not recorded (₹3,54,165) | Bank credit with no ledger line; equals an open invoice to the rupee | Yes |
| Bank charges (₹1,180) | Bank-only debit; narration matches "CHARGES" | Yes |
| Loan EMI (₹1,25,667) | Bank-only debit; split into principal and interest from the loan terms | Yes |

## How it works

1. **Load** (`load.py`): both sources use one sign convention, money in = positive, so the same transaction has the same signed amount on both sides.
2. **Match** (`match.py`): candidate pairs must share the signed amount and fall within ±3 days, or up to 10 days after period end for items clearing late. Each pair is scored on days apart, less a bonus when the ledger party's name appears in the bank narration. Pairs are accepted best-first, so matching is strictly one-to-one.
3. **Classify** (`classify.py`): pairs that straddle the period end are timing items. Ledger lines left over are checked for a matched twin (duplicate entry). Bank lines left over are classified by rule: charges, EMI, or a receipt matching an open invoice. Anything else is flagged "investigate", never forced.
4. **Reconcile** (`reconcile.py`): bank-side items adjust the bank balance, book-side items adjust the book balance, and the two must agree.
5. **Report** (`report.py`): an Excel pack in CFI style (summary and check, reconciliation statement, proposed entries, every match with its evidence) plus CSV extracts.

## Run it

```bash
pip install -r requirements.txt
PYTHONPATH=src python -m bankrec          # writes output/bank_reconciliation.xlsx
# Windows PowerShell: $env:PYTHONPATH="src"; python -m bankrec
python -m pytest -q tests                  # 11 tests: ties to zero, finds every item, one-to-one, entries balance
```

Settings (period end, opening balances, matching windows, loan terms, keywords) live in `config.json`, so the engine runs on another account without code changes.

## Files

```
config.json                 settings
data/                       bank statement, cash ledger, open receivables (CSV)
src/bankrec/                load, match, classify, reconcile, report, style
tests/test_recon.py         pytest suite
output/                     bank_reconciliation.xlsx, matches.csv, reconciling_items.csv
```

*The company, parties and figures are fictional (simulated data). The ledger comes from my [quarter-end close project](https://github.com/mil1zt/accounting-portfolio/tree/main/P1-Quarter-End-Close), where the same reconciliation was done by hand. The engine's result agrees with it to the rupee.*

## Related projects

- [Finance Data Mart in SQL](https://github.com/mil1zt/finance-data-mart-sql)
- [Payments Settlement Reconciliation (Python + SQL)](https://github.com/mil1zt/payments-settlement-reconciliation)
- [MIS Dashboard in Power BI](https://github.com/mil1zt/power-bi-mis-dashboard)
- [Accounting portfolio: close, GST/TDS and audit working papers in Excel](https://github.com/mil1zt/accounting-portfolio)
