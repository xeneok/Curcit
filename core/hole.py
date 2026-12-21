from dataclasses import dataclass
from enum import Enum
import re
from .errors import HoleError


class HoleType(Enum):
    TERMINAL = "H"
    VCC = "VCC"
    GND = "GND"


ADDRESS = re.compile(r"(H|VCC|GND)([0-9]+)[Xx]([0-9]+)(?:;([0-9]+))?")


def normalize_address(address: str) -> str:
    match = ADDRESS.fullmatch(address)
    if not match:
        raise HoleError(f"Invalid hole address: {address}")
    kind, block, row, col = match.groups()
    if (kind == "H") != (col is not None):
        raise HoleError(f"Invalid hole address: {address}")
    try:
        block, row = int(block), int(row)
        col = int(col) if col is not None else None
    except ValueError:
        raise HoleError(f"Invalid hole address: {address}") from None
    if min(block, row, col if col is not None else 1) <= 0:
        raise HoleError(f"Hole indices must be positive: {address}")
    return f"{kind}{block}X{row}" + (f";{col}" if col is not None else "")


@dataclass(frozen=True)
class Hole:
    block: int
    row: int
    column: int | None
    hole_type: HoleType
    node_id: int  # Immutable initial node ID; Board resolves merged nodes.

    @property
    def address(self) -> str:
        if self.hole_type == HoleType.TERMINAL:
            return f"H{self.block}X{self.row};{self.column}"
        return f"{self.hole_type.value}{self.block}X{self.row}"
