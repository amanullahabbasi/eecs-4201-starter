"""Create the divider verification visuals from the checked-in test sources."""

from pathlib import Path

from make_divider_design import (
    BG, BLUE, CYAN, GOLD, GREEN, LINE, MUTED, PANEL, PANEL2, PURPLE,
    WHITE, card, path, rect, svg_start, text,
)


HERE = Path(__file__).resolve().parent
VERIF = HERE.parent
TB = (VERIF / "div_rem_unit_tb.sv").read_text()
WRAPPER_TB = (VERIF / "muldiv_handshake_tb.sv").read_text()
APPS = VERIF / "tests" / "divider_apps"

for marker in (
    "function automatic word_t reference_result", "function automatic int expected_latency",
    "for (int i = 0; i < 16; i++)", "for (int la = 0; la <= WIDTH; la++)",
    "for (int n = 0; n < 400; n++)", "for (int n = 0; n < 1500; n++)",
    "if (EXHAUSTIVE)", "held divider result changed", "reset in the middle",
    "length_pairs=%0d/%0d", "$display(\"TB PASS\")",
):
    assert marker in TB, f"Testbench changed: {marker}"
for marker in ("held_result(3'b000", "held_result(3'b101", "held_result(3'b111"):
    assert marker in WRAPPER_TB, f"Wrapper test changed: {marker}"
for name in (
    "paired-division", "exact-division", "power-two-scale", "scale-average",
    "prime-check", "gcd-euclid",
):
    assert (APPS / f"{name}.txt").is_file() and (APPS / f"{name}.x").is_file()


def box_card(parts, x, y, w, h, title, lines, accent):
    card(parts, x, y, w, h, title, lines, accent, PANEL2)


def test_strategy():
    p = svg_start(1800, 1230)
    p += [
        text(65, 68, "Divider verification — from arithmetic to programs", 43, WHITE, 700),
        text(65, 109, "Each layer checks a different failure mode; a passing unit test alone does not prove pipeline integration.",
             22, MUTED),
    ]

    box_card(p, 65, 154, 515, 157, "1  Drive the unit", [
        "div_rem_unit_tb sets a, b, funct3, start,",
        "accept, and reset directly at clock edges.",
        "It waits for done, with a timeout guard."
    ], BLUE)
    box_card(p, 642, 154, 515, 157, "2  Compute expected behavior", [
        "Arithmetic oracle uses / and % plus RV32M",
        "zero-divisor and overflow definitions.",
        "A separate model predicts clock occupancy."
    ], PURPLE)
    box_card(p, 1219, 154, 515, 157, "3  Compare and fail visibly", [
        "Check result, exact latency, and protocol.",
        "Any error calls $fatal; success prints TB PASS.",
        "Coverage counts record tested length pairs."
    ], GREEN)
    p.append(path([(580, 233), (642, 233)], LINE))
    p.append(path([(1157, 233), (1219, 233)], LINE))

    categories = [
        (65, 356, "Directed corner values", BLUE, [
            "16 operands × 16 operands × 4 ops = 1,024.",
            "Zero divisor, INT_MIN/−1, and ± operands.",
            "Small dividends and largest 32-bit values.",
            "Why: catches RV32M edge and sign rules."
        ]),
        (642, 356, "Alignment coverage", CYAN, [
            "Every 0–32-bit length pair; two samples,",
            "all four ops. Checks 528/528 valid pairs.",
            "Why: exposes CLZ and odd-step errors."
        ]),
        (1219, 356, "Structured arithmetic", GOLD, [
            "Exact multiples, one below, one above,",
            "and power-of-two divisors.",
            "Why: early exit and fast-path boundaries."
        ]),
        (65, 606, "Random raw operands", PURPLE, [
            "1,500 input patterns, cycling four opcodes.",
            "Requests run back-to-back.",
            "Why: catches combinations we did not hand-pick."
        ]),
        (642, 606, "Interface and reset", GREEN, [
            "Hold result with accept=0; keep start high;",
            "try invalid funct3; reset during RUN.",
            "Why: no dropped or duplicate answers."
        ]),
        (1219, 606, "Optional exhaustive mode", BLUE, [
            "WIDTH=8: all 256 × 256 operand pairs",
            "for DIV, DIVU, REM, and REMU.",
            "Why: complete small-width arithmetic sweep."
        ]),
    ]
    for x, y, heading, color, lines in categories:
        box_card(p, x, y, 515, 204, heading, lines, color)

    card(p, 65, 856, 1669, 140, "Wrapper handshake test  ·  muldiv_handshake_tb", [
        "Run MUL 13×7=91, DIVU 1000÷7=142, then cached REMU 1000%7=6 through muldiv_unit.",
        "With accept held low for four clocks, done and result must stay stable; 33 checks were recorded."
    ], CYAN, PANEL2)
    p.append(rect(65, 1035, 1669, 141, "#1d3d3d", "#3f9f93", 16))
    p.append(text(91, 1077, "32-bit default run: 16,303 arithmetic cases · 528/528 length pairs · zero errors in the recorded result", 22, GREEN, 700))
    p.append(text(91, 1115, "The 8-bit exhaustive setting is an additional mode; it is not part of the 16,303 default cases.", 21, WHITE))
    p.append(text(91, 1152, "Unit results verify the divider itself; processor programs on the next page verify decode, stalls, forwarding, and writeback.",
                  20, MUTED))
    p.append("</svg>")
    (HERE / "divider-test-strategy.svg").write_text("\n".join(p) + "\n")


def program_card(parts, x, y, title, example, proves, accent):
    parts.append(rect(x, y, 810, 245, PANEL2, "#3a5572", 16))
    parts.append(rect(x + 16, y + 16, 8, 213, accent, accent, 4))
    parts.append(text(x + 43, y + 48, title, 27, accent, 700))
    parts.append(text(x + 43, y + 95, "Program checks", 17, MUTED, 700))
    parts.append(text(x + 43, y + 128, example, 20, WHITE))
    parts.append(text(x + 43, y + 175, "Why it matters", 17, MUTED, 700))
    parts.append(text(x + 43, y + 208, proves, 20, WHITE))


def program_tests():
    p = svg_start(1800, 1260)
    p += [
        text(65, 68, "Six processor programs — what each one proves", 43, WHITE, 700),
        text(65, 109, "These execute RV32IM instructions on the complete five-stage core, not just the divider module.",
             22, MUTED),
    ]
    program_card(p, 65, 153, "paired-division", "1000/7 → q=142, r=6; −1000/7 → −142, −6.",
                 "Cache reuse, signedness key, and replacement.", PURPLE)
    program_card(p, 925, 153, "exact-division", "Different multiples of 3 plus a near-multiple.",
                 "Early zero-remainder exit without a false exit.", GREEN)
    program_card(p, 65, 428, "power-two-scale", "1023/8 → 127 r7; −1023/8 → −127 r−7.",
                 "Shift/mask fast path and signed correction.", GOLD)
    program_card(p, 925, 428, "scale-average", "73/5 → 14 r3; −1234/10 → −123 r−4.",
                 "Realistic quotient/remainder use and sign handling.", BLUE)
    program_card(p, 65, 703, "prime-check", "29 is prime; 35 has factor 5.",
                 "Repeated REMU inside loops and branches.", CYAN)
    program_card(p, 925, 703, "gcd-euclid", "gcd(48,18)=6; gcd(1071,462)=21.",
                 "Dependent remainders, forwarding, and stalls.", PURPLE)

    p.append(rect(65, 995, 1670, 204, "#1d3d3d", "#3f9f93", 16))
    p.append(text(91, 1039, "How a program passes", 25, GREEN, 700))
    p.append(text(91, 1077, "Each .txt assembly program branches to fail on a wrong answer, then sets x1=1 and executes ECALL.",
                  21, WHITE))
    p.append(text(91, 1113, "top_tb prints Test Passed only if x1 is 1; it also reports total cycles, stalls, squashes, and CPI.",
                  21, WHITE))
    p.append(text(91, 1150, "A separate C example (division.c) checks compiler-generated DIV and REM for 73/5 on the same core.",
                  21, MUTED))
    p.append(text(65, 1231, "The six programs highlight feature use; broader RV32I and pipeline regressions check that existing instructions still work.",
                  19, MUTED))
    p.append("</svg>")
    (HERE / "divider-program-tests.svg").write_text("\n".join(p) + "\n")


if __name__ == "__main__":
    test_strategy()
    program_tests()
