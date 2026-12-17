"""Render the Stage 2 / Stage 4 comparison from the archived reports.

Stage 2 values: Stage 2 Synthesis and Timing Report.pdf (October 2026).
Stage 4 values: the December 16 matched decoder experiment on the EECS lab.
This does not rerun synthesis or infer unavailable sequential area.
"""

from pathlib import Path
from xml.sax.saxutils import escape


OUT = Path(__file__).with_name("stage2-vs-stage4.svg")
STAGE2 = {
    "area": 463774.7968,
    "period": 22.32,
    "fmax": 44.81,
    "wns": -12.32,
    "tns": -33525.84,
    "start": "_94409_",
    "end": "_85199_",
}
STAGE4 = {
    "area": 517577.6480,
    "period": 22.07,
    "fmax": 45.31,
    "wns": -12.07,
    "tns": -34457.05,
    "start": "_117962_",
    "end": "_107781_",
}

BG = "#0b1323"
PANEL = "#142139"
TEXT = "#f5f8ff"
MUTED = "#a8bad2"
BLUE = "#61adff"
GOLD = "#ffbd66"
RED = "#ff897e"


def box(x, y, w, h, color, radius=14):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{color}"/>'


def txt(x, y, value, size=22, color=TEXT, weight=500, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="Arial, Helvetica, sans-serif" '
            f'font-size="{size}" font-weight="{weight}" fill="{color}" '
            f'text-anchor="{anchor}">{escape(str(value))}</text>')


parts = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900">',
    box(0, 0, 1600, 900, BG, 0),
    txt(65, 73, "Stage 2 vs latest Stage 4 synthesis", 43, TEXT, 700),
    txt(65, 113, "Full RV core · Sky130 area · OpenSTA timing · 10 ns clock constraint", 22, MUTED),
]


def metric_panel(x, title, unit, v2, v4, max_value, summary, vformat):
    w = 472
    parts.append(box(x, 150, w, 386, PANEL, 18))
    parts.append(txt(x + 27, 197, title, 27, TEXT, 700))
    parts.append(txt(x + 27, 226, unit, 17, MUTED))
    for y, name, value, color in [
        (268, "Stage 2", v2, BLUE),
        (372, "Stage 4", v4, GOLD),
    ]:
        parts.append(txt(x + 29, y, name, 19, color, 700))
        parts.append(txt(x + 438, y, vformat(value), 22, TEXT, 700, "end"))
        parts.append(box(x + 29, y + 16, 405, 30, "#273854", 6))
        parts.append(box(x + 29, y + 16, 405 * value / max_value, 30, color, 6))
    parts.append(box(x + 25, 464, 422, 52, "#24334c", 9))
    parts.append(txt(x + 236, 497, summary, 21, TEXT, 700, "middle"))


metric_panel(65, "Mapped core area", "µm², as reported", STAGE2["area"],
             STAGE4["area"], 600000, "+11.6% area",
             lambda x: f"{x:,.0f}")
metric_panel(564, "Minimum clock period", "ns · lower is faster", STAGE2["period"],
             STAGE4["period"], 30, "0.25 ns shorter",
             lambda x: f"{x:.2f} ns")
metric_panel(1063, "Estimated maximum clock", "MHz · higher is faster", STAGE2["fmax"],
             STAGE4["fmax"], 50, "+0.50 MHz estimate",
             lambda x: f"{x:.2f} MHz")

parts += [
    box(65, 558, 1470, 264, PANEL, 18),
    txt(93, 605, "Timing details at the 10 ns target", 28, TEXT, 700),
    txt(94, 653, "Stage 2", 20, BLUE, 700),
    txt(310, 653, f'WNS {STAGE2["wns"]:.2f} ns', 20),
    txt(555, 653, f'TNS {STAGE2["tns"]:,.2f} ns', 20),
    txt(830, 653, f'{STAGE2["start"]}  →  {STAGE2["end"]}', 20),
    txt(94, 704, "Stage 4", 20, GOLD, 700),
    txt(310, 704, f'WNS {STAGE4["wns"]:.2f} ns', 20, RED),
    txt(555, 704, f'TNS {STAGE4["tns"]:,.2f} ns', 20, RED),
    txt(830, 704, f'{STAGE4["start"]}  →  {STAGE4["end"]}', 20),
    txt(94, 757, "Final Stage 4 path: mem_wb_rd[1] → store-data forwarding → memory word 0 bit 21.",
        19, MUTED),
    txt(65, 852, "Sources: submitted Stage 2 report and Dec 16 final Stage 4 lab run. The comparison does not isolate the divider.",
        17, MUTED),
    txt(65, 878, "The screenshots do not independently establish identical flow settings; see README for the archived Stage 2 log discrepancy.",
        17, MUTED),
    '</svg>',
]

OUT.write_text("\n".join(parts) + "\n")
