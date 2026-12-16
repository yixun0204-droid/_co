import sys
import re
from pathlib import Path

KEYWORDS = {
    "class","constructor","function","method","field","static","var",
    "int","char","boolean","void","true","false","null","this",
    "let","do","if","else","while","return"
}
SYMBOLS = set("{}()[].,;+-*/&|<>=~")
OPS = {"+": "add", "-": "sub", "&": "and", "|": "or", "<": "lt", ">": "gt", "=": "eq"}
UNARY = {"-": "neg", "~": "not"}
KIND_SEG = {"static": "static", "field": "this", "arg": "argument", "var": "local"}


class Tokenizer:
    TOKEN_RE = re.compile(
        r'"([^"\n]*)"|(\d+)|([A-Za-z_]\w*)|([{}()\[\].,;+\-*/&|<>=~])'
    )

    def __init__(self, text):
        self.tokens = []
        self.i = 0
        self._scan(self._strip_comments(text))

    def _strip_comments(self, text):
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        text = re.sub(r"//[^\n]*", "", text)
        return text

    def _scan(self, text):
        for m in self.TOKEN_RE.finditer(text):
            s, n, ident, sym = m.groups()
            if s is not None:
                self.tokens.append(("stringConstant", s))
            elif n is not None:
                self.tokens.append(("integerConstant", n))
            elif ident is not None:
                if ident in KEYWORDS:
                    self.tokens.append(("keyword", ident))
                else:
                    self.tokens.append(("identifier", ident))
            elif sym is not None:
                self.tokens.append(("symbol", sym))

    def has_more(self):
        return self.i < len(self.tokens)

    def peek(self):
        return self.tokens[self.i] if self.has_more() else (None, None)

    def advance(self):
        tok = self.tokens[self.i]
        self.i += 1
        return tok

    def expect(self, ttype=None, value=None):
        tok = self.advance()
        if ttype and tok[0] != ttype:
            raise ValueError(f"Expected type {ttype}, got {tok}")
        if value is not None:
            if isinstance(value, (set, tuple, list)):
                if tok[1] not in value:
                    raise ValueError(f"Expected one of {value}, got {tok}")
            elif tok[1] != value:
                raise ValueError(f"Expected {value}, got {tok}")
        return tok


class SymbolTable:
    def __init__(self):
        self.class_scope = {}
        self.sub_scope = {}
        self.counts = {"static": 0, "field": 0, "arg": 0, "var": 0}

    def start_subroutine(self):
        self.sub_scope = {}
        self.counts["arg"] = 0
        self.counts["var"] = 0

    def define(self, name, type_, kind):
        idx = self.counts[kind]
        entry = {"type": type_, "kind": kind, "index": idx}
        if kind in ("static", "field"):
            self.class_scope[name] = entry
        else:
            self.sub_scope[name] = entry
        self.counts[kind] += 1

    def var_count(self, kind):
        return self.counts[kind]

    def _lookup(self, name):
        return self.sub_scope.get(name) or self.class_scope.get(name)

    def kind_of(self, name):
        e = self._lookup(name)
        return e["kind"] if e else None

    def type_of(self, name):
        e = self._lookup(name)
        return e["type"] if e else None

    def index_of(self, name):
        e = self._lookup(name)
        return e["index"] if e else None


class VMWriter:
    def __init__(self):
        self.lines = []

    def write_push(self, seg, idx): self.lines.append(f"push {seg} {idx}")
    def write_pop(self, seg, idx): self.lines.append(f"pop {seg} {idx}")
    def write_arithmetic(self, cmd): self.lines.append(cmd)
    def write_label(self, label): self.lines.append(f"label {label}")
    def write_goto(self, label): self.lines.append(f"goto {label}")
    def write_if(self, label): self.lines.append(f"if-goto {label}")
    def write_call(self, name, n): self.lines.append(f"call {name} {n}")
    def write_function(self, name, n): self.lines.append(f"function {name} {n}")
    def write_return(self): self.lines.append("return")
    def result(self): return "\n".join(self.lines) + "\n"


class CompilationEngine:
    def __init__(self, tokens):
        self.t = tokens
        self.st = SymbolTable()
        self.vm = VMWriter()
        self.class_name = ""
        self.label_id = 0

    def _new_label(self, base):
        label = f"{base}{self.label_id}"
        self.label_id += 1
        return label

    def compile_class(self):
        self.t.expect("keyword", "class")
        self.class_name = self.t.expect("identifier")[1]
        self.t.expect("symbol", "{")
        while self.t.peek()[1] in ("static", "field"):
            self.compile_class_var_dec()
        while self.t.peek()[1] in ("constructor", "function", "method"):
            self.compile_subroutine()
        self.t.expect("symbol", "}")
        return self.vm.result()

    def compile_class_var_dec(self):
        kind = self.t.expect("keyword", ("static", "field"))[1]
        type_ = self._compile_type()
        name = self.t.expect("identifier")[1]
        self.st.define(name, type_, kind)
        while self.t.peek()[1] == ",":
            self.t.expect("symbol", ",")
            name = self.t.expect("identifier")[1]
            self.st.define(name, type_, kind)
        self.t.expect("symbol", ";")

    def _compile_type(self):
        tok = self.t.peek()
        if tok[0] == "keyword" and tok[1] in ("int", "char", "boolean"):
            return self.t.advance()[1]
        return self.t.expect("identifier")[1]

    def compile_subroutine(self):
        self.st.start_subroutine()
        sub_kind = self.t.expect("keyword", ("constructor", "function", "method"))[1]
        self.t.advance()  # return type (void or type)
        sub_name = self.t.expect("identifier")[1]
        if sub_kind == "method":
            self.st.define("this", self.class_name, "arg")
        self.t.expect("symbol", "(")
        self.compile_parameter_list()
        self.t.expect("symbol", ")")
        self._compile_subroutine_body(sub_kind, sub_name)

    def compile_parameter_list(self):
        if self.t.peek()[1] == ")":
            return
        type_ = self._compile_type()
        name = self.t.expect("identifier")[1]
        self.st.define(name, type_, "arg")
        while self.t.peek()[1] == ",":
            self.t.expect("symbol", ",")
            type_ = self._compile_type()
            name = self.t.expect("identifier")[1]
            self.st.define(name, type_, "arg")

    def _compile_subroutine_body(self, sub_kind, sub_name):
        self.t.expect("symbol", "{")
        while self.t.peek()[1] == "var":
            self.compile_var_dec()
        n_locals = self.st.var_count("var")
        self.vm.write_function(f"{self.class_name}.{sub_name}", n_locals)
        if sub_kind == "constructor":
            n_fields = self.st.var_count("field")
            self.vm.write_push("constant", n_fields)
            self.vm.write_call("Memory.alloc", 1)
            self.vm.write_pop("pointer", 0)
        elif sub_kind == "method":
            self.vm.write_push("argument", 0)
            self.vm.write_pop("pointer", 0)
        self.compile_statements()
        self.t.expect("symbol", "}")

    def compile_var_dec(self):
        self.t.expect("keyword", "var")
        type_ = self._compile_type()
        name = self.t.expect("identifier")[1]
        self.st.define(name, type_, "var")
        while self.t.peek()[1] == ",":
            self.t.expect("symbol", ",")
            name = self.t.expect("identifier")[1]
            self.st.define(name, type_, "var")
        self.t.expect("symbol", ";")

    def compile_statements(self):
        while self.t.peek()[1] in ("let", "if", "while", "do", "return"):
            kw = self.t.peek()[1]
            if kw == "let": self.compile_let()
            elif kw == "if": self.compile_if()
            elif kw == "while": self.compile_while()
            elif kw == "do": self.compile_do()
            elif kw == "return": self.compile_return()

    def compile_let(self):
        self.t.expect("keyword", "let")
        name = self.t.expect("identifier")[1]
        is_array = False
        if self.t.peek()[1] == "[":
            is_array = True
            self.t.expect("symbol", "[")
            self.compile_expression()
            self.t.expect("symbol", "]")
            self._push_var(name)
            self.vm.write_arithmetic("add")
        self.t.expect("symbol", "=")
        self.compile_expression()
        self.t.expect("symbol", ";")
        if is_array:
            self.vm.write_pop("temp", 0)
            self.vm.write_pop("pointer", 1)
            self.vm.write_push("temp", 0)
            self.vm.write_pop("that", 0)
        else:
            self._pop_var(name)

    def compile_if(self):
        self.t.expect("keyword", "if")
        else_label = self._new_label("IF_FALSE")
        end_label = self._new_label("IF_END")
        self.t.expect("symbol", "(")
        self.compile_expression()
        self.t.expect("symbol", ")")
        self.vm.write_arithmetic("not")
        self.vm.write_if(else_label)
        self.t.expect("symbol", "{")
        self.compile_statements()
        self.t.expect("symbol", "}")
        self.vm.write_goto(end_label)
        self.vm.write_label(else_label)
        if self.t.peek()[1] == "else":
            self.t.expect("keyword", "else")
            self.t.expect("symbol", "{")
            self.compile_statements()
            self.t.expect("symbol", "}")
        self.vm.write_label(end_label)

    def compile_while(self):
        self.t.expect("keyword", "while")
        start = self._new_label("WHILE_EXP")
        end = self._new_label("WHILE_END")
        self.vm.write_label(start)
        self.t.expect("symbol", "(")
        self.compile_expression()
        self.t.expect("symbol", ")")
        self.vm.write_arithmetic("not")
        self.vm.write_if(end)
        self.t.expect("symbol", "{")
        self.compile_statements()
        self.t.expect("symbol", "}")
        self.vm.write_goto(start)
        self.vm.write_label(end)

    def compile_do(self):
        self.t.expect("keyword", "do")
        self._compile_subroutine_call()
        self.t.expect("symbol", ";")
        self.vm.write_pop("temp", 0)

    def compile_return(self):
        self.t.expect("keyword", "return")
        if self.t.peek()[1] != ";":
            self.compile_expression()
        else:
            self.vm.write_push("constant", 0)
        self.t.expect("symbol", ";")
        self.vm.write_return()

    def compile_expression(self):
        self.compile_term()
        while self.t.peek()[1] in set(OPS.keys()) | {"*", "/"}:
            op = self.t.advance()[1]
            self.compile_term()
            if op in OPS:
                self.vm.write_arithmetic(OPS[op])
            elif op == "*":
                self.vm.write_call("Math.multiply", 2)
            elif op == "/":
                self.vm.write_call("Math.divide", 2)

    def compile_term(self):
        ttype, value = self.t.peek()
        if ttype == "integerConstant":
            self.t.advance()
            self.vm.write_push("constant", int(value))
        elif ttype == "stringConstant":
            self.t.advance()
            self.vm.write_push("constant", len(value))
            self.vm.write_call("String.new", 1)
            for ch in value:
                self.vm.write_push("constant", ord(ch))
                self.vm.write_call("String.appendChar", 2)
        elif ttype == "keyword" and value in ("true", "false", "null", "this"):
            self.t.advance()
            if value == "true":
                self.vm.write_push("constant", 0)
                self.vm.write_arithmetic("not")
            elif value in ("false", "null"):
                self.vm.write_push("constant", 0)
            elif value == "this":
                self.vm.write_push("pointer", 0)
        elif ttype == "symbol" and value in UNARY:
            op = self.t.advance()[1]
            self.compile_term()
            self.vm.write_arithmetic(UNARY[op])
        elif ttype == "symbol" and value == "(":
            self.t.expect("symbol", "(")
            self.compile_expression()
            self.t.expect("symbol", ")")
        elif ttype == "identifier":
            # lookahead
            next_val = self.t.tokens[self.t.i + 1][1] if self.t.i + 1 < len(self.t.tokens) else None
            if next_val in ("(", "."):
                self._compile_subroutine_call()
            elif next_val == "[":
                name = self.t.advance()[1]
                self.t.expect("symbol", "[")
                self.compile_expression()
                self.t.expect("symbol", "]")
                self._push_var(name)
                self.vm.write_arithmetic("add")
                self.vm.write_pop("pointer", 1)
                self.vm.write_push("that", 0)
            else:
                name = self.t.advance()[1]
                self._push_var(name)
        else:
            raise ValueError(f"Unexpected term: {ttype}, {value}")

    def _compile_subroutine_call(self):
        name = self.t.expect("identifier")[1]
        n_args = 0
        if self.t.peek()[1] == ".":
            self.t.expect("symbol", ".")
            sub_name = self.t.expect("identifier")[1]
            if self.st.kind_of(name) is not None:
                # method call on object
                self._push_var(name)
                class_name = self.st.type_of(name)
                n_args += 1
            else:
                class_name = name
            full_name = f"{class_name}.{sub_name}"
        else:
            # method call on this
            self.vm.write_push("pointer", 0)
            full_name = f"{self.class_name}.{name}"
            n_args += 1
        self.t.expect("symbol", "(")
        n_args += self.compile_expression_list()
        self.t.expect("symbol", ")")
        self.vm.write_call(full_name, n_args)

    def compile_expression_list(self):
        n = 0
        if self.t.peek()[1] != ")":
            self.compile_expression()
            n = 1
            while self.t.peek()[1] == ",":
                self.t.expect("symbol", ",")
                self.compile_expression()
                n += 1
        return n

    def _push_var(self, name):
        kind = self.st.kind_of(name)
        if kind is None:
            raise ValueError(f"Undefined variable: {name}")
        self.vm.write_push(KIND_SEG[kind], self.st.index_of(name))

    def _pop_var(self, name):
        kind = self.st.kind_of(name)
        if kind is None:
            raise ValueError(f"Undefined variable: {name}")
        self.vm.write_pop(KIND_SEG[kind], self.st.index_of(name))


def compile_file(path: Path):
    tokens = Tokenizer(path.read_text(encoding="utf-8"))
    engine = CompilationEngine(tokens)
    vm = engine.compile_class()
    out = path.with_suffix(".vm")
    out.write_text(vm, encoding="utf-8", newline="\n")
    return out


def main():
    if len(sys.argv) != 2:
        print("Usage: python JackCompiler.py <file.jack|directory>")
        sys.exit(1)
    target = Path(sys.argv[1])
    if target.is_dir():
        files = sorted(target.glob("*.jack"))
    else:
        files = [target]
    for f in files:
        out = compile_file(f)
        print(out)


if __name__ == "__main__":
    main()
