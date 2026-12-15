"""Generate the synthetic UART byte stream. No device or driver is used."""
import binascii
import struct
import sys

FLAG = b"\x7e"
ESC = b"\x7d"


def body(seq, temp=2350, mv=3300, version=1):
    fields = struct.pack("<BBhH", version, seq, temp, mv)
    return fields + struct.pack("<H", binascii.crc_hqx(fields, 0xffff))


def stuff(data):
    return data.replace(ESC, b"\x7d\x5d").replace(FLAG, b"\x7d\x5e")


def frame(*args, **kwargs):
    return FLAG + stuff(body(*args, **kwargs)) + FLAG


def capture():
    # The two reserved marker values occur in the first two temperatures.
    bad = bytearray(body(0, 2440, 3280))
    bad[2] ^= 1
    return b"".join([
        b"\x00\x11", frame(254, 2429, 3301), frame(255, 2430, 3299),
        FLAG + stuff(bad) + FLAG, frame(1, 2445, 3288),
        frame(1, 2445, 3288), frame(0, 2440, 3280),
        FLAG + b"\x01\x02\x7d\x00" + FLAG, frame(2, 2450, 3290),
        frame(3, 2451, 3295)[:5],
    ])


if __name__ == "__main__":
    sys.stdout.buffer.write(capture())
