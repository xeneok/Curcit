from dataclasses import dataclass
import re
import math
from .lexer import Token
from .errors import CurcitError, CurcitSyntaxError
from .hole import normalize_address
from .quantity import Quantity
from .board import COMPONENT_UNITS, NAME
from .output import OutputTemplate, parse_output


@dataclass(frozen=True)
class BoardDeclaration:
    blocks: int
    rows: int
    columns: int


@dataclass(frozen=True)
class Instruction:
    function: str
    address1: str
    address2: str
    quantity: Quantity | None
    name: str | None
    line: int
    internal_resistance: Quantity | None = None


@dataclass(frozen=True)
class OutputInstruction:
    template: OutputTemplate
    line: int


@dataclass(frozen=True)
class MeasurementQuery:
    function: str
    name: str | None
    addresses: tuple[str, str] | None


@dataclass(frozen=True)
class VariableInstruction:
    name: str
    value: float | int | bool | MeasurementQuery
    line: int


NUMERIC = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


@dataclass(frozen=True)
class Program:
    board: BoardDeclaration
    instructions: tuple[Instruction | OutputInstruction | VariableInstruction, ...]


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens

    def parse(self) -> Program:
        lines = []
        current = []
        for token in self.tokens:
            if token.type == "NEWLINE":
                lines.append(current)
                current = []
            elif token.type == "EOF":
                break
            else:
                current.append(token)
        if not lines or not lines[0]:
            raise CurcitSyntaxError("Line 1 must contain BOARD.", 1)
        declaration = self.parse_board(lines[0])
        instructions = tuple(self.parse_instruction(line) for line in lines[1:] if line)
        return Program(declaration, instructions)

    def parse_board(self, fields):
        values = [t.value for t in fields]
        if len(values) != 2 or values[0] != "BOARD":
            raise CurcitSyntaxError("Expected BOARD nXr;c on line 1.", 1)
        match = re.fullmatch(r"([0-9]+)[Xx]([0-9]+);([0-9]+)", values[1])
        if not match:
            raise CurcitSyntaxError("Invalid board dimensions. Use nXr;c.", 1)
        try:
            dimensions = tuple(map(int, match.groups()))
        except ValueError:
            raise CurcitSyntaxError("Board dimensions are out of range.", 1) from None
        if min(dimensions) <= 0:
            raise CurcitSyntaxError("Board dimensions must be positive.", 1)
        return BoardDeclaration(*dimensions)

    def parse_instruction(self, fields):
        line = fields[0].line
        values = [t.value for t in fields]
        function = values[0]
        if function in ("flt", "aln", "bln"):
            return self.parse_variable(function, values[1:], line)
        if not re.fullmatch(r"[a-z]{3}", function):
            raise CurcitSyntaxError("Function must be exactly three lowercase letters.", line)
        if function == "out":
            if len(fields) != 2 or fields[1].type != "STRING":
                raise CurcitSyntaxError("out requires exactly one string argument.", line)
            try:
                return OutputInstruction(parse_output(values[1]), line)
            except CurcitError as error:
                error.line = line
                raise
        if function not in COMPONENT_UNITS:
            raise CurcitSyntaxError(f"Unknown function: {function}", line)
        arguments = values[1:]
        name = None
        if "::" in arguments:
            marker = arguments.index("::")
            if len(arguments) != marker + 2 or not NAME.fullmatch(arguments[-1]):
                raise CurcitSyntaxError("Expected :: name at the end of the instruction.", line)
            name = arguments[-1]
            arguments = arguments[:marker]
        unit = COMPONENT_UNITS[function]
        expected = 4 if function == "dio" else (2 if unit is None else 3)
        if len(arguments) != expected:
            raise CurcitSyntaxError(f"{function} expects {expected} argument(s) before ::.", line)
        try:
            a1, a2 = map(normalize_address, arguments[:2])
            quantity = Quantity.parse(arguments[2], unit) if unit else None
            resistance = Quantity.parse(arguments[3], "Ohm") if function == "dio" else None
        except CurcitError as error:
            error.line = line
            raise
        return Instruction(function, a1, a2, quantity, name, line, resistance)

    def parse_variable(self, kind, arguments, line):
        if len(arguments) < 3 or not NAME.fullmatch(arguments[0]) or arguments[1] != "=":
            raise CurcitSyntaxError(f"Expected {kind} name = value.", line)
        name, _, *rhs = arguments
        if kind == "aln":
            if len(rhs) != 1 or not re.fullmatch(r"[+-]?[0-9]+", rhs[0]):
                raise CurcitSyntaxError("Expected a decimal integer.", line)
            try:
                value = int(rhs[0])
            except ValueError:
                raise CurcitSyntaxError("Integer literal too long.", line) from None
            return VariableInstruction(name, value, line)
        if kind == "bln":
            if len(rhs) != 1 or rhs[0] not in ("true", "false", "True", "False"):
                raise CurcitSyntaxError("Expected true or false.", line)
            return VariableInstruction(name, rhs[0].lower() == "true", line)
        if len(rhs) == 1 and NUMERIC.fullmatch(rhs[0]):
            value = float(rhs[0])
            if not math.isfinite(value) or (value == 0 and any(
                    c in "123456789" for c in re.split("[eE]", rhs[0])[0])):
                raise CurcitSyntaxError("Float value out of range.", line)
            return VariableInstruction(name, value, line)
        if rhs[0] in ("vol", "cur"):
            function = rhs[0]
            if len(rhs) == 2 and NAME.fullmatch(rhs[1]):
                return VariableInstruction(name, MeasurementQuery(function, rhs[1], None), line)
            if len(rhs) == 3:
                try:
                    addresses = tuple(map(normalize_address, rhs[1:]))
                except CurcitError as error:
                    error.line = line
                    raise
                return VariableInstruction(name, MeasurementQuery(function, None, addresses), line)
            raise CurcitSyntaxError(f"Expected {function} name or {function} address1 address2.", line)
        raise CurcitSyntaxError("Expected a number, vol query or cur query after =.", line)
