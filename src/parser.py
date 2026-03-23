from tokens import TokenType
from ast_nodes import *


class ParserError(Exception):
    pass


class SimpleParser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.current = tokens[0] if tokens else None

    # ---------------- utils ----------------

    def advance(self):
        self.pos += 1
        self.current = self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def eat(self, t):
        if self.current and self.current.type == t:
            tok = self.current
            self.advance()
            return tok
        raise ParserError(f"Expected {t}, got {self.current}")

    def match(self, t):
        return self.current is not None and self.current.type == t

    # ---------------- entry ----------------

    def parse(self):
        name = None

        if self.match(TokenType.MODULE):
            self.eat(TokenType.MODULE)
            name = self.eat(TokenType.IDENT).value
            self.eat(TokenType.SEMICOLON)

        block = self.parse_block()

        self.eat(TokenType.END)
        if self.match(TokenType.IDENT):
            end_name = self.eat(TokenType.IDENT).value
            if name and end_name != name:
                raise ParserError("Module name mismatch")

        self.eat(TokenType.DOT)
        return Program(name, block)

    # ---------------- block ----------------

    def parse_block(self):
        var_decls = []
        func_decls = []
        statements = []

        # declarations before BEGIN
        while self.match(TokenType.VAR) or self.match(TokenType.PROCEDURE):
            if self.match(TokenType.VAR):
                var_decls.extend(self.parse_var_section())
            else:
                func_decls.append(self.parse_procedure())

        # statements
        if self.match(TokenType.BEGIN):
            self.eat(TokenType.BEGIN)
            statements = self.parse_stmt_list(stop_tokens={TokenType.END})

        return Block(var_decls, func_decls, statements)

    # ---------------- var ----------------

    def parse_var_section(self):
        decls = []
        self.eat(TokenType.VAR)

        while self.match(TokenType.IDENT):
            names = [self.eat(TokenType.IDENT).value]
            while self.match(TokenType.COMMA):
                self.eat(TokenType.COMMA)
                names.append(self.eat(TokenType.IDENT).value)

            self.eat(TokenType.COLON)
            typ, dims = self.parse_type()
            self.eat(TokenType.SEMICOLON)

            for n in names:
                decls.append(VarDecl(n, typ, dims))

        return decls

    # ---------------- types ----------------

    def parse_type(self):
        if self.match(TokenType.INTEGER):
            self.eat(TokenType.INTEGER)
            return "INTEGER", None

        if self.match(TokenType.REAL):
            self.eat(TokenType.REAL)
            return "REAL", None

        # keyword type STRING
        if self.match(TokenType.STRING_T):
            self.eat(TokenType.STRING_T)
            return "STRING", None

        if self.match(TokenType.ARRAY):
            self.eat(TokenType.ARRAY)
            dims = self.parse_array_dims()
            self.eat(TokenType.OF)

            base_typ, inner_dims = self.parse_type()
            if inner_dims:
                dims = dims + inner_dims
            return base_typ, dims

        raise ParserError("Invalid type")

    def parse_array_dims(self):
        dims = []
        self.eat(TokenType.LBRACK)

        dims.append(self.parse_one_dim())
        while self.match(TokenType.COMMA):
            self.eat(TokenType.COMMA)
            dims.append(self.parse_one_dim())

        self.eat(TokenType.RBRACK)
        return dims

    def parse_one_dim(self):
        # allow: NUMBER or NUMBER .. NUMBER
        if not self.match(TokenType.NUMBER):
            raise ParserError("Array dimension must be a NUMBER or range a..b")

        low = self.eat(TokenType.NUMBER).value
        if self.match(TokenType.DOTDOT):
            self.eat(TokenType.DOTDOT)
            high = self.eat(TokenType.NUMBER).value
            low_i = int(float(low))
            high_i = int(float(high))
            if high_i < low_i:
                raise ParserError("Invalid array range")
            return high_i - low_i + 1

        return int(float(low))

    # ---------------- PROCEDURE ----------------

    def parse_params(self):
        params = []
        self.eat(TokenType.LPAREN)

        if not self.match(TokenType.RPAREN):
            params.extend(self.parse_param_group())
            while self.match(TokenType.SEMICOLON):
                self.eat(TokenType.SEMICOLON)
                params.extend(self.parse_param_group())

        self.eat(TokenType.RPAREN)
        return params

    def parse_param_group(self):
        # project rules: pass-by-value only
        if self.match(TokenType.VAR):
            raise ParserError("VAR parameters are not allowed (parameters must be passed by value).")

        names = [self.eat(TokenType.IDENT).value]
        while self.match(TokenType.COMMA):
            self.eat(TokenType.COMMA)
            names.append(self.eat(TokenType.IDENT).value)

        self.eat(TokenType.COLON)
        typ, dims = self.parse_type()

        return [(n, typ, dims) for n in names]

    def parse_procedure(self):
        self.eat(TokenType.PROCEDURE)
        name = self.eat(TokenType.IDENT).value

        params = []
        return_type = None
        return_dims = None

        if self.match(TokenType.LPAREN):
            params = self.parse_params()

        if self.match(TokenType.COLON):
            self.eat(TokenType.COLON)
            return_type, return_dims = self.parse_type()

        self.eat(TokenType.SEMICOLON)

        body = self.parse_block()

        self.eat(TokenType.END)
        if self.match(TokenType.IDENT):
            self.eat(TokenType.IDENT)  # optional end name

        self.eat(TokenType.SEMICOLON)

        return FuncDecl(
            name=name,
            params=params,
            return_type=return_type,
            body=body,
            local_vars=[],
            is_function=(return_type is not None),
            return_dims=return_dims
        )

    # ---------------- STATEMENTS ----------------

    def parse_stmt_list(self, stop_tokens):
        stmts = []
        while self.current and self.current.type not in stop_tokens:
            stmts.append(self.parse_stmt())

            if self.match(TokenType.SEMICOLON):
                self.eat(TokenType.SEMICOLON)

        return stmts

    def parse_stmt(self):
        if self.match(TokenType.RETURN):
            self.eat(TokenType.RETURN)
            expr = None
            if self.current and self.current.type not in (
                TokenType.SEMICOLON, TokenType.END, TokenType.ELSE, TokenType.ELSIF
            ):
                expr = self.parse_expression()
            return ReturnStmt(expr)

        if self.match(TokenType.IF):
            return self.parse_if()

        if self.match(TokenType.WHILE):
            return self.parse_while()

        if self.match(TokenType.FOR):
            return self.parse_for()

        if self.match(TokenType.CASE):
            return self.parse_case()

        if self.match(TokenType.IDENT):
            name = self.eat(TokenType.IDENT).value

            if self.match(TokenType.LPAREN):
                args = self.parse_call_args()
                return ExprStmt(CallExpr(name, args))

            if self.match(TokenType.LBRACK):
                indices = self.parse_indices()
                self.eat(TokenType.ASSIGN)
                return Assign(ArrayRef(name, indices), self.parse_expression())

            if self.match(TokenType.ASSIGN):
                self.eat(TokenType.ASSIGN)
                return Assign(VarRef(name), self.parse_expression())

            raise ParserError("Invalid statement after identifier")

        raise ParserError("Invalid statement")

    def parse_if(self):
        self.eat(TokenType.IF)
        cond = self.parse_expression()
        self.eat(TokenType.THEN)

        then_body = self.parse_stmt_list(stop_tokens={TokenType.ELSIF, TokenType.ELSE, TokenType.END})

        # make it explicit: not supported (prevents silent buggy parsing)
        if self.match(TokenType.ELSIF):
            raise ParserError("ELSIF is not supported")

        else_body = []
        if self.match(TokenType.ELSE):
            self.eat(TokenType.ELSE)
            else_body = self.parse_stmt_list(stop_tokens={TokenType.END})

        self.eat(TokenType.END)
        return IfStmt(condition=cond, then_body=then_body, else_body=else_body)

    def parse_while(self):
        self.eat(TokenType.WHILE)
        cond = self.parse_expression()
        self.eat(TokenType.DO)
        body = self.parse_stmt_list(stop_tokens={TokenType.END})
        self.eat(TokenType.END)
        return WhileStmt(condition=cond, body=body)

    def parse_for(self):
        self.eat(TokenType.FOR)
        var = self.eat(TokenType.IDENT).value
        self.eat(TokenType.ASSIGN)
        start = self.parse_expression()
        self.eat(TokenType.TO)
        end = self.parse_expression()

        step = None
        if self.match(TokenType.BY):
            self.eat(TokenType.BY)
            step = self.parse_expression()

        self.eat(TokenType.DO)
        body = self.parse_stmt_list(stop_tokens={TokenType.END})
        self.eat(TokenType.END)

        return ForStmt(var=var, start=start, end=end, body=body, step=step, direction="TO")

    def parse_case(self):
        self.eat(TokenType.CASE)
        expr = self.parse_expression()
        self.eat(TokenType.OF)

        cases = []

        while self.match(TokenType.NUMBER) or self.match(TokenType.STRING):
            values = [self.parse_literal()]
            while self.match(TokenType.COMMA):
                self.eat(TokenType.COMMA)
                values.append(self.parse_literal())

            self.eat(TokenType.COLON)
            body = self.parse_stmt_list(
                stop_tokens={TokenType.NUMBER, TokenType.STRING, TokenType.ELSE, TokenType.END}
            )
            cases.append((values, body))

        else_body = []
        if self.match(TokenType.ELSE):
            self.eat(TokenType.ELSE)
            else_body = self.parse_stmt_list(stop_tokens={TokenType.END})

        self.eat(TokenType.END)
        return CaseStmt(expr=expr, cases=cases, else_body=else_body)

    # ---------------- helpers ----------------

    def parse_indices(self):
        indices = []
        self.eat(TokenType.LBRACK)
        indices.append(self.parse_expression())
        while self.match(TokenType.COMMA):
            self.eat(TokenType.COMMA)
            indices.append(self.parse_expression())
        self.eat(TokenType.RBRACK)
        return indices

    def parse_call_args(self):
        args = []
        self.eat(TokenType.LPAREN)
        if not self.match(TokenType.RPAREN):
            args.append(self.parse_expression())
            while self.match(TokenType.COMMA):
                self.eat(TokenType.COMMA)
                args.append(self.parse_expression())
        self.eat(TokenType.RPAREN)
        return args

    # ---------------- EXPRESSIONS (priorities) ----------------

    def parse_expression(self):
        left = self.parse_simple_expr()

        if self.match(TokenType.EQ) or self.match(TokenType.NE) or self.match(TokenType.LT) or \
           self.match(TokenType.LE) or self.match(TokenType.GT) or self.match(TokenType.GE):
            op = self.current.value
            self.advance()
            right = self.parse_simple_expr()
            return BinaryOp(left=left, op=op, right=right)

        return left

    def parse_simple_expr(self):
        if self.match(TokenType.PLUS) or self.match(TokenType.MINUS):
            op = self.current.value
            self.advance()
            node = UnaryOp(op=op, operand=self.parse_term())
        else:
            node = self.parse_term()

        while self.match(TokenType.PLUS) or self.match(TokenType.MINUS) or self.match(TokenType.OR):
            op = self.current.value
            self.advance()
            node = BinaryOp(left=node, op=op, right=self.parse_term())

        return node

    def parse_term(self):
        node = self.parse_factor()

        while self.match(TokenType.STAR) or self.match(TokenType.SLASH) or \
              self.match(TokenType.DIV) or self.match(TokenType.MOD) or self.match(TokenType.AND):
            op = self.current.value
            self.advance()
            node = BinaryOp(left=node, op=op, right=self.parse_factor())

        return node

    def parse_factor(self):
        if self.match(TokenType.LPAREN):
            self.eat(TokenType.LPAREN)
            node = self.parse_expression()
            self.eat(TokenType.RPAREN)
            return node

        if self.match(TokenType.PLUS) or self.match(TokenType.MINUS):
            op = self.current.value
            self.advance()
            return UnaryOp(op=op, operand=self.parse_factor())

        if self.match(TokenType.NUMBER):
            raw = self.eat(TokenType.NUMBER).value
            if "." in raw:
                return Literal(value=float(raw), typ="REAL")
            return Literal(value=int(raw), typ="INTEGER")

        if self.match(TokenType.STRING):
            raw = self.eat(TokenType.STRING).value
            return Literal(value=raw[1:-1], typ="STRING")

        if self.match(TokenType.IDENT):
            name = self.eat(TokenType.IDENT).value

            if self.match(TokenType.LPAREN):
                args = self.parse_call_args()
                return CallExpr(name=name, args=args)

            if self.match(TokenType.LBRACK):
                idx = self.parse_indices()
                return ArrayRef(name=name, indices=idx)

            return VarRef(name=name)

        raise ParserError("Invalid expression")

    def parse_literal(self):
        if self.match(TokenType.NUMBER):
            raw = self.eat(TokenType.NUMBER).value
            if "." in raw:
                return Literal(value=float(raw), typ="REAL")
            return Literal(value=int(raw), typ="INTEGER")

        if self.match(TokenType.STRING):
            raw = self.eat(TokenType.STRING).value
            return Literal(value=raw[1:-1], typ="STRING")

        raise ParserError("Invalid literal")
