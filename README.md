# Curcit v0.0.4

Curcit is a line-oriented programming language for ideal DC electrical
circuit simulation on a virtual breadboard.

## Run

Python 3.10+ is required. No external packages are required.

```bash
python3 curcit.py examples/simulation.cct
python3 -m unittest discover -v
```

## Example

```text
BOARD 1X10;10

dcv VCC1X1 GND1X1 12[V] :: battery
res VCC1X2 H1X1;1 1[kOhm] :: R1
res H1X1;2 GND1X2 2[kOhm] :: R2

flt v1 = vol R1
flt v2 = vol H1X1;1 VCC1X2
flt current = cur R1

out f"R1: {v1} V"
out f"Reverse: {v2} V"
out f"Current: {current} A"
```

Output:

```text
R1: 4.0 V
Reverse: -4.0 V
Current: 0.004 A
```

The name-based measurements return magnitudes. Two-address voltage
measurements return signed potential differences; two-address current
measurements sum the signed currents of direct component branches.

The solver uses modified nodal analysis with rational elimination.
It rejects contradictory circuits and ambiguous measurements. It solves
the queried connected island, up to 256 unknowns, at the time of each
measurement. Unmeasured islands are not checked.

Use `--verbose` to also display the board and components.
See docs/specification.md for the full syntax, assumptions and limits.
