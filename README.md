# spacedepth

*Space syntax analysis with a proved core, written in [Rattle](https://github.com/anthropics/rattle).*

spacedepth reads a floor plan (DXF) and measures its space: how deep or shallow each place is, seen from all the other places,
how much each place sees, and how far away the others are in steps, in metres and in turns. It does visibility graph analysis
(VGA) and axial analysis, and writes CSV and GeoJSON.

- **From the papers.** Each formula comes from a published paper that was read for this project, and
  [docs/SPEC.md](docs/SPEC.md) gives its source.
- **Proved, not only tested.** The compiler proves that the core returns what the definitions say (step depth is the
  shortest-path distance; total depth, mean depth and $RA$ are exact fractions) and that no code overflows or reads out of bounds.
- **Checked against depthmapX.** The cells, the lines and the measures agree with depthmapX 0.10.0 on its own test plans, and each
  difference is on purpose and explained.

> [!NOTE]
> This is a personal project. It is not affiliated with Anthropic or with the depthmapX project. Rattle is a research preview
> that is not maintained and is not for production use, so spacedepth is an experiment too.

[Quick start](#quick-start) · [What it does](#what-it-does) · [The measures](#the-measures) · [Agreement with depthmapX](#agreement-with-depthmapx) ·
[What is proved](#what-is-proved) · [Limits](#limits) · [Building](#building-from-source) · [Library](#using-the-library) · [한국어](#한국어)

![Integration [HH] on the example plan, made by spacedepth from the DXF alone](docs/floor_vga.svg)

*Visibility graph analysis of [`examples/floor.dxf`](examples/floor.dxf), grid 0.25 m: Integration [HH] of each cell. The
visibility graph and every value were made by spacedepth from the DXF file alone. Bright cells are the most integrated (the
corridor, near the doors); dark cells are the most segregated (the far corners of the rooms).*

![The fewest-line axial map of the example plan](docs/floor_axial.svg)

*Axial analysis of the same plan: the fewest-line map (13 of the 131 lines of the all-line map), coloured by Integration [HH].
depthmapX 0.10.0 gives the same cells, the same all-line map and the same values on this plan.*

## Quick start

Download `spacedepth-v0.5.1-linux-x86_64.tar.gz` from [Releases](https://github.com/ReuHomi/spacedepth/releases). The program is one static file:
it needs nothing else on x86-64 Linux. On Windows, use it in [WSL2](https://learn.microsoft.com/windows/wsl/install).

```sh
tar xzf spacedepth-v0.5.1-linux-x86_64.tar.gz && cd spacedepth-v0.5.1-linux-x86_64

# Visibility graph analysis: plan, grid spacing, a point in the open space, output
./spacedepth_cli plan examples/floor.dxf 0.25 10 6 cells.csv --geojson cells.geojson

# Axial analysis: plan, a point in the open space, output
./spacedepth_cli axial examples/floor.dxf 10 6 lines.csv --fewest --geojson lines.geojson
```

Open the GeoJSON files in QGIS, or draw a map like the ones above with
`python3 tools/svg_map.py cells.geojson examples/floor.dxf integration_hh cells.svg`.
Integration [HH] shows the places that are easy to reach and see from everywhere; mean depth shows how many changes of view a place needs.

## What it does

| Command | Input | One output row for each |
|---|---|---|
| `spacedepth_cli plan PLAN.dxf GRID X Y OUT.csv` | a plan, a grid spacing, a seed point | grid cell that the seed's space holds |
| `spacedepth_cli axial PLAN.dxf X Y OUT.csv` | a closed plan, a seed point | line of the all-line map |
| `spacedepth_cli axial-drawn MAP.dxf OUT.csv` | a hand-drawn axial map | line of the drawing |
| `spacedepth_cli EDGES.txt OUT.csv` | the vertex count, then one edge `a b` on each line | vertex |

| Option | Commands | Meaning |
|---|---|---|
| `--sources A,B,...` | `plan`, edges | add the step depth from the nearest of these vertices (numbers in the column `index`) |
| `--metric` | `plan` | add shortest metric paths, straight-line distances and point moments (not with `--merge`) |
| `--angular`, `--angular-exact` | `plan` | add the least total turn: a fast approximation, or exactly as defined (slow) (not with `--merge`) |
| `--merge LINKS.txt` | `plan` | merge pairs of cells, for example stairs between floors: lines of `x1 y1 x2 y2` |
| `--fewest` | `axial` | reduce the all-line map to the fewest-line map |
| `--radius R` | `axial`, `axial-drawn` | the radius of the local columns (default 3) |
| `--geojson OUT` | all but edges | also write the cells or lines with their measures, for QGIS |

**Columns**

| Column | Meaning |
|---|---|
| `x`, `y`; `x1`…`y2`, `line_length` | the cell centre; the ends and the length of the axial line |
| `node_count` | $k$: the vertices that this one can reach, itself included |
| `total_depth`, `mean_depth` | $TD$, and $MD = TD/(k-1)$ (Hillier and Hanson) |
| `mean_shortest_path` | $L = TD/k$ (Turner et al.) |
| `ra`, `rra`, `integration_hh` | relative asymmetry, real relative asymmetry, and Integration [HH] $= 1/RRA$ |
| `connectivity` | $k_i$: the vertices that this one sees or meets |
| `clustering_coefficient` | $C_i$: the share of pairs of those that also see each other |
| `control`, `controllability` | local measures of how much a place dominates its neighbours |
| `choice`, `choice_norm` | axial: how often the line lies on the shortest journeys between two others |
| `…_rR` | axial: the same measures within radius R |
| `step_depth`, `metric_…`, `point_…`, `angular_…` | see the options |

A measure that is not defined for a vertex (for example, integration where $RA = 0$) is an empty cell. The exit status is 0 for success, 2 for bad
input and 1 for other errors. Notes on the drawing (entities that were not read, a fill that leaves the plan) go to the standard error output.

**Drawing a plan.** Walls are LINE, LWPOLYLINE and POLYLINE entities. Join the walls at the corners, or let them cross. Tiny gaps
make a fill or an axial line leak out. For axial analysis, draw walls with a thickness, as closed shapes (see
[`examples/make_floor.py`](examples/make_floor.py)): the paper's method takes away the loose ends of walls, so a free-standing
single-line wall disappears from the axial map. spacedepth tells you how many pieces it took away.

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

## Agreement with depthmapX

depthmapX is used only as a black box: its command line and its output files. No depthmapX source code was read. (The only files read were its
README, `docs/commandline.md`, its CMake files and its regression-test configurations.)

| Analysis | Compared on | Result |
|---|---|---|
| Visibility graph, global measures | gallery (grids 0.04 and 0.03), rect1x1, the example plan | the same cells and edges; measures within 8 × 10⁻⁸, the precision of its output |
| Connectivity, clustering, control | gallery, both grids | the same; control within 1.5 × 10⁻⁶ (depthmapX sums in single precision) |
| Merge links, step depth | gallery | the same |
| All-line axial map and its measures, radius 3 included | gallery (1874 lines), rooms, turns, the example plan | the same lines; measures within 10⁻⁷ |

The differences, each with its reason:

| Measure | Difference | Why |
|---|---|---|
| Controllability | a different quantity | follows the handbook (Turner 2004, p. 16); depthmapX gives about the reciprocal ([note 5](docs/SPEC.md)) |
| Metric shortest paths | depthmapX is up to 0.4 % longer | spacedepth finds the shortest paths, as the handbook defines them (note 9) |
| Angular mean depth | differs | depthmapX does not document its algorithm; spacedepth follows Turner (2000) (note 10) |
| Fewest-line map | 41 lines against 46 on gallery | spacedepth applies the conditions that the paper states fully (note 14) |
| Choice | differs where shortest paths tie | spacedepth splits the flow between them; depthmapX takes one (note 15) |
| Hand-drawn maps | 9 of 2204 connections on Barnsbury | line ends that miss by less than 10⁻⁹ units (note 13) |
| Seed point near a wall | depthmapX can start behind the wall | spacedepth starts on the side of the seed (section 4.2) |

Speed and memory: [docs/BENCHMARK.md](docs/BENCHMARK.md).

## What is proved

| Part | State |
|---|---|
| Step depth, from one vertex or from a set | **Proved** to be the shortest-path distance; always ends |
| Total depth, node count, $MD$, $L$, $RA$; radius-limited $TD$ and $k$ | **Proved** equal to their definitions, as exact fractions |
| A `Graph` always has a valid shape | **Proved** |
| $D_k$, $RRA$, Integration [HH], control | **Proved** to never be NaN; the accuracy is tested |
| Everything else: DXF, geometry, metric, angular, axial, command line | **Proved** free of overflow and out-of-bounds access; the results are tested |

What the proofs do not cover, and what you must trust: [docs/VERIFICATION.md](docs/VERIFICATION.md).

The regression tests (`python3 tests/run.py`) compare the output with stored files, byte for byte, and check facts that must be true: for example,
that one space gives one axial map however it is drawn, and that the sum of choice is the sum of $d(i, j) - 1$.

**Why Rattle?** A quiet error in a formula is easy to miss in a table of a million cells. Rattle reads like Rust, but a function can carry its
definition as a contract, and the build fails if the code does not meet it. It was also an interesting language to try on a small real project.

## Limits

- **Status:** complete at v0.5 for VGA and axial analysis. Segment maps, agents, isovist polygons and a GUI are not planned
  ([docs/ROADMAP.md](docs/ROADMAP.md)).
- **The drawing.** An axial plan must be closed. Arcs are read as straight lines, and blocks, circles and splines are not read; spacedepth reports both.
- **The fewest-line map** does not apply the topological-ring condition, which the paper does not define fully (note 14).
- **Left out because no primary source could be read:** Teklenburg's integration score, entropy, radius-limited choice.
- **Size.** The visibility graph tests each pair of cells against the walls. A few thousand cells take seconds; much finer grids take much longer.
- **It measures space, not people.** Turner et al. (2001) found "some quantitative correspondence" between mean shortest path length and room occupancy in the
  Tate Gallery. Such results are correlations.

It can be useful in architecture schools and studios (compare options for a plan), in game level design (chokepoints, dead ends, places
seen from far away), in landscape design, and in research as a reference with written-out definitions.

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

## Building from source

Rattle builds and runs only on x86-64 Linux (on Windows, in WSL2; macOS is not supported). You need a checkout of Rattle and its compiler, which is
built from source and takes several hours. `MODULE.bazel` expects the checkout at `../rattle/rattle`; change the path for yours.

```sh
bazel build //...                                        # build everything and check every proof
python3 tests/run.py                                     # the regression tests
bazel-bin/cli/spacedepth_cli edges.txt out.csv           # the program
python3 reference/spacedepth_ref.py edges.txt ref.csv    # the Python reference implementation
python3 tools/compare.py out.csv data.csv                # compare with a depthmapX export
```

| Path | Contents |
|---|---|
| `spacedepth/` | the library: `src/` code and contracts, `specs/` definitions, `proofs/` proofs |
| `plan/` | `spacedepth_plan`: DXF, visibility graph, metric, angular and axial analysis |
| `cli/`, `bench/` | the command-line tool; the benchmark driver |
| `tests/` | regression tests, their plans and expected outputs |
| `docs/` | [SPEC](docs/SPEC.md), [VERIFICATION](docs/VERIFICATION.md), [ROADMAP](docs/ROADMAP.md), [BENCHMARK](docs/BENCHMARK.md), [PORTING](docs/PORTING.md) (notes for a port to Rust) |
| `reference/`, `tools/`, `examples/` | the Python reference; helper scripts; the example plan |
| `lemmas-standalone/` | the first version of the shortest-path lemma, kept as a record |

GitHub shows the Rattle files as Rust, because it does not know Rattle and Rattle follows Rust's syntax.

## Using the library

```rust
// BUILD.bazel: deps = ["//spacedepth", "@rattle//library/std"]
let graph = spacedepth::Graph::from_edges(4, &[0, 1, 1, 2, 2, 3])?; // a path of 4 vertices
let rows = graph.analyse();                                       // one Measures for each vertex
let end = rows[0];                                                // node_count 4, total_depth 6
let depth = graph.depths(1)?;                                     // [1, 0, 1, 2]
```

| API | What it gives |
|---|---|
| `Graph::from_edges(n, edges)`, `Graph::from_csr(offsets, targets)` | a graph, or `None` for bad input |
| `Graph::depths(v)`, `Graph::depths_from(sources)` | the step depth of each vertex, or `UNREACHED` |
| `Graph::measures(v, mark)`, `Graph::measures_within(v, r)`, `Graph::analyse()` | the measures of a vertex, within a radius, or of all vertices |
| `totals`, `mean_depth`, `relative_asymmetry`, `diamond`, … | the proved building blocks |

## 한국어

건물 평면(DXF)을 읽어 공간의 구조를 재는 공간구문론(space syntax) 분석 도구입니다. 가시성 그래프 분석(VGA)과 축선(axial) 분석을 하고,
결과를 CSV와 GeoJSON으로 냅니다.

**바로 써 보기.** [Releases](https://github.com/ReuHomi/spacedepth/releases)에서 압축 파일을 받아 풀면 됩니다. 실행 파일 하나로 되어 있어
따로 설치할 것이 없습니다. 리눅스용이므로 윈도우에서는 [WSL2](https://learn.microsoft.com/ko-kr/windows/wsl/install) 안에서 실행하세요. 명령은 위의
[Quick start](#quick-start)에 있습니다.

**할 수 있는 일**

- 평면을 격자로 나누고, 각 칸에서 다른 칸까지 시선이 몇 번 꺾이는지 세어 깊이와 통합도를 계산합니다.
- 연결도, 군집 계수, 통제도 같은 국소 지표와 미터 거리, 회전각을 계산합니다.
- 닫힌 평면에서 전체 선(all-line) 축선 지도와 최소 선(fewest-line) 지도를 만들고, 손으로 그린 축선 지도도 분석합니다.

**믿을 수 있나요?** 수식은 모두 논문 원문을 읽고 옮겼으며 출처를 [명세](docs/SPEC.md)에 적었습니다. 핵심 계산이 정의와 같다는 것은 Rattle 컴파일러가
증명합니다. depthmapX와도 비교했는데, 격자, 축선, 주요 지표가 일치합니다. 일부러 다르게 둔 지표와 그 이유는
[비교표](#agreement-with-depthmapx)에 있습니다.

**알아 둘 점**

- 도면의 벽은 모서리에서 만나거나 서로 교차해야 합니다. 축선 분석을 하려면 벽을 두께가 있는 닫힌 도형으로 그리세요.
- 호는 직선으로 읽고, 블록과 원은 읽지 않습니다. 이런 요소가 있으면 알려 줍니다.
- 사람의 행동을 예측하는 도구가 아니라 공간의 구조를 재는 도구입니다.
- VGA와 축선 분석까지 v0.5에서 완성했습니다. 세그먼트 지도와 보행자 시뮬레이션은 만들 계획이 없습니다.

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
