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

    def test_let_function_and_if_expressions(self):
        """
        Test that let, function, and if expressions are parsed correctly.
        """
        self.assertEqual(
            parse("let x = 1 + 2 in x * 3").sexp(),
            "(let x (+ 1 2) (* x 3))",
        )
        self.assertEqual(
            parse("let fun double(n) = n * 2 in double(3)").sexp(),
            "(fun double n (* n 2) (call double 3))",
        )
        self.assertEqual(
            parse("if 1 <= 2 then 3 else 4").sexp(),
            "(if (<= 1 2) 3 4)",
        )

    def test_representative_compound_nesting(self):
        """
        Test that representative compound nesting of let, function, and if expressions is parsed correctly.
        """
        self.assertEqual(
            parse("let x = if 1 < 2 then 3 else 4 in f(x + 1)").sexp(),
            "(let x (if (< 1 2) 3 4) (call f (+ x 1)))",
        )
        self.assertEqual(
            parse("(let x = 2 in x) + 3").sexp(),
            "(+ (let x 2 x) 3)",
        )

    def test_required_parse_trees(self):
        """
        Test that the required parse trees are generated correctly.
        """

        """
        This test is from the assignment document to show Rule 1
        Where the last digit is replaced with 3, the last digit of lowest index number
        """
        self.assertEqual(
            parse("2 ^ 3 ^ 2 - 4 - 1 * 3").sexp(),
            "(- (- (^ (^ 2 3) 2) 4) (* 1 3))",
        )

        """
        This test is to show the Rule 2 for Construct example for d1.
        This is for Construct A since lowest index number ends with 3
        """
        self.assertEqual(
            parse("true or false xor true and false").sexp(),
            "(or true (xor false (and true false)))",
        )

        """
        This test is to show the Rule 2 for Construct example for d2.
        Where the higest index number ends with 8;
        but since both 3 & 8 points to same row as guided, the row below is selected
        """
        self.assertEqual(
            parse("1 + 2 <= 3 and 4 != 5").sexp(),
            "(and (<= (+ 1 2) 3) (!= 4 5))",
        )


if __name__ == "__main__":
    unittest.main()
