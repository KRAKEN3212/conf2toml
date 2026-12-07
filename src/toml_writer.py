"""Запись словаря Python в текст TOML."""

ESCAPES = {
    "\\": "\\\\",
    '"': '\\"',
    "\n": "\\n",
    "\t": "\\t",
    "\r": "\\r",
    "\b": "\\b",
    "\f": "\\f",
}
FIRST_PRINTABLE = 0x20
DELETE_CHAR = 0x7F


def escape_char(char):
    """Один символ строки в виде, допустимом в TOML."""
    if char in ESCAPES:
        return ESCAPES[char]
    if ord(char) < FIRST_PRINTABLE or ord(char) == DELETE_CHAR:
        return f"\\u{ord(char):04X}"
    return char


def format_value(value):
    """Число или строка в синтаксисе TOML."""
    if isinstance(value, int):
        return str(value)
    return '"' + "".join(escape_char(c) for c in value) + '"'


def split_table(table):
    """Разделить ключи таблицы на простые значения и вложенные словари."""
    scalars, children = {}, {}
    for key, value in table.items():
        target = children if isinstance(value, dict) else scalars
        target[key] = value
    return scalars, children


def write_table(lines, table, path):
    """Дописать таблицу и все вложенные в неё таблицы.

    Сначала идут простые ключи, потом вложенные словари как
    отдельные таблицы [a.b]. Заголовок нужен, если у таблицы есть
    свои ключи или она пустая; таблицу, где только подтаблицы,
    TOML создаёт сам.
    """
    scalars, children = split_table(table)
    if path and (scalars or not children):
        if lines:
            lines.append("")
        lines.append(f"[{'.'.join(path)}]")
    for key, value in scalars.items():
        lines.append(f"{key} = {format_value(value)}")
    for key, value in children.items():
        write_table(lines, value, path + [key])


def to_toml(data):
    """Текст TOML для корневого словаря."""
    lines = []
    write_table(lines, data, [])
    return "\n".join(lines) + "\n" if lines else ""
