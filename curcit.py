import sys
from pathlib import Path
from core.interpreter import Interpreter
from core.errors import CurcitError

VERSION = "0.0.4"


def main():
    verbose = len(sys.argv) == 3 and sys.argv[1] == "--verbose"
    if len(sys.argv) != 2 and not verbose:
        print(f"Curcit v{VERSION}")
        print("Usage: python3 curcit.py [--verbose] <file.cct>")
        return 1
    path = Path(sys.argv[-1])
    if path.suffix != ".cct":
        print("Error: Expected a .cct file.", file=sys.stderr)
        return 1
    try:
        interpreter = Interpreter()
        board = interpreter.execute(path.read_text(encoding="utf-8"))
    except (CurcitError, OSError, UnicodeError) as error:
        print(error, file=sys.stderr)
        return 1

    if interpreter.has_output and not verbose:
        return 0

    print(f"Curcit v{VERSION}\n\n[BOARD GENERATED]\n")
    print(f"Blocks         : {board.blocks}")
    print(f"Rows per block : {board.rows}")
    print(f"Cols per block : {board.columns}")
    print(f"Total holes    : {board.hole_count}")
    print(f"Initial nodes  : {board.initial_node_count}")
    print(f"Current nodes  : {board.node_count}")
    print(f"Components     : {len(board.components)}")
    print("\n[COMPONENTS]")
    for part in board.components:
        h1, h2 = part.terminal1.address, part.terminal2.address
        n1, n2 = board.node_id(h1), board.node_id(h2)
        quantity = f" {part.quantity.value:g}[{part.quantity.unit}]" if part.quantity else ""
        if part.internal_resistance is not None:
            quantity += f" {part.internal_resistance.value:g}[Ohm]"
        print(f"{part.kind} {h1} {h2}{quantity} :: {part.label} (nodes {n1}, {n2})")
    print("\nCircuit constructed. DC measurements are evaluated when vol or cur is called.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
