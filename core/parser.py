from dataclasses import dataclass
from .lexer import Token
from .errors import CurcitSyntaxError


@dataclass
class BoardDeclaration:
    blocks: int
    rows: int
    columns: int


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.position = 0

    def current(self) -> Token:
        return self.tokens[self.position]

    def expect(self, token_type: str) -> Token:
        token = self.current()

        if token.type != token_type:
            raise CurcitSyntaxError(
                f"Expected {token_type}, got {token.type}.",
                token.line or 1
            )

        self.position += 1
        return token

    def parse(self) -> BoardDeclaration:
        declaration = self.parse_board()
        self.expect("EOF")
        return declaration

    def parse_board(self) -> BoardDeclaration:
        self.expect("BOARD")

        blocks = int(self.expect("INTEGER").value)

        self.expect("X")

        rows = int(self.expect("INTEGER").value)

        self.expect("SEMICOLON")

        columns = int(self.expect("INTEGER").value)

        self.expect("NEWLINE")

        if min(blocks, rows, columns) <= 0:
            raise CurcitSyntaxError(
                "Board dimensions must be positive.",
                1
            )

        return BoardDeclaration(
            blocks=blocks,
            rows=rows,
            columns=columns
        )