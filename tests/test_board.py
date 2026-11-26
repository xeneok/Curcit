from core.board import Board


board = Board(2, 10, 10)

assert board.hole_count == 240
assert board.node_count == 24

assert board.is_connected("H1X1;1", "H1X1;10")
assert not board.is_connected("H1X1;1", "H1X2;1")
assert not board.is_connected("H1X1;1", "H2X1;1")

assert board.is_connected("VCC1X1", "VCC1X10")
assert board.is_connected("GND1X1", "GND1X10")

assert not board.is_connected("VCC1X1", "VCC2X1")
assert not board.is_connected("GND1X1", "GND2X1")
assert not board.is_connected("VCC1X1", "GND1X1")
assert not board.is_connected("VCC1X1", "H1X1;1")

print("All board tests passed.")
print("Total holes:", board.hole_count)
print("Total nodes:", board.node_count)