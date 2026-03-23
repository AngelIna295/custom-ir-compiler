class TokenType:
    # Special
    EOF = "EOF"

    # Identifiers & literals
    IDENT = "IDENT"
    NUMBER = "NUMBER"
    STRING = "STRING"      # "hello"

    # Keywords
    MODULE = "MODULE"
    CONST = "CONST"
    VAR = "VAR"
    PROCEDURE = "PROCEDURE"
    BEGIN = "BEGIN"
    END = "END"
    IF = "IF"
    THEN = "THEN"
    ELSIF = "ELSIF"
    ELSE = "ELSE"
    WHILE = "WHILE"
    DO = "DO"
    FOR = "FOR"
    TO = "TO"
    BY = "BY"
    RETURN = "RETURN"
    CASE = "CASE"
    OF = "OF"

    INTEGER = "INTEGER"
    REAL = "REAL"
    STRING_T = "STRING_T" 
    ARRAY = "ARRAY"

    DIV = "DIV"
    MOD = "MOD"
    AND = "AND"
    OR = "OR"

    # Operators
    PLUS = "PLUS"
    MINUS = "MINUS"
    STAR = "STAR"
    SLASH = "SLASH"
    EQ = "EQ"
    NE = "NE"
    LT = "LT"
    LE = "LE"
    GT = "GT"
    GE = "GE"
    ASSIGN = "ASSIGN"

    COLON = "COLON"
    COMMA = "COMMA"
    SEMICOLON = "SEMICOLON"
    DOTDOT = "DOTDOT"
    DOT = "DOT"

    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    LBRACK = "LBRACK"
    RBRACK = "RBRACK"

KEYWORDS = {
    "MODULE": TokenType.MODULE,
    "CONST": TokenType.CONST,
    "VAR": TokenType.VAR,
    "PROCEDURE": TokenType.PROCEDURE,
    "BEGIN": TokenType.BEGIN,
    "END": TokenType.END,
    "IF": TokenType.IF,
    "THEN": TokenType.THEN,
    "ELSIF": TokenType.ELSIF,
    "ELSE": TokenType.ELSE,
    "WHILE": TokenType.WHILE,
    "DO": TokenType.DO,
    "FOR": TokenType.FOR,
    "TO": TokenType.TO,
    "BY": TokenType.BY,
    "RETURN": TokenType.RETURN,
    "CASE": TokenType.CASE,
    "OF": TokenType.OF,
    "INTEGER": TokenType.INTEGER,
    "REAL": TokenType.REAL,
    "STRING": TokenType.STRING_T, 
    "ARRAY": TokenType.ARRAY,
    "DIV": TokenType.DIV,
    "MOD": TokenType.MOD,
    "AND": TokenType.AND,
    "OR": TokenType.OR,
}
