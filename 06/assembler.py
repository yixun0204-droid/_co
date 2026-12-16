import sys
from pathlib import Path

SYMBOLS = {
    "SP": 0, "LCL": 1, "ARG": 2, "THIS": 3, "THAT": 4,
    "R0": 0, "R1": 1, "R2": 2, "R3": 3, "R4": 4, "R5": 5, "R6": 6, "R7": 7,
    "R8": 8, "R9": 9, "R10": 10, "R11": 11, "R12": 12, "R13": 13, "R14": 14, "R15": 15,
    "SCREEN": 16384, "KBD": 24576,
}

DEST = {
    None: "000", "M": "001", "D": "010", "MD": "011",
    "A": "100", "AM": "101", "AD": "110", "AMD": "111",
}

JUMP = {
    None: "000", "JGT": "001", "JEQ": "010", "JGE": "011",
    "JLT": "100", "JNE": "101", "JLE": "110", "JMP": "111",
}

COMP = {
    "0": "0101010", "1": "0111111", "-1": "0111010",
    "D": "0001100", "A": "0110000", "!D": "0001101", "!A": "0110001",
    "-D": "0001111", "-A": "0110011", "D+1": "0011111", "A+1": "0110111",
    "D-1": "0001110", "A-1": "0110010", "D+A": "0000010", "D-A": "0010011",
    "A-D": "0000111", "D&A": "0000000", "D|A": "0010101",
    "M": "1110000", "!M": "1110001", "-M": "1110011", "M+1": "1110111",
    "M-1": "1110010", "D+M": "1000010", "D-M": "1010011", "M-D": "1000111",
    "D&M": "1000000", "D|M": "1010101",
}


def clean(lines):
    out = []
    for line in lines:
        line = line.split("//")[0].strip()
        if line:
            out.append(line)
    return out


def parse_c(inst):
    dest = comp = jump = None
    if "=" in inst:
        dest, inst = inst.split("=", 1)
    if ";" in inst:
        comp, jump = inst.split(";", 1)
    else:
        comp = inst
    return "111" + COMP[comp] + DEST[dest] + JUMP[jump]


def assemble(source):
    lines = clean(source.splitlines())
    symbols = dict(SYMBOLS)
    rom = 0
    for line in lines:
        if line.startswith("(") and line.endswith(")"):
            symbols[line[1:-1]] = rom
        else:
            rom += 1
    next_var = 16
    output = []
    for line in lines:
        if line.startswith("(") and line.endswith(")"):
            continue
        if line.startswith("@"):
            value = line[1:]
            if value.isdigit():
                addr = int(value)
            else:
                if value not in symbols:
                    symbols[value] = next_var
                    next_var += 1
                addr = symbols[value]
            output.append(format(addr, "016b"))
        else:
            output.append(parse_c(line))
    return "\n".join(output) + "\n"


def main():
    if len(sys.argv) != 2:
        print("Usage: python assembler.py <file.asm>")
        sys.exit(1)
    path = Path(sys.argv[1])
    hack = assemble(path.read_text(encoding="utf-8"))
    out_path = path.with_suffix(".hack")
    out_path.write_text(hack, encoding="utf-8", newline="\n")
    print(out_path)


if __name__ == "__main__":
    main()
