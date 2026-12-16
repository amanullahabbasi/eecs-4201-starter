"""Create a readable, lecture-style schematic of the checked-in RV32IM core."""

from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
CORE = (HERE.parents[1] / "code/rv_core.sv").read_text()
WRAPPER = (HERE.parents[1] / "code/muldiv_unit.sv").read_text()
for token in ("muldiv_unit e_mdu1", "assign e_res = x_mdusel ? mdu_res : alu_res",
              "assign mdu_stall  = x_mdusel && !mdu_done", "assign mdu_accept =",
              "assign f_pc = jump_branch ? e_res : pc"):
    assert token in CORE, f"Review schematic after RTL change: {token}"
for token in ("mul_iter multiplier", "div_rem_unit divider"):
    assert token in WRAPPER, f"Review schematic after RTL change: {token}"

OUT = HERE / "rv32im-lecture-schematic.svg"
INK, DATA, RED = "#17232d", "#263c49", "#b84242"
PALE, REG, MDU = "#eaf3f8", "#e1ebf2", "#fff0db"
p = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="2700" height="1300" viewBox="0 0 2700 1300">',
    '<defs><marker id="data" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'
    f'<path d="M0,0 L8,4 L0,8 Z" fill="{DATA}"/></marker>'
    '<marker id="control" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'
    f'<path d="M0,0 L8,4 L0,8 Z" fill="{RED}"/></marker></defs>',
    '<rect width="2700" height="1300" fill="white"/>',
]


def text(x, y, value, size=19, weight=400, anchor="start", color=INK):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" '
            f'font-family="Arial,Helvetica,sans-serif" font-size="{size}" '
            f'font-weight="{weight}" fill="{color}">{escape(str(value))}</text>')


def wire(points, red=False, dashed=False, arrow=True):
    d = " L ".join(f"{x},{y}" for x, y in points)
    color = RED if red else DATA
    dash = ' stroke-dasharray="9 8"' if dashed else ""
    marker = f' marker-end="url(#{"control" if red else "data"})"' if arrow else ""
    return (f'<path d="M {d}" fill="none" stroke="{color}" stroke-width="3" '
            f'stroke-linejoin="round"{dash}{marker}/>')


def box(x, y, w, h, title, lines=(), fill="white", title_size=23):
    q = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" '
         f'fill="{fill}" stroke="{INK}" stroke-width="2.5"/>',
         text(x+w/2, y+37, title, title_size, 700, "middle")]
    for i, s in enumerate(lines):
        q.append(text(x+w/2, y+78+29*i, s, 17, 400, "middle"))
    return q


def mux(x, y, w, h, name):
    return [f'<path d="M{x},{y} L{x+w},{y+25} L{x+w},{y+h-25} L{x},{y+h} Z" '
            f'fill="white" stroke="{INK}" stroke-width="2.5"/>',
            text(x+w/2, y+h/2+7, name, 18, 700, "middle")]


def pipeline(x, y, h, title, fields):
    q = [f'<rect x="{x}" y="{y}" width="70" height="{h}" fill="{REG}" '
         f'stroke="{INK}" stroke-width="2.5"/>',
         text(x+35, y+36, title, 17, 700, "middle")]
    for i, field in enumerate(fields):
        q.append(text(x+35, y+75+i*33, field, 15, 400, "middle"))
    q.append(text(x+35, y+h-20, "D │ Q", 16, 700, "middle"))
    return q


p += [text(55, 65, "RV32IM FIVE-STAGE PIPELINE — HARDWARE DATAPATH", 35, 700),
      text(55, 105, "Lecture-style view of the actual core: RV32M hardware is in execute; there is no store buffer.", 21)]
for x, w, title in [(55, 510, "IF · FETCH"), (595, 400, "ID · DECODE"),
                    (1025, 920, "EX · EXECUTE"), (1975, 370, "MEM · MEMORY"),
                    (2375, 265, "WB · WRITEBACK")]:
    p += [f'<rect x="{x}" y="145" width="{w}" height="48" fill="{PALE}"/>',
          text(x+w/2, 177, title, 21, 700, "middle")]

# Main modules are separated; wires use the free lanes between them.
p += mux(65, 485, 65, 110, "PC")
p += box(165, 475, 90, 130, "PC", ["pc_q"], REG)
p += box(325, 470, 145, 145, "IMEM", ["instruction", "fetch"], PALE)
p += pipeline(500, 415, 255, "IF/ID", ["pc", "insn"])
p += box(655, 470, 175, 170, "Register file", ["read rs1, rs2", "write rd"], "white", 21)
p += pipeline(970, 415, 255, "ID/EX", ["pc", "insn", "rs1/2", "imm", "rd"])
p += mux(1125, 475, 70, 155, "FWD")
p += box(1405, 370, 205, 150, "ALU", ["RV32I / branch"], PALE)
p += box(1405, 610, 235, 160, "muldiv_unit", ["mul_iter + divider", "done / accept"], MDU, 21)
p += mux(1770, 495, 75, 150, "e_res")
p += pipeline(1900, 415, 255, "EX/MEM", ["result", "store", "rd"])
p += box(2090, 470, 175, 170, "DMEM", ["load / store", "memory.sv"], PALE)
p += pipeline(2315, 415, 255, "MEM/WB", ["result", "load", "rd"])
p += mux(2515, 495, 75, 150, "WB")

# IF: PC+4 or branch target, PC register, instruction read.
p += box(275, 265, 105, 75, "+4", (), PALE)
p += [wire([(130,540),(165,540)]), wire([(255,540),(325,540)]),
      wire([(470,540),(500,540)]),
      wire([(255,500),(285,500),(285,375),(327,375),(327,340)]),
      wire([(275,303),(105,303),(105,485)])]
p.append(text(300, 450, "pc", 16))
p.append(text(120, 290, "pc+4", 16))

# ID: instruction fields, register operands, and immediate.
p += box(600, 270, 130, 82, "Decode", ["opcode / rd"], PALE, 20)
p += box(805, 270, 110, 82, "IGen", ["imm"], PALE, 20)
p += [wire([(570,470),(600,315)]), wire([(570,555),(655,555)]),
      wire([(730,315),(805,315)]), wire([(830,555),(970,555)]),
      wire([(915,315),(940,315),(940,380),(1005,380),(1005,415)]),
      wire([(570,440),(585,440),(585,385),(1005,385),(1005,415)])]
p.append(text(848, 537, "rs1 / rs2 data", 16))

# EX: forwarded operands split to the normal ALU and the MDU.
p += [wire([(1040,540),(1125,540)]),
      wire([(1195,530),(1320,530),(1320,440),(1405,440)]),
      wire([(1195,575),(1340,575),(1340,685),(1405,685)]),
      wire([(1610,445),(1695,445),(1695,535),(1770,535)]),
      wire([(1640,685),(1695,685),(1695,605),(1770,605)]),
      wire([(1845,570),(1900,570)])]
p.append(text(1655, 428, "alu_res", 16))
p.append(text(1655, 675, "mdu_res", 16))

# MEM and WB: load data and non-load result are distinct paths.
p += [wire([(1970,520),(2090,520)]),
      wire([(2265,535),(2315,535)]),
      wire([(1970,610),(2025,610),(2025,690),(2280,690),(2280,610),(2315,610)]),
      wire([(2385,535),(2515,535)]), wire([(2385,610),(2515,610)]),
      wire([(2590,570),(2640,570)])]
p.append(text(2595, 542, "wb_data", 18, 700))

# Separate, clearly labeled return lanes below the components.
p.append(wire([(1970,635),(2000,635),(2000,805),(1085,805),(1085,605),(1125,605)]))
p.append(text(1390, 795, "EX/MEM result forwarding", 18, 700))
p.append(wire([(2590,600),(2620,600),(2620,865),(1095,865),(1095,625),(1125,625)]))
p.append(text(1510, 855, "MEM/WB / wb_data forwarding", 18, 700))
p.append(wire([(2620,865),(740,865),(740,640)]))
p.append(text(745, 849, "register-file writeback", 18, 700))

# Branch target has its own top lane, away from the instruction path.
p.append(wire([(1845,570),(1865,570),(1865,225),(80,225),(80,485)], red=True))
p.append(text(580, 215, "jump / taken branch: e_res selects next PC", 18, 700, color=RED))

# Control strip: dashed wires distinguish enables and handshakes from data.
p += box(55, 1000, 2585, 190, "CONTROL AND PIPELINE HAZARDS", [
    "control.sv + control_pipeline.sv carry x_mdusel and the other stage control bits.",
    "mdu_stall = x_mdusel & !mdu_done: hold PC, IF/ID, ID/EX; clear EX/MEM while execute waits.",
    "On done, exmem_en & !exmem_clear allow the result in; mdu_accept acknowledges it to muldiv_unit."
], "#fff8f5", 24)
for x, top in [(100,595),(535,670),(1005,670),(1935,670)]:
    p.append(wire([(x,1000),(x,top)], red=True, dashed=True))
p.append(wire([(1520,770),(1520,955),(1550,955),(1550,1000)], red=True, dashed=True))
p.append(text(1557, 946, "done / accept / stall", 17, color=RED))
p.append(text(55, 1245, "Solid dark lines = data      Dashed red lines = control      Shaded narrow blocks = clocked pipeline registers", 18))
p.append(text(55, 1277, "This is a readable RTL schematic; grouped buses and minor control wires are intentionally simplified.", 18))
p.append("</svg>")
OUT.write_text("\n".join(p)+"\n")
