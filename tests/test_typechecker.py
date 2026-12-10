import unittest

from minilang_kit.errors import TypeCheckError
from minilang_kit.parser import parse
from minilang_kit.typechecker import BOOL, INT, check, type_of


class TypeCheckerTests(unittest.TestCase):
    def test_integer_and_boolean_literals(self):
        """
        Check the types for literals
        """
        self.assertEqual(check(parse("42")), INT)
        self.assertEqual(check(parse("true")), BOOL)
        self.assertEqual(check(parse("false")), BOOL)

    def test_arithmetic_operators_synthesize_integer(self):
        """
        Check the arithmetic operators validate integer operands and output integer type
        """
        for operator in ("+", "-", "*", "/", "^"):
            with self.subTest(operator=operator):
                self.assertEqual(check(parse(f"8 {operator} 2")), INT)

    def test_let_binding_inherits_value_type_in_body(self):
        """
        Check that let binding inherits the type of the bound variable
        """
        self.assertEqual(check(parse("let x = 4 in x + 3")), INT)
        self.assertEqual(check(parse("let flag = true in flag")), BOOL)

    def test_let_shadowing_does_not_change_outer_environment(self):
        """
        Check that let binding does not change the outer environment when shadowing a variable
        """
        env = {"x": INT}
        self.assertEqual(type_of(parse("let x = false in x"), env), BOOL)
        self.assertEqual(env, {"x": INT})

    def test_undeclared_variable_is_a_type_error(self):
        """
        Check if using an undeclared variable raises a TypeCheckError
        """
        with self.assertRaises(TypeCheckError) as raised:
            check(parse("missing"))
        self.assertEqual(
            str(raised.exception),
            "TYPE ERROR: undeclared variable 'missing'",
        )

    def test_arithmetic_rejects_boolean_operands(self):
        """
        Check if arithmetic operators reject boolean operands
        """
        for source in ("true + 1", "1 * false"):
            with self.subTest(source=source):
                with self.assertRaises(TypeCheckError) as raised:
                    check(parse(source))
                self.assertTrue(str(raised.exception).startswith("TYPE ERROR:"))
                self.assertEqual(len(str(raised.exception).splitlines()), 1)
                self.assertIn("requires int operands", str(raised.exception))

    def test_boolean_operators_and_not_synthesize_boolean(self):
        """
        Check if boolean operators validate boolean operands and output boolean type
        """
        for source in (
            "true and false",
            "true or false",
            "true xor false",
            "not true",
        ):
            with self.subTest(source=source):
                self.assertEqual(check(parse(source)), BOOL)

    def test_boolean_operators_reject_non_boolean_operands(self):
        """
        Check if boolean operators reject non-boolean operands
        """
        for source in ("1 and true", "true or 2", "false xor 1", "not 1"):
            with self.subTest(source=source), self.assertRaises(TypeCheckError):
                check(parse(source))

    def test_comparison_operators_synthesize_boolean(self):
        """
        Check if comparison operators validate their operands and output boolean type
        """
        for source in (
            "1 < 2",
            "1 <= 2",
            "1 == 2",
            "1 != 2",
            "true == false",
            "true != false",
        ):
            with self.subTest(source=source):
                self.assertEqual(check(parse(source)), BOOL)

    def test_comparison_operators_reject_invalid_operands(self):
        """
        Check if comparison operators reject invalid operands
        """
        for source in (
            "true < 2",
            "1 <= false",
            "1 == true",
            "1 != true",
        ):
            with self.subTest(source=source), self.assertRaises(TypeCheckError):
                check(parse(source))

    def test_if_requires_boolean_test_and_matching_branches(self):
        """
        Check if the If expression requires a boolean test and matching types for then and else branches
        """
        self.assertEqual(check(parse("if true then 1 else 2")), INT)
        self.assertEqual(check(parse("if false then true else false")), BOOL)

        for source in (
            "if 1 then true else false",
            "if true then 1 else false",
        ):
            with self.subTest(source=source), self.assertRaises(TypeCheckError):
                check(parse(source))

    def test_integer_function_definitions_and_applications(self):
        """
        Check if function definitions and applications are correctly type-checked for integer types
        """
        self.assertEqual(
            check(parse("let fun double(n) = n * 2 in double(3)")),
            INT,
        )
        self.assertEqual(
            check(parse("let fun addOne(n) = n + 1 in addOne(10)")),
            INT,
        )
        self.assertEqual(
            check(parse("let rate = 3 in let fun scale(n) = n * rate in scale(2)")),
            INT,
        )

    def test_function_definition_rejects_boolean_body(self):
        """
        Check when boolean body is used in function definition, it raises a TypeCheckError
        """
        with self.assertRaises(TypeCheckError) as raised:
            check(parse("let fun bad(n) = n < 0 in bad(1)"))
        self.assertTrue(str(raised.exception).startswith("TYPE ERROR:"))
        self.assertIn("body has type bool, expected int", str(raised.exception))

    def test_function_application_rejects_boolean_argument(self):
        """
        Check when boolean argument is passed to a function, it raises a TypeCheckError
        """
        with self.assertRaises(TypeCheckError) as raised:
            check(parse("let fun identity(n) = n in identity(true)"))
        self.assertTrue(str(raised.exception).startswith("TYPE ERROR:"))
        self.assertIn(
            "function 'identity' requires int argument, got bool",
            str(raised.exception),
        )

    def test_call_rejects_undeclared_or_non_function_callee(self):
        """
        Check when calling an undeclared function or a non-function variable, it raises a TypeCheckError
        """
        with self.assertRaises(TypeCheckError) as raised:
            check(parse("missing(1)"))
        self.assertEqual(
            str(raised.exception),
            "TYPE ERROR: undeclared function 'missing'",
        )

        with self.assertRaises(TypeCheckError) as raised:
            check(parse("let f = 1 in f(true)"))
        self.assertEqual(
            str(raised.exception),
            "TYPE ERROR: 'f' is not a function, got int",
        )


if __name__ == "__main__":
    unittest.main()
