"""Turn unmatched lines into reconciling items, and decide which ones need a journal entry.

Bank-side items (no entry in the books):   deposits in transit, payments not yet presented.
Book-side items (need a journal entry):     bank-only charges and EMIs, receipts not recorded,
                                            duplicate ledger entries.
Anything the rules cannot explain is flagged for a human to investigate.
"""
import pandas as pd


def _has_keyword(text, words):
    t = str(text).upper()
    return any(w in t for w in words)


def classify(bank, ledger, matches, open_ar, cfg):
    pe = cfg["period_end"]
    items = []

    # 1. Matched pairs that straddle the period end are timing differences.
    straddle = matches[(matches["posting_date"] <= pe) & (matches["txn_date"] > pe)]
    for r in straddle.itertuples():
        kind = "Deposit in transit" if r.amount > 0 else "Payment issued, not yet presented"
        items.append(dict(side="Bank", category=kind, amount=r.amount, entry_needed=False,
                          ref=f"{r.voucher} / {r.bank_id}", date=r.posting_date,
                          detail=f"{r.party} {r.reference}: in books {r.posting_date:%d-%b}, cleared by bank {r.txn_date:%d-%b-%Y}"))

    # 2. Ledger lines in the period with no bank line.
    matched_g = set(matches["gl_id"])
    gl_un = ledger[(~ledger["gl_id"].isin(matched_g)) & (ledger["posting_date"] <= pe)]
    for r in gl_un.itertuples():
        twin = ledger[(ledger["gl_id"].isin(matched_g)) & (ledger["amount"] == r.amount) &
                      (ledger["posting_date"] == r.posting_date) & (ledger["party"] == r.party)]
        if len(twin):
            items.append(dict(side="Books", category="Duplicate entry in books", amount=-r.amount, entry_needed=True,
                              ref=r.voucher, date=r.posting_date,
                              detail=f"{r.voucher} repeats {twin.iloc[0]['voucher']} ({r.party} {r.reference}); bank shows one transaction"))
        else:
            items.append(dict(side="Books", category="Unexplained ledger entry - investigate", amount=-r.amount, entry_needed=True,
                              ref=r.voucher, date=r.posting_date, detail=f"{r.party} {r.reference} {r.narration}"))

    # 3. Bank lines in the period with no ledger line.
    matched_b = set(matches["bank_id"])
    bk_un = bank[(~bank["bank_id"].isin(matched_b)) & (bank["txn_date"] <= pe)]
    loan = cfg.get("loan")
    for r in bk_un.itertuples():
        if r.amount < 0 and _has_keyword(r.description, cfg["bank_keywords"]["bank_charges"]):
            items.append(dict(side="Books", category="Bank charges not recorded", amount=r.amount, entry_needed=True,
                              ref=r.bank_id, date=r.txn_date, detail=r.description,
                              je=[("Bank Charges", -r.amount, 0), ("Bank - Current Account", 0, -r.amount)]))
        elif r.amount < 0 and _has_keyword(r.description, cfg["bank_keywords"]["loan_emi"]) and loan:
            interest = round(loan["outstanding_before_emi"] * loan["annual_rate"] / 12)
            principal = -r.amount - interest
            items.append(dict(side="Books", category="Loan EMI not recorded", amount=r.amount, entry_needed=True,
                              ref=r.bank_id, date=r.txn_date,
                              detail=f"{r.description}: principal {principal:,.0f} + interest {interest:,.0f} ({loan['annual_rate']:.0%} p.a. on {loan['outstanding_before_emi']:,.0f})",
                              je=[(loan["name"], principal, 0), ("Interest on Term Loan", interest, 0), ("Bank - Current Account", 0, -r.amount)]))
        elif r.amount > 0:
            hit = open_ar[open_ar["amount_outstanding"] == r.amount]
            if len(hit) == 1:
                inv = hit.iloc[0]
                items.append(dict(side="Books", category="Customer receipt not recorded", amount=r.amount, entry_needed=True,
                                  ref=r.bank_id, date=r.txn_date,
                                  detail=f"{r.description} matches open invoice {inv.invoice_no} ({inv.customer}) to the rupee",
                                  je=[("Bank - Current Account", r.amount, 0), (f"Trade Receivables - {inv.customer}", 0, r.amount)]))
            else:
                items.append(dict(side="Books", category="Unidentified receipt - investigate", amount=r.amount, entry_needed=True,
                                  ref=r.bank_id, date=r.txn_date, detail=r.description))
        else:
            items.append(dict(side="Books", category="Unidentified payment - investigate", amount=r.amount, entry_needed=True,
                              ref=r.bank_id, date=r.txn_date, detail=r.description))

    for it in items:
        if it["category"] == "Duplicate entry in books":
            it["je"] = [("Bank - Current Account", it["amount"], 0), ("Trade Payables (reverse duplicate)", 0, it["amount"])]
        it.setdefault("je", [])
    return pd.DataFrame(items)
