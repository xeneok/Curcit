import sys
from pathlib import Path

from core.interpreter import Interpreter
from core.errors import CurcitError


VERSION = "0.0.1"


def main():
    if len(sys.argv) != 2:
        print(f"Curcit v{VERSION}")
        print("Usage: python3 curcit.py <file.cct>")
        return 1

    path = Path(sys.argv[1])

    if path.suffix != ".cct":
        print("Error: Expected a .cct file.")
        return 1

    try:
        source = path.read_text(encoding="utf-8")

        interpreter = Interpreter()
        board = interpreter.execute(source)

        print(f"Curcit v{VERSION}")
        print()
        print("[BOARD GENERATED]")
        print()
        print(f"Blocks         : {board.blocks}")
        print(f"Rows per block : {board.rows}")
        print(f"Cols per block : {board.columns}")
        print(f"Total holes    : {board.hole_count}")
        print(f"Initial nodes  : {board.node_count}")

        return 0

    except (CurcitError, OSError, UnicodeError) as error:
        print(error)
        return 1


if __name__ == "__main__":
    sys.exit(main())