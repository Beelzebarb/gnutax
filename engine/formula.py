"""Formula DSL parser + safe evaluator.

Accepts strings like:
    "non_neg(line(23400) - line(23500))"
    "apply_brackets(line(26000), rates.federal.tax_brackets)"
    "max(0, line_23400 - line_23500)"          # legacy
    "@rates.federal.tax_brackets"               # legacy
    "rates.federal.basic_personal_amount(=16129)"  # generator annotation, stripped

Uses Python's `ast` module for parsing, then walks the tree against a strict
allow-list of node types. Only whitelisted function names + attribute paths
on the `rates` namespace are callable / accessible.
"""
from __future__ import annotations

import ast
import re
from typing import Any, Callable

# ----- legacy syntax pre-processor -----

_LINE_LEGACY = re.compile(r"\bline_(\d{2,5})\b")
_AT_RATES = re.compile(r"@rates\.")
_RESOLVED_ANNOTATION = re.compile(r"\(=\s*[^)]*\)")


def normalize_formula(text: str) -> str:
    """Convert legacy syntax to the canonical DSL form."""
    text = _LINE_LEGACY.sub(lambda m: f"line({m.group(1)})", text)
    text = _AT_RATES.sub("rates.", text)
    text = _RESOLVED_ANNOTATION.sub("", text)
    # JSON-style null → Python None (formulas with embedded JSON literals)
    text = re.sub(r"\bnull\b", "None", text)
    text = re.sub(r"\btrue\b", "True", text)
    text = re.sub(r"\bfalse\b", "False", text)
    return text.strip()


# ----- evaluator -----

class FormulaError(Exception):
    """Raised when a formula can't be parsed or executed."""


# Allowed function names; resolved at evaluation time from the supplied namespace
ALLOWED_CALLABLES = {
    "line", "slip_sum", "indexed", "filing", "state",
    "apply_brackets", "non_neg", "phase_out", "if_else",
    "min", "max", "abs", "round",
    "sum_section", "sum_lines", "sum_form_lines",
    "compute_via",
}


class _Evaluator(ast.NodeVisitor):
    def __init__(self, namespace: dict):
        self.ns = namespace

    def visit_Expression(self, node: ast.Expression) -> Any:
        return self.visit(node.body)

    # --- literals ---
    def visit_Constant(self, node: ast.Constant) -> Any:
        return node.value

    # --- names ---
    def visit_Name(self, node: ast.Name) -> Any:
        if node.id in self.ns:
            return self.ns[node.id]
        raise FormulaError(f"unknown name: {node.id!r}")

    # --- attribute access (only on known objects, e.g. rates.federal.tax_brackets) ---
    def visit_Attribute(self, node: ast.Attribute) -> Any:
        # Block dunder access to prevent sandbox-escape via __class__/__bases__/__subclasses__.
        if node.attr.startswith("_"):
            raise FormulaError(f"attribute access to {node.attr!r} not allowed (underscore)")
        target = self.visit(node.value)
        if isinstance(target, dict) and node.attr in target:
            return target[node.attr]
        # Only allow attribute access on dict-like rate namespaces, not arbitrary objects.
        # This blocks `''.join`-style climbing into Python builtins.
        if isinstance(target, dict):
            raise FormulaError(f"attribute {node.attr!r} not in rate dict")
        raise FormulaError(f"attribute access on {type(target).__name__} not allowed")

    def visit_Subscript(self, node: ast.Subscript) -> Any:
        target = self.visit(node.value)
        index = self.visit(node.slice)
        try:
            return target[index]
        except (KeyError, IndexError, TypeError) as e:
            raise FormulaError(f"subscript failed: {e}") from e

    # --- arithmetic ---
    def visit_BinOp(self, node: ast.BinOp) -> Any:
        l = self.visit(node.left)
        r = self.visit(node.right)
        op = node.op
        if isinstance(op, ast.Add):     return (l or 0) + (r or 0)
        if isinstance(op, ast.Sub):     return (l or 0) - (r or 0)
        if isinstance(op, ast.Mult):    return (l or 0) * (r or 0)
        if isinstance(op, ast.Div):
            if not r:
                return 0
            return l / r
        if isinstance(op, ast.FloorDiv):
            if not r:
                return 0
            return l // r
        if isinstance(op, ast.Mod):     return l % r
        if isinstance(op, ast.Pow):     return l ** r
        raise FormulaError(f"unsupported binop: {type(op).__name__}")

    def visit_UnaryOp(self, node: ast.UnaryOp) -> Any:
        v = self.visit(node.operand)
        op = node.op
        if isinstance(op, ast.USub):  return -(v or 0)
        if isinstance(op, ast.UAdd):  return +(v or 0)
        if isinstance(op, ast.Not):   return not v
        raise FormulaError(f"unsupported unary op: {type(op).__name__}")

    def visit_BoolOp(self, node: ast.BoolOp) -> Any:
        values = [self.visit(v) for v in node.values]
        if isinstance(node.op, ast.And):
            return all(values)
        if isinstance(node.op, ast.Or):
            return any(values)
        raise FormulaError("unsupported boolop")

    def visit_Compare(self, node: ast.Compare) -> Any:
        left = self.visit(node.left)
        for op, comparator in zip(node.ops, node.comparators):
            right = self.visit(comparator)
            if isinstance(op, ast.Lt):       result = left < right
            elif isinstance(op, ast.LtE):    result = left <= right
            elif isinstance(op, ast.Gt):     result = left > right
            elif isinstance(op, ast.GtE):    result = left >= right
            elif isinstance(op, ast.Eq):     result = left == right
            elif isinstance(op, ast.NotEq):  result = left != right
            else:
                raise FormulaError(f"unsupported compare: {type(op).__name__}")
            if not result:
                return False
            left = right
        return True

    def visit_IfExp(self, node: ast.IfExp) -> Any:
        if self.visit(node.test):
            return self.visit(node.body)
        return self.visit(node.orelse)

    def visit_List(self, node: ast.List) -> Any:
        return [self.visit(e) for e in node.elts]

    def visit_Tuple(self, node: ast.Tuple) -> Any:
        return tuple(self.visit(e) for e in node.elts)

    def visit_Dict(self, node: ast.Dict) -> Any:
        # Support dict literals (e.g. for inline bracket schedules in formulas).
        return {self.visit(k): self.visit(v) for k, v in zip(node.keys, node.values)}

    # --- function calls ---
    def visit_Call(self, node: ast.Call) -> Any:
        if isinstance(node.func, ast.Name):
            name = node.func.id
            if name not in ALLOWED_CALLABLES:
                raise FormulaError(f"function not allowed: {name!r}")
            fn = self.ns.get(name)
            if not callable(fn):
                raise FormulaError(f"function {name!r} not bound in namespace")
            args = [self.visit(a) for a in node.args]
            kwargs = {kw.arg: self.visit(kw.value) for kw in node.keywords}
            return fn(*args, **kwargs)
        raise FormulaError("only direct function-name calls supported")

    def generic_visit(self, node: ast.AST) -> Any:
        raise FormulaError(f"unsupported node: {type(node).__name__}")


def evaluate(text: str, namespace: dict) -> Any:
    """Parse and evaluate `text` against the given namespace.

    Returns numeric value (or raises FormulaError).
    """
    normalized = normalize_formula(text)
    try:
        tree = ast.parse(normalized, mode="eval")
    except SyntaxError as e:
        raise FormulaError(f"syntax error in {text!r}: {e}") from e
    evaluator = _Evaluator(namespace)
    return evaluator.visit(tree)


# ----- built-in primitive implementations -----


def apply_brackets(income, brackets):
    """Compute progressive tax. brackets = list of {lower, upper, rate}."""
    if income is None or income <= 0 or not brackets:
        return 0
    income = float(income)
    tax = 0.0
    for b in brackets:
        lower = b.get("lower", 0) or 0
        upper = b.get("upper")
        rate = b.get("rate", 0) or 0
        if income <= lower:
            break
        slice_top = upper if upper is not None else income
        taxable_in_bracket = min(income, slice_top) - lower
        if taxable_in_bracket > 0:
            tax += taxable_in_bracket * rate
    return round(tax, 2)


def non_neg(x):
    return max(0, x or 0)


def phase_out(amount, income, threshold, rate):
    """Reduce amount by rate * max(0, income - threshold), floored at 0."""
    income = income or 0
    if income <= threshold:
        return amount or 0
    reduction = (income - threshold) * (rate or 0)
    return max(0, (amount or 0) - reduction)


def if_else(cond, then_val, else_val):
    return then_val if cond else else_val
