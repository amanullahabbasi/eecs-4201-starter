"""Render the matched Stage 4 memory-decoder timing comparison.

Measurements and mapped endpoints come from the EECS lab's preserved
before/after synthesis report and final critical-path excerpt. This diagram
does not infer per-cell fanout or physical post-layout timing.
"""

from pathlib import Path
from xml.sax.saxutils import escape


HERE = Path(__file__).resolve().parent
OUT = HERE / "critical-path-improvement.svg"

BEFORE = {"period": 79.02, "fmax": 12.66, "area": 526763.9584,
          "wns": -69.02, "tns": -600845.50}
AFTER = {"period": 22.07, "fmax": 45.31, "area": 517577.6480,
         "wns": -12.07, "tns": -34457.05}
TARGET = 10.0

period_saved = BEFORE["period"] - AFTER["period"]
period_reduction = 100 * period_saved / BEFORE["period"]
frequency_ratio = AFTER["fmax"] / BEFORE["fmax"]
area_saved = BEFORE["area"] - AFTER["area"]
area_reduction = 100 * area_saved / BEFORE["area"]
assert round(period_saved, 2) == 56.95
assert round(period_reduction, 2) == 72.07
assert round(area_saved, 4) == 9186.3104

BG = "#08121f"
PANEL = "#122238"
PANEL2 = "#182d45"
INK = "#f4f8ff"
MUTED = "#afc1d5"
BLUE = "#78aefb"
GREEN = "#65d7ac"
GOLD = "#f6b868"
RED = "#ff8c91"
STROKE = "#35506a"


def rect(x, y, w, h, fill=PANEL, stroke=STROKE, radius=20, sw=2):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')


def txt(x, y, value, size=22, fill=INK, weight=500, anchor="start"):
    return (f'<text x="{x}" y="{y}" font-family="Inter, Arial, Helvetica, sans-serif" '
            f'font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}">{escape(str(value))}</text>')


def line(x1, y1, x2, y2, color=STROKE, width=3, dash=None):
    extra = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<path d="M {x1} {y1} L {x2} {y2}" fill="none" '
            f'stroke="{color}" stroke-width="{width}"{extra}/>')


def arrow(x1, y, x2, color=GREEN):
    return (line(x1, y, x2 - 13, y, color, 3) +
            f'<path d="M {x2-14} {y-8} L {x2} {y} L {x2-14} {y+8}" '
            f'fill="none" stroke="{color}" stroke-width="3" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


def node(x, y, w, h, lines, accent):
    p = [rect(x, y, w, h, PANEL2, accent, 12, 2)]
    step = 28
    first = y + h / 2 - (len(lines) - 1) * step / 2 + 8
    for i, label in enumerate(lines):
        p.append(txt(x + w / 2, first + i * step, label, 20, INK, 650, "middle"))
    return "".join(p)


p = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1200" viewBox="0 0 1920 1200" role="img" aria-labelledby="title desc">',
    '<title id="title">Stage 4 critical path before and after memory write decoding</title>',
    '<desc id="desc">A matched synthesis run reduced the full-core minimum clock period from 79.02 to 22.07 nanoseconds. The worst path moved from a high-fanout memory write enable to the store-data forwarding route. Both runs miss a 10-nanosecond target.</desc>',
    rect(0, 0, 1920, 1200, BG, BG, 0, 0),
    txt(72, 77, "Stage 4 critical path: before and after", 48, INK, 750),
    txt(72, 116, "Matched full-core Yosys + Sky130 + OpenSTA run  •  one RTL change: explicit memory word write selects", 22, MUTED),
    rect(1535, 39, 313, 51, "#193550", "#356789", 13),
    txt(1692, 72, "CLOCK TARGET  10 ns", 19, BLUE, 720, "middle"),
]

# Main measured period comparison.
p += [
    rect(72, 155, 1188, 410),
    txt(108, 207, "Minimum clock period", 31, INK, 740),
    txt(108, 244, "Lower is faster. Bars use a common 0–85 ns scale.", 20, MUTED),
    rect(970, 181, 248, 56, "#123b39", "#317b70", 12),
    txt(1094, 217, f"−{period_reduction:.2f}%", 30, GREEN, 750, "middle"),
]

bar_x, bar_w, bar_max = 342, 777, 85.0
for y, label, value, color in (
    (323, "Before decoder", BEFORE["period"], GOLD),
    (441, "After decoder", AFTER["period"], GREEN),
):
    p += [
        txt(108, y + 4, label, 21, color, 700),
        rect(bar_x, y - 30, bar_w, 51, "#24374f", "#24374f", 8),
        rect(bar_x, y - 30, bar_w * value / bar_max, 51, color, color, 8),
        txt(1213, y + 7, f"{value:.2f} ns", 29, INK, 730, "end"),
    ]

# Draw goal line after the bars, so its position remains visible.
target_x = bar_x + bar_w * TARGET / bar_max
p += [
    line(target_x, 282, target_x, 482, BLUE, 3, "8 8"),
    txt(target_x + 13, 510, "10 ns goal", 19, BLUE, 700),
    txt(108, 543, f"{period_saved:.2f} ns shorter period  •  estimated fmax {BEFORE['fmax']:.2f} → {AFTER['fmax']:.2f} MHz", 21, MUTED),
]

# Side cards keep unlike units separate.
p += [
    rect(1287, 155, 561, 195),
    txt(1321, 204, "Estimated maximum clock", 24, INK, 700),
    txt(1321, 252, f"{BEFORE['fmax']:.2f}", 34, GOLD, 700),
    txt(1435, 249, "→", 35, MUTED, 500),
    txt(1490, 252, f"{AFTER['fmax']:.2f} MHz", 34, GREEN, 740),
    txt(1321, 314, f"{frequency_ratio:.2f}× higher estimate", 21, MUTED),
    rect(1287, 370, 561, 195),
    txt(1321, 419, "Mapped cell area", 24, INK, 700),
    txt(1321, 466, f"{BEFORE['area']:,.0f}", 29, GOLD, 700),
    txt(1518, 463, "→", 31, MUTED),
    txt(1576, 466, f"{AFTER['area']:,.0f}", 29, GREEN, 740),
    txt(1321, 527, f"−{area_saved:,.0f} µm²  (−{area_reduction:.2f}%)", 21, MUTED),
]

# Architecture route before and after: endpoint types deliberately differ.
p += [
    txt(72, 624, "What changed in the worst path", 32, INK, 740),
    txt(72, 659, "The decoder removed the old high-fanout control bottleneck. The next slowest path is store data.", 20, MUTED),
    rect(72, 690, 863, 295),
    rect(956, 690, 892, 295),
    txt(106, 734, "BEFORE  •  79.02 ns", 24, GOLD, 740),
    txt(990, 734, "AFTER  •  22.07 ns", 24, GREEN, 740),
    node(107, 782, 289, 89, ["ex_mem_result[31]", "launch register"], GOLD),
    arrow(407, 827, 508, GOLD),
    node(520, 782, 370, 89, ["memory write-enable", "capture register"], GOLD),
    txt(107, 925, "Reported launch fanout: 2,053 loads", 21, INK, 650),
    txt(107, 954, "Large decode/control network fed the write enable.", 19, MUTED),
]

p += [
    node(988, 782, 179, 89, ["mem_wb_rd[1]", "launch"], GREEN),
    arrow(1174, 827, 1210),
    node(1220, 782, 190, 89, ["rs2 match", "comparison"], GREEN),
    arrow(1417, 827, 1452),
    node(1462, 782, 156, 89, ["store-data", "mux"], GREEN),
    arrow(1625, 827, 1659),
    node(1668, 782, 150, 89, ["RAM word 0", "bit 21 D"], GREEN),
    txt(990, 925, "Via m_store_data and memory_controller.write_data", 20, INK, 650),
    txt(990, 954, "Data input (D), not memory write enable (DE).", 19, MUTED),
]

# Deadline and reporting limits.
p += [
    rect(72, 1009, 1776, 123, "#182738", "#45637b", 16),
    txt(105, 1057, "10 ns target still missed", 24, RED, 740),
    txt(105, 1091, f"WNS  {BEFORE['wns']:.2f} → {AFTER['wns']:.2f} ns", 21, INK, 650),
    line(630, 1030, 630, 1112, STROKE, 2),
    txt(665, 1057, "Why 22.07 ns?", 24, BLUE, 740),
    txt(665, 1091, "19.87 ns data arrival + 2.19 ns setup ≈ 22.07 ns", 20, INK, 650),
    line(1260, 1030, 1260, 1112, STROKE, 2),
    txt(1295, 1057, "Total negative slack", 24, GOLD, 740),
    txt(1295, 1091, "TNS  −600,845.50 → −34,457.05 ns", 20, INK, 650),
    txt(72, 1171, "Evidence: fixed-commit EECS lab comparison and final OpenSTA/netlist excerpt. Identical synthesis settings; mapped-cell estimate, not post-layout timing.", 17, MUTED),
    '</svg>',
]

OUT.write_text("\n".join(p) + "\n")
print(OUT)
