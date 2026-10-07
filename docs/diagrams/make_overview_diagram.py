#!/usr/bin/env python3
"""make_overview_diagram.py - project overview block diagram (CPU / FPGA / Python paths).

Writes two files next to this script from ONE description of the boxes and arrows:
  overview.png     rendered with matplotlib
  overview.drawio  the same diagram as draw.io XML, for hand edits in draw.io

Datapath follows docs/decisions.md D-001: decode 4-bit weights to FP16, then an FP16
multiply-accumulate with FP16 activations. Only the decode stage differs per format.

Usage:
  python docs/diagrams/make_overview_diagram.py
"""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

HERE = Path(__file__).resolve().parent
W, H = 1540, 690          # canvas size in draw.io pixels (y grows downward)
BOX_W, BOX_H = 220, 110
COL_X = [250, 510, 770, 1030, 1290]
ROW_Y = {"cpu": 90, "fpga": 310, "py": 530}

# name: (fill, stroke)
COLORS = {
    "cpu": ("#E8EEF7", "#5B7DB1"),
    "fpga": ("#FDF1DC", "#C08A2B"),
    "py": ("#E6F3E6", "#5A9A5A"),
    "key": ("#F6C78A", "#A8620B"),   # the block that differs per format
    "out": ("#EDE4F5", "#7A56A3"),   # final project output
}

LANES = [  # (row, title, subtitle)
    ("cpu", "CPU study", "motivation (RQ1)"),
    ("fpga", "FPGA units", "hardware cost (RQ2)"),
    ("py", "Python evaluation", "accuracy (RQ3)"),
]

# id: (row, column, color, label)
BOXES = {
    "c1": ("cpu", 0, "cpu", "Packed weights\nin DRAM\n(FP32 down to 4-bit)"),
    "c2": ("cpu", 1, "cpu", "Memory bandwidth\nlimit\n(STREAM roof)"),
    "c3": ("cpu", 2, "cpu", "Software decode\n(dequantize)"),
    "c4": ("cpu", 3, "cpu", "Multiply-accumulate\ny = W x"),
    "c5": ("cpu", 4, "cpu", "Speedup vs.\nbits per weight\n(Roofline plot)"),
    "f1": ("fpga", 0, "fpga", "Packed 4-bit weights\n+ block scale"),
    "f2": ("fpga", 1, "key", "Decode stage\nINT4 | NF4 | MXFP4\n(only block that differs)"),
    "f3": ("fpga", 2, "fpga", "FP16 multiply-\naccumulate\n(FP16 activations)"),
    "f4": ("fpga", 3, "fpga", "Accumulator"),
    "f5": ("fpga", 4, "fpga", "LUT / FF / DSP / BRAM,\nf_max\n(Vivado post-route)"),
    "p1": ("py", 0, "py", "Real model weights\n(GPT-2 small,\nTinyLlama-1.1B)"),
    "p2": ("py", 1, "py", "Quantizers\nINT4 | NF4 | MXFP4\n(round-to-nearest)"),
    "p3": ("py", 2, "py", "Error metrics\n(relative error, SQNR,\nperplexity)"),
    "p5": ("py", 4, "out", "Accuracy vs.\nhardware-cost chart"),
}

# (source, target, label)
EDGES = [
    ("c1", "c2", ""), ("c2", "c3", ""), ("c3", "c4", ""), ("c4", "c5", ""),
    ("f1", "f2", ""), ("f2", "f3", ""), ("f3", "f4", ""), ("f4", "f5", ""),
    ("p1", "p2", ""), ("p2", "p3", ""), ("p3", "p5", "accuracy"),
    ("p2", "f2", "golden test vectors\n(same quantizers)"),
    ("f5", "p5", "cost"),
]

TITLE = "Bit Budget: what does a 4-bit weight cost?"


def rect(box_id: str) -> tuple[float, float]:
    row, col, _, _ = BOXES[box_id]
    return COL_X[col], ROW_Y[row]


def anchors(src: str, dst: str) -> tuple[tuple[float, float], tuple[float, float]]:
    """Arrow start/end points: side-to-side within a row, top/bottom between rows."""
    (sx, sy), (dx, dy) = rect(src), rect(dst)
    if sy == dy:
        return (sx + BOX_W, sy + BOX_H / 2), (dx, dy + BOX_H / 2)
    if sy > dy:   # going up
        return (sx + BOX_W / 2, sy), (dx + BOX_W / 2, dy + BOX_H)
    return (sx + BOX_W / 2, sy + BOX_H), (dx + BOX_W / 2, dy)


def draw_png(out: Path) -> None:
    fig, ax = plt.subplots(figsize=(W / 100, H / 100), dpi=150)
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    ax.text(W / 2, 40, TITLE, ha="center", va="center", fontsize=17, fontweight="bold")

    for row, title, sub in LANES:
        y = ROW_Y[row] + BOX_H / 2
        ax.text(30, y - 14, title, ha="left", va="center", fontsize=13, fontweight="bold",
                color=COLORS[row][1])
        ax.text(30, y + 14, sub, ha="left", va="center", fontsize=10.5, color="#444444")

    for box_id, (_, _, color, label) in BOXES.items():
        x, y = rect(box_id)
        fill, stroke = COLORS[color]
        ax.add_patch(FancyBboxPatch((x, y), BOX_W, BOX_H, boxstyle="round,pad=0,rounding_size=10",
                                    fc=fill, ec=stroke, lw=1.6))
        ax.text(x + BOX_W / 2, y + BOX_H / 2, label, ha="center", va="center", fontsize=10.5,
                fontweight="bold" if color in ("key", "out") else "normal")

    for src, dst, label in EDGES:
        (x0, y0), (x1, y1) = anchors(src, dst)
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="-|>", color="#333333", lw=1.5,
                                    shrinkA=0, shrinkB=0, mutation_scale=16))
        if label:
            if y0 == y1:   # horizontal: label above the line
                ax.text((x0 + x1) / 2, y0 - 12, label, ha="center", va="bottom", fontsize=10,
                        color="#333333")
            else:          # vertical: label to the right of the line
                ax.text(x0 + 12, (y0 + y1) / 2, label, ha="left", va="center", fontsize=10,
                        color="#333333")

    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.savefig(out, facecolor="white")
    plt.close(fig)


def write_drawio(out: Path) -> None:
    mxfile = ET.Element("mxfile", host="app.diagrams.net")
    diagram = ET.SubElement(mxfile, "diagram", name="overview", id="overview")
    model = ET.SubElement(diagram, "mxGraphModel", dx="1600", dy="800", grid="1", gridSize="10",
                          pageWidth=str(W), pageHeight=str(H))
    root = ET.SubElement(model, "root")
    ET.SubElement(root, "mxCell", id="0")
    ET.SubElement(root, "mxCell", id="1", parent="0")

    def vertex(cell_id: str, value: str, style: str, x: float, y: float, w: float, h: float):
        cell = ET.SubElement(root, "mxCell", id=cell_id, value=value.replace("\n", "<br>"),
                             style=style, vertex="1", parent="1")
        ET.SubElement(cell, "mxGeometry", x=str(x), y=str(y), width=str(w), height=str(h),
                      **{"as": "geometry"})

    text = "text;html=1;strokeColor=none;fillColor=none;verticalAlign=middle;whiteSpace=wrap;"
    vertex("title", TITLE, text + "align=center;fontSize=20;fontStyle=1;", 0, 20, W, 40)
    for row, title, sub in LANES:
        vertex(f"lane_{row}", f"<b>{title}</b>\n{sub}",
               text + f"align=left;fontSize=14;fontColor={COLORS[row][1]};",
               30, ROW_Y[row], 200, BOX_H)

    for box_id, (_, _, color, label) in BOXES.items():
        x, y = rect(box_id)
        fill, stroke = COLORS[color]
        bold = "fontStyle=1;" if color in ("key", "out") else ""
        vertex(box_id, label,
               f"rounded=1;whiteSpace=wrap;html=1;fontSize=12;{bold}fillColor={fill};"
               f"strokeColor={stroke};strokeWidth=2;", x, y, BOX_W, BOX_H)

    for i, (src, dst, label) in enumerate(EDGES):
        cell = ET.SubElement(root, "mxCell", id=f"e{i}", value=label.replace("\n", "<br>"),
                             style="endArrow=block;html=1;rounded=0;strokeWidth=2;fontSize=11;",
                             edge="1", parent="1", source=src, target=dst)
        ET.SubElement(cell, "mxGeometry", relative="1", **{"as": "geometry"})

    ET.indent(mxfile)
    ET.ElementTree(mxfile).write(out, encoding="utf-8", xml_declaration=True)


def main() -> None:
    png, drawio = HERE / "overview.png", HERE / "overview.drawio"
    draw_png(png)
    write_drawio(drawio)
    print(f"saved {png}\nsaved {drawio}")


if __name__ == "__main__":
    main()
