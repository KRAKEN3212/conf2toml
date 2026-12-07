"""Вычисление константных выражений в постфиксной форме."""

import operator

from errors import TranslationError

OPERATIONS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "min()": min,
}
OPERANDS_COUNT = 2


def is_number(value):
    """Число ли это (словари и строки в арифметике не участвуют)."""
    return isinstance(value, int)


def apply(stack, token):
    """Снять два операнда со стека, выполнить операцию, положить результат."""
    if len(stack) < OPERANDS_COUNT:
        raise TranslationError(f"для '{token}' не хватает операндов",
                               token.line, token.column)
    right = stack.pop()
    left = stack.pop()
    if not (is_number(left) and is_number(right)):
        raise TranslationError(f"'{token}' работает только с числами",
                               token.line, token.column)
    stack.append(OPERATIONS[str(token)](left, right))


def lookup(constants, token):
    """Значение константы по имени."""
    if str(token) not in constants:
        raise TranslationError(f"константа {token} не объявлена",
                               token.line, token.column)
    return constants[str(token)]


def evaluate(items, constants, meta):
    """Вычислить выражение по стеку.

    Числа и константы кладутся в стек, операция снимает два верхних
    значения и кладёт результат. В конце в стеке должно остаться ровно
    одно значение, оно и есть результат.
    """
    stack = []
    for item in items:
        if not hasattr(item, "type"):
            stack.append(item)
        elif item.type == "NAME":
            stack.append(lookup(constants, item))
        else:
            apply(stack, item)
    if len(stack) != 1:
        raise TranslationError(
            "после вычисления в стеке должно остаться одно значение, "
            f"а осталось: {len(stack)}", meta.line, meta.column)
    return stack[0]
