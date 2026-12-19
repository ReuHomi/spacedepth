#!/usr/bin/env python3
"""Compare a spacedepth CSV with a depthmapX pointmap-data CSV.

Usage: compare.py SPACEDEPTH_CSV DEPTHMAPX_DATA_CSV [REL_TOL]

Rows match by order: convert_depthmapx.py keeps the vertex order of the data CSV.
The exit code is 0 if all compared columns agree within REL_TOL (default 1e-5), else 1.
"""
import csv
import math
import sys

PAIRS = [
    ("node_count", "Visual Node Count"),
    ("mean_depth", "Visual Mean Depth"),
    ("integration_hh", "Visual Integration [HH]"),
]


def number(text):
    text = text.strip()
    if text == "" or text.lower() in ("nan", "-1"):
        return None
    return float(text)


def main(ours_csv, theirs_csv, tol="1e-5"):
    tol = float(tol)
    with open(ours_csv, newline="") as f:
        ours = list(csv.DictReader(f))
    with open(theirs_csv, newline="") as f:
        theirs = list(csv.DictReader(f))
    if len(ours) != len(theirs):
        sys.exit(f"error: {len(ours)} rows against {len(theirs)} rows")

    failed = False
    for our_col, their_col in PAIRS:
        worst, worst_row, bad = 0.0, None, 0
        for i, (a, b) in enumerate(zip(ours, theirs)):
            x, y = number(a[our_col]), number(b[their_col])
            if x is None or y is None:
                if (x is None) != (y is None):
                    bad += 1
                    worst_row = worst_row or (i, a[our_col], b[their_col])
                continue
            err = abs(x - y) / max(abs(y), 1e-12)
            if err > worst:
                worst, worst_row = err, (i, a[our_col], b[their_col])
            if err > tol:
                bad += 1
        status = "ok" if bad == 0 else "FAIL"
        failed |= bad > 0
        print(f"{status:4} {their_col:28} max rel err {worst:.3g}  mismatches {bad}  worst row {worst_row}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    main(*sys.argv[1:])
