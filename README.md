# spacedepth

*Verified space syntax depth analysis, written in [Rattle](https://github.com/anthropics/rattle).*

> [!NOTE]
> This is a personal project. It is not affiliated with Anthropic or with the depthmapX project.
> Rattle is a research preview that is not maintained and is not for production use, so spacedepth is an experiment too.

spacedepth does visibility graph analysis (VGA) in space syntax, from a DXF plan to a map of values:
how deep or shallow each place in a building is, seen from all the other places, how much each place sees and
controls, and how far away it is in metres and in turns.
The core is written in Rattle, and its contracts are proved by the compiler, not only tested.

- [What it does](#what-it-does)
- [How it is used](#how-it-is-used)
- [Where it can be useful](#where-it-can-be-useful)
- [The measures](#the-measures)
- [What the papers say](#what-the-papers-say)
- [A worked example](#a-worked-example)
- [Why Rattle](#why-rattle)
- [Agreement with depthmapX](#agreement-with-depthmapx)
- [Status](#status)
- [한국어 메모](#한국어-메모)

![Integration [HH] on the example plan, made by spacedepth from the DXF alone](docs/floor_vga.svg)

*Visibility graph analysis of [`examples/floor.dxf`](examples/floor.dxf), grid 0.25 m: Integration [HH] of each cell. The
visibility graph and every value were made by spacedepth from the DXF file alone. Bright cells are the most integrated (the
corridor, near the doors); dark cells are the most segregated (the far corners of the rooms).*

![The fewest-line axial map of the example plan](docs/floor_axial.svg)

*Axial analysis of the same plan: the fewest-line map (13 of the 131 lines of the all-line map), coloured by Integration [HH].
depthmapX 0.10.0 gives the same cells, the same all-line map and the same values on this plan.*

## What it does

**Input.** One of two:

- **A DXF plan** (`plan` mode): the walls, a grid spacing and a point in the open space. spacedepth lays the grid,
  fills the open space from the point and joins each pair of cells that can see each other (section 4.2 of [SPEC.md](docs/SPEC.md)).
- **A visibility graph** that you already have: the vertex count on the first line, then one edge `a b` on each line.

**Output.** One CSV row for each cell (in plan mode, first the cell centre `x`, `y`):

| Column | Meaning |
|---|---|
| `node_count` | $k$: the cells that this cell can reach, itself included |
| `total_depth` | $TD$: the sum of the step depths to those cells |
| `mean_depth` | $MD$: total depth over $k - 1$ (Hillier and Hanson) |
| `mean_shortest_path` | $L$: total depth over $k$ (Turner et al.) |
| `ra` | Relative asymmetry |
| `rra` | Real relative asymmetry |
| `integration_hh` | Integration [HH], $1 / RRA$ |
| `connectivity` | $k_i$: the cells that this cell sees (neighbourhood size) |
| `clustering_coefficient` | $C_i$: how many of those cells also see each other |
| `control`, `controllability` | Local measures of how much a cell dominates its neighbours |
| `step_depth` | With `--sources`: the step depth from the nearest selected cell |
| `metric_…`, `point_…_moment` | With `--metric`: shortest metric paths, straight-line distance, point moments |
| `angular_…` | With `--angular` or `--angular-exact`: the least total turn to the other cells |

A cell where a measure is not defined (for example, integration where $RA = 0$) gets an empty value, never a division by zero.

**Guarantees, once the proofs are complete** (see [Status](#status) for what is proved now):

- Each depth is the shortest-path distance in the graph.
- Total depth, node count, mean depth, $L$ and $RA$ are exact fractions, equal to their definitions.
- No division by zero, no integer overflow, no out-of-bounds access, no panic, and every function stops.
- A malformed input file gives an error and no partial output (tested, not proved: the parsing code has no contract).

**Not there yet.** Teklenburg's integration score and entropy (their primary sources were not read), isovist polygon
measures, segment maps, agents, and a GUI. The project stops at v0.5: visibility graph analysis and axial analysis.

## How it is used

A typical run, from a plan to a map of values:

1. **Draw or export the plan** as a DXF file: walls and other things that block the view.
2. **Choose a grid and a seed point.** For example, one cell every 0.5 m, and a point in the open space.
3. **Run spacedepth** in plan mode. It makes the visibility graph from the DXF and writes one row of measures for each cell
   (and, with `--geojson`, a map file for QGIS).
4. **Colour the plan** by one measure, usually Integration [HH]: well-connected cells in warm colours, deep and secluded cells in cool ones.
5. **Read the map against the design question.** Integration shows the places that are easy to reach and see from everywhere;
   mean depth shows how many changes of view a place needs from the rest.

Space syntax measures the *configuration* of a space, not people. Studies report that integration often goes together with
how many people move through or stay in a place: Turner et al. (2001) found "some quantitative correspondence" between mean
shortest path length and room occupancy in the Tate Gallery. Such results are correlations; they do not predict what one person does.

## Where it can be useful

- **Architecture schools and studios**: compare design options for a floor plan, find hidden or isolated rooms, and teach space syntax
  with a small tool whose formulas are written out and checked.
- **Game level design**: check a top-down map for chokepoints, dead ends and places that a player sees from far away, before playtests.
- **Landscape and urban design**: study parks, plazas and campuses, where open ground makes visibility more important than corridors.
- **Research**: a reference whose values are proved to equal their definitions, to check other tools or to compare papers.

## The measures

For a cell $v$, let $d(v, u)$ be the least number of edges on a path from $v$ to $u$ (one edge is one "line of sight"),
and let $R(v)$ be the set of cells that $v$ can reach, $v$ included.

**Node count and total depth**

$$k = |R(v)| \qquad TD = \sum_{u \in R(v)} d(v, u)$$

**Mean depth** — Teklenburg et al. (1993), equation (1)

$$MD = \frac{TD}{k - 1}$$

**Mean shortest path length** — Turner et al. (2001), p. 114

$$L = \frac{1}{|V|} \sum_{v_j \in V} d_{ij} \quad\Longrightarrow\quad L = \frac{TD}{k}$$

Turner et al. divide by the number of all vertices and count the zero distance of the cell to itself.
spacedepth uses the reached component, so $|V|$ becomes $k$. Thus $L = MD \cdot (k-1)/k$.

**Relative asymmetry** — Teklenburg et al. (1993), equations (2)–(5), after Hillier and Hanson (1984)

$$RA = \frac{2\,(MD - 1)}{k - 2}$$

$RA$ puts $MD$ on a scale from its least possible value to its greatest. The least is $MD = 1$: the cell sees all the others.
The greatest is $MD = k/2$: the cells form one line that starts at $v$, so $TD = \sum_{n=1}^{k-1} n = k(k-1)/2$.
Thus $RA = 0$ is the most integrated position and $RA = 1$ the least.

**Diamond value** — Teklenburg et al. (1993), equation (6), from Krüger (1989)

$$D_k = \frac{2\left\lbrace k\left[\log_2\left(\frac{k+2}{3}\right) - 1\right] + 1\right\rbrace}{(k-1)(k-2)}$$

$D_k$ is the $RA$ of the root of Hillier and Hanson's standardised "diamond" graph with $k$ nodes:
$n$ nodes at the middle level, $n/2$ at the levels next to it, $n/4$ at the next, and so on to one node at each end.

**Real relative asymmetry and integration** — Teklenburg et al. (1993), equation (7)

$$RRA = \frac{RA}{D_k} \qquad \text{Integration [HH]} = \frac{1}{RRA}$$

$RRA$ removes most of the effect of the size $k$, so systems of different size can be compared.
The reciprocal is the convention of depthmapX, so that a larger value means a more integrated cell.

**Exact and float parts.** $TD$, $k$, $MD$, $L$ and $RA$ are fractions of integers, and spacedepth computes them exactly:

$$RA = \frac{2\,\bigl(TD - (k - 1)\bigr)}{(k - 1)(k - 2)}$$

$D_k$ contains a logarithm, so $D_k$, $RRA$ and integration are computed in floating point. There the proof shows only that no value is NaN.

**Local measures** — Turner et al. (2001), pp. 109–110; Turner (2004), p. 16

Let $N_i$ be the cells that $v_i$ sees, without $v_i$ itself, and $k_i = |N_i|$ its connectivity.

$$C_i = \frac{\lvert\lbrace (j, l) : v_j, v_l \in N_i,\ e_{jl} \in E \rbrace\rvert}{k_i (k_i - 1)} \qquad
\text{control}_i = \sum_{v_j \in N_i} \frac{1}{k_j} \qquad
\text{controllability}_i = \frac{\lvert\lbrace u : 1 \le d(v_i, u) \le 2 \rbrace\rvert}{k_i}$$

In $C_i$ each line of sight between two neighbours counts twice, as $(j, l)$ and $(l, j)$, because the divisor counts
ordered pairs. Controllability follows the handbook, not depthmapX (see the box under [Status](#status)).

**Radius and step depth from a set**

$$TD_r = \sum_{u : d(v, u) \le r} d(v, u) \qquad k_r = \lvert\lbrace u : d(v, u) \le r \rbrace\rvert \qquad d(S, u) = \min_{s \in S} d(s, u)$$

$TD_r$ and $k_r$ give the radius-$r$ versions of all the measures above (Turner 2004, p. 15); radius $n$ is the global one.
$d(S, u)$ is the step depth from the nearest cell of a selected set $S$ (Turner 2004, p. 12).

**Metric measures** — Turner (2004), pp. 13–14 and 18

Each line of sight costs its length $\lVert p_u - p_w \rVert$. With $\delta(v, u)$ the shortest such path through the visibility graph:

$$\text{metric mean shortest path} = \frac{1}{k-1} \sum_{u \ne v} \delta(v, u) \qquad
\text{metric mean straight line} = \frac{1}{k-1} \sum_{u \ne v} \lVert p_v - p_u \rVert$$

$$\text{point first moment} = \sum_{u \in N_v} \lVert p_v - p_u \rVert \qquad \text{point second moment} = \sum_{u \in N_v} \lVert p_v - p_u \rVert^2$$

**Angular measures** — Turner (2000), section 5; Turner (2004), p. 26

A path is a chain of lines of sight. A turn from direction $a$ to direction $b$ costs $\theta(a, b) / 90^\circ$, where
$\theta \in [0^\circ, 180^\circ]$ is the angle between them; the first line of sight is free. With $A(v, u)$ the least total turn
from $v$ to $u$:

$$T_v = \sum_{u \ne v} A(v, u) \qquad \text{angular mean depth} = \frac{T_v}{k - 1}$$

`--angular-exact` computes $A(v, u)$ as defined. `--angular` follows the best arrival at each cell only; it gives the turn of a
real path, so its value is never below the exact one (within 3 % on the test plans, with the same ranking).

**Axial maps** — Turner, Penn and Hillier (2005); Turner (2007), section 3.3

An axial line joins two corners of the plan that see each other, and goes on past a corner that it can pass. The axial
graph has one vertex for each line and an edge where two lines meet; all the measures above then apply to the lines.
*Choice* counts how often a line lies on the shortest journeys between two other lines:

$$\text{choice}(x) = \sum_{i}\sum_{j} \sigma(i, x, j) \qquad \text{choice}_{norm}(x) = \frac{\text{choice}(x)}{(n-1)(n-2)} \qquad i \ne x \ne j$$

where $\sigma(i, x, j)$ is the share of the shortest paths from $i$ to $j$ that pass through $x$ (1 if there is only one path).

[docs/SPEC.md](docs/SPEC.md) states each measure with its conditions ($k \ge 2$ for $MD$, $k \ge 3$ for $RA$, and so on).

## What the papers say

**Turner, Doxa, O'Sullivan and Penn (2001), *From isovists to visibility graphs*.**
An isovist is the area that a person can see from one point. Instead of studying isovists one at a time, the paper puts
isovist-generating points on a grid over the whole plan and joins two points with an edge when they can see each other.
The result is a *visibility graph* of the space, and the methods of graph theory then apply to every location, not only to rooms
or corridors. The paper proposes three measures for each vertex:

- *Neighbourhood size*: the number of visible points, in proportion to the area of the isovist.
- *Clustering coefficient*: the share of pairs of visible points that also see each other. It is high in convex spaces and low where
  the view breaks up, which may relate to decision points while moving.
- *Mean shortest path length*: the average number of steps of view to every other point, which "extends the Hillier and Hanson
  method to (near) continuous space".

The authors analyse the Barcelona Pavilion and the Tate Gallery, and find some correspondence between mean shortest path length and
how many visitors occupy each room. This paper introduced visibility graph analysis, which the Depthmap software implements.

**Teklenburg, Timmermans and van Wagenberg (1993), *Space syntax: standardised integration measures and some simulations*.**
Integration values grow with the size of the system, so the values of two towns of different size cannot be compared directly.
The paper reviews how to standardise them: $RA$ (Hillier and Hanson), $RRA$ with the diamond value $D_k$ (Hillier and Hanson,
with Krüger's estimate), Krüger's grid-based measure $A^G$, and the authors' own *integration score* $I$, which compares total depth
with that of a complete bipartite "axial grid". Simulations on graphs of up to 703 nodes show that mean $RRA$ still depends strongly on
size, and that mean $I$ does not.

spacedepth takes its formulas for $TD$, $MD$, $RA$, $D_k$ and $RRA$ from Teklenburg et al., and the visibility graph and $L$ from
Turner et al. Hillier and Hanson (1984) and Krüger (1989) are the original sources of $RA$, $RRA$ and $D_k$; they are cited here through
Teklenburg et al., and were not read directly.

## A worked example

A line of four cells, where each cell sees only its neighbours (`0 — 1 — 2 — 3`):

| Cell | Depths to 0, 1, 2, 3 | $k$ | $TD$ | $MD$ | $L$ | $RA$ | $RRA$ | Integration [HH] |
|---|---|---|---|---|---|---|---|---|
| 0 | 0, 1, 2, 3 | 4 | 6 | 2 | 1.5 | 1 | 3 | 0.333 |
| 1 | 1, 0, 1, 2 | 4 | 4 | 4/3 | 1 | 1/3 | 1 | 1 |

Here $D_4 = 2\lbrace 4[\log_2 2 - 1] + 1\rbrace/(3 \cdot 2) = 1/3$. The end cell is a line in itself, so $RA = 1$, the deepest possible value.

A star of five cells, where the centre sees the four others and they see only the centre:

| Cell | $k$ | $TD$ | $MD$ | $RA$ | Integration [HH] |
|---|---|---|---|---|---|
| centre | 5 | 4 | 1 | 0 | *empty*: $1/RRA$ divides by zero |
| leaf | 5 | 7 | 1.75 | 0.5 | 0.704 |

Both tables come from `reference/spacedepth_ref.py`.

## Why Rattle

Space syntax tools compute one number for each cell of a grid that can have a million cells, and a quiet error in a formula
or a division by zero is easy to miss. Rattle lets the code carry its definition:

- The exact part is computed as integers and fractions, and each function is proved to return the value that the specification defines.
- Each division is proved to have a non-zero divisor, and each function is proved to stop without a panic.
- The breadth-first search is proved to return a *breadth-first labelling*: the source has depth 0, the depths at the two ends of an edge
  differ by at most one, and every other reached cell has a neighbour one step shallower.
  A separate lemma ([lemmas-standalone](lemmas-standalone/src/Lib.antt)) proves that such a labelling is the shortest-path distance,
  and that a cell with no label has no path from the source.

Rattle was also interesting in itself, which is the other reason for this project:

- It reads like Rust, but each function can carry a contract, and the contracts and proofs are written in AnTT, a proof assistant.
- Its proofs are meant to reach down to the bytes of the executable on a formal model of x86 and Linux, through a verified compiler backend.
- It is designed for proofs written with the help of AI models, which makes a small, well-defined numeric core a good first test.
- It is a research preview: the compiler takes hours to build, the library is incomplete, and the Rattle README lists known holes.
  spacedepth is a way to find out how far a small real project can go with it today.

## Clean-room approach

spacedepth is written from the papers, not from the code of other space syntax software.
depthmapX is used only as a black box: its command line makes the graph and the reference values, and the comparison
uses only its CSV exports. No depthmapX source code is read or copied. The only depthmapX files read are its README,
`docs/commandline.md`, its CMake files (to build it) and its regression-test configurations (for the test plans' grid
sizes and fill points).

## Agreement with depthmapX

The Rattle program (`bazel-bin/cli/spacedepth_cli`) on three plans from depthmapX 0.10.0's test data:

| Plan | Cells | Node count | Mean depth | Integration [HH] |
|---|---|---|---|---|
| `gallery.dxf`, grid 0.04, no merge links | 4332 | equal on every cell | max rel. diff. 6.9 × 10⁻⁸ | 6.5 × 10⁻⁸ |
| `gallery.dxf`, grid 0.03 | 7643 | equal on every cell | 7.1 × 10⁻⁸ | 6.7 × 10⁻⁸ |
| `rect1x1.graph`, grid 0.02 | 2401 | equal on every cell | 0 | 0 |

depthmapX writes these values with 8 significant digits, which explains the small differences.
Connectivity and clustering coefficient also agree on both gallery grids; control agrees within 1.5 × 10⁻⁶,
because depthmapX sums it in single precision. Controllability does not agree, on purpose (see [Status](#status)).
Speed and memory: [docs/BENCHMARK.md](docs/BENCHMARK.md).

## Status

Complete at v0.5: visibility graph analysis (M1–M4) and axial analysis (M5). No version is released yet. The project stops here; segment maps and agents (M6–M7) are not planned. The milestones are in [docs/ROADMAP.md](docs/ROADMAP.md).

| Part | State |
|---|---|
| Specification ([docs/SPEC.md](docs/SPEC.md)) | Written. Formulas checked against the primary sources. |
| Reference implementation in Python | Done. Agrees with depthmapX 0.10.0. |
| Lemma: a breadth-first labelling is the shortest-path distance | Proved in AnTT. |
| Library core (totals, exact MD, L, RA) | Proved: `bazel build //spacedepth` passes, and a wrong body makes it fail. |
| `Graph` type (C5) | Proved: a `Graph` can only be made in CSR form (`from_csr`, `from_edges`), and every method relies on that without checking again. |
| CSR graph check (C5: `is_csr`) | Proved. |
| Rattle breadth-first search (`depths`) | Proved: no out-of-bounds index, no overflow, it always ends, and each depth is the shortest-path distance (C2). |
| Float layer (D_k, RRA, Integration [HH]) | Proved to never give a NaN. Accuracy checked by tests. |
| Benchmark driver (`bench/`), reads CSR, prints all measures | Works. Its I/O code is not proved. |
| Step depth from a set of cells (M2, F4) | Proved: the depth of each cell is the length of a shortest walk from the nearest source. Agrees with depthmapX's STEPDEPTH on every cell of the gallery plan. CLI: `--sources A,B,...`. |
| Neighbourhood size, clustering coefficient, control (M2) | In the CLI; agree with depthmapX on every cell of the gallery plan (control within 1.2e-6, because depthmapX sums in single precision). Radius-limited TD and k are proved, and radius n is proved equal to the global measures. Controllability follows the definition of Turner's Depthmap 4 handbook, not depthmapX (see below). |
| Graph from a DXF plan (M3, `plan/`) | Works: grid, flood fill and exact visibility give the same cells and edges as depthmapX on the three test plans. Proved memory-safe and free of overflow. From DXF to measures it is faster than depthmapX (3.5 s against 11.7 s on gallery), but its graph-making step alone is still about 6 times slower. Merge links (`--merge FILE`) work and agree with depthmapX. `--geojson FILE` writes the cells as polygons for QGIS. |
| Metric analysis (M4, `--metric`) | Exact shortest metric paths (Dijkstra on integer nano-unit lengths), mean straight-line distance, point moments. The moments agree with depthmapX; depthmapX's shortest paths are up to 0.4 % longer than the true ones (SPEC.md, notes 8–9). Faster than depthmapX (18 s against 37 s on gallery, visual analysis included). |
| Angular analysis (M4, `--angular`, `--angular-exact`) | Two methods: the exact least total turn of Turner (2000), and a fast approximation that is never below it (within 3 % on turns, 1.75 % on gallery; same ranking). The approximation takes 29.5 s on gallery against depthmapX's 60 s. |
| Axial analysis (M5, `axial`, `axial-drawn`) | The all-line map of Penn et al. (1997), as Turner, Penn and Hillier (2005) state it, from a closed DXF plan, with exact integer geometry; or a hand-drawn axial map read from a DXF. Global and radius-3 measures on the axial graph. On gallery, rooms and turns the lines and all measures agree with depthmapX (1874 lines on gallery in 0.9 s). On the hand-drawn Barnsbury map, 2195 of 2204 connections agree; the other 9 are junctions where a line end misses or crosses another line by less than 10⁻⁹ units, below the precision of the input. `--fewest` reduces the all-line map to a fewest-line map by subset elimination with the surveillance condition, read literally from the paper (41 lines on gallery; depthmapX keeps 46, see SPEC.md, note 14). Choice (betweenness) follows Turner (2007) and splits the flow between equal shortest paths; depthmapX takes one path per pair, so the values differ where paths tie (SPEC.md, note 15). |
| Command-line tool (`cli/`): edge list in, CSV out | Works; agrees with depthmapX on the three test plans. Its own code (parsing, building the CSR arrays, writing the file) is proved memory-safe, with no contracts. |
| Speed and memory against depthmapX | First measurement on three plans: same results as depthmapX, 1.5 to 5.8 times faster, more memory in the driver. Not yet a like-for-like test. See [docs/BENCHMARK.md](docs/BENCHMARK.md). |

What is proved, what is not, and what you must trust: [docs/VERIFICATION.md](docs/VERIFICATION.md).

> [!IMPORTANT]
> **Controllability follows the Depthmap 4 handbook, not depthmapX.** spacedepth computes
> controllability as Turner (2004, p. 16) defines it: the number of nodes up to radius 2 divided by the
> connectivity, both without the node itself. depthmapX's "Visual Controllability" is a different
> number (roughly the reciprocal), so the two do not agree on this column. See [SPEC.md, note 5](docs/SPEC.md).

## Layout

| Path | Contents |
|---|---|
| `docs/SPEC.md` | The specification, in ASD-STE100 Simplified Technical English |
| `docs/ROADMAP.md` | Milestones: functional features, then non-functional requirements |
| `spacedepth/` | The library crate: `src/` code and contracts, `specs/` definitions, `proofs/` proofs |
| `plan/` | `spacedepth_plan`: from a DXF plan to a visibility graph (M3) |
| `cli/` | The command-line tool, `spacedepth_cli`, built on the library |
| `lemmas-standalone/` | AnTT lemmas that do not need the Rattle compiler |
| `reference/` | The Python reference implementation |
| `tools/` | Scripts that make depthmapX reference data, compare results and draw maps |
| `examples/` | An example plan (`floor.dxf`) and the script that draws it |
| `docs/PORTING.md` | Notes for a port to Rust: what was tested, and what to change |

GitHub's language bar shows the Rattle files as Rust, because GitHub does not know Rattle and Rattle follows Rust's syntax
(see `.gitattributes`). The AnTT proof files are not counted.

## Building

**Platforms.** Rattle builds and runs only on x86-64 Linux, so the spacedepth program does too.
Its proofs are about how the executable behaves on a formal model of x86 and Linux, so the platform is part of what is proved.

- **Linux (x86-64)**: supported.
- **Windows**: use [WSL2](https://learn.microsoft.com/windows/wsl/install) and follow the Linux steps inside it.
- **macOS**: not supported. A Linux virtual machine or container on an x86-64 Mac may work, but it is not tested.

The Python reference implementation runs on any platform with Python 3, but it is not the verified program.

spacedepth needs a checkout of Rattle and its compiler, which is built from source (several hours).
`MODULE.bazel` expects the checkout at `../rattle/rattle`; change the path for yours.

```sh
bazel build //...                                          # build everything and check every proof
bazel-bin/cli/spacedepth_cli edges.txt out.csv                 # the measures of each vertex
python3 tools/compare.py out.csv data.csv                  # compare with a depthmapX export
python3 reference/spacedepth_ref.py edges.txt ref.csv      # the Python reference implementation
```

From a plan, without depthmapX (M3):

```sh
bazel-bin/cli/spacedepth_cli plan gallery.dxf 0.04 3.1 5.6 out.csv   # DXF, grid spacing, seed point
```

The output then starts with the columns `x` and `y` of each cell centre. `--geojson OUT` also writes each cell as a
square polygon with its measures, for QGIS; `python3 tools/svg_map.py OUT.geojson PLAN.dxf integration_hh map.svg`
draws a map like the one at the top. `--merge LINKS` reads merge links (lines of
`x1 y1 x2 y2`, as depthmapX writes them): each linked pair counts as one place for the global measures (Turner 2004, p. 31).

Try it on the example plan (the figures above):

```sh
bazel-bin/cli/spacedepth_cli plan examples/floor.dxf 0.25 10 6 cells.csv --geojson cells.geojson
bazel-bin/cli/spacedepth_cli axial examples/floor.dxf 10 6 lines.csv --fewest --geojson lines.geojson
python3 tools/svg_map.py cells.geojson examples/floor.dxf integration_hh cells.svg
```

**Drawing a plan.** Draw walls with a thickness, as closed shapes (as in `examples/make_floor.py`), or join every wall end
to another wall. The visibility graph works with any lines, but the all-line axial map takes away each wall end that no other
wall touches (the "loose ends" of Turner 2004, p. 23), and a free-standing single-line wall then disappears from the
axial analysis. depthmapX has the same rule.

Axial maps (M5):

```sh
bazel-bin/cli/spacedepth_cli axial gallery.dxf 3 5 lines.csv --geojson lines.geojson   # all-line map from a closed plan
bazel-bin/cli/spacedepth_cli axial gallery.dxf 3 5 fewest.csv --fewest                  # fewest-line map (subset elimination)
bazel-bin/cli/spacedepth_cli axial-drawn map.dxf lines.csv                             # each line of the DXF is an axial line
```

Each row is one axial line: its ends `x1,y1,x2,y2`, `line_length`, the measures of the table above on the axial graph,
and the same measures within radius 3 (`--radius R` to change it): `node_count_r3`, `total_depth_r3`, `mean_depth_r3`,
`ra_r3`, `rra_r3`, `integration_hh_r3`; and `choice`, `choice_norm` (see [The measures](#the-measures)).

`edges.txt` holds the vertex count n, then one undirected edge `a b` per line (0 ≤ a, b < n).
`tools/convert_depthmapx.py` makes it from a depthmapX point-map export.
The exit status is 0 for success, 2 for bad input and 1 for other errors. A failed run writes no
output file and leaves an old one as it was.

## Using the library

spacedepth is a Rattle library first; the command-line tool is a thin layer over it. In another Rattle crate:

```rust
// BUILD.bazel: deps = ["//spacedepth", "@rattle//library/std"]
let graph = spacedepth::Graph::from_edges(4, &[0, 1, 1, 2, 2, 3])?; // a path of 4 vertices
let rows = graph.analyse();                                       // one Measures for each vertex
let end = rows[0];                                                // node_count 4, total_depth 6
let depth = graph.depths(1)?;                                     // [1, 0, 1, 2]
```

| API | What it gives |
|---|---|
| `Graph::from_edges(n, edges)`, `Graph::from_csr(offsets, targets)` | A graph, or `None` for bad input. The shape is proved once, here. |
| `Graph::depths(v)`, `Graph::depths_from(sources)` | The step depth of each vertex from `v`, or from the nearest source: the shortest-path distance (proved), or `UNREACHED`. |
| `Graph::measures(v, mark)`, `Graph::analyse()` | `Measures`: node count, TD, MD, L, RA, RRA, Integration [HH], connectivity, clustering coefficient, control, controllability. |
| `totals`, `totals_within`, `mean_depth`, `relative_asymmetry`, `diamond`, … | The proved building blocks, for your own measures. |

## 한국어 메모

- **무엇인가요?** 공간구문론(space syntax)의 가시성 그래프 분석(VGA) 도구입니다. DXF 평면을 격자로 나누고, 각 칸이
  다른 모든 칸에서 시선 몇 단계 만에 닿는지 계산해 깊이·평균 깊이·통합도를 냅니다. 연결도, 군집 계수, 통제도 같은
  국소 지표와 미터 거리, 회전각(각도) 분석도 지원합니다.
- **왜 Rattle인가요?** 계산 핵심이 정의대로 값을 낸다는 것을 컴파일러가 증명하게 하려고 썼습니다.
  0으로 나누기, 오버플로, 범위 밖 접근이 없음도 증명 대상입니다. Rattle 자체가 흥미로운 연구용 언어라는 점도 이유입니다.
- **수식의 출처는?** Turner 외(2001)와 Teklenburg 외(1993)의 원문을 직접 읽고 식 번호까지 대조했습니다.
  depthmapX의 소스 코드는 보지 않았고, 결과 비교에만 썼습니다.
- **지금 쓸 수 있나요?** 아직 개발 중입니다. Python 참조 구현은 동작하며 depthmapX와 결과가 일치합니다.
  controllability는 depthmapX가 아니라 Turner의 Depthmap 4 핸드북(2004) 정의를 따릅니다(반경 2 이내 셀 수 ÷ 연결도, 자기 자신 제외). 그래서 이 값은 depthmapX와 다릅니다. DXF에서 가시성 그래프를 직접 만들며, 세 시험 평면에서 depthmapX와 같은 셀·간선·지표를 냅니다. 너비 우선 탐색(최단 거리)과 소수 계산 단계(NaN 없음)는 증명되었습니다. 각도 분석은 정의 그대로인 정확 방식(`--angular-exact`)과 빠른 근사(`--angular`, 정확값보다 작지 않고 오차 3% 이내)를 함께 제공합니다. 닫힌 DXF 평면에서 전체 선(all-line) 축선 지도를 만들고(`axial`), 손으로 그린 축선 지도도 읽어(`axial-drawn`) 전역·반경 3 지표를 냅니다. choice(최단 경로 매개 중심성)는 Turner(2007) 정의를 따르며, 동률인 최단 경로에는 흐름을 나눕니다. `--fewest`는 논문 문장대로 부분집합 제거와 감시 조건을 적용해 최소 선(fewest-line) 지도를 만듭니다(위상 고리 조건은 정의가 불충분해 넣지 않았고, 그래서 depthmapX와 결과가 다릅니다). 이 프로젝트는 v0.5(VGA와 축선 분석)에서 마무리합니다. 진행 상황은 [Status](#status) 표에, 전체 일정은 [docs/ROADMAP.md](docs/ROADMAP.md)에 있습니다.
- **윈도우에서도 되나요?** Rattle은 x86-64 리눅스 전용이라, 윈도우에서는 [WSL2](https://learn.microsoft.com/ko-kr/windows/wsl/install) 안에서 리눅스 절차대로 사용하세요.
  증명이 리눅스와 x86의 형식 모델 위에서 이루어지기 때문에 생기는 제약입니다.
- **어디에 쓸 수 있나요?** 건축 설계 수업과 스튜디오의 대안 비교, 게임 레벨 디자인의 동선·병목 점검, 조경과 광장 설계에 쓸 여지가 있습니다.
  다만 공간의 구조를 재는 도구이지, 사람 한 명의 행동을 예측하는 도구는 아닙니다.

## References

- Turner, A., Doxa, M., O'Sullivan, D. and Penn, A. (2001). From isovists to visibility graphs: a methodology for the
  analysis of architectural space. *Environment and Planning B: Planning and Design*, 28(1), 103–121.
  [doi:10.1068/b2684](https://doi.org/10.1068/b2684)
- Teklenburg, J. A. F., Timmermans, H. J. P. and van Wagenberg, A. F. (1993). Space syntax: standardised integration
  measures and some simulations. *Environment and Planning B: Planning and Design*, 20(3), 347–357.
  [doi:10.1068/b200347](https://doi.org/10.1068/b200347)
- Hillier, B. and Hanson, J. (1984). *The Social Logic of Space*. Cambridge University Press. (Cited through Teklenburg et al.)
- Turner, A. (2004). *Depthmap 4 — A Researcher's Handbook*. Bartlett School of Graduate Studies, UCL, London.
  [UCL Discovery](https://discovery.ucl.ac.uk/id/eprint/2651/) (draft without appendices). Source for control,
  controllability and radius.
- Turner, A. (2000). Angular analysis: a method for the quantification of space. CASA Working Paper 23, Centre for
  Advanced Spatial Analysis, UCL, London. Source for the angular measures.
- Turner, A., Penn, A. and Hillier, B. (2005). An algorithmic definition of the axial map. *Environment and Planning B:
  Planning and Design*, 32(3), 425–444. [doi:10.1068/b31097](https://doi.org/10.1068/b31097). Source for the axial map (M5).
- Turner, A. (2007). From axial to road-centre lines: a new representation for space syntax and a new model of route choice
  for transport network analysis. *Environment and Planning B: Planning and Design*, 34(3), 539–555.
  [doi:10.1068/b32067](https://doi.org/10.1068/b32067). Open copy: [UCL Discovery](https://discovery.ucl.ac.uk/id/eprint/2092). Source for choice.
- Krüger, M. J. T. (1989). On node and axial grid maps, distance measures and related topics. Paper for the European Conference
  on the Representation and Management of Urban Change, Cambridge. (Cited through Teklenburg et al.)

## License

Copyright 2026 ReuHomi. Licensed under the [Apache License 2.0](LICENSE).
