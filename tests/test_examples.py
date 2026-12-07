"""Проверка трёх примеров конфигураций из папки examples."""

import os
import tomllib
import unittest

from toml_writer import to_toml
from translator import translate

EXAMPLES = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "examples")


def translate_example(name):
    """Перевести пример в TOML и прочитать результат обратно."""
    with open(os.path.join(EXAMPLES, name), encoding="utf-8") as file:
        return tomllib.loads(to_toml(translate(file.read())))


class ExamplesTest(unittest.TestCase):
    """Примеры из разных предметных областей."""

    def test_web_server(self):
        """Веб-сервер: порты, лимиты, вложенный словарь-константа."""
        data = translate_example("web_server.conf")
        self.assertEqual(data["Server"]["Port"], 8080)
        self.assertEqual(data["Server"]["AdminPort"], 8081)
        self.assertEqual(data["Server"]["MaxConnections"], 8000)
        self.assertEqual(data["Server"]["Timeouts"], {"Read": 30,
                                                      "Write": 60})
        self.assertEqual(data["Database"]["Pool"], 8)

    def test_game(self):
        """Игра: характеристики считаются от базовых значений."""
        data = translate_example("game.conf")
        self.assertEqual(data["Enemies"]["Goblin"], {"Hp": 50, "Damage": 8})
        self.assertEqual(data["Enemies"]["Dragon"]["Hp"], 500)
        self.assertEqual(data["Levels"]["BossEvery"], 5)

    def test_greenhouse(self):
        """Теплица: границы климата и русские строки."""
        data = translate_example("greenhouse.conf")
        self.assertEqual(data["Greenhouse"]["Name"], "Теплица 1")
        self.assertEqual(data["Climate"]["Temperature"], {"Min": 21,
                                                          "Max": 27})
        self.assertEqual(data["Watering"]["MaxLiters"], 40)


if __name__ == "__main__":
    unittest.main()
