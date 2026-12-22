import unittest

from core.errors import ComponentError, QuantityError, SimulationError
from core.interpreter import Interpreter


class CapacitorTests(unittest.TestCase):
    def test_dc_steady_state(self):
        interpreter = Interpreter()
        board = interpreter.execute("""BOARD 1X3;3
dcv H1X1;1 H1X3;1 5
res H1X1;2 H1X2;1 1000 :: R1
cap H1X2;2 H1X3;2 100[uF] :: C1
flt v = vol C1
flt i = cur C1
flt r = cur R1
flt direct = cur H1X2;2 H1X3;2""")
        self.assertEqual(interpreter.variables, dict(v=5, i=0, r=0, direct=0))
        self.assertAlmostEqual(board.named_components["C1"].quantity.value, 1e-4)

    def test_floating_capacitor(self):
        source = "BOARD 1X2;2\ncap H1X1;1 H1X2;1 0.01 :: C1\n"
        interpreter = Interpreter()
        board = interpreter.execute(source + "flt i = cur C1")
        self.assertEqual(interpreter.variables["i"], 0)
        self.assertEqual(board.components[0].quantity.unit, "F")
        with self.assertRaises(SimulationError):
            interpreter.execute(source + "flt v = vol C1")

    def test_invalid_capacitance(self):
        for value, error in (("0", ComponentError), ("-1[nF]", ComponentError),
                             ("1[V]", QuantityError)):
            with self.subTest(value=value), self.assertRaises(error):
                Interpreter().execute(f"BOARD 1X2;2\ncap H1X1;1 H1X2;1 {value}")
