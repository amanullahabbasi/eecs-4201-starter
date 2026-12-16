"""Draw the implemented RV32IM divider control flow and a checked dry run."""

from pathlib import Path
from xml.sax.saxutils import escape


HERE = Path(__file__).resolve().parent
RTL = (HERE / "../../code/div_rem_unit.sv").resolve().read_text()
WRAPPER = (HERE / "../../code/muldiv_unit.sv").resolve().read_text()
TRACE = (HERE / "divider-trace.txt").read_text()

# Fail rather than publish an outdated diagram after a structural RTL change.
for token in (
    "{IDLE, SETUP, RUN, FINISH, DONE}", "parameter int STEPS = 2",
    "assign cache_hit", "assign accept_special", "assign power_of_two_b",
    "assign exact_done", "assign done_o   = (state_q == DONE)",
    "DONE:    state_d = pick(accept_i, IDLE, DONE)",
):
    assert token in RTL, f"Divider RTL changed: {token}"
for token in ("assign take_request", "assign send_result", "div_rem_unit divider"):
    assert token in WRAPPER, f"Wrapper RTL changed: {token}"
for token in ("0000008e (142)", "00000006 (6)"):
    assert token in TRACE, f"Example trace changed: {token}"

BG = "#0a1221"
PANEL = "#14243a"
PANEL2 = "#1b3049"
WHITE = "#f4f8ff"
MUTED = "#abc1d9"
BLUE = "#6bb7ff"
CYAN = "#69dfd0"
GOLD = "#ffc46b"
GREEN = "#91e6a3"
PURPLE = "#c0aeff"
LINE = "#7189a7"


def rect(x, y, w, h, fill=PANEL, stroke="#38506a", radius=15):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')


def text(x, y, value, size=22, color=WHITE, weight=500, anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}" '
            f'font-family="Arial, Helvetica, sans-serif">{escape(str(value))}</text>')


def path(points, color=LINE, width=3, arrow=True, dash=False):
    d = "M " + " L ".join(f"{x},{y}" for x, y in points)
    end = ' marker-end="url(#arrow)"' if arrow else ""
    style = ' stroke-dasharray="7 7"' if dash else ""
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" '
            f'stroke-linejoin="round"{end}{style}/>')


def card(parts, x, y, w, h, heading, lines, accent=BLUE, fill=PANEL):
    parts.append(rect(x, y, w, h, fill))
    parts.append(rect(x + 13, y + 14, 7, h - 28, accent, accent, 3))
    parts.append(text(x + 34, y + 35, heading, 22, accent, 700))
    for index, line in enumerate(lines):
        parts.append(text(x + 34, y + 64 + 24 * index, line, 18, WHITE))


def svg_start(width, height):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<defs><marker id="arrow" markerWidth="10" markerHeight="10" refX="8" '
        'refY="3" orient="auto" markerUnits="strokeWidth"><path d="M0,0 L0,6 L9,3 z" '
        f'fill="{LINE}"/></marker></defs>',
        rect(0, 0, width, height, BG, BG, 0),
    ]


def flowchart():
    p = svg_start(1600, 1680)
    p += [
        text(70, 65, "RV32IM divider — implemented control flow", 42, WHITE, 700),
        text(70, 106, "One divider in execute • STEPS = 2 • two chained binary quotient decisions per RUN clock", 21, MUTED),
    ]
    card(p, 70, 148, 1460, 108, "From the processor to the divider", [
        "Decode identifies funct3 = 100/101/110/111. Forwarding supplies rs1 (dividend) and rs2 (divisor).",
        "muldiv_unit accepts start only when ready; it remembers DIV/REM as the active engine."
    ], CYAN, PANEL2)

    card(p, 570, 296, 500, 87, "IDLE  ·  ready = 1", [
        "Accept request; save original operands and operation."
    ], CYAN)
    card(p, 570, 412, 500, 100, "1  Cache hit?", [
        "valid + same dividend + same divisor + signedness"
    ], PURPLE)
    card(p, 570, 545, 500, 100, "2  Defined special case?", [
        "divisor = 0 or signed INT_MIN ÷ −1"
    ], GOLD)
    card(p, 570, 676, 500, 125, "SETUP  ·  normalize and align", [
        "Use magnitudes; count leading zeros in both inputs.",
        "s = clz(b) − clz(a); aligned = b << s; left = s + 1."
    ], BLUE)
    card(p, 570, 832, 500, 97, "3  Is |a| < |b|?", [
        "No division steps can produce a 1 quotient bit."
    ], GOLD)
    card(p, 570, 960, 500, 97, "4  Is |b| a power of two?", [
        "A shift and mask give exact magnitude results."
    ], GOLD)
    card(p, 570, 1090, 500, 147, "RUN  ·  2 decisions each clock", [
        "For j = 0,1: compare rem with aligned >> j;",
        "subtract if it fits; append 1 or 0 to quotient.",
        "Continue, or leave after last group / exact zero."
    ], BLUE)
    card(p, 570, 1270, 500, 112, "FINISH  ·  restore signs", [
        "Quotient sign = sign(a) XOR sign(b).",
        "Remainder sign = sign(a); cache both answers."
    ], CYAN)
    card(p, 570, 1414, 500, 120, "DONE  ·  registered answer", [
        "done = 1; result stays valid until accept = 1.",
        "Then return to IDLE. Reset cancels and clears cache."
    ], GREEN, "#20423c")

    # The right column shows every early or bypass result. A shared bus
    # conveys the three paths that go directly to DONE.
    card(p, 1135, 412, 390, 100, "HIT  →  DONE", [
        "Pick stored quotient or remainder."
    ], PURPLE, "#302b4b")
    card(p, 1135, 545, 390, 113, "SPECIAL  →  DONE", [
        "b = 0: q = all 1s, r = a.",
        "overflow: q = INT_MIN, r = 0. No trap."
    ], GOLD, "#453523")
    card(p, 1135, 832, 390, 100, "SMALL  →  DONE", [
        "q = 0; r = original dividend."
    ], GOLD, "#453523")
    card(p, 1135, 960, 390, 107, "POWER OF TWO  →  FINISH", [
        "q = |a| >> k; r = |a| & (|b| − 1)."
    ], GOLD, "#453523")
    card(p, 1135, 1090, 390, 147, "Exact-division exit", [
        "If rem becomes 0 after a RUN group",
        "and steps remain, append their zero bits",
        "to q and move directly to FINISH."
    ], GREEN, "#244238")

    card(p, 75, 412, 410, 231, "Instruction selector", [
        "100  DIV      signed quotient",
        "101  DIVU   unsigned quotient",
        "110  REM    signed remainder",
        "111  REMU  unsigned remainder",
        "Cache key omits quotient/rem choice."
    ], PURPLE, PANEL2)
    card(p, 75, 1090, 410, 147, "Working registers", [
        "rem starts at |a|; quo starts at 0.",
        "aligned starts at |b| << s.",
        "left counts quotient positions remaining."
    ], BLUE, PANEL2)
    card(p, 75, 1414, 410, 120, "Result handshake", [
        "Wrapper: send_result = done & accept.",
        "Blocked downstream → hold DONE and result."
    ], GREEN, PANEL2)

    # Main path; the repeated yes exits are labelled by their rightward arrows.
    for start, end in [(256, 296), (383, 412), (512, 545), (645, 676),
                       (801, 832), (929, 960), (1057, 1090),
                       (1237, 1270), (1382, 1414)]:
        p.append(path([(820, start), (820, end)]))
    for y in (462, 595, 880, 1008):
        p.append(path([(1070, y), (1135, y)], GOLD))
        p.append(text(1081, y - 10, "YES", 15, GOLD, 700))
    p.append(text(833, 535, "NO", 15, MUTED, 700))
    p.append(text(833, 669, "NO", 15, MUTED, 700))
    p.append(text(833, 823, "NO", 15, MUTED, 700))
    p.append(text(833, 953, "NO", 15, MUTED, 700))
    p.append(text(837, 1261, "last group / exact exit", 15, GREEN, 700))

    # Direct-DONE paths share a visible bus at the far right. The power-of-two
    # branch uses a separate route to FINISH because it needs sign correction.
    for y in (462, 596, 881):
        p.append(path([(1525, y), (1557, y)], GOLD, arrow=False))
    p.append(path([(1557, 462), (1557, 1473)], GOLD, arrow=False))
    p.append(path([(1557, 1473), (1070, 1473)], GOLD))
    p.append(text(1543, 1360, "direct DONE", 16, GOLD, 700, "end"))
    p.append(path([(1525, 1010), (1540, 1010), (1540, 1318), (1070, 1318)], CYAN))
    p.append(path([(1070, 1164), (1135, 1164)], GREEN, 2, False, True))
    p.append(text(75, 1606, "Latency (accept through done): cache/special 2 · small 3 · power-of-two 4 · normal ≤ 4 + ceil((s + 1)/2) clocks", 19, MUTED))
    p.append(text(75, 1640, "These are RV32M defined results; the divider does not raise divide-by-zero or overflow exceptions.", 19, MUTED))
    p.append("</svg>")
    (HERE / "divider-control-flow.svg").write_text("\n".join(p) + "\n")


def dry_run():
    p = svg_start(1800, 1150)
    p += [
        text(64, 69, "How two decisions per clock divide 1000 by 7", 43, WHITE, 700),
        text(64, 111, "A worked trace of the normal unsigned RUN path; values match paired-division.vcd", 22, MUTED),
    ]
    card(p, 62, 151, 1676, 148, "SETUP  ·  align the divisor once", [
        "1000 = binary 1111101000 (top bit 9); 7 = binary 111 (top bit 2). Shift difference s = 9 − 2 = 7.",
        "aligned divisor = 7 << 7 = 896; remainder = 1000; quotient = 0; positions left = s + 1 = 8."
    ], BLUE, PANEL2)

    columns = [
        (65, 134, "RUN clock"), (213, 260, "Two divisor trials"),
        (489, 660, "Compare / subtract in sequence"),
        (1165, 155, "Bits"), (1336, 155, "Remainder"),
        (1507, 125, "Quotient"), (1648, 105, "Left")
    ]
    for x, w, name in columns:
        p.append(rect(x, 343, w, 65, PANEL2, "#3e5876", 7))
        p.append(text(x + w / 2, 383, name, 19, WHITE, 700, "middle"))

    data = [
        ("1", "896, 448", "1000−896=104; 104<448 → no subtract", "1 0", "104", "2", "6"),
        ("2", "224, 112", "104<224; 104<112 → no subtract", "0 0", "104", "8", "4"),
        ("3", "56, 28", "104−56=48; 48−28=20", "1 1", "20", "35", "2"),
        ("4", "14, 7", "20−14=6; 6<7 → no subtract", "1 0", "6", "142", "0"),
    ]
    for index, row in enumerate(data):
        y = 421 + 111 * index
        p.append(rect(65, y, 1688, 94, PANEL if index % 2 == 0 else PANEL2, "#36506d", 9))
        for (x, w, _), value in zip(columns, row):
            color = GOLD if x in (213, 1165) else GREEN if x == 1507 else WHITE
            p.append(text(x + w / 2, y + 56, value, 21 if x != 489 else 20,
                          color, 700 if x in (65, 1165, 1507) else 500, "middle"))
    p.append(rect(65, 899, 1688, 190, "#1b3d3e", "#41998d", 16))
    p.append(text(90, 945, "Final result and reuse", 26, CYAN, 700))
    p.append(text(90, 984, "Quotient bits: 10 00 11 10 = 10001110₂ = 142. Remainder = 6.", 23, WHITE, 600))
    p.append(text(90, 1021, "Check: 1000 = (7 × 142) + 6. FINISH saves both answers in the one-entry buffer.", 22, WHITE))
    p.append(text(90, 1058, "Next REMU with the same operands hits the buffer and returns 6 without SETUP or RUN.", 22, GREEN, 600))
    p.append(text(65, 1128, "A RUN clock chains two binary compare/subtract decisions. Exact division can exit early if the remainder reaches zero.", 19, MUTED))
    p.append("</svg>")
    (HERE / "divider-run-example.svg").write_text("\n".join(p) + "\n")


if __name__ == "__main__":
    flowchart()
    dry_run()
