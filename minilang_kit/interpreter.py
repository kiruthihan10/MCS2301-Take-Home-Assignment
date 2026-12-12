"""Interpreter for MiniLang.

Integer division rounds toward zero, so (0 - 7) / 2 is -3. A negative
exponent in ^ is a run-time error.
"""
from dataclasses import dataclass
from typing import Optional

from .ast_nodes import BinOp, Bool, Call, FunDef, If, Let, Max, Neg, Node, Not, Num, Var
from .errors import RuntimeErrorML


@dataclass
class _Function:  #stores information about te function
    param: str
    body: Node
    defining_env: Optional[dict]


def _integer(value, context: str) -> int:  
    """Checks whether a value is an integer. Rejects Boolean values and other data types."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise RuntimeErrorML(f"{context} requires integers")
    return value


def _boolean(value, context: str) -> bool: 
    """Checks whether a value is Boolean (true or false)."""
    if not isinstance(value, bool):
        raise RuntimeErrorML(f"{context} requires booleans")
    return value


def evaluate(node: Node, env: dict, scope: str): 
    
    """	The main interpreter function. Evaluates AST nodes, performs calculations, handles variables, functions, conditions and scoping."""

    if scope not in ("static", "dynamic"):
        raise RuntimeErrorML(f"unknown scope '{scope}'")

    if isinstance(node, Num):
        return _integer(node.value, "integer literal")
    if isinstance(node, Bool):
        return _boolean(node.value, "boolean literal")
    if isinstance(node, Var):
        if node.name not in env:
            raise RuntimeErrorML(f"unbound variable '{node.name}'")
        return env[node.name]
    if isinstance(node, Let):
        value = evaluate(node.value, env, scope)
        body_env = env.copy()
        body_env[node.name] = value
        return evaluate(node.body, body_env, scope)
    if isinstance(node, FunDef):
        # The function's own binding is included so recursive calls work.
        function_env = env.copy()
        function = _Function(
            node.param, node.body, function_env if scope == "static" else None
        )
        function_env[node.name] = function
        return evaluate(node.rest, function_env, scope)
    if isinstance(node, Call):
        if node.name not in env:
            raise RuntimeErrorML(f"undefined function '{node.name}'")
        function = env[node.name]
        if not isinstance(function, _Function):
            raise RuntimeErrorML(f"'{node.name}' is not a function")

        argument = evaluate(node.arg, env, scope)
        call_env = (function.defining_env.copy()
                    if scope == "static" else env.copy())
        call_env[function.param] = argument
        return evaluate(function.body, call_env, scope)
    if isinstance(node, If):
        condition = _boolean(evaluate(node.cond, env, scope), "if condition")
        branch = node.then_branch if condition else node.else_branch
        return evaluate(branch, env, scope)
    if isinstance(node, Not):
        return not _boolean(evaluate(node.expr, env, scope), "not")
    if isinstance(node, Neg):
        return -_integer(evaluate(node.expr, env, scope), "unary minus")
    if isinstance(node, Max):
        left = _integer(evaluate(node.left, env, scope), "max")
        right = _integer(evaluate(node.right, env, scope), "max")
        return max(left, right)
    if isinstance(node, BinOp):
        left = evaluate(node.left, env, scope)
        if node.op == "and":
            left = _boolean(left, "and")
            return left and _boolean(evaluate(node.right, env, scope), "and")
        if node.op == "or":
            left = _boolean(left, "or")
            return left or _boolean(evaluate(node.right, env, scope), "or")
        right = evaluate(node.right, env, scope)

        if node.op == "xor":
            return (_boolean(left, "xor") != _boolean(right, "xor"))
        if node.op in ("<", "<="):
            left = _integer(left, node.op)
            right = _integer(right, node.op)
            return left < right if node.op == "<" else left <= right
        if node.op in ("==", "!="):
            left_is_int = isinstance(left, int) and not isinstance(left, bool)
            right_is_int = isinstance(right, int) and not isinstance(right, bool)
            if not ((left_is_int and right_is_int) or
                    (isinstance(left, bool) and isinstance(right, bool))):
                raise RuntimeErrorML(f"{node.op} requires operands of the same type")
            result = left == right
            return result if node.op == "==" else not result

        left = _integer(left, node.op)
        right = _integer(right, node.op)
        if node.op == "+":
            return left + right
        if node.op == "-":
            return left - right
        if node.op == "*":
            return left * right
        if node.op == "/":
            if right == 0:
                raise RuntimeErrorML("division by zero")
            quotient = abs(left) // abs(right)
            return -quotient if (left < 0) != (right < 0) else quotient
        if node.op == "%":
            if right == 0:
                raise RuntimeErrorML("modulo by zero")
            quotient = abs(left) // abs(right)
            quotient = -quotient if (left < 0) != (right < 0) else quotient
            return left - quotient * right
        if node.op == "^":
            if right < 0:
                raise RuntimeErrorML("negative exponent")
            return left ** right
        raise RuntimeErrorML(f"unknown operator '{node.op}'")

    raise RuntimeErrorML(f"unsupported expression '{type(node).__name__}'")


def format_value(value) -> str:
    """Print values as required: 7, true or false."""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)
