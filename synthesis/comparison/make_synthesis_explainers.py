"""Make explanatory synthesis diagrams from the archived comparison values.

The measured Stage 2/4 numbers are shared with make_comparison.py. The earlier
STEPS sweep comes from DIVIDER_UPGRADE.md and is explicitly labeled as ABC.
"""

from pathlib import Path
from xml.sax.saxutils import escape

from make_comparison import STAGE2, STAGE4


HERE = Path(__file__).resolve().parent
ARCHIVE = (HERE.parents[1] / "DIVIDER_UPGRADE.md").read_text()
for marker in ("| STEPS=1 | 509,022 | 5,953 |", "| STEPS=2 | 511,612 | 6,058 |",
               "| STEPS=3 | 515,401 | 6,109 |", "| STEPS=4 | 514,352 | 8,108 |"):
    assert marker in ARCHIVE, "Archived STEPS results changed; update the diagram"

BG = "#091323"
PANEL = "#1b314a"
PANEL2 = "#183047"
WHITE = "#f5f9ff"
MUTED = "#b1c5d9"
BLUE = "#68b6ff"
ORANGE = "#ffb35c"
GREEN = "#8be3ad"
TEAL = "#67d9ce"
PURPLE = "#c5adff"
RED = "#ff8585"
EDGE = "#415f7d"


def rect(x, y, w, h, fill=PANEL, stroke=EDGE, radius=16):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')


def txt(x, y, value, size=22, color=WHITE, weight=500, anchor="start"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" '
            f'font-family="Arial, Helvetica, sans-serif" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')


def line(x1, y1, x2, y2, color=EDGE, width=3):
    return (f'<path d="M {x1} {y1} L {x2} {y2}" fill="none" '
            f'stroke="{color}" stroke-width="{width}"/>')


def svg(w, h):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}">', rect(0, 0, w, h, BG, BG, 0)]


def labeled_box(parts, x, y, w, h, title, lines, accent):
    parts.append(rect(x, y, w, h))
    parts.append(rect(x + 14, y + 16, 8, h - 32, accent, accent, 4))
    parts.append(txt(x + 38, y + 40, title, 24, accent, 700))
    for i, content in enumerate(lines):
        parts.append(txt(x + 38, y + 76 + 27 * i, content, 18, WHITE))


def bar(parts, x, y, label, value, max_value, w, color, formatted):
    parts.append(txt(x, y, label, 18, color, 700))
    parts.append(txt(x + w, y, formatted, 19, WHITE, 700, "end"))
    parts.append(rect(x, y + 14, w, 22, "#30435a", "#30435a", 5))
    parts.append(rect(x, y + 14, w * value / max_value, 22, color, color, 5))


def measurement_panel(parts, x, title, unit, a, b, maximum, fmt, takeaway):
    parts.append(rect(x, 385, 520, 322))
    parts.append(txt(x + 25, 432, title, 26, WHITE, 700))
    parts.append(txt(x + 25, 462, unit, 17, MUTED))
    bar(parts, x + 25, 505, "Stage 2 RV32I", a, maximum, 470, BLUE, fmt(a))
    bar(parts, x + 25, 595, "Stage 4 RV32IM", b, maximum, 470, ORANGE, fmt(b))
    parts.append(txt(x + 25, 681, takeaway, 20, GREEN, 700))


def synthesis_story():
    p = svg(1800, 1510)
    p += [
        txt(65, 72, "Synthesis: what the reports tell us", 46, WHITE, 700),
        txt(65, 113, "The tool flow turns SystemVerilog into a mapped hardware estimate, then checks timing.", 22, MUTED),
        txt(65, 158, "HOW THE COURSE FLOW WORKS", 19, TEAL, 700),
    ]
    steps = [
        (65, "1  RTL source", ["Five-stage rv_core plus", "RV32M multiply/divide RTL"]),
        (498, "2  Synthesis", ["Yosys/Slang elaborates", "and optimizes the logic"]),
        (931, "3  Technology map", ["ABC maps gates using the", "Sky130 standard-cell library"]),
        (1364, "4  Timing check", ["OpenSTA estimates paths", "against a 10 ns target"]),
    ]
    for x, title, body in steps:
        labeled_box(p, x, 183, 371, 150, title, body, TEAL)
    for x in (436, 869, 1302):
        p.append(line(x, 258, x + 62, 258, TEAL))
        p.append(txt(x + 30, 249, "→", 28, TEAL, 700, "middle"))

    p.append(txt(65, 366, "MEASURED WHOLE-CORE COMPARISON", 19, TEAL, 700))
    a2, a4 = STAGE2["area"], STAGE4["area"]
    period2, period4 = STAGE2["period"], STAGE4["period"]
    measurement_panel(p, 65, "Mapped cell area", "µm² · more cells use more silicon", a2, a4,
                      550000, lambda v: f"{v:,.0f} µm²", "+62,989 µm²  /  +13.58%")
    measurement_panel(p, 640, "Minimum clock period", "ns · lower is faster", period2, period4,
                      85, lambda v: f"{v:.2f} ns", "+56.70 ns  /  3.54× longer")
    measurement_panel(p, 1215, "Estimated max clock", "MHz · higher is faster", STAGE2["fmax"], STAGE4["fmax"],
                      50, lambda v: f"{v:.2f} MHz", "44.81 → 12.66 MHz")

    p.append(rect(65, 744, 1670, 262))
    p.append(txt(91, 791, "Timing at the 10 ns target", 27, WHITE, 700))
    p.append(txt(91, 836, "Metric", 18, MUTED, 700))
    p.append(txt(650, 836, "Stage 2", 18, BLUE, 700))
    p.append(txt(1220, 836, "Stage 4", 18, ORANGE, 700))
    rows = [
        (877, "WNS — worst negative slack", f'{STAGE2["wns"]:.2f} ns', f'{STAGE4["wns"]:.2f} ns'),
        (921, "TNS — sum of negative slack", f'{STAGE2["tns"]:,.2f} ns', f'{STAGE4["tns"]:,.2f} ns'),
        (965, "Reported max path, flop IDs", f'{STAGE2["start"]} → {STAGE2["end"]}',
         f'{STAGE4["start"]} → {STAGE4["end"]}'),
    ]
    for y, label, s2, s4 in rows:
        p.append(txt(91, y, label, 20, WHITE))
        p.append(txt(650, y, s2, 20, BLUE, 700))
        p.append(txt(1220, y, s4, 20, RED if y != 965 else ORANGE, 700))

    p.append(rect(65, 1042, 1670, 295, "#183b3e", "#439b98"))
    p.append(txt(91, 1093, "How to explain the result", 28, GREEN, 700))
    p.append(txt(91, 1135, "Area: Stage 4 adds arithmetic units, control, and stored state for RV32M.", 22, WHITE))
    p.append(txt(91, 1173, "Timing: both reports miss 10 ns; Stage 4's estimated worst path is much longer.", 22, WHITE))
    p.append(txt(91, 1211, "The flip-flop IDs do not reveal the RTL path, so this comparison cannot blame the divider alone.", 21, WHITE))
    p.append(txt(91, 1251, "Stage 4 sequential/combinational area was not shown; those components cannot be compared here.", 21, WHITE))
    p.append(txt(91, 1296, "These are mapped-cell estimates, not a measured physical chip frequency.", 19, MUTED))

    p.append(txt(65, 1393, "Source: submitted Stage 2 report + Dec 16 Stage 4 lab screenshots in this folder.", 19, MUTED))
    p.append(txt(65, 1428, "The screenshots alone do not prove every flow setting matched. The separate archived Stage 2 log uses a different area baseline.",
                 19, MUTED))
    p.append(txt(65, 1465, "WNS = required arrival − actual arrival; TNS adds negative slack across violating endpoints.",
                 19, MUTED))
    p.append("</svg>")
    (HERE / "synthesis-explained.svg").write_text("\n".join(p) + "\n")


def architecture_tradeoffs():
    p = svg(1800, 1500)
    p += [
        txt(65, 70, "Divider architecture: speed costs hardware", 45, WHITE, 700),
        txt(65, 109, "These are qualitative hardware explanations; the whole-core area report does not isolate each feature.", 21, MUTED),
        rect(65, 155, 1670, 590),
        txt(92, 203, "Feature", 21, TEAL, 700),
        txt(518, 203, "What it improves", 21, TEAL, 700),
        txt(1094, 203, "What hardware it adds", 21, TEAL, 700),
    ]
    rows = [
        (258, "Divisor alignment", "Skips leading quotient decisions", "Leading-zero logic and a variable shifter"),
        (343, "Two decisions / clock", "Fewer RUN clocks", "Two dependent compare/subtract stages"),
        (428, "Power-of-two path", "Skips iterative RUN entirely", "Detector, shifter, mask, selection logic"),
        (513, "Exact-division exit", "Skips remaining zero quotient bits", "Zero detector and quotient shift"),
        (598, "One-entry result cache", "Reuses quotient and remainder", "128 data bits + 2 flags, comparators, muxes"),
        (683, "Iterative core", "Reuses arithmetic over clocks", "Busy cycles and processor stalls"),
    ]
    for y, feature, benefit, hardware in rows:
        p.append(line(91, y - 36, 1709, y - 36, EDGE, 1))
        p.append(txt(92, y, feature, 21, WHITE, 700))
        p.append(txt(518, y, benefit, 20, GREEN))
        p.append(txt(1094, y, hardware, 20, ORANGE))

    p.append(txt(65, 794, "WHY TWO DECISIONS PER CLOCK?", 20, TEAL, 700))
    p.append(rect(65, 816, 1670, 187))
    p.append(txt(91, 867, "1 step:", 22, BLUE, 700))
    p.append(txt(215, 867, "Register  →  compare/subtract  →  Register", 22, WHITE))
    p.append(txt(91, 925, "2 steps:", 22, ORANGE, 700))
    p.append(txt(215, 925, "Register  →  decision 1  →  decision 2  →  Register", 22, WHITE))
    p.append(txt(91, 973, "Fewer division clocks, but more combinational work must fit in each clock.", 20, MUTED))

    p.append(txt(65, 1055, "ARCHIVED STEPS SWEEP — ABC ESTIMATE, NOT OPENSTA", 20, TEAL, 700))
    p.append(rect(65, 1080, 1670, 292))
    for x, title in ((92, "Decisions / clock"), (526, "Estimated core area"),
                     (1148, "ABC path estimate")):
        p.append(txt(x, 1129, title, 20, MUTED, 700))
    sweep = [(1, 509022, 5.953), (2, 511612, 6.058),
             (3, 515401, 6.109), (4, 514352, 8.108)]
    for i, (steps, area, delay) in enumerate(sweep):
        y = 1181 + i * 51
        if steps == 2:
            p.append(rect(85, y - 32, 1625, 41, "#245146", "#245146", 7))
        color = GREEN if steps == 2 else WHITE
        p.append(txt(102, y, f"STEPS={steps}", 20, color, 700))
        p.append(txt(526, y, f"{area:,} µm²", 20, color))
        p.append(txt(1148, y, f"{delay:.3f} ns", 20, color))
        if steps == 2:
            p.append(txt(1530, y, "default", 18, GREEN, 700))

    p.append(txt(65, 1426, "This sweep used an earlier divider revision. Its ABC delay is not the latest Stage 4 OpenSTA minimum period.", 20, MUTED))
    p.append(txt(65, 1462, "The 4-step ABC delay rises sharply; the 2-step choice balances fewer RUN clocks with a shorter arithmetic chain.", 20, MUTED))
    p.append("</svg>")
    (HERE / "divider-architecture-tradeoffs.svg").write_text("\n".join(p) + "\n")


if __name__ == "__main__":
    synthesis_story()
    architecture_tradeoffs()
