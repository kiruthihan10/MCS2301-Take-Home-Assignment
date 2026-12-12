"""Type checker for MiniLang (Task 3) - TO BE WRITTEN.

Follow your attribute grammar: the environment `env` is the inherited
attribute (variable name -> type) and the returned type is the synthesised
attribute. Raise TypeCheckError(message) for type errors.
"""
from typing import Dict

from .ast_nodes import (BinOp, Bool, Call, FunDef, If, Let, Max, Neg, Not,
                        Node, Num, Var)
from .errors import TypeCheckError

INT, BOOL, FUN = "int", "bool", "int -> int"


def type_of(node: Node, env: Dict[str, str]) -> str:
    if isinstance(node, Num):
        return INT
    if isinstance(node, Bool):
        return BOOL
    if isinstance(node, Var):
        if node.name not in env:
            raise TypeCheckError(f"unbound variable '{node.name}'")
        return env[node.name]
    if isinstance(node, Let):
        value_type = type_of(node.value, env)
        body_env = env.copy()
        body_env[node.name] = value_type
        return type_of(node.body, body_env)
    if isinstance(node, FunDef):
        function_env = env.copy()
        function_env[node.param] = INT
        body_type = type_of(node.body, function_env)
        if body_type != INT:
            raise TypeCheckError("function body must have type int")
        rest_env = env.copy()
        rest_env[node.name] = FUN
        return type_of(node.rest, rest_env)
    if isinstance(node, Call):
        if node.name not in env:
            raise TypeCheckError(f"undefined function '{node.name}'")
        if env[node.name] != FUN:
            raise TypeCheckError(f"'{node.name}' is not a function")
        if type_of(node.arg, env) != INT:
            raise TypeCheckError("function argument must have type int")
        return INT
    if isinstance(node, If):
        if type_of(node.cond, env) != BOOL:
            raise TypeCheckError("if condition must have type bool")
        then_type = type_of(node.then_branch, env)
        else_type = type_of(node.else_branch, env)
        if then_type != else_type:
            raise TypeCheckError("if branches must have the same type")
        return then_type
    if isinstance(node, Neg):
        if type_of(node.expr, env) != INT:
            raise TypeCheckError("unary minus requires an integer")
        return INT
    if isinstance(node, Not):
        if type_of(node.expr, env) != BOOL:
            raise TypeCheckError("not requires a boolean")
        return BOOL
    if isinstance(node, Max):
        if type_of(node.left, env) != INT or type_of(node.right, env) != INT:
            raise TypeCheckError("max requires integers")
        return INT
    if isinstance(node, BinOp):
        left_type = type_of(node.left, env)

        if node.op in ("and", "or", "xor"):
            if left_type != BOOL:
                raise TypeCheckError(f"{node.op} requires booleans")
            if type_of(node.right, env) != BOOL:
                raise TypeCheckError(f"{node.op} requires booleans")
            return BOOL

        right_type = type_of(node.right, env)
        if node.op in ("<", "<=", "==", "!="):
            if node.op in ("<", "<="):
                if left_type != INT or right_type != INT:
                    raise TypeCheckError(f"{node.op} requires integers")
            elif left_type != right_type or left_type not in (INT, BOOL):
                raise TypeCheckError(f"{node.op} requires operands of the same type")
            return BOOL

        if left_type != INT or right_type != INT:
            raise TypeCheckError(f"{node.op} requires integers")
        return INT

    raise TypeCheckError(f"unsupported expression '{type(node).__name__}'")


def check(node: Node) -> str:
    return type_of(node, {})
