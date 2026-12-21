"""Narrow Decimal arithmetic. No Python execution, names or attribute access."""
import ast
from decimal import Decimal, DecimalException, localcontext
import re
from mcp.server.fastmcp import FastMCP

mcp = FastMCP('Local arithmetic')
LITERAL = re.compile(r'(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d{1,2})?\Z')

def compute(expression: str) -> dict:
    expression = expression.strip()
    if not expression or len(expression) > 256:
        raise ValueError('Use an arithmetic expression of 1-256 characters.')
    try:
        tree = ast.parse(expression, mode='eval')
    except (SyntaxError, RecursionError) as exc:
        raise ValueError('Invalid arithmetic syntax.') from exc
    if sum(1 for _ in ast.walk(tree)) > 64:
        raise ValueError('Expression has too many operations.')

    def visit(node, depth=0):
        if depth > 16:
            raise ValueError('Expression is too deeply nested.')
        if isinstance(node, ast.Expression):
            return visit(node.body, depth + 1)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            literal = ast.get_source_segment(expression, node) or ''
            if not LITERAL.fullmatch(literal):
                raise ValueError('Only ordinary decimal numbers are supported.')
            value = Decimal(literal)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            operand = visit(node.operand, depth + 1)
            value = operand if isinstance(node.op, ast.UAdd) else -operand
        elif isinstance(node, ast.BinOp):
            left, right = visit(node.left, depth + 1), visit(node.right, depth + 1)
            if isinstance(node.op, ast.Add): value = left + right
            elif isinstance(node.op, ast.Sub): value = left - right
            elif isinstance(node.op, ast.Mult): value = left * right
            elif isinstance(node.op, ast.Div): value = left / right
            elif isinstance(node.op, ast.Mod): value = left % right
            elif isinstance(node.op, ast.Pow):
                if right != right.to_integral_value() or abs(right) > 12:
                    raise ValueError('Exponent must be an integer between -12 and 12.')
                value = left ** int(right)
            else: raise ValueError('Unsupported arithmetic operation.')
        else:
            raise ValueError('Only numbers, parentheses and + - * / % ** are allowed.')
        if not value.is_finite() or abs(value) > Decimal('1e50'):
            raise ValueError('Numeric result exceeds supported limits.')
        return value

    try:
        with localcontext() as ctx:
            ctx.prec = 28
            value = visit(tree)
            result = format(value, 'f')
            if '.' in result:
                result = result.rstrip('0').rstrip('.')
            return {'result': result, 'precision_digits': 28}
    except (DecimalException, OverflowError) as exc:
        raise ValueError('Undefined arithmetic or numeric limit exceeded.') from exc

@mcp.tool()
def calculator_compute(expression: str) -> dict:
    """Compute decimal arithmetic using + - * / % ** and parentheses; no code or names."""
    return compute(expression)

if __name__ == '__main__':
    mcp.run(transport='stdio')
