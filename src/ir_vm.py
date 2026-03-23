import re

class IRRuntimeError(Exception):
    pass


def _strip_quotes(s: str) -> str:
    s = s.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1].replace('\\"', '"')
    return s


class IRVM:
    def __init__(self):
        self.globals = {}
        self.funcs = {}          # name -> (params, instructions)
        self.native = set()
        self.main_code = []

    # ----------- load IR -----------

    def load(self, ir_text: str):
        self.globals = {}
        self.funcs = {}
        self.native = set()
        self.main_code = []

        lines = [ln.rstrip() for ln in ir_text.splitlines()]
        lines = [ln for ln in lines if ln.strip() != ""]

        i = 0
        while i < len(lines):
            ln = lines[i].strip()

            if ln.startswith("NATIVE "):
                self.native.add(ln.split(None, 1)[1].strip())
                i += 1
                continue

            if ln.startswith("FUNC "):
                m = re.match(r"^FUNC\s+([A-Za-z_]\w*)\((.*?)\)\s*->\s*(\w+)\s*$", ln)
                if not m:
                    raise IRRuntimeError(f"Bad FUNC header: {ln}")

                fname = m.group(1)
                params_raw = m.group(2).strip()
                params = [p.strip() for p in params_raw.split(",") if p.strip()] if params_raw else []

                body = []
                i += 1
                while i < len(lines) and lines[i].strip() != "END":
                    body.append(lines[i].strip())
                    i += 1
                if i >= len(lines) or lines[i].strip() != "END":
                    raise IRRuntimeError(f"Missing END for {fname}")
                i += 1

                self.funcs[fname] = (params, body)
                continue

            self.main_code.append(ln)
            i += 1

    # ----------- env helpers -----------

    def _get(self, env, name):
        if name in env:
            return env[name]
        if name in self.globals:
            return self.globals[name]
        return 0

    def _set(self, env, name, value):
        # keep temps local
        if name.startswith("t"):
            env[name] = value
        else:
            self.globals[name] = value

    # ----------- expression eval -----------

    def _split_args(self, s: str):
        out, cur = [], []
        in_str, esc = False, False
        for ch in s:
            if in_str:
                cur.append(ch)
                if esc:
                    esc = False
                elif ch == "\\":
                    esc = True
                elif ch == '"':
                    in_str = False
                continue

            if ch == '"':
                in_str = True
                cur.append(ch)
                continue

            if ch == ",":
                out.append("".join(cur).strip())
                cur = []
            else:
                cur.append(ch)
        if cur:
            out.append("".join(cur).strip())
        return out

    def _atom(self, env, token: str):
        token = token.strip()

        if len(token) >= 2 and token[0] == '"' and token[-1] == '"':
            return _strip_quotes(token)

        if re.fullmatch(r"-?\d+\.\d+", token):
            return float(token)
        if re.fullmatch(r"-?\d+", token):
            return int(token)

        return self._get(env, token)

    def _eval(self, env, expr: str):
        expr = expr.strip()

        # call f(...)
        if expr.startswith("CALL "):
            m = re.match(r"^CALL\s+([A-Za-z_]\w*)\((.*)\)\s*$", expr)
            if not m:
                raise IRRuntimeError(f"Bad CALL: {expr}")
            fname = m.group(1)
            args_raw = m.group(2).strip()
            args = []
            if args_raw:
                args = [self._eval(env, a) for a in self._split_args(args_raw)]
            return self._call(fname, args)

        # binary operations (simple, because IR has no parentheses)
        for op in ["<=", ">=", "==", "=", "#", "<", ">", "MOD", "+", "-", "*", "/"]:
            if op == "MOD":
                m = re.search(r"\s+MOD\s+", expr)
                if not m:
                    continue
                a_s = expr[:m.start()]
                b_s = expr[m.end():]
            else:
                idx = expr.find(f" {op} ")
                if idx == -1:
                    continue
                a_s = expr[:idx]
                b_s = expr[idx + len(op) + 2:]

            a = self._eval(env, a_s)
            b = self._eval(env, b_s)

            if op == "+": return a + b
            if op == "-": return a - b
            if op == "*": return a * b
            if op == "/": return a / b
            if op == "MOD": return int(a) % int(b)

            if op in ("=", "=="): return 1 if a == b else 0
            if op == "#": return 1 if a != b else 0
            if op == "<": return 1 if a < b else 0
            if op == ">": return 1 if a > b else 0
            if op == "<=": return 1 if a <= b else 0
            if op == ">=": return 1 if a >= b else 0

        return self._atom(env, expr)

    # ----------- natives -----------

    def _native_Print(self, args):
        print(args[0])
        return 0

    def _native_INT_TO_REAL(self, args):
        return float(int(args[0]))

    def _native_REAL_TO_INT(self, args):
        return int(float(args[0]))

    def _native_INT_TO_STR(self, args):
        return str(int(args[0]))

    def _native_STR_TO_INT(self, args):
        return int(str(args[0]))

    # ----------- calls -----------

    def _call(self, fname: str, args):
        if fname in self.native:
            if fname == "Print":
                return self._native_Print(args)
            if fname == "INT_TO_REAL":
                return self._native_INT_TO_REAL(args)
            if fname == "REAL_TO_INT":
                return self._native_REAL_TO_INT(args)
            if fname == "INT_TO_STR":
                return self._native_INT_TO_STR(args)
            if fname == "STR_TO_INT":
                return self._native_STR_TO_INT(args)
            raise IRRuntimeError(f"Unknown native {fname}")

        if fname not in self.funcs:
            raise IRRuntimeError(f"Undefined function {fname}")

        params, code = self.funcs[fname]
        env = {}
        for p, v in zip(params, args):
            env[p] = v

        ret = self._exec(env, code)
        return ret if ret is not None else 0

    # ----------- exec -----------

    def _labels(self, code):
        labels = {}
        for i, ln in enumerate(code):
            if ln.endswith(":"):
                labels[ln[:-1]] = i
        return labels

    def _exec(self, env, code):
        labels = self._labels(code)
        ip = 0

        def goto(lbl):
            nonlocal ip
            if lbl not in labels:
                raise IRRuntimeError(f"Unknown label {lbl}")
            ip = labels[lbl]

        while ip < len(code):
            ln = code[ip].strip()
            ip += 1

            if ln.endswith(":"):
                continue

            if ln.startswith("IF_FALSE "):
                m = re.match(r"^IF_FALSE\s+(.+)\s+GOTO\s+(L\d+)$", ln)
                cond = self._eval(env, m.group(1))
                if int(cond) == 0:
                    goto(m.group(2))
                continue

            if ln.startswith("IF "):
                m = re.match(r"^IF\s+(.+)\s+GOTO\s+(L\d+)$", ln)
                cond = self._eval(env, m.group(1))
                if int(cond) != 0:
                    goto(m.group(2))
                continue

            if ln.startswith("GOTO "):
                goto(ln.split()[1])
                continue

            if ln.startswith("RETURN"):
                rest = ln[6:].strip()
                return 0 if rest == "" else self._eval(env, rest)

            # assignment: x = expr (expr can be CALL, binary, var, literal)
            m = re.match(r"^([A-Za-z_]\w*)\s*=\s*(.+)$", ln)
            if m:
                name = m.group(1)
                rhs = m.group(2)
                val = self._eval(env, rhs)
                self._set(env, name, val)
                continue

            raise IRRuntimeError(f"Unknown instruction: {ln}")

        return None

    def run(self):
        self._exec({}, self.main_code)
