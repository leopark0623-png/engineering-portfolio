# C++17 numeric reference

This command-line calculator is an independently implemented verification tool. The website runs its JavaScript calculation engine; it does **not** run C++ or WebAssembly. Circuit calculations use nodal conductance sums, while the browser engine uses equivalent series/parallel divider expressions. Both implement the same explicitly limited passive model.

No external C++ dependencies are needed. Run from the repository root:

```sh
npm run verify:native
```

The Node script compiles with `g++ -std=c++17 -O2 -Wall -Wextra -pedantic` into a temporary directory, checks deterministic circuit/economic scenarios, then removes the executable. It never downloads a compiler. The full `npm test` suite also compiles and checks the reference.

To inspect it manually:

```sh
g++ -std=c++17 -O2 native/reference.cpp -o /tmp/circuitledger-reference
/tmp/circuitledger-reference --help
/tmp/circuitledger-reference circuit 12 16.8 3.3 12 47000 10000 1 100 10 0 1000000 10 10000 5
```

The arguments and JSON outputs are documented by `--help`. Economic arguments are followed by zero or more groups of `quantity unitCost moq leadDays`. Inputs must be finite and within the same numeric bounds as the browser. Blank, nonfinite, malformed, and invalid-range values are rejected with exit status 2.

Production cost, component purchase cash, revenue, fixed cost, variable cost, and upfront cash are each capped at CAD 1 trillion as a practical scenario limit. At this scale double-precision resolution remains well below one cent. This prevents individually bounded but enormous aggregate inputs from silently losing meaningful monetary precision.

Saleable, procurement, and break-even counts normalize values within four double-precision epsilons of an integer before applying a floor/ceiling. This prevents inputs such as `100 × 0.07` purchasing an accidental extra component because of binary floating-point representation; genuine fractional requirements still round up.

This reference verifies numeric consistency, not real hardware performance, ADC compatibility, supplier prices, actual manufacturing yield, customer demand, or accounting outcomes. See the project methodology for model limitations.
