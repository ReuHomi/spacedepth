# Benchmark against depthmapX (first measurement)

This is a first measurement on one plan. Read the limits in section 3 before you quote the numbers.

## 1. Method

| Item | Value |
|---|---|
| Plan | depthmapX test plan `gallery` (a DXF in its regression tests), without merge links |
| Graph | 4332 cells, 443 724 undirected visibility edges (887 448 directed) |
| depthmapX | 0.10.0, commit `6824882e`, CMake `Release`. Step timed: `VGA -vm visibility -vg -vr n` on the prepared graph |
| spacedepth | `bazel-bin/bench/bench` (`o3 = True`), on the same graph in CSR text form (`tools/to_csr.py`) |
| Machine | cloud container, 4 cores, 15 GB memory, x86-64 Linux |
| Runs | 3 runs each, wall-clock time of the whole process; peak RSS from `getrusage` |

Commands:

```
python3 tools/to_csr.py oracle/gallery_nolinks/edges.txt g.csr
bazel build //bench && bazel-bin/bench/bench g.csr > g.bench
python3 tools/finish.py g.bench g.csv
python3 tools/compare.py g.csv oracle/gallery_nolinks/data.csv
```

## 2. Results

| Tool | Wall time (3 runs) | Peak memory |
|---|---|---|
| depthmapX VGA | 11.83 s, 11.64 s, 11.60 s | 20.4 MiB |
| spacedepth bench | 2.01 s, 2.01 s, 2.00 s | 14.9 MiB |

The breadth-first search from all 4332 cells, inside the bench, took 1.98 s (the bench prints it).

Agreement on all 4332 cells: node count equal; mean depth max relative error 6.89e-8;
Integration [HH] max relative error 6.52e-8 (depthmapX writes 8 significant digits).
TD and k are equal to the Python reference on every cell.

## 3. Limits of this measurement

1. **Not the same work.** The depthmapX VGA step also computes entropy, relativised entropy and other
   columns, loads a `.graph` file and writes one. The bench computes only TD and k and prints them.
   So the ratio (about 5.8 times) is an upper bound on the speed-up of the shared part, not a fair
   ratio. A fair test needs the same set of measures on both sides.
2. **One plan, one machine.** Requirement N2 asks for at least three plans and published variance.
3. **The float layer is in Python.** `tools/finish.py` computes MD, RA, RRA and Integration [HH] from
   the exact TD and k. Its time is not counted. The Rattle float layer is not written yet.
4. **The I/O of the bench is not proved.** Only `kernel::is_csr`, `kernel::depths` and `kernel::totals` are.

## 4. Stability

What the proofs give, and depthmapX does not claim:

- `depths` and `totals` cannot read or write out of bounds, cannot overflow, and always return
  (`#[total]`), for every input that `is_csr` accepts. The bench refuses other input with an `assert!`.
- `depths` returns the shortest-path distance from the source (C2), and TD and k are their sums.

See [VERIFICATION.md](VERIFICATION.md) for the exact list and for what must be trusted.
