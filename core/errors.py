class CurcitError(Exception):
    def __init__(self, message, line=None):
        self.message = message
        self.line = line
        super().__init__(message)

    def __str__(self):
        name = type(self).__name__

        if self.line is not None:
            return f"{name} (Line {self.line}): {self.message}"

        return f"{name}: {self.message}"


class CurcitSyntaxError(CurcitError):
    pass


class BoardError(CurcitError):
    pass


class HoleError(CurcitError):
    pass