import unittest
from pathlib import Path
from core.interpreter import Interpreter
from core.errors import CurcitError


class InterpreterTests(unittest.TestCase):
    def test_example(self):
        source = (Path(__file__).resolve().parents[1] / "examples/main.cct").read_text()
        b = Interpreter().execute(source)
        self.assertEqual(b.hole_count, 240)
        self.assertEqual(b.initial_node_count, 24)
        self.assertEqual(b.node_count, 22)
        self.assertEqual(len(b.components), 6)
        self.assertEqual(b.named_components["R1"].quantity.value, 1000)
        self.assertEqual(b.named_components["I1"].quantity.value, 0.02)
        self.assertEqual(b.named_components["battery"].terminal1.address, "VCC1X1")
        self.assertEqual(b.named_components["I1"].terminal2.address, "H2X2;1")
        self.assertTrue(b.is_connected("VCC1X10", "H1X1;10"))
        self.assertTrue(b.is_connected("GND1X10", "H1X3;10"))
        self.assertFalse(b.is_connected("VCC1X1", "GND1X1"))

    def test_minimal_and_mixed_case(self):
        b = Interpreter().execute("BOARD 1x2;3\ncnt H1x1;1 H1X2;1")
        self.assertEqual(b.node_count, 3)
        self.assertIsNone(b.components[0].name)
        self.assertEqual(Interpreter().execute("BOARD 1X1;1").hole_count, 3)

    def test_invalid_programs(self):
        cases = [
            ("", 1), ("\nBOARD 1X3;3", 1), ("board 1X3;3", 1),
            ("BOARD 0X3;3", 1), ("BOARD 1 X3;3", 1),
            ("BOARD 1X3;3 extra", 1), ("BOARD 1X3;3\nBOARD 1X2;2", 2),
            ("BOARD 1X3;3\nCNT H1X1;1 H1X2;1", 2),
            ("BOARD 1X3;3\ndci H1X1;1 H1X2;1 1[A]", 2),
            ("BOARD 1X3;3\nres H1X1;1 H1X2;1 1[V]", 2),
            ("BOARD 1X3;3\nres H1X1;1 H1X2;1 -1[Ohm]", 2),
            ("BOARD 1X3;3\ncnt H1X1;1 H1X4;1", 2),
            ("BOARD 1X3;3\ncnt H1X1;1 H1X2;1 wire", 2),
            ("BOARD 1X3;3\ncnt H1X1;1 H1X2;1 ::", 2),
            ("BOARD 1X3;3\ncnt H1X1;1 H1X2;1 :: w extra", 2),
            ("BOARD 1X3;3\ncnt H1X1;1 H1X2;1 :: w\n\ncnt H1X1;2 H1X3;1 :: w", 4),
        ]
        for source, line in cases:
            with self.subTest(source=source), self.assertRaises(CurcitError) as error:
                Interpreter().execute(source)
            self.assertEqual(error.exception.line, line)


if __name__ == "__main__":
    unittest.main()
