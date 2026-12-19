#!/usr/bin/env python3
"""Reference implementation of the spacedepth v0.1 measures, written from docs/SPEC.md only.

Usage: spacedepth_ref.py EDGES OUT_CSV

This is the executable form of the specification. The Rattle program must give the same values.
It is not proved, and it is slow on purpose: it follows the definitions directly.
"""
import math
import sys
from collections import deque
from fractions import Fraction


def read_edges(path):
    with open(path) as f:
        n = int(f.readline())
        adj = [[] for _ in range(n)]
        for line_no, line in enumerate(f, start=2):
            if not line.strip():
                continue
            a, b = (int(t) for t in line.split())
            if not (0 <= a < n and 0 <= b < n):
                raise ValueError(f"line {line_no}: index out of range")
            adj[a].append(b)
            adj[b].append(a)
    return adj


def depths(adj, v):
    depth = [None] * len(adj)
    depth[v] = 0
    queue = deque([v])
    while queue:
        u = queue.popleft()
        for w in adj[u]:
            if depth[w] is None:
                depth[w] = depth[u] + 1
                queue.append(w)
    return depth


def diamond(k):
    return 2 * (k * (math.log2((k + 2) / 3) - 1) + 1) / ((k - 1) * (k - 2))


def measures(adj, v):
    reached = [d for d in depths(adj, v) if d is not None]
    k = len(reached)
    td = sum(reached)
    row = {"k": k, "td": td, "l": Fraction(td, k), "md": None, "ra": None, "rra": None, "int_hh": None}
    if k >= 2:
        row["md"] = Fraction(td, k - 1)
    if k >= 3:
        ra = Fraction(2 * (td - (k - 1)), (k - 1) * (k - 2))
        row["ra"] = ra
        rra = float(ra) / diamond(k)
        row["rra"] = rra
        if ra > 0:
            row["int_hh"] = 1 / rra
    return row


def cell(x):
    if x is None:
        return ""
    if isinstance(x, Fraction):
        return repr(float(x))
    return repr(x)


def main(edges, out_csv):
    adj = read_edges(edges)
    with open(out_csv, "w") as f:
        f.write("index,node_count,total_depth,mean_depth,mean_shortest_path,ra,rra,integration_hh\n")
        for v in range(len(adj)):
            m = measures(adj, v)
            f.write(",".join([str(v), str(m["k"]), str(m["td"])] +
                             [cell(m[key]) for key in ("md", "l", "ra", "rra", "int_hh")]) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
