# Bass EQ Lab

How much does an 80 Hz boost actually change a bass line when a second filter cuts the low mids? This C++17 equalizer renders a WAV file in small blocks. A Python reference checks the gain and phase of the entire signal path.

**[Listen to the 6.4 s comparison](examples/bass-ab.wav)** · [Response data](examples/response.csv) · [C++ processor](src/bass_eq.hpp) · [Test suite](tests/test_lab.py)

The first 3.2 seconds play a synthetic plucked bass phrase. At 3.2 seconds the same phrase repeats through all three filters. Listen for the change in low notes and the initial attack. The second half has a −2.75 dB level adjustment to match the first half's RMS within 0.001 dB. Perceived loudness can still differ. The portfolio's [offline index](../index.html) includes a player.

![At 24 kHz, the calculated curve and the C++ impulse response overlap. The combined EQ gives +4.87 dB at 80 Hz, −4.61 dB at 450 Hz and +2.87 dB at 2400 Hz.](examples/response.svg)

## Reproduce the demo

From this folder, use Python 3.10+ and a C++17 compiler. The scripts use the Python standard library. Set `CXX` to a compiler executable if needed. Choose a new output directory each time.

```sh
python3 -B -m unittest discover -s tests -v
python3 demo.py listening-test
```

The second command generates a WAV, a CSV and an SVG, then prints response errors and audio statistics. The [generator](demo.py) sums 36 decaying harmonics per note with a short attack and a small pitch transient. All notes, envelopes and timings are defined in the script. No recordings or external samples are needed.

## Process a file

```sh
g++ -std=c++17 -O2 -Wall -Wextra -pedantic src/render.cpp -o eq
./eq input.wav output.wav 5 -5 3 127
```

Supply a mono or stereo PCM16 RIFF/WAVE file at 16–192 kHz. The three gains are in dB, each between −12 and +12. The optional block length is 1–8192 frames and defaults to 128. To check the file path without changing the sound, try `./eq examples/bass-ab.wav copy.wav 0 0 0`.

The [renderer](src/render.cpp) keeps the sample rate, channels and frame count. It skips metadata and refuses to overwrite files. It reports the peak before PCM conversion and counts samples that required saturation after rounding.

| Exit code | Meaning |
| --- | --- |
| 0 | Render completed without saturation. |
| 2 | Invalid arguments, unsupported input or file error. |
| 3 | Render completed with clipped samples. Reduce the gain or input level and render to a fresh path. |

## Design choices

Each bell is a second-order IIR filter in transposed direct form II. The implementation calculates the coefficients once and stores two delay values per band per channel. Keeping these values across calls preserves the response across block boundaries. Stereo uses two independent sets of states.

| Center | Q | Individual setting | Combined gain at 24 kHz sample rate |
| ---: | ---: | ---: | ---: |
| 80 Hz | 0.80 | +5 dB | +4.87 dB |
| 450 Hz | 1.15 | −5 dB | −4.61 dB |
| 2400 Hz | 0.90 | +3 dB | +2.87 dB |

The filters overlap. Their complex responses multiply, so their gains in dB add **at each frequency**. At 80 Hz the other two bands contribute about −0.13 dB together. The chart and table describe the filters before the listening example's RMS adjustment.

`bass::Equalizer::process` takes an interleaved double buffer and a scalar sample count. It checks for complete frames and finite inputs in [−1, 1] before changing any samples or filter states. This adds a validation pass. The processing loop allocates no memory. Output can exceed unity, so the file writer handles saturation separately.

Call `set_bypass` between blocks on the same thread. A linear crossfade takes `floor(sample_rate / 200)` frames, about 5 ms. Filters continue to process samples while bypassed so they have recent history when re-enabled. Reversing the ramp preserves its current mix. Use `reset` between unrelated streams.

## Verification and limits

The [C++ probe](tests/probe.cpp) feeds a unit impulse through the production code in 127-frame blocks and evaluates the discrete Fourier sum of 0.5 seconds of output. The Python reference evaluates each continuous-time prototype at a frequency mapped through the bilinear transform. This avoids using the C++ coefficients in the reference calculation.

For frequency `f`, band center `fc`, sample rate `fs` and gain `g` in dB, set `r = tan(π f / fs) / tan(π fc / fs)` and `A = 10^(g/40)`. Each band contributes `(1 − r² + j r A / Q) / (1 − r² + j r / (A Q))`. DC and Nyquist use their unity limits.

| Check | Result with GCC 14.2 and Python 3.12 |
| --- | --- |
| Magnitude and phase at 190 distinct points across six sample rates | Maximum absolute errors below 1.4 × 10⁻¹⁰ dB and 1.2 × 10⁻⁹ degrees. Each test limit is 10⁻⁷ in its respective unit. |
| WAV comparison at 24 kHz | 76,800 frames per half, zero clipped samples during processing. |
| 18 automated tests | All passed, including [stream invariants](tests/stream.cpp), all 65,536 PCM16 codes at zero gain, clipping, malformed files and reproduction of the saved examples. |

These results describe synthetic inputs and an offline software model. There are no amplifier or microphone measurements. The program uses fixed center frequencies and Q, with no resampling, dither, limiter or live gain changes. Audio device latency, deadline compliance on embedded hardware and subjective listening quality remain untested.
