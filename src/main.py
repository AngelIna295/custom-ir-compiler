from pathlib import Path
import sys

from lexer import Lexer
from parser import SimpleParser, ParserError
from semantic import SemanticAnalyzer, SemanticError
from codegen import CodeGenerator
from ir_vm import IRVM, IRRuntimeError


def print_ast(node, indent=0):
    prefix = "  " * indent
    if node is None:
        return

    print(prefix + node.__class__.__name__)

    if hasattr(node, "__dict__"):
        for k, v in node.__dict__.items():
            print(prefix + "  " + f"{k}:")
            if isinstance(v, list):
                for item in v:
                    print_ast(item, indent + 2)
            else:
                print_ast(v, indent + 2)


def main():
    args = sys.argv[1:]

    show_tokens = "--tokens" in args
    show_ast = "--ast" in args
    show_ir = "--ir" in args
    run_ir = "--run" in args

    args = [a for a in args if a not in ("--tokens", "--ast", "--ir", "--run")]

    if len(args) == 1:
        source_path = Path(args[0])
    else:
        print("USAGE: python main.py <source_file> [--tokens] [--ast] [--ir] [--run]")
        print("Example: python main.py examples/Ex3ControlDemo.obr --ir --run\n")
        source_path = Path("examples/Ex3ControlDemo.obr")

    if not source_path.exists():
        print(f"ERROR: file not found: {source_path}")
        return

    text = source_path.read_text(encoding="utf-8")

    # Lexing
    lexer = Lexer()
    tokens = list(lexer.tokenize(text))

    if show_tokens:
        print("=== TOKENS ===")
        for t in tokens:
            print(f"{t.type}({t.value}) at {t.line}:{t.column}")

    # Parsing
    try:
        parser = SimpleParser(tokens)
        ast = parser.parse()
    except ParserError as e:
        print(f"PARSER ERROR: {e}")
        return

    if show_ast:
        print("\n=== AST ===")
        print_ast(ast)

    # Semantic
    analyzer = SemanticAnalyzer()
    try:
        analyzer.analyze(ast)
    except SemanticError as e:
        print(f"SEMANTIC ERROR: {e}")
        return

    # Codegen
    generator = CodeGenerator()
    code = generator.generate(ast)

    out_path = Path("output.ir")
    out_path.write_text(code, encoding="utf-8")

    if show_ir:
        print("\n=== GENERATED IR ===")
        print(code)

    print("OK: compiled to output.ir")

    if run_ir:
        try:
            vm = IRVM()
            vm.load(code)
            vm.run()
        except IRRuntimeError as e:
            print(f"RUNTIME ERROR: {e}")
            return


if __name__ == "__main__":
    main()
