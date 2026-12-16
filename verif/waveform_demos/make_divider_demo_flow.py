"""Draw the verified divider demo routes and RV32M special-case results."""

from pathlib import Path
from xml.sax.saxutils import escape


HERE = Path(__file__).resolve().parent
OUT = HERE / "divider-demo-flow.svg"
parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="980" viewBox="0 0 1600 980">']


def box(x, y, w, h, fill, stroke="#32475f", radius=16):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')


def txt(x, y, value, size=23, color="#f0f5fc", weight=400, family="Arial,Helvetica,sans-serif"):
    parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" font-weight="{weight}" font-family="{family}">{escape(value)}</text>')


def route(x, y, number, title, code, detail, output, color):
    box(x, y, 730, 225, "#172438")
    box(x + 22, y + 19, 49, 39, color, color, 9)
    txt(x + 37, y + 47, number, 24, "#07121f", 700)
    txt(x + 86, y + 49, title, 27, "#f0f5fc", 700)
    txt(x + 27, y + 94, code[0], 19, "#9ed5ff", 600, "Menlo,Consolas,monospace")
    if len(code) > 1:
        txt(x + 27, y + 120, code[1], 19, "#9ed5ff", 600, "Menlo,Consolas,monospace")
    txt(x + 27, y + 161, detail, 19, "#b9c9da")
    txt(x + 27, y + 198, output, 20, color, 700)


box(0, 0, 1600, 980, "#0b1422", "#0b1422", 0)
txt(54, 67, "RV32IM divider: four ways to demonstrate it", 43, weight=700)
txt(56, 105, "The direct test drives the divider; programs drive the entire five-stage processor.", 23, "#b9c9da")

route(52, 145, "1", "Type your own numbers",
      ["make -C verif tb-div_rem_live_tb", "TB_ARGS='+OP=DIV +A=50 +B=0'"],
      "div_rem_live_tb.sv → div_rem_unit.sv → expected RV32M answer",
      "Prints answer, execute-stage clocks, and TB PASS", "#62d7b3")
route(818, 145, "2", "Run the complete unit test",
      ["make -C verif tb-div_rem_unit_tb"],
      "Directed, randomized, length-pair, latency, and handshake checks",
      "Prints case count, coverage, errors, and TB PASS", "#80b8ff")
route(52, 395, "3", "Run processor applications",
      ["make -C verif sim TEST_DIR=divider_apps", "TEST=paired-division"],
      ".x program → top_tb → RV32IM core → divider wrapper",
      "Prints Test Passed, cycles, stalls, squashes, CPI", "#ffc977")
route(818, 395, "4", "Run a new C program",
      ["python3 verif/run_c.py path/to/program.c", "--expected 1"],
      "RV32IM GCC → .x image → same top_tb and processor",
      "Use normal C arithmetic; C divide-by-zero is undefined", "#c8a5ff")

box(52, 651, 1496, 278, "#14283a", "#48657d")
txt(80, 696, "Special-case handling inside div_rem_unit.sv", 29, weight=700)
txt(80, 729, "These results follow RV32M bit patterns; division by zero does not trap.", 20, "#b9c9da")

box(76, 752, 680, 146, "#1a3042")
txt(97, 788, "Dividend 50, divisor 0", 24, "#62d7b3", 700)
txt(98, 823, "DIV  →  −1       DIVU  →  4,294,967,295", 21, family="Menlo,Consolas,monospace")
txt(98, 861, "REM  →  50       REMU  →  50", 21, family="Menlo,Consolas,monospace")

box(781, 752, 741, 146, "#1a3042")
txt(802, 788, "Signed overflow: −2,147,483,648 ÷ −1", 24, "#ffc977", 700)
txt(802, 823, "DIV  →  −2,147,483,648", 21, family="Menlo,Consolas,monospace")
txt(802, 861, "REM  →  0    (DIVU/REMU are unsigned)", 21, family="Menlo,Consolas,monospace")

txt(54, 955, "Run from the repository root. For repeated inputs, reuse verif/obj_dir_div_rem_live_tb/Vdiv_rem_live_tb.", 18, "#92a9bf")
parts.append("</svg>")
OUT.write_text("\n".join(parts) + "\n")
print(OUT)
