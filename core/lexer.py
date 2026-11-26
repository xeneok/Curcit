import re
from dataclasses import dataclass
from .errors import CurcitSyntaxError


@dataclass
class Token:
    type: str
    value: str
    line: int
    column: int


class Lexer:
    TOKEN_PATTERN = re.compile(
        r"(?P<BOARD>BOARD\b)"
        r"|(?P<INTEGER>[0-9]+)"
        r"|(?P<X>X)"
        r"|(?P<SEMICOLON>;)"
        r"|(?P<WHITESPACE>[ \t]+)"
        r"|(?P<INVALID>.)"
    )

    def tokenize(self, source: str) -> list[Token]:
        tokens = []

        for line_number, line in enumerate(source.splitlines(), 1):
            for match in self.TOKEN_PATTERN.finditer(line):
                token_type = match.lastgroup
                value = match.group()

                if token_type == "WHITESPACE":
                    continue

                if token_type == "INVALID":
                    raise CurcitSyntaxError(
                        f"Unexpected character: {value}",
                        line_number
                    )

                tokens.append(Token(
                    type=token_type,
                    value=value,
                    line=line_number,
                    column=match.start() + 1
                ))

            tokens.append(Token(
                "NEWLINE", "", line_number, len(line) + 1
            ))

        tokens.append(Token("EOF", "", 0, 0))

        return tokens