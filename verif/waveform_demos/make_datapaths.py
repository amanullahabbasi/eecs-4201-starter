"""Draw the checked-in RV32IM core and divider as hardware datapaths."""

from pathlib import Path
from xml.sax.saxutils import escape


HERE = Path(__file__).resolve().parent
CODE = HERE.parents[1] / "code"
CORE = (CODE / "rv_core.sv").read_text()
DIV = (CODE / "div_rem_unit.sv").read_text()
WRAPPER = (CODE / "muldiv_unit.sv").read_text()

# Keep diagrams tied to the implementation that they describe.
for token in ("muldiv_unit e_mdu1", "assign e_res = x_mdusel ? mdu_res : alu_res",
              "assign mdu_stall  = x_mdusel && !mdu_done", "assign mdu_accept =",
              ".rs1_i    (e_rs1data)", ".rs2_i    (e_rs2data)"):
    assert token in CORE, f"Core datapath changed: {token}"
for token in ("parameter int STEPS = 2", "logic [WIDTH:0]   rem_d, rem_q",
              "logic [WIDTH-1:0] quo_d, quo_q", "logic [WIDTH-1:0] aligned_d, aligned_q",
              "assign cache_hit", "assign accept_special", "assign power_of_two_b",
              "assign exact_done", "for (int j = 0; j < STEPS; j++)",
              "DONE:    state_d = pick(accept_i, IDLE, DONE)"):
    assert token in DIV, f"Divider datapath changed: {token}"
for token in ("assign request_is_div = funct3_i[2]", "div_rem_unit divider",
              "assign send_result = done_o && accept_i"):
    assert token in WRAPPER, f"Wrapper changed: {token}"

BG = "#0a1424"
PANEL = "#1b3049"
PANEL2 = "#213853"
WHITE = "#f6f9ff"
MUTED = "#b7c8dc"
BLUE = "#69baff"       # registers
ORANGE = "#ffbf75"     # arithmetic
TEAL = "#66dbd3"       # data paths
PURPLE = "#c6adff"     # control
GREEN = "#96e5a7"      # result
GOLD = "#ffe08a"       # bypass
EDGE = "#4a6784"
MARKERS = {TEAL: "teal", BLUE: "blue", ORANGE: "orange", PURPLE: "purple", GOLD: "gold"}


def rect(x, y, w, h, fill=PANEL, edge=EDGE, radius=14):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" '
            f'rx="{radius}" fill="{fill}" stroke="{edge}" stroke-width="2"/>')


def txt(x, y, value, size=20, color=WHITE, weight=500, anchor="start"):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" '
            f'font-family="Arial, Helvetica, sans-serif" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')


def route(points, color=TEAL, width=3, dashed=False, arrow=True):
    coords = " L ".join(f"{x} {y}" for x, y in points)
    dashes = ' stroke-dasharray="10 8"' if dashed else ""
    end = f' marker-end="url(#head-{MARKERS.get(color, "teal")})"' if arrow else ""
    return (f'<path d="M {coords}" fill="none" stroke="{color}" '
            f'stroke-width="{width}" stroke-linejoin="round"{dashes}{end}/>')


def start(w, h):
    markers = "".join(
        f'<marker id="head-{name}" viewBox="0 0 10 10" refX="9" refY="5" '
        f'markerWidth="8" markerHeight="8" orient="auto-start-reverse">'
        f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{color}"/></marker>'
        for color, name in MARKERS.items()
    )
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<defs>{markers}</defs>',
        rect(0, 0, w, h, BG, BG, 0),
    ]


def block(p, x, y, w, h, title, lines, accent=TEAL, fill=PANEL, fs=19):
    p.append(rect(x, y, w, h, fill))
    p.append(rect(x + 14, y + 15, 8, h - 30, accent, accent, 4))
    p.append(txt(x + 39, y + 42, title, 24, accent, 700))
    for i, value in enumerate(lines):
        p.append(txt(x + 39, y + 80 + 29 * i, value, fs, WHITE))


def register(p, x, y, label, subtitle):
    p.append(rect(x, y, 105, 226, "#1b3a57", BLUE, 8))
    p.append(txt(x + 52, y + 78, label, 18, BLUE, 700, "middle"))
    p.append(txt(x + 52, y + 120, "D  →  Q", 18, WHITE, 700, "middle"))
    p.append(txt(x + 52, y + 163, subtitle, 16, MUTED, 500, "middle"))


def core_datapath():
    p = start(2300, 1000)
    p += [
        txt(65, 72, "RV32IM core datapath — where the divider sits", 46, WHITE, 700),
        txt(65, 112, "One five-stage processor core. The multiply/divide unit is inside execute, beside the ordinary ALU.", 22, MUTED),
        txt(65, 160, "INSTRUCTION AND RESULT FLOW", 20, TEAL, 700),
    ]
    y = 190
    block(p, 65, y, 255, 226, "1  FETCH", ["PC selects address", "Read instruction", "fetch.sv + memory.sv"], TEAL)
    register(p, 335, y, "IF/ID", "hold/flush")
    block(p, 455, y, 300, 226, "2  DECODE", ["decode.sv identifies", "RV32M and funct3", "register_file reads rs1/rs2"], PURPLE)
    register(p, 770, y, "ID/EX", "hold/bubble")
    block(p, 890, y, 550, 226, "3  EXECUTE", ["forwarding selects current rs1/rs2", "ALU or muldiv_unit computes e_res", "funct3[2]: 0→multiply, 1→divide"], ORANGE)
    register(p, 1455, y, "EX/MEM", "bubble wait")
    block(p, 1575, y, 245, 226, "4  MEMORY", ["Load/store data", "memory stage", "uses ex_mem_result"], TEAL)
    register(p, 1835, y, "MEM/WB", "result")
    block(p, 1955, y, 280, 226, "5  WRITEBACK", ["Select ALU/MDU", "or load value", "write destination rd"], GREEN)
    for x1, x2 in ((320, 335), (440, 455), (755, 770), (875, 890),
                   (1440, 1455), (1560, 1575), (1820, 1835), (1940, 1955)):
        p.append(route([(x1, 303), (x2, 303)], TEAL, 3))

    p.append(txt(65, 477, "KEY HARDWARE AROUND EXECUTE", 20, TEAL, 700))
    block(p, 65, 505, 650, 254, "Operand forwarding", [
        "e_rs1data / e_rs2data come from ID/EX,",
        "EX/MEM, or MEM/WB via forwarding muxes.",
        "These values feed both the ALU and MDU."
    ], BLUE)
    block(p, 765, 505, 710, 254, "muldiv_unit wrapper", [
        "Selects mul_iter or div_rem_unit using funct3[2].",
        "Saves which engine owns the request; returns mdu_res.",
        "done_o stays valid until the core asserts accept_i."
    ], ORANGE)
    block(p, 1525, 505, 710, 254, "Stall and result acceptance", [
        "mdu_stall = x_mdusel & !mdu_done.",
        "Hold PC, IF/ID, ID/EX; bubble EX/MEM while waiting.",
        "On done: e_res selects mdu_res and enters EX/MEM."
    ], PURPLE)
    p.append(route([(715, 628), (765, 628)], TEAL))
    p.append(route([(1475, 628), (1525, 628)], PURPLE, dashed=True))
    p.append(route([(1120, 505), (1120, 455), (1160, 455), (1160, 416)], ORANGE))
    p.append(txt(65, 840, "Solid arrow: data path", 19, TEAL, 700))
    p.append(txt(375, 840, "Dashed arrow: control / handshake", 19, PURPLE, 700))
    p.append(txt(65, 897, "The core instantiates one muldiv_unit. It contains one mul_iter and one div_rem_unit; the divider has no separate processor core.",
                 20, MUTED))
    p.append(txt(65, 933, "Source: code/rv_core.sv, code/muldiv_unit.sv, code/stall_flush_logic.sv. This is the RTL-level datapath, not a gate-level netlist.",
                 19, MUTED))
    p.append("</svg>")
    (HERE / "rv32im-core-datapath.svg").write_text("\n".join(p) + "\n")


def divider_datapath():
    p = start(2300, 1630)
    p += [
        txt(65, 70, "RV32IM divider — register and arithmetic datapath", 45, WHITE, 700),
        txt(65, 111, "Actual RTL blocks in div_rem_unit.sv  •  WIDTH=32  •  STEPS=2 quotient decisions per RUN clock", 21, MUTED),
        txt(65, 158, "REQUEST, STORED OPERANDS, AND BYPASSES", 20, TEAL, 700),
    ]
    block(p, 65, 185, 380, 195, "Input ports", [
        "dividend_i = rs1; divisor_i = rs2", "funct3_i: DIV, DIVU, REM, REMU",
        "start_i, clk, rst, accept_i"
    ], TEAL)
    block(p, 485, 185, 480, 195, "Request and special-case logic", [
        "accept = start_i & ready_o & DIVOP", "b=0 or signed INT_MIN/−1: defined result",
        "cache key: a, b, signedness"
    ], PURPLE)
    block(p, 1005, 185, 470, 195, "Saved input registers", [
        "dividend_q, divisor_q", "signed_q, want_rem_q",
        "Capture once; stable during calculation"
    ], BLUE)
    block(p, 1515, 185, 720, 195, "Bypass results", [
        "Cache hit: stored quotient or remainder", "Special case: defined RISC-V result",
        "Both routes skip SETUP and RUN"
    ], GOLD)
    p.append(route([(445, 282), (485, 282)]))
    p.append(route([(965, 282), (1005, 282)]))
    p.append(route([(965, 282), (985, 282), (985, 400), (1490, 400),
                    (1490, 310), (1515, 310)], GOLD))

    p.append(txt(65, 420, "NORMAL DIVISION PATH — REGISTERS SEPARATE CLOCKS; ARITHMETIC BETWEEN THEM", 20, TEAL, 700))
    block(p, 65, 475, 465, 260, "SETUP combinational logic", [
        "Convert signed inputs to magnitudes", "Count leading zeros; align b << s",
        "s = clz(b) − clz(a); left = s + 1", "Check |a|<|b| and power-of-two b",
        "Power-of-two: quotient shift, rem mask"
    ], ORANGE)
    block(p, 570, 475, 465, 260, "Working registers", [
        "rem_q: 33-bit partial remainder", "quo_q: 32-bit partial quotient",
        "aligned_q: shifted divisor", "left_q: decisions remaining",
        "Loaded in SETUP; updated each RUN clock"
    ], BLUE)
    block(p, 1075, 475, 525, 260, "RUN decision 0", [
        "Compare rem with aligned_q", "If it fits, subtract aligned_q",
        "Append 1 or 0 to partial quotient", "Intermediate result feeds decision 1",
        "Combinational hardware in same clock"
    ], ORANGE)
    block(p, 1640, 475, 595, 260, "RUN decision 1", [
        "Compare updated rem with aligned_q >> 1", "If it fits, subtract shifted divisor",
        "Append the second quotient bit", "Update rem_q/quo_q at next clock edge",
        "Shift aligned_q >> 2; decrement left_q"
    ], ORANGE)
    p.append(route([(1240, 380), (1240, 450), (295, 450), (295, 475)], TEAL))
    for x1, x2 in ((530, 570), (1035, 1075), (1600, 1640)):
        p.append(route([(x1, 605), (x2, 605)], TEAL))
    p.append(route([(1935, 735), (1935, 782), (802, 782), (802, 735)], BLUE))
    p.append(txt(1085, 773, "feedback: next rem, quotient, aligned divisor, steps", 18, BLUE, 700))

    p.append(txt(65, 851, "FINISH AND RESULT DELIVERY", 20, TEAL, 700))
    block(p, 65, 880, 470, 240, "Fast-path and early-exit gates", [
        "Small dividend: q=0, r=original a", "Power-of-two b: shift + mask in SETUP",
        "Exact zero rem: append remaining 0 bits", "These avoid unnecessary RUN decisions"
    ], GOLD)
    block(p, 575, 880, 465, 240, "FINISH sign correction", [
        "Quotient sign = sign(a) XOR sign(b)", "Remainder sign = sign(a)",
        "final_quo and final_rem are both formed", "funct3 selects which answer to return"
    ], ORANGE)
    block(p, 1080, 880, 525, 240, "One-entry result buffer", [
        "Stores original a, b and signedness", "Stores final quotient and remainder",
        "Next matching DIV↔REM reuses answer", "Miss replaces the one stored pair"
    ], BLUE)
    block(p, 1645, 880, 590, 240, "Result mux + result_q register", [
        "Choose cache, special, small, or FINISH", "result_q holds selected 32-bit answer",
        "DONE: done_o=1, result_o=result_q", "Hold until accept_i; then return IDLE"
    ], GREEN, "#1e3d3f")
    p.append(route([(1935, 735), (1935, 830), (805, 830), (805, 880)], ORANGE))
    p.append(route([(1040, 1001), (1080, 1001)], TEAL))
    p.append(route([(1605, 1001), (1645, 1001)], GOLD))
    p.append(route([(810, 1120), (810, 1150), (1940, 1150), (1940, 1120)], GREEN))
    p.append(txt(1200, 1141, "final_result also writes result_q directly", 17, GREEN, 700))
    p.append(route([(1875, 380), (1875, 415), (2265, 415), (2265, 1005), (2235, 1005)], GOLD))
    p.append(txt(2020, 403, "direct result bypass", 17, GOLD, 700))

    p.append(rect(65, 1190, 2170, 322, "#22314e", EDGE))
    p.append(txt(92, 1237, "Control signals from the five-state FSM", 26, PURPLE, 700))
    stages = [
        (92, "IDLE", "ready=1; take start"),
        (520, "SETUP", "load aligned working state"),
        (948, "RUN", "two decisions per clock"),
        (1376, "FINISH", "restore signs; fill buffer"),
        (1804, "DONE", "valid result; await accept"),
    ]
    for x, title, subtitle in stages:
        p.append(rect(x, 1275, 390, 126, PANEL2, PURPLE, 12))
        p.append(txt(x + 18, 1319, title, 24, PURPLE, 700))
        p.append(txt(x + 18, 1361, subtitle, 18, WHITE))
    for x in (482, 910, 1338, 1766):
        p.append(route([(x, 1338), (x + 38, 1338)], PURPLE, dashed=True))
    p.append(txt(92, 1460, "RUN loops until left is exhausted or rem becomes zero after a decision group; reset clears state and invalidates the buffer.",
                 20, MUTED))
    p.append(txt(65, 1560, "Blue = clocked registers   •   Orange = arithmetic/selection   •   Gold = fast or bypass path   •   Purple = control   •   Green = valid result", 20, MUTED))
    p.append(txt(65, 1594, "Source: code/div_rem_unit.sv and code/muldiv_unit.sv. This is an RTL block diagram, not a gate-level critical-path report.", 19, MUTED))
    p.append("</svg>")
    (HERE / "divider-hardware-datapath.svg").write_text("\n".join(p) + "\n")


if __name__ == "__main__":
    core_datapath()
    divider_datapath()
