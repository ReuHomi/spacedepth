# spacedepth

*Verified space syntax depth analysis, written in [Rattle](https://github.com/anthropics/rattle).*

> [!NOTE]
> This is a personal project. It is not affiliated with Anthropic or with the depthmapX project.
> Rattle is a research preview that is not maintained and is not for production use, so spacedepth is an experiment too.

spacedepth computes step-depth measures of a visibility graph: total depth, mean depth, mean shortest path length,
relative asymmetry, real relative asymmetry and integration. These are the global measures of visibility graph analysis (VGA)
in space syntax. The core is written in Rattle, and its contracts are proved, not only tested.

## Status

Work in progress. v0.1 is not released.

| Part | State |
|---|---|
| Specification ([docs/SPEC.md](docs/SPEC.md)) | Written. Formulas checked against the primary sources. |
| Reference implementation in Python | Done. Agrees with depthmapX 0.10.0 (see below). |
| Lemma: a breadth-first labelling is the shortest-path distance | Proved in AnTT ([lemmas-standalone](lemmas-standalone/src/Lib.antt)). |
| Rattle kernel (totals, exact MD, L, RA) | Written, not yet compiled. |
| Rattle breadth-first search | Draft. |
| Command-line tool, float layer | Not started. |

The table will say plainly which contracts are proved and which are not.

## Why Rattle

Space syntax tools compute one number for each cell of a grid that can have a million cells, and a quiet error in a formula
or a division by zero is easy to miss. Rattle lets the code carry its definition:

- The exact part (total depth, node count, mean depth, relative asymmetry) is computed as integers and fractions, and each
  function is proved to return the value that the specification defines.
- Each division is proved to have a non-zero divisor, and each function is proved to stop without a panic.
- The breadth-first search is to be proved to return the shortest-path depth of every cell.
- The measures that contain a logarithm (the D-value, RRA and integration) are in a separate float layer. Rattle proves
  only that they are not NaN.

## Clean-room approach

spacedepth is written from the papers, not from the code of other space syntax software.
depthmapX is used only as a black box: its command line makes the graph and the reference values, and the comparison
uses only its CSV exports. No depthmapX source code is read or copied.

## Sources

Primary sources, read for the specification:

- Turner, A., Doxa, M., O'Sullivan, D. and Penn, A. (2001). From isovists to visibility graphs: a methodology for the
  analysis of architectural space. *Environment and Planning B: Planning and Design*, 28(1), 103–121.
  [doi:10.1068/b2684](https://doi.org/10.1068/b2684)
- Teklenburg, J. A. F., Timmermans, H. J. P. and van Wagenberg, A. F. (1993). Space syntax: standardised integration
  measures and some simulations. *Environment and Planning B: Planning and Design*, 20(3), 347–357.
  [doi:10.1068/b200347](https://doi.org/10.1068/b200347)

Cited by those papers, not read directly:

- Hillier, B. and Hanson, J. (1984). *The Social Logic of Space*. Cambridge University Press.
- Krüger, M. J. T. (1989). On node and axial grid maps, distance measures and related topics.

[docs/SPEC.md](docs/SPEC.md) gives the equation and page for each measure, and two places where the papers and
depthmapX differ: Turner et al. divide total depth by the vertex count, depthmapX by the vertex count less one.

## Agreement with depthmapX

On `testdata/gallery.dxf` from depthmapX (grid 0.04, no merge links, 4332 cells), the Python reference gives:

| Measure | Result |
|---|---|
| Node count | Equal for every cell |
| Mean depth | Maximum relative difference 7 × 10⁻⁸ |
| Integration [HH] | Maximum relative difference 7 × 10⁻⁸ |

depthmapX stores these values as 32-bit floats, which explains the small difference.
The Rattle program will be compared in the same way.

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
bazel build //kernel
```

## License

To be decided.
