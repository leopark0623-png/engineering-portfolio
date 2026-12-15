# GridDrop

**Where should a second power feed go if the busiest part of a board changes with the workload?** GridDrop compares every available perimeter site on a synthetic DC resistor mesh. The C++17 solver selects the position with the smallest peak voltage drop across all nodes and all load cases. An independent Python program rebuilds each two-feed circuit and checks the result.

On the included 12 × 8 mesh, moving one feed from **(4, 0) to (11, 4)** reduced the modeled worst drop from **55.63 to 42.57 mV** (23.5%). Both layouts have exactly two feeds and the same resistances. The example uses invented loads and geometry.

[Input grid](examples/board.grid) · [All 35 placements](examples/sites.csv) · [C++ solver](src/mesh.hpp) · [Independent reference](tests/reference.py)

![Common-scale heatmaps of maximum DC drop per node. The baseline peaks near the top right. After moving the feed to the right edge, the highest drop shifts to the lower middle.](examples/comparison.svg)

Each cell shows its own maximum across three separate cases. The combined map is an envelope. Different cells can reach their maxima at different times.

## Reproduce the sweep

Run from this folder in a POSIX shell. The solver needs a C++17 compiler with floating-point `std::from_chars` support. The reference, viewer and tests use Python 3.10+, NumPy and Matplotlib. The example was checked with GCC 14.2, Python 3.12, NumPy 2.3.5 and Matplotlib 3.10.8.

```sh
out=$(mktemp -d)
g++ -std=c++17 -O2 -Wall -Wextra -pedantic src/main.cpp -o "$out/grid-drop"
"$out/grid-drop" examples/board.grid > "$out/results.json"
python3 tests/reference.py "$out/grid-drop" examples/board.grid
python3 view.py "$out/results.json" --export "$out/report"
python3 -B -m unittest discover -s tests -v
```

The export writes `comparison.svg` and `sites.csv` to a fresh folder. The tests compile a separate executable in temporary storage. Use `CXX` to select a compiler or `CXXFLAGS` to override the default `-O2` test flags. If your machine lacks the Python dependencies, install `numpy` and `matplotlib` in a virtual environment.

For the interactive viewer, run `python3 view.py "$out/results.json"` with a graphical Matplotlib backend. Click a perimeter cell in the **right** panel or use `[` and `]` to cycle through sites. Press Space to cycle through load cases and `m` to restore the minimax result. The left map stays at the baseline, and the color range stays fixed for the entire sweep.

## Design decision

Each operating point draws 3 A in a different pattern. A fixed feed at (0, 3) and one movable feed connect the same ideal source to the mesh through 8 mΩ each. Every horizontal segment is 12 mΩ and every vertical segment is 18 mΩ.

| Peak drop | Baseline (4, 0) | Best for I/O (11, 2) | Best across cases (11, 4) |
| --- | ---: | ---: | ---: |
| Compute | 42.68 mV | 38.55 mV | 37.37 mV |
| I/O | 55.63 mV | 30.19 mV | 41.61 mV |
| Memory | 48.52 mV | 44.78 mV | 42.57 mV |
| **Worst** | **55.63 mV** | **44.78 mV** | **42.57 mV** |

For I/O alone, (11, 2) wins. Moving two rows down gives up 11.42 mV in that case and cuts the limiting memory drop by 2.21 mV. The best choice depends on whether the design needs margin for a single workload or for every workload. For an illustrative 50 mV budget, 11 of 35 sites meet the limit across all three cases.

## How the solver reuses work

The unknown `d` is the drop from the ideal supply at each node, in mV. Conductances use reciprocal milliohms, so multiplying a conductance by a drop gives amperes. Each link contributes `(d_i − d_j) / R_ij` to node i. A contact contributes `d_i / R_contact`. Their sum equals the local current sink.

1. Build the connected single-feed network `G`. The fixed feed anchors its voltage, making the conductance matrix positive definite. The solver stores edges and the diagonal, then applies Jacobi-preconditioned conjugate gradient without forming a dense matrix.
2. Solve `G b = i` once per workload. For each candidate k, solve `G z = e_k` once to get its response to a unit current. All workloads share that response.
3. Adding the second feed supplies current `a` that reduces the original drop vector to `d = b − a z`. At the feed, `a R_contact = b_k − a z_k`, hence `a = b_k / (R_contact + z_k)`. This rank-one update gives the full two-feed solution.
4. Recompute Kirchhoff current residuals with **both** feeds present. Score each location by its largest drop across nodes and cases. Break numerical ties in row-major order within `1e-9 × max(1, best score in mV)`.

For P placements and L load cases, the solver makes P + L calls instead of independently solving P × L systems. This example uses 38 calls for 105 combinations. That count alone does not establish a runtime speedup. Full map output still costs O(P × L × nodes) memory. The iterative solver stops at a relative residual of 1e-11 or reports a failure after four iterations per node. The full-network check rejects residuals above `1e-8 × max(1, total current in A)` amperes.

## Try another design

Edit a copy of [board.grid](examples/board.grid). Put one record per line, in this order. Use whitespace between fields and `#` for comments. Coordinates start at the top left, with x increasing to the right and y increasing down.

| Record | Rules |
| --- | --- |
| `mesh width height` | Each dimension is an integer from 2 through 64. |
| `mohm horizontal vertical contact` | Each resistance is 0.01–1,000 mΩ. Both feeds use the same contact resistance. |
| `fixed x y` and `baseline x y` | Two distinct perimeter cells. Every perimeter cell except the fixed feed competes for the movable feed. |
| `case name` | Start a workload. Up to 16 unique names of 1–32 ASCII letters, digits, underscores or hyphens. No leading hyphen. |
| `load x y amperes` | At least one per case, once per cell. Use zero or 1e-9 through 100 A. Unspecified cells draw no current. |

The [CLI](src/main.cpp) writes JSON on standard output. Node IDs use `y × width + x`. Each placement contains per-case maps, peak nodes, resistive loss in mW and maximum absolute current residual in A. Input, convergence and detected I/O errors return status 2. A sweep above 1,048,576 output node values is refused. Use small examples of at most 256 nodes with the dense reference.

## Verification and limits

The [reference](tests/reference.py) uses differences of basis vectors to form branch incidence matrices. It stamps both contacts directly and calls NumPy's dense linear solver independently for every case and placement. It recomputes losses from branch and contact currents and compares their sum with the C++ dot product of current and voltage drop.

| Check on the included fixture | Observed maximum | Test limit |
| --- | ---: | ---: |
| Absolute difference over 10,080 node values | 5.71 × 10⁻¹¹ mV or less | 10⁻⁷ mV |
| Reconstructed node current imbalance | 9.67 × 10⁻¹² A or less | 10⁻⁸ A |
| Power balance difference | 4.16 × 10⁻¹¹ mW or less | 10⁻⁶ mW |

The [17 automated tests](tests/test_mesh.py) include an analytically solvable two-row mesh, seeded rectangular networks, zero-load ties, current and resistance scaling, invalid input, deliberate output corruption, report generation and simulated viewer events.

These comparisons check numerical consistency. The mesh is a synthetic single-rail DC model with constant-current sinks and an ideal return. It omits layout extraction, routing constraints, transient effects, temperature, voltage-dependent loads, current limits and measured board data. The chosen position is optimal only within the stated candidate set, objective and assumptions.
