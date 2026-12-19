#!/usr/bin/env python3
"""Convert depthmapX CSV exports into the spacedepth edge-list format.

Usage: convert_depthmapx.py DATA_CSV CONNECTIONS_CSV OUT_EDGES OUT_REFS

DATA_CSV is the output of `-m EXPORT -em pointmap-data-csv`. It gives the vertex order.
CONNECTIONS_CSV is the output of `-m EXPORT -em pointmap-connections-csv`.
OUT_EDGES gets the vertex count on line 1 and one "a b" edge on each later line.
OUT_REFS gets the depthmapX Ref of each vertex index, one per line.

This script reads only the exported files. It uses no depthmapX source code.
"""
import csv
import sys


def main(data_csv, conn_csv, out_edges, out_refs):
    with open(data_csv, newline="") as f:
        refs = [int(row["Ref"]) for row in csv.DictReader(f)]
    index = {ref: i for i, ref in enumerate(refs)}
    if len(index) != len(refs):
        sys.exit("error: duplicate Ref in data CSV")

    edges = set()
    with open(conn_csv, newline="") as f:
        for row in csv.DictReader(f):
            a, b = index[int(row["RefFrom"])], index[int(row["RefTo"])]
            edges.add((min(a, b), max(a, b)))

    with open(out_edges, "w") as f:
        f.write(f"{len(refs)}\n")
        for a, b in sorted(edges):
            f.write(f"{a} {b}\n")
    with open(out_refs, "w") as f:
        for ref in refs:
            f.write(f"{ref}\n")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    main(*sys.argv[1:])
