import unittest

from core.errors import CurcitError
from core.interpreter import Interpreter


class DiodeTests(unittest.TestCase):
    def test_bias(self):
        for supply, voltage, current in [(5, 0.8, 0.01), (0.7, 0.7, 0),
                                         (0.3, 0.3, 0), (-5, -5, 0)]:
            with self.subTest(supply=supply):
                interpreter = Interpreter()
                interpreter.execute(f"""BOARD 1X3;3
dcv H1X1;1 H1X3;1 {supply}[V]
res H1X1;2 H1X2;1 420[Ohm] :: R1
dio H1X2;2 H1X3;2 700[mV] 0.01[kOhm] :: D1
flt v = vol H1X2;2 H1X3;2
flt i = cur D1
flt r = cur R1
flt reverse = cur H1X3;2 H1X2;2""")
                self.assertEqual(interpreter.variables, dict(v=voltage, i=current,
                                                            r=current, reverse=-current))

    def test_opposite_polarities(self):
        interpreter = Interpreter()
        interpreter.execute("""BOARD 1X2;3
dcc H1X1;1 H1X2;1 10[mA]
dio H1X1;2 H1X2;2 0.7[V] 10[Ohm] :: D1
dio H1X2;3 H1X1;3 0.7[V] 10[Ohm] :: D2
flt a = cur D1
flt b = cur D2
flt v = vol D1""")
        self.assertEqual(interpreter.variables, dict(a=0.01, b=0, v=0.8))

    def test_default_and_mixed_units(self):
        interpreter = Interpreter()
        board = interpreter.execute("""BOARD 1X3;3
dcv H1X1;1 H1X3;1 5
res H1X1;2 H1X2;1 420
dio H1X2;2 H1X3;2 0.7 10 :: D1
flt i = cur D1
dcc H1X1;3 H1X3;3 0.02 :: I1
dio H1X2;3 H1X3;1 700[mV] 10 :: D2""")
        self.assertEqual(interpreter.variables["i"], 0.01)
        self.assertEqual(board.named_components["I1"].quantity.unit, "A")
        self.assertEqual(board.named_components["D2"].internal_resistance.unit, "Ohm")

    def test_invalid_parameters(self):
        for args in ("1[V]", "1[A] 1[Ohm]", "1[V] 1[V]", "-1[V] 1[Ohm]",
                     "1[V] 0[Ohm]", "1[V] -1[Ohm]"):
            with self.subTest(args=args), self.assertRaises(CurcitError):
                Interpreter().execute(f"BOARD 1X2;3\ndio H1X1;1 H1X2;1 {args}")
