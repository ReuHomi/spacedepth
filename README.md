# spacedepth

*Verified space syntax depth analysis, written in [Rattle](https://github.com/anthropics/rattle).*

> [!NOTE]
> This is a personal project. It is not affiliated with Anthropic or with the depthmapX project.
> Rattle is a research preview that is not maintained and is not for production use, so spacedepth is an experiment too.

spacedepth computes the global step-depth measures of visibility graph analysis (VGA) in space syntax:
how deep or shallow each place in a building is, seen from all the other places.
The core is written in Rattle, and its contracts are proved by the compiler, not only tested.

- [What it does](#what-it-does)
- [The measures](#the-measures)
- [What the papers say](#what-the-papers-say)
- [A worked example](#a-worked-example)
- [Why Rattle](#why-rattle)
- [Agreement with depthmapX](#agreement-with-depthmapx)
- [Status](#status)

## What it does

**Input.** A visibility graph: one vertex for each cell of a grid laid over a plan, and one edge for each pair of cells that can
see each other. The file gives the vertex count on its first line, then one edge `a b` on each line.
`tools/make_oracle.sh` makes such a file from a DXF plan with depthmapX.

**Output.** One CSV row for each cell:

| Column | Meaning |
|---|---|
| `node_count` | $k$: the cells that this cell can reach, itself included |
| `total_depth` | $TD$: the sum of the step depths to those cells |
| `mean_depth` | $MD$: total depth over $k - 1$ (Hillier and Hanson) |
| `mean_shortest_path` | $L$: total depth over $k$ (Turner et al.) |
| `ra` | Relative asymmetry |
| `rra` | Real relative asymmetry |
| `integration_hh` | Integration [HH], $1 / RRA$ |

A cell where a measure is not defined (for example, integration where $RA = 0$) gets an empty value, never a division by zero.

**Guarantees, once the proofs are complete** (see [Status](#status) for what is proved now):

- Each depth is the shortest-path distance in the graph.
- Total depth, node count, mean depth, $L$ and $RA$ are exact fractions, equal to their definitions.
- No division by zero, no integer overflow, no out-of-bounds access, no panic, and every function stops.
- A malformed input file gives an error and no partial output.

**Not in v0.1.** Building the visibility graph from a plan (depthmapX does this step for now), merge links, local measures
(neighbourhood size, clustering coefficient), Teklenburg's integration score, metric and angular analysis, axial and segment maps,
agents, and a GUI.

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

$$D_k = \frac{2\left\{k\left[\log_2\left(\frac{k+2}{3}\right) - 1\right] + 1\right\}}{(k-1)(k-2)}$$

$D_k$ is the $RA$ of the root of Hillier and Hanson's standardised "diamond" graph with $k$ nodes:
$n$ nodes at the middle level, $n/2$ at the levels next to it, $n/4$ at the next, and so on to one node at each end.

**Real relative asymmetry and integration** — Teklenburg et al. (1993), equation (7)

$$RRA = \frac{RA}{D_k} \qquad \text{Integration [HH]} = \frac{1}{RRA}$$

$RRA$ removes most of the effect of the size $k$, so systems of different size can be compared.
The reciprocal is the convention of depthmapX, so that a larger value means a more integrated cell.

**Exact and float parts.** $TD$, $k$, $MD$, $L$ and $RA$ are fractions of integers, and spacedepth computes them exactly:

$$RA = \frac{2\,\bigl(TD - (k - 1)\bigr)}{(k - 1)(k - 2)}$$

$D_k$ contains a logarithm, so $D_k$, $RRA$ and integration are computed in floating point. There the proof shows only that no value is NaN.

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

Here $D_4 = 2\{4[\log_2 2 - 1] + 1\}/(3 \cdot 2) = 1/3$. The end cell is a line in itself, so $RA = 1$, the deepest possible value.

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

## Clean-room approach

spacedepth is written from the papers, not from the code of other space syntax software.
depthmapX is used only as a black box: its command line makes the graph and the reference values, and the comparison
uses only its CSV exports. No depthmapX source code is read or copied.

## Agreement with depthmapX

On `testdata/gallery.dxf` from depthmapX 0.10.0 (grid 0.04, no merge links, 4332 cells), the Python reference gives:

| Measure | Result |
|---|---|
| Node count | Equal for every cell |
| Mean depth | Maximum relative difference 7 × 10⁻⁸ |
| Integration [HH] | Maximum relative difference 7 × 10⁻⁸ |

depthmapX stores these values as 32-bit floats, which explains the small difference.
The Rattle program will be compared in the same way, and its speed and memory will be measured against depthmapX.

## Status

Work in progress. v0.1 is not released.

| Part | State |
|---|---|
| Specification ([docs/SPEC.md](docs/SPEC.md)) | Written. Formulas checked against the primary sources. |
| Reference implementation in Python | Done. Agrees with depthmapX 0.10.0. |
| Lemma: a breadth-first labelling is the shortest-path distance | Proved in AnTT. |
| Rattle kernel (totals, exact MD, L, RA) | Written, not yet compiled. |
| Rattle breadth-first search | Draft. |
| Command-line tool, float layer | Not started. |
| Speed and memory against depthmapX | Not measured yet. |

## Layout

| Path | Contents |
|---|---|
| `docs/SPEC.md` | The specification, in ASD-STE100 Simplified Technical English |
| `kernel/` | The Rattle crate: `src/` code and contracts, `specs/` definitions, `proofs/` proofs |
| `lemmas-standalone/` | AnTT lemmas that do not need the Rattle compiler |
| `reference/` | The Python reference implementation |
| `tools/` | Scripts that make depthmapX reference data and compare results |

## Building

spacedepth needs a checkout of Rattle and its compiler, which is built from source (several hours).
`MODULE.bazel` expects the checkout at `../rattle/rattle`; change the path for yours.

```sh
bazel build //kernel                                       # build and prove the Rattle kernel
python3 reference/spacedepth_ref.py edges.txt out.csv      # the reference implementation
python3 tools/compare.py out.csv data.csv                  # compare with a depthmapX export
```

## References

- Turner, A., Doxa, M., O'Sullivan, D. and Penn, A. (2001). From isovists to visibility graphs: a methodology for the
  analysis of architectural space. *Environment and Planning B: Planning and Design*, 28(1), 103–121.
  [doi:10.1068/b2684](https://doi.org/10.1068/b2684)
- Teklenburg, J. A. F., Timmermans, H. J. P. and van Wagenberg, A. F. (1993). Space syntax: standardised integration
  measures and some simulations. *Environment and Planning B: Planning and Design*, 20(3), 347–357.
  [doi:10.1068/b200347](https://doi.org/10.1068/b200347)
- Hillier, B. and Hanson, J. (1984). *The Social Logic of Space*. Cambridge University Press. (Cited through Teklenburg et al.)
- Krüger, M. J. T. (1989). On node and axial grid maps, distance measures and related topics. Paper for the European Conference
  on the Representation and Management of Urban Change, Cambridge. (Cited through Teklenburg et al.)

## License

Copyright 2026 ReuHomi. Licensed under the [Apache License 2.0](LICENSE).
