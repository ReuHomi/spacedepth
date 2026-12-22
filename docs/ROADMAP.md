# spacedepth roadmap

This document uses ASD-STE100 Simplified Technical English where possible.

## 1. Goal

spacedepth is a space syntax library and command-line tool, written in Rattle. It must be complete in itself:
it must give the analyses that space syntax software usually gives (section 2), with proved contracts, and it must not
depend on another implementation. After that, spacedepth must also meet the non-functional requirements in section 4.

The order of the milestones follows three rules:

1. Do the integer graph measures first. They are the easiest to prove.
2. Then remove the need for depthmapX to make the input graph.
3. Do the floating-point geometry and the stochastic analyses last. They are the most difficult to prove.

Each milestone ends with a version tag. A milestone is complete only when all its exit criteria are true.

## 2. Functional requirements (reference: the feature groups of depthmapX)

| ID | Feature group | Milestone |
|---|---|---|
| F1 | Global step-depth measures on a visibility graph (TD, MD, L, RA, RRA, Integration [HH]) | M1 |
| F2 | Local visibility measures (neighbourhood size, clustering coefficient, control, controllability) | M2 |
| F3 | Radius-limited and other standardised measures (radius n, Teklenburg integration, entropy) | M2 |
| F4 | Step depth from a selected set of cells | M2 |
| F5 | Make the visibility graph from a plan (DXF import, grid, fill, visibility, merge links) | M3 |
| F6 | Metric and angular visibility analysis; isovist measures | M4 |
| F7 | Axial analysis (all-lines map, fewest-lines map, integration, choice, local measures) | M5 |
| F8 | Segment analysis (angular, tulip, metric, topological; choice) | M6 |
| F9 | Agent analysis (gate counts, trails) | M7 |
| F10 | Export for other tools (CSV, GeoJSON for QGIS) | M3 |

Not in the plan: the depthmapX GUI and its scripting language (SalaScript). spacedepth is a command-line tool and a library.

## 3. Functional milestones

### M0 — Foundation (status: complete)

- Specification of v0.1 ([SPEC.md](SPEC.md)), checked against the primary sources.
- Python reference implementation. It agrees with depthmapX 0.10.0 on `gallery.dxf`.
- Tools to make depthmapX reference data and to compare results.
- AnTT lemma: a breadth-first labelling is the shortest-path distance (`lemmas-standalone/`).

### M1 — v0.1: verified global depth core (F1)

Tasks, in order:

1. Build the Rattle compiler.
2. Prove the kernel functions: `totals`, `mean_depth`, `mean_shortest_path`, `relative_asymmetry`.
3. Make the `Graph` type (compressed sparse rows) with a proved invariant. Make it from an edge list. Reject an out-of-range index (contract C5).
4. Write the breadth-first search. Prove that its output is a breadth-first labelling (contract C2). Move the lemma from `lemmas-standalone/` into the crate.
5. Write the command-line tool: read the edge file, write the CSV. Add the float layer (D_k, RRA, integration; no NaN).
6. Compare with depthmapX on `gallery.dxf` and on at least two more plans.
7. Measure time and memory against depthmapX. Record the results in the README.

Exit criteria:

- `bazel build //...` passes with no unproved module and no axiom other than those that the README lists.
- Contracts C1–C5 of SPEC.md are proved, or the README tells which are not and why.
- The output agrees with depthmapX within a relative difference of 1e-6 on all test plans.

### M2 — v0.2: local measures and radius (F2, F3, F4)

1. Neighbourhood size and clustering coefficient (Turner et al. 2001). Exact fractions.
2. Control and controllability. Find and read the primary source first.
3. Radius-limited depth (depth ≤ r). Prove that the measures with radius n are equal to the global measures.
4. Teklenburg integration score I. Get pages 354–355 of Teklenburg et al. (1993) first.
5. Visual entropy and relativised entropy. Find and read the primary source first.
6. Step depth from a set of source cells (multi-source breadth-first search).

Exit criteria: each new measure has a primary source in SPEC.md, a proved exact part, and agreement with depthmapX.

### M3 — v0.3: input without depthmapX (F5, F10)

Status: complete — tasks 1–5 done (DXF, grid and fill, exact visibility, merge links, GeoJSON); the cells, edges and
measures equal depthmapX's on the test plans. Open for later: the speed of the visibility step (graph making is about 6 times slower than depthmapX's;
the whole pipeline from DXF to measures is faster).

1. Read a subset of DXF: LINE, LWPOLYLINE, POLYLINE. Reject other entities with a clear message.
2. Lay a grid. Fill the open cells from seed points (flood fill).
3. Calculate the visibility between cells. Use integer grid coordinates and exact orientation tests, so that the visibility test is exact and can be proved.
4. Merge links (pairs of cells that count as one place).
5. Export GeoJSON, so that QGIS can colour the plan.

Exit criteria: for the test plans, the visibility graph of spacedepth and the graph of depthmapX are equal, or each difference is explained by a documented rule (for example, a line that touches a wall corner).

### M4 — v0.4: metric and angular visibility analysis, isovists (F6)

Status: in part. Metric depth (exact Dijkstra), mean shortest-path and straight-line distances, and the point moments are
done (SPEC.md 4.3), and angular depth, exact and approximate (SPEC.md 4.4). Open: path angles, isovist polygon measures,
a proof that the approximate angular depth is never below the exact one.

1. Metric depth (shortest distance through the visibility graph) and angular depth.
2. Isovist measures: area, perimeter, and the measures that the primary sources define.
3. Float contracts: no NaN, and error bounds where Rattle's float library makes them possible.

### M5 — v0.5: axial analysis (F7) (status: complete, with the limits in SPEC.md, notes 11–15)

1. All-lines map from the plan. **Done** (SPEC.md, section 4.5): agrees with depthmapX on three plans.
2. Fewest-lines map (reduction). **Done, in part**: subset elimination with the surveillance condition, read literally
   (SPEC.md, note 14). The topological-ring condition is not defined fully in the paper and is not applied.
3. Axial integration (the measures of M1 on the axial graph) and local integration (radius 3). **Done**, also for hand-drawn
   axial maps (`axial-drawn`). Choice (betweenness), from Turner (2007): **Done** (SPEC.md, note 15).

**v0.5.1 (2026-12-22)** corrects faults in the reading of plans and edge lists (SPEC.md, notes 16–17) and adds the regression
tests in `tests/`. It is the first release.

**The project stops at v0.5 (owner's decision, 2026-12-20).** spacedepth is complete as a library for visibility graph
analysis and axial analysis. M6–M8 below stay as a record of possible future work; they are not planned.

### M6 — v0.6: segment analysis (F8)

1. Segment map from the axial map.
2. Angular, tulip, metric and topological analysis; segment choice.

### M7 — v0.7: agent analysis (F9)

1. Agents that move by the visibility graph, with a seeded random number generator.
2. Gate counts and trails.
3. Prove that two runs with the same seed give the same output.

### M8 — v1.0: feature-complete release

All of F1–F10. The README lists each feature, its primary source, and the proved contracts.

## 4. Non-functional requirements

| ID | Requirement | Target | First milestone |
|---|---|---|---|
| N1 | Scale | One million cells on a machine with 16 GB of memory | M1 (measure), M3 (meet) |
| N2 | Speed | Not slower than depthmapX on the same graph and machine; results published with the method | M1 (measure), M2 (meet) |
| N3 | Memory | Peak memory stated as a formula of cells and edges, and checked by measurement | M1 |
| N4 | Safety of output | A failed run writes no output file and does not change an old one (write a temporary file, then rename) | M1 |
| N5 | Command line | Documented arguments; exit code 0 for success, 2 for bad input, 1 for other errors | M1 |
| N6 | Determinism | The same input gives the same output, byte for byte; agents use a fixed seed | M1, M7 |
| N7 | Verification coverage | A table of proved contracts, the list of axioms, and a check that a broken body makes the build fail | M1, then each milestone |
| N8 | Regression tests | Each feature has a depthmapX comparison test and a reference test; CI runs the Python tests | M1 |
| N9 | Interoperability | CSV and GeoJSON output; DXF input | M3 |
| N10 | Portability | Linux (x86-64), and Windows through WSL2. These are the platforms of Rattle | M1 |
| N11 | Documentation | README with the formulas, the sources, a worked example and a Korean note; SPEC.md for each version | each milestone |
| N12 | Release | Each version tag has a release with the binary and its SHA-256; the project becomes public only when the owner decides | M1 |

## 5. After v1.0

### P1 — Public release

Only when the owner decides. Check the README, the license, the sources and the status table first.

## 6. Sources to find and read

Each source must be read before its feature is specified. These items are not yet found or not yet read:

- Hillier, B. and Hanson, J. (1984). *The Social Logic of Space* (RA, RRA, control). Book; not open access.
- The pages 354–355 of Teklenburg et al. (1993) (integration score I).
- A primary source for controllability, visual entropy and the visual measures of Depthmap.
- Primary sources for angular analysis, axial and segment analysis, and agent analysis.

## 7. Risks

| Risk | Effect | Action |
|---|---|---|
| The Rattle compiler takes hours to build, and the cloud container is temporary | Lost work | Keep the compiler in a GitHub release with its SHA-256 |
| Rattle is a research preview and is not maintained | A bug in Rattle can stop a milestone | Keep the Python reference; record each workaround |
| Proofs of floating-point geometry are difficult | M3–M6 can take much longer | Use exact integer geometry where possible; prove "no NaN" at minimum |
| A primary source is not available | A measure cannot be specified | Do not guess a formula; leave the measure out and record why |
| depthmapX uses a different rule for an edge case | Comparison fails | Record the rule from the paper in SPEC.md and explain the difference |
