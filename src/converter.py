"""Перевод значений конфигурации в TOML."""

import tomli_w

from config_lang import ConfigError


def merge(values):
    """Объединить словари верхнего уровня в один."""
    result = {}

    for value in values:
        if not isinstance(value, dict):
            raise ConfigError("на верхнем уровне допускаются только словари")

        for key, item in value.items():
            if key in result:
                raise ConfigError(f"ключ {key} повторяется")
            result[key] = item

    return result


def to_toml(values):
    """Записать значения в формате TOML."""
    return tomli_w.dumps(merge(values))
