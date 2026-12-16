import sys
from pathlib import Path

ARITH = {
    "add": "C_ARITHMETIC", "sub": "C_ARITHMETIC", "neg": "C_ARITHMETIC",
    "eq": "C_ARITHMETIC", "gt": "C_ARITHMETIC", "lt": "C_ARITHMETIC",
    "and": "C_ARITHMETIC", "or": "C_ARITHMETIC", "not": "C_ARITHMETIC",
}

SEGMENT = {
    "local": "LCL",
    "argument": "ARG",
    "this": "THIS",
    "that": "THAT",
}


class CodeWriter:
    def __init__(self):
        self.lines = []
        self.file_name = "Static"
        self.func_name = "Sys.init"
        self.label_count = 0
        self.ret_count = 0

    def set_file_name(self, name):
        self.file_name = name

    def emit(self, *lines):
        self.lines.extend(lines)

    def write_init(self):
        self.emit("@256", "D=A", "@SP", "M=D")
        self.write_call("Sys.init", 0)

    def _push_d(self):
        self.emit("@SP", "A=M", "M=D", "@SP", "M=M+1")

    def _pop_d(self):
        self.emit("@SP", "AM=M-1", "D=M")

    def _load_segment_addr(self, segment, index):
        if segment in SEGMENT:
            self.emit(f"@{SEGMENT[segment]}", "D=M", f"@{index}", "A=D+A")
        elif segment == "temp":
            self.emit("@5", "D=A", f"@{index}", "A=D+A")
        elif segment == "pointer":
            self.emit("@THIS" if index == 0 else "@THAT")
            return
        elif segment == "static":
            self.emit(f"@{self.file_name}.{index}")
            return
        else:
            raise ValueError(f"Unknown segment: {segment}")

    def write_arithmetic(self, cmd):
        if cmd in ("neg", "not"):
            op = "M=-M" if cmd == "neg" else "M=!M"
            self.emit("@SP", "A=M-1", op)
            return
        if cmd in ("add", "sub", "and", "or"):
            op = {"add": "M=D+M", "sub": "M=M-D", "and": "M=D&M", "or": "M=D|M"}[cmd]
            self.emit("@SP", "AM=M-1", "D=M", "A=A-1", op)
            return
        if cmd in ("eq", "gt", "lt"):
            jump = {"eq": "JEQ", "gt": "JGT", "lt": "JLT"}[cmd]
            true = f"{self.func_name}$TRUE${self.label_count}"
            end = f"{self.func_name}$END${self.label_count}"
            self.label_count += 1
            self.emit(
                "@SP", "AM=M-1", "D=M", "A=A-1", "D=M-D",
                f"@{true}", f"D;{jump}",
                "@SP", "A=M-1", "M=0",
                f"@{end}", "0;JMP",
                f"({true})",
                "@SP", "A=M-1", "M=-1",
                f"({end})",
            )
            return
        raise ValueError(f"Unknown arithmetic: {cmd}")

    def write_push_pop(self, command, segment, index):
        if command == "C_PUSH":
            if segment == "constant":
                self.emit(f"@{index}", "D=A")
                self._push_d()
            elif segment in ("local", "argument", "this", "that", "temp"):
                self._load_segment_addr(segment, index)
                self.emit("D=M")
                self._push_d()
            elif segment == "pointer":
                self.emit("@THIS" if index == 0 else "@THAT", "D=M")
                self._push_d()
            elif segment == "static":
                self.emit(f"@{self.file_name}.{index}", "D=M")
                self._push_d()
            else:
                raise ValueError(f"Unknown segment: {segment}")
        elif command == "C_POP":
            if segment in ("local", "argument", "this", "that", "temp"):
                self._load_segment_addr(segment, index)
                self.emit("D=A", "@R13", "M=D")
                self._pop_d()
                self.emit("@R13", "A=M", "M=D")
            elif segment == "pointer":
                self._pop_d()
                self.emit("@THIS" if index == 0 else "@THAT", "M=D")
            elif segment == "static":
                self._pop_d()
                self.emit(f"@{self.file_name}.{index}", "M=D")
            else:
                raise ValueError(f"Unknown segment: {segment}")
        else:
            raise ValueError(f"Unknown command: {command}")

    def write_label(self, label):
        self.emit(f"({self.func_name}${label})")

    def write_goto(self, label):
        self.emit(f"@{self.func_name}${label}", "0;JMP")

    def write_if(self, label):
        self._pop_d()
        self.emit(f"@{self.func_name}${label}", "D;JNE")

    def write_function(self, function_name, n_vars):
        self.func_name = function_name
        self.emit(f"({function_name})")
        for _ in range(n_vars):
            self.emit("@0", "D=A")
            self._push_d()

    def write_call(self, function_name, n_args):
        ret = f"{function_name}$ret.{self.ret_count}"
        self.ret_count += 1
        self.emit(f"@{ret}", "D=A")
        self._push_d()
        for seg in ("LCL", "ARG", "THIS", "THAT"):
            self.emit(f"@{seg}", "D=M")
            self._push_d()
        self.emit("@SP", "D=M", f"@{n_args + 5}", "D=D-A", "@ARG", "M=D")
        self.emit("@SP", "D=M", "@LCL", "M=D")
        self.emit(f"@{function_name}", "0;JMP")
        self.emit(f"({ret})")

    def write_return(self):
        self.emit("@LCL", "D=M", "@R13", "M=D")          # FRAME = LCL
        self.emit("@5", "A=D-A", "D=M", "@R14", "M=D")   # RET = *(FRAME-5)
        self._pop_d()
        self.emit("@ARG", "A=M", "M=D")                  # *ARG = pop()
        self.emit("@ARG", "D=M+1", "@SP", "M=D")         # SP = ARG+1
        for seg in ("THAT", "THIS", "ARG", "LCL"):
            self.emit("@R13", "AM=M-1", "D=M", f"@{seg}", "M=D")
        self.emit("@R14", "A=M", "0;JMP")

    def to_string(self):
        return "\n".join(self.lines) + "\n"


def parse_line(line):
    line = line.split("//")[0].strip()
    if not line:
        return None
    parts = line.split()
    cmd = parts[0]
    if cmd in ARITH:
        return ("C_ARITHMETIC", cmd)
    if cmd == "push":
        return ("C_PUSH", parts[1], int(parts[2]))
    if cmd == "pop":
        return ("C_POP", parts[1], int(parts[2]))
    if cmd == "label":
        return ("C_LABEL", parts[1])
    if cmd == "goto":
        return ("C_GOTO", parts[1])
    if cmd == "if-goto":
        return ("C_IF", parts[1])
    if cmd == "function":
        return ("C_FUNCTION", parts[1], int(parts[2]))
    if cmd == "call":
        return ("C_CALL", parts[1], int(parts[2]))
    if cmd == "return":
        return ("C_RETURN",)
    raise ValueError(f"Unknown command: {line}")


def translate_file(path, writer):
    writer.set_file_name(path.stem)
    for line in path.read_text(encoding="utf-8").splitlines():
        parsed = parse_line(line)
        if not parsed:
            continue
        t = parsed[0]
        if t == "C_ARITHMETIC":
            writer.write_arithmetic(parsed[1])
        elif t in ("C_PUSH", "C_POP"):
            writer.write_push_pop(t, parsed[1], parsed[2])
        elif t == "C_LABEL":
            writer.write_label(parsed[1])
        elif t == "C_GOTO":
            writer.write_goto(parsed[1])
        elif t == "C_IF":
            writer.write_if(parsed[1])
        elif t == "C_FUNCTION":
            writer.write_function(parsed[1], parsed[2])
        elif t == "C_CALL":
            writer.write_call(parsed[1], parsed[2])
        elif t == "C_RETURN":
            writer.write_return()


def main():
    if len(sys.argv) != 2:
        print("Usage: python VMTranslator.py <file.vm|directory>")
        sys.exit(1)
    target = Path(sys.argv[1])
    writer = CodeWriter()
    if target.is_dir():
        vm_files = sorted(target.glob("*.vm"))
        out = target / (target.name + ".asm")
        writer.write_init()
    else:
        vm_files = [target]
        out = target.with_suffix(".asm")
    for vm in vm_files:
        translate_file(vm, writer)
    out.write_text(writer.to_string(), encoding="utf-8", newline="\n")
    print(out)


if __name__ == "__main__":
    main()
