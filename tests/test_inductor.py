import unittest

from core.errors import ComponentError, QuantityError, SimulationError
from core.interpreter import Interpreter


class InductorTests(unittest.TestCase):
    def test_dc_steady_state(self):
        interpreter = Interpreter()
        board = interpreter.execute("""BOARD 1X3;3
dcv H1X1;1 H1X3;1 5
res H1X1;2 H1X2;1 100
ind H1X2;2 H1X3;2 10[mH] :: L1
flt v = vol L1
flt i = cur L1
flt reverse = cur H1X3;2 H1X2;2""")
        self.assertEqual(interpreter.variables, dict(v=0, i=0.05, reverse=-0.05))
        self.assertEqual(board.named_components["L1"].quantity.value, 0.01)

    def test_parallel_inductors(self):
        source = """BOARD 1X2;3
dcc H1X1;1 H1X2;1 1
ind H1X1;2 H1X2;2 0.1 :: L1
ind H1X1;3 H1X2;3 0.2 :: L2
flt v = vol L1
"""
        interpreter = Interpreter()
        board = interpreter.execute(source)
        self.assertEqual(board.named_components["L1"].quantity.unit, "H")
        self.assertEqual(interpreter.variables["v"], 0)
        with self.assertRaisesRegex(SimulationError, "indeterminate"):
            interpreter.execute(source + "flt i = cur L1")

    def test_invalid_inductance(self):
        for value, error in (("0", ComponentError), ("-1[uH]", ComponentError),
                             ("1[F]", QuantityError)):
            with self.subTest(value=value), self.assertRaises(error):
                Interpreter().execute(f"BOARD 1X2;2\nind H1X1;1 H1X2;1 {value}")
