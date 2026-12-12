#!/usr/bin/env python3
"""Clean retail transaction records (Task 01: Clean transaction records).

Usage:
    python clean_transactions.py data/retail-sales-raw.csv --out output

The raw file is never modified. Outputs (in --out):
    clean_sales.csv, quarantine.csv, duplicates_removed.csv,
    order_id_repeats.csv, quality_log.md
"""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

EXPECTED = ["order_id", "date", "region", "category", "quantity",
            "unit_price", "unit_cost", "returned"]
# Strict ISO date or date-time, e.g. 2026-01-10 or 2026-01-10 14:30[:00]
DATE_RE = r"^\d{4}-\d{2}-\d{2}([ T]\d{2}:\d{2}(:\d{2})?)?$"


def clean(input_path, outdir):
    input_path, outdir = Path(input_path), Path(outdir)

    # ---- 0. Input checks (nothing is written if these fail) ----
    if not input_path.is_file():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    try:
        raw = pd.read_csv(input_path, dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        raise ValueError("Input file is empty (no header and no rows)")
    missing_cols = [c for c in EXPECTED if c not in raw.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    if raw.empty:
        raise ValueError("Input has a header but zero data rows")

    raw = raw[EXPECTED].copy()
    raw.insert(0, "source_row", range(2, len(raw) + 2))  # line number in file
    total = len(raw)

    # ---- 1. Exact duplicates (all 8 fields identical) - keep first ----
    dup_mask = raw.duplicated(subset=EXPECTED, keep="first")
    duplicates = raw[dup_mask]
    work = raw[~dup_mask].copy()

    # ---- 2. Trim text fields; collapse repeated spaces in category ----
    cat_before = work["category"].copy()
    for c in EXPECTED:
        work[c] = work[c].str.strip()
    work["category"] = work["category"].str.replace(r"\s+", " ", regex=True)
    categories_trimmed = int((cat_before != work["category"]).sum())

    # ---- 3. Validation rules -> quarantine reasons ----
    reasons = {i: [] for i in work.index}

    def flag(mask, text):
        for i in work.index[pd.Series(mask).to_numpy()]:
            reasons[i].append(text)

    flag(work["order_id"].eq(""), "missing order_id")

    d = work["date"]
    parsed = pd.to_datetime(d.where(d.str.match(DATE_RE)),
                            format="ISO8601", errors="coerce")
    flag(d.eq(""), "missing date")
    flag(d.ne("") & parsed.isna(), "invalid date")

    p = pd.to_numeric(work["unit_price"], errors="coerce")
    flag(work["unit_price"].eq(""), "missing unit_price")
    flag(work["unit_price"].ne("") & p.isna(), "non-numeric unit_price")
    flag(p < 0, "negative unit_price")

    q = pd.to_numeric(work["quantity"], errors="coerce")
    flag(q.isna() | (q <= 0) | (q % 1 != 0),
         "invalid quantity (must be a positive whole number)")

    flag(~work["returned"].isin(["0", "1"]),
         "invalid returned flag (expected 0 or 1)")

    bad = pd.Series([bool(reasons[i]) for i in work.index], index=work.index)

    # ---- 4. Order IDs repeated with different content (inspect, do NOT delete)
    repeated = work.duplicated("order_id", keep=False) & work["order_id"].ne("")

    # ---- 5. Build outputs ----
    quarantine = raw.loc[work.index[bad]].copy()   # original, untrimmed values
    quarantine["reason"] = ["; ".join(reasons[i]) for i in work.index[bad]]

    ok = work[~bad].copy()
    ok["quantity"] = q[~bad].astype(int)
    ok["unit_price"] = p[~bad]
    ok["unit_cost"] = pd.to_numeric(ok["unit_cost"], errors="coerce")
    ok["returned"] = ok["returned"].astype(int)
    pd_ok = parsed[~bad]
    fmt = "%Y-%m-%d" if (pd_ok == pd_ok.dt.normalize()).all() else "%Y-%m-%d %H:%M:%S"
    ok["date"] = pd_ok.dt.strftime(fmt)
    ok["revenue"] = (ok["quantity"] * ok["unit_price"]).round(2)
    ok.loc[ok["returned"] == 1, "revenue"] = float("nan")   # returned: no revenue
    ok["order_id_repeated"] = repeated[~bad]
    clean_cols = EXPECTED + ["revenue", "order_id_repeated"]

    repeats = work[repeated].sort_values(["order_id", "source_row"])

    accepted, n_dup, n_q = len(ok), len(duplicates), len(quarantine)
    reconciled = (accepted + n_dup + n_q) == total

    outdir.mkdir(parents=True, exist_ok=True)
    kw = dict(index=False, float_format="%.10g")
    ok[clean_cols].to_csv(outdir / "clean_sales.csv", **kw)
    quarantine.to_csv(outdir / "quarantine.csv", **kw)
    duplicates.to_csv(outdir / "duplicates_removed.csv", **kw)
    repeats.to_csv(outdir / "order_id_repeats.csv", **kw)

    reason_counts = Counter(r for i in work.index[bad] for r in reasons[i])
    revenue_total = float(ok["revenue"].sum())
    stats = dict(rows_in=total, exact_duplicates=n_dup, quarantined=n_q,
                 accepted=accepted, reconciled=reconciled,
                 revenue_total=round(revenue_total, 2),
                 returned_rows=int((ok["returned"] == 1).sum()),
                 repeated_order_id_rows=int(repeated[~bad].sum()),
                 reason_counts=dict(reason_counts),
                 categories_trimmed=categories_trimmed,
                 unit_cost_blank_or_invalid=int(ok["unit_cost"].isna().sum()),
                 region_blank=int(ok["region"].eq("").sum()))

    # ---- 6. Quality log ----
    variants = {}
    for v in ok["category"].unique():
        variants.setdefault(v.lower(), []).append(v)
    case_variants = {k: sorted(v) for k, v in variants.items() if len(v) > 1}

    L = [f"# Quality log", "",
         f"- Input: `{input_path}`  (never modified)",
         f"- Output folder: `{outdir}`", "",
         "## Row reconciliation", "",
         "| Step | Rows |", "|---|---|",
         f"| Rows in raw file | {total} |",
         f"| Exact duplicates removed (first copy kept) | {n_dup} |",
         f"| Quarantined (rule violations) | {n_q} |",
         f"| Accepted into clean_sales.csv | {accepted} |",
         f"| **accepted + duplicates + quarantined = rows in** | "
         f"**{'OK' if reconciled else 'MISMATCH'}** ({accepted}+{n_dup}+{n_q}={accepted+n_dup+n_q}) |",
         "", "## Quarantine reasons (a row can have more than one)", ""]
    L += ([f"- {k}: {v}" for k, v in sorted(reason_counts.items())]
          or ["- none"])
    L += ["", "## Other checks", "",
          f"- Category labels changed by trimming/whitespace collapse: {categories_trimmed}",
          f"- Category case variants still present (not changed): "
          f"{case_variants if case_variants else 'none'}",
          f"- Accepted rows sharing an order_id with another row but with "
          f"different content (kept, flagged `order_id_repeated`): "
          f"{stats['repeated_order_id_rows']}  -> see order_id_repeats.csv",
          f"- Returned rows (kept, revenue left blank): {stats['returned_rows']}",
          f"- Accepted rows with blank/invalid unit_cost (kept, warning only): "
          f"{stats['unit_cost_blank_or_invalid']}",
          f"- Accepted rows with blank region (kept, warning only): {stats['region_blank']}",
          f"- Revenue (quantity x unit_price, non-returned accepted rows): "
          f"{stats['revenue_total']:.2f}", ""]
    (outdir / "quality_log.md").write_text("\n".join(L), encoding="utf-8")
    return stats


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("--out", default="output")
    a = ap.parse_args()
    try:
        s = clean(a.input, a.out)
    except (FileNotFoundError, ValueError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(2)
    print(f"rows in {s['rows_in']} | duplicates {s['exact_duplicates']} | "
          f"quarantined {s['quarantined']} | accepted {s['accepted']} | "
          f"reconciled {s['reconciled']}")


if __name__ == "__main__":
    main()
