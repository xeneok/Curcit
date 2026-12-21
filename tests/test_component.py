import unittest
from core.board import Board
from core.quantity import Quantity
from core.errors import ComponentError, HoleError


class ComponentTests(unittest.TestCase):
    def test_transitive_wiring(self):
        b = Board(3, 2, 3)
        b.add_component("cnt", "H1X1;1", "H2X1;1")
        b.add_component("cnt", "H2X1;2", "H3X1;1", name="wire")
        self.assertTrue(b.is_connected("H1X1;3", "H3X1;3"))
        self.assertEqual(b.node_count, b.initial_node_count - 2)
        b.add_component("cnt", "H1X1;2", "H3X1;2")
        self.assertEqual(b.node_count, b.initial_node_count - 2)
        self.assertEqual(len(b.components), 3)

    def test_components_are_not_wire_connections(self):
        b = Board(1, 3, 3)
        for kind, q in (("res", "1[kOhm]"), ("dcv", "5[V]"), ("dcc", "5[mA]")):
            part = b.add_component(kind, "H1X1;1", "H1X2;1", Quantity.parse(q), kind)
            self.assertEqual(part.terminal1.address, "H1X1;1")
            self.assertEqual(part.terminal2.address, "H1X2;1")
            self.assertFalse(b.is_connected("H1X1;2", "H1X2;2"))
            self.assertIs(b.named_components[kind], part)
        self.assertEqual(b.node_count, b.initial_node_count)

    def test_no_mutation_on_invalid_component(self):
        b = Board(1, 3, 3)
        b.add_component("cnt", "H1X1;1", "H1X2;1", name="w")
        with self.assertRaises(ComponentError):
            b.add_component("cnt", "H1X2;1", "H1X3;1", name="w")
        with self.assertRaises(HoleError):
            b.add_component("cnt", "H1X1;1", "H1X5;1")
        with self.assertRaises(ComponentError):
            b.add_component("res", "H1X1;1", "H1X3;1", Quantity.parse("0[Ohm]"))
        self.assertEqual(len(b.components), 1)
        self.assertFalse(b.is_connected("H1X1;1", "H1X3;1"))


if __name__ == "__main__":
    unittest.main()
