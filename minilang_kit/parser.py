"""Recursive-descent parser for MiniLang (Task 2) - TO BE WRITTEN.

The helper methods below handle the token stream and produce parse errors
in the required format. Write one parse_... method per nonterminal of your
grammar (grammar.ebnf), and rewrite left-recursive rules as loops
(left-associative) or right recursion (right-associative).
"""

from typing import Union

from .ast_nodes import BinOp, Bool, Call, FunDef, If, Let, Node, Not, Num, Var
from .errors import ParseError
from .lexer import Token, tokenize


class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    # ---- helpers ----

    def peek(self) -> Token:
        return self.tokens[self.pos]

    def advance(self) -> Token:
        tok = self.tokens[self.pos]
        if tok.kind != "EOF":
            self.pos += 1
        return tok

    def check(self, kind: str, value: Union[str, None] = None) -> bool:
        """
        Return whether the next token matches the given kind and value.
        If value is None, only the kind is checked.
        """
        tok = self.peek()
        return tok.kind == kind and (value is None or tok.value == value)

    def match(self, kind: str, value: Union[str, None] = None) -> bool:
        """Consume the next token if it matches; return whether it did."""
        if self.check(kind, value):
            self.advance()
            return True
        return False

    def expect(self, kind: str, value: Union[str, None] = None) -> Token:
        """Consume the next token, or raise a parse error at its position."""
        if self.check(kind, value):
            return self.advance()
        tok = self.peek()
        wanted = (
            value
            if value is not None
            else {
                "IDENT": "identifier",
                "INT": "integer",
            }.get(kind, kind.lower())
        )
        raise ParseError(tok.line, tok.col, wanted)

    # ---- grammar ----

    def parse_program(self) -> Node:
        node = self.parse_expr()
        self.expect("EOF")  # the whole input must be one expression
        return node

    def parse_expr(self) -> Node:
        """
        check the first token to decide which kind of expression to parse.
        The grammar is left-factored so that the first token of each alternative
        is unique. If the first token is not recognised, raise a parse error.
        """
        if self.check("KEYWORD", "let"):
            if (
                self.pos + 1 < len(self.tokens)
                and self.tokens[self.pos + 1].value == "fun"
            ):
                return self.parse_fun_expr()
            return self.parse_let_expr()
        if self.check("KEYWORD", "if"):
            return self.parse_if_expr()
        return self.parse_or_expr()

    def parse_let_expr(self) -> Let:
        """
        Parse a let expression of the form:
            let <name> = <value> in <body>
        """
        self.expect("KEYWORD", "let")
        name = self.expect("IDENT").value
        self.expect("OP", "=")
        value = self.parse_expr()
        self.expect("KEYWORD", "in")
        body = self.parse_expr()
        return Let(name, value, body)

    def parse_fun_expr(self) -> FunDef:
        """
        Parse a function definition of the form:
            let fun <name> (<param>) = <body> in <rest>
        """
        self.expect("KEYWORD", "let")
        self.expect("KEYWORD", "fun")
        name = self.expect("IDENT").value
        self.expect("OP", "(")
        param = self.expect("IDENT").value
        self.expect("OP", ")")
        self.expect("OP", "=")
        body = self.parse_expr()
        self.expect("KEYWORD", "in")
        rest = self.parse_expr()
        return FunDef(name, param, body, rest)

    def parse_if_expr(self) -> Node:
        """
        Parse an if expression of the form:
            if <cond> then <then_branch> else <else_branch>
        """
        self.expect("KEYWORD", "if")
        cond = self.parse_expr()
        self.expect("KEYWORD", "then")
        then_branch = self.parse_expr()
        self.expect("KEYWORD", "else")
        else_branch = self.parse_expr()
        return If(cond, then_branch, else_branch)

    def parse_or_expr(self) -> Node:
        """
        Parse an expression with 'or' operators, which are left-associative.
            <xor_expr> ('or' <xor_expr>)*
        """
        node = self.parse_xor_expr()
        while self.match("KEYWORD", "or"):
            node = BinOp("or", node, self.parse_xor_expr())
        return node

    def parse_xor_expr(self) -> Node:
        """
        Parse an expression with 'xor' operators, which are left-associative.
            <and_expr> ('xor' <and_expr>)*
        """
        node = self.parse_and_expr()
        while self.match("KEYWORD", "xor"):
            node = BinOp("xor", node, self.parse_and_expr())
        return node

    def parse_and_expr(self) -> Node:
        """
        Parse an expression with 'and' operators, which are left-associative.
            <not_expr> ('and' <not_expr>)*
        """
        node = self.parse_not_expr()
        while self.match("KEYWORD", "and"):
            node = BinOp("and", node, self.parse_not_expr())
        return node

    def parse_not_expr(self) -> Node:
        """
        Parse an expression with a 'not' operator, which is right-associative.
            'not' <not_expr> | <comparison_expr>
        """
        if self.match("KEYWORD", "not"):
            return Not(self.parse_not_expr())
        return self.parse_comparison_expr()

    def parse_comparison_expr(self) -> Node:
        """
        Parse an expression with comparison operators, which are non-associative.
            <additive_expr> (('<' | '==' | '<=' | '!=') <additive_expr>)?
        """
        node = self.parse_additive_expr()
        if self.check("OP") and self.peek().value in ("<", "==", "<=", "!="):
            op = self.advance().value
            node = BinOp(op, node, self.parse_additive_expr())
        return node

    def parse_additive_expr(self) -> Node:
        """
        Parse an expression with additive operators, which are left-associative.
            <multiplicative_expr> (('+' | '-') <multiplicative_expr>)*
        """
        node = self.parse_multiplicative_expr()
        while self.check("OP") and self.peek().value in ("+", "-"):
            op = self.advance().value
            node = BinOp(op, node, self.parse_multiplicative_expr())
        return node

    def parse_multiplicative_expr(self) -> Node:
        """
        Parse an expression with multiplicative operators, which are left-associative.
            <power_expr> (('*' | '/') <power_expr>)*
        """
        node = self.parse_power_expr()
        while self.check("OP") and self.peek().value in ("*", "/"):
            op = self.advance().value
            node = BinOp(op, node, self.parse_power_expr())
        return node

    def parse_power_expr(self) -> Node:
        """
        Parse an expression with power operators, which are right-associative.
            <factor> ('^' <factor>)*
        """
        node = self.parse_factor()
        while self.match("OP", "^"):
            node = BinOp("^", node, self.parse_factor())
        return node

    def parse_factor(self) -> Node:
        """
        Parse a factor, which can be a number, boolean, variable, or parenthesized expression.
        """
        if self.check("INT"):
            return Num(int(self.advance().value))
        if self.match("KEYWORD", "true"):
            return Bool(True)
        if self.match("KEYWORD", "false"):
            return Bool(False)
        if self.check("IDENT"):
            name = self.advance().value
            if self.match("OP", "("):
                arg = self.parse_expr()
                self.expect("OP", ")")
                return Call(name, arg)
            return Var(name)
        if self.match("OP", "("):
            node = self.parse_expr()
            self.expect("OP", ")")
            return node
        tok = self.peek()
        raise ParseError(tok.line, tok.col, "an expression")


def parse(source: str) -> Node:
    return Parser(tokenize(source)).parse_program()
