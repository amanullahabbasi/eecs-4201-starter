"""Draw the implemented core in a lecture-style five-stage circuit schematic."""

from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CORE = (ROOT / "code/rv_core.sv").read_text()
WRAPPER = (ROOT / "code/muldiv_unit.sv").read_text()
for token in ("muldiv_unit e_mdu1", "assign e_res = x_mdusel ? mdu_res : alu_res",
              "assign mdu_stall  = x_mdusel && !mdu_done", "assign mdu_accept =",
              "assign f_pc = jump_branch ? e_res : pc", "register_file1 ("):
    assert token in CORE, f"Schematic needs review: missing {token}"
for token in ("mul_iter multiplier", "div_rem_unit divider", "assign send_result = done_o && accept_i"):
    assert token in WRAPPER, f"Schematic needs review: missing {token}"

OUT = HERE / "rv32im-lecture-schematic.svg"
INK = "#17212c"
DATA = "#243746"
CONTROL = "#bb3f3f"
PIPE = "#e7edf2"
STAGE = "#edf4f7"
UNIT = "#ffffff"
ACCENT = "#e9f4fa"
MDU = "#fff1dd"


def esc(v):
    return escape(str(v))


def box(x, y, w, h, title, lines=(), fill=UNIT, size=21):
    p = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" '
         f'fill="{fill}" stroke="{INK}" stroke-width="2.5"/>',
         label(x+w/2, y+34, title, size, True, "middle")]
    for i, line in enumerate(lines):
        p.append(label(x+w/2, y+72+i*27, line, 17, False, "middle"))
    return p


def label(x, y, s, size=18, bold=False, anchor="start", color=INK):
    return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" '
            f'font-family="Arial,Helvetica,sans-serif" font-size="{size}" '
            f'font-weight="{700 if bold else 400}" fill="{color}">{esc(s)}</text>')


def wire(points, color=DATA, width=3, dash=False, arrow=True):
    path = " L ".join(f"{x},{y}" for x,y in points)
    marker = "red" if color == CONTROL else "black"
    d = ' stroke-dasharray="9 7"' if dash else ""
    a = f' marker-end="url(#{marker})"' if arrow else ""
    return (f'<path d="M {path}" fill="none" stroke="{color}" '
            f'stroke-width="{width}" stroke-linejoin="round"{d}{a}/>')


def mux(x, y, w, h, name, fill=UNIT):
    return [f'<path d="M{x},{y} L{x+w},{y+h/5} L{x+w},{y+4*h/5} '
            f'L{x},{y+h} Z" fill="{fill}" stroke="{INK}" stroke-width="2.5"/>',
            label(x+w/2, y+h/2+6, name, 18, True, "middle")]


def reg(x, y, h, name, fields):
    p = [f'<rect x="{x}" y="{y}" width="56" height="{h}" fill="{PIPE}" '
         f'stroke="{INK}" stroke-width="2.5"/>',
         label(x+28, y+31, name, 17, True, "middle")]
    for i, line in enumerate(fields):
        p.append(label(x+28, y+65+i*27, line, 14, False, "middle"))
    p.append(label(x+28, y+h-15, "D│Q", 14, True, "middle"))
    return p


def stage(x, w, title):
    return [f'<rect x="{x}" y="150" width="{w}" height="42" fill="{STAGE}"/>',
            label(x+w/2, 178, title, 21, True, "middle")]


svg = [
    '<svg xmlns="http://www.w3.org/2000/svg" width="2500" height="1300" viewBox="0 0 2500 1300">',
    '<defs><marker id="black" markerWidth="9" markerHeight="9" refX="8" refY="4" '
    f'orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="{DATA}"/></marker>'
    '<marker id="red" markerWidth="9" markerHeight="9" refX="8" refY="4" '
    f'orient="auto"><path d="M0,0 L8,4 L0,8 Z" fill="{CONTROL}"/></marker></defs>',
    '<rect width="2500" height="1300" fill="white"/>',
    label(55, 66, "RV32IM FIVE-STAGE PIPELINE — LECTURE-STYLE DATAPATH", 35, True),
    label(55, 104, "Based on code/rv_core.sv: RV32M multiply/divide is in EX; ordinary data memory is in MEM.", 19),
]

for x,w,name in [(55,440,"IF · FETCH"),(525,420,"ID · DECODE"),(975,820,"EX · EXECUTE"),
                 (1825,360,"MEM · MEMORY"),(2215,230,"WB · WRITEBACK")]:
    svg += stage(x,w,name)
for x in (510,960,1810,2200):
    svg.append(wire([(x,150),(x,955)],"#c8d1d8",1,dash=True,arrow=False))

# IF: PC register, incrementer, branch/next-PC mux, instruction memory.
svg += mux(72,480,54,110,"MUX")
svg += reg(150,470,125,"PC",["pc"])
svg += box(260,490,90,70,"+4",(),ACCENT,22)
svg += box(365,370,108,164,"IMEM",["instruction", "memory"],ACCENT)
svg += [wire([(126,535),(150,535)]), wire([(206,515),(365,435)]),
        wire([(206,545),(260,525)]), wire([(350,525),(72,525)]),
        wire([(473,440),(495,440)])]
svg.append(label(233,475,"pc",17))
svg.append(label(354,552,"pc+4",17))
svg.append(label(474,425,"f_insn",16))
svg += reg(505,355,405,"IF/ID",["pc", "insn"])
svg.append(wire([(206,488),(230,488),(230,333),(505,333),(505,400)]))

# ID: field decode, register file, immediate generator, and ID/EX bank.
svg += box(592,300,135,92,"decode",["fields"],ACCENT)
svg += box(612,485,210,190,"Register file",["read rs1, rs2", "write rd", "32 × 32 bits"],UNIT)
svg += box(785,300,125,92,"IGen",["immediate"],ACCENT)
svg += [wire([(561,420),(592,345)]), wire([(561,445),(612,535)]),
        wire([(561,470),(785,345)]), wire([(727,345),(785,345)]),
        wire([(822,560),(965,560)]), wire([(822,615),(965,615)]),
        wire([(910,345),(947,345),(947,680),(965,680)]),
        wire([(561,390),(965,390)])]
svg.append(label(825,535,"rs1data / rs2data",16))
svg.append(label(905,665,"imm",16))
svg += reg(965,340,455,"ID/EX",["pc", "insn", "rs1", "rs2", "imm", "rd"])

# EX: the two forwarding muxes feed both ALU and the MDU.
svg += mux(1055,425,65,100,"FWD")
svg += mux(1055,570,65,100,"FWD")
svg += box(1190,380,175,185,"ALU",["RV32I ops", "branch compare"],ACCENT)
svg += box(1190,610,225,175,"muldiv_unit",["mul_iter | div_rem_unit", "funct3[2] selects", "done / accept"],MDU)
svg += mux(1520,485,72,150,"MUX",MDU)
svg += [wire([(1021,525),(1055,475)]), wire([(1021,625),(1055,620)]),
        wire([(1120,475),(1190,450)]), wire([(1120,620),(1190,520)]),
        wire([(1120,475),(1150,475),(1150,660),(1190,660)]),
        wire([(1120,620),(1160,620),(1160,720),(1190,720)]),
        wire([(1365,470),(1520,530)]), wire([(1415,690),(1520,590)]),
        wire([(1592,560),(1670,560)])]
svg.append(label(1420,453,"alu_res",16))
svg.append(label(1420,672,"mdu_res",16))
svg.append(label(1595,545,"e_res",17,True))
svg += reg(1670,340,455,"EX/MEM",["result", "store", "rd", "pc"])

# MEM: result addresses DMEM; both result and load data advance.
svg += box(1900,440,175,220,"DMEM",["load / store", "memory.sv", "addr: result"],ACCENT)
svg += [wire([(1726,540),(1900,515)]),
        wire([(1726,620),(1855,620),(1855,600),(1900,600)]),
        wire([(2075,520),(2190,520)]),
        wire([(1726,570),(1760,570),(1760,700),(2190,700)])]
svg.append(label(2085,507,"load_data",16))
svg.append(label(1975,690,"ex_mem_result",16))
svg += reg(2190,340,455,"MEM/WB",["result", "load", "rd", "pc"])

# WB: mux and feedback to register file and EX forwarding inputs.
svg += mux(2310,490,72,160,"WB")
svg += [wire([(2246,530),(2310,530)]), wire([(2246,620),(2310,620)]),
        wire([(2382,570),(2430,570),(2430,925),(705,925),(705,675)])]
svg.append(label(2385,551,"wb_data",17,True))
svg.append(label(792,909,"wb_data → register_file write port and EX forwarding",17))
svg += [wire([(1726,715),(1755,715),(1755,855),(1035,855),(1035,495),(1055,495)]),
        wire([(1035,855),(1035,640),(1055,640)]),
        wire([(2382,590),(2400,590),(2400,895),(1045,895),(1045,510),(1055,510)]),
        wire([(1045,895),(1045,655),(1055,655)])]
svg.append(label(1095,840,"EX/MEM result forwarding",16))

# Branch/PC redirect from the execute result to the IF PC mux.
svg.append(wire([(1592,545),(1610,545),(1610,225),(82,225),(82,480)],CONTROL,2.5))
svg.append(label(690,217,"branch/jump redirect: e_res → next PC",17,False,color=CONTROL))

# Control strip, with the relevant signals wired to the pipeline registers.
svg += box(55,1010,2390,188,"CONTROL + PIPELINE HAZARDS",[
    "control.sv / control_pipeline.sv decode RV32M (x_mdusel) and carry stage controls; forwarding_unit chooses EX operands.",
    "stall_flush_logic: mdu_stall = x_mdusel & !mdu_done → hold PC, IF/ID, ID/EX; bubble EX/MEM.",
    "mdu_accept = mdu_done & exmem_en & !exmem_clear; the MDU holds its answer until accepted."
],"#fff8f5",21)
for x, top in [(177,590),(533,760),(993,795),(1698,795)]:
    svg.append(wire([(x,1010),(x,top)],CONTROL,2,dash=True))
svg.append(wire([(1310,785),(1310,955),(1350,955),(1350,1010)],CONTROL,2,dash=True))
svg.append(label(1370,947,"mdu_done / stall / accept",16,False,color=CONTROL))
svg.append(label(55,1250,"Black arrows: data path     Red arrows: branch and control     Shaded vertical banks: pipeline registers",18))
svg.append(label(55,1278,"Schematic abstracts bus widths and minor control wires; it follows the checked-in RTL and does not include a store buffer.",18))
svg.append("</svg>")
OUT.write_text("\n".join(svg)+"\n")
