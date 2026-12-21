# Edge Index

Edge Index converts a high-rate synthetic measurement stream into hysteretic threshold events, then answers exact signal/type/time-window queries with a sorted in-memory index. Every indexed result is checked against a full linear scan.

**[Open the full engineering portfolio](https://github.com/leopark0623-png/engineering-portfolio)** · **[Download this project ZIP](https://github.com/leopark0623-png/edge-index/archive/refs/heads/main.zip)**

![Synthetic event-log query operation comparison](examples/report.svg)

## Problem

Test and commissioning logs are often searched repeatedly for events from one channel and one time interval. Scanning the complete event table for every query is simple but scales as `O(qn)`. An index should reduce query work without changing which boundary events are returned.

The example is **synthetic**. It generates 120,000 samples across current, vibration and temperature signals, uses independent low/high hysteresis thresholds and produces 21,391 events. No plant capture, customer log or proprietary process data is included.

## Design choices

- **Schmitt-style event detection.** Each signal changes state only after reaching its opposite low or high threshold. Values inside the band do not create chatter events.
- **Exact composite keys.** Events are partitioned by `(signal, kind)` into six sorted lists. This keeps exact-filter queries small and makes the data structure inspectable.
- **Inclusive time windows.** Custom lower- and upper-bound searches include events exactly on both requested endpoints.
- **Counted algorithmic work.** The benchmark counts every linear record inspection, every binary-search comparison and every returned event. It does not make a machine-dependent wall-clock speed claim.
- **Independent oracle.** All 1,000 seeded queries run through both the index and a complete linear scan. Any different event sequence raises an error before artifacts are written.
- **Reproducible outputs.** The event table, per-query comparison, summary and SVG report reproduce byte for byte.

Index construction remains `O(n)`. The indexed exact-key query cost is `O(log n + k)`, where `k` is the number of returned events.

## Run

Python 3.10 or newer is sufficient. No third-party packages are required.

```sh
python3 -B edge_index.py --output examples
python3 -B verify.py
```

The first command regenerates the [event table](examples/events.csv), [query audit](examples/queries.csv), [summary](examples/summary.json) and [operation chart](examples/report.svg). Use the second command first on a fresh checkout. It compares the saved files byte for byte with outputs generated in a temporary directory before running the test suite. Only use the first command to refresh the files intentionally.

## Results

| Result | Value |
| --- | ---: |
| Generated samples | 120,000 |
| Detected threshold events | 21,391 |
| Seeded interval queries | 1,000 |
| Indexed results matching linear scan | 1,000/1,000 |
| Repeated linear-scan operations | 21,391,000 |
| Indexed comparisons plus returned events | 35,268 |
| Deterministic operation ratio | 606.5× lower |
| Operation reduction | 99.835% |

The operation ratio includes returned events, so the indexed method cannot hide the unavoidable cost of producing each result. The comparison excludes the one-time index build, which is appropriate for a log queried repeatedly but would not help a one-query workload.

## Verification

The 19 automated tests cover:

- inclusive high and low threshold boundaries;
- suppression of in-band chatter and repeated same-state events;
- invalid threshold order and non-finite input rejection;
- sorted event times and contiguous sequence numbers;
- lower- and upper-bound endpoint behavior;
- indexed equality with a linear reference, including empty and unknown-key results;
- reversed-window rejection and seeded query reproducibility;
- an indexed-operation improvement threshold;
- saved-summary equality, byte-for-byte artifact reproduction and CLI completeness.

The standalone ZIP is also regenerated and tested after extraction to verify relative paths.

## Limits

- The index supports exact signal and event-kind filters. Prefix, wildcard, value-range and compound Boolean queries are outside scope.
- The complete event set remains in memory; this version does not implement a disk-backed B-tree, compression or streaming persistence.
- The benchmark counts deterministic algorithmic work rather than elapsed time. Cache behavior, language overhead and storage latency are not modeled.
- Signal formulas, thresholds and queries are synthetic and chosen to exercise the implementation.
- Missing samples, timestamp disorder, clock synchronization and multi-file ingestion are not included.
- This is an analysis tool, not a real-time protection system or certified historian.
