"""Type checker for the core MiniLang expression forms.

Follow your attribute grammar: the environment `env` is the inherited
attribute (variable name -> type) and the returned type is the synthesised
attribute. Raise TypeCheckError(message) for type errors.
"""

from typing import Union

from .ast_nodes import BinOp, Bool, Call, FunDef, If, Let, Node, Not, Num, Var
from .errors import TypeCheckError

INT, BOOL, FUN = "int", "bool", "int -> int"
ARITHMETIC_OPERATORS = {"+", "-", "*", "/", "^"}
BOOLEAN_OPERATORS = {"and", "or", "xor"}
INTEGER_COMPARISON_OPERATORS = {
    "<",
    "<=",
}
EQUALITY_OPERATORS = {"==", "!="}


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

    if isinstance(node, FunDef):
        """
        A function definition binds an integer parameter while checking the body.
        It does not bind the function name in the body because MiniLang functions
        are not recursive. The body must be an integer, and the function is
        available in the rest expression with type int -> int.
        """
        body_env = env.copy()
        body_env[node.param] = INT

        """
        Check the type of the body of the function should be an integer 
        """
        body_type = type_of(node.body, body_env)
        if body_type != INT:
            raise TypeCheckError(
                f"function '{node.name}' body has type {body_type}, expected int"
            )

        """
        Check the type of the rest of the expression should be an integer
        """
        rest_env = env.copy()
        rest_env[node.name] = FUN
        return type_of(node.rest, rest_env)

    if isinstance(node, Call):
        if node.name not in env:
            raise TypeCheckError(f"undeclared function '{node.name}'")

        function_type = env[node.name]
        if function_type != FUN:
            raise TypeCheckError(
                f"'{node.name}' is not a function, got {function_type}"
            )

        argument_type = type_of(node.arg, env)
        if argument_type != INT:
            raise TypeCheckError(
                f"function '{node.name}' requires int argument, got {argument_type}"
            )
        return INT

    if isinstance(node, Not):
        """
        Extract the type of the expression inside the Not node and check if it is a boolean
        If not raise a TypeCheckError
        If it is a boolean, return BOOL
        """
        expr_type = type_of(node.expr, env)
        if expr_type != BOOL:
            raise TypeCheckError(
                f"operator 'not' requires bool operand, got {expr_type}"
            )
        return BOOL

    if isinstance(node, If):
        """
        Extract the type of the condition, then branch and else branch of the If node
        Check if the condition is a boolean, if not raise a TypeCheckError
        Check if the then branch and else branch have the same type, if not raise a TypeCheckError
        If all checks pass, return the type of the then branch (or else branch, since they are the same)
        """
        cond_type = type_of(node.cond, env)
        if cond_type != BOOL:
            """
            If Condition should be a boolean
            """
            raise TypeCheckError(f"if test requires bool, got {cond_type}")
        then_type = type_of(node.then_branch, env)
        else_type = type_of(node.else_branch, env)
        if then_type != else_type:
            raise TypeCheckError(
                f"if branches have mismatched types: {then_type} and {else_type}"
            )
        return then_type  ## Since then_type and else_type are the same, we can return either one

    if isinstance(node, BinOp):
        left_type = type_of(node.left, env)
        right_type = type_of(node.right, env)

        def check_types(
            expected_type: str, expected_type_format_str: str
        ) -> Union[str, None]:
            """
            If the left and right types are not the expected type, return TypeCheckError message
            If types matched return None
            """

            if left_type != expected_type or right_type != expected_type:
                return (
                    f"operator '{node.op}' requires {expected_type_format_str} operands, "
                    f"got {left_type} and {right_type}"
                )
            return None

        if node.op in BOOLEAN_OPERATORS:
            """
            If operator is a boolean operator, check if both left and right operands are of type BOOL
            """
            error_message = check_types(BOOL, "bool")
            if error_message:
                raise TypeCheckError(error_message)
            return BOOL

        if node.op in INTEGER_COMPARISON_OPERATORS:
            """
            If operator is an integer comparison operator, check if both left and right operands are of type INT
            """
            error_message = check_types(INT, "int")
            if error_message:
                raise TypeCheckError(error_message)
            return BOOL

        if node.op in EQUALITY_OPERATORS:
            """
            If it's an equality operator, 
            Either both operands should be of type INT or both should be of type BOOL
            """
            valid_types = (left_type == INT and right_type == INT) or (
                left_type == BOOL and right_type == BOOL
            )
            if not valid_types:
                raise TypeCheckError(
                    f"operator '{node.op}' requires int or bool operands, "
                    f"got {left_type} and {right_type}"
                )
            return BOOL

        if node.op in ARITHMETIC_OPERATORS:
            """
            If operator is an arithmetic operator, check if both left and right operands are of type INT
            """
            error_message = check_types(INT, "int")
            if error_message:
                raise TypeCheckError(error_message)
            return INT

        """
        If none of the operators are matched, raise a TypeCheckError for unsupported operator
        """
        raise TypeCheckError(f"unsupported operator '{node.op}'")

    """
    If none of the types are matched, raise a TypeCheckError for unsupported expression
    """
    raise TypeCheckError(f"unsupported expression '{type(node).__name__}'")


def check(node: Node) -> str:
    return type_of(node, {})
