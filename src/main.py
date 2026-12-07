"""Точка входа: перевод конфигурации из стандартного ввода в TOML."""

import argparse
import sys

from errors import TranslationError
from toml_writer import to_toml
from translator import translate


class CliParser(argparse.ArgumentParser):
    """Парсер аргументов с сообщениями об ошибках на русском."""

    def error(self, message):
        """Вывести ошибку аргументов и завершиться с кодом 2."""
        self.print_usage(sys.stderr)
        self.exit(2, f"Ошибка в аргументах: {message}\n")


def build_parser():
    """Описание аргументов командной строки."""
    parser = CliParser(
        prog="conf2toml",
        description="Переводит учебный конфигурационный язык в TOML. "
                    "Текст читается из стандартного ввода.",
    )
    parser.add_argument("-o", "--output", required=True,
                        help="путь к выходному файлу .toml")
    return parser


def read_input():
    """Прочитать весь стандартный ввод как UTF-8."""
    try:
        return sys.stdin.buffer.read().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise TranslationError("входной текст не в кодировке UTF-8") from None


def write_output(path, text):
    """Записать результат в файл."""
    try:
        with open(path, "w", encoding="utf-8") as file:
            file.write(text)
    except OSError as error:
        raise TranslationError(
            f"не удалось записать {path}: {error.strerror}") from None


def main(argv=None):
    """Запустить трансляцию, вернуть код завершения."""
    args = build_parser().parse_args(argv)
    try:
        result = to_toml(translate(read_input()))
        write_output(args.output, result)
    except TranslationError as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        if error.context:
            print(error.context, file=sys.stderr)
        return 1
    print(f"Готово: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
