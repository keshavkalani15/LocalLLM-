import pytest
from tool_servers.calculator import compute

@pytest.mark.parametrize('expression,expected', [
    ('(1250 * 3) - 275', '3475'), ('0.1 + 0.2', '0.3'),
    ('0.1000000000000000001 + 0.2', '0.3000000000000000001'),
    ('-2 ** 3 + 5', '-3'), ('(5 + 2) % 4', '3'), ('2 ** -3', '0.125')])
def test_decimal_arithmetic(expression, expected):
    assert compute(expression)['result'] == expected

@pytest.mark.parametrize('expression', [
    "__import__('os').system('whoami')", '(1).__class__', '[x for x in range(2)]',
    'True + 1', '9 ** 9999', '1 / 0', '1e99', '1+' * 200 + '1',
    '2 ** 0.5', '1 << 3', '0xFF', 'x + 2'])
def test_rejects_code_and_resource_abuse(expression):
    with pytest.raises(ValueError):
        compute(expression)
