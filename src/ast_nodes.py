from dataclasses import dataclass, field
from typing import List, Any, Optional, Tuple

# ===== Base =====

@dataclass
class Node:
    pass


# ===== Program / Block =====

@dataclass
class Program(Node):
    name: Optional[str]
    block: "Block"


@dataclass
class Block(Node):
    var_decls: List["VarDecl"] = field(default_factory=list)
    func_decls: List["FuncDecl"] = field(default_factory=list)
    statements: List["Stmt"] = field(default_factory=list)


# ===== Statements =====

@dataclass
class Stmt(Node):
    pass


@dataclass
class Assign(Stmt):
    target: "Expr"
    expr: "Expr"


@dataclass
class ReturnStmt(Stmt):
    expr: Optional["Expr"] = None


@dataclass
class ExprStmt(Stmt):
    expr: "Expr"


@dataclass
class IfStmt(Stmt):
    condition: "Expr"
    then_body: List[Stmt]
    else_body: List[Stmt] = field(default_factory=list)


@dataclass
class WhileStmt(Stmt):
    condition: "Expr"
    body: List[Stmt]


@dataclass
class ForStmt(Stmt):
    var: str
    start: "Expr"
    end: "Expr"
    body: List[Stmt]
    step: Optional["Expr"] = None   # BY
    direction: str = "TO"

@dataclass
class CaseStmt(Stmt):
    expr: "Expr"
    cases: List[Tuple[List["Expr"], List["Stmt"]]]
    else_body: List["Stmt"] = field(default_factory=list)

# ===== Expressions =====

@dataclass
class Expr(Node):
    pass

@dataclass
class BinaryOp(Expr):
    left: Expr
    op: str
    right: Expr


@dataclass
class UnaryOp(Expr):
    op: str
    operand: Expr


@dataclass
class Literal(Expr):
    value: Any
    typ: Optional[str] = None


@dataclass
class VarRef(Expr):
    name: str


@dataclass
class ArrayRef(Expr):
    name: str
    indices: List[Expr]


@dataclass
class CallExpr(Expr):
    name: str
    args: List[Expr]


# ===== Declarations =====

@dataclass
class VarDecl(Node):
    name: str
    typ: str
    dims: Optional[List[int]] = None


@dataclass
class FuncDecl(Node):
    name: str
    params: List[Tuple[str, str, Optional[List[int]]]]
    return_type: Optional[str]
    body: Block
    local_vars: List["VarDecl"] = field(default_factory=list)
    is_function: bool = True
    return_dims: Optional[List[int]] = None