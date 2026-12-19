#!/usr/bin/env python3
"""Convert an edge list to the CSR text that bench/ reads.

Usage: to_csr.py EDGES_TXT OUT_TXT

EDGES_TXT: the vertex count n, then one undirected edge `a b` per line (as convert_depthmapx.py writes).
OUT_TXT: n, m, then n + 1 offsets, then m targets. Each undirected edge gives two directed edges.
"""
import sys


def main(edges, out):
    with open(edges) as f:
        n = int(f.readline())
        adj = [[] for _ in range(n)]
        for line in f:
            if line.strip():
                a, b = (int(t) for t in line.split())
                adj[a].append(b)
                adj[b].append(a)
    offsets = [0]
    for row in adj:
        offsets.append(offsets[-1] + len(row))
    with open(out, "w") as f:
        f.write(f"{n} {offsets[-1]}\n")
        f.write(" ".join(map(str, offsets)) + "\n")
        f.write(" ".join(str(w) for row in adj for w in row) + "\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(*sys.argv[1:])
