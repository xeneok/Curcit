"""Piecewise-linear DC circuit solver (modified nodal analysis).

Wires are already collapsed by Board. Each connected circuit gets an
arbitrary reference node; only reference-independent measurements are
exposed. Rational elimination distinguishes contradictory equations from
consistent equations with non-unique solutions.
"""
from dataclasses import dataclass
from fractions import Fraction
import math

from .board import Board
from .component import Component
from .errors import SimulationError, ComponentError

MAX_UNKNOWNS = 256
ZERO = Fraction(0)
ONE = Fraction(1)


def _add(mapping, key, value):
    if value:
        result = mapping.get(key, ZERO) + value
        if result:
            mapping[key] = result
        else:
            mapping.pop(key, None)


def _number(component: Component) -> Fraction:
    # Interpret the stored SI float's decimal representation exactly.
    return Fraction(str(component.quantity.value))


def _to_float(value: Fraction) -> float:
    try:
        result = float(value)
    except OverflowError:
        raise SimulationError("Measurement exceeds float range.") from None
    if not math.isfinite(result) or (value and result == 0):
        raise SimulationError("Measurement exceeds float range.")
    return result


class LinearSolution:
    """Sparse exact reduced row-echelon form of an augmented MNA matrix."""
    def __init__(self, rows: list[dict[int, Fraction]], size: int):
        self.size = size
        self.pivots = {}
        rank = 0
        for col in range(size):
            pivot = next((i for i in range(rank, size) if rows[i].get(col)), None)
            if pivot is None:
                continue
            rows[rank], rows[pivot] = rows[pivot], rows[rank]
            divisor = rows[rank][col]
            normalized = {j: value / divisor for j, value in rows[rank].items()}
            rows[rank] = normalized
            for i, row in enumerate(rows):
                if i == rank:
                    continue
                factor = row.get(col, ZERO)
                if factor:
                    for j, value in normalized.items():
                        _add(row, j, -factor * value)
            self.pivots[col] = rank
            rank += 1
            if rank == size:
                break
        for row in rows:
            if all(j == size for j in row) and row.get(size):
                raise SimulationError(
                    "Inconsistent DC circuit: incompatible ideal voltage sources "
                    "or unbalanced current with no return path."
                )
        self.rows = rows

    def evaluate(self, coefficients: dict[int, Fraction], *, trial=False) -> Fraction:
        # Reduce a linear functional by pivot equations. A residual free
        # variable means this particular measurement is not unique.
        remaining = dict(coefficients)
        result = ZERO
        for col, row_index in self.pivots.items():
            factor = remaining.pop(col, ZERO)
            if not factor:
                continue
            for j, value in self.rows[row_index].items():
                if j == self.size:
                    result += factor * value
                elif j != col:
                    _add(remaining, j, -factor * value)
        # A trial operating point sets free variables to zero. Never use
        # that arbitrary reference for a reported measurement.
        if remaining and not trial:
            raise SimulationError("Measurement is indeterminate in this ideal DC circuit.")
        return result


@dataclass(frozen=True)
class Branch:
    part: Component
    first: int
    second: int


class Island:
    def __init__(self, nodes: set[int], branches: list[Branch]):
        self.reference = min(nodes)
        self.node_index = {node: i for i, node in enumerate(sorted(nodes - {self.reference}))}
        voltage_branches = [b for b in branches if b.part.kind in ("dcv", "ind")]
        start = len(self.node_index)
        self.source_index = {b.part.id: start + i for i, b in enumerate(voltage_branches)}
        size = start + len(voltage_branches)
        if size > MAX_UNKNOWNS:
            raise SimulationError(f"DC island exceeds {MAX_UNKNOWNS} MNA unknowns.")
        diodes = [b for b in branches if b.part.kind == "dio"]
        # Start conducting so a current source can establish a return path.
        self.conducting = {b.part.id for b in diodes}
        seen = set()
        for _ in range(2 * len(diodes) + 2):
            state = frozenset(self.conducting)
            if state in seen:
                break
            seen.add(state)
            self.solution = self._solve(branches, size)
            excess = {b.part.id: self.voltage(b.first, b.second, trial=True) - _number(b.part)
                      for b in diodes}
            active = {key for key, value in excess.items() if value > 0}
            # Keep zero-current ties during iteration to avoid moving a
            # floating node back and forth across the threshold.
            ties = {key for key in self.conducting if excess[key] == 0}
            if active | ties == self.conducting:
                if ties:
                    self.conducting = active
                    self.solution = self._solve(branches, size)
                return
            # Switch one branch at a time. Opening all reverse-biased
            # trial branches can disconnect a current source prematurely.
            opening = self.conducting - active - ties
            if opening:
                worst = min(opening, key=lambda key: (excess[key], key))
                self.conducting.remove(worst)
            else:
                self.conducting.add(max(active - self.conducting, key=excess.get))
        raise SimulationError("Diode operating point did not converge.")

    def _solve(self, branches, size):
        rows = [{} for _ in range(size)]

        def stamp(i, j, value):
            if i is not None and j is not None:
                _add(rows[i], j, value)

        for branch in branches:
            p = branch.part
            a, b = self.node_index.get(branch.first), self.node_index.get(branch.second)
            value = _number(p)
            if p.kind in ("res", "dio"):
                if p.kind == "dio":
                    if p.id not in self.conducting:
                        continue
                    # I = g * (Va - Vb - Vf)
                    g = ONE / Fraction(str(p.internal_resistance.value))
                    stamp(a, size, g * value)
                    stamp(b, size, -g * value)
                else:
                    g = ONE / value
                stamp(a, a, g)
                stamp(b, b, g)
                stamp(a, b, -g)
                stamp(b, a, -g)
            elif p.kind == "dcc":
                # Positive specified current enters terminal 1 from terminal 2.
                stamp(a, size, value)
                stamp(b, size, -value)
            elif p.kind in ("dcv", "ind"):
                k = self.source_index[p.id]
                stamp(a, k, ONE)
                stamp(b, k, -ONE)
                stamp(k, a, ONE)
                stamp(k, b, -ONE)
                # An ideal inductor imposes zero voltage at DC steady state.
                if p.kind == "dcv":
                    stamp(k, size, value)
        return LinearSolution(rows, size)

    def voltage(self, a: int, b: int, *, trial=False) -> Fraction:
        coefficients = {}
        for node, sign in ((a, ONE), (b, -ONE)):
            if node != self.reference:
                _add(coefficients, self.node_index[node], sign)
        return self.solution.evaluate(coefficients, trial=trial)

    def current(self, branch: Branch) -> Fraction:
        p = branch.part
        if p.kind == "cap":
            return ZERO
        if p.kind == "res":
            return self.voltage(branch.first, branch.second) / _number(p)
        if p.kind == "dio":
            if p.id not in self.conducting:
                return ZERO
            drop = self.voltage(branch.first, branch.second) - _number(p)
            return drop / Fraction(str(p.internal_resistance.value))
        if p.kind == "dcc":
            return -_number(p)
        return self.solution.evaluate({self.source_index[p.id]: ONE})


class DCSolver:
    """A snapshot of the current board, solved lazily per queried island."""
    def __init__(self, board: Board):
        self.board = board
        self.adjacency: dict[int, list[Branch]] = {}
        self.branches: dict[int, Branch] = {}
        self.islands: dict[int, Island] = {}
        self.wires: dict[int, list[Component]] = {}
        for part in board.components:
            if part.kind == "cnt":
                self.wires.setdefault(part.terminal1.node_id, []).append(part)
                if part.terminal2.node_id != part.terminal1.node_id:
                    self.wires.setdefault(part.terminal2.node_id, []).append(part)
                continue
            branch = Branch(part, board.node_id(part.terminal1.address),
                            board.node_id(part.terminal2.address))
            self.branches[part.id] = branch
            self.adjacency.setdefault(branch.first, []).append(branch)
            if branch.second != branch.first:
                self.adjacency.setdefault(branch.second, []).append(branch)

    def _island(self, node: int) -> Island:
        if node not in self.islands:
            nodes = {node}
            branches = {}
            pending = [node]
            while pending:
                for branch in self.adjacency.get(pending.pop(), ()):
                    # Capacitors are open circuits at DC steady state.
                    # Keep them in adjacency for direct current queries only.
                    if branch.part.kind == "cap":
                        continue
                    branches[branch.part.id] = branch
                    for other in (branch.first, branch.second):
                        if other not in nodes:
                            nodes.add(other)
                            pending.append(other)
                    if len(nodes) > MAX_UNKNOWNS + 1:
                        raise SimulationError(f"DC island exceeds {MAX_UNKNOWNS} MNA unknowns.")
            island = Island(nodes, list(branches.values()))
            self.islands.update((n, island) for n in nodes)
        return self.islands[node]

    def _named(self, name: str) -> Component:
        if name not in self.board.named_components:
            raise ComponentError(f"Unknown component: {name}")
        return self.board.named_components[name]

    def _voltage(self, a: int, b: int) -> Fraction:
        island = self._island(a)
        if b not in self.islands or self.islands[b] is not island:
            raise SimulationError("Voltage between electrically disconnected nodes is undefined.")
        return island.voltage(a, b)

    def voltage(self, name: str | None, addresses: tuple[str, str] | None) -> float:
        if name is not None:
            part = self._named(name)
            a = self.board.node_id(part.terminal1.address)
            b = self.board.node_id(part.terminal2.address)
            return _to_float(abs(self._voltage(a, b)))
        a, b = (self.board.node_id(address) for address in addresses)
        return _to_float(self._voltage(a, b))

    def _wire_current(self, part: Component) -> Fraction:
        first, second = part.terminal1.node_id, part.terminal2.node_id
        reached = {first}
        pending = [first]
        while pending:
            for wire in self.wires.get(pending.pop(), ()):
                if wire.id == part.id:
                    continue
                for node in (wire.terminal1.node_id, wire.terminal2.node_id):
                    if node not in reached:
                        reached.add(node)
                        pending.append(node)
        if second in reached:
            raise SimulationError("Individual ideal jumper current is indeterminate (wire loop).")
        # KCL on the set of original strip/rail nodes on the first side of
        # the cut. Its only remaining wire boundary is the measured jumper.
        island = self._island(self.board.node_id(part.terminal1.address))
        total = ZERO
        for branch in self.branches.values():
            p = branch.part
            a = p.terminal1.node_id in reached
            b = p.terminal2.node_id in reached
            if a != b:
                total += island.current(branch) * (-1 if a else 1)
        return total

    def current(self, name: str | None, addresses: tuple[str, str] | None) -> float:
        if name is not None:
            part = self._named(name)
            if part.kind == "cnt":
                return _to_float(abs(self._wire_current(part)))
            branch = self.branches[part.id]
            return _to_float(abs(self._island(branch.first).current(branch)))
        a, b = (self.board.node_id(address) for address in addresses)
        if a == b:
            raise SimulationError("Current between holes on the same ideal node is undefined.")
        direct = [branch for branch in self.adjacency.get(a, ())
                  if (branch.first, branch.second) in ((a, b), (b, a))]
        if not direct:
            raise SimulationError("No direct component branch between these nodes.")
        island = self._island(a)
        total = ZERO
        for branch in direct:
            signed = island.current(branch)
            total += signed if branch.first == a else -signed
        return _to_float(total)
