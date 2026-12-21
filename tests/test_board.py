import unittest
from core.board import Board
from core.errors import BoardError, HoleError


class BoardTests(unittest.TestCase):
    def test_board(self):
        board = Board(2, 10, 10)
        self.assertEqual(board.hole_count, 240)
        self.assertEqual(board.node_count, 24)
        self.assertTrue(board.is_connected("H1X1;1", "H1x1;10"))
        self.assertFalse(board.is_connected("H1X1;1", "H1X2;1"))
        self.assertFalse(board.is_connected("H1X1;1", "H2X1;1"))
        self.assertTrue(board.is_connected("VCC1X1", "VCC1X10"))
        self.assertTrue(board.is_connected("GND1X1", "GND1X10"))
        for a, b in [("VCC1X1", "VCC2X1"), ("GND1X1", "GND2X1"),
                     ("VCC1X1", "GND1X1"), ("VCC1X1", "H1X1;1")]:
            self.assertFalse(board.is_connected(a, b))

    def test_address_validation(self):
        board = Board(1, 2, 3)
        for address in ["H2X1;1", "H1X3;1", "H1X1;4", "H0X1;1",
                        "H1X1", "VCC1X1;1", "GND1X3", "h1X1;1"]:
            with self.subTest(address=address), self.assertRaises(HoleError):
                board.get_hole(address)

    def test_invalid_dimensions(self):
        for dimensions in [(0, 2, 3), (1, -2, 3), (1, 2, 0),
                           (True, 2, 3), (1, 1000000, 3)]:
            with self.subTest(dimensions=dimensions), self.assertRaises(BoardError):
                Board(*dimensions)


if __name__ == "__main__":
    unittest.main()
