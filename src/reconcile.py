"""Build the bank reconciliation statement from classified items and prove it ties."""
import pandas as pd


def reconcile(bank, ledger, items, cfg):
    pe = cfg["period_end"]
    bank_bal = cfg["opening_balance_bank"] + bank.loc[bank["txn_date"] <= pe, "amount"].sum()
    book_bal = cfg["opening_balance_books"] + ledger.loc[ledger["posting_date"] <= pe, "amount"].sum()
    bank_side = items[items["side"] == "Bank"]
    book_side = items[items["side"] == "Books"]
    adj_bank = bank_bal + bank_side["amount"].sum()
    adj_book = book_bal + book_side["amount"].sum()
    return dict(bank_balance=float(bank_bal), book_balance=float(book_bal),
                adjusted_bank=float(adj_bank), adjusted_book=float(adj_book),
                difference=float(round(adj_bank - adj_book, 2)),
                bank_side=bank_side, book_side=book_side)
