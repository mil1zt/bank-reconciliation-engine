"""Load the bank statement, the cash ledger and open receivables into tidy DataFrames.

Sign convention everywhere: money IN to the bank account is positive, money OUT is negative,
so a bank line and the ledger line for the same transaction carry the same signed amount.
"""
import json
import pandas as pd


def load_config(path):
    with open(path) as f:
        cfg = json.load(f)
    cfg["period_end"] = pd.Timestamp(cfg["period_end"])
    return cfg


def load_bank(path):
    df = pd.read_csv(path, dtype={"cheque_no": str}, keep_default_na=False)
    df["txn_date"] = pd.to_datetime(df["txn_date"])
    for c in ("withdrawal", "deposit"):
        df[c] = pd.to_numeric(df[c].replace("", 0)).fillna(0)
    df["amount"] = df["deposit"] - df["withdrawal"]
    df["bank_id"] = [f"B{i+1:04d}" for i in range(len(df))]
    return df[["bank_id", "txn_date", "description", "cheque_no", "amount"]]


def load_ledger(path):
    df = pd.read_csv(path, keep_default_na=False)
    df["posting_date"] = pd.to_datetime(df["posting_date"])
    for c in ("debit", "credit"):
        df[c] = pd.to_numeric(df[c].replace("", 0)).fillna(0)
    df["amount"] = df["debit"] - df["credit"]          # debit to bank = receipt (+)
    df["gl_id"] = [f"G{i+1:04d}" for i in range(len(df))]
    return df[["gl_id", "posting_date", "voucher", "voucher_type", "party", "reference", "narration", "amount"]]


def load_open_receivables(path):
    df = pd.read_csv(path)
    df["invoice_date"] = pd.to_datetime(df["invoice_date"])
    return df
