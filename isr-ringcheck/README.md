# ISR RingCheck

ISR RingCheck is a fixed-capacity single-producer/single-consumer queue for transferring synthetic ADC sample identifiers from an interrupt-like producer to a foreground consumer. The C11 implementation uses acquire/release atomics, while a Python model checks API behavior independently.

[Integrated portfolio](https://github.com/leopark0623-png/engineering-portfolio/tree/main/isr-ringcheck) · [Download this project](https://github.com/leopark0623-png/isr-ringcheck/archive/refs/heads/main.zip)

## Problem

An interrupt service routine should finish quickly and should not block on foreground processing. A bounded queue decouples acquisition from processing, but wrap-around, full/empty ambiguity and overload policy can silently reorder or overwrite measurements.

## Design choices

The queue has eight slots and monotonically increasing head and tail counters. The producer owns the head; the consumer owns the tail. A release store publishes a completed slot, and an acquire load prevents the other side from observing the index before the sample. When full, the queue rejects the new sample and increments a drop counter so overload remains visible. No allocation, mutex or blocking call occurs inside `isr_ring_push`.

The drop-new policy preserves older queued measurements but sacrifices the newest sample. A control loop that requires the latest value might instead choose overwrite-old, while lossless bursts require a larger buffer, backpressure or DMA.

## Run

```sh
python3 -B verify.py
python3 -B -m unittest discover -s tests -v
```

`verify.py` compiles two C11 executables with warnings treated as errors. It compares 1,024 API action sequences of length ten against the Python model, then transfers 200,000 ordered identifiers between actual producer and consumer threads. It regenerates the CSV trace, JSON summary and SVG report.

## Results

![Ring depth and overload trace](examples/report.svg)

The deterministic trace fills all eight slots, rejects one new sample, drains four positions, wraps the producer index and then drains in FIFO order. The complete action audit is in `examples/trace.csv`.

## Verification

Tests cover FIFO ordering, full and empty boundaries, drop-new behavior, logical wrap-around, invalid input, 10,240 cross-model operation results, deterministic artifacts and the threaded transfer stress case.

## Limits

All sample identifiers are synthetic. The threaded run is a stress test, not a formal proof of every hardware memory model or compiler transformation. The design assumes exactly one producer and one consumer, indices do not wrap through the full machine-word range during one deployment, and the target supports C11 atomics in the intended interrupt context. Embedded deployment still requires target-specific lock-free checks, interrupt-priority analysis, worst-case production-rate sizing and hardware-in-the-loop testing.
