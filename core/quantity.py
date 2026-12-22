from dataclasses import dataclass
import math
import re
from .errors import QuantityError

PREFIXES = {
    "T": 1e12, "G": 1e9, "M": 1e6, "k": 1e3, "": 1.0,
    "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15,
}
UNITS = ("Ohm", "V", "A", "F", "H")
PATTERN = re.compile(r"([+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?)(?:\[([A-Za-z]+)\])?")


@dataclass(frozen=True)
class Quantity:
    value: float  # Always stored in unprefixed units.
    unit: str
    original: str

    @classmethod
    def parse(cls, text: str, expected_unit: str | None = None):
        match = PATTERN.fullmatch(text)
        if not match:
            raise QuantityError(f"Invalid quantity: {text}. Use value[unit].")
        magnitude, symbol = match.groups()
        if symbol is None:
            if expected_unit is None:
                raise QuantityError(f"Missing unit for {text}.")
            symbol = expected_unit
        for unit in UNITS:
            if symbol.endswith(unit):
                prefix = symbol[:-len(unit)]
                if prefix in PREFIXES:
                    if expected_unit is not None and unit != expected_unit:
                        raise QuantityError(f"Expected unit {expected_unit}, got {symbol}.")
                    raw = float(magnitude)
                    value = raw * PREFIXES[prefix]
                    if not math.isfinite(value):
                        raise QuantityError(f"Quantity is out of range: {text}")
                    if value == 0 and any(c in "123456789" for c in re.split("[eE]", magnitude)[0]):
                        raise QuantityError(f"Quantity is out of range: {text}")
                    return cls(value, unit, text)
        raise QuantityError(f"Unknown unit: {symbol}")
