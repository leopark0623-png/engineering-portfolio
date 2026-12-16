#!/usr/bin/env python3
"""Compile, cross-check all scenarios and regenerate deterministic reports."""
import csv
import json
import subprocess
from pathlib import Path
from model import SCENARIOS, simulate

ROOT=Path(__file__).resolve().parent
BUILD=ROOT/"build"
EXAMPLES=ROOT/"examples"
BINARY=BUILD/"precharge_guard"

def compile_cpp():
    BUILD.mkdir(exist_ok=True)
    subprocess.run(["g++","-std=c++17","-O2","-Wall","-Wextra","-Werror",
                    str(ROOT/"src"/"precharge_guard.cpp"),"-o",str(BINARY)],check=True)

def run_cpp(scenario):
    result=subprocess.run([str(BINARY),scenario],check=True,text=True,capture_output=True)
    v=result.stdout.strip().split(",")
    return {"scenario":v[0],"final_state":v[1],"fault":v[2],"trip_ms":int(v[3]),
            "main_close_ms":int(v[4]),"peak_current_a":float(v[5]),"final_bus_v":float(v[6])}

def make_svg(traces):
    left,top,plot_w,plot_h=75,55,660,300
    colors={"normal":"#087f6b","open_resistor":"#d97706","shorted_bus":"#c2413b","sensor_stuck":"#6657a8"}
    lines=[]; legend=[]
    for row,scenario in enumerate(colors):
        pts=[]
        for item in traces[scenario]:
            x=left+item["time_ms"]/800*plot_w
            y=top+(1-item["actual_bus_v"]/400)*plot_h
            pts.append(f"{x:.1f},{y:.1f}")
        lines.append(f'<polyline fill="none" stroke="{colors[scenario]}" stroke-width="3" points="{" ".join(pts)}"/>')
        lx=left+(row%2)*260; ly=388+(row//2)*25
        legend.append(f'<line x1="{lx}" y1="{ly-5}" x2="{lx+28}" y2="{ly-5}" stroke="{colors[scenario]}" stroke-width="4"/><text x="{lx+36}" y="{ly}">{scenario.replace("_"," ")}</text>')
    grid=[]
    for voltage in (0,100,200,300,400):
        y=top+(1-voltage/400)*plot_h
        grid.append(f'<line x1="{left}" y1="{y}" x2="{left+plot_w}" y2="{y}" stroke="#dce7e4"/><text x="{left-12}" y="{y+5}" text-anchor="end">{voltage}</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="460" viewBox="0 0 820 460"><style>text{{font:14px system-ui;fill:#183c3c}}.title{{font-size:22px;font-weight:700}}.note{{font-size:12px;fill:#526b6b}}</style><rect width="100%" height="100%" fill="#f8faf9"/><text class="title" x="75" y="30">Synthetic DC-link precharge fault replay</text>{''.join(grid)}<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="#183c3c"/><line x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top+plot_h}" stroke="#183c3c"/>{''.join(lines)}<line x1="{left}" y1="{top+plot_h*.1}" x2="{left+plot_w}" y2="{top+plot_h*.1}" stroke="#777" stroke-dasharray="6 5"/><text class="note" x="{left+plot_w-4}" y="{top+plot_h*.1-6}" text-anchor="end">90% ready threshold</text><text x="405" y="445" text-anchor="middle">Time (ms)</text><text transform="translate(20 205) rotate(-90)" text-anchor="middle">Actual DC-link voltage (V)</text>{''.join(legend)}</svg>'''

def verify():
    compile_cpp(); EXAMPLES.mkdir(exist_ok=True)
    traces={}; rows=[]
    for scenario in sorted(SCENARIOS):
        py,trace=simulate(scenario); cpp=run_cpp(scenario)
        for key in ("scenario","final_state","fault","trip_ms","main_close_ms"):
            if py[key]!=cpp[key]: raise AssertionError(f"{scenario} {key} differs")
        for key in ("peak_current_a","final_bus_v"):
            if abs(py[key]-cpp[key])>1e-6: raise AssertionError(f"{scenario} {key} differs")
        rows.append(py); traces[scenario]=trace
        with (EXAMPLES/f"{scenario}.csv").open("w",newline="") as handle:
            writer=csv.DictWriter(handle,fieldnames=trace[0].keys()); writer.writeheader(); writer.writerows(trace)
    with (EXAMPLES/"summary.csv").open("w",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
    normal=next(row for row in rows if row["scenario"]=="normal")
    report={"scenarios":len(rows),"cross_model_mismatches":0,
            "normal_main_close_ms":normal["main_close_ms"],
            "normal_peak_current_a":round(normal["peak_current_a"],6),
            "faults_detected":sum(row["fault"]!="NONE" for row in rows),
            "data_kind":"synthetic RC and controller model"}
    (EXAMPLES/"summary.json").write_text(json.dumps(report,indent=2)+"\n")
    (EXAMPLES/"report.svg").write_text(make_svg(traces))
    return report

if __name__=="__main__": print(json.dumps(verify(),indent=2))
