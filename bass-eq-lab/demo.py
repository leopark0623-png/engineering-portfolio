"""Rebuild the test riff, frequency probes and comparison chart."""
import argparse
import cmath
import csv
import io
import json
import math
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import wave

ROOT = Path(__file__).resolve().parent
FS = 24000
GAINS = (5, -5, 3)
BANDS = ((80, 0.80), (450, 1.15), (2400, 0.90))


def compile_cpp(source, destination):
    subprocess.run([os.getenv("CXX", "g++"), "-O2", "-std=c++17", "-Wall", "-Wextra",
                    "-pedantic", ROOT / source, "-o", destination], check=True)


def model(rate, frequency):
    """Evaluate three continuous-time prototypes at prewarped frequencies."""
    if frequency == 0 or 2*frequency == rate:
        return 1 + 0j
    result = 1 + 0j
    for (center, q), db in zip(BANDS, GAINS):
        ratio = math.tan(math.pi*frequency/rate) / math.tan(math.pi*center/rate)
        a = 10**(db/40)
        z = 1 - ratio**2
        result *= (z + 1j*ratio*a/q) / (z + 1j*ratio/(q*a))
    return result


def compare(raw):
    rows = []
    for v in csv.DictReader(io.StringIO(raw)):
        fs, f = int(v["sample_rate_hz"]), int(v["frequency_hz"])
        gain, phase = float(v["gain_db"]), float(v["phase_deg"])
        predicted = model(fs, f)
        err = abs(gain - 20*math.log10(abs(predicted)))
        angle = abs(math.remainder(phase - math.degrees(cmath.phase(predicted)), 360))
        if not (err < 1e-7 and angle < 1e-7):
            raise ValueError(f"response disagreement at {fs} Hz, {f} Hz")
        rows.append((fs, f, gain, err, angle))
    if len(rows) != 190 or len(set(r[:2] for r in rows)) != 190:
        raise ValueError("expected 190 distinct rate/frequency pairs")
    return rows


def synthesize():
    # Start tick, length in ticks, MIDI pitch and relative velocity.
    notes = [(0, 2.55, 28, 1), (3, .70, 35, .56), (4, 1.5, 40, .80),
             (6, .82, 38, .67), (7, .72, 35, .64), (8, 2.40, 33, .95),
             (11, .65, 36, .53), (12, 1.35, 38, .74), (14, 1.75, 35, .90)]
    audio = [0.] * (FS*16//5)
    for start, length, midi, velocity in notes:
        base = 440*2**((midi-69)/12)
        count = round(length*FS/5)
        offset = round(start*FS/5)
        for i in range(count):
            t = i/FS
            phase = 2*math.pi*base*(t + .0003*(1-math.exp(-t*55)))
            envelope = min(1, t/.003) * min(1, (count-i-1)/(.035*FS))
            value = sum(math.sin(phase*h) * math.sin(math.pi*h*.16)
                        * math.exp(-(2.1+.74*h)*t) / h**.86 for h in range(1, 37))
            audio[offset+i] += velocity*envelope*value
    scale = 10500 / max(map(abs, audio))
    return [round(x*scale) for x in audio]


def write_wav(path, codes):
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, FS, 0, "NONE", ""))
        out.writeframes(struct.pack(f"<{len(codes)}h", *codes))


def rms(values):
    return math.sqrt(sum(x*x for x in values) / len(values))


def listening_test(work, exe, target):
    dry = synthesize()
    write_wav(work/"dry.wav", dry)
    p = subprocess.run([exe, work/"dry.wav", work/"wet.wav", *map(str, GAINS), "127"],
                       check=True, text=True, capture_output=True)
    with wave.open(str(work/"wet.wav"), "rb") as source:
        wet = struct.unpack(f"<{len(dry)}h", source.readframes(source.getnframes()))
    factor = rms(dry)/rms(wet)
    pair = dry + [round(x*factor) for x in wet]
    if max(map(abs, pair)) >= 32767:
        raise ValueError("insufficient headroom")
    write_wav(target, pair)
    return {**json.loads(p.stdout), "second_half_trim_db": 20*math.log10(factor),
            "rms_difference_db": 20*math.log10(rms(pair[len(dry):])/rms(dry))}


def figure(rows):
    x = lambda hz: 76 + 846*math.log(hz/20)/math.log(500)
    y = lambda db: 245 - 20*db
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="980" height="490" '
           'viewBox="0 0 980 490" font-family="DejaVu Sans, sans-serif">',
           '<title>Bass EQ Lab at 24 kHz — model versus C++ impulse response</title>',
           '<rect width="980" height="490" fill="#ffffff" rx="14"/>',
           '<rect width="980" height="78" fill="#103138"/>']

    def text(px, py, value, fill="#405b61", anchor="middle", size=15, weight=400):
        svg.append(f'<text x="{px:.2f}" y="{py:.2f}" fill="{fill}" text-anchor="{anchor}" '
                   f'font-size="{size}" font-weight="{weight}">{value}</text>')

    def line(x1,y1,x2,y2,color="#d9e4e5",width=1):
        svg.append(f'<path d="M{x1:.2f} {y1:.2f}L{x2:.2f} {y2:.2f}" '
                   f'stroke="{color}" stroke-width="{width}"/>')

    def dot(px,py):
        svg.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="5" stroke="white" '
                   'stroke-width="1.5" fill="#c45125"/>')

    text(32,48,"Bass EQ Lab","#fff","start",26,700)
    text(948,46,"3-BAND RESPONSE   /   24 kHz SAMPLE RATE","#9be1d1","end",15)
    text(26,106,"dB","#17363b","start",15,700)
    for v in range(-6,7,2):
        line(76,y(v),922,y(v),"#96afb1" if v==0 else "#d9e4e5")
        text(57,y(v)+5,str(v),anchor="end")
    for f in [20,40,80,160,450,1000,2400,5000,10000]:
        line(x(f),125,x(f),365)
        text(x(f),391,str(f))
    pts = []
    for k in range(401):
        hz = 20*500**(k/400)
        db = 20*math.log10(abs(model(FS,hz)))
        pts.append(f"{x(hz):.2f},{y(db):.2f}")
    svg.append('<polyline stroke="#007c6a" stroke-width="3.5" fill="none" points="' +
               ' '.join(pts) + '"/>')
    for rate,f,db,_,_ in rows:
        if rate==FS and 20<=f<=10000:
            dot(x(f),y(db))
            if f in (80,450,2400):
                text(x(f),y(db)-17 if db>0 else y(db)+23,f"{db:+.2f} dB","#103138","middle",16,700)
    text(499,419,"Frequency (Hz) · logarithmic scale")
    line(74,456,112,456,"#007c6a",3.5)
    text(123,461,"Transfer function",anchor="start")
    dot(338,456)
    text(353,461,"C++ impulse response",anchor="start")
    text(919,461,"Settings   +5  /  −5  /  +3 dB",anchor="end",weight=700)
    return "\n".join(svg+["</svg>",""])


def build(output):
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        compile_cpp("src/render.cpp",work/"eq")
        compile_cpp("tests/probe.cpp",work/"probe")
        raw = subprocess.check_output([work/"probe"], text=True)
        rows = compare(raw)
        listening = listening_test(work,work/"eq",work/"bass-ab.wav")
        output.mkdir(parents=True, exist_ok=False)
        (output/"bass-ab.wav").write_bytes((work/"bass-ab.wav").read_bytes())
        (output/"response.csv").write_text(raw,encoding="utf-8")
        (output/"response.svg").write_text(figure(rows),encoding="utf-8")
        print(json.dumps({"probes":len(rows), "max_db_error":max(r[3] for r in rows),
                          "max_degree_error":max(r[4] for r in rows), "audio":listening},indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path,help="fresh directory for all three generated files")
    build(parser.parse_args().output)
