"""Render the two standard coherent examples as a standalone SVG."""
import argparse
from pathlib import Path

import numpy as np

from analyze import analyze, read_csv

INK = "#142f41"
TEXT = "#415b69"
TEAL = "#00796b"
RUST = "#ba492a"
PALETTE = ("#165985", "#9b4272", "#067668")


def graphic(folder):
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="720" '
             'viewBox="0 0 1080 720" font-family="DejaVu Sans, sans-serif">',
             '<title>Two synthetic loads with the same current THD and different neutral RMS</title>']

    def box(x, y, w, h, fill, r=0):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>')

    def label(x, y, s, size=17, fill=INK, bold=False, align="middle"):
        weight = 700 if bold else 400
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" '
                     f'font-weight="{weight}" text-anchor="{align}">{s}</text>')

    def line(a, b, color, width=1):
        parts.append(f'<path d="M{a.real:.2f} {a.imag:.2f} L{b.real:.2f} {b.imag:.2f}" '
                     f'fill="none" stroke="{color}" stroke-width="{width}"/>')

    def vector(a, b, color):
        direction = (b-a)/abs(b-a)
        tip = b-15*direction
        line(a, b-9*direction, color, 5)
        tri = (tip+8j*direction, b, tip-8j*direction)
        points = " ".join(f"{z.real:.2f},{z.imag:.2f}" for z in tri)
        parts.append(f'<polygon points="{points}" fill="{color}"/>')

    box(0, 0, 1080, 720, "#eef3f5")
    box(0, 0, 1080, 118, INK)
    label(38, 48, "Same current THD, different neutral current", 32, "#ffffff", True, "start")
    label(39, 88, "NeutralScope   /   Synthetic four-wire system   /   60 Hz   /   10 A fundamental per phase",
          18, "#bceada", False, "start")
    for column, (name, order) in enumerate((("third", 3), ("fifth", 5))):
        data = read_csv(folder / (name+".csv"))
        report = analyze(data)
        i = data[:, 4:]
        n = -i.sum(axis=1)
        # A direct projection on an integer-cycle record gives the three arrows.
        # Remove the common phase so that A always points to the right.
        vectors = np.fft.rfft(i, axis=0)[12*order] * np.sqrt(2) / len(i)
        vectors *= np.exp(-1j*np.angle(vectors[0]))
        actual = report["neutral_sample_rms_a"]
        if (len(i) != 768 or abs(report["sample_rate_hz"] - 3840) > 1e-5
                or abs(report["frequency_hz"] - 60) > 1e-6
                or not np.allclose(np.abs(vectors), 2, atol=1e-7, rtol=0)
                or abs(actual - abs(sum(vectors))) > 1e-6
                or abs(actual - (6 if column == 0 else 0)) > 1e-6):
            raise ValueError("expected the standard synthetic third and fifth captures")
        cx = 278 + 524*column
        color = RUST if column == 0 else TEAL
        box(cx-250, 139, 500, 508, "#ffffff", 12)
        label(cx, 179, f"{name.title()} harmonic   /   {60*order} Hz", 22, INK, True)
        label(cx, 211, f'Phase current THD   {report["phases"]["A"]["i_thd_pct"]:.1f}%', 17, TEXT)
        start = complex(cx-174, 295) if column == 0 else complex(cx-58, 337)
        offsets = [-18j]*3 if column == 0 else [24j, 22-6j, -22-6j]
        for j, amp in enumerate(vectors):
            end = start + 58 * amp.conjugate()
            vector(start, end, PALETTE[j])
            pos = (start + end)/2 + offsets[j]
            label(round(pos.real), round(pos.imag), "ABC"[j], 16, PALETTE[j], True)
            start = end
        label(cx, 398, "In phase · the vectors add" if column == 0 else
              "120° apart · the vectors cancel", 18, INK, True)
        x0 = cx - 178
        for tick in [10, 0, -10]:
            y = 495 - tick*5.4
            line(complex(x0, y), complex(x0+388, y), "#cfdce0")
            label(x0-9, y+5, f"{tick} A", 13, TEXT, False, "end")
        points = " ".join(f"{x0+388*k/64:.2f},{495-5.4*a:.2f}" for k, a in enumerate(n[:65]))
        parts.append(f'<polyline fill="none" stroke="{color}" stroke-width="3.5" points="{points}"/>')
        label(cx, 575, "Neutral waveform over 16.67 ms", 15, TEXT)
        label(cx, 622, f"{actual:.2f} A neutral RMS", 26, color, True)
    label(540, 689, "Each arrow represents 2 A RMS. The neutral waveform comes from the sum of all three phase currents.",
          16, TEXT)
    return "\n".join(parts + ["</svg>", ""])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, help="directory produced by demo.py")
    folder = p.parse_args().folder
    svg = graphic(folder)
    with (folder / "comparison.svg").open("x", encoding="utf-8") as out:
        out.write(svg)
