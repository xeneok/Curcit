from dataclasses import dataclass
from enum import Enum


class HoleType(Enum):
    TERMINAL = "H"
    VCC = "VCC"
    GND = "GND"


@dataclass
class Hole:
    block: int
    row: int
    column: int | None
    hole_type: HoleType
    node_id: int

    @property
    def address(self) -> str:
        if self.hole_type == HoleType.TERMINAL:
            return f"H{self.block}X{self.row};{self.column}"

        return f"{self.hole_type.value}{self.block}X{self.row}"