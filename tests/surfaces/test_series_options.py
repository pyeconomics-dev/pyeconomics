# tests/surfaces/test_series_options.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Every surface takes the same series options (Phase 5 Step 9; Phase 6 Step 15).

``surfaces.series.SERIES_OPTIONS`` is the one list: the REST route reads it from
its query, MCP's ``get_series`` from its arguments, and both hand the text to
``series_arguments``, which gives ``data.get`` its keyword arguments. Each
surface's description of the options (the OpenAPI parameters, the tool's input
schema, the command's signature) must name exactly those options, so an option
cannot reach one surface and miss another. ``strict`` is the one flag: text
``true`` or ``false`` in a query, a boolean in the tool's schema and the
OpenAPI document, a bare ``--strict`` on the command line.
"""

from __future__ import annotations

import datetime as dt
import inspect

import pytest

from pyeconomics.cli.data_commands import get_data
from pyeconomics.core import InputError
from pyeconomics.data import api
from pyeconomics.mcp import schemas
from pyeconomics.surfaces.series import (
    DATE_OPTIONS,
    FLAG_OPTIONS,
    FLAG_TEXT,
    SERIES_OPTIONS,
    SeriesArguments,
    flag_text,
    series_arguments,
)


def test_the_options_are_data_gets_keyword_arguments() -> None:
    assert SeriesArguments.__optional_keys__ == frozenset(SERIES_OPTIONS)
    parameters = inspect.signature(api.get).parameters
    for name in SERIES_OPTIONS:
        assert parameters[name].kind is inspect.Parameter.KEYWORD_ONLY
    assert set(SERIES_OPTIONS) > DATE_OPTIONS | FLAG_OPTIONS
    assert not DATE_OPTIONS & FLAG_OPTIONS
    assert SERIES_OPTIONS[-1] == "strict"


def test_the_text_of_each_option_becomes_its_argument() -> None:
    sent = {
        "start": "2020-01-01",
        "end": "2020-12-31",
        "as_of": "2021-03-01",
        "vintage": "latest",
        "provider": "bls",
        "transform": "yoy",
        "strict": "true",
        "format": "csv",
    }
    assert series_arguments(sent) == {
        "start": dt.date(2020, 1, 1),
        "end": dt.date(2020, 12, 31),
        "as_of": dt.date(2021, 3, 1),
        "vintage": "latest",
        "provider": "bls",
        "transform": "yoy",
        "strict": True,
    }
    assert series_arguments({}) == {}
    assert series_arguments({"strict": "false"}) == {"strict": False}


@pytest.mark.parametrize("name", sorted(DATE_OPTIONS))
def test_a_date_option_that_is_not_a_date_is_an_input_error(name: str) -> None:
    with pytest.raises(InputError, match=name):
        series_arguments({name: "soon"})


@pytest.mark.parametrize("name", sorted(FLAG_OPTIONS))
@pytest.mark.parametrize("text", ["1", "0", "True", "yes", "", " true", "TRUE"])
def test_a_flag_is_exactly_true_or_false(name: str, text: str) -> None:
    with pytest.raises(InputError, match=f"{name} must be true or false"):
        series_arguments({name: text})


def test_a_flag_travels_as_text_and_only_a_boolean_makes_it() -> None:
    assert FLAG_TEXT == {True: "true", False: "false"}
    for value, text in FLAG_TEXT.items():
        assert flag_text(value, "strict") == text
        assert series_arguments({"strict": text}) == {"strict": value}
    for other in ("true", 1, 0, None):
        with pytest.raises(InputError, match="strict"):
            flag_text(other, "strict")


def test_the_tools_input_schema_names_the_options() -> None:
    properties = schemas.series_input()["properties"]
    assert tuple(properties) == ("target", *SERIES_OPTIONS)
    for name in FLAG_OPTIONS:
        assert properties[name]["type"] == "boolean"
        assert properties[name]["default"] is False
    assert schemas.series_input()["required"] == ["target"]


def test_the_openapi_operation_names_the_options() -> None:
    pytest.importorskip("fastapi")
    from pyeconomics.server.openapi import series_operation  # noqa: PLC0415

    parameters = series_operation()["parameters"]
    names = [parameter["name"] for parameter in parameters]
    assert names == ["target", *SERIES_OPTIONS, "format"]
    for parameter in parameters:
        if parameter["name"] in FLAG_OPTIONS:
            assert parameter["schema"] == {"type": "boolean", "default": False}
            assert parameter["in"] == "query"
            assert not parameter.get("required", False)


def test_the_command_takes_the_options() -> None:
    parameters = inspect.signature(get_data).parameters
    assert set(SERIES_OPTIONS) <= set(parameters)
    for name in FLAG_OPTIONS:
        assert parameters[name].default is False
