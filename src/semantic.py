from ast_nodes import *


class SemanticError(Exception):
    pass


class Symbol:
    def __init__(self, name, typ, dims=None, is_function=False, params=None):
        self.name = name
        self.type = typ
        self.dims = dims
        self.is_function = is_function
        self.params = params or []


class SymbolTable:
    def __init__(self, parent=None):
        self.parent = parent
        self.symbols = {}

    def declare(self, sym: Symbol):
        if sym.name in self.symbols:
            raise SemanticError(f"Redefinition of {sym.name}")
        self.symbols[sym.name] = sym

    def lookup(self, name: str) -> Symbol:
        if name in self.symbols:
            return self.symbols[name]
        if self.parent:
            return self.parent.lookup(name)
        raise SemanticError(f"Undeclared identifier {name}")


class SemanticAnalyzer:
    def __init__(self):
        self.global_scope = SymbolTable()
        self.current_return_type = None
        self.current_return_dims = None

        # natives
        self.global_scope.declare(Symbol("Print", "VOID", is_function=True, params=[("ANY", None)]))

        # explicit conversions (required by assignment text)
        self.global_scope.declare(Symbol("INT_TO_REAL", "REAL", is_function=True, params=[("INTEGER", None)]))
        self.global_scope.declare(Symbol("REAL_TO_INT", "INTEGER", is_function=True, params=[("REAL", None)]))
        self.global_scope.declare(Symbol("INT_TO_STR", "STRING", is_function=True, params=[("INTEGER", None)]))
        self.global_scope.declare(Symbol("STR_TO_INT", "INTEGER", is_function=True, params=[("STRING", None)]))

    def analyze(self, node):
        self.visit(node, self.global_scope)

    def visit(self, node, scope):
        method = getattr(self, f"visit_{type(node).__name__}")
        return method(node, scope)

    # ---------- program / block ----------

    def visit_Program(self, node, scope):
        self.visit(node.block, scope)

    def visit_Block(self, node, scope):
        for v in node.var_decls:
            scope.declare(Symbol(v.name, v.typ, v.dims))

        for f in node.func_decls:
            scope.declare(
                Symbol(
                    f.name,
                    f.return_type or "VOID",
                    f.return_dims,
                    is_function=True,
                    params=[(ptyp, pdims) for (_n, ptyp, pdims) in f.params],
                )
            )

        for f in node.func_decls:
            self.visit_FuncDecl(f, scope)

        for s in node.statements:
            self.visit(s, scope)

    # ---------- functions ----------

    def visit_FuncDecl(self, node, scope):
        func_scope = SymbolTable(scope)

        for name, typ, dims in node.params:
            func_scope.declare(Symbol(name, typ, dims))

        for v in node.body.var_decls:
            func_scope.declare(Symbol(v.name, v.typ, v.dims))

        for f in node.body.func_decls:
            func_scope.declare(
                Symbol(
                    f.name,
                    f.return_type or "VOID",
                    f.return_dims,
                    is_function=True,
                    params=[(ptyp, pdims) for (_n, ptyp, pdims) in f.params],
                )
            )

        old_ret_t = self.current_return_type
        old_ret_d = self.current_return_dims
        self.current_return_type = node.return_type
        self.current_return_dims = node.return_dims

        for f in node.body.func_decls:
            self.visit_FuncDecl(f, func_scope)

        for s in node.body.statements:
            self.visit(s, func_scope)

        self.current_return_type = old_ret_t
        self.current_return_dims = old_ret_d

    # ---------- statements ----------

    def visit_Assign(self, node, scope):
        target = self.eval_expr(node.target, scope)
        value = self.eval_expr(node.expr, scope)

        if target.type != value.type:
            raise SemanticError("Assignment type mismatch")

        if (target.dims is None) != (value.dims is None):
            raise SemanticError("Assignment array/non-array mismatch")

        if target.dims is not None and value.dims is not None:
            if len(target.dims) != len(value.dims):
                raise SemanticError("Assignment array dimension mismatch")

    def visit_ReturnStmt(self, node, scope):
        if self.current_return_type is None:
            raise SemanticError("RETURN outside function")

        if node.expr is None:
            if self.current_return_type not in (None, "VOID"):
                raise SemanticError("Missing return value")
            return

        r = self.eval_expr(node.expr, scope)

        if r.type != self.current_return_type:
            raise SemanticError("Wrong return type")

        if self.current_return_dims is not None:
            if r.dims is None:
                raise SemanticError("Returning non-array from array-returning function")
            if len(r.dims) != len(self.current_return_dims):
                raise SemanticError("Wrong return array dimension")
        else:
            if r.dims is not None:
                raise SemanticError("Returning array from non-array function")

    def visit_ExprStmt(self, node, scope):
        self.eval_expr(node.expr, scope)

    def visit_IfStmt(self, node, scope):
        self.eval_expr(node.condition, scope)
        for s in node.then_body:
            self.visit(s, scope)
        for s in node.else_body:
            self.visit(s, scope)

    def visit_WhileStmt(self, node, scope):
        self.eval_expr(node.condition, scope)
        for s in node.body:
            self.visit(s, scope)

    def visit_ForStmt(self, node, scope):
        scope.lookup(node.var)
        self.eval_expr(node.start, scope)
        self.eval_expr(node.end, scope)
        if node.step:
            self.eval_expr(node.step, scope)
        for s in node.body:
            self.visit(s, scope)

    def visit_CaseStmt(self, node, scope):
        self.eval_expr(node.expr, scope)
        for values, body in node.cases:
            for v in values:
                self.eval_expr(v, scope)
            for s in body:
                self.visit(s, scope)
        for s in node.else_body:
            self.visit(s, scope)

    # ---------- expressions ----------

    def eval_expr(self, expr, scope) -> Symbol:
        if isinstance(expr, Literal):
            if isinstance(expr.value, int):
                return Symbol("<lit>", "INTEGER")
            if isinstance(expr.value, float):
                return Symbol("<lit>", "REAL")
            return Symbol("<lit>", "STRING")

        if isinstance(expr, VarRef):
            return scope.lookup(expr.name)

        if isinstance(expr, ArrayRef):
            arr = scope.lookup(expr.name)
            if not arr.dims:
                raise SemanticError("Indexing non-array")
            if len(expr.indices) != len(arr.dims):
                raise SemanticError("Wrong array dimensions")
            for i in expr.indices:
                t = self.eval_expr(i, scope)
                if t.type != "INTEGER" or t.dims is not None:
                    raise SemanticError("Array index must be INTEGER")
            return Symbol("<elem>", arr.type)

        if isinstance(expr, CallExpr):
            f = scope.lookup(expr.name)
            if not f.is_function:
                raise SemanticError(f"{expr.name} is not a function")

            if f.params:
                if len(expr.args) != len(f.params):
                    raise SemanticError(
                        f"Wrong number of arguments for {expr.name}: expected {len(f.params)}, got {len(expr.args)}"
                    )
                for (arg_expr, (ptyp, pdims)) in zip(expr.args, f.params):
                    a = self.eval_expr(arg_expr, scope)

                    if ptyp == "ANY":
                        continue

                    if a.type != ptyp:
                        raise SemanticError("Argument type mismatch")

                    if (pdims is None) != (a.dims is None):
                        raise SemanticError("Argument array/non-array mismatch")

                    if pdims is not None and a.dims is not None:
                        if len(pdims) != len(a.dims):
                            raise SemanticError("Argument array dimension mismatch")
            else:
                for a in expr.args:
                    self.eval_expr(a, scope)

            return Symbol("<call>", f.type, dims=f.dims)

        if isinstance(expr, BinaryOp):
            l = self.eval_expr(expr.left, scope)
            r = self.eval_expr(expr.right, scope)

            if l.type != r.type:
                raise SemanticError("Binary op type mismatch")

            if (l.dims is None) != (r.dims is None):
                raise SemanticError("Binary op array/non-array mismatch")

            if l.dims is not None:
                raise SemanticError("Binary ops on arrays are not supported")

            if expr.op in ("+", "-", "*", "/"):
                if l.type not in ("INTEGER", "REAL"):
                    raise SemanticError("Invalid arithmetic type")

            return Symbol("<tmp>", l.type)

        if isinstance(expr, UnaryOp):
            v = self.eval_expr(expr.operand, scope)
            if v.dims is not None:
                raise SemanticError("Unary op on array is not supported")
            return Symbol("<tmp>", v.type)

        raise SemanticError("Invalid expression")
