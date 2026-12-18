"""Транслятор учебного конфигурационного языка в TOML."""

import sys

from config_lang import ConfigError, parse_config
from converter import to_toml


def main():
    """Прочитать стандартный ввод и вывести TOML."""
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")

    try:
        print(to_toml(parse_config(sys.stdin.read())), end="")
    except ConfigError as error:
        sys.exit(f"Ошибка: {error}")


if __name__ == "__main__":
    main()
