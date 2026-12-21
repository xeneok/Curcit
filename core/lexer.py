import re
from dataclasses import dataclass
from .errors import CurcitSyntaxError

# Curcit is line-oriented: each whitespace-delimited field is a token.
# Addresses and quantities are kept intact for domain-specific validation.
@dataclass(frozen=True)
class Token:
    type: str
    value: str
    line: int
    column: int


class Lexer:
    def tokenize(self, source: str) -> list[Token]:
        tokens = []
        for number, line in enumerate(source.splitlines(), 1):
            output = re.match(r"[ \t]*(out)(?=[ \t]|$)", line)
            if output:
                tokens.append(Token("FIELD", "out", number, output.start(1) + 1))
                remainder = line[output.end():].strip()
                if remainder:
                    column = output.end() + len(line[output.end():]) - len(line[output.end():].lstrip()) + 1
                    tokens.append(Token("STRING", remainder, number, column))
                tokens.append(Token("NEWLINE", "", number, len(line) + 1))
                continue
            for match in re.finditer(r"\S+", line):
                value = match.group()
                kind = "NAME_MARKER" if value == "::" else "FIELD"
                tokens.append(Token(kind, value, number, match.start() + 1))
            tokens.append(Token("NEWLINE", "", number, len(line) + 1))
        tokens.append(Token("EOF", "", max(1, len(source.splitlines()) + 1), 1))
        return tokens
