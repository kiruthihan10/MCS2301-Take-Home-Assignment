import unittest

from minilang_kit.ast_nodes import BinOp, Bool, Call, FunDef, If, Let, Num, Var
from minilang_kit.errors import RuntimeErrorML
from minilang_kit.interpreter import evaluate, format_value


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
        ):
            with self.subTest(message=message):
                with self.assertRaises(RuntimeErrorML) as error:
                    evaluate(program, {}, "static")
                self.assertEqual(str(error.exception), message)


if __name__ == "__main__":
    unittest.main()
