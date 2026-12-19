#!/usr/bin/env python3
"""Add the derived measures to the output of bench/.

Usage: finish.py BENCH_CSV OUT_CSV

BENCH_CSV has index,node_count,total_depth: exact integers from the proved Rattle kernel.
This script is a stand-in for the float layer, which is not written in Rattle yet. It uses the
formulas of docs/SPEC.md, the same as reference/spacedepth_ref.py.
"""
import csv
import math
import sys
from fractions import Fraction


def diamond(k):
    return 2 * (k * (math.log2((k + 2) / 3) - 1) + 1) / ((k - 1) * (k - 2))


def cell(x):
    return "" if x is None else repr(float(x)) if isinstance(x, Fraction) else repr(x)


def main(bench_csv, out_csv):
    with open(bench_csv, newline="") as f, open(out_csv, "w") as g:
        g.write("index,node_count,total_depth,mean_depth,mean_shortest_path,ra,rra,integration_hh\n")
        for row in csv.DictReader(f):
            k, td = int(row["node_count"]), int(row["total_depth"])
            md = Fraction(td, k - 1) if k >= 2 else None
            l = Fraction(td, k) if k >= 1 else None
            ra = rra = ihh = None
            if k >= 3:
                ra = Fraction(2 * (td - (k - 1)), (k - 1) * (k - 2))
                rra = float(ra) / diamond(k)
                if ra > 0:
                    ihh = 1 / rra
            g.write(",".join([row["index"], str(k), str(td)] + [cell(x) for x in (md, l, ra, rra, ihh)]) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
