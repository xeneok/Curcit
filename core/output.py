"""Parse and render Curcit output strings without executing Python code."""
import ast
import re
from dataclasses import dataclass
from .errors import CurcitSyntaxError, OutputError, VariableError

# One quoted literal only. No implicit concatenation, multiline strings or
# other Python prefixes. A backslash can escape a quote inside the literal.
STRING = re.compile(r"""f?(?:"(?:[^"\\\r\n]|\\.)*"|'(?:[^'\\\r\n]|\\.)*')""")


@dataclass(frozen=True)
class Field:
    name: str
    conversion: int
    spec: str


@dataclass(frozen=True)
class OutputTemplate:
    parts: tuple[str | Field, ...]

    def render(self, variables: dict[str, float | int | bool]) -> str:
        result = []
        for part in self.parts:
            if isinstance(part, str):
                result.append(part)
                continue
            if part.name not in variables:
                raise VariableError(f"Undefined variable: {part.name}")
            value = variables[part.name]
            if part.conversion == ord("s"):
                value = str(value)
            elif part.conversion == ord("r"):
                value = repr(value)
            elif part.conversion == ord("a"):
                value = ascii(value)
            try:
                result.append(format(value, part.spec))
            except (ValueError, TypeError, OverflowError) as error:
                raise OutputError(f"Invalid format for {part.name}: {error}") from None
        return "".join(result)


def parse_output(source: str) -> OutputTemplate:
    if not STRING.fullmatch(source):
        raise CurcitSyntaxError('out requires exactly one quoted string, e.g. out "Hello".')
    try:
        # Parsing to an AST is not evaluation. Only string constants and
        # interpolation of Curcit variable names are permitted below.
        node = ast.parse(source, mode="eval").body
    except (SyntaxError, ValueError):
        raise CurcitSyntaxError("Invalid output string or f-string.") from None
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return OutputTemplate((node.value,))
    if not isinstance(node, ast.JoinedStr):
        raise CurcitSyntaxError("Invalid output string.")
    parts = []
    for item in node.values:
        if isinstance(item, ast.Constant) and isinstance(item.value, str):
            parts.append(item.value)
            continue
        if not isinstance(item, ast.FormattedValue) or not isinstance(item.value, ast.Name):
            raise CurcitSyntaxError("f-string fields must contain a variable name.")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", item.value.id):
            raise CurcitSyntaxError("Invalid f-string variable name.")
        spec = ""
        if item.format_spec is not None:
            if not all(isinstance(part, ast.Constant) and isinstance(part.value, str)
                       for part in item.format_spec.values):
                raise CurcitSyntaxError("Nested f-string format fields are not supported.")
            spec = "".join(part.value for part in item.format_spec.values)
        # Avoid accidental huge allocations from width or precision.
        if len(spec) > 80 or any(int(n) > 1000 for n in re.findall(r"[0-9]+", spec)):
            raise CurcitSyntaxError("Format width or precision exceeds 1000.")
        parts.append(Field(item.value.id, item.conversion, spec))
    return OutputTemplate(tuple(parts))
