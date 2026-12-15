#!/usr/bin/env python3
"""Build the books of Fernhill Manufacturing, a fictional company.

    python3 examples/cfo/make_data.py

Writes CSVs to examples/cfo/company_data/. Seeded, so every run gives the
same numbers. Standard library only.

Fernhill makes metal parts in three product lines. Some stories are planted
in the data for the agent to find. They are listed at the bottom of this
file, so a reader can check the agent's work against the truth.
"""
import csv
import pathlib
import random
from datetime import date, timedelta

OUT = pathlib.Path(__file__).resolve().parent / "company_data"
rng = random.Random(42)

MONTHS = [date(2025, m, 1) for m in range(1, 13)] + [date(2026, m, 1) for m in range(1, 9)]
LINES = ["Industrial", "Commercial", "Retail"]
BASE_REV = {"Industrial": 520_000, "Commercial": 410_000, "Retail": 170_000}
GROWTH = {"Industrial": 0.006, "Commercial": 0.009, "Retail": 0.004}   # per month
MATERIALS_SHARE = {"Industrial": 0.40, "Commercial": 0.37, "Retail": 0.33}
LABOR_SHARE = {"Industrial": 0.18, "Commercial": 0.17, "Retail": 0.14}
INTERCO_MONTHLY = 85_000          # Fernhill Canada, an intercompany customer, books into Industrial
HIKE: dict = {}                   # month -> extra material cost from the Bracken increase

CUSTOMERS = [
    # name, segment, terms (days), intercompany
    ("Corvid Logistics", "Commercial", 45, False),
    ("Alder & Finch Builders", "Industrial", 30, False),
    ("Marrow Street Hardware", "Retail", 30, False),
    ("Quillon Rail Services", "Industrial", 45, False),
    ("Sable Point Marine", "Industrial", 30, False),
    ("Tern Valley Co-op", "Retail", 30, False),
    ("Wexley Facilities Group", "Commercial", 30, False),
    ("Bramblecote Fixtures", "Commercial", 30, False),
    ("Fernhill Canada", "Industrial", 60, True),
]
VENDORS = [
    # name, category, share of materials or fixed monthly
    ("Bracken Steel", "materials"),
    ("Orrin Alloys", "materials"),
    ("Pellworth Freight", "freight"),
    ("Linnet Packaging", "materials"),
    ("Kestrow Property", "rent"),
    ("Halberd Software", "software"),
    ("Cindral Cloud", "software"),
    ("Morrow & Lyle LLP", "professional_fees"),
]


def mkey(d: date) -> str:
    return d.strftime("%Y-%m")


def seasonal(line: str, d: date) -> float:
    if line == "Retail" and d.month in (11, 12):
        return 1.35
    if line == "Industrial" and d.month in (7, 8):
        return 0.93
    return 1.0


def revenue(line: str, i: int, d: date) -> float:
    r = BASE_REV[line] * (1 + GROWTH[line]) ** i * seasonal(line, d)
    return r * rng.uniform(0.97, 1.03)


def materials_rate(line: str, d: date) -> float:
    rate = MATERIALS_SHARE[line]
    # Story 1: Bracken Steel raised prices about 17% from March 2026. Commercial
    # buys mostly from Bracken, so its material cost jumps; Industrial a little.
    if d >= date(2026, 3, 1):
        rate *= {"Commercial": 1.21, "Industrial": 1.04, "Retail": 1.0}[line]
    return rate


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    pl_rows, budget_rows = [], []
    for i, d in enumerate(MONTHS):
        m = mkey(d)
        for line in LINES:
            rev = revenue(line, i, d)
            if line == "Industrial":
                rev += INTERCO_MONTHLY    # Story 3: intercompany sales sit in revenue
            mat = rev * materials_rate(line, d) * rng.uniform(0.98, 1.02)
            # The part of material cost that is only there because of the Bracken hike.
            HIKE[m] = HIKE.get(m, 0) + mat * (1 - MATERIALS_SHARE[line] / materials_rate(line, d))
            lab = rev * LABOR_SHARE[line] * rng.uniform(0.98, 1.02)
            frt = rev * 0.035 * rng.uniform(0.9, 1.1)
            for acct, amt in [("Revenue", rev), ("COGS - Materials", mat), ("COGS - Labor", lab),
                              ("Freight-In", frt)]:
                pl_rows.append([m, acct, line, round(amt, 2)])
        payroll = 210_000 * (1.004 ** i)
        opex = {
            "Salaries & Benefits": payroll,
            "Rent": 38_000.0,
            "Software": 14_500.0 + (21_800.0 if d >= date(2026, 6, 1) else 0.0),   # Story 4
            "Marketing": 24_000 * rng.uniform(0.85, 1.15),
            "Travel": (61_000.0 if d == date(2026, 5, 1) else 9_000 * rng.uniform(0.8, 1.2)),  # Story 5
            "Professional Fees": 16_000 * rng.uniform(0.7, 1.3),
            "Utilities": 11_000 * rng.uniform(0.9, 1.1),
            "Interest Expense": 0.0 if d < date(2026, 4, 1) else 9_400.0,             # Story 6
        }
        for acct, amt in opex.items():
            pl_rows.append([m, acct, "Corporate", round(amt, 2)])

        if d.year == 2026:
            for line in LINES:
                brev = BASE_REV[line] * (1 + GROWTH[line]) ** i * seasonal(line, d) * 1.02
                budget_rows += [[m, "Revenue", line, round(brev, 2)],
                                [m, "COGS - Materials", line, round(brev * MATERIALS_SHARE[line], 2)],
                                [m, "COGS - Labor", line, round(brev * LABOR_SHARE[line], 2)],
                                [m, "Freight-In", line, round(brev * 0.035, 2)]]
            for acct, amt in [("Salaries & Benefits", 210_000 * 1.004 ** i), ("Rent", 38_000),
                              ("Software", 15_000), ("Marketing", 24_000), ("Travel", 10_000),
                              ("Professional Fees", 16_000), ("Utilities", 11_000),
                              ("Interest Expense", 0)]:
                budget_rows.append([m, acct, "Corporate", round(amt, 2)])

    write("income_statement_monthly.csv", ["month", "account", "product_line", "amount"], pl_rows)
    write("budget_2026.csv", ["month", "account", "product_line", "amount"], budget_rows)
    write("customers.csv", ["customer", "segment", "payment_terms_days", "intercompany"],
          [[c, s, t, "yes" if ic else "no"] for c, s, t, ic in CUSTOMERS])
    build_invoices(pl_rows)
    build_bills(pl_rows)
    build_cash(pl_rows)
    build_headcount()


def build_invoices(pl_rows):
    """AR. Each month's revenue split across customers into invoices."""
    rev = {}
    for m, acct, line, amt in pl_rows:
        if acct == "Revenue":
            rev[(m, line)] = amt
    weights = {"Industrial": [("Alder & Finch Builders", .34), ("Quillon Rail Services", .38),
                              ("Sable Point Marine", .28)],
               "Commercial": [("Corvid Logistics", .62), ("Wexley Facilities Group", .22),
                              ("Bramblecote Fixtures", .16)],
               "Retail": [("Marrow Street Hardware", .58), ("Tern Valley Co-op", .42)]}
    terms = {c: t for c, _, t, _ in CUSTOMERS}
    cutoff = date(2026, 8, 31)
    rows, n = [], 10000
    for d in MONTHS:
        m = mkey(d)
        for line in LINES:
            total = rev[(m, line)]
            if line == "Industrial":
                total -= INTERCO_MONTHLY
                parts = [("Fernhill Canada", INTERCO_MONTHLY)]
            else:
                parts = []
            parts += [(c, total * w) for c, w in weights[line]]
            for cust, amt in parts:
                for k in range(2):         # two invoices per customer per month
                    n += 1
                    issue = d + timedelta(days=4 + k * 14 + rng.randint(0, 3))
                    due = issue + timedelta(days=terms[cust])
                    late = rng.randint(-3, 6)
                    if cust == "Corvid Logistics" and issue >= date(2026, 1, 1):
                        # Story 2: Corvid pays later every month this year
                        late = 6 + (issue.month - 1) * 7 + rng.randint(0, 5)
                    paid = due + timedelta(days=late)
                    rows.append([f"INV-{n}", cust, issue.isoformat(), due.isoformat(),
                                 round(amt / 2, 2), paid.isoformat() if paid <= cutoff else ""])
    write("invoices.csv", ["invoice_id", "customer", "issue_date", "due_date", "amount", "paid_date"], rows)


def build_bills(pl_rows):
    """AP. Material and freight cost turned into vendor bills, plus fixed vendors."""
    mat, frt = {}, {}
    for m, acct, line, amt in pl_rows:
        if acct == "COGS - Materials":
            mat[m] = mat.get(m, 0) + amt
        if acct == "Freight-In":
            frt[m] = frt.get(m, 0) + amt
    rows, n = [], 50000
    cutoff = date(2026, 8, 31)
    for d in MONTHS:
        m = mkey(d)
        # Story 1 lives in AP too: the whole increase is on Bracken Steel's bills.
        base = mat[m] - HIKE.get(m, 0)
        split = [("Bracken Steel", .52), ("Orrin Alloys", .33), ("Linnet Packaging", .15)]
        bills = [(v, base * w + (HIKE.get(m, 0) if v == "Bracken Steel" else 0), "materials") for v, w in split]
        bills.append(("Pellworth Freight", frt[m], "freight"))
        bills.append(("Kestrow Property", 38_000, "rent"))
        bills.append(("Halberd Software", 14_500, "software"))
        if d >= date(2026, 6, 1):
            bills.append(("Cindral Cloud", 21_800, "software"))   # Story 4: overlaps Halberd
        bills.append(("Morrow & Lyle LLP", 16_000 * rng.uniform(.7, 1.3), "professional_fees"))
        for vendor, amt, cat in bills:
            n += 1
            bd = d + timedelta(days=rng.randint(2, 20))
            due = bd + timedelta(days=30)
            paid = due + timedelta(days=rng.randint(-5, 2))
            rows.append([f"BILL-{n}", vendor, cat, bd.isoformat(), due.isoformat(), round(amt, 2),
                         paid.isoformat() if paid <= cutoff else ""])
    write("bills.csv", ["bill_id", "vendor", "category", "bill_date", "due_date", "amount", "paid_date"], rows)


def build_cash(pl_rows):
    """Month-end bank balance, built from real flows: customer receipts in,
    vendor bills and the rest of opex out. Story 6: a $1.65M press line is
    bought in April 2026, paid with $1.2M drawn on the credit line."""
    def month_of(s):
        return s[:7] if s else None
    receipts, payments = {}, {}
    for row in csv.reader(open(OUT / "invoices.csv")):
        if row[0] != "invoice_id" and row[5]:
            receipts[month_of(row[5])] = receipts.get(month_of(row[5]), 0) + float(row[4])
    for row in csv.reader(open(OUT / "bills.csv")):
        if row[0] != "bill_id" and row[6]:
            payments[month_of(row[6])] = payments.get(month_of(row[6]), 0) + float(row[5])
    other_opex = {}
    billed = {"Rent", "Software", "Professional Fees"}        # these are paid through bills
    for m, acct, line, amt in pl_rows:
        if line == "Corporate" and acct not in billed:
            other_opex[m] = other_opex.get(m, 0) + amt
        if acct == "COGS - Labor":
            other_opex[m] = other_opex.get(m, 0) + amt      # production payroll
    # Opening balances: December 2024 invoices and bills settle in early 2025.
    receipts["2025-01"] = receipts.get("2025-01", 0) + 1_050_000
    receipts["2025-02"] = receipts.get("2025-02", 0) + 330_000
    payments["2025-01"] = payments.get("2025-01", 0) + 610_000
    rows, bal, drawn = [], 1_350_000.0, 0.0
    for d in MONTHS:
        m = mkey(d)
        capex = 1_650_000.0 if d == date(2026, 4, 1) else 0.0
        if d == date(2026, 4, 1):
            drawn = 1_200_000.0
        bal += receipts.get(m, 0) - payments.get(m, 0) - other_opex.get(m, 0) - capex
        bal += 1_200_000.0 if d == date(2026, 4, 1) else 0.0
        rows.append([m, round(bal, 2), round(capex, 2), round(drawn, 2), 2_000_000])
    write("cash_and_debt.csv", ["month", "cash_balance", "capex", "credit_line_drawn", "credit_line_limit"],
          rows)


def build_headcount():
    rows = []
    for i, d in enumerate(MONTHS):
        for dept, fte in [("Production", 58 + i // 6), ("Sales", 9 + (1 if i > 14 else 0)),
                          ("Engineering", 7), ("G&A", 8)]:
            rows.append([mkey(d), dept, fte])
    write("headcount.csv", ["month", "department", "fte"], rows)


def write(name, header, rows):
    with open(OUT / name, "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"wrote {name}: {len(rows)} rows")


# The planted stories, for checking the agent's work:
#   1. Bracken Steel raised prices from March 2026. Commercial gross margin falls hard.
#   2. Corvid Logistics, the largest customer, pays later every month in 2026.
#   3. Fernhill Canada is intercompany. Its $85k a month inflates Industrial revenue.
#   4. Cindral Cloud from June 2026 duplicates Halberd Software. Software runs ~$22k over budget.
#   5. A one-time $61k travel spike in May 2026.
#   6. A $1.65M press line bought in April 2026, with $1.2M drawn on a $2M credit line.
#      Interest starts that month. Slow Corvid payments hold cash back.

if __name__ == "__main__":
    build()
