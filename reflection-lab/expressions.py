"""Small real-valued math grammar. No Python evaluation, attributes, or variables beyond x."""
import ast
import math
import operator
import re

FUNCTIONS = {name: getattr(math, name) for name in (
    "sin", "cos", "tan", "asin", "acos", "atan", "sinh", "cosh", "tanh",
    "sqrt", "exp", "log", "log10", "log2", "floor", "ceil", "cbrt"
)}
FUNCTIONS.update(ln=math.log, abs=abs)
CONSTANTS = {"pi": math.pi, "e": math.e, "tau": math.tau}
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: math.pow}
TOKEN = re.compile(r"(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?|[a-z]+\d*|\*\*|[+*/^()\-]|\s+")
VERTICAL = re.compile(r"^x\s*=\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)$")


class InputError(ValueError):
    def __init__(self, field, message):
        super().__init__(message)
        self.field = field


def _normalize(expr):
    expr = expr.lower().strip().translate(str.maketrans({
        "−": "-", "×": "*", "·": "*", "÷": "/", "π": "pi", "²": "^2", "³": "^3", "⁴": "^4"
    }))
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
        expr = expr[token.end():]
        if item.isspace():
            continue
        if item == "^":
            item = "**"
        # Allow 2x, 2sin(x), pi(x+1), and (x+1)(x-1).
        if last and (last == ")" or last in CONSTANTS or last == "x" or last[0] in "0123456789."):
            if item == "(" or item[0].isalpha():
                parts.append("*")
        parts.append(item)
        last = item
    return " ".join(parts)


def _compile(node):
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        val = float(node.value)
        if not math.isfinite(val):
            raise ValueError("Use finite constants.")
        return lambda x: val
    if isinstance(node, ast.Name):
        if node.id == "x":
            return lambda x: x
        if node.id in CONSTANTS:
            return lambda x: CONSTANTS[node.id]
        if node.id in FUNCTIONS:
            raise ValueError(f"Use parentheses, for example {node.id}(x).")
        raise ValueError(f"Unknown name “{node.id}”. Use x as the variable.")
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        left, right, op = _compile(node.left), _compile(node.right), OPS[type(node.op)]
        return lambda x: op(left(x), right(x))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        fn = _compile(node.operand)
        return fn if isinstance(node.op, ast.UAdd) else lambda x: -fn(x)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        fn = FUNCTIONS.get(node.func.id)
        if fn is None:
            raise ValueError(f"Unknown function “{node.func.id}”. Check the function guide.")
        if len(node.args) != 1 or node.keywords:
            raise ValueError(f"Supply one argument, for example {node.func.id}(x).")
        arg = _compile(node.args[0])
        return lambda x: fn(arg(x))
    raise ValueError("Use a real expression in x, such as sin(x) + x^2.")


def parse(text, field):
    try:
        expr = _normalize(text)
        tree = ast.parse(expr, mode="eval")
        if len(list(ast.walk(tree))) > 125:
            raise ValueError("Simplify the expression before plotting.")
        fn = _compile(tree.body)
    except (SyntaxError, RecursionError, OverflowError):
        raise InputError(field, "Check the parentheses and operators. Try x^2 or sin(x).") from None
    except ValueError as exc:
        raise InputError(field, str(exc)) from None

    def evaluate(x):
        try:
            y = float(fn(float(x)))
            return y if abs(y) <= 1e100 else math.nan
        except (ValueError, ArithmeticError):
            return math.nan
    return evaluate
