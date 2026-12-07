"""Разбор учебного конфигурационного языка с помощью Lark."""

from pathlib import Path

from lark import Lark, Transformer, v_args
from lark.exceptions import (UnexpectedCharacters, UnexpectedInput,
                             UnexpectedToken, VisitError)

from errors import TranslationError
from evaluator import evaluate

GRAMMAR_FILE = Path(__file__).with_name("grammar.lark")
PARSER = Lark(GRAMMAR_FILE.read_text(encoding="utf-8"), parser="lalr",
              propagate_positions=True)
OCTAL_BASE = 8
OCTAL_PREFIX_LENGTH = 2

TERMINAL_NAMES = {
    "NAME": "имя",
    "NUMBER": "число",
    "STRING": "строка",
    "OP": "операция + - *",
    "MIN": "min()",
    "$END": "конец текста",
}
UNCLOSED = {
    "(*": "незакрытый комментарий: нет '*)'",
    '"': "незакрытая строка: нет второй кавычки",
}


def describe_terminal(name):
    """Понятное имя терминала грамматики для сообщения об ошибке."""
    if name in TERMINAL_NAMES:
        return TERMINAL_NAMES[name]
    try:
        return f"'{PARSER.get_terminal(name).pattern.value}'"
    except KeyError:
        return name


def describe_expected(expected):
    """Список того, что парсер ожидал увидеть."""
    names = sorted(describe_terminal(name) for name in expected)
    return ", ".join(names)


def character_error(error, text):
    """Сообщение о символе, с которого не начинается ни один токен."""
    rest = text[error.pos_in_stream:]
    word = rest.split(maxsplit=1)[0]
    for start, message in UNCLOSED.items():
        if rest.startswith(start):
            return message
    if rest[0].isdigit():
        return (f"некорректное число '{word}', "
                "ожидается восьмеричное вида 0o17")
    if rest[0].isalpha():
        return (f"некорректное имя '{word}', имя начинается "
                "с большой латинской буквы или '_'")
    return f"недопустимый символ '{rest[0]}'"


def token_error(error):
    """Сообщение о токене, который стоит не на своём месте."""
    found = describe_terminal(error.token.type)
    if error.token.type != "$END":
        found = f"'{error.token}'"
    expected = describe_expected(error.expected)
    return f"неожиданно {found}, ожидалось: {expected}"


def syntax_error(error, text):
    """Превратить исключение Lark в TranslationError."""
    if isinstance(error, UnexpectedCharacters):
        message = character_error(error, text)
    elif isinstance(error, UnexpectedToken):
        message = token_error(error)
    else:
        message = "синтаксическая ошибка"
    return TranslationError(message, error.line, error.column,
                            error.get_context(text))


class ConfigTransformer(Transformer):
    """Превращает дерево разбора в значения Python.

    Дерево обходится слева направо, поэтому константа становится
    доступна сразу после своего объявления и не раньше.
    """

    def __init__(self):
        """Начать с пустой таблицы констант."""
        super().__init__()
        self.constants = {}

    def number(self, items):
        """Восьмеричное число 0o17 -> 15."""
        return int(items[0][OCTAL_PREFIX_LENGTH:], OCTAL_BASE)

    def string(self, items):
        """Строка без кавычек."""
        return str(items[0])[1:-1]

    def pair(self, items):
        """Пара 'имя = значение'."""
        name, value = items
        return name, value

    def dict(self, items):
        """Словарь; повтор ключа это ошибка, TOML его не допускает."""
        result = {}
        for name, value in items:
            if str(name) in result:
                raise TranslationError(f"ключ {name} повторяется",
                                       name.line, name.column)
            result[str(name)] = value
        return result

    def decl(self, items):
        """Объявление константы 'имя <- значение'."""
        name, value = items
        if str(name) in self.constants:
            raise TranslationError(f"константа {name} уже объявлена",
                                   name.line, name.column)
        self.constants[str(name)] = value

    @v_args(meta=True)
    def expr(self, meta, items):
        """Константное выражение $ ... $."""
        return evaluate(items, self.constants, meta)

    def start(self, items):
        """Корневой словарь."""
        return items[-1]


def with_context(error, text):
    """Добавить к ошибке строку исходного текста и указатель на место."""
    if error.line is not None and not error.context:
        source_line = text.splitlines()[error.line - 1]
        error.context = f"{source_line}\n{' ' * (error.column - 1)}^\n"
    return error


def translate(text):
    """Разобрать текст и вернуть корневой словарь."""
    try:
        tree = PARSER.parse(text)
    except UnexpectedInput as error:
        raise syntax_error(error, text) from None
    try:
        return ConfigTransformer().transform(tree)
    except VisitError as error:
        if isinstance(error.orig_exc, TranslationError):
            raise with_context(error.orig_exc, text) from None
        raise
