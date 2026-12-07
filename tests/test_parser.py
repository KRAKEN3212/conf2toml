"""Тесты разбора чисел, строк, словарей и комментариев."""

import unittest

from errors import TranslationError
from translator import translate


class NumberTest(unittest.TestCase):
    """Восьмеричные числа."""

    def test_lower_prefix(self):
        """0o17 это 15."""
        self.assertEqual(translate("{ A = 0o17 }"), {"A": 15})

    def test_upper_prefix(self):
        """Префикс 0O тоже допустим."""
        self.assertEqual(translate("{ A = 0O777 }"), {"A": 511})

    def test_zero(self):
        """Ноль записывается как 0o0."""
        self.assertEqual(translate("{ A = 0o0 }"), {"A": 0})

    def test_not_octal_digit(self):
        """Цифра 8 в восьмеричном числе это ошибка."""
        with self.assertRaisesRegex(TranslationError, "некорректное число"):
            translate("{ A = 0o8 }")

    def test_decimal_number(self):
        """Обычные десятичные числа язык не поддерживает."""
        with self.assertRaisesRegex(TranslationError, "некорректное число"):
            translate("{ A = 12 }")


class StringTest(unittest.TestCase):
    """Строки."""

    def test_string(self):
        """Строка попадает в результат без кавычек."""
        self.assertEqual(translate('{ A = "Это строка" }'),
                         {"A": "Это строка"})

    def test_empty_string(self):
        """Пустая строка."""
        self.assertEqual(translate('{ A = "" }'), {"A": ""})

    def test_unclosed_string(self):
        """Нет закрывающей кавычки."""
        with self.assertRaisesRegex(TranslationError, "незакрытая строка"):
            translate('{ A = "abc }')


class DictTest(unittest.TestCase):
    """Словари и имена."""

    def test_several_pairs(self):
        """Несколько пар через запятую."""
        result = translate('{ A = 0o1, B = "x", C = 0o2 }')
        self.assertEqual(result, {"A": 1, "B": "x", "C": 2})

    def test_trailing_comma(self):
        """Запятая после последней пары допускается."""
        self.assertEqual(translate("{ A = 0o1, }"), {"A": 1})

    def test_empty(self):
        """Пустой словарь."""
        self.assertEqual(translate("{}"), {})

    def test_nested(self):
        """Словари вкладываются друг в друга на любую глубину."""
        text = "{ A = { B = { C = 0o7 }, D = {} } }"
        self.assertEqual(translate(text), {"A": {"B": {"C": 7}, "D": {}}})

    def test_names(self):
        """Имя начинается с большой буквы или '_'."""
        result = translate("{ _x = 0o1, Ab_9 = 0o2 }")
        self.assertEqual(result, {"_x": 1, "Ab_9": 2})

    def test_lowercase_name(self):
        """Имя с маленькой буквы это ошибка."""
        with self.assertRaisesRegex(TranslationError, "некорректное имя"):
            translate("{ name = 0o1 }")

    def test_duplicate_key(self):
        """Повтор ключа в одном словаре."""
        with self.assertRaisesRegex(TranslationError, "повторяется"):
            translate("{ A = 0o1, A = 0o2 }")

    def test_missing_comma(self):
        """Пары без запятой между ними."""
        with self.assertRaisesRegex(TranslationError, "ожидалось"):
            translate("{ A = 0o1 B = 0o2 }")

    def test_missing_brace(self):
        """Нет закрывающей скобки."""
        with self.assertRaisesRegex(TranslationError, "конец текста"):
            translate("{ A = 0o1")

    def test_missing_equal(self):
        """Нет знака '='."""
        with self.assertRaisesRegex(TranslationError, "'='"):
            translate("{ A 0o1 }")


class CommentTest(unittest.TestCase):
    """Многострочные комментарии."""

    def test_multiline(self):
        """Комментарий на несколько строк пропускается."""
        text = "(*\nЭто многострочный\nкомментарий\n*)\n{ A = 0o1 }"
        self.assertEqual(translate(text), {"A": 1})

    def test_inside_dict(self):
        """Комментарий внутри словаря."""
        text = "{ A = 0o1, (* пояснение *) B = 0o2 }"
        self.assertEqual(translate(text), {"A": 1, "B": 2})

    def test_unclosed(self):
        """Нет '*)'."""
        with self.assertRaisesRegex(TranslationError, "комментарий"):
            translate("(* без конца { A = 0o1 }")


class PositionTest(unittest.TestCase):
    """Место ошибки в сообщении."""

    def test_line_and_column(self):
        """Указываются строка и столбец."""
        with self.assertRaises(TranslationError) as caught:
            translate("{\n  A = 0o1\n  B = 0o2\n}")
        self.assertEqual((caught.exception.line, caught.exception.column),
                         (3, 3))
        self.assertIn("B = 0o2", caught.exception.context)


if __name__ == "__main__":
    unittest.main()
