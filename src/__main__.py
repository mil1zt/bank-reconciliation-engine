"""Command line: python -m bankrec --config config.json --bank ... --ledger ... --open-ar ... --out output"""
import argparse
import os
from .load import load_config, load_bank, load_ledger, load_open_receivables
from .match import match
from .classify import classify
from .reconcile import reconcile
from .report import write_excel, write_csvs


def run(config, bank_path, ledger_path, ar_path, out):
    cfg = load_config(config)
    bank, ledger, ar = load_bank(bank_path), load_ledger(ledger_path), load_open_receivables(ar_path)
    matches = match(bank, ledger, cfg)
    items = classify(bank, ledger, matches, ar, cfg)
    rec = reconcile(bank, ledger, items, cfg)
    os.makedirs(out, exist_ok=True)
    write_csvs(out, matches, items)
    write_excel(os.path.join(out, "bank_reconciliation.xlsx"), cfg, bank, ledger, matches, items, rec)
    return cfg, bank, ledger, matches, items, rec


def main():
    p = argparse.ArgumentParser(description="Automated bank reconciliation")
    p.add_argument("--config", default="config.json")
    p.add_argument("--bank", default="data/bank_statement.csv")
    p.add_argument("--ledger", default="data/gl_cash.csv")
    p.add_argument("--open-ar", default="data/open_receivables.csv")
    p.add_argument("--out", default="output")
    a = p.parse_args()
    cfg, bank, ledger, matches, items, rec = run(a.config, a.bank, a.ledger, a.open_ar, a.out)
    print(f"Bank lines {len(bank)} | ledger lines {len(ledger)} | matched {len(matches)}")
    print(f"Balance per bank  {rec['bank_balance']:>14,.0f}   adjusted {rec['adjusted_bank']:>14,.0f}")
    print(f"Balance per books {rec['book_balance']:>14,.0f}   adjusted {rec['adjusted_book']:>14,.0f}")
    for it in items.itertuples():
        print(f"  [{it.side:5}] {it.category:<36} {it.amount:>12,.0f}")
    print(f"Difference: {rec['difference']:,.0f}  ->  {'RECONCILED' if rec['difference'] == 0 else 'NOT RECONCILED'}")
    print(f"Pack written to {a.out}/")


if __name__ == "__main__":
    main()
