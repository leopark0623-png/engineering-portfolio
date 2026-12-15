"""Draw a guided walkthrough of the saved synthetic capture from replay CSV."""
import csv
import sys
from xml.sax.saxutils import escape

NOTES = {
    "first": ("Keep", "Set the first trusted counter."),
    "ok": ("Keep", "Counter advances by one."),
    "bad_crc": ("Reject", "One bit flipped in transit."),
    "gap": ("Keep", "255 → 1 skips counter 0."),
    "duplicate": ("Hold", "Repeat of the last counter."),
    "uncertain": ("Hold", "Older sample or a long gap?"),
    "bad_escape": ("Reject", "Invalid byte after 0x7D."),
    "truncated": ("Reject", "Capture ends mid-frame."),
}
COLORS = {"Keep": "#08735e", "Hold": "#925400", "Reject": "#ac392d"}


def draw(rows):
    offsets = [int(r["bytes_consumed"]) for r in rows]
    expected = "first ok bad_crc gap duplicate uncertain bad_escape ok truncated".split()
    if (offsets != [13, 24, 34, 44, 54, 64, 70, 80, 85]
            or [r["status"] for r in rows] != expected
            or [r["seq"] for r in rows] != ["254", "255", "", "1", "1", "0", "", "2", ""]):
        raise ValueError("This illustration expects the bundled example")
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="586" '
           'viewBox="0 0 980 586" font-family="DejaVu Sans,sans-serif">',
           '<title>FrameTrace synthetic capture with two counter holds and three rejected records</title>']

    def rect(x, y, w, h, color, radius=0):
        out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
                   f'rx="{radius}" fill="{color}"/>')

    def label(x, y, value, color="#183638", size=17, bold=False):
        out.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                   f'font-weight="{700 if bold else 400}">{escape(str(value))}</text>')

    rect(0, 0, 980, 586, "#ffffff")
    rect(0, 0, 980, 88, "#103138")
    label(30, 38, "FrameTrace", "#ffffff", 26, True)
    label(30, 65, "Synthetic UART capture   /   85 bytes", "#a6e3d8", 16)
    for i, (key, color) in enumerate(COLORS.items()):
        count = sum(NOTES[row["status"]][0] == key for row in rows)
        rect(534 + i * 142, 24, 128, 40, "#ffffff", 8)
        label(551 + i * 142, 50, f"{count}  {key}", color, 17, True)
    cols = [32, 129, 305, 395, 545, 650]
    for x, heading in zip(cols, ["BYTE", "STATUS", "SEQ", "TEMP", "BUS", "INTERPRETATION"]):
        label(x, 124, heading, "#486464", 14, True)
    for i, row in enumerate(rows):
        y = 136 + 43*i
        status = row["status"]
        decision, note = NOTES[status]
        color = COLORS[decision]
        rect(18, y, 944, 41, "#f0f6f5" if i % 2 == 0 else "#fafcfc")
        rect(18, y, 5, 41, color)
        temp, mv = row["temp_centi_c"], row["bus_mv"]
        fields = [offsets[i], status, row["seq"] or "—",
                  f"{int(temp)/100:.2f} °C" if temp else "—",
                  f"{int(mv)/1000:.3f} V" if mv else "—", note]
        for j, (x, field) in enumerate(zip(cols, fields)):
            label(x, y+27, field, color if j == 1 else "#183638", 16, j == 1)
    label(30, 559, "Only accepted readings advance the counter. Byte positions count from 1.", "#486464", 16)
    return "\n".join(out + ["</svg>", ""])


if __name__ == "__main__":
    sys.stdout.write(draw(list(csv.DictReader(sys.stdin))))
