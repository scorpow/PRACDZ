"""Тесты разбора учебного конфигурационного языка."""

import pytest

from config_lang import ConfigError, parse_config
from converter import to_toml

PORT = 8080


def parse_one(text):
    return parse_config(text)[0]


@pytest.mark.parametrize("text, expected", [
    ("{ 5 }", [5]),
    ("{ -5 }", [-5]),
    ("{ 1.5 }", [1.5]),
    ("{ 1. }", [1.0]),
    ("{ .5 }", [0.5]),
    ("{ 2e3 }", [2000.0]),
    ("{ -1.5E-2 }", [-0.015]),
])
def test_numbers(text, expected):
    assert parse_one(text) == expected


def test_string():
    assert parse_one("{ q(Привет, мир) }") == ["Привет, мир"]


def test_array():
    assert parse_one("{ 1 . q(a) . 2.5 }") == [1, "a", 2.5]


def test_empty_array_and_dict():
    assert parse_one("{}") == []
    assert parse_one("[]") == {}


def test_dict():
    text = "[ name => q(web), port => 8080, ]"

    assert parse_one(text) == {"name": "web", "port": PORT}


def test_nesting():
    text = "[ a => { [ b => { 1 . { 2 } } ] . q(x) } ]"

    assert parse_one(text) == {"a": [{"b": [1, [2]]}, "x"]}


def test_comments():
    text = "! первый\n[ a => 1 ] ! второй\n"

    assert parse_one(text) == {"a": 1}


def test_constant():
    text = "var port := 8080; [ port => $port$ ]"

    assert parse_one(text) == {"port": PORT}


def test_constant_of_any_type():
    text = "var list := { 1 . [ a => q(b) ] }; [ x => $list$ ]"

    assert parse_one(text) == {"x": [1, {"a": "b"}]}


@pytest.mark.parametrize("expression, expected", [
    ("$a 1 +$", 11),
    ("$a 3 -$", 7),
    ("$a 2 *$", 20),
    ("$a 25 max$", 25),
    ("$a 1.5 +$", 11.5),
    ("$a 2 + 3 *$", 36),
    ("$1 2 max 3 max$", 3),
    ("$a -5 -$", 15),
])
def test_expressions(expression, expected):
    text = f"var a := 10; [ x => {expression} ]"

    assert parse_one(text) == {"x": expected}


def test_constant_from_expression():
    text = "var a := 2; var b := $a a *$; [ x => $b 1 +$ ]"

    assert parse_one(text) == {"x": 5}


@pytest.mark.parametrize("text", [
    "[ a => 1",
    "{ 1 2 }",
    "[ a = 1 ]",
    "[ A1 => 1 ]",
    "var a = 1;",
    "var a := 1",
    "[ a => 'str' ]",
    "[ a => $ $ ]",
    "[ a => $x$ ]",
    "[ a => $1 +$ ]",
    "[ a => $1 2$ ]",
    "[ a => $q(s) 1 +$ ]",
    "var a := 1; var a := 2;",
    "[ a => 1, a => 2 ]",
])
def test_errors(text):
    with pytest.raises(ConfigError):
        parse_config(text)


def test_toml():
    text = "[ server => [ port => 80, hosts => { q(a) . q(b) } ] ]"
    expected = (
        "[server]\n"
        "port = 80\n"
        "hosts = [\n"
        '    "a",\n'
        '    "b",\n'
        "]\n"
    )

    assert to_toml(parse_config(text)) == expected


def test_toml_merges_dicts():
    assert to_toml(parse_config("[ a => 1 ] [ b => 2 ]")) == "a = 1\nb = 2\n"


@pytest.mark.parametrize("text", ["{ 1 }", "[ a => 1 ] [ a => 2 ]"])
def test_toml_errors(text):
    with pytest.raises(ConfigError):
        to_toml(parse_config(text))
