# FrameTrace

A sensor sends a temperature and a supply voltage over a serial link. One damaged byte can turn a valid reading into a plausible but wrong value. If the receiver also advances its sequence counter on that packet, the resulting log can hide the missing sample.

FrameTrace decodes a synthetic UART byte stream with a small, allocation-free C11 state machine. The [replay tool](src/replay.c) writes a CSV showing which readings survive framing, CRC and ordering checks. The [Python generator](demo.py) creates the stream independently of the decoder.

![FrameTrace decodes nine events. Four readings survive, two counters are held and three malformed records are rejected.](examples/trace.svg)

## Try it offline

Use a POSIX shell, a C11 compiler and Python 3.10+ with its standard library. Run these commands from this directory.

```sh
cc -std=c11 -O2 -Wall -Wextra -Wconversion -Werror -pedantic src/frame.c src/replay.c -o replay
python3 demo.py | ./replay
python3 -B -m unittest discover -s tests -v
```

To reproduce the checked-in [events](examples/events.csv) and [annotated trace](examples/trace.svg), use a fresh temporary directory.

```sh
out=$(mktemp -d)
python3 demo.py > "$out/capture.bin"
./replay < "$out/capture.bin" > "$out/events.csv"
python3 trace.py < "$out/events.csv" > "$out/trace.svg"
cmp examples/events.csv "$out/events.csv"
cmp examples/trace.svg "$out/trace.svg"
```

The CLI expects binary bytes on standard input. It reports transport problems as rows, returns 0 after a complete replay and returns 2 for detected stream I/O errors. The annotated SVG generator is specific to this fixture. Use the CSV for other captures in this format.

## Reading the result

The synthetic example contains 85 bytes. The receiver accepts four samples, withholds two repeated or uncertain readings and rejects three damaged records. Each offset counts bytes consumed, including any leading noise and the closing flag.

- **Byte 34** — The generator flipped one temperature bit. The CRC fails, so the decoder leaves the sequence and measurement fields empty. The last trusted counter stays at 255.
- **Byte 44** — Counter 1 passes validation. Its forward distance from 255 is two modulo 256, which leaves one missing position. The decoder releases 24.45 °C and 3.288 V with a gap flag.
- **Bytes 54–80** — A repeat, an ambiguous jump and an invalid escape leave the anchor at 1. Counter 2 then passes normally.
- **Byte 85** — The capture ends before the final frame closes. Its partial payload never becomes a reading.

The gap counts absent positions in the accepted stream. Adding CRC failures to that number would double-count the same missing sample in this example.

## Frame format

This project defines a small custom format for one sensor. Each frame starts and ends with `0x7E`. Adjacent frames may share a flag. Inside the frame, encode `0x7E` as `7D 5E` and `0x7D` as `7D 5D`, including bytes of the checksum. Multi-byte fields use little-endian order.

| Decoded offsets | Field | Encoding |
| --- | --- | --- |
| 0 | Version | 1 |
| 1 | Sequence | Unsigned 8-bit counter |
| 2–3 | Temperature | Signed 16-bit two's complement, 0.01 °C per count |
| 4–5 | Supply voltage | Unsigned 16-bit millivolts |
| 6–7 | CRC | First six decoded bytes, polynomial `0x1021`, initial `0xFFFF`, no reflection or final XOR |

Example frame `7E 01 00 2E 09 E4 0C CF 5D 7E` carries sequence 0, 23.50 °C and 3300 mV.

## Receiver design

Zero-initialize one `ft_decoder` per stream. Pass each byte to `ft_push` and retain the decoder across reads. Ignore `FT_NONE`. Only `FT_FIRST`, `FT_OK` and `FT_GAP` supply usable measurements. Call `ft_finish` at the end of the capture to report unfinished input and reset the stream. See the [header](src/frame.h) and [implementation](src/frame.c).

The decoder ignores noise before the first flag and treats empty frames as idle time. It stores up to eight decoded bytes. After overflow or an illegal escape it discards input until the next flag, which can also start a new frame. A trailing escape at a closing flag is malformed. Without a closing flag, an unfinished record is truncated unless an earlier fault is already known.

Only a correctly sized, CRC-valid version 1 frame enters the sequence check. Let `d = (incoming − last accepted) mod 256`.

| Distance | Event | Action |
| --- | --- | --- |
| No previous reading | first | Accept and initialize the anchor |
| 0 | duplicate | Withhold and keep the anchor |
| 1 | ok | Accept and advance |
| 2–127 | gap | Accept and report `d − 1` missing positions |
| 128–255 | uncertain | Withhold and keep the anchor |

## Verification and limits

The [14 tests](tests/test_replay.py) include a seeded 4,096-frame comparison against Python-generated values, all 256 counter distances, every single-bit flip in one decoded eight-byte frame, escaped checksums, signed limits, dropped and inserted bytes, and recovery after a million-byte overlong payload. A [C test](tests/state.c) interleaves two independent streams and checks reset behavior.

All 14 passed with GCC 14.2 on the host. The decoder occupied 14 bytes on that build, excluding the caller's buffers and stack. Its size depends on the target ABI. The C core also compiled in freestanding mode without unresolved symbols. The replay CLI uses host standard I/O.

All readings are synthetic. No UART hardware, timing, electrical noise or interrupt load was measured. The counter policy assumes fewer than 128 forward steps between accepted records. A reset, a long outage or a full wrap can defeat that assumption. Start a fresh session when a restart is known. CRC checks byte integrity only. It cannot establish sensor accuracy, sender identity or the cause of a gap.
