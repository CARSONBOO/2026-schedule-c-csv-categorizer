#!/usr/bin/env python3
"""Free starter: sort a bank or card CSV export into 2026 Schedule C categories.

Standard library only (Python 3.8+). Nothing is uploaded anywhere; the script
reads your CSV on your own computer and writes a new CSV plus a summary.

Usage:
    python3 schedule_c_categorizer.py sample_bank_export.csv
    python3 schedule_c_categorizer.py my_export.csv --out categorized.csv
    python3 schedule_c_categorizer.py my_export.csv --rules my_rules.csv

This is a 15-rule starter. It organizes records for review; it is not tax,
legal, or accounting advice.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import OrderedDict

# (keyword, category, Schedule C line hint). Checked top to bottom; first match wins,
# so specific phrases (e.g. "STRIPE FEE") must stay above general ones (e.g. "STRIPE").
DEFAULT_RULES = [
    ("STRIPE FEE", "Platform & payment fees", "Line 10 commissions and fees"),
    ("PAYPAL FEE", "Platform & payment fees", "Line 10 commissions and fees"),
    ("ETSY FEE", "Platform & payment fees", "Line 10 commissions and fees"),
    ("REFUND", "Returns & refunds", "Line 2"),
    ("STRIPE", "Income / payouts", "Line 1 gross receipts (use gross sales, not net payout)"),
    ("PAYPAL", "Income / payouts", "Line 1 gross receipts (use gross sales, not net payout)"),
    ("VEHICLE LOAN INTEREST", "Vehicle loan interest", "Line 16b (business-use portion only)"),
    ("CREDIT CARD INTEREST", "Other business interest", "Line 16c"),
    ("USPS", "Office expense & postage", "Line 18"),
    ("POSTAGE", "Office expense & postage", "Line 18"),
    ("ADOBE", "Software & subscriptions", "Line 27b / Part V (confirm with preparer)"),
    ("SHELL", "Car & truck expenses", "Line 9"),
    ("BANK FEE", "Bank & account fees", "Part V other expenses (bank service charges; not commissions)"),
    ("MONTHLY SERVICE FEE", "Bank & account fees", "Part V other expenses (bank service charges; not commissions)"),
    ("TRANSFER", "Owner transfer / not deductible", "Not a Schedule C expense"),
]

DATE_COLS = ["date", "transaction date", "posted date", "posting date", "trans date"]
DESC_COLS = ["description", "merchant", "name", "memo", "payee", "details", "transaction"]
AMOUNT_COLS = ["amount", "transaction amount"]
IN_COLS = ["money in", "credit", "deposit", "deposits", "amount in"]
OUT_COLS = ["money out", "debit", "withdrawal", "withdrawals", "amount out"]


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def find_col(headers, candidates):
    lowered = {norm(h): h for h in headers}
    for c in candidates:
        if c in lowered:
            return lowered[c]
    for c in candidates:
        for low, orig in lowered.items():
            if c in low:
                return orig
    return None


def parse_amount(text: str):
    t = (text or "").strip()
    if not t:
        return None
    neg = t.startswith("(") and t.endswith(")")
    t = t.replace("(", "").replace(")", "").replace("$", "").replace(",", "").strip()
    if t.endswith("-"):
        neg, t = True, t[:-1]
    try:
        v = float(t)
    except ValueError:
        return None
    return -abs(v) if neg else v


def load_rules(path):
    if not path:
        return DEFAULT_RULES
    rules = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            kw = (row.get("keyword") or "").strip()
            if kw:
                rules.append((kw, (row.get("category") or "").strip(), (row.get("schedule_c_line") or "").strip()))
    return rules



def read_row_amount(row, amt_col, in_col, out_col):
    """Return (amount, ok). Blank or unreadable amounts are not treated as 0.00."""
    if amt_col:
        raw = (row.get(amt_col) or "").strip()
        parsed = parse_amount(raw)
        if parsed is not None:
            return parsed, True
        if raw:
            return None, False
        # Signed amount cell is blank: use separate Money In / Money Out only if those are readable.
    if in_col or out_col:
        raw_in = (row.get(in_col) or "").strip() if in_col else ""
        raw_out = (row.get(out_col) or "").strip() if out_col else ""
        pin = parse_amount(raw_in) if raw_in else None
        pout = parse_amount(raw_out) if raw_out else None
        if (raw_in and pin is None) or (raw_out and pout is None):
            return None, False
        if pin is None and pout is None:
            return None, False
        return (pin or 0.0) - abs(pout or 0.0), True
    return None, False


INCOME_CATEGORY = "Income / payouts"


def categorize(desc: str, rules, amount: float = 0.0):
    """First matching keyword wins. An income rule only matches money coming IN;
    money going OUT to PayPal/Stripe/etc. is a payment, so it is left for review."""
    d = norm(desc)
    for kw, cat, line in rules:
        if norm(kw) and norm(kw) in d:
            if cat == INCOME_CATEGORY and amount < 0:
                return "Needs Review", "Money out to a payment platform: confirm before categorizing", kw
            return cat, line, kw
    return "Needs Review", "", ""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sort a bank/card CSV into 2026 Schedule C categories (free 15-rule starter).")
    ap.add_argument("csv_file", help="Bank, card, PayPal, Stripe, or Square CSV export")
    ap.add_argument("--out", help="Output CSV path (default: <input>-categorized.csv)")
    ap.add_argument("--rules", help="Optional rules CSV with columns keyword,category,schedule_c_line")
    args = ap.parse_args(argv)

    rules = load_rules(args.rules)
    with open(args.csv_file, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        rows = list(reader)

    date_col = find_col(headers, DATE_COLS)
    desc_col = find_col(headers, DESC_COLS)
    amt_col = find_col(headers, AMOUNT_COLS)
    in_col = find_col(headers, IN_COLS)
    out_col = find_col(headers, OUT_COLS)
    if not desc_col or not (amt_col or in_col or out_col):
        sys.exit(f"Could not find description and amount columns. Headers seen: {headers}")

    out_path = args.out or re.sub(r"\.csv$", "", args.csv_file, flags=re.I) + "-categorized.csv"
    totals = OrderedDict()
    money_in = money_out = 0.0
    review = 0

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "description", "amount", "category", "schedule_c_line", "matched_rule"])
        for r in rows:
            desc = r.get(desc_col, "")
            amt, amount_ok = read_row_amount(r, amt_col, in_col, out_col)
            if not amount_ok:
                cat, line, kw = "Needs Review", "Amount is blank or unreadable", ""
                review += 1
                w.writerow([r.get(date_col, "") if date_col else "", desc, "", cat, line, kw])
                continue
            cat, line, kw = categorize(desc, rules, amt)
            if cat == "Needs Review":
                review += 1
            totals[cat] = totals.get(cat, 0.0) + amt
            if amt >= 0:
                money_in += amt
            else:
                money_out += amt
            w.writerow([r.get(date_col, "") if date_col else "", desc, f"{amt:.2f}", cat, line, kw])

    print(f"Rows processed: {len(rows)}")
    print(f"Money in:  {money_in:,.2f}")
    print(f"Money out: {money_out:,.2f}")
    print(f"Needs Review: {review}")
    print("\nTotals by category (signed amounts):")
    for cat, total in sorted(totals.items(), key=lambda kv: kv[1]):
        print(f"  {cat:<34} {total:>12,.2f}")
    print(f"\nWrote {out_path}")
    print("Review every 'Needs Review' row and every marketplace payout (net of fees) before using totals.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
