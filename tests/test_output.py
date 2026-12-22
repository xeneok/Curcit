import subprocess
import sys
import unittest
from pathlib import Path
from core.interpreter import Interpreter
from core.errors import CurcitError, VariableError, SimulationError

ROOT = Path(__file__).resolve().parents[1]


class OutputTests(unittest.TestCase):
    def run_source(self, source):
        lines = []
        interpreter = Interpreter(output=lines.append)
        interpreter.execute("BOARD 1X3;3\n" + source)
        return lines, interpreter

    def test_integer_and_boolean(self):
        lines, interpreter = self.run_source(
            'aln n = -42\nbln on = true\nbln off = false\nout f"{n:04d} {on} {off}"')
        self.assertEqual(lines, ["-042 True False"])
        self.assertIs(type(interpreter.variables["n"]), int)
        self.assertIs(interpreter.variables["on"], True)
        self.assertIs(interpreter.variables["off"], False)
        with self.assertRaises(VariableError):
            self.run_source("aln n = 1\nbln n = False")

    def test_invalid_literals(self):
        for source in ("int n = 1", "boolean b = true",
                       "aln n = 1.5", "aln n = 1e2", "aln n = vol R1",
                       "bln b = 1", "bln b = yes", "bln b = true false"):
            with self.subTest(source=source), self.assertRaises(CurcitError):
                self.run_source(source)

    def test_plain_strings(self):
        lines, _ = self.run_source(
            'out "안녕  Curcit :: {text}"\nout \'single quote\'\nout ""\nout "a\\nb\\t\\\"c\\\""')
        self.assertEqual(lines, ["안녕  Curcit :: {text}", "single quote", "", 'a\nb\t"c"'])

    def test_interpolation_and_format(self):
        lines, interpreter = self.run_source(
            'flt a = 4\nflt b = -2.5e-1\nout f"{a} == {b}"\nout f"{{V}} {a:.2f} {b:+.3f}"')
        self.assertEqual(lines, ["4.0 == -0.25", "{V} 4.00 -0.250"])
        self.assertEqual(interpreter.variables, {"a": 4.0, "b": -0.25})

    def test_undefined_variable(self):
        with self.assertRaises(VariableError) as error:
            self.run_source('out f"{missing}"')
        self.assertEqual(error.exception.line, 2)

    def test_duplicate_variable(self):
        with self.assertRaises(VariableError):
            self.run_source("flt a = 1\nflt a = 2")

    def test_execution_scope(self):
        lines = []
        interpreter = Interpreter(output=lines.append)
        interpreter.execute("BOARD 1X3;3\nflt a = 4")
        with self.assertRaises(VariableError):
            interpreter.execute('BOARD 1X3;3\nout f"{a}"')

    def test_invalid_and_unsafe_outputs(self):
        for source in (
            'out', 'out Hello', 'out "a" "b"', 'out "unterminated',
            'out f"{a+1}"', 'out f"{a.__class__}"',
            'out f"{__import__(\'os\')}"', 'out f"{a[0]}"',
            'out f"{a:{b}}"', 'out f"{a:999999999f}"',
            'out f"{a"', 'out f"{}"', 'out f"{a!q}"',
            'flt a = 1e999', 'flt a = 1e-999', 'flt a =', 'flt a 5',
            'flt a = vol H1X1;1', 'out "a" :: x',
        ):
            with self.subTest(source=source), self.assertRaises(CurcitError) as error:
                self.run_source(source)
            self.assertEqual(error.exception.line, 2)

    def test_bad_format(self):
        with self.assertRaises(CurcitError) as error:
            self.run_source('flt a = 4\nout f"{a:bad}"')
        self.assertEqual(error.exception.line, 3)

    def test_voltage_query_output(self):
        for query in ("vol R1", "vol H1x1;1 H1X2;1"):
            with self.subTest(query=query):
                lines, _ = self.run_source(
                    "dcv H1X1;2 H1X2;2 5[V]\nres H1X1;1 H1X2;1 1[kOhm] :: R1\nflt v = "
                    + query + '\nout f"{v:.2f}"')
                self.assertEqual(lines, ["5.00"])

    def test_cli(self):
        result = subprocess.run([sys.executable, "curcit.py", "examples/output.cct"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("전압: 4.00 V", result.stdout)
        self.assertNotIn("BOARD GENERATED", result.stdout)
        result = subprocess.run([sys.executable, "curcit.py", "--verbose", "examples/output.cct"],
                                cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("BOARD GENERATED", result.stdout)


if __name__ == "__main__":
    unittest.main()
