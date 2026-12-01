import ast
import operator
import re

_COMPARE = {
    ">=": operator.ge,
    "<=": operator.le,
    ">": operator.gt,
    "<": operator.lt,
    "==": operator.eq,
    "!=": operator.ne,
}

_NUMBER_RE = re.compile(r"^\s*(\w+)\s*(>=|<=|==|!=|>|<)\s*(-?\d+(?:\.\d+)?)\s*$")
_IN_LIST_RE = re.compile(r"^\s*(\w+)\.lower\(\)\s+in\s+(\[.*\])\s*$")


class UnsupportedExpression(Exception):
    pass


class FakeIFService:
    """Stand-in for the external service. Supports two expression shapes:
    1. <param> <op> <number>           e.g. age >= 18
    2. <param>.lower() in [<strings>]  e.g. name.lower() in ['a', 'b']
    """

    def execute(self, expression, params):
        match = _NUMBER_RE.match(expression)
        if match:
            param, op, number = match.groups()
            value = self._get_param(params, param)
            return _COMPARE[op](float(value), float(number))

        match = _IN_LIST_RE.match(expression)
        if match:
            param, raw_list = match.groups()
            value = self._get_param(params, param)
            allowed = ast.literal_eval(raw_list)
            return str(value).lower() in allowed

        raise UnsupportedExpression(expression)


    def supports(self, expression):
            return bool(_NUMBER_RE.match(expression) or _IN_LIST_RE.match(expression))

    @staticmethod
    def _get_param(params, name):
        if name not in params:
            raise UnsupportedExpression(f"missing parameter: {name}")
        return params[name]
