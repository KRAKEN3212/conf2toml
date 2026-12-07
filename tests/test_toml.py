"""Тесты записи TOML и командной строки."""

import io
import os
import sys
import tempfile
import tomllib
import unittest
from contextlib import redirect_stderr, redirect_stdout

from main import main
from toml_writer import to_toml
from translator import translate


class WriterTest(unittest.TestCase):
    """Перевод словаря Python в текст TOML."""

    def test_scalars(self):
        """Числа и строки на верхнем уровне."""
        self.assertEqual(to_toml({"A": 1, "B": "x"}), 'A = 1\nB = "x"\n')

    def test_negative(self):
        """Отрицательное число после вычитания."""
        self.assertEqual(to_toml({"A": -5}), "A = -5\n")

    def test_nested_table(self):
        """Вложенный словарь становится таблицей [a.b]."""
        text = to_toml({"A": {"B": {"C": 1}}})
        self.assertIn("[A.B]", text)
        self.assertNotIn("[A]\n", text)

    def test_scalars_before_tables(self):
        """Простые ключи идут раньше подтаблиц, иначе TOML их не отличит."""
        text = to_toml({"T": {"X": 1}, "A": 2})
        self.assertLess(text.index("A = 2"), text.index("[T]"))

    def test_empty_table(self):
        """Пустой словарь остаётся пустой таблицей."""
        self.assertEqual(tomllib.loads(to_toml({"E": {}})), {"E": {}})

    def test_escaping(self):
        """Кавычки, слеши и переводы строк экранируются."""
        data = {"S": 'a\\b "c"\nd\te'}
        self.assertEqual(tomllib.loads(to_toml(data)), data)

    def test_empty_root(self):
        """Пустой корневой словарь даёт пустой файл."""
        self.assertEqual(to_toml({}), "")

    def test_round_trip(self):
        """Результат трансляции читается обратно стандартным tomllib."""
        data = translate(
            'A <- 0o10\n{ N = $A 0o1 +$, D = { S = "x", E = { F = {} } } }')
        self.assertEqual(tomllib.loads(to_toml(data)), data)


def run_cli(text, argv):
    """Запустить main() с текстом на стандартном вводе."""
    stdin = io.TextIOWrapper(io.BytesIO(text.encode("utf-8")))
    out, err = io.StringIO(), io.StringIO()
    old_stdin, sys.stdin = sys.stdin, stdin
    try:
        with redirect_stdout(out), redirect_stderr(err):
            code = main(argv)
    finally:
        sys.stdin = old_stdin
    return code, err.getvalue()


class CliTest(unittest.TestCase):
    """Запуск из командной строки."""

    def setUp(self):
        """Временная папка для выходных файлов."""
        self.tmp = tempfile.TemporaryDirectory()
        self.output = os.path.join(self.tmp.name, "out.toml")

    def tearDown(self):
        """Удалить временную папку."""
        self.tmp.cleanup()

    def test_writes_file(self):
        """Результат попадает в файл из ключа -o."""
        code, _ = run_cli("{ A = 0o7 }", ["-o", self.output])
        self.assertEqual(code, 0)
        with open(self.output, "rb") as file:
            self.assertEqual(tomllib.load(file), {"A": 7})

    def test_syntax_error(self):
        """При ошибке код 1, сообщение с местом, файл не создаётся."""
        code, err = run_cli("{ A = 0o9 }", ["-o", self.output])
        self.assertEqual(code, 1)
        self.assertIn("строка 1, столбец 7", err)
        self.assertFalse(os.path.exists(self.output))

    def test_bad_output_path(self):
        """Файл нельзя записать."""
        path = os.path.join(self.tmp.name, "no_dir", "out.toml")
        code, err = run_cli("{}", ["-o", path])
        self.assertEqual(code, 1)
        self.assertIn("не удалось записать", err)

    def test_missing_output_key(self):
        """Ключ -o обязателен."""
        with self.assertRaises(SystemExit), redirect_stderr(io.StringIO()):
            main([])


if __name__ == "__main__":
    unittest.main()
