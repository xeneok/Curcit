class CurcitError(Exception):
    def __init__(self, message, line=None):
        self.message = message
        self.line = line
        super().__init__(message)

    def __str__(self):
        location = f" (Line {self.line})" if self.line is not None else ""
        return f"{type(self).__name__}{location}: {self.message}"


class CurcitSyntaxError(CurcitError):
    pass


class BoardError(CurcitError):
    pass


class HoleError(CurcitError):
    pass


class QuantityError(CurcitError):
    pass


class ComponentError(CurcitError):
    pass


class VariableError(CurcitError):
    pass


class OutputError(CurcitError):
    pass


class SimulationError(CurcitError):
    pass
