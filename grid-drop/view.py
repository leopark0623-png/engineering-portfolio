"""Inspect the GridDrop JSON report or export the initial comparison and rankings."""
import argparse
import csv
import json
import math
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
import numpy as np

INK = "#132e3f"
MUTED = "#466271"
ACCENT = "#006b61"
SURFACE = "#f5f8f9"
SCALE = LinearSegmentedColormap.from_list("drop", [
    "#123956", "#1b697b", "#50afac", "#b9ddba", "#f6e399", "#f99c50", "#c54331", "#721d36"
])


def xy(node, width):
    return node % width, node // width


def percent(old, new):
    return f"{100*(new/old - 1):+.1f}%" if old > 0 else "0 mV reference"


def table(data, file):
    rows = sorted(data["options"], key=lambda o: (o["worst_mv"], o["site"]))
    names = list(rows[0]["cases"])
    writer = csv.writer(file, lineterminator="\n")
    writer.writerow(["x", "y", "baseline", "selected", "worst_mv"] +
                    [f"case_{name}_mv" for name in names])
    for row in rows:
        k = row["site"]
        writer.writerow([*xy(k, data["width"]), int(k == data["baseline"]),
                         int(k == data["selected"]), f"{row['worst_mv']:.6f}",
                         *(f"{row['cases'][name]['peak_mv']:.6f}" for name in names)])


class Viewer:
    def __init__(self, data, interactive=True):
        self.data = data
        self.width, self.height = data["width"], data["height"]
        self.options = {p["site"]: p for p in data["options"]}
        self.sites = list(self.options)
        self.site = data["selected"]
        self.names = [None, *data["options"][0]["cases"]]
        self.mode = 0
        self.interactive = interactive
        peak = max(item["worst_mv"] for item in self.options.values())
        step = 10**math.floor(math.log10(peak)) if peak else 1
        self.limit = max(1, math.ceil(peak/step)) * step
        self.fig = plt.figure(figsize=(12, 7.6), facecolor=SURFACE)
        self.axes = []
        for left in (.057, .552):
            self.axes.append(self.fig.add_axes([left, .266, .394, .445]))
        self.fig.canvas.mpl_connect("button_press_event", self.click)
        self.fig.canvas.mpl_connect("key_press_event", self.key)
        self.draw()

    def values(self, site):
        cases = self.options[site]["cases"]
        name = self.names[self.mode]
        values = (np.max([v["drop_mv"] for v in cases.values()], axis=0)
                  if name is None else np.asarray(cases[name]["drop_mv"]))
        return values.reshape(self.height, self.width)

    def click(self, event):
        if event.inaxes is not self.axes[1] or event.xdata is None or event.ydata is None:
            return
        x, y = math.floor(event.xdata + .5), math.floor(event.ydata + .5)
        k = y*self.width + x
        if 0 <= x < self.width and 0 <= y < self.height and k in self.options:
            self.site = k
            self.draw()

    def key(self, event):
        if event.key == " ":
            self.mode = (self.mode + 1) % len(self.names)
        elif event.key in ("[", "]"):
            offset = 1 if event.key == "]" else -1
            self.site = self.sites[(self.sites.index(self.site) + offset) % len(self.sites)]
        elif event.key == "m":
            self.site, self.mode = self.data["selected"], 0
        else:
            return
        self.draw()

    def draw(self):
        fig = self.fig
        for txt in list(fig.texts):
            txt.remove()
        fig.patches.clear()
        fig.patches.append(Rectangle((0, .826), 1, .174, transform=fig.transFigure,
                                     facecolor=INK, edgecolor="none"))

        def label(x, y, s, size, color=INK, bold=False, align="left"):
            fig.text(x, y, s, va="center", ha=align, color=color, fontsize=size,
                     fontweight="bold" if bold else "normal", family="DejaVu Sans")

        baseline = self.data["baseline"]
        maps = [self.values(baseline), self.values(self.site)]
        old, new = (a.max() for a in maps)
        name = self.names[self.mode]
        label(.045, .934, "GridDrop", 24, "white", True)
        subtitle = ("Worst drop at each node across all cases" if name is None else
                    "Load case  /  " + name)
        label(.045, .872, subtitle, 13, "#c3e4e1")
        label(.955, .934, percent(old, new), 23, "#9ff2dc", True, "right")
        label(.955, .872, "Change in peak drop", 12, "#c3e4e1", align="right")
        title = "Minimax" if self.site == self.data["selected"] else "Trial"
        for ax, left, data, k, tag in zip(self.axes, (.057, .552), maps,
                                          (baseline, self.site), ("Baseline", title)):
            ax.clear()
            ax.imshow(data, cmap=SCALE, vmin=0, vmax=self.limit, origin="upper",
                      interpolation="none", aspect="equal")
            label(left, .765, f"{tag}  {xy(k, self.width)}", 14, INK, True)
            label(left+.394, .765, f"{data.max():.2f} mV", 15, ACCENT, True, "right")
            for length, setter in ((self.width, ax.set_xticks), (self.height, ax.set_yticks)):
                setter(range(0, length, max(1, math.ceil(length / 12))))
                setter(np.arange(length+1)-.5, minor=True)
            ax.grid(which="minor", color="white", linewidth=.7, alpha=.55)
            ax.tick_params(which="both", length=0, colors=MUTED, labelsize=9)
            ax.spines[:].set_visible(False)
            marker_size = max(4, min(14, 200 / self.width, 140 / self.height))
            for node, marker in ((self.data["fixed"], "s"), (k, "o")):
                ax.plot(*xy(node, self.width), marker=marker, markersize=marker_size,
                        markerfacecolor=INK, markeredgewidth=1.8, markeredgecolor="white")
            ax.set_xlim(-.5, self.width-.5)
            ax.set_ylim(self.height-.5, -.5)

        label(.057, .177, "DC drop (mV)", 11, MUTED, True)
        if not hasattr(self, "scale_ax"):
            self.scale_ax = fig.add_axes([.19, .165, .405, .022])
            sm = mpl.cm.ScalarMappable(norm=Normalize(0, self.limit), cmap=SCALE)
            bar = fig.colorbar(sm, cax=self.scale_ax, orientation="horizontal",
                               ticks=np.linspace(0, self.limit, 5))
            bar.outline.set_visible(False)
            bar.ax.tick_params(colors=MUTED, labelsize=9, length=0)
        label(.67, .177, "■  Fixed feed      ●  Movable feed", 11, INK, True)
        if self.interactive:
            note = "Pick a right-map edge cell    /    [ ]  cycle sites    /    Space  change load    /    m  minimax"
        else:
            note = (f"DC model    /    {self.width} × {self.height} nodes    /    "
                    f"{len(self.sites)} candidate sites    /    {len(self.names)-1} load cases"
                    "    /    Two feeds in both layouts")
        label(.5, .055, note, 11, MUTED, align="center")
        fig.canvas.draw_idle()


def export(data, target):
    target.mkdir(parents=True, exist_ok=False)
    with (target / "sites.csv").open("w", encoding="utf-8", newline="") as fp:
        table(data, fp)
    with mpl.rc_context({"svg.fonttype": "none", "svg.hashsalt": "grid-drop",
                         "svg.image_inline": True}):
        view = Viewer(data, interactive=False)
        view.fig.savefig(target / "comparison.svg", metadata={"Date": None, "Creator": "GridDrop"})
        plt.close(view.fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--export", type=Path, help="new output folder instead of a GUI")
    args = parser.parse_args()
    report = json.loads(args.report.read_text(encoding="utf-8"))
    if args.export:
        export(report, args.export)
    else:
        viewer = Viewer(report)
        plt.show()
