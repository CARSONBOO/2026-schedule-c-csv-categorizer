#!/usr/bin/env python3
"""Free starter: sort a bank or card CSV export into 2026 Schedule C categories.

Standard library only (Python 3.8+). Nothing is uploaded anywhere; the script
reads your CSV on your own computer and writes a new CSV plus a summary.

Usage:
    python3 schedule_c_categorizer.py sample_bank_export.csv
    python3 schedule_c_categorizer.py my_export.csv --out categorized.csv
    python3 schedule_c_categorizer.py my_export.csv --rules my_rules.csv
    python3 schedule_c_categorizer.py my_card.csv --flip-sign   # card lists charges as positive

This is a 15-rule starter. It organizes records for review; it is not tax,
legal, or accounting advice.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import OrderedDict
from decimal import Decimal
from pathlib import Path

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

DATE_COLS = ["date", "transaction date", "posted date", "posting date", "trans date", "created"]
DESC_COLS = ["description", "merchant", "name", "memo", "payee", "details", "transaction"]
AMOUNT_COLS = ["amount", "transaction amount"]
HEADER_SCAN_ROWS = 25  # some banks put a balance summary above the real header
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


def exact_col(headers, name):
    return next((h for h in headers if norm(h) == name), None)


def amount_columns(headers, *, validate=False):
    """Never guess a money column from a substring such as Credit Card."""
    def matches(names):
        return [h for h in headers if norm(h) in names]

    signed = matches(AMOUNT_COLS)
    if exact_col(headers, "fee") and exact_col(headers, "net"):
        signed.extend(matches(["gross"]))
    incoming = matches(IN_COLS + ["credit amount", "deposit amount"])
    outgoing = matches(OUT_COLS + ["debit amount", "withdrawal amount"])
    groups = signed, incoming, outgoing
    if validate and (any(len(group) > 1 for group in groups)
                     or (signed and (incoming or outgoing))):
        sys.exit("Review amount columns. Use one signed amount or separate in/out columns.")
    return tuple(group[0] if group else None for group in groups)


def read_table(path):
    """Read the CSV, skipping any summary lines a bank puts above the header row."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        lines = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    if not lines:
        return [], []
    start = 0
    for i, cells in enumerate(lines[:HEADER_SCAN_ROWS]):
        if find_col(cells, DESC_COLS) and any(amount_columns(cells)):
            start = i
            break
    headers = lines[start]
    if len({norm(h) for h in headers}) != len(headers):
        sys.exit("Review duplicate column names. Give each column a unique label.")
    if any(field.strip() for r in lines[start + 1:] for field in r[len(headers):]):
        sys.exit("Review extra fields. Quote amounts that contain commas.")
    rows = [dict(zip(headers, r + [""] * (len(headers) - len(r)))) for r in lines[start + 1:]]
    return headers, rows


def parse_amount(text: str):
    t = (text or "").strip()
    if not t:
        return None
    # Only accept unambiguous dollar amounts. Never silently round fractions of a cent.
    negative = t.startswith("(") and t.endswith(")")
    if negative:
        t = t[1:-1].strip()
    elif t.endswith("-"):
        negative, t = True, t[:-1].strip()
    if negative and ("+" in t or "-" in t):
        return None
    if not re.fullmatch(r"(?:[+-]?\$?|\$[+-]?)\s*(?:(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{0,2})?|\.\d{1,2})", t):
        return None
    value = Decimal(t.replace("$", "").replace(",", "").replace(" ", ""))
    if abs(value) >= Decimal("1000000000000000"):
        return None
    return -abs(value) if negative else value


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
        return parsed, parsed is not None
    if in_col or out_col:
        raw_in = (row.get(in_col) or "").strip() if in_col else ""
        raw_out = (row.get(out_col) or "").strip() if out_col else ""
        pin = parse_amount(raw_in) if raw_in else None
        pout = parse_amount(raw_out) if raw_out else None
        if (raw_in and pin is None) or (raw_out and pout is None):
            return None, False
        if pin is None and pout is None:
            return None, False
        if (pin and pout) or (pin or 0) < 0 or (pout or 0) < 0:
            return None, False
        return (pin or Decimal(0)) - (pout or Decimal(0)), True
    return None, False


INCOME_CATEGORY = "Income / payouts"
REFUND_CATEGORY = "Returns & refunds"
TRANSFER_CATEGORY = "Owner transfer / not deductible"


def keyword_in(keyword: str, text: str) -> bool:
    """Whole-word match (plural allowed), so SHELL does not match SHELLY'S BAKERY."""
    k = norm(keyword)
    return bool(k) and re.search(r"(?<![a-z0-9])" + re.escape(k) + r"s?(?![a-z0-9])", text) is not None


def categorize(desc: str, rules, amount: float = 0.0):
    """First matching keyword wins. Rows whose direction does not fit the rule are left
    for review: money OUT on an income rule, or money IN on a refund or expense rule."""
    d = norm(desc)
    for kw, cat, line in rules:
        if keyword_in(kw, d):
            if cat == INCOME_CATEGORY and amount < 0:
                return "Needs Review", "Money out to a payment platform: confirm before categorizing", kw
            if cat == REFUND_CATEGORY and amount > 0:
                return "Needs Review", "Refund received: usually reduces the original expense, not Line 2", kw
            if cat not in (INCOME_CATEGORY, REFUND_CATEGORY, TRANSFER_CATEGORY) and amount > 0:
                return "Needs Review", "Money in on an expense rule: a refund, or charges listed as positive (try --flip-sign)", kw
            if cat == TRANSFER_CATEGORY and not re.search(
                    r"\b(?:between (?:my |own )?accounts|(?:to|from) (?:my |own )?(?:savings|checking))\b", d):
                return "Needs Review", "Confirm both sides of this transfer", kw
            if norm(kw) == "shell" and not re.search(r"\bshell (?:oil|fuel|gas|gasoline)\b", d):
                return "Needs Review", "Merchant name alone is ambiguous", kw
            return cat, line, kw
    return "Needs Review", "", ""


def check_fees(rows, desc_col, type_col, amt_col, fee_col, net_col, flip):
    """Require the difference to agree with the fee, regardless of fee sign convention."""
    fees = [Decimal(0)] * len(rows)
    if not net_col:
        return fees
    separate = False
    for i, row in enumerate(rows):
        label = norm(" ".join([row.get(desc_col, ""), row.get(type_col, "")]).replace("_", " "))
        fee_label = re.search(r"\b(?:fees?|commissions?)\b", label)
        raw_fee, raw_net = row.get(fee_col, "").strip(), row.get(net_col, "").strip()
        if not raw_fee and not raw_net:
            if fee_label:
                separate = True
            continue
        gross = parse_amount(row.get(amt_col, ""))
        net, fee = parse_amount(raw_net), parse_amount(raw_fee)
        if gross is None or net is None or (raw_fee and fee is None) or abs(net - gross) != abs(fee or 0):
            sys.exit(f"Review payment row {i+1}. Gross, fee and net do not reconcile.")
        fees[i] = net - gross
        if fee_label and not fees[i]:
            separate = True
        if (-fees[i] if flip else fees[i]) > 0:
            sys.exit(f"Review payment row {i+1}. A fee credit or reversed signs require reconciliation.")
    if separate and any(fees):
        sys.exit("Review possible overlapping fees. Reconcile separate fee rows against embedded fees before rerunning.")
    return fees


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sort a bank/card CSV into 2026 Schedule C categories (free 15-rule starter).")
    ap.add_argument("csv_file", help="Bank, card, PayPal, or Stripe CSV export")
    ap.add_argument("--out", help="Output CSV path (default: <input>-categorized.csv)")
    ap.add_argument("--rules", help="Optional rules CSV with columns keyword,category,schedule_c_line")
    ap.add_argument("--flip-sign", action="store_true", help="Reverse amounts, for card exports that list charges as positive")
    args = ap.parse_args(argv)

    rules = load_rules(args.rules)
    headers, rows = read_table(args.csv_file)

    date_col = find_col(headers, DATE_COLS)
    desc_col = find_col(headers, DESC_COLS)
    amt_col, in_col, out_col = amount_columns(headers, validate=True)
    # PayPal and Stripe list the fee beside each payment; it becomes its own Line 10 row.
    type_col = exact_col(headers, "type")
    net_col = exact_col(headers, "net") if exact_col(headers, "fee") else None
    if any(norm(h) in {"fee amount", "net amount", "gross amount"} for h in headers):
        sys.exit("Review payment headers. Use Gross, Fee and Net for a payment export.")
    if bool(exact_col(headers, "fee")) != bool(exact_col(headers, "net")):
        sys.exit("Review incomplete payment columns. Supply Fee and Net together.")
    if net_col and not amt_col:
        sys.exit("Review payment columns. Include a gross amount with Fee and Net.")
    if not desc_col or not (amt_col or in_col or out_col):
        sys.exit(f"Review headers. Could not find description and amount columns. Headers seen: {headers}")

    out_path = args.out or re.sub(r"\.csv$", "", args.csv_file, flags=re.I) + "-categorized.csv"
    out = Path(out_path)
    for file in (args.csv_file, args.rules):
        if file and out.exists() and out.samefile(file):
            sys.exit("Review output path. It must differ from the input and rules files.")
    if net_col and exact_col(headers, "gross") and amt_col != exact_col(headers, "gross"):
        sys.exit("Review amount columns. Keep one gross amount alongside fee and net.")
    fees = check_fees(rows, desc_col, type_col, amt_col, exact_col(headers, "fee"), net_col, args.flip_sign)
    totals = OrderedDict()
    money_in = money_out = Decimal(0)
    review = 0

    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "description", "amount", "category", "schedule_c_line", "matched_rule"])
        for r, fee in zip(rows, fees):
            desc = r.get(desc_col, "")
            if net_col and type_col:
                desc = " - ".join(p for p in (desc.strip(), r.get(type_col, "").strip()) if p)
            amt, amount_ok = read_row_amount(r, amt_col, in_col, out_col)
            if amount_ok and args.flip_sign:
                amt, fee = -amt, -fee
            if not amount_ok:
                cat, line, kw = "Needs Review", "Check missing, invalid or conflicting amounts", ""
                review += 1
                w.writerow([r.get(date_col, "") if date_col else "", desc, "", cat, line, kw])
                continue
            cat, line, kw = categorize(desc, rules, amt)
            if cat == "Needs Review":
                review += 1
            totals[cat] = totals.get(cat, Decimal(0)) + amt
            if amt >= 0:
                money_in += amt
            else:
                money_out += amt
            w.writerow([r.get(date_col, "") if date_col else "", desc, f"{amt:.2f}", cat, line, kw])

            if fee:
                cat = "Platform & payment fees"
                totals[cat] = totals.get(cat, Decimal(0)) + fee
                if fee > 0:
                    money_in += fee
                else:
                    money_out += fee
                w.writerow([r.get(date_col, "") if date_col else "", f"Fee: {desc}", f"{fee:.2f}", cat,
                            "Line 10 commissions and fees", "fee column"])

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
