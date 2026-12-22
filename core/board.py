import re
from .hole import Hole, HoleType, normalize_address
from .errors import BoardError, HoleError, ComponentError
from .node import UnionFind
from .component import Component
from .quantity import Quantity

MAX_HOLES = 1_000_000
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
COMPONENT_UNITS = {"cnt": None, "res": "Ohm", "dcv": "V", "dcc": "A", "dio": "V", "cap": "F", "ind": "H"}


class Board:
    def __init__(self, blocks: int, rows: int, columns: int):
        if any(type(v) is not int or v <= 0 for v in (blocks, rows, columns)):
            raise BoardError("Board dimensions must be positive integers.")
        if blocks * rows * (columns + 2) > MAX_HOLES:
            raise BoardError(f"Board exceeds the {MAX_HOLES:,} hole limit.")
        self.blocks, self.rows, self.columns = blocks, rows, columns
        self.holes: dict[str, Hole] = {}
        self.components: list[Component] = []
        self.named_components: dict[str, Component] = {}
        self._nodes = UnionFind(self.initial_node_count)
        self._generate()

    def _generate(self):
        for n in range(1, self.blocks + 1):
            base = (n - 1) * (self.rows + 2)
            for r in range(1, self.rows + 1):
                for c in range(1, self.columns + 1):
                    hole = Hole(n, r, c, HoleType.TERMINAL, base + r - 1)
                    self.holes[hole.address] = hole
                for kind, offset in ((HoleType.VCC, 0), (HoleType.GND, 1)):
                    hole = Hole(n, r, None, kind, base + self.rows + offset)
                    self.holes[hole.address] = hole

    def get_hole(self, address: str) -> Hole:
        address = normalize_address(address)
        if address not in self.holes:
            raise HoleError(f"Unknown hole: {address}")
        return self.holes[address]

    def node_id(self, address: str) -> int:
        return self._nodes.find(self.get_hole(address).node_id)

    def is_connected(self, address1: str, address2: str) -> bool:
        return self.node_id(address1) == self.node_id(address2)

    def add_component(self, kind: str, address1: str, address2: str,
                      quantity: Quantity | None = None, name: str | None = None,
                      internal_resistance: Quantity | None = None):
        if kind not in COMPONENT_UNITS:
            raise ComponentError(f"Unknown component: {kind}")
        h1, h2 = self.get_hole(address1), self.get_hole(address2)
        if name is not None:
            if not NAME.fullmatch(name):
                raise ComponentError(f"Invalid component name: {name}")
            if name in self.named_components:
                raise ComponentError(f"Duplicate component name: {name}")
        expected = COMPONENT_UNITS[kind]
        if expected is None:
            if quantity is not None:
                raise ComponentError("cnt does not accept a quantity.")
        elif quantity is None or quantity.unit != expected:
            raise ComponentError(f"{kind} requires a quantity in {expected}.")
        if kind == "ind" and quantity.value <= 0:
            raise ComponentError("Inductance must be positive.")
        if kind == "cap" and quantity.value <= 0:
            raise ComponentError("Capacitance must be positive.")
        if kind == "res" and quantity.value <= 0:
            raise ComponentError("Resistance must be positive. Use cnt for an ideal wire.")
        # Validate before changing any board state.
        if kind == "dio":
            if quantity.value < 0:
                raise ComponentError("Diode forward voltage must be nonnegative.")
            if (internal_resistance is None or internal_resistance.unit != "Ohm"
                    or internal_resistance.value <= 0):
                raise ComponentError("Diode requires positive internal resistance in Ohm.")
        elif internal_resistance is not None:
            raise ComponentError("Only dio accepts internal resistance.")
        component = Component(len(self.components) + 1, kind, h1, h2, quantity, name,
                              internal_resistance)
        if kind == "cnt":
            self._nodes.union(h1.node_id, h2.node_id)
        self.components.append(component)
        if name is not None:
            self.named_components[name] = component
        return component

    @property
    def hole_count(self):
        return len(self.holes)

    @property
    def initial_node_count(self):
        return self.blocks * (self.rows + 2)

    @property
    def node_count(self):
        return self._nodes.count
