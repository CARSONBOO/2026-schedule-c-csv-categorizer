# 2026 Schedule C CSV Categorizer (free starter)

A small, free Python script that sorts a US bank, credit card, PayPal, or Stripe **CSV export** into **2026 IRS Schedule C** categories, and flags anything it is not sure about as **Needs Review**.


**Spreadsheet version, $5 for the first 10 buyers:** [2026 Schedule C Tax Catch-Up Workbook](https://betteryourlife.gumroad.com/l/2026-schedule-c-tax-catchup/FIRST10?utm_source=github&utm_medium=readme&utm_campaign=first10). Paste your bank CSV, fix the flagged rows and see your estimated 2026 profit, totaled by Schedule C line. Excel, LibreOffice or Google Sheets. Includes the 2027 bookkeeping workbook. 30-day refund. [Try two sample rows in your browser](https://five-buck-shop.pages.dev/?utm_source=github&utm_medium=organic&utm_campaign=proof01&utm_content=guide#sheet-t). No bank file required.

**Rather not sort it yourself?** [Send your bank CSV and get your 2026 Schedule C categorized](https://betteryourlife.gumroad.com/l/bank-csv-schedule-c-done-for-you?utm_source=github&utm_medium=readme&utm_campaign=dfy): a $15 done-for-you service from the same maker. You reply to your receipt with a CSV export (never a bank login) and get back a categorized CSV, a summary by 2026 Schedule C line, and a list of rows that need your decision, within 48 hours. It is a bookkeeping organization service, not tax advice.

**Which version should I use?** The free script uses 15 starter rules. Run it on the included fictional CSV to see the exceptions. Choose the spreadsheet if you want to edit rules without Python and print a monthly summary. [Preview the free checklist](https://five-buck-shop.pages.dev/checklist-ready/).


It runs on your own computer with the Python standard library only. Nothing is uploaded, and it never asks for a bank login.

> Organizing aid only. This is not tax, legal, or accounting advice. Confirm categories with your tax preparer.

**[Browse all 12 free 2026 calculators, downloads & offline demos in one place](https://five-buck-shop.pages.dev/free-2026-tax-calculators/)**

## Direct Downloads (`v2026.1` Release)

- [Free 2026 Split-Rate IRS Mileage Log (`.xlsx`)](https://github.com/CARSONBOO/2026-schedule-c-csv-categorizer/releases/download/v2026.1/2026-split-rate-irs-mileage-log.xlsx)
- [Free 2026 Split-Rate IRS Mileage Log (`.ods` for LibreOffice)](https://github.com/CARSONBOO/2026-schedule-c-csv-categorizer/releases/download/v2026.1/2026-split-rate-irs-mileage-log.ods)
- [Release notes](https://github.com/CARSONBOO/2026-schedule-c-csv-categorizer/releases/tag/v2026.1)

## Free browser-only interactive calculators

All of these calculators run in your browser. Nothing is uploaded.

- [Free 2026 Form 1099-K Etsy/eBay Gross-to-Net Schedule C Calculator (IRS Line 27b)](https://five-buck-shop.pages.dev/2026-1099-k-etsy-ebay-tax-calculator/)
- [Free 2026 Q4 Quarterly Estimated Tax & Safe Harbor Calculator (Jan 15, 2027 deadline)](https://five-buck-shop.pages.dev/2026-q4-estimated-tax-calculator/)
- [Free 2026 Split-Rate IRS Mileage Calculator](https://five-buck-shop.pages.dev/2026-irs-mileage-calculator/)
- [Free 2026 Self-Employment Tax Calculator](https://five-buck-shop.pages.dev/2026-self-employment-tax-calculator/)
- [Free 2026 1099-NEC Contractor Tax & Set-Aside Calculator](https://five-buck-shop.pages.dev/2026-1099-nec-contractor-tax-calculator/)
- [Free 2027 Freelance Hourly Rate & Project Quote Calculator](https://five-buck-shop.pages.dev/freelance-hourly-rate-calculator/)

Offline single-file copies of these calculators: [CARSONBOO/2026-freelancer-tax-calculators](https://github.com/CARSONBOO/2026-freelancer-tax-calculators)

## What changed on the 2026 Schedule C

The 2026 Schedule C splits business interest into separate lines. If you are sorting a year of transactions, these are the spots where older spreadsheets and last year's habits tend to go wrong:

| Item | 2026 Schedule C line | What to watch |
| --- | --- | --- |
| Mortgage interest paid to banks | Line 16a | Unchanged |
| **Vehicle loan interest** (business-use portion) | **Line 16b** (new for 2026) | Only the business-use share. If the same interest is claimed on Schedule 1-A, it cannot also be claimed here. |
| **Other business interest** (business credit card, business loan) | **Line 16c** | In 2025, "other" interest was line 16b. Do not reuse last year's mapping. |
| Office expense, including postage | Line 18 | Postage and PO box costs belong with office expense. |
| Meals | Line 24b | Generally 50% deductible. Record the full amount, then apply the 50% limit. |
| Platform and payment fees (Stripe, PayPal, Etsy, Shopify, Square) | Line 10, commissions and fees | Merchant and platform fees are commissions and fees, not Part V other expenses. |
| Bank and account fees | Part V, other expenses (reported on Line 27b) | Monthly service fees and bank service charges are other expenses. They are not commissions, and they are not interest. |
| Software and subscriptions | Part V, other expenses (reported on Line 27b) | On the 2026 form, Line 27a is the energy efficient commercial buildings deduction. Part V other expenses total to Line 27b. |

Two more habits that cause trouble at tax time:

- **Marketplace payouts are net of fees.** An Etsy, Shopify, Stripe, or Square deposit in your bank is not gross sales. Use gross sales and fees from the platform statement.
- **Transfers between your own accounts are not expenses**, and credit card payments are not expenses either (categorize the card purchases instead).

## Quick start

```bash
python3 schedule_c_categorizer.py sample_bank_export.csv
```

Output:

```text
Rows processed: 16
Money in:  2,460.22
Money out: -1,237.96
Needs Review: 3

Totals by category (signed amounts):
  Owner transfer / not deductible         -500.00
  Needs Review                            -214.17
  Office expense & postage                -194.00
  Platform & payment fees                  -78.18
  Vehicle loan interest                    -71.35
  ...
```

It also writes `sample_bank_export-categorized.csv` with the category, the Schedule C line, and the rule that matched each row.

Use your own export:

```bash
python3 schedule_c_categorizer.py my_bank_export.csv --out categorized.csv
```

The script looks for common column names: a date column (`Date`, `Posting Date`), a description column (`Description`, `Memo`, `Payee`), and either one signed `Amount` column or separate `Debit`/`Credit` (or `Money Out`/`Money In`) columns. Summary lines above the header row are skipped. For exports with a gross amount, `Fee` and `Net`, the script checks that the difference matches the fee amount. It stops before writing if amounts conflict, a fee increases the payout, or another row without an embedded fee mentions a fee or commission. Reconcile credits and possible overlaps separately. Compare the rows with the source statement before retrying. Two equal fees can both be valid. Never remove one based on the amount alone.

Use a single currency and decimal points. For embedded fees, use the headers `Gross`, `Fee` and `Net`. For a bank export, use one signed amount or a debit and credit pair. Use nonnegative amounts in split columns. Check the source when a split amount is negative or both sides are nonzero. Those rows stay out of totals until corrected. The script leaves unreadable amounts and fractions of a cent blank for review. Totals exclude those rows. Use the listed headers or rename columns on a copy. Confirm ambiguous transfers and merchant names against the original records. Run `python3 -m unittest -v` to check the sample and error cases.

If your card lists charges as positive numbers, add `--flip-sign`:

```bash
python3 schedule_c_categorizer.py my_card.csv --flip-sign
```

## The 15 starter rules

Rules are checked from top to bottom, and the first keyword found in the description wins. Keywords match whole words, so `SHELL` does not match `SHELLY'S BAKERY`. Specific phrases come before general ones.

| # | Keyword | Category | 2026 line |
| --- | --- | --- | --- |
| 1 | STRIPE FEE | Platform & payment fees | Line 10 |
| 2 | PAYPAL FEE | Platform & payment fees | Line 10 |
| 3 | ETSY FEE | Platform & payment fees | Line 10 |
| 4 | REFUND | Returns & refunds | Line 2 |
| 5 | STRIPE | Income / payouts (money in only) | Line 1 |
| 6 | PAYPAL | Income / payouts (money in only) | Line 1 |
| 7 | VEHICLE LOAN INTEREST | Vehicle loan interest | Line 16b |
| 8 | CREDIT CARD INTEREST | Other business interest | Line 16c |
| 9 | USPS | Office expense & postage | Line 18 |
| 10 | POSTAGE | Office expense & postage | Line 18 |
| 11 | ADOBE | Software & subscriptions | Line 27b / Part V (confirm with preparer) |
| 12 | SHELL (oil, fuel, gas or gasoline) | Car & truck expenses | Line 9 |
| 13 | BANK FEE | Bank & account fees | Part V / Line 27b (bank service charges) |
| 14 | MONTHLY SERVICE FEE | Bank & account fees | Part V / Line 27b (bank service charges) |
| 15 | TRANSFER (clear account movements only) | Owner transfer / not deductible | Not an expense |

Add your own rules by copying `rules.csv`, editing it, and passing `--rules my_rules.csv`. The columns are `keyword,category,schedule_c_line`.

Money going **out** to PayPal or Stripe is not treated as income. It is marked Needs Review so you can decide what it was. Money coming **in** on a refund or expense rule is also marked Needs Review.

## Files

- `schedule_c_categorizer.py` — the script
- `sample_bank_export.csv` — a fictional sample export with 16 rows
- `rules.csv` — the same 15 rules, editable

## If you would rather use a spreadsheet

Made by The Five Buck Shop:

- **Free** 2-page printable 2026 Schedule C catch-up checklist (direct PDF download, no signup): https://five-buck-shop.pages.dev/2026-schedule-c-catchup-checklist.pdf
- **$5 for the first 10 buyers** 2026 Schedule C Tax Catch-Up Workbook for Excel, LibreOffice Calc, and Google Sheets. It handles up to 2,500 rows with 73 editable keyword rules, a Schedule C summary, and a monthly breakdown, with no macros: https://betteryourlife.gumroad.com/l/2026-schedule-c-tax-catchup/FIRST10?utm_source=github&utm_medium=readme&utm_campaign=first10
  - It includes the **2027 Solo Shop Bookkeeping Workbook** and comes with a **30-day refund guarantee**.
- **$15** Done-for-you: send your bank CSV, get your 2026 Schedule C categorized within 48 hours: https://betteryourlife.gumroad.com/l/bank-csv-schedule-c-done-for-you?utm_source=github&utm_medium=readme&utm_campaign=dfy
- **Free** 2026 Schedule C Line 16b & 16c Vehicle Loan Interest Calculator: https://five-buck-shop.pages.dev/2026-schedule-c-line-16b-16c/
- **Free** 2026 Standard Mileage vs. Actual Car Expense Calculator ($0.725/mi H1 & $0.76/mi H2 IRS rates + Line 16b): https://five-buck-shop.pages.dev/2026-mileage-vs-actual-expense-calculator/

## License

MIT. See [LICENSE](LICENSE).
