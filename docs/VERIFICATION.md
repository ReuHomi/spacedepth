# Verification coverage

This file records what the Rattle kernel proves, what it does not prove, and what you must trust.
It is the table that requirement N7 in [ROADMAP.md](ROADMAP.md) asks for.

The proof is complete when `bazel build //spacedepth` exits with 0. A build that passes means that every
contract below is proved for every input that meets its `requires`.

## 1. Proved contracts

All functions are `#[total]`: each one returns, and no input that meets its `requires` makes it panic.
"Mutation check" means that a deliberate bug was put in the body, the build failed, and the bug was removed.

| Function | `requires` | `ensures` | Mutation check |
|---|---|---|---|
| `totals` | fewer than 2^32 depths | TD = `specs.total_depth`, k = `specs.node_count` | — |
| `mean_depth` | — | `specs.IsMeanDepth`: MD = TD/(k−1), none if k < 2 | — |
| `mean_shortest_path` | — | `specs.IsMeanShortestPath`: L = TD/k, none if k < 1 | — |
| `relative_asymmetry` | TD < 2^63, k ≤ 2^32 | `specs.IsRelativeAsymmetry`: RA = 2(TD−(k−1)) / ((k−1)(k−2)) | `td + 2 - k`: fails |
| `targets_below` | — | true exactly when each target < n | `>` in place of `>=`: fails |
| `offsets_chain` | — | true exactly when the offsets go up from 0 to `end` | — |
| `is_csr` (C5) | — | true exactly when the input is a graph in CSR form | — |
| `depths` (C2) | `is_csr`, fewer than 2^32 offsets, source is a vertex | one depth for each vertex; the source has depth 0; `specs.IsBfsLabel`: the depths are a breadth-first labelling (see below); each reached depth is less than the number of vertices | `e <= end`: fails; no `left -= 1`: fails; `level + 2`: fails; no `next += 1`: fails |
| `diamond` (D_k) | 3 ≤ k ≤ 2^32 | never NaN; None only if a step is not finite | no `is_finite` checks: fails |
| `ratio` | — | never NaN; None if den is 0 or a number is above 2^53 | — |
| `real_relative_asymmetry` (RRA) | TD < 2^63, k ≤ 2^32 | never NaN; None where RA is not defined | — |
| `integration_hh` | TD < 2^63, k ≤ 2^32 | never NaN; None where RA is not defined or is 0 | — |
| `cluster_links` (dividend of C_i) | `is_csr`, fewer than 2^32 offsets and targets, `mark` has n values | `mark` keeps its length | — |
| `totals_within` (radius r) | fewer than 2^32 depths | TD_r = `specs.total_depth_within`, k_r = `specs.node_count_within` | — |
| `control` | `is_csr`, fewer than 2^32 offsets, v is a vertex | never NaN | — |
| `depths_from` (F4) | `is_csr`, fewer than 2^32 offsets, every source a vertex | one depth for each vertex; `specs.IsMultiBfsLabel` (every source 0, only sources 0, edges and parents as in C2); each reached depth below the vertex count | source depth 1 in place of 0: fails |
| `indices_below` | — | true exactly when each index < n | — |
| `Graph` (type) | — | ghost fields: `is_csr offsets targets`, fewer than 2^32 offsets and targets; proved where each `Graph` is made | — |
| `Graph::from_csr`, `Graph::from_edges` | — | `Some` only for a graph in CSR form; total, no panic. That `from_edges` takes out repeated edges and self-loops is tested, not proved | — |
| `Graph::depths`, `measures`, `analyse` | — | total, no panic; the `requires` of the functions they call are proved from the ghost fields | — |

`proofs/Radius.antt` proves that radius n (r = UNREACHED − 1) gives the global TD and k
(`radius_n_total_depth`, `radius_n_node_count`). With r = UNREACHED − 2 the build fails.

`cluster_links` is proved safe (no index out of bounds, no overflow) and total. Its count is not yet
proved equal to the definition; it is checked against depthmapX (every cell of gallery_nolinks).

The float functions prove that they never give a NaN and never panic. They do not prove how close
the float is to the exact value: that is checked by tests. On gallery_nolinks the Rattle floats are
equal to the Python reference on MD, L, RA and RRA, and within 2.3e-16 (relative) on Integration [HH].

`specs.IsBfsLabel` has four parts. (1) The source has depth 0. (2) Only the source has depth 0.
(3) For each edge (u, w) from a reached u at depth a, w is reached at a depth of at most a + 1.
(4) Each vertex at depth a + 1 has a parent: a vertex at depth a with an edge to it.

`spacedepth/proofs/Distance.antt` then proves, from these clauses, that the depths are the distances:
`label_is_distance` says that the depth of a reached vertex is the length of a walk from the source
and that no walk is shorter; `unreached_has_no_walk` says that a vertex with depth UNREACHED has no walk.
So C2 is proved in one build. The same file proves the multi-source form for `depths_from`:
`label_is_distance_from` and `unreached_has_no_walk_from` (the depth is the length of a shortest walk from the nearest source). (`lemmas-standalone/` holds the first version of this lemma, for a
general edge relation. It is kept as a record.)

`depths` also has these facts inside its proof: no index is out of bounds, no addition overflows,
each loop ends (each has a measure), and the counter `left` is the number of unreached vertices.

## 2. Not proved yet

| Claim | Where it will be | State |
|---|---|---|
| How close the floats are to the exact values | float layer | Not proved; checked by tests against the Python reference and depthmapX. |
| The plan crate (`plan/`): DXF reading, the visibility graph, metric and angular analysis, the axial map, the fewest-line map, choice | `plan/` | Proved memory-safe and free of overflow, with exact integer geometry where the text says so; no contracts on the results. Checked against depthmapX and independent Python code (SPEC.md, notes 7–17), and by the regression tests in `tests/`. |
| The command-line tool's own code (parsing, building CSR, writing the file) | `cli/` | Proved memory-safe and free of overflow by Rattle, with no contracts. The CSR arrays it builds are checked at run time by the proved `is_csr`. |

## 3. Axioms

The crate has no `axiom`, no `unproved` and no `proved = False`. Check with:

```
grep -rn "axiom\|unproved\|proved = False" spacedepth/
```

## 4. What you must trust

A proof is only as good as the tools that check it. These parts are trusted, not proved:

1. **The specs.** `spacedepth/specs/Lib.antt` says what each function must do. If a spec is wrong, the proof proves the wrong thing. Each spec cites its source paper in [SPEC.md](SPEC.md).
2. **The Rattle frontend.** The step from `.rt` source to MIR is trusted. The bootstrap says of the compiler: "no theorem covers it".
3. **The AnTT checker** and the Rattle library's own axioms.
4. **The build rules** (`@rattle//bazel`) that run the prover.
5. **The compiler binary.** It was bootstrapped from anthropics/rattle commit `3237c14`. Stages 4 and 5 were byte-equal. SHA-256 `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.

The backend (MIR to machine code) is verified by Rattle itself.

## 5. Contracts of SPEC.md

| Contract | State |
|---|---|
| C1 No panic, always stops | Proved for every kernel function (`#[total]`). The CLI and the bench are not `#[total]`; their `assert!`s guard facts that the code makes true. |
| C2 Depths are the breadth-first distances | Proved (`depths` + `proofs/Distance.antt`). |
| C3 TD and k | Proved (`totals`). |
| C4 Non-zero divisors, empty cells where undefined | Proved for the exact measures (`IsMeanDepth`, `IsMeanShortestPath`, `IsRelativeAsymmetry`); the float functions return None there, and never NaN. |
| C5 Bad input gives an error, no partial output | `is_csr` is proved. The CLI's parsing errors (exit 2) and the write-then-rename are tested, not proved. |
