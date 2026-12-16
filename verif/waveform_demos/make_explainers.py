"""Render oral-demo diagrams from the recorded processor timing traces."""

from pathlib import Path
from xml.sax.saxutils import escape


HERE = Path(__file__).resolve().parent
BG = "#0b1220"
PANEL = "#111c2e"
GRID = "#26364f"
TEXT = "#f2f6fc"
MUTED = "#a8bbd2"
BLUE = "#58a6ff"
TEAL = "#55d6be"
GOLD = "#ffca6b"
PURPLE = "#b9a1ff"


def read_rows(filename, operations, first, last):
    rows = {}
    for line in (HERE / filename).read_text().splitlines():
        fields = line.split()
        if len(fields) < 11 or not fields[0].isdigit() or fields[1] not in operations:
            continue
        cycle = int(fields[0])
        if first <= cycle <= last:
            rows[cycle] = fields
    assert set(rows) == set(range(first, last + 1)), (filename, sorted(rows))
    return rows


def rect(x, y, width, height, fill, radius=10, stroke=None):
    border = f' stroke="{stroke}" stroke-width="1"' if stroke else ""
    return (f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
            f'rx="{radius}" fill="{fill}"{border}/>' )


def label(x, y, value, size=23, color=TEXT, weight=500, anchor="start"):
    return (f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{weight}" text-anchor="{anchor}" '
            f'font-family="Arial, Helvetica, sans-serif">{escape(str(value))}</text>')


def base(title, subtitle):
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="900" viewBox="0 0 1600 900">',
        rect(0, 0, 1600, 900, BG, 0),
        label(70, 76, title, 42, TEXT, 700),
        label(70, 116, subtitle, 21, MUTED),
        rect(52, 145, 1496, 568, PANEL, 20),
    ]
    return parts


def row_label(parts, y, title, description=None):
    parts.append(label(75, y + 26, title, 21, TEXT, 700))
    if description:
        parts.append(label(75, y + 51, description, 15, MUTED))


def cell(parts, x, y, width, height, text, fill=PANEL, color=TEXT, size=20, weight=600):
    parts.append(rect(x, y, width, height, fill, 6, GRID))
    parts.append(label(x + width / 2, y + height / 2 + size * .34, text,
                       size, color, weight, "middle"))


def footer(parts, lines):
    parts.append(rect(52, 734, 1496, 123, "#14263d", 18))
    for index, line in enumerate(lines):
        parts.append(label(78, 772 + index * 29, line, 21,
                           GOLD if index == 0 else TEXT,
                           700 if index == 0 else 500))
    parts.append('</svg>')


def divider():
    rows = read_rows("divider-trace.txt", {"DIVU", "REMU"}, 4, 13)
    parts = base("Divider: calculate once, reuse the remainder",
                 "Processor trace: DIVU 1000 ÷ 7 followed by REMU 1000 % 7")
    first, width, gap = 287, 119, 5
    for cycle in range(4, 14):
        x = first + (cycle - 4) * (width + gap)
        row = rows[cycle]
        cell(parts, x, 169, width, 49, f"cycle {cycle}", "#21314c", MUTED, 18)
        cell(parts, x, 230, width, 57, row[4],
             "#18596a" if row[4] == "RUN" else
             "#36522f" if row[4] == "DONE" else "#243551",
             TEXT, 17)
        cell(parts, x, 304, width, 54, row[5] if row[5] != "-" else "—",
             PANEL, TEAL if row[5] != "-" else MUTED, 20)
        cell(parts, x, 375, width, 54,
             ("0x" + row[7].lstrip("0")) if row[7] not in ("-", "00000000") else
             ("0" if row[7] == "00000000" else "—"),
             PANEL, TEXT, 19)
        cell(parts, x, 446, width, 54,
             ("0x" + row[6].lstrip("0")) if row[6] not in ("-", "00000000") else
             ("0" if row[6] == "00000000" else "—"),
             PANEL, TEXT, 19)
        event = "HIT" if row[8] == "1" else "—"
        cell(parts, x, 517, width, 54, event,
             "#234a41" if event == "HIT" else PANEL,
             TEAL if event == "HIT" else MUTED, 19)
        outcome = "142" if cycle == 11 else "6" if cycle == 13 else "—"
        cell(parts, x, 588, width, 59, outcome,
             "#36522f" if outcome != "—" else PANEL,
             GOLD if outcome != "—" else MUTED, 25)
    for y, name, note in [
        (230, "State", "divider control"),
        (304, "Steps left", "2 decisions/clock"),
        (375, "Quotient", "partial value"),
        (446, "Remainder", "partial value"),
        (517, "Cache hit", "same operands"),
        (588, "Result", "done + accept"),
    ]:
        row_label(parts, y, name, note)
    parts.append(label(288, 688, "DIVU request → 4 RUN clocks → answer 142", 19, BLUE, 700))
    parts.append(label(1150, 688, "REMU → cached 6", 19, TEAL, 700))
    footer(parts, [
        "1000 = 7 × 142 + 6",
        "The core stalls while DIVU runs. At cycle 11, done and accept release the result.",
        "At cycle 12 the operand cache matches; REMU returns the saved remainder at cycle 13.",
    ])
    (HERE / "divider-explained.svg").write_text("\n".join(parts) + "\n")


def multiplier():
    rows = read_rows("multiplier-trace.txt", {"MULH"}, 3, 13)
    parts = base("Multiplier: eight 4-bit groups, one result",
                 "Processor trace: signed MULH 0x80000000 × 0x80000000")
    first, width, gap = 269, 110, 4
    for cycle in range(3, 14):
        x = first + (cycle - 3) * (width + gap)
        row = rows[cycle]
        cell(parts, x, 169, width, 49, f"cycle {cycle}", "#21314c", MUTED, 17)
        cell(parts, x, 230, width, 58, row[4],
             "#4b3c6b" if row[4] == "CALCULATE" else
             "#36522f" if row[4] == "RESULT" else "#243551",
             TEXT, 15)
        cell(parts, x, 310, width, 58, row[5] if row[5] != "-" else "—",
             PANEL, PURPLE if row[5] != "-" else MUTED, 22)
        product = "2^62" if row[6] == "4000000000000000" else "0" if row[6] != "-" else "—"
        cell(parts, x, 390, width, 58, product,
             PANEL, GOLD if product == "2^62" else MUTED, 21)
        cell(parts, x, 470, width, 58, "WAIT" if row[7] == "1" else "GO",
             "#4b3c30" if row[7] == "1" else "#36522f",
             GOLD if row[7] == "1" else TEAL, 19)
        cell(parts, x, 550, width, 65, "0x40000000" if row[8] == "1" else "—",
             "#36522f" if row[8] == "1" else PANEL,
             GOLD if row[8] == "1" else MUTED, 15)
    for y, name, note in [
        (230, "State", "multiplier control"),
        (310, "4-bit group", "index 0 through 7"),
        (390, "64-bit total", "accumulated product"),
        (470, "Core", "wait or continue"),
        (550, "MULH result", "done + accept"),
    ]:
        row_label(parts, y, name, note)
    parts.append(label(271, 682, "Eight CALCULATE clocks", 19, PURPLE, 700))
    parts.append(label(1180, 682, "FINISH → RESULT", 19, TEAL, 700))
    footer(parts, [
        "(−2³¹) × (−2³¹) = 2⁶² = 0x4000000000000000",
        "MULH returns the upper 32 bits: 0x40000000. The other 32 bits are not written.",
        "At cycle 13, done and accept are high; the core's stall goes low.",
    ])
    (HERE / "multiplier-explained.svg").write_text("\n".join(parts) + "\n")


if __name__ == "__main__":
    divider()
    multiplier()
