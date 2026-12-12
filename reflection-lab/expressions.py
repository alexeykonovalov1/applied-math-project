"""Small real-valued math grammar. No Python evaluation, attributes, or variables beyond x."""

import ast
import math
import operator
import re
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

FUNCTIONS = {
    name: getattr(math, name)
    for name in (
        "sin",
        "cos",
        "tan",
        "asin",
        "acos",
        "atan",
        "sinh",
        "cosh",
        "tanh",
        "sqrt",
        "exp",
        "log",
        "log10",
        "log2",
        "floor",
        "ceil",
        "cbrt",
    )
}
FUNCTIONS.update(ln=math.log, abs=abs)
CONSTANTS = {"pi": math.pi, "e": math.e, "tau": math.tau}
OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
}
TOKEN = re.compile(r"(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?|[a-z]+\d*|\*\*|[+*/^()\-]|\s+")
VERTICAL = re.compile(r"^x\s*=\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)$")


class InputError(ValueError):
    def __init__(self, field, message):
        super().__init__(message)
        self.field = field


def _normalize(expr):
    expr = (
        expr.lower()
        .strip()
        .translate(
            str.maketrans(
                {"−": "-", "×": "*", "·": "*", "÷": "/", "π": "pi", "²": "^2", "³": "^3", "⁴": "^4"}
            )
        )
    )
    if not expr:
        raise ValueError("Enter a function of x or a constant.")
    if len(expr) > 160:
        raise ValueError("Use up to 160 characters.")
    last, parts = "", []
    while expr:
        token = TOKEN.match(expr)
        if not token:
            raise ValueError(f"Unexpected character “{expr[0]}”. Use +, −, *, / and ^.")
        item = token.group()
        expr = expr[token.end() :]
        if item.isspace():
            continue
        if item == "^":
            item = "**"
        # Allow 2x, 2sin(x), pi(x+1), and (x+1)(x-1).
        factor = last and (last in (")", "x") or last in CONSTANTS or last[0] in "0123456789.")
        if factor and (item == "(" or item[0].isalpha()):
            parts.append("*")
        parts.append(item)
        last = item
    return " ".join(parts)


# Each entry gives the outer function's first and second derivatives in
# terms of its argument z and value w. Apply the chain rule once per node.
DERIVATIVES = {
    "sin": lambda z, w: (math.cos(z), -w),
    "cos": lambda z, w: (-math.sin(z), -w),
    "tan": lambda z, w: (1 + w * w, 2 * w * (1 + w * w)),
    "asin": lambda z, w: (1 / math.sqrt(1 - z * z), z / (1 - z * z) ** 1.5),
    "acos": lambda z, w: (-1 / math.sqrt(1 - z * z), -z / (1 - z * z) ** 1.5),
    "atan": lambda z, w: (1 / (1 + z * z), -2 * z / (1 + z * z) ** 2),
    "sinh": lambda z, w: (math.cosh(z), w),
    "cosh": lambda z, w: (math.sinh(z), w),
    "tanh": lambda z, w: (1 - w * w, -2 * w * (1 - w * w)),
    "sqrt": lambda z, w: (0.5 / w, -0.25 / (z * w)),
    "cbrt": lambda z, w: (1 / (3 * w * w), -2 / (9 * w**5)),
    "exp": lambda z, w: (w, w),
    "log": lambda z, w: (1 / z, -1 / (z * z)),
    "log2": lambda z, w: (1 / (z * math.log(2)), -1 / (z * z * math.log(2))),
    "log10": lambda z, w: (1 / (z * math.log(10)), -1 / (z * z * math.log(10))),
    "abs": lambda z, w: (z / w, 0),
}


@dataclass
class Jet:
    """Scalar value and two derivatives, propagated through the allowed AST."""

    value: float
    first: float = 0.0
    second: float = 0.0

    def chain(self, value, first, second):
        return Jet(value, first * self.first, second * self.first**2 + first * self.second)

    def __neg__(self):
        return Jet(-self.value, -self.first, -self.second)

    def __add__(self, other):
        return Jet(self.value + other.value, self.first + other.first, self.second + other.second)

    def __sub__(self, other):
        return self + (-other)

    def __mul__(self, other):
        return Jet(
            self.value * other.value,
            self.first * other.value + self.value * other.first,
            self.second * other.value + 2 * self.first * other.first + self.value * other.second,
        )

    def __truediv__(self, other):
        v = 1 / other.value
        return self * other.chain(v, -v * v, 2 * v**3)

    def __pow__(self, other):
        z, p = self.value, other.value
        if other.first or other.second:
            return _call("exp", other * _call("log", self))
        if p == 0:
            return Jet(1.0)
        if p == 1:
            return self
        return self.chain(math.pow(z, p), p * math.pow(z, p - 1), p * (p - 1) * math.pow(z, p - 2))


def _call(name, arg):
    if isinstance(arg, Jet):
        value = FUNCTIONS[name](arg.value)
        if name in ("floor", "ceil"):
            if value == arg.value:
                raise ValueError("Step boundary")
            return Jet(value)
        return arg.chain(value, *DERIVATIVES[name](arg.value, value))
    return getattr(np, {"asin": "arcsin", "acos": "arccos", "atan": "arctan"}.get(name, name))(arg)


def _polynomial(op, a, b):
    """Conservative coefficient arithmetic, ascending powers, degree at most two."""
    if a is None or b is None:
        return None
    poly = np.polynomial.polynomial
    if op is ast.Add:
        result = poly.polyadd(a, b)
    elif op is ast.Sub:
        result = poly.polysub(a, b)
    elif op is ast.Mult:
        result = poly.polymul(a, b)
    elif op is ast.Div and len(b) == 1 and b[0]:
        result = a / b[0]
    elif op is ast.Pow and len(b) == 1 and b[0] in (0, 1, 2):
        result = poly.polypow(a, int(b[0]))
    else:
        return None
    if len(result) <= 3 and np.all(np.abs(result) <= 1e100):
        return poly.polytrim(result)
    return None


def _constant(value):
    value = float(value)
    if not abs(value) <= 1e100:
        raise ValueError("Use finite constants within ±10¹⁰⁰.")
    return (lambda x: Jet(value) if isinstance(x, Jet) else np.float64(value)), np.array([value])


def _compile(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return _constant(node.value)
    if isinstance(node, ast.Name):
        if node.id == "x":
            return (lambda x: x), np.array([0.0, 1.0])
        if node.id in CONSTANTS:
            return _constant(CONSTANTS[node.id])
        if node.id in FUNCTIONS:
            raise ValueError(f"Use parentheses, for example {node.id}(x).")
        raise ValueError(f"Unknown name “{node.id}”. Use x as the variable.")
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        fn, poly = _compile(node.operand)
        if isinstance(node.op, ast.UAdd):
            return fn, poly
        return (lambda x: -fn(x)), None if poly is None else -poly
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left, a = _compile(node.left)
        right, b = _compile(node.right)
        op = OPS[type(node.op)]
        if isinstance(node.op, ast.Pow) and b is not None and len(b) == 1 and abs(b[0]) > 1024:
            raise ValueError("Use exponents between −1024 and 1024.")

        def fn(x):
            return op(left(x), right(x))

        poly = _polynomial(type(node.op), a, b)
    elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        name = node.func.id
        if name not in FUNCTIONS:
            raise ValueError(f"Unknown function “{name}”. Check the function guide.")
        if len(node.args) != 1 or node.keywords:
            raise ValueError(f"Supply one argument, for example {name}(x).")
        arg, _ = _compile(node.args[0])

        def fn(x):
            return _call("log" if name == "ln" else name, arg(x))

        poly = None
    else:
        raise ValueError("Use a real expression in x, such as sin(x) + x^2.")
    # Fold only x-free subtrees, using floating point even for integer powers.
    if not any(isinstance(n, ast.Name) and n.id == "x" for n in ast.walk(node)):
        return _constant(fn(np.float64(0)))
    return fn, poly


@dataclass
class Expression:
    fn: Callable
    polynomial: np.ndarray | None

    def __call__(self, x):
        with np.errstate(all="ignore"):
            if np.isscalar(x):
                y = float(self.fn(np.float64(x)))
                return y if abs(y) <= 1e100 else math.nan
            x = np.asarray(x, dtype=float)
            y = np.broadcast_to(self.fn(x), x.shape)
            return np.where(np.abs(y) <= 1e100, y, np.nan)

    def derivatives(self, x):
        try:
            jet = self.fn(Jet(float(x), 1.0))
            return jet.first, jet.second
        except (ArithmeticError, ValueError):
            return math.nan, math.nan


def parse(text, field):
    try:
        tree = ast.parse(_normalize(text), mode="eval")
        if len(list(ast.walk(tree))) > 125:
            raise ValueError("Simplify the expression before plotting.")
        with np.errstate(all="ignore"):
            return Expression(*_compile(tree.body))
    except (SyntaxError, RecursionError, ArithmeticError):
        raise InputError(field, "Check the parentheses and operators. Try x^2 or sin(x).") from None
    except ValueError as exc:
        raise InputError(field, str(exc)) from None
