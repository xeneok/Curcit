from .lexer import Lexer
from .parser import Parser, OutputInstruction, VariableInstruction, MeasurementQuery
from .board import Board
from .errors import CurcitError, VariableError
from .solver import DCSolver


class Interpreter:
    def __init__(self, output=print):
        self.board = None
        self.variables: dict[str, float | int | bool] = {}
        self.output = output
        self.has_output = False

    def execute(self, source: str) -> Board:
        program = Parser(Lexer().tokenize(source)).parse()
        declaration = program.board
        try:
            board = Board(declaration.blocks, declaration.rows, declaration.columns)
        except CurcitError as error:
            error.line = 1
            raise
        variables = {}
        solver = None
        for instruction in program.instructions:
            try:
                if isinstance(instruction, OutputInstruction):
                    self.output(instruction.template.render(variables))
                elif isinstance(instruction, VariableInstruction):
                    if instruction.name in variables:
                        raise VariableError(f"Duplicate variable: {instruction.name}")
                    value = instruction.value
                    if isinstance(value, MeasurementQuery):
                        if solver is None:
                            solver = DCSolver(board)
                        measure = solver.voltage if value.function == "vol" else solver.current
                        value = measure(value.name, value.addresses)
                    variables[instruction.name] = value
                else:
                    board.add_component(instruction.function, instruction.address1,
                                        instruction.address2, instruction.quantity,
                                        instruction.name, instruction.internal_resistance)
                    solver = None  # Circuit changed; discard cached solution.
            except CurcitError as error:
                error.line = instruction.line
                raise
        self.board = board
        self.variables = variables
        self.has_output = any(isinstance(item, OutputInstruction) for item in program.instructions)
        return board
