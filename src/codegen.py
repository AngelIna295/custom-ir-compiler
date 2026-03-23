class CodeGenerator:
    def __init__(self):
        self.lines = []
        self.temp_counter = 0
        self.label_counter = 0

    # ---------- utils ----------

    def emit(self, s):
        self.lines.append(s)

    def new_temp(self):
        self.temp_counter += 1
        return f"t{self.temp_counter}"

    def new_label(self):
        self.label_counter += 1
        return f"L{self.label_counter}"

    # ---------- entry ----------

    def generate(self, program):
        # native/library functions
        self.emit("NATIVE Print")
        self.emit("NATIVE INT_TO_REAL")
        self.emit("NATIVE REAL_TO_INT")
        self.emit("NATIVE INT_TO_STR")
        self.emit("NATIVE STR_TO_INT")
        self.emit("")

        self.visit(program)
        return "\n".join(self.lines)

    def visit(self, node):
        name = node.__class__.__name__
        return getattr(self, f"visit_{name}")(node)

    # ---------- program / block ----------

    def visit_Program(self, node):
        self.visit(node.block)

    def _emit_allocs(self, block):
        # allocate arrays (scalars default to 0/0.0/"", VM handles missing scalars)
        for v in block.var_decls:
            if v.dims:
                dims = " ".join(str(d) for d in v.dims)
                self.emit(f"ALLOC {v.name} {dims} {v.typ}")

    def visit_Block(self, node):
        # allocate arrays first
        self._emit_allocs(node)

        for f in node.func_decls:
            self.visit(f)
        for s in node.statements:
            self.visit(s)

    # ---------- functions ----------

    def visit_FuncDecl(self, node):
        params = ", ".join(p[0] for p in node.params)
        ret = node.return_type or "VOID"

        self.emit(f"FUNC {node.name}({params}) -> {ret}")

        # allocate arrays inside function body before statements
        self._emit_allocs(node.body)

        # nested functions then statements
        for f in node.body.func_decls:
            self.visit(f)
        for s in node.body.statements:
            self.visit(s)

        if node.return_type is None:
            self.emit("RETURN")

        self.emit("END")
        self.emit("")

    # ---------- statements ----------

    def visit_Assign(self, node):
        value = self.visit(node.expr)

        if hasattr(node.target, "indices"):
            idx = ", ".join(self.visit(i) for i in node.target.indices)
            self.emit(f"{node.target.name}[{idx}] = {value}")
        else:
            self.emit(f"{node.target.name} = {value}")

    def visit_ReturnStmt(self, node):
        if node.expr:
            v = self.visit(node.expr)
            self.emit(f"RETURN {v}")
        else:
            self.emit("RETURN")

    def visit_ExprStmt(self, node):
        self.visit(node.expr)

    def visit_IfStmt(self, node):
        else_label = self.new_label()
        end_label = self.new_label()

        cond = self.visit(node.condition)
        self.emit(f"IF_FALSE {cond} GOTO {else_label}")

        for s in node.then_body:
            self.visit(s)

        self.emit(f"GOTO {end_label}")
        self.emit(f"{else_label}:")

        for s in node.else_body:
            self.visit(s)

        self.emit(f"{end_label}:")

    def visit_WhileStmt(self, node):
        start = self.new_label()
        end = self.new_label()

        self.emit(f"{start}:")
        cond = self.visit(node.condition)
        self.emit(f"IF_FALSE {cond} GOTO {end}")

        for s in node.body:
            self.visit(s)

        self.emit(f"GOTO {start}")
        self.emit(f"{end}:")

    def visit_ForStmt(self, node):
        start_val = self.visit(node.start)
        end_val = self.visit(node.end)
        step_val = self.visit(node.step) if node.step else "1"

        self.emit(f"{node.var} = {start_val}")

        begin = self.new_label()
        finish = self.new_label()

        self.emit(f"{begin}:")
        t = self.new_temp()
        self.emit(f"{t} = {node.var} <= {end_val}")
        self.emit(f"IF_FALSE {t} GOTO {finish}")

        for s in node.body:
            self.visit(s)

        self.emit(f"{node.var} = {node.var} + {step_val}")
        self.emit(f"GOTO {begin}")
        self.emit(f"{finish}:")

    def visit_CaseStmt(self, node):
        end_label = self.new_label()
        expr = self.visit(node.expr)

        for values, body in node.cases:
            match_label = self.new_label()
            next_label = self.new_label()

            for v in values:
                t = self.new_temp()
                self.emit(f"{t} = {expr} == {self.visit(v)}")
                self.emit(f"IF {t} GOTO {match_label}")

            self.emit(f"GOTO {next_label}")

            self.emit(f"{match_label}:")
            for s in body:
                self.visit(s)
            self.emit(f"GOTO {end_label}")

            self.emit(f"{next_label}:")

        if node.else_body:
            for s in node.else_body:
                self.visit(s)

        self.emit(f"{end_label}:")

    # ---------- expressions ----------

    def visit_Literal(self, node):
        if isinstance(node.value, str):
            return '"' + node.value.replace('"', '\\"') + '"'
        return str(node.value)

    def visit_VarRef(self, node):
        return node.name

    def visit_ArrayRef(self, node):
        idx = ", ".join(self.visit(i) for i in node.indices)
        t = self.new_temp()
        self.emit(f"{t} = {node.name}[{idx}]")
        return t

    def visit_CallExpr(self, node):
        args = [self.visit(a) for a in node.args]
        t = self.new_temp()
        self.emit(f"{t} = CALL {node.name}({', '.join(args)})")
        return t

    def visit_BinaryOp(self, node):
        a = self.visit(node.left)
        b = self.visit(node.right)
        t = self.new_temp()
        self.emit(f"{t} = {a} {node.op} {b}")
        return t

    def visit_UnaryOp(self, node):
        v = self.visit(node.operand)
        t = self.new_temp()
        self.emit(f"{t} = {node.op}{v}")
        return t
