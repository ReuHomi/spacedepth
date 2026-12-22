# Porting spacedepth to Rust

This document uses ASD-STE100 Simplified Technical English where possible.

## 1. When the port is correct

The first aim of a port is the same program: the same input files give the same output files. The test for it is in this repository:

```sh
python3 tests/run.py path/to/the/rust/program --nearest
```

It runs the command line on small plans, compares the CSV and GeoJSON files byte for byte, and checks the errors and notes. `--nearest`
is for the last bit of `atan2` (section 3, item 1). Change the structure or the algorithms only after all the tests pass, and run them after each change.

## 2. Result of a test port of v0.5.1 (2026-12-22)

A script removed the Rattle-only parts from all the code (`spacedepth`, `spacedepth_plan` with `axial`, and the CLI):

- `requires` and `ensures` clauses;
- ghost fields and `ghost { ... }` blocks;
- the attributes `#![total]`, `#![targets(...)]`, `#[unconfined]` and `#[derive(Drop)]`.

It changed nothing else. Three small changes were necessary:

1. `u128::carrying_mul` is not stable in Rust. Add a 128 × 128 → 256-bit multiplication (about 15 lines).
2. Rattle permits `fn main() -> u8`. In Rust, return `std::process::ExitCode`.
3. Set `overflow-checks = true` in the release profile (section 3, item 2).

Then `cargo build --release` (rustc 1.97) compiled the code with no errors, and all the tests passed with `--nearest`.

| Input | Output against Rattle | Rattle | Rust |
|---|---|---|---|
| gallery.dxf, `plan`, grid 0.04 (4332 cells) | the same, byte for byte | 3.4 s | 6.0 s |
| gallery.dxf, `axial` (1874 lines) | the same, byte for byte | 2.8 s | 3.6 s |

(One run each. Without `overflow-checks`, the port of v0.5 took 4.5 s and 3.5 s.)

## 3. What the Rattle proofs and library did, and Rust does not

1. **atan2.** The `atan2` of Rattle is near the exact value, but it is not always the nearest float. `atan2_nearest` is a different function.
   The Rust build (glibc) and Rattle can thus differ in the last bit. The exact angular method then differs by a rounding error
   only. The fast method compares arrivals, and another last bit can choose another, equally valid, arrival: on the example plan 4 of the cells
   differ, by at most 1.4 × 10⁻⁵ (relative). With `atan2_nearest` and `log2_nearest` in Rattle, both programs gave the same bytes on
   all the angular tests. spacedepth keeps `atan2`, so that its output does not change from v0.5.
   (An earlier version of this document said that Rattle's `atan2` is correctly rounded. That was wrong.)
2. **Overflow.** Rattle proves that no integer operation overflows. A Rust release build wraps silently. Set `overflow-checks = true`.
3. **`requires`.** `depths`, `depths_from`, `cluster_links`, `control`, `totals`, `relative_asymmetry`, `diamond` and others have conditions that
   the Rattle compiler checks at each call. In Rust, a wrong call panics or gives a wrong value. Make these functions private, and let other
   code use `Graph`, which checks its arrays once.
4. **The same result on each platform.** Rust calls the platform library for `atan2` and `log2` ($D_k$, so RRA and Integration [HH]). glibc
   is not always correctly rounded (for `log2`, 13 of the first 200 000 values of k). For the same bytes on each platform, use a correctly
   rounded implementation: with the crate `core-math` 1.4.0 (bindings to C code) all the tests passed.
5. **64-bit `usize`.** Some constants need a 64-bit `usize`, so the code does not compile for 32-bit targets.

## 4. After the faithful port

These are possible improvements, in the order of their effect. The first two were tried in Rust; the results were the same.

| Part | Now | Change | Measured |
|---|---|---|---|
| Visual analysis of a dense graph | reads each edge for each source | adjacency as bit sets; one step ORs whole rows; clustering by `popcount` of ANDed rows | 5473 cells: 22.5 s → 0.7 s. Memory is n²/8 bytes |
| Step depth on a long, sparse graph | reads all vertices at each level | a queue | a path of 4000 vertices: 15.2 s → 0.08 s |
| Choice | one source at a time | sources in parallel; add the results in a fixed order | not tried |
| Visibility graph | each pair against each wall | a spatial index of the walls | not tried |

Structure:

- `plan/src/lib.rt` holds DXF reading, the grid, visibility, merge links, metric and angular analysis: one module for each.
- `choice` and the metric and angular searches need no plan. Their place is with the graph.
- The CLI puts some results together (the choice normalisation, the radius columns, the means). Move this into the library.
- `run_axial`, `write_table`, `run_plan`, `fewest_lines` and `Plan::new` are more than 100 lines: split them.
- `depths` is `depths_from` with one source. The CSR walk is written three times, and the GeoJSON writer twice.
- Use an enum in place of `angular: u8`, an error type in place of `Option`, and types for vertex, corner and line numbers.
- `cargo clippy` gives style warnings, and errors for the literals of π (use `std::f64::consts`).

## 5. Which parts are general, and which are 2D

- `spacedepth` (the graph and its measures) does not know about geometry. It applies to any graph.
- `spacedepth_plan` is 2D: DXF walls, a square grid, exact integer orientation tests in the plane, axial lines.
