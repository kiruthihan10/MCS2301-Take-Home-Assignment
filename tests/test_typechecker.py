import unittest

from minilang_kit.errors import TypeCheckError
from minilang_kit.parser import parse
from minilang_kit.typechecker import BOOL, INT, check, type_of


class TypeCheckerTests(unittest.TestCase):
    def test_integer_and_boolean_literals(self):
        self.assertEqual(check(parse("42")), INT)
        self.assertEqual(check(parse("true")), BOOL)
        self.assertEqual(check(parse("false")), BOOL)

    def test_arithmetic_operators_synthesize_integer(self):
        for operator in ("+", "-", "*", "/", "^"):
            with self.subTest(operator=operator):
                self.assertEqual(check(parse(f"8 {operator} 2")), INT)

    def test_let_binding_inherits_value_type_in_body(self):
        self.assertEqual(check(parse("let x = 4 in x + 3")), INT)
        self.assertEqual(check(parse("let flag = true in flag")), BOOL)

    def test_let_shadowing_does_not_change_outer_environment(self):
        env = {"x": INT}
        self.assertEqual(type_of(parse("let x = false in x"), env), BOOL)
        self.assertEqual(env, {"x": INT})

    def test_undeclared_variable_is_a_type_error(self):
        with self.assertRaises(TypeCheckError) as raised:
            check(parse("missing"))
        self.assertEqual(
            str(raised.exception),
            "TYPE ERROR: undeclared variable 'missing'",
        )

    def test_arithmetic_rejects_boolean_operands(self):
        for source in ("true + 1", "1 * false"):
            with self.subTest(source=source):
                with self.assertRaises(TypeCheckError) as raised:
                    check(parse(source))
                self.assertTrue(str(raised.exception).startswith("TYPE ERROR:"))
                self.assertEqual(len(str(raised.exception).splitlines()), 1)
                self.assertIn("requires int operands", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
