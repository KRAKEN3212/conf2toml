"""Ошибки трансляции."""


class TranslationError(Exception):
    """Ошибка во входном тексте с указанием места, где она найдена."""

    def __init__(self, message, line=None, column=None, context=""):
        """Запомнить сообщение, позицию и фрагмент текста с ошибкой."""
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column
        self.context = context

    def __str__(self):
        """Сообщение вида 'строка 3, столбец 5: ...'."""
        if self.line is None:
            return self.message
        return f"строка {self.line}, столбец {self.column}: {self.message}"
