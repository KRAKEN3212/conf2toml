"""Тесты констант и константных выражений."""

import unittest

from errors import TranslationError
from translator import translate


def value_of(expression, declarations=""):
    """Значение ключа R после трансляции '{ R = <выражение> }'."""
    return translate(f"{declarations}\n{{ R = {expression} }}")["R"]


class DeclarationTest(unittest.TestCase):
    """Объявление констант 'имя <- значение'."""

    def test_number(self):
        """Константа-число."""
        self.assertEqual(value_of("$A$", "A <- 0o10"), 8)

    def test_string(self):
        """Константа-строка."""
        self.assertEqual(value_of("$S$", 'S <- "текст"'), "текст")

    def test_dict(self):
        """Константа-словарь, в том числе вложенный."""
        result = value_of("$D$", "D <- { X = 0o1, Y = { Z = 0o2 } }")
        self.assertEqual(result, {"X": 1, "Y": {"Z": 2}})

    def test_from_expression(self):
        """Значением константы может быть выражение с другой константой."""
        self.assertEqual(value_of("$B$", "A <- 0o5\nB <- $A 0o2 *$"), 10)

    def test_not_in_output(self):
        """Константы в результат не попадают."""
        self.assertEqual(translate("A <- 0o1\n{ B = $A$ }"), {"B": 1})

    def test_redeclared(self):
        """Повторное объявление это ошибка."""
        with self.assertRaisesRegex(TranslationError, "уже объявлена"):
            value_of("$A$", "A <- 0o1\nA <- 0o2")

    def test_undeclared(self):
        """Использование необъявленной константы."""
        with self.assertRaisesRegex(TranslationError, "не объявлена"):
            value_of("$X$")

    def test_after_dict(self):
        """Объявления идут до корневого словаря."""
        with self.assertRaises(TranslationError):
            translate("{ R = 0o1 }\nA <- 0o2")


class OperationTest(unittest.TestCase):
    """Операции и функция min()."""

    def test_add(self):
        """Сложение: 0o7 + 0o1 = 8."""
        self.assertEqual(value_of("$0o7 0o1 +$"), 8)

    def test_subtract(self):
        """Вычитание, результат может быть отрицательным."""
        self.assertEqual(value_of("$0o1 0o3 -$"), -2)

    def test_multiply(self):
        """Умножение."""
        self.assertEqual(value_of("$0o3 0o4 *$"), 12)

    def test_min(self):
        """min() выбирает меньшее из двух."""
        self.assertEqual(value_of("$0o10 0o3 min()$"), 3)

    def test_example_from_task(self):
        """Пример из задания: $имя 1 +$."""
        self.assertEqual(value_of("$Port 0o1 +$", "Port <- 0o17"), 16)

    def test_postfix_order(self):
        """(2 + 3) * 4 в постфиксной записи: 2 3 + 4 *."""
        self.assertEqual(value_of("$0o2 0o3 + 0o4 *$"), 20)

    def test_all_together(self):
        """Все операции в одном выражении."""
        self.assertEqual(value_of("$A 0o2 * 0o1 - A min()$", "A <- 0o5"), 5)


class ExpressionErrorTest(unittest.TestCase):
    """Ошибки в выражениях."""

    def test_not_enough_operands(self):
        """Операции не хватает операндов."""
        with self.assertRaisesRegex(TranslationError, "не хватает"):
            value_of("$0o1 +$")

    def test_extra_values(self):
        """Лишние значения в стеке."""
        with self.assertRaisesRegex(TranslationError, "одно значение"):
            value_of("$0o1 0o2$")

    def test_string_in_arithmetic(self):
        """Строки в арифметике не участвуют."""
        with self.assertRaisesRegex(TranslationError, "только с числами"):
            value_of("$S 0o1 +$", 'S <- "x"')

    def test_empty(self):
        """Пустое выражение."""
        with self.assertRaises(TranslationError):
            value_of("$$")

    def test_unknown_operation(self):
        """Деления в языке нет."""
        with self.assertRaises(TranslationError):
            value_of("$0o4 0o2 /$")


class NestingTest(unittest.TestCase):
    """Конструкции внутри друг друга."""

    def test_expression_in_nested_dict(self):
        """Выражение глубоко внутри вложенных словарей."""
        text = "A <- 0o2\n{ X = { Y = { Z = $A A *$ } } }"
        self.assertEqual(translate(text), {"X": {"Y": {"Z": 4}}})

    def test_comment_in_expression(self):
        """Комментарий внутри выражения."""
        self.assertEqual(value_of("$0o1 (* один *) 0o1 +$"), 2)

    def test_dict_constant_in_dict(self):
        """Словарь-константа подставляется внутрь другого словаря."""
        text = 'Db <- { Host = "local" }\n{ Main = $Db$, Copy = $Db$ }'
        expected = {"Host": "local"}
        self.assertEqual(translate(text), {"Main": expected,
                                           "Copy": expected})


if __name__ == "__main__":
    unittest.main()
