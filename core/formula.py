"""Parse and trace mathematical expressions and implicit equations.

This module validates restricted mathematical syntax without executing arbitrary
Python code, evaluates formulas, and converts their curves into cells for the
editor using an automatic or custom domain.

This part was largely vibe-coded with AI assistance.
"""

import ast
import math
import operator
import io
import tokenize


FUNCTIONS = {
    "abs": abs,
    "cos": math.cos,
    "exp": math.exp,
    "log": math.log,
    "sin": math.sin,
    "sqrt": math.sqrt,
    "tan": math.tan,
}

BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
}

UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


class Formula:
    def __init__(self, expression: str):
        normalized = expression.strip().replace("^", "**").lower()
        self.is_equation = "=" in normalized
        if self.is_equation:
            if normalized.count("=") != 1:
                raise ValueError("Use one equals sign, for example x^2 + y^2 = 25.")
            left, right = normalized.split("=")
            if not left.strip() or not right.strip():
                raise ValueError("Enter both sides of the equation.")
            normalized = f"({left}) - ({right})"
        if not normalized:
            raise ValueError("Enter a formula.")
        if len(normalized) > 200:
            raise ValueError("Formula is too long.")

        try:
            tokens = [token for token in tokenize.generate_tokens(io.StringIO(normalized).readline)
                      if token.type not in (tokenize.NEWLINE, tokenize.ENDMARKER)]
        except (tokenize.TokenError, IndentationError) as error:
            raise ValueError("Invalid formula syntax.") from error
        parts = []
        previous = None
        for token in tokens:
            if previous is not None:
                ends_value = previous.type == tokenize.NUMBER or previous.string in ("x", "y", "pi", "e", ")")
                starts_value = token.type in (tokenize.NUMBER, tokenize.NAME) or token.string == "("
                if ends_value and starts_value:
                    parts.append("*")
            parts.append(token.string)
            previous = token
        normalized = " ".join(parts)

        try:
            tree = ast.parse(normalized, mode="eval")
        except SyntaxError as error:
            raise ValueError(
                "Invalid formula syntax. Use operators such as +, -, *, / and **."
            ) from error
        if sum(1 for _ in ast.walk(tree)) > 60:
            raise ValueError("Formula is too complex.")

        self.expression = normalized
        self.body = tree.body
        self._validate(self.body)

    def _validate(self, node):
        if isinstance(node, ast.Constant):
            if type(node.value) not in (int, float):
                raise ValueError("Only numeric constants are allowed.")
            try:
                valid = math.isfinite(float(node.value))
            except OverflowError:
                valid = False
            if not valid:
                raise ValueError("Numeric constants must be finite.")
        elif isinstance(node, ast.Name):
            if node.id not in ("x", "y", "pi", "e"):
                raise ValueError(f"Unknown symbol: {node.id}")
        elif isinstance(node, ast.BinOp) and type(node.op) in BINARY_OPERATORS:
            self._validate(node.left)
            self._validate(node.right)
        elif isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPERATORS:
            self._validate(node.operand)
        elif isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS:
                raise ValueError("That function is not allowed.")
            if node.keywords or len(node.args) != 1:
                raise ValueError("Functions require one argument.")
            self._validate(node.args[0])
        else:
            raise ValueError("That formula contains unsupported syntax.")

    def evaluate(self, x: float, y: float = 0.0) -> float:
        try:
            result = self._evaluate_node(self.body, float(x), float(y))
        except (ArithmeticError, TypeError) as error:
            raise ValueError("The formula could not be evaluated.") from error
        if isinstance(result, bool) or not isinstance(result, (int, float)):
            raise ValueError("The formula must produce a number.")

        value = float(result)
        if not math.isfinite(value):
            raise ValueError("The formula produced a value outside its limits.")
        return value

    def _evaluate_node(self, node: ast.AST, x: float, y: float):
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
                raise ValueError("Only numeric constants are allowed.")
            return node.value

        if isinstance(node, ast.Name):
            if node.id == "x":
                return x
            if node.id == "y":
                return y
            if node.id == "pi":
                return math.pi
            if node.id in ("e",):
                return math.e
            raise ValueError(f"Unknown symbol: {node.id}")

        if isinstance(node, ast.BinOp) and type(node.op) in BINARY_OPERATORS:
            left = float(self._evaluate_node(node.left, x, y))
            right = float(self._evaluate_node(node.right, x, y))
            if abs(left) > 1e100 or abs(right) > 1e100:
                raise ValueError("The formula uses values outside its limits.")
            try:
                return BINARY_OPERATORS[type(node.op)](left, right)
            except (ArithmeticError, ValueError, TypeError) as error:
                raise ValueError("The formula could not be evaluated.") from error

        if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPERATORS:
            return UNARY_OPERATORS[type(node.op)](float(self._evaluate_node(node.operand, x, y)))

        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in FUNCTIONS:
                raise ValueError("That function is not allowed.")
            if node.keywords or len(node.args) != 1:
                raise ValueError("Functions require one argument.")

            argument = float(self._evaluate_node(node.args[0], x, y))
            try:
                return FUNCTIONS[node.func.id](argument)
            except (ArithmeticError, ValueError, TypeError) as error:
                raise ValueError("The formula could not be evaluated.") from error

        raise ValueError("That formula contains unsupported syntax.")


def _line_points(start: tuple[int, int], end: tuple[int, int]):
    x0, y0 = start
    x1, y1 = end
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    error = dx + dy

    while True:
        yield x0, y0
        if x0 == x1 and y0 == y1:
            return
        doubled = 2 * error
        if doubled >= dy:
            error += dy
            x0 += sx
        if doubled <= dx:
            error += dx
            y0 += sy


def trace_formula(
    expression: str,
    bounds: tuple[float, float, float, float],
    cell_size: float,
    x_range: tuple[float, float] | None = None,
    y_range: tuple[float, float] | None = None,
) -> list[tuple[int, int]]:
    formula = Formula(expression)
    if formula.is_equation:
        left_side, right_side = formula.body.left, formula.body.right
        for variable, function in ((left_side, right_side), (right_side, left_side)):
            if (isinstance(variable, ast.Name) and variable.id == "y"
                    and not any(isinstance(node, ast.Name) and node.id == "y"
                                for node in ast.walk(function))):
                formula = Formula(ast.unparse(function))
                break
    if not all(math.isfinite(value) for value in (*bounds, cell_size)) or cell_size <= 0:
        raise ValueError("View bounds and cell size must be finite and valid.")
    min_x, min_y, max_x, max_y = bounds
    left, top = math.ceil(min_x), math.ceil(min_y)
    right, bottom = math.ceil(max_x) - 1, math.ceil(max_y) - 1
    width, height = right - left + 1, bottom - top + 1
    if width < 2 or height < 2:
        raise ValueError("The current view is too small to trace.")
    if width * height > 1_000_000:
        raise ValueError("Zoom in before tracing this view.")
    explicit = x_range is not None or y_range is not None
    if explicit:
        if x_range is None or y_range is None:
            raise ValueError("Set all four domain bounds.")
        if not all(math.isfinite(value) for value in (*x_range, *y_range)):
            raise ValueError("Domain bounds must be finite.")
        if x_range[0] >= x_range[1] or y_range[0] >= y_range[1]:
            raise ValueError("Each minimum must be lower than its maximum.")
        if not all(math.isfinite(high - low) for low, high in (x_range, y_range)):
            raise ValueError("Domain ranges are too large.")
    else:
        origin_x = (left + right) // 2
        x_range = (left - origin_x, right - origin_x)
        origin_y = (top + bottom) // 2
        y_range = (origin_y - bottom, origin_y - top)

    if formula.is_equation:
        return _trace_contour(formula, (left, top, right, bottom), x_range, y_range)

    count = min(8192, max(128, width * 4))
    samples = []
    for index in range(count + 1):
        ratio = index / count
        x = x_range[0] * (1 - ratio) + x_range[1] * ratio
        try:
            y = formula.evaluate(x)
        except ValueError:
            y = None
        samples.append(y)

    low, high = y_range
    project = lambda y: top + ((high - y) / (high - low)) * (height - 1)

    points = set()
    previous = None
    for index, value in enumerate(samples):
        if value is None or (not y_range[0] <= value <= y_range[1]):
            previous = None
            continue
        x = left + index / count * (width - 1)
        y = project(value)
        if not math.isfinite(y):
            previous = None
            continue
        current = (round(x), round(y))

        if previous is not None and abs(current[1] - previous[1]) <= max(2, height / 4):
            points.update(_line_points(previous, current))
        else:
            points.add(current)
        previous = current
    return sorted((x, y) for x, y in points if left <= x <= right and top <= y <= bottom)


def _trace_contour(formula, bounds, x_range, y_range):
    left, top, right, bottom = bounds
    nx, ny = min(400, max(2, right - left)), min(400, max(2, bottom - top))
    xs = [x_range[0] * (1 - i / nx) + x_range[1] * (i / nx) for i in range(nx + 1)]
    ys = [y_range[1] * (1 - j / ny) + y_range[0] * (j / ny) for j in range(ny + 1)]

    def row(y):
        values = []
        for x in xs:
            try:
                values.append(formula.evaluate(x, y))
            except ValueError:
                values.append(None)
        return values

    previous = row(ys[0])
    points = set()
    for j in range(ny):
        following = row(ys[j + 1])
        for i in range(nx):
            values = (previous[i], previous[i + 1], following[i + 1], following[i])
            if any(value is None for value in values):
                continue
            corners = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            crossings = []
            for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
                va, vb = values[a], values[b]
                if va == vb:
                    continue
                if (va <= 0 < vb) or (vb <= 0 < va):

                    scale = max(abs(va), abs(vb))
                    t = (va / scale) / (va / scale - vb / scale)
                    u = corners[a][0] + t * (corners[b][0] - corners[a][0])
                    v = corners[a][1] + t * (corners[b][1] - corners[a][1])
                    x = x_range[0] * (1 - u / nx) + x_range[1] * (u / nx)
                    y = y_range[1] * (1 - v / ny) + y_range[0] * (v / ny)
                    try:
                        residual = abs(formula.evaluate(x, y))
                    except ValueError:
                        continue

                    if residual > max(abs(va), abs(vb)) * 0.5 + 1e-10:
                        continue
                    crossings.append((round(left + u / nx * (right - left)),
                                      round(top + v / ny * (bottom - top))))
            for k in range(0, len(crossings) - 1, 2):
                points.update(_line_points(crossings[k], crossings[k + 1]))
        previous = following
    return sorted(points)
