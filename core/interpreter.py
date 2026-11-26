from .lexer import Lexer
from .parser import Parser
from .board import Board


class Interpreter:
    def __init__(self):
        self.board = None

    def execute(self, source: str) -> Board:
        lexer = Lexer()
        tokens = lexer.tokenize(source)

        parser = Parser(tokens)
        declaration = parser.parse()

        self.board = Board(
            blocks=declaration.blocks,
            rows=declaration.rows,
            columns=declaration.columns
        )

        return self.board