import re
from dataclasses import dataclass
from typing import Iterator
from tokens import TokenType, KEYWORDS

@dataclass
class Token:
    type: str
    value: str
    line: int
    column: int

class LexerError(Exception):
    pass

class Lexer:

    TOKEN_SPEC = [
        (TokenType.NUMBER,  r'\d+\.\d+|\d+'),
        (TokenType.STRING,  r'"[^"]*"'),
        (TokenType.IDENT,   r'[A-Za-z_][A-Za-z0-9_]*'),

        # multi-char ops
        (TokenType.ASSIGN, r':='),
        (TokenType.LE,     r'<='), 
        (TokenType.GE,     r'>='),
        (TokenType.NE,     r'#'),
        (TokenType.DOTDOT, r'\.\.'),

        # single-char ops
        (TokenType.EQ,     r'='),
        (TokenType.LT,     r'<'),
        (TokenType.GT,     r'>'),
        (TokenType.PLUS,   r'\+'),
        (TokenType.MINUS,  r'-'),
        (TokenType.STAR,   r'\*'),
        (TokenType.SLASH,  r'/'),

        # separators
        (TokenType.DOT,      r'\.'),
        (TokenType.COMMA,    r','),
        (TokenType.COLON,    r':'),
        (TokenType.SEMICOLON,r';'),
        (TokenType.LPAREN,   r'\('),
        (TokenType.RPAREN,   r'\)'),
        (TokenType.LBRACK,   r'\['),
        (TokenType.RBRACK,   r'\]'),

        ("SKIP",    r'[ \t]+'),
        ("NEWLINE", r'\n'),
        ("COMMENT", r'\(\*.*?\*\)'),
    ]

    MASTER_REGEX = re.compile(
        "|".join(f"(?P<{name}>{regex})" for name, regex in TOKEN_SPEC),
        re.DOTALL
    )

    def tokenize(self, text: str) -> Iterator[Token]:
        line = 1
        line_start = 0

        for mo in self.MASTER_REGEX.finditer(text):
            kind = mo.lastgroup
            value = mo.group()
            column = mo.start() - line_start + 1

            if kind == "NEWLINE":
                line += 1
                line_start = mo.end()
                continue

            if kind in ("SKIP", "COMMENT"):
                nl = value.count("\n")
                if nl > 0:
                    line += nl
                    last = value.rfind("\n")
                    line_start = mo.start() + last + 1
                continue

            if kind == TokenType.IDENT:
                kw = value.upper()
                if kw in KEYWORDS:
                    kind = KEYWORDS[kw]

            yield Token(kind, value, line, column)

        yield Token(TokenType.EOF, "", line, 1)
