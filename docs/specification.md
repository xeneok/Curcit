# Curcit v0.0.4

## Confirmed language rules

A `.cct` file describes one breadboard. The first physical line is
`BOARD nXr;c`, where n is the block count, r the rows per block,
and c the columns per block. Blocks have one VCC and one GND rail each,
with r holes per rail. The total physical hole count is n*r*(c+2).
Each ordinary row within a block is one initial node. Each rail is a
separate node. Distinct blocks are electrically independent.
VCC and GND labels do not assign a voltage or a ground reference.

Addresses (X and x are interchangeable):
- HnXr;c: ordinary hole
- VCCnXr: VCC rail hole
- GNDnXr: GND rail hole

All functions are three lowercase ASCII letters, except the uppercase
BOARD declaration. Fields are whitespace-separated.

| Function | Arguments | Meaning |
| --- | --- | --- |
| cnt | address1 address2 | ideal jumper wire; merge nodes |
| dio | address1 address2 drop[V] resistance[Ohm] | diode (+, −) |
| ind | address1 address2 value[H] | inductor |
| cap | address1 address2 value[F] | capacitor |
| res | address1 address2 value[Ohm] | resistor |
| dcv | positive negative value[V] | DC voltage source, V1 - V2 = value |
| dcc | output input value[A] | DC current source, internal direction 2 to 1 |
| aln | name = integer | signed decimal integer |
| bln | name = true / false | boolean variable |
| flt | name = number / query | finite floating-point variable |
| vol | component name or address1 address2 | voltage measurement in V |
| cur | component name or address1 address2 | current measurement in A |
| out | string | print a string or f-string |

For each component, the first terminal is the positive reference and the
second the negative reference. Only cnt merges nodes. A name may be
appended as a separate suffix `:: name`, and may be omitted.

Quantities: numeric value with an optional bracketed unit.
Bare numbers use Ohm for res, V for dcv, F for cap, H for ind and A for dcc. The two dio
values default independently to V and Ohm, respectively. Supported units
are Ohm, V, A, F, H and prefixes T, G, M, k, m, u, n, p, f. Prefix and unit
case matters. Values are converted to unprefixed SI units internally.

### Inductor

`ind H1X1;1 H1X2;1 10[mH] :: L1` requires positive inductance.
At DC steady state an ideal inductor has zero voltage. The solver keeps
its branch current as an unknown. Parallel ideal inductors can have
indeterminate individual currents, in which case cur by name raises
a simulation error.

### Capacitor

`cap H1X1;1 H1X2;1 100[uF] :: C1` requires positive capacitance.
At DC steady state the capacitor is an open circuit. Its current is
zero and its voltage is measurable only when the surrounding circuit
determines the potential difference. Initial charge is unspecified.

### Diode

`dio H1X2;2 H1X3;2 0.7[V] 10[Ohm] :: D1` places the anode at the
first hole and the cathode at the second. For a nonnegative forward
drop Vf and strictly positive internal resistance R, the current from
anode to cathode is `max(0, (V1 - V2 - Vf) / R)`. Reverse current is zero.
The solver iterates conducting states and reports a simulation error
if they fail to converge. A blocked diode can leave nodes floating.

## Provisional implementation choices

- Python 3.10+, standard library only.
- 1-based coordinates; leading zeroes normalize to ordinary integers.
- Blank lines after BOARD are allowed; lines cannot contain comments yet.
- Spaces or tabs separate fields, including before and after ::.
- Names match [A-Za-z_][A-Za-z0-9_]* and are case-sensitive and unique.
- Signed decimal and scientific quantities are supported; negative and
  zero source values are allowed, but resistance must be strictly positive.
  Use cnt for an ideal wire.
- Each component receives an internal ID; names are optional.
- Maximum board size: 1,000,000 holes to limit memory use.
- Multiple terminals occupying one hole and connecting two leads to the
  same node are currently allowed; physical occupancy rules are undecided.
- BOARD additional options remain undefined and are rejected for now.
- Node IDs are connectivity representatives, not voltages.


## Output and floats

```text
flt voltage_R1_1 = 4.0
flt voltage_R1_2 = 4.0
out "Hello Curcit"
out f"R1 voltage: {voltage_R1_1} = {voltage_R1_2}"
out f"{voltage_R1_1:.2f} V"
```

- `out` accepts exactly one single-line quoted string, optionally prefixed
  with lowercase f. Spaces inside it are preserved. Common Python-style
  string escapes are supported.
- f-strings interpolate previously declared Curcit variables; format
  specifiers (e.g. .2f), !s/!r/!a and doubled braces are supported.
  Arbitrary expressions, indexing, attribute access, function calls and
  nested format fields are not supported or evaluated. Width and precision
  are limited to 1000.
- `flt name = number` declares a finite floating-point value.
- `aln count = -3` accepts decimal digits with an optional sign.
- `bln enabled = true` accepts `true`, `false`, `True` or `False`.
  Default f-string output is `True` or `False`.
- All variable names use the same identifier pattern as component names, but are kept
  in a separate, case-sensitive namespace. Re-declaration is rejected.
  The assignment operator is whitespace-delimited.
- When a program includes out, the CLI prints only the user output by
  default. Use --verbose for the existing board/component summary as well.
  Programs without out retain the previous summary.


## DC measurements (v0.0.4)

```text
flt v1 = vol R1
flt v2 = vol H1X1;3 H1X2;3
flt i1 = cur R1
flt i2 = cur H1X1;3 H1X2;3
```

Both measurement functions return a finite unprefixed numeric value
(volts or amperes) in a float variable. They take either one component
name or exactly two existing hole addresses. The omitted second
argument is internal; the literal None is not part of the syntax.

- vol name: absolute voltage difference at the component terminals.
- vol address1 address2: signed V(address1) - V(address2).
- cur name: absolute branch current for a named component.
- cur address1 address2: signed sum of currents of all non-wire
  components whose **electrical** nodes directly match the two addresses,
  including sources; positive current travels from node 1 to node 2.
  Currents are added with their orientation, not their magnitudes.
  If no direct branch exists, the nodes coincide, or an individual
  branch current is ambiguous, a SimulationError is raised.
- dcv imposes V1 - V2 = value; its solved current uses terminal 1 to 2.
- dcc specifies current from terminal 2 to 1 for a positive value.
- A named ideal jumper's voltage is zero. Its current magnitude can be
  recovered using KCL if removing that wire disconnects the original
  wire graph and relevant branch currents are individually determinate.
  A wire loop (including a wire within the same original strip) or
  ambiguity in those branch currents is rejected.

### Implementation and limits

The solver uses modified nodal analysis (MNA), with conductance stamps
for resistors and extra branch-current unknowns for voltage sources and inductors.
Jumper wires merge nodes before the equation system is built. The
system is reduced by exact rational Gaussian elimination, using the
decimal representation of each previously stored SI float as the
coefficient. Measurements are converted back to floats for Curcit.
The solver rejects inconsistent systems, and rejects a measurement if
it depends on any free variable in a consistent singular system.
A voltage difference can still be calculated if it is uniquely
determined despite other ambiguous variables.

Every electrically connected circuit island uses an arbitrary distinct
reference node; VCC and GND remain passive labels. A potential
difference across independent islands is undefined. The solver runs
lazily when a measurement is requested, only for the relevant island.
Unused holes and unrelated invalid islands do not affect a query;
a program without measurements does not validate all circuits.
Measurements capture the circuit state at that instruction; the
solver cache is invalidated by each subsequent component insertion.

The current implementation uses a limit of 256 MNA unknowns per island
to bound computation. It supports piecewise-linear DC circuits.
Other nonlinear devices, AC, transients, physical hole
occupancy and automatic electrical safety checks are outside this version.
