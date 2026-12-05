"""Type checker for the core MiniLang expression forms.

Follow your attribute grammar: the environment `env` is the inherited
attribute (variable name -> type) and the returned type is the synthesised
attribute. Raise TypeCheckError(message) for type errors.
"""

from .ast_nodes import BinOp, Bool, Let, Node, Num, Var
from .errors import TypeCheckError

INT, BOOL, FUN = "int", "bool", "int -> int"
ARITHMETIC_OPERATORS = {"+", "-", "*", "/", "^"}


def type_of(node: Node, env: dict[str, str]) -> str:
    """
    Check the type of a node sequentially one by one

    Args:
        node (Node) : Node we are checking the type of
        env (dict[str, str]): environment of variables to validate if the variable node represent is available or not. stores the variable name and its type
    """

    if isinstance(node, Num):
        return INT

    if isinstance(node, Bool):
        return BOOL

    if isinstance(node, Var):
        """
        If it is a variable then get the type value of the variable in env
        """
        return node.get_type_from_env(env)

    if isinstance(node, Let):
        """
        1. Get the type of the value of the variable in env
        2. Create a new environment for the body of the let expression
        3. Add the variable name and its type to the new environment
        4. Return the type of the body of the let expression with the new environment
        """
        value_type = type_of(node.value, env)
        body_env = env.copy()
        body_env[node.name] = value_type
        return type_of(node.body, body_env)

    if isinstance(node, BinOp):
        """
        Check if the operator is in the arithmetic operators set, if not raise a TypeCheckError
        """
        if node.op not in ARITHMETIC_OPERATORS:
            raise TypeCheckError(f"unsupported operator '{node.op}'")

        """
        Get the Left Operand Type and Right Operand Type
        Check if both operands are type INT, if not raise a TypeCheckError
        If all good, return INT
        """
        left_type = type_of(node.left, env)
        right_type = type_of(node.right, env)
        if left_type != INT or right_type != INT:
            raise TypeCheckError(
                f"operator '{node.op}' requires int operands, "
                f"got {left_type} and {right_type}"
            )
        return INT

    """
    If none of the types are matched, raise a TypeCheckError for unsupported expression
    """
    raise TypeCheckError(f"unsupported expression '{type(node).__name__}'")


def check(node: Node) -> str:
    return type_of(node, {})
