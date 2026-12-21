import unittest
from core.interpreter import Interpreter
from core.errors import CurcitError, SimulationError


class SolverTests(unittest.TestCase):
    def run_source(self, body):
        interpreter = Interpreter(output=lambda _: None)
        interpreter.execute("BOARD 2X10;10\n" + body)
        return interpreter.variables

    def test_series_and_signs(self):
        v = self.run_source("""
dcv H1X1;1 H1X3;1 12[V] :: battery
res H1X2;1 H1X1;2 1[kOhm] :: R1
res H1X2;2 H1X3;2 2[kOhm] :: R2
flt v1 = vol R1
flt v2 = vol R2
flt signed = vol H1X2;1 H1X1;1
flt i1 = cur R1
flt backwards = cur H1X2;1 H1X1;2
flt battery = cur battery
""")
        self.assertEqual(v, dict(v1=4.0, v2=8.0, signed=-4.0,
                                 i1=.004, backwards=-.004, battery=.004))

    def test_parallel_total_and_reverse(self):
        v = self.run_source("""
dcv H1X1;1 H1X3;1 10[V] :: battery
res H1X1;2 H1X2;1 1[kOhm] :: R1
res H1X2;2 H1X1;3 2[kOhm] :: R2
res H1X2;3 H1X3;2 1[kOhm] :: R3
flt sum_i = cur H1X1;1 H1X2;10
flt reverse = cur H1X2;10 H1X1;1
flt total = cur battery
flt i2 = cur R2
""")
        self.assertEqual(v, dict(sum_i=.006, reverse=-.006, total=.006, i2=.002))

    def test_parallel_with_supply_net_kcl(self):
        v = self.run_source("""
dcv VCC1X1 GND1X1 10[V] :: battery
res VCC1X2 GND1X2 1[kOhm] :: R1
res VCC1X3 GND1X3 2[kOhm] :: R2
flt supply = cur battery
flt net = cur VCC1X10 GND1X10
""")
        self.assertEqual(v, dict(supply=.015, net=0.0))

    def test_current_source_polarity(self):
        for current, expected in (("20[mA]", 2.0), ("-20[mA]", -2.0)):
            v = self.run_source(f"""
dcc H1X1;1 H1X2;1 {current} :: source
res H1X1;2 H1X2;2 100[Ohm] :: R
flt signed = vol H1X1;1 H1X2;1
flt magnitude = vol source
flt i = cur source
flt net = cur H1X1;1 H1X2;1
""")
            self.assertEqual(v, dict(signed=expected, magnitude=2.0, i=.02, net=0.0))

    def test_current_source_branch_sign_direct(self):
        v = self.run_source("""
dcc H1X1;1 H1X3;1 20[mA] :: source
res H1X1;2 H1X2;1 100[Ohm]
res H1X2;2 H1X3;2 100[Ohm]
flt i = cur H1X1;1 H1X3;1
flt reverse = cur H1X3;1 H1X1;1
""")
        self.assertEqual(v, dict(i=-.02, reverse=.02))

    def test_wires_across_blocks_and_invalidation(self):
        v = self.run_source("""
dcv VCC1X1 GND1X1 12[V] :: battery
res VCC1X2 GND1X2 1[kOhm]
flt before = cur battery
cnt VCC1X3 VCC2X1 :: W1
cnt GND1X3 GND2X1 :: W2
res VCC2X2 GND2X2 2[kOhm] :: R
flt after = cur battery
flt across = vol R
flt wire = cur W1
flt wire_v = vol W1
""")
        self.assertEqual(v, dict(before=.012, after=.018, across=12.0,
                                 wire=.006, wire_v=0.0))

    def test_wire_cycle_indeterminate(self):
        with self.assertRaisesRegex(SimulationError, "wire loop"):
            self.run_source("""
cnt H1X1;1 H1X2;1 :: W
cnt H1X1;2 H1X2;2
flt i = cur W
""")

    def test_consistent_singular_voltage_and_ambiguous_current(self):
        body = """
dcv H1X1;1 H1X2;1 5[V] :: V1
dcv H1X1;2 H1X2;2 5[V] :: V2
res H1X1;3 H1X2;3 1[kOhm] :: R
"""
        v = self.run_source(body+"flt v = vol V1\nflt i = cur R")
        self.assertEqual(v, dict(v=5.0, i=.005))
        with self.assertRaisesRegex(SimulationError, "indeterminate"):
            self.run_source(body+"flt i = cur V1")
        with self.assertRaisesRegex(SimulationError, "indeterminate"):
            self.run_source(body+"flt i = cur H1X1;1 H1X2;1")

    def test_inconsistent_voltage_sources(self):
        cases = [
            "dcv H1X1;1 H1X2;1 5[V] :: V1\ndcv H1X1;2 H1X2;2 6[V]\nflt v = vol V1",
            "dcv H1X1;1 H1X1;2 5[V] :: V1\nflt v = vol V1",
            "dcv H1X1;1 H1X2;1 5[V] :: V1\ncnt H1X1;3 H1X2;3\nflt v = vol V1",
            "dcc H1X1;1 H1X2;1 1[A] :: I\nflt i = cur I",
        ]
        for body in cases:
            with self.subTest(body=body), self.assertRaisesRegex(SimulationError, "Inconsistent"):
                self.run_source(body)

    def test_floating_unconnected_nodes(self):
        cases = [
            "flt v = vol H1X1;1 H1X2;1",
            "res H1X1;1 H1X2;1 1[Ohm]\nres H2X1;1 H2X2;1 1[Ohm]\nflt v = vol H1X1;1 H2X1;1",
            "dcc H1X1;1 H1X2;1 0[A] :: I\nflt v = vol I",
        ]
        for body in cases:
            with self.subTest(body=body), self.assertRaises(SimulationError):
                self.run_source(body)

    def test_isolated_invalid_island_does_not_affect_measurement(self):
        v = self.run_source("""
dcv H1X1;1 H1X2;1 5[V] :: battery
dcc H2X1;1 H2X2;1 1[A] :: open_source
flt v = vol battery
""")
        self.assertEqual(v, {"v": 5.0})

    def test_no_direct_branch_same_node_and_bad_names(self):
        for query in ("cur H1X1;1 H1X3;1", "cur H1X1;1 H1X1;2",
                      "cur NoSuchName", "vol H3X1;1 H1X1;1"):
            with self.subTest(query=query), self.assertRaises(CurcitError) as error:
                self.run_source("res H1X1;1 H1X2;1 1[Ohm]\nflt value = " + query)
            self.assertEqual(error.exception.line, 3)

    def test_same_node_and_zero_voltage_short(self):
        v = self.run_source("""
res H1X1;1 H1X1;2 1[Ohm] :: R
dcv H1X1;3 H1X1;4 0[V] :: short
flt same = vol H1X1;1 H1X1;2
flt i = cur R
flt v = vol short
""")
        self.assertEqual(v, dict(same=0.0, i=0.0, v=0.0))
        with self.assertRaisesRegex(SimulationError, "indeterminate"):
            self.run_source("dcv H1X1;1 H1X1;2 0[V] :: short\nflt i = cur short")

    def test_zero_source_can_have_known_current_unknown_voltage(self):
        v = self.run_source("dcc H1X1;1 H1X2;1 0[A] :: src\nflt i = cur src")
        self.assertEqual(v, {"i": 0.0})

    def test_resistor_bridge(self):
        # Balanced bridge: central resistor has no current.
        v = self.run_source("""
dcv H1X1;1 H1X4;1 10[V]
res H1X1;2 H1X2;1 1[kOhm]
res H1X2;2 H1X4;2 1[kOhm]
res H1X1;3 H1X3;1 2[kOhm]
res H1X3;2 H1X4;3 2[kOhm]
res H1X2;3 H1X3;3 3[kOhm] :: middle
flt v = vol middle
flt i = cur middle
""")
        self.assertEqual(v, dict(v=0.0, i=0.0))


if __name__ == "__main__":
    unittest.main()
