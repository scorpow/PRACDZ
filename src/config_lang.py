"""Разбор учебного конфигурационного языка."""

import operator

from lark import Discard, Lark, Token, Transformer
from lark.exceptions import UnexpectedInput, VisitError

GRAMMAR = r"""
start: (decl | value)*

decl: "var" NAME ":=" value ";"

?value: NUMBER -> number
      | STRING -> string
      | array
      | dict
      | expr

array: "{" [value ("." value)*] "}"
dict: "[" [pair ("," pair)* [","]] "]"
pair: NAME "=>" value
expr: "$" token+ "$"

?token: NUMBER -> number
      | NAME
      | OP
      | MAX

OP: "+" | "-" | "*"
MAX: "max"
NAME: /[a-zA-Z]+/
NUMBER: /-?(\d+\.\d*|\.\d+|\d+)([eE][-+]?\d+)?/
STRING: /q\([^)]*\)/
COMMENT: /![^\n]*/

%import common.WS
%ignore WS
%ignore COMMENT
"""

OPERATIONS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "max": max,
}
OPERANDS_COUNT = 2
RESULTS_COUNT = 1


class ConfigError(Exception):
    """Ошибка в тексте конфигурации."""


def is_number(value):
    """Проверить, что значение является числом."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def to_number(text):
    """Перевести запись числа в int или float."""
    try:
        return int(text)
    except ValueError:
        return float(text)


def apply_operation(stack, name):
    """Выполнить операцию над двумя значениями с вершины стека."""
    if len(stack) < OPERANDS_COUNT:
        raise ConfigError(f"операции {name} не хватает операндов")

    right = stack.pop()
    left = stack.pop()

    if not is_number(left) or not is_number(right):
        raise ConfigError(f"операция {name} применима только к числам")

    stack.append(OPERATIONS[name](left, right))


class ConfigTransformer(Transformer):
    """Переводит дерево разбора в значения Python."""

    def __init__(self):
        """Создать пустую таблицу констант."""
        super().__init__()
        self.constants = {}

    def start(self, items):
        """Вернуть список значений верхнего уровня."""
        return list(items)

    def decl(self, items):
        """Объявить константу."""
        name, value = str(items[0]), items[1]

        if name in self.constants:
            raise ConfigError(f"константа {name} уже объявлена")

        self.constants[name] = value
        return Discard

    def number(self, items):
        """Перевести число."""
        return to_number(items[0])

    def string(self, items):
        """Убрать q( и ) вокруг строки."""
        return str(items[0])[2:-1]

    def array(self, items):
        """Собрать массив."""
        return [item for item in items if item is not None]

    def dict(self, items):
        """Собрать словарь."""
        result = {}

        for key, value in filter(None, items):
            if key in result:
                raise ConfigError(f"ключ {key} повторяется")
            result[key] = value

        return result

    def pair(self, items):
        """Вернуть пару имя-значение."""
        return str(items[0]), items[1]

    def operand(self, item):
        """Получить значение операнда выражения."""
        if isinstance(item, Token) and item.type == "NAME":
            if item not in self.constants:
                raise ConfigError(f"константа {item} не объявлена")
            return self.constants[item]

        return item

    def expr(self, items):
        """Вычислить выражение в постфиксной форме."""
        stack = []

        for item in items:
            if isinstance(item, Token) and item.type in ("OP", "MAX"):
                apply_operation(stack, str(item))
            else:
                stack.append(self.operand(item))

        if len(stack) != RESULTS_COUNT:
            raise ConfigError("выражение должно давать одно значение")

        return stack[0]


PARSER = Lark(GRAMMAR, parser="lalr")


def parse_config(text):
    """Разобрать текст и вернуть список значений верхнего уровня."""
    try:
        tree = PARSER.parse(text)
        return ConfigTransformer().transform(tree)
    except UnexpectedInput as error:
        raise ConfigError(
            f"синтаксическая ошибка: строка {error.line}, "
            f"столбец {error.column}"
        )
    except VisitError as error:
        raise ConfigError(str(error.orig_exc))
