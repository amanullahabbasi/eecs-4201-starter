"""One oral-demo poster for the actual RV32IM divider architecture."""

from pathlib import Path
from xml.sax.saxutils import escape


HERE = Path(__file__).resolve().parent
RTL = (HERE / "../../code/div_rem_unit.sv").resolve().read_text()
TRACE = (HERE / "divider-trace.txt").read_text()
for marker in (
    "parameter int STEPS = 2", "{IDLE, SETUP, RUN, FINISH, DONE}",
    "assign cache_hit", "assign accept_special", "assign a_lt_b",
    "assign power_of_two_b", "assign exact_done", "assign done_o   = (state_q == DONE)",
    "DONE:    state_d = pick(accept_i, IDLE, DONE)",
):
    assert marker in RTL, f"Divider changed; review master diagram: {marker}"
for marker in ("0000008e (142)", "00000006 (6)"):
    assert marker in TRACE, f"Recorded demo changed: {marker}"

W, H = 2400, 2580
BG = "#091321"
PANEL = "#14243a"
PANEL2 = "#1b3049"
INK = "#f3f7fd"
MUTED = "#aec3d9"
BLUE = "#75b7ff"
TEAL = "#63ddc4"
ORANGE = "#ffc275"
GREEN = "#9be4a2"
PURPLE = "#c6b0ff"
STROKE = "#3b536e"
parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']


def rect(x, y, w, h, fill=PANEL, border=STROKE, r=15, line=2):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{border}" stroke-width="{line}"/>')


def text(x, y, label, size=26, color=INK, weight=400, anchor="start", mono=False):
    font = "Menlo,Consolas,monospace" if mono else "Arial,Helvetica,sans-serif"
    parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" font-family="{font}">{escape(str(label))}</text>')


def line(x1, y1, x2, y2, color=STROKE, width=3):
    parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}"/>')


def arrow(x1, y1, x2, y2, color=BLUE):
    line(x1, y1, x2, y2, color, 4)
    if x2 > x1:
        points = f"{x2},{y2} {x2-15},{y2-9} {x2-15},{y2+9}"
    else:
        points = f"{x2},{y2} {x2-9},{y2-15} {x2+9},{y2-15}"
    parts.append(f'<polygon points="{points}" fill="{color}"/>')


def section(y, number, heading, note):
    rect(52, y, 2296, 58, "#1b3049", "#1b3049", 11)
    text(77, y + 39, f"{number}  {heading}", 29, INK, 700)
    text(2323, y + 38, note, 19, MUTED, 400, "end")


def card(x, y, w, h, title, body, accent=BLUE):
    rect(x, y, w, h)
    rect(x + 16, y + 15, 7, h - 30, accent, accent, 3, 0)
    text(x + 43, y + 43, title, 26, accent, 700)
    for i, entry in enumerate(body):
        text(x + 43, y + 80 + 34 * i, entry, 21, INK)


def bit_row(x, y, label, bits, accent_start=None, highlight=None):
    text(x, y + 58, label, 29, INK, 700)
    base_x = x + 350
    for i, bit in enumerate(bits):
        accent = ORANGE if highlight is not None and i >= highlight else BLUE
        fill = "#493522" if accent == ORANGE and bit == "1" else "#243858" if bit == "1" else "#17243a"
        rect(base_x + i * 113, y, 98, 94, fill, accent, 13, 3)
        text(base_x + i * 113 + 49, y + 63, bit, 55, INK, 700, "middle", True)


def normal_rows():
    rem, quo, aligned, left = 1000, 0, 7 << 7, 8
    rows = []
    for cycle in range(1, 5):
        trials = (aligned, aligned >> 1)
        bits = []
        for trial in trials:
            fits = rem >= trial
            if fits:
                rem -= trial
            quo = (quo << 1) | int(fits)
            bits.append(int(fits))
        left -= 2
        rows.append((cycle, trials, "".join(map(str, bits)), rem, quo, left))
        aligned >>= 2
    assert rows == [
        (1, (896, 448), "10", 104, 2, 6),
        (2, (224, 112), "00", 104, 8, 4),
        (3, (56, 28), "11", 20, 35, 2),
        (4, (14, 7), "10", 6, 142, 0),
    ]
    assert 1000 == 7 * quo + rem
    return rows


rect(0, 0, W, H, BG, BG, 0, 0)
text(58, 71, "RV32IM DIVIDER — ONE MASTER EXPLANATION", 46, INK, 700)
text(61, 115, "Operands → path choice → two-bit-per-clock dry run → bit shift shortcut → edge cases → done/accept", 24, MUTED)
rect(55, 136, 2288, 52, "#1a3b3c", "#317d79", 9)
text(76, 171, "Implemented RTL: code/div_rem_unit.sv   •   32-bit operands   •   STEPS = 2   •   results follow RV32M", 23, TEAL, 700)

section(215, "1", "What comes in, and what the instruction asks for", "The processor sends register values from the execute stage")
card(58, 295, 540, 187, "Dividend a  ·  rs1", [
    "Number being divided: 1000", "32 bits; signed for DIV/REM",
    "Saved when start and ready are high"
], BLUE)
card(638, 295, 540, 187, "Divisor b  ·  rs2", [
    "Number dividing a: 7", "32 bits; b = 0 is handled separately",
    "Saved with a on request acceptance"
], TEAL)
card(1218, 295, 540, 187, "funct3 selects output", [
    "100 DIV     101 DIVU", "110 REM   111 REMU",
    "DIV/REM signed; U variants unsigned"
], PURPLE)
card(1798, 295, 540, 187, "Clocked interface", [
    "IDLE: ready = 1; start requests work", "busy while the operation is held",
    "DONE: done = 1 until accept = 1"
], GREEN)
for x in (598, 1178, 1758):
    arrow(x + 7, 386, x + 33, 386, TEAL)

section(515, "2", "Which hardware path wins?", "Priority follows the state machine in the checked-in RTL")
routes = [
    (58, "1  Cache hit", ["Same a, b, signedness", "Select stored quotient", "or remainder → DONE"], PURPLE),
    (522, "2  Defined result", ["b = 0 or signed", "INT_MIN ÷ −1", "Direct result → DONE"], ORANGE),
    (986, "3  Small dividend", ["|a| < |b|", "quotient 0; remainder a", "SETUP → DONE"], BLUE),
    (1450, "4  Power of two", ["|b| = 2ᵏ", "shift and mask", "SETUP → FINISH"], TEAL),
    (1914, "5  Normal route", ["Normalize signs; CLZ-align b", "RUN compare/subtract", "FINISH → DONE"], GREEN),
]
for x, title, body, color in routes:
    card(x, 595, 426, 162, title, body, color)

section(790, "3", "Normal dry run: DIVU 1000 ÷ 7", "This is the four-RUN-clock example in paired-division.vcd")
rect(58, 865, 2282, 102, PANEL2)
text(83, 905, "SETUP: 1000 has top bit 9; 7 has top bit 2. Align 7 left by 7 positions: 7 × 128 = 896.", 25)
text(83, 944, "Start remainder = 1000, quotient = 0, positions left = 8. Each RUN clock makes two decisions.", 24, MUTED)
headers = [(83, "RUN clock"), (330, "Two divisor trials"), (900, "What happens"),
           (1740, "Bits"), (1910, "Quotient"), (2135, "Remainder")]
for x, label in headers:
    text(x, 1020, label, 21, MUTED, 700)
line(77, 1036, 2324, 1036)
explanations = [
    "1000 − 896 = 104; 448 does not fit",
    "224 and 112 do not fit into 104",
    "104 − 56 = 48; 48 − 28 = 20",
    "20 − 14 = 6; 7 does not fit",
]
for i, (cycle, trials, bits, rem, quo, left) in enumerate(normal_rows()):
    y = 1054 + i * 68
    rect(76, y, 2250, 58, PANEL if i % 2 == 0 else PANEL2, "#2d465f", 8, 1)
    text(133, y + 39, str(cycle), 25, INK, 700)
    text(330, y + 39, f"{trials[0]}, {trials[1]}", 25, ORANGE, 700)
    text(900, y + 39, explanations[i], 23)
    text(1740, y + 39, bits[0] + "  " + bits[1], 29, GREEN, 700, mono=True)
    text(1910, y + 39, str(quo), 26, GREEN, 700)
    text(2135, y + 39, str(rem), 26, TEAL, 700)
rect(77, 1341, 2248, 69, "#1b3d3c", "#388d86", 9)
text(103, 1386, "Quotient bits  10 | 00 | 11 | 10  =  10001110₂  =  142", 29, GREEN, 700)
text(1511, 1386, "Check: 1000 = 7 × 142 + 6", 27, TEAL, 700)

section(1440, "4", "Simple bit picture: 50 ÷ 8", "Power-of-two shortcut; no RUN loop is needed")
text(81, 1530, "8 = 2³, so shift the dividend right 3 places for the quotient. Keep the dropped 3 bits for the remainder.", 23)
bit_row(83, 1565, "Dividend 50", "00110010", highlight=5)
arrow(805, 1672, 805, 1720, TEAL)
text(840, 1701, "shift right by 3", 23, TEAL, 700)
bit_row(83, 1731, "50 >> 3", "00000110")
rect(1390, 1565, 930, 274, "#1b3049", "#42749a")
text(1422, 1610, "Hardware calculation", 29, BLUE, 700)
text(1422, 1656, "quotient = 50 >> 3 = 6", 27)
text(1422, 1700, "remainder = 50 & (8 − 1) = 2", 27)
text(1422, 1744, "Dropped bits: 010₂ = 2", 25, ORANGE)
text(1422, 1793, "Check: 50 = 8 × 6 + 2", 27, GREEN, 700)

section(1870, "5", "Signs, special cases, and result delivery", "No divide-by-zero or overflow trap is raised")
card(58, 1950, 730, 244, "Division by zero · a = 50, b = 0", [
    "DIV  → −1; DIVU → 4,294,967,295", "Both are the same all-ones bit pattern.",
    "REM and REMU → original dividend 50", "This path skips SETUP and RUN."
], ORANGE)
card(821, 1950, 730, 244, "Signed overflow · INT_MIN ÷ −1", [
    "DIV → −2,147,483,648", "REM → 0; these are defined RV32M results.",
    "Example signed normal: −1000 ÷ 7", "DIV → −142 and REM → −6."
], PURPLE)
card(1584, 1950, 756, 244, "FINISH, cache, and DONE", [
    "Correct quotient/remainder signs.", "Save both for the same operand pair.",
    "Result stays valid while accept = 0.", "On accept = 1, return to IDLE."
], GREEN)

section(2235, "6", "Edge cases the professor may ask you to trace", "Arithmetic and interface behavior")
rect(58, 2312, 1110, 185, PANEL2)
text(87, 2354, "Arithmetic", 25, BLUE, 700)
text(87, 2392, "2 ÷ 7 → quotient 0, remainder 2  (small dividend)", 22)
text(87, 2431, "0 ÷ 7 → quotient 0, remainder 0", 22)
text(87, 2470, "384 ÷ 3 → remainder 0; pad zero bits → quotient 128", 22)
rect(1202, 2312, 1138, 185, PANEL2)
text(1231, 2354, "Control and reuse", 25, TEAL, 700)
text(1231, 2392, "1000 ÷ 7 then 1000 % 7 → cached remainder 6", 22)
text(1231, 2431, "Reset cancels RUN and clears the one-entry buffer.", 22)
text(1231, 2470, "Busy rejects a new start; DONE holds until accept.", 22)

text(60, 2542, "Source: code/div_rem_unit.sv  •  Recorded example: verif/waveform_demos/divider-trace.txt  •  Live commands: verif/DIVIDER_DEMO_COMMANDS.md", 20, MUTED)
parts.append("</svg>")
out = HERE / "divider-master.svg"
out.write_text("\n".join(parts) + "\n")
print(out)
