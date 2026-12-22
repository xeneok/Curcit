import unittest
from core.quantity import Quantity, PREFIXES
from core.errors import QuantityError


class QuantityTests(unittest.TestCase):
    def test_prefixes(self):
        for prefix, factor in PREFIXES.items():
            for unit in ("Ohm", "V", "A", "F", "H"):
                with self.subTest(prefix=prefix, unit=unit):
                    self.assertEqual(Quantity.parse(f"2[{prefix}{unit}]", unit).value, 2 * factor)

    def test_values(self):
        self.assertEqual(Quantity.parse("4.7[kOhm]").value, 4700)
        self.assertAlmostEqual(Quantity.parse("20[mA]").value, .02)
        self.assertEqual(Quantity.parse("-12[V]").value, -12)
        self.assertEqual(Quantity.parse("1e3[Ohm]").value, 1000)
        self.assertEqual(Quantity.parse("0[V]").value, 0)

    def test_default_units(self):
        for unit in ("Ohm", "V", "A", "F", "H"):
            self.assertEqual(Quantity.parse("-2e-3", unit), Quantity(-0.002, unit, "-2e-3"))
        with self.assertRaises(QuantityError):
            Quantity.parse("5")

    def test_invalid(self):
        for text in ("5V", "5[v]", "5[Ohms]", "5[KOhm]", "5[kkOhm]",
                     "5[mA]junk", "nan[V]", "inf[A]", "1e999[V]", "1e-999[V]"):
            with self.subTest(text=text), self.assertRaises(QuantityError):
                Quantity.parse(text)
        with self.assertRaises(QuantityError):
            Quantity.parse("5[A]", "V")


if __name__ == "__main__":
    unittest.main()
