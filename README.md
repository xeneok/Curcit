# Curcit v0.0.5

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

aln count = 2
bln enabled = true
flt v1 = vol R1
flt v2 = vol H1X1;1 VCC1X2
flt current = cur R1

out f"Count: {count}, enabled: {enabled}"
out f"R1: {v1} V"
out f"Reverse: {v2} V"
out f"Current: {current} A"
```

Output:

```text
Count: 2, enabled: True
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

## Default units

Bare numbers use Ohm for `res`, V for `dcv`, F for `cap`, H for `ind` and A for `dcc`.
For `dio`, `0.7 10` and `700[mV] 10` both mean `0.7[V] 10[Ohm]`.

## Diode

`dio H1X2;2 H1X3;2 0.7[V] 10[Ohm] :: D1` specifies the anode (+),
cathode (−), forward voltage drop and internal resistance, in order.
Run `python3 curcit.py examples/diode.cct` to see a 5 V supply drive
10 mA through a 420 Ohm resistor and D1. The diode voltage is 0.8 V.

## Capacitor

`cap H1X1;2 H1X2;2 100[uF] :: C1` places a 100 microfarad capacitor
between two holes. Capacitance must be positive. In DC steady state
the capacitor carries zero current. Charging and discharging over time
are outside the DC model. See `examples/capacitor.cct`.

## Inductor

`ind H1X2;2 H1X3;2 10[mH] :: L1` specifies a positive inductance of
0.01 H. At DC steady state an ideal inductor acts as a short circuit.
See `examples/inductor.cct` for a series circuit with a 5 V supply
and a 100 Ohm resistor.
