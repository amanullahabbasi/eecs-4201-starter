"""Encode the RV32IM multiplier application programs in this folder as .x images.

Run `python3 verif/tests/multiplier_apps/assemble.py` from the repository root.
"""

from pathlib import Path


HERE = Path(__file__).resolve().parent

R_OPS = {
    "add":    (0x00, 0x0),
    "sub":    (0x20, 0x0),
    "sll":    (0x00, 0x1),
    "slt":    (0x00, 0x2),
    "sltu":   (0x00, 0x3),
    "xor":    (0x00, 0x4),
    "srl":    (0x00, 0x5),
    "sra":    (0x20, 0x5),
    "or":     (0x00, 0x6),
    "and":    (0x00, 0x7),
    "mul":    (0x01, 0x0),
    "mulh":   (0x01, 0x1),
    "mulhsu": (0x01, 0x2),
    "mulhu":  (0x01, 0x3),
    "div":    (0x01, 0x4),
    "divu":   (0x01, 0x5),
    "rem":    (0x01, 0x6),
    "remu":   (0x01, 0x7),
}

I_ALU_OPS = {
    "addi":  0x0,
    "slti":  0x2,
    "sltiu": 0x3,
    "xori":  0x4,
    "ori":   0x6,
    "andi":  0x7,
}

I_SHIFT_OPS = {
    "slli": (0x00, 0x1),
    "srli": (0x00, 0x5),
    "srai": (0x20, 0x5),
}

B_FUNCT3 = {
    "beq":  0x0,
    "bne":  0x1,
    "blt":  0x4,
    "bge":  0x5,
    "bltu": 0x6,
    "bgeu": 0x7,
}


def register(token):
    assert token.startswith("x") and token[1:].isdigit(), token
    number = int(token[1:])
    assert 0 <= number < 32, token
    return number


def signed_range(value, bits):
    assert -(1 << (bits - 1)) <= value < (1 << (bits - 1)), (value, bits)
    return value & ((1 << bits) - 1)


def parse_mem_operand(token):
    """Parse imm(rs1) memory operand syntax."""
    imm_str, rest = token.split("(", 1)
    assert rest.endswith(")"), token
    return signed_range(int(imm_str, 0), 12), register(rest[:-1])


def encode(line, pc, labels):
    parts = line.replace(",", " ").split()
    op, args = parts[0], parts[1:]

    if op == "nop":
        assert not args
        return 0x00000013
    if op == "ecall":
        assert not args
        return 0x00000073
    if op == "lui":
        assert len(args) == 2
        rd = register(args[0])
        imm20 = int(args[1], 0) & 0xFFFFF
        return (imm20 << 12) | (rd << 7) | 0x37
    if op in I_ALU_OPS:
        assert len(args) == 3
        rd, rs1 = register(args[0]), register(args[1])
        imm = signed_range(int(args[2], 0), 12)
        return (imm << 20) | (rs1 << 15) | (I_ALU_OPS[op] << 12) | (rd << 7) | 0x13
    if op in I_SHIFT_OPS:
        assert len(args) == 3
        rd, rs1 = register(args[0]), register(args[1])
        shamt = int(args[2], 0)
        assert 0 <= shamt < 32, shamt
        funct7, funct3 = I_SHIFT_OPS[op]
        return (funct7 << 25) | (shamt << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | 0x13
    if op == "lw":
        assert len(args) == 2
        rd = register(args[0])
        imm, rs1 = parse_mem_operand(args[1])
        return (imm << 20) | (rs1 << 15) | (0x2 << 12) | (rd << 7) | 0x03
    if op == "sw":
        assert len(args) == 2
        rs2 = register(args[0])
        imm, rs1 = parse_mem_operand(args[1])
        return (((imm >> 5) & 0x7F) << 25) | (rs2 << 20) | (rs1 << 15) | (0x2 << 12) | ((imm & 0x1F) << 7) | 0x23
    if op in R_OPS:
        assert len(args) == 3
        rd, rs1, rs2 = map(register, args)
        funct7, funct3 = R_OPS[op]
        return (funct7 << 25) | (rs2 << 20) | (rs1 << 15) | (funct3 << 12) | (rd << 7) | 0x33
    if op in B_FUNCT3:
        assert len(args) == 3
        rs1, rs2 = register(args[0]), register(args[1])
        offset = labels[args[2]] - pc
        assert offset % 2 == 0
        imm = signed_range(offset, 13)
        return (
            (((imm >> 12) & 1) << 31)
            | (((imm >> 5) & 0x3F) << 25)
            | (rs2 << 20)
            | (rs1 << 15)
            | (B_FUNCT3[op] << 12)
            | (((imm >> 1) & 0xF) << 8)
            | (((imm >> 11) & 1) << 7)
            | 0x63
        )
    if op == "jal":
        assert len(args) == 2
        rd = register(args[0])
        offset = labels[args[1]] - pc
        assert offset % 2 == 0
        imm = signed_range(offset, 21)
        return (
            (((imm >> 20) & 1) << 31)
            | (((imm >> 1) & 0x3FF) << 21)
            | (((imm >> 11) & 1) << 20)
            | (((imm >> 12) & 0xFF) << 12)
            | (rd << 7)
            | 0x6F
        )
    raise ValueError(f"unsupported instruction: {line}")


def assemble(path):
    labels = {}
    instructions = []
    for raw in path.read_text().splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.endswith(":"):
            label = line[:-1]
            assert label not in labels, label
            labels[label] = 4 * len(instructions)
        else:
            instructions.append(line)
    words = [encode(line, 4 * index, labels) for index, line in enumerate(instructions)]
    path.with_suffix(".x").write_text("".join(f"{word:08x}\n" for word in words))
    print(f"{path.name}: {len(words)} instructions")


if __name__ == "__main__":
    for source in sorted(HERE.glob("*.txt")):
        assemble(source)
