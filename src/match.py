"""One-to-one matching of bank lines to ledger lines.

Candidate pairs must have the same signed amount and fall inside a date window.
Each candidate gets a score; pairs are accepted greedily from the best score down,
so every bank line and every ledger line is used at most once.

Score = days apart, minus a bonus when the counterparty name in the ledger also
appears in the bank narration. Lower is better.
"""
import re
import pandas as pd

STOP = {"PVT", "LTD", "CO", "AND", "THE", "OF", "&", "LLP", "WORKS", "M/S"}


def _tokens(text):
    words = re.findall(r"[A-Z0-9]+", str(text).upper())
    return {w for w in words if len(w) > 2 and w not in STOP}


def name_similarity(party, description):
    p, d = _tokens(party), _tokens(description)
    if not p:
        return 0.0
    return len(p & d) / len(p)


def match(bank, ledger, cfg):
    window = cfg["match_window_days"]
    post_window = cfg["post_period_window_days"]
    period_end = cfg["period_end"]
    cand = bank.merge(ledger, on="amount", how="inner")
    cand["days_apart"] = (cand["txn_date"] - cand["posting_date"]).dt.days
    # A bank line may lag the ledger (cheques, deposits in transit) but should not lead it by much.
    allowed = cand["days_apart"].between(-window, window)
    lag_ok = (cand["txn_date"] > period_end) & (cand["posting_date"] <= period_end) & cand["days_apart"].between(0, post_window)
    cand = cand[allowed | lag_ok].copy()
    cand["similarity"] = [name_similarity(p, d) for p, d in zip(cand["party"], cand["description"])]
    cand["score"] = cand["days_apart"].abs() - 2 * cand["similarity"]
    cand = cand.sort_values(["score", "bank_id", "gl_id"])
    used_b, used_g, rows = set(), set(), []
    for r in cand.itertuples(index=False):
        if r.bank_id in used_b or r.gl_id in used_g:
            continue
        used_b.add(r.bank_id)
        used_g.add(r.gl_id)
        rows.append(r)
    matches = pd.DataFrame(rows, columns=cand.columns)
    return matches[["bank_id", "gl_id", "txn_date", "posting_date", "amount", "days_apart",
                    "description", "voucher", "party", "reference", "similarity"]].sort_values("posting_date")
