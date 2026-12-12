#!/usr/bin/env python3
"""Runs the validation cases and writes validation.csv + validation_evidence/.
All test inputs here are SYNTHETIC and created by this script."""
import csv
import shutil
from pathlib import Path

import pandas as pd
from clean_transactions import clean, EXPECTED

HERE = Path(__file__).parent
EV = HERE / "validation_evidence"
if EV.exists():
    shutil.rmtree(EV)
(EV / "inputs").mkdir(parents=True)
H = ",".join(EXPECTED)


def make_input(name, rows):
    p = EV / "inputs" / name
    p.write_text("\n".join([H] + rows) + "\n" if rows is not None else "")
    return p


results = []


def record(cid, case, inp, expected, observed, evidence, ok):
    results.append(dict(test_id=cid, test_case=case, expected=expected,
                        observed=observed, pass_fail="PASS" if ok else "FAIL",
                        evidence=f"Input: {inp}. Evidence: {evidence}"))


# T06 - normal case (synthetic, planted issues with known answers)
normal = make_input("synthetic_normal.csv", [
    "ORD-0001,2026-01-10,North,Office,4,250,202.37,0",
    "ORD-0002,2026-01-11,South, Office ,2,100,80,0",
    "ORD-0003,2026-01-12,East,Tech,1,500,400,1",
    "ORD-0001,2026-01-10,North,Office,4,250,202.37,0",   # exact duplicate
    "ORD-0004,2026-02-30,West,Office,3,50,40,0",         # invalid date
    "ORD-0005,2026-01-15,North,Tech,2,,150,0",           # missing price
    "ORD-0006,2026-01-16,North,Home,5,20,12,0",          # same ID ...
    "ORD-0006,2026-01-17,South,Home,1,20,12,0",          # ... different content
    "ORD-0007,2026-01-18,East,Tech,2,250,200,0",
    "ORD-0008,2026-01-18,East,Tech,2,250,200,0",         # same amounts, new ID
])
out = EV / "out_T06_planted"
s = clean(normal, out)
c = pd.read_csv(out / "clean_sales.csv", dtype=str)
q = pd.read_csv(out / "quarantine.csv", dtype=str)
checks = [s["rows_in"] == 10, s["exact_duplicates"] == 1, s["quarantined"] == 2,
          s["accepted"] == 7, s["repeated_order_id_rows"] == 2,
          s["revenue_total"] == 2320.0, s["reconciled"],
          (c["order_id"] == "ORD-0001").sum() == 1,
          (c["order_id"] == "ORD-0008").sum() == 1,          # not deleted
          set(q["reason"]) == {"invalid date", "missing unit_price"},
          "Office" in set(c["category"]) and " Office " not in set(c["category"])]
record("T06", "Normal case: planted duplicate, bad date, missing price, repeated ID, padded category",
       "inputs/synthetic_normal.csv (10 rows)",
       "10 in = 7 accepted + 1 duplicate + 2 quarantined; 2 rows flagged order_id_repeated; "
       "revenue 2320.00; ORD-0008 kept; category trimmed",
       f"{s['rows_in']} in = {s['accepted']} accepted + {s['exact_duplicates']} duplicate + "
       f"{s['quarantined']} quarantined; {s['repeated_order_id_rows']} flagged; "
       f"revenue {s['revenue_total']:.2f}; all sub-checks {'passed' if all(checks) else 'FAILED'}",
       "validation_evidence/out_T06_planted/ (clean_sales.csv, quarantine.csv, quality_log.md)",
       all(checks))


# T02 - missing input file
def expect_error(cid, case, inp_label, path, exc, needle, tag):
    out = EV / f"out_{tag}"
    try:
        clean(path, out)
        obs, ok = "No error raised", False
    except exc as e:
        obs = f"{type(e).__name__}: {e}"
        ok = needle in str(e) and not out.exists()
        obs += "; no output files written" if not out.exists() else "; OUTPUT WRITTEN"
    record(cid, case, inp_label,
           f"{exc.__name__} mentioning '{needle}'; no output files written", obs,
           "Console/exception text captured in observed_result", ok)


expect_error("T02", "Missing input file", "inputs/does_not_exist.csv (absent)",
             EV / "inputs" / "does_not_exist.csv", FileNotFoundError, "not found", "T02_missing")
expect_error("T04", "Empty input file (0 bytes)", "inputs/synthetic_empty.csv",
             make_input("synthetic_empty.csv", None), ValueError, "empty", "T04_empty")
expect_error("T05", "Header only, zero data rows", "inputs/synthetic_header_only.csv",
             make_input("synthetic_header_only.csv", []), ValueError, "zero data rows", "T05_header_only")

# T03 - violates documented constraints (quantity > 0 whole; unit_price >= 0)
viol = make_input("synthetic_constraint_violation.csv", [
    "ORD-9001,2026-03-01,North,Office,2,10,6,0",     # valid
    "ORD-9002,2026-03-02,North,Office,-3,10,6,0",    # negative quantity
    "ORD-9003,2026-03-03,South,Tech,1,-10,6,0",      # negative price
    "ORD-9004,2026-03-04,East,Home,2.5,10,6,0",      # fractional quantity
])
out = EV / "out_T03_constraint"
s = clean(viol, out)
rc = s["reason_counts"]
ok5 = (s["accepted"] == 1 and s["quarantined"] == 3 and s["reconciled"]
       and rc.get("invalid quantity (must be a positive whole number)") == 2
       and rc.get("negative unit_price") == 1)
record("T03", "Constraint violation: negative/fractional quantity, negative price",
       "inputs/synthetic_constraint_violation.csv (4 rows)",
       "1 accepted, 3 quarantined (2x invalid quantity, 1x negative unit_price), reconciled",
       f"{s['accepted']} accepted, {s['quarantined']} quarantined, reasons={rc}, "
       f"reconciled={s['reconciled']}",
       "validation_evidence/out_T03_constraint/quarantine.csv", ok5)


# T01 - normal input: the real practice file, checked against an INDEPENDENT
# recount that uses only the csv module (not the cleaning script's logic).
real = HERE / "data" / "retail-sales-raw.csv"
if real.exists():
    import csv as _csv
    from datetime import datetime
    with open(real, newline="", encoding="utf-8") as f:
        rows = list(_csv.reader(f))[1:]
    seen, uniq, dups = set(), [], 0
    for r in rows:
        if tuple(r) in seen:
            dups += 1
        else:
            seen.add(tuple(r)); uniq.append(r)

    def valid_date(s):
        try:
            datetime.strptime(s.strip(), "%Y-%m-%d"); return True
        except ValueError:
            return False

    bad = [r for r in uniq if not valid_date(r[1]) or r[5].strip() == ""]
    good = [r for r in uniq if r not in bad]
    exp_rev = round(sum(int(r[4]) * float(r[5]) for r in good if r[7].strip() == "0"), 2)
    exp = (len(rows), dups, len(bad), len(good), exp_rev)
    out = EV / "out_T01_real"
    s = clean(real, out)
    obs = (s["rows_in"], s["exact_duplicates"], s["quarantined"], s["accepted"], s["revenue_total"])
    record("T01", "Normal input: retail-sales-raw.csv (525 rows)",
           "data/retail-sales-raw.csv",
           "independent recount -> rows in %d, duplicates %d, quarantined %d, accepted %d, revenue %.2f" % exp,
           "script -> rows in %d, duplicates %d, quarantined %d, accepted %d, revenue %.2f; reconciled=%s"
           % (obs + (s["reconciled"],)),
           "validation_evidence/out_T01_real/ (clean_sales.csv, quarantine.csv, duplicates_removed.csv, quality_log.md)",
           exp == obs and s["reconciled"])

results.sort(key=lambda r: r["test_id"])

with open(HERE / "validation.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(results[0].keys()))
    w.writeheader()
    w.writerows(results)

for r in results:
    print(r["test_id"], r["pass_fail"], "-", r["test_case"])
