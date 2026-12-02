import unittest

from minilang_kit.errors import ParseError
from minilang_kit.parser import parse


class ParserExpressionTests(unittest.TestCase):
    def test_arithmetic_precedence_and_left_associativity(self):
        """
        Test that arithmetic expressions are parsed with correct precedence and left associativity.
        """
        tree = parse("1 + 2 * 3 ^ 4 ^ 5 - 6")
        self.assertEqual(
            tree.sexp(),
            "(- (+ 1 (* 2 (^ (^ 3 4) 5))) 6)",
        )

    def test_logical_precedence_and_left_associative_xor(self):
        """
        Test that logical expressions are parsed with correct precedence and left associativity.
        """
        tree = parse("true or false xor true xor false and not false")
        self.assertEqual(
            tree.sexp(),
            "(or true (xor (xor false true) (and false (not false))))",
        )

    def test_literals_identifiers_calls_and_grouping(self):
        """
        Test that literals, identifiers, function calls, and grouping are parsed correctly.
        """
        self.assertEqual(parse("f(x + 2)").sexp(), "(call f (+ x 2))")
        self.assertEqual(parse("(1 + 2) * 3").sexp(), "(* (+ 1 2) 3)")

    def test_comparison_is_non_associative(self):
        """
        Test that comparison operators are non-associative.
        """
        self.assertEqual(parse("1 <= 2").sexp(), "(<= 1 2)")
        self.assertEqual(parse("1 != 2").sexp(), "(!= 1 2)")
        with self.assertRaises(ParseError) as raised:
            parse("1 < 2 < 3")
        self.assertEqual(str(raised.exception), "PARSE ERROR at 1:7: expected eof")

    def test_error_reports_offending_token_location(self):
        """
        Test that error messages report the location of the offending token.
        """
        with self.assertRaises(ParseError) as raised:
            parse("1 +\n)")
        self.assertEqual(
            str(raised.exception),
            "PARSE ERROR at 2:1: expected an expression",
        )


if __name__ == "__main__":
    unittest.main()
