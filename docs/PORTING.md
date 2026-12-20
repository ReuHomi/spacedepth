# Porting spacedepth to Rust

This document uses ASD-STE100 Simplified Technical English where possible.

## 1. Result of a test port (2026-12-20)

A script removed the Rattle-only parts from all the code (`spacedepth`, `spacedepth_plan` with `axial`, and the CLI):

- `requires` and `ensures` clauses;
- ghost fields and `ghost { ... }` blocks;
- the attributes `#![total]`, `#![targets(...)]`, `#[unconfined]` and `#[derive(Drop)]`.

It changed nothing else. Two small additions were necessary:

1. `u128::carrying_mul` is not stable in Rust. Add a 128 × 128 → 256-bit multiplication (about 15 lines).
2. Rattle permits `fn main() -> u8`. In Rust, return `std::process::ExitCode`.

Then `cargo build --release` (rustc 1.97) compiled the code with no errors. It gave two warnings: variables that only the
loop invariants used.

Output of the Rust build compared with the Rattle build, on the same input:

| Mode | Input | Output | Rattle | Rust |
|---|---|---|---|---|
| Edge list, `--sources` | gallery graph, 4332 vertices | the same, byte for byte | 2.6 s | 3.9 s |
| `plan`, `--geojson` | gallery.dxf, grid 0.04 | the same | 3.7 s | 4.5 s |
| `plan --metric` | gallery.dxf, grid 0.04 | the same | 18.5 s | 22.2 s |
| `plan --merge --sources` | gallery.dxf, 2 links | the same | 5.7 s | 8.3 s |
| `plan --angular-exact` | turns.dxf, grid 0.05 | 6 values differ, by at most 2.6 × 10⁻¹⁶ (relative) | 248 s | — |
| `plan --angular` | turns.dxf, grid 0.02 | 89 values differ, by at most 3.9 × 10⁻⁴ (relative) | 247 s | 386 s |
| `axial`, `--geojson` | gallery.dxf, 1874 lines | the same | 3.3 s | 3.5 s |
| `axial --fewest --radius 2` | gallery.dxf | the same | 0.44 s | 0.45 s |
| `axial-drawn` | Barnsbury, 1100 lines | the same | 0.11 s | 0.13 s |
| Open plan (error) | small test plan | exit code 2 in both | — | — |

## 2. What to change in the port

1. **atan2.** Rattle uses a correctly rounded `atan2` (core-math). Rust calls the platform library, which can differ in the
   last bit. The exact angular method then differs by a rounding error only. The approximate method compares arrivals,
   and a different last bit can choose a different (equally valid) arrival, so its values differ by up to 0.04 %. For
   identical results, use a correctly rounded `atan2`, or compare directions with exact integer cross products.
2. **Speed.** The Rust build is 1.0 to 1.6 times slower. A probable cause is the bounds checks that the Rattle proofs make
   unnecessary (not measured). Do not remove checks without a reason that you can write down; first profile.
3. **Errors.** Most functions return `Option`. A library for other programs needs an error type that tells why.
4. **Lints.** `cargo clippy` gives about 30 style warnings and 3 errors (a literal for π: use `std::f64::consts::PI`).
5. **Tests.** The Rattle proofs do not come with the port. Keep the contracts as documentation and as `debug_assert!`s,
   and use the Rattle program's outputs as golden files for regression tests.
6. **Measures in the CLI.** Some assembly of results is in the CLI (the choice normalisation, the radius columns). Move it
   into the library before you add other front ends (for example a game engine plug-in).

## 3. Which parts are general, and which are 2D

- `spacedepth` (the graph and its measures) does not know about geometry. It applies to any graph: a 3D visibility graph,
  a navigation mesh, or a graph of rooms.
- `spacedepth_plan` is 2D: DXF walls, a square grid, exact integer orientation tests in the plane, axial lines.
  A 3D version needs new geometry (rays against meshes, a 3D grid), and a spatial index for speed: the visibility graph
  here tests each pair of cells against each wall, with a cache of the last wall that blocked.
- The exact integer approach (nano-units, i128 orientation, 256-bit comparison of fractions) does not extend directly to
  3D meshes from a game engine, whose coordinates are 32-bit floats.
