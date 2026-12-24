# src/pyeconomics/surfaces/series.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The options a series request takes, the same on every surface.

The REST API's ``GET /v1/series/{target}`` reads them from its query, and MCP's
``get_series`` from its arguments; both hand them on as text, and
:func:`series_arguments` turns that text into
:func:`pyeconomics.data.get`'s keyword arguments, so an option added here
reaches the data layer from each surface by the same path. The command line's
``data get`` declares the same options as its own (``--transform``,
``--strict``), and the parity suite holds the four surfaces' answers equal
(tests/parity/).

``strict`` is the one flag (ROADMAP §4 6.5; ADR-0014 decision 16): ``true``
reads a concept from its first candidate only, with no fallback, and ``false``,
the default, is the same as leaving it out. As text it is exactly ``true`` or
``false``, so a surface that would read ``1`` or ``yes`` one way and another
surface another way cannot exist.

Nothing here loads the data layer: a date is read with the core's own parser,
and a transform is checked by :func:`pyeconomics.data.get` itself.

Examples
--------
>>> series_arguments({"start": "2024-01-01", "transform": "yoy"})
{'start': datetime.date(2024, 1, 1), 'transform': 'yoy'}
>>> series_arguments({"strict": "true"})
{'strict': True}
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, TypedDict

from pyeconomics.core import _fields as f

if TYPE_CHECKING:
    import datetime as dt
    from collections.abc import Mapping

__all__ = [
    "DATE_OPTIONS",
    "FLAG_OPTIONS",
    "FLAG_TEXT",
    "SERIES_OPTIONS",
    "SeriesArguments",
    "flag_text",
    "series_arguments",
]

#: The options of a series request: ``data.get``'s, as text.
SERIES_OPTIONS: Final = (
    "start",
    "end",
    "as_of",
    "vintage",
    "provider",
    "transform",
    "strict",
)
#: The options that hold a date (``YYYY-MM-DD``).
DATE_OPTIONS: Final = frozenset({"start", "end", "as_of"})
#: The options that hold a flag (``true`` or ``false``).
FLAG_OPTIONS: Final = frozenset({"strict"})
#: A flag's two values as text, by what they mean.
FLAG_TEXT: Final = {True: "true", False: "false"}


class SeriesArguments(TypedDict, total=False):
    """The keyword arguments of :func:`pyeconomics.data.get` a request may set."""

    start: dt.date
    end: dt.date
    as_of: dt.date
    vintage: str
    provider: str
    transform: str
    strict: bool


def flag_text(value: object, what: str) -> str:
    """Return a flag as the text a series request carries: ``true`` or ``false``.

    Raises
    ------
    InputError
        If ``value`` is not a ``bool``.

    Examples
    --------
    >>> flag_text(True, "strict")
    'true'
    """
    return FLAG_TEXT[f.flag(value, what)]


def _flag(text: str, what: str) -> bool:
    """Read a flag's text: exactly ``true`` or ``false``."""
    for value, written in FLAG_TEXT.items():
        if text == written:
            return value
    msg = f"{what} must be true or false, not {text!r}"
    raise f.fail(msg)


def series_arguments(options: Mapping[str, str]) -> SeriesArguments:
    """Return ``data.get``'s keyword arguments for a request's text options.

    An option the request did not send is left out; a name that is not one of
    :data:`SERIES_OPTIONS` is ignored (each surface refuses it first).

    Raises
    ------
    InputError
        If a date option is not an ISO date, or a flag is not ``true`` or
        ``false``.
    """
    arguments = SeriesArguments()
    if (start := options.get("start")) is not None:
        arguments["start"] = f.parse_day(start, "start")
    if (end := options.get("end")) is not None:
        arguments["end"] = f.parse_day(end, "end")
    if (as_of := options.get("as_of")) is not None:
        arguments["as_of"] = f.parse_day(as_of, "as_of")
    if (vintage := options.get("vintage")) is not None:
        arguments["vintage"] = vintage
    if (provider := options.get("provider")) is not None:
        arguments["provider"] = provider
    if (transform := options.get("transform")) is not None:
        arguments["transform"] = transform
    if (strict := options.get("strict")) is not None:
        arguments["strict"] = _flag(strict, "strict")
    return arguments
