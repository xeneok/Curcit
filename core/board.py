from .hole import Hole, HoleType
from .errors import BoardError, HoleError


class Board:
    def __init__(self, blocks: int, rows: int, columns: int):

        if min(blocks, rows, columns) <= 0:
            raise BoardError(
                "Board dimensions must be positive integers."
            )

        self.blocks = blocks
        self.rows = rows
        self.columns = columns

        self.holes: dict[str, Hole] = {}

        self._generate()

    def _generate(self):
        for n in range(1, self.blocks + 1):

            base = (n - 1) * (self.rows + 2)

            for r in range(1, self.rows + 1):

                # 일반 단자
                for c in range(1, self.columns + 1):

                    hole = Hole(
                        block=n,
                        row=r,
                        column=c,
                        hole_type=HoleType.TERMINAL,
                        node_id=base + r - 1
                    )

                    self.holes[hole.address] = hole

                # VCC 레일
                vcc = Hole(
                    block=n,
                    row=r,
                    column=None,
                    hole_type=HoleType.VCC,
                    node_id=base + self.rows
                )

                # GND 레일
                gnd = Hole(
                    block=n,
                    row=r,
                    column=None,
                    hole_type=HoleType.GND,
                    node_id=base + self.rows + 1
                )

                self.holes[vcc.address] = vcc
                self.holes[gnd.address] = gnd

    def get_hole(self, address: str) -> Hole:
        if address not in self.holes:
            raise HoleError(f"Unknown hole: {address}")

        return self.holes[address]

    def is_connected(self, address1: str, address2: str) -> bool:
        h1 = self.get_hole(address1)
        h2 = self.get_hole(address2)

        return h1.node_id == h2.node_id

    @property
    def hole_count(self):
        return len(self.holes)

    @property
    def node_count(self):
        return self.blocks * (self.rows + 2)