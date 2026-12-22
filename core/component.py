from dataclasses import dataclass
from .hole import Hole
from .quantity import Quantity

# A component owns two physical terminals, not a copy of their current nodes.
@dataclass(frozen=True)
class Component:
    id: int
    kind: str
    terminal1: Hole
    terminal2: Hole
    quantity: Quantity | None = None
    name: str | None = None
    internal_resistance: Quantity | None = None

    @property
    def label(self):
        return self.name if self.name is not None else f"#{self.id}"
