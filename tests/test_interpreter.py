import unittest

from minilang_kit.ast_nodes import BinOp, Bool, Call, FunDef, If, Let, Num, Var
from minilang_kit.errors import RuntimeErrorML
from minilang_kit.interpreter import evaluate, format_value
from minilang_kit.parser import parse
from minilang_kit.typechecker import check


class RuntimeValueTests(unittest.TestCase):
    def test_integer_and_boolean_literals(self):
        integer = parse("42")
        boolean_true = parse("true")
        boolean_false = parse("false")

        self.assertEqual(check(integer), "int")
        self.assertEqual(check(boolean_true), "bool")
        self.assertEqual(check(boolean_false), "bool")
        self.assertEqual(format_value(evaluate(integer, {}, "static")), "42")
        self.assertEqual(format_value(evaluate(boolean_true, {}, "static")), "true")
        self.assertEqual(format_value(evaluate(boolean_false, {}, "static")), "false")

    def test_integer_and_boolean_values_remain_distinct(self):
        with self.assertRaises(RuntimeErrorML):
            evaluate(Num(True), {}, "static")
        with self.assertRaises(RuntimeErrorML):
            evaluate(Bool(1), {}, "static")

        self.assertEqual(check(parse("1 == 1")), "bool")
        self.assertEqual(check(parse("true == false")), "bool")
        self.assertNotEqual(check(parse("1")), check(parse("true")))


class ArithmeticTests(unittest.TestCase):
    def test_arithmetic_precedence_and_power_associativity(self):
        cases = (
            ("1 + 2 * 3", "7"),
            ("8 - 3 - 2", "3"),
            ("6 * 7", "42"),
            ("7 / 2", "3"),
            ("7 % 3", "1"),
            ("2 ^ 5", "32"),
            ("2 ^ 3 ^ 2", "64"),
            ("1 + 2 * 3 ^ 2", "19"),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                program = parse(source)
                self.assertEqual(check(program), "int")
                self.assertEqual(format_value(evaluate(program, {}, "static")), expected)

    def test_integer_division_rounds_toward_zero(self):
        cases = (
            ("7 / 2", "3"),
            ("(0 - 7) / 2", "-3"),
            ("7 / (0 - 2)", "-3"),
            ("(0 - 7) / (0 - 2)", "3"),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                program = parse(source)
                self.assertEqual(check(program), "int")
                self.assertEqual(format_value(evaluate(program, {}, "static")), expected)

    def test_integer_modulo(self):
        cases = (
            ("7 % 3", "1"),
            ("(0 - 7) % 3", "-1"),
            ("7 % (0 - 3)", "1"),
            ("(0 - 7) % (0 - 3)", "-1"),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                program = parse(source)
                self.assertEqual(check(program), "int")
                self.assertEqual(format_value(evaluate(program, {}, "static")), expected)

    def test_arithmetic_runtime_failures_are_one_line(self):
        cases = (
            ("1 / 0", "RUNTIME ERROR: division by zero"),
            ("1 % 0", "RUNTIME ERROR: modulo by zero"),
            ("2 ^ (0 - 1)", "RUNTIME ERROR: negative exponent"),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                program = parse(source)
                with self.assertRaises(RuntimeErrorML) as error:
                    evaluate(program, {}, "static")
                self.assertEqual(str(error.exception), expected)


class ComparisonTests(unittest.TestCase):
    def test_less_equal_and_not_equal_parse_check_and_evaluate(self):
        cases = (
            ("2 <= 2", "true"),
            ("2 <= 1", "false"),
            ("2 != 3", "true"),
            ("2 != 2", "false"),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                program = parse(source)
                self.assertEqual(check(program), "bool")
                self.assertEqual(format_value(evaluate(program, {}, "static")), expected)


class BooleanOperatorTests(unittest.TestCase):
    def test_boolean_operators_parse_check_and_evaluate(self):
        cases = (
            ("true and true", "true"),
            ("true and false", "false"),
            ("false or true", "true"),
            ("false or false", "false"),
            ("true xor true", "false"),
            ("true xor false", "true"),
            ("not false", "true"),
            ("not not true", "true"),
        )
        for source, expected in cases:
            with self.subTest(source=source):
                program = parse(source)
                self.assertEqual(check(program), "bool")
                self.assertEqual(format_value(evaluate(program, {}, "static")), expected)

    def test_boolean_operators_preserve_precedence(self):
        program = parse("not true or true and false xor true")
        self.assertEqual("(or (not true) (xor (and true false) true))",
                         program.sexp())

    def test_and_or_short_circuit(self):
        program = parse("false and missing")
        self.assertEqual(format_value(evaluate(program, {}, "static")), "false")

        program = parse("true or missing")
        self.assertEqual(format_value(evaluate(program, {}, "static")), "true")

    def test_required_boolean_precedence_sentence(self):
        program = parse("true or false xor true and false")
        self.assertEqual(
            "(or true (xor false (and true false)))",
            program.sexp(),
        )
        self.assertEqual(check(program), "bool")
        self.assertEqual(format_value(evaluate(program, {}, "static")), "true")


class LetAndConditionalTests(unittest.TestCase):
    def test_let_binding_shadows_outer_binding(self):
        program = parse("let x = 2 in let x = x + 3 in x * 2")
        self.assertEqual(check(program), "int")
        self.assertEqual(format_value(evaluate(program, {}, "static")), "10")

    def test_conditional_selects_then_branch(self):
        program = parse("if true then 10 else 20")
        self.assertEqual(check(program), "int")
        self.assertEqual(format_value(evaluate(program, {}, "static")), "10")

    def test_conditional_selects_else_branch(self):
        program = parse("if 1 <= 0 then 10 else 20")
        self.assertEqual(check(program), "int")
        self.assertEqual(format_value(evaluate(program, {}, "static")), "20")

    def test_nested_let_and_conditional(self):
        program = parse(
            "let x = 5 in "
            "if x != 3 and not false then x + 1 else x - 1"
        )
        self.assertEqual(check(program), "int")
        self.assertEqual(format_value(evaluate(program, {}, "dynamic")), "6")


class FunctionScopingTests(unittest.TestCase):
    def test_function_uses_definition_or_call_environment(self):
        program = Let(
            "rate", Num(3),
            FunDef(
                "scale", "n", BinOp("*", Var("n"), Var("rate")),
                Let("rate", Num(10), Call("scale", Var("rate"))),
            ),
        )

        self.assertEqual(format_value(evaluate(program, {}, "static")), "30")
        self.assertEqual(format_value(evaluate(program, {}, "dynamic")), "100")

    def test_dynamic_scope_uses_enclosing_call_environment(self):
        program = Let(
            "x", Num(1),
            FunDef(
                "add_x", "n", BinOp("+", Var("n"), Var("x")),
                FunDef("invoke", "x", Call("add_x", Num(2)),
                       Call("invoke", Num(10))),
            ),
        )

        self.assertEqual(format_value(evaluate(program, {}, "static")), "3")
        self.assertEqual(format_value(evaluate(program, {}, "dynamic")), "12")

    def test_function_names_follow_the_selected_scope(self):
        program = FunDef(
            "f", "v", BinOp("+", Var("v"), Num(1)),
            FunDef(
                "invoke", "n", Call("f", Var("n")),
                FunDef("f", "v", BinOp("+", Var("v"), Num(10)),
                       Call("invoke", Num(2))),
            ),
        )

        self.assertEqual(format_value(evaluate(program, {}, "static")), "3")
        self.assertEqual(format_value(evaluate(program, {}, "dynamic")), "12")

    def test_recursive_function_keeps_its_binding(self):
        program = FunDef(
            "factorial", "n",
            If(BinOp("==", Var("n"), Num(0)), Num(1),
               BinOp("*", Var("n"),
                     Call("factorial", BinOp("-", Var("n"), Num(1))))),
            Call("factorial", Num(5)),
        )

        for scope in ("static", "dynamic"):
            with self.subTest(scope=scope):
                self.assertEqual(format_value(evaluate(program, {}, scope)), "120")

    def test_boolean_result_is_formatted_as_minilang_value(self):
        program = FunDef("is_zero", "n", BinOp("==", Var("n"), Num(0)),
                         Call("is_zero", Num(0)))
        for scope in ("static", "dynamic"):
            with self.subTest(scope=scope):
                self.assertEqual(format_value(evaluate(program, {}, scope)), "true")
                self.assertEqual(format_value(evaluate(Bool(False), {}, scope)), "false")

    def test_runtime_failures_have_one_line_messages(self):
        program = FunDef("divide", "n", BinOp("/", Num(1), Var("n")),
                         Call("divide", Num(0)))
        for scope in ("static", "dynamic"):
            with self.subTest(scope=scope):
                with self.assertRaises(RuntimeErrorML) as error:
                    evaluate(program, {}, scope)
                self.assertEqual(str(error.exception), "RUNTIME ERROR: division by zero")

        for program, message in (
            (Call("missing", Num(0)), "RUNTIME ERROR: undefined function 'missing'"),
            (Let("f", Num(1), Call("f", Num(0))),
             "RUNTIME ERROR: 'f' is not a function"),
            (Var("missing"), "RUNTIME ERROR: unbound variable 'missing'"),
            (BinOp("^", Num(2), Num(-1)),
             "RUNTIME ERROR: negative exponent"),
            (If(Num(1), Num(2), Num(3)),
             "RUNTIME ERROR: if condition requires booleans"),
        ):
            with self.subTest(message=message):
                with self.assertRaises(RuntimeErrorML) as error:
                    evaluate(program, {}, "static")
                self.assertEqual(str(error.exception), message)


if __name__ == "__main__":
    unittest.main()
