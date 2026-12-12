"""Calculated analytes with no Frappe imports: {CODE} placeholders and plain arithmetic, evaluated safely."""

import ast
import operator
import re

PLACEHOLDER = re.compile(r"\{([A-Za-z0-9_]+)\}")
OPS = {
	ast.Add: operator.add,
	ast.Sub: operator.sub,
	ast.Mult: operator.mul,
	ast.Div: operator.truediv,
	ast.Pow: operator.pow,
	ast.USub: operator.neg,
	ast.UAdd: operator.pos,
}
FUNCS = {"log10": None, "ln": None, "sqrt": None, "abs": abs, "min": min, "max": max, "round": round}


def inputs(expr: str) -> list[str]:
	return list(dict.fromkeys(PLACEHOLDER.findall(expr or "")))


def _eval(node):
	import math

	if isinstance(node, ast.Expression):
		return _eval(node.body)
	if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
		return node.value
	if isinstance(node, ast.BinOp) and type(node.op) in OPS:
		left, right = _eval(node.left), _eval(node.right)
		if isinstance(node.op, ast.Pow) and abs(right) > 10:
			raise ValueError("Exponent too large")
		return OPS[type(node.op)](left, right)
	if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
		return OPS[type(node.op)](_eval(node.operand))
	if (
		isinstance(node, ast.Call)
		and isinstance(node.func, ast.Name)
		and node.func.id in FUNCS
		and not node.keywords
	):
		args = [_eval(a) for a in node.args]
		fn = {"log10": math.log10, "ln": math.log, "sqrt": math.sqrt}.get(node.func.id) or FUNCS[node.func.id]
		return fn(*args)
	raise ValueError(f"Not allowed in a formula: {ast.dump(node)[:40]}")


def check(expr: str) -> None:
	"""Raise ValueError if the formula uses anything but numbers, placeholders, arithmetic and a few functions."""
	_eval(ast.parse(PLACEHOLDER.sub("1", expr or ""), mode="eval"))


def evaluate(expr: str, values: dict) -> float | None:
	"""None when an input is missing or the arithmetic fails (e.g. division by zero)."""
	names = inputs(expr)
	if any(values.get(n) is None for n in names):
		return None
	text = PLACEHOLDER.sub(lambda m: f"({float(values[m.group(1)])!r})", expr)
	try:
		return float(_eval(ast.parse(text, mode="eval")))
	except (ZeroDivisionError, ValueError, OverflowError):
		return None


def order(formulas: dict) -> list[str]:
	"""Calculation order for {code: formula} so that calculations using other calculations come after them."""
	done, out, visiting = set(), [], set()

	def visit(code):
		if code in done:
			return
		if code in visiting:
			raise ValueError(f"Formulas refer to each other in a loop at {code}")
		visiting.add(code)
		for dep in inputs(formulas[code]):
			if dep in formulas:
				visit(dep)
		visiting.discard(code)
		done.add(code)
		out.append(code)

	for c in formulas:
		visit(c)
	return out
