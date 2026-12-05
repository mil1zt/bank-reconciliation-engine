import os
import sys
import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from bankrec.__main__ import run  # noqa: E402


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    d = lambda f: os.path.join(ROOT, f)
    return run(d("config.json"), d("data/bank_statement.csv"), d("data/gl_cash.csv"), d("data/open_receivables.csv"), str(out))


def test_reconciles_to_zero(result):
    rec = result[5]
    assert rec["difference"] == 0


def test_balances_match_source(result):
    rec = result[5]
    assert rec["bank_balance"] == 7_749_837
    assert rec["book_balance"] == 7_321_025


def test_matching_is_one_to_one(result):
    m = result[3]
    assert m["bank_id"].is_unique and m["gl_id"].is_unique


@pytest.mark.parametrize("category,amount", [
    ("Deposit in transit", 405_330),
    ("Payment issued, not yet presented", -32_400),
    ("Duplicate entry in books", 574_424),
    ("Customer receipt not recorded", 354_165),
    ("Bank charges not recorded", -1_180),
    ("Loan EMI not recorded", -125_667),
])
def test_finds_each_reconciling_item(result, category, amount):
    items = result[4]
    hit = items[(items["category"] == category) & (items["amount"] == amount)]
    assert len(hit) == 1


def test_nothing_left_unexplained(result):
    items = result[4]
    assert not items["category"].str.contains("investigate").any()


def test_journal_entries_balance(result):
    items = result[4]
    for je in items["je"]:
        assert sum(d for _, d, _ in je) == sum(c for _, _, c in je)
