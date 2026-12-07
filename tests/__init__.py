"""Тесты. При импорте пакета папка src добавляется в путь поиска модулей."""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
