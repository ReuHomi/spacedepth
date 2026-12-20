# Benchmark against depthmapX (first measurement)

This is a first measurement on three plans. Read the limits in section 3 before you quote the numbers.

## 1. Method

| Item | Value |
|---|---|
| Plans | three plans from depthmapX's test data (section 2) |
| depthmapX | 0.10.0, commit `6824882e`, CMake `Release`. Step timed: `VGA -vm visibility -vg -vr n` on the prepared graph |
| spacedepth | `bazel-bin/bench/bench` (`o3 = True`), on the same graph in CSR text form (`tools/to_csr.py`) |
| Machine | cloud container, 4 cores, 15 GB memory, x86-64 Linux |
| Runs | 3 runs each, wall-clock time of the whole process; peak RSS from `getrusage` |

Commands:

```
python3 tools/to_csr.py oracle/gallery_nolinks/edges.txt g.csr
bazel build //bench && bazel-bin/bench/bench g.csr > g.csv
python3 tools/compare.py g.csv oracle/gallery_nolinks/data.csv
```

## 2. Results

Three plans, 3 runs each (`python3 tools/bench_all.py DEPTHMAPXCLI WORKDIR PLAN...`):

| Plan | Cells | Directed edges | depthmapX VGA (s) | spacedepth bench (s) | depthmapX peak (MiB) | bench peak (MiB) | Agreement |
|---|---|---|---|---|---|---|---|
| gallery_nolinks | 4332 | 887448 | 11.51 / 11.55 / 11.57 | 2.00 / 2.01 / 2.01 | 20.4 | 14.9 | all cells, max rel err 6.9e-08 |
| gallery_003 | 7643 | 2796086 | 42.23 / 42.05 / 42.11 | 9.86 / 9.82 / 9.90 | 33.6 | 45.6 | all cells, max rel err 7.1e-08 |
| rect_002 | 2401 | 5762400 | 7.64 / 7.56 / 7.64 | 5.17 / 5.20 / 5.18 | 17.1 | 91.4 | all cells, max rel err 0.0e+00 |

- **gallery_nolinks**: `gallery.dxf`, grid 0.04, fill point 3.1,5.6, without merge links.
- **gallery_003**: the same plan, grid 0.03.
- **rect_002**: `rect1x1.graph` from depthmapX's performance tests, grid 0.02, fill point 0.5,0.5.
  Every cell sees every other cell, so the graph is complete and dense.

Agreement: node count, mean depth and Integration [HH] agree with depthmapX on every cell of all three
plans (depthmapX writes 8 significant digits). On gallery_nolinks, TD and k are also equal to the Python
reference on every cell.

**Speed.** The bench is 1.5 to 5.8 times faster on these plans. Section 3 says why this is not yet a fair ratio.

**Memory.** The bench uses more memory on the two denser plans. The cause is the driver, not the
kernel: it reads the whole CSR text, then keeps every parsed number in a `Vec<u64>`, then copies them
into the offsets and targets. The CSR arrays themselves need 4 bytes for each directed edge
(5 762 400 × 4 B ≈ 22 MiB for rect_002). A driver that parses into the arrays directly removes the extra copies.

The command-line tool (`cli/`) parses into 32-bit numbers and needs less: 13.0 MiB, 36.2 MiB and
69.7 MiB on the three plans, with the same times (2.00 s, 9.85 s, 5.20 s). It is still above depthmapX
on the two denser plans, because it reads the whole edge file into memory first.

## 3. Limits of this measurement

1. **Not the same work.** The depthmapX VGA step also computes entropy, relativised entropy and other
   columns, loads a `.graph` file and writes one. The bench computes only TD and k and prints them.
   So the ratio (about 5.8 times) is an upper bound on the speed-up of the shared part, not a fair
   ratio. A fair test needs the same set of measures on both sides.
2. **Three plans, one machine.** The plans are small (at most 7643 cells). Requirement N1 asks for one million cells.
3. **The timings above were taken when the float layer was still in Python** (`tools/finish.py`, now
   removed), so they count only TD and k. The float layer is now in the Rattle kernel and the bench
   prints every column; it adds a few float operations for each vertex, far less than one search.
4. **The I/O of the bench is not proved.** The kernel functions that it calls are.

## 4. Stability

What the proofs give, and depthmapX does not claim:

- `depths` and `totals` cannot read or write out of bounds, cannot overflow, and always return
  (`#[total]`), for every input that `is_csr` accepts. The bench refuses other input with an `assert!`.
- `depths` returns the shortest-path distance from the source (C2), and TD and k are their sums.

See [VERIFICATION.md](VERIFICATION.md) for the exact list and for what must be trusted.

## 5. Making the graph from a plan (M3)

Whole pipeline from the DXF to the measures (graph making plus all-pairs analysis):

| Plan | Cells | spacedepth `plan` mode | depthmapX VISPREP + VGA |
|---|---|---|---|
| gallery, grid 0.04 | 4332 | 3.5 s | 0.23 s + 11.5 s |
| gallery, grid 0.03 | 7643 | 14.1 s | 0.59 s + 42.1 s |

The graph-making step alone is still slower than depthmapX's (about 1.5 s against 0.23 s on grid 0.04). Two exact
speed-ups took the first version from 21.0 s and 69.0 s to these times, with byte-for-byte the same output: a hint (test
first the wall that blocked the last line of sight) and a bounding-box test before the orientation tests. A spatial index
of the walls is the next step.
