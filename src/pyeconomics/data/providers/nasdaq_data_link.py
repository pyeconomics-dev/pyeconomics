# src/pyeconomics/data/providers/nasdaq_data_link.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Nasdaq Data Link: bring-your-own-key dataset tables over HTTPS (ADR-0014).

Reads the Tables API of Nasdaq Data Link (``https://data.nasdaq.com/api/v3``),
which serves each publisher's tables (Sharadar's fundamentals and prices among
them) under one key. The user's own API key (``NASDAQ_DATA_LINK_API_KEY``, the
variable Nasdaq's own client reads) travels in the ``x-api-token`` header, as
that client sends it. The time-series API, the bulk exporter and streaming stay
out of scope.

**The data stays on the subscriber's machine.** Nasdaq's terms license it for
internal use on systems under the subscriber's own control, so pyeconomics
never writes it to disk (``cache`` forbidden: no cache path, no opt-in) and
hosted mode refuses the source before any request.

Series ids
----------
``<PUBLISHER>/<TABLE>``, then the table's filters, each after a colon::

    SHARADAR/SF1:ticker=AAPL:dimension=MRY
    SHARADAR/SEP:ticker=AAPL:date.gte=2025-01-01

A filter is ``<column>=<value>`` (several values separated by commas), or
``<column>.gt=``, ``.gte=``, ``.lt=`` or ``.lte=`` for a range. Only a column
the table marks filterable takes one: ``describe`` lists them.
:class:`NasdaqDataLinkQuery` takes the same filters as ``filters``, and also
``columns`` (the columns to answer, ``qopts.columns``) and ``date_column``.

The answer is a :class:`~pyeconomics.data.Table` indexed by a date column of
the table: ``date_column``, or the first column the table types ``Date``. Its
columns are the table's own numeric columns under the table's names; a text
or date column cannot be a column of numbers, so the filters (which say what
the rows are) and the columns left out are in the frame's notes. A statement
table's period and basis are the table's own columns, so they are in the
filters note. Rows come sorted by date, since the API answers them unsorted.
The filters must leave one row for each date, and one request's worth of rows
(10,000): a wider question is refused with what to narrow.

``describe`` reads the table's metadata: its name, its columns with their
types, its filterable columns and its primary key. The API has no search.

Terms and plans (read 2026-12-22)
---------------------------------
- **Data License Terms and Conditions** (https://data.nasdaq.com/terms,
  undated, copyright 2026): ``byok``. §1.1 licenses use "for internal business
  purposes only unless otherwise detailed in the applicable Service Order";
  §1.2 allows Derived Data "for internal use only" (``models``); §1.3 adds each
  publisher's own terms; §1.4(b) bars redistribution, "incorporation in a
  database" included; §1.4(e) bars use "in any software-as-a-service (SaaS),
  cloud-based, distributed, or other technology platform or service that is
  not under the Client's exclusive ownership and control"; §1.4(g) keeps
  notices; §6.4 has the data deleted when a subscription ends. §1.1 lets a
  subscriber store the data; ADR-0014's rule for this source is stricter, so
  ``cache`` is forbidden and no plan allows storage.
- **Nasdaq Data Artificial Intelligence Policy** (Version 1.1, June 1, 2026),
  which §2.1 binds: "Use of Information with AI may require additional
  licensing", an Open-Environment AI model is prohibited and so is anything a
  Service Order does not expressly permit. AI use is allowed only on
  conditions the subscriber must meet, so ``llm_use`` is ``unclear``.
- **Rate limits** (https://data.nasdaq.com/tablesapi, "Rate Limits"): a key
  without premium data, 300 calls per 10 seconds, 2,000 per 10 minutes and
  50,000 a day (``standard``); a subscriber to a premium table, 5,000 calls
  per 10 minutes and 720,000 a day (``premium``). The per-minute limits here
  are those ten-minute limits spread evenly.
- **Errors:** a JSON ``quandl_error`` whose code's letter names its kind, as
  Nasdaq's client reads it: L a limit, A the key, P a permission, C a table
  not found, S an invalid request, M and X the service. Asked on 2026-12-22,
  the API answered a request with no key HTTP 403 ``QEPx04`` ("A valid API
  key is required to retrieve data") and a key it does not recognise HTTP
  429 ``QELx06`` ("You have exceeded the API speed limit and your account has
  temporarily been disabled"). So ``QELx06`` is read as a refusal of the key,
  which it is for an unknown key and for a disabled account alike, never as
  a limit to wait out.

Examples
--------
>>> info = NasdaqDataLink.info
>>> info.id, info.terms.licence.value, info.terms.cache.value
('nasdaq_data_link', 'byok', 'forbidden')
>>> tuple(plan.name for plan in info.plans), info.terms.llm_use.value
(('standard', 'premium'), 'unclear')
>>> NasdaqDataLinkQuery(
...     series=("SHARADAR/SF1",),
...     filters=(("ticker", "AAPL"), ("dimension", "MRY")),
... ).filters
(('ticker', 'AAPL'), ('dimension', 'MRY'))

"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import replace
from typing import TYPE_CHECKING, Any, Final

from pydantic import field_validator

from pyeconomics.core.provenance import LicenceClass, LlmUse
from pyeconomics.data.errors import (
    CredentialError,
    DataError,
    RateLimitError,
    ResponseError,
    SeriesNotFoundError,
    TransportError,
)
from pyeconomics.data.providers import _shared as s
from pyeconomics.data.providers.base import (
    Authentication,
    Capability,
    Case,
    DataProvider,
    KeyPlacement,
    Plan,
    ProviderInfo,
    Query,
    RateLimit,
)
from pyeconomics.data.redaction import is_credential_parameter
from pyeconomics.data.terms import CachePolicy, Terms
from pyeconomics.data.transport.base import (
    Request,
    Response,
    request_path,
    retry_after_seconds,
)
from pyeconomics.data.transport.cassette import synthetic_value
from pyeconomics.data.types import (
    ColumnMeta,
    DateConvention,
    ObservationFrequency,
    SeasonalAdjustment,
    SeriesMeta,
    Table,
    TableMeta,
    UnitRecord,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["NasdaqDataLink"]

_ID: Final = "nasdaq_data_link"
HOST: Final = "data.nasdaq.com"
#: What Nasdaq's terms ask of a subscriber, quoted from the Data License Terms
#: and Conditions and the Data Artificial Intelligence Policy (Version 1.1,
#: June 1, 2026) as read on 2026-12-22.
NASDAQ_DATA_LINK_NOTICE: Final = (
    "This data stays on the subscriber's machine. Nasdaq Data License Terms and "
    'Conditions: use is "for internal business purposes only unless otherwise '
    'detailed in the applicable Service Order" (§1.1); no redistribution, '
    '"incorporation in a database" included (§1.4(b)); no use "in any '
    "software-as-a-service (SaaS), cloud-based, distributed, or other technology "
    "platform or service that is not under the Client's exclusive ownership and "
    'control" (§1.4(e)). Nasdaq Data Artificial Intelligence Policy: "Use of '
    "Information with AI may require additional licensing.\" Each publisher's "
    "own terms apply as well (§1.3)."
)
NASDAQ_DATA_LINK_TERMS: Final = Terms(
    licence=LicenceClass.BYOK,
    terms_url="https://data.nasdaq.com/terms",
    checked=dt.date(2026, 12, 22),
    attribution="Source: Nasdaq Data Link (data.nasdaq.com).",
    notice=NASDAQ_DATA_LINK_NOTICE,
    llm_use=LlmUse.UNCLEAR,
    cache=CachePolicy.FORBIDDEN,
)
#: The Tables API's limits by kind of key, the lower first (read 2026-12-22).
#: No plan allows storage: the data is never written to disk.
NASDAQ_DATA_LINK_PLANS: Final = (
    Plan(
        name="standard",
        per_minute=200,
        per_day=50_000,
        storage=False,
        processing=True,
        models=True,
    ),
    Plan(
        name="premium",
        per_minute=500,
        per_day=720_000,
        storage=False,
        processing=True,
        models=True,
    ),
)
#: The unit of a table's column: the Tables API states none.
_UNIT: Final = UnitRecord(text="Not stated by the source")
#: The most rows one request answers, which is the most a fetch reads.
PAGE_ROWS: Final = 10_000
_TABLE: Final = re.compile(r"([A-Za-z0-9]{1,32})/([A-Za-z0-9_]{1,32})")
_COLUMN: Final = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")
_FILTER: Final = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}(?:\.(?:gt|gte|lt|lte))?")
_FILTER_VALUE: Final = re.compile(r"[A-Za-z0-9._+*@/^, -]{1,256}")
_ERROR_CODE: Final = re.compile(r"QE[A-Z]x\d{1,3}")
#: The code of an account Nasdaq has disabled, which is also its answer to a
#: key it does not recognise (asked on 2026-12-22): a refusal of the key.
_DISABLED: Final = "QELx06"
#: A date or a time as the API writes one, which a synthetic answer keeps.
_DATE: Final = re.compile(r"\d{4}-\d{2}-\d{2}([T ][0-9:.]+)?(Z|[+-]\d{2}:?\d{2})?")
#: A declared type whose column holds text or dates, never a table's numbers.
_TEXT_TYPES: Final = ("string", "text", "date", "time")
#: The most names a note lists before it says how many more there are.
_NOTE_NAMES: Final = 24
_MAX_FILTERS: Final = 32
_HTTP_TOO_MANY: Final = 429
#: The kind of failure a status names when the answer carries no error code,
#: by the letter Nasdaq's codes use for it.
_KIND_BY_STATUS: Final = {400: "S", 401: "A", 403: "P", 404: "C", 422: "S"}
#: What a refusal of the key (A) or of the key's subscriptions (P) says.
_REFUSALS: Final = {
    "A": (
        "nasdaq_data_link refused the API key: set NASDAQ_DATA_LINK_API_KEY or "
        "run pyeconomics keys set nasdaq_data_link"
    ),
    "P": (
        "nasdaq_data_link refused the request: the API key is not valid for "
        "this table, or its subscriptions do not include it"
    ),
    "D": (
        "nasdaq_data_link does not accept the API key: Nasdaq answers this way "
        "a key it does not recognise and an account it has disabled for "
        "exceeding its speed limit; check the key (pyeconomics keys set "
        "nasdaq_data_link)"
    ),
}


def _checked_filters(pairs: Sequence[tuple[str, str]]) -> tuple[tuple[str, str], ...]:
    """Check each filter's name and value; a name is given once."""
    if len(pairs) > _MAX_FILTERS:
        msg = f"a table takes at most {_MAX_FILTERS} filters"
        raise ValueError(msg)
    names = [name for name, _ in pairs]
    if len(set(names)) != len(names):
        msg = "a filter is given once"
        raise ValueError(msg)
    for name, value in pairs:
        if not _FILTER.fullmatch(name):
            msg = "a filter is a column's name, or the name then .gt, .gte, .lt or .lte"
            raise ValueError(msg)
        if is_credential_parameter(name.partition(".")[0]):
            msg = "a filter is never a key: the key travels in a header"
            raise ValueError(msg)
        if not _FILTER_VALUE.fullmatch(value) or value != value.strip():
            msg = "a filter's value is letters, digits and . _ + * @ / ^ , -"
            raise ValueError(msg)
    return tuple(pairs)


class NasdaqDataLinkQuery(Query):
    """A table query: its filters, its columns and the date column to index by.

    ``filters`` pairs a filterable column (or the column then ``.gt``, ``.gte``,
    ``.lt`` or ``.lte``) with a value, and a mapping is read as its pairs; they
    add to those the series id carries.
    ``columns`` names the columns to answer, and ``date_column`` the ``Date``
    column the frame is indexed by: the table's first when not given.
    """

    filters: tuple[tuple[str, str], ...] = ()
    columns: tuple[str, ...] = ()
    date_column: str | None = None

    @field_validator("filters", mode="before")
    @classmethod
    def _pairs(cls, value: object) -> object:
        """Accept a mapping of filters as well as pairs."""
        return tuple(value.items()) if isinstance(value, dict) else value

    @field_validator("filters")
    @classmethod
    def _filters(
        cls, value: tuple[tuple[str, str], ...]
    ) -> tuple[tuple[str, str], ...]:
        return _checked_filters(value)

    @field_validator("columns")
    @classmethod
    def _columns(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(set(value)) != len(value) or not all(
            _COLUMN.fullmatch(name) for name in value
        ):
            msg = "columns are the table's column names, each given once"
            raise ValueError(msg)
        return value

    @field_validator("date_column")
    @classmethod
    def _date_column(cls, value: str | None) -> str | None:
        if value is not None and not _COLUMN.fullmatch(value):
            msg = "date_column is one of the table's column names"
            raise ValueError(msg)
        return value


def _parse_target(series_id: str) -> tuple[str, str, tuple[tuple[str, str], ...]]:
    """Read a series id into its publisher, its table and the filters it carries."""
    code, *clauses = series_id.split(":")
    table = _TABLE.fullmatch(code)
    if table is None:
        msg = "a nasdaq_data_link id is <PUBLISHER>/<TABLE>, such as SHARADAR/SF1"
        raise DataError(msg, provider=_ID)
    pairs: list[tuple[str, str]] = []
    for clause in clauses:
        name, equals, value = clause.partition("=")
        if not equals:
            msg = "a filter in a nasdaq_data_link id is <column>=<value>, after a colon"
            raise DataError(msg, provider=_ID)
        pairs.append((name, value))
    try:
        filters = _checked_filters(pairs)
    except ValueError as error:
        msg = f"nasdaq_data_link: {error}"
        raise DataError(msg, provider=_ID) from None
    return table.group(1), table.group(2), filters


def _all_filters(query: Query) -> tuple[tuple[str, str], ...]:
    """Return the id's filters and the query's, each column's given once."""
    _, _, carried = _parse_target(query.series[0])
    added = query.filters if isinstance(query, NasdaqDataLinkQuery) else ()
    try:
        return _checked_filters((*carried, *added))
    except ValueError as error:
        msg = f"nasdaq_data_link: {error}"
        raise DataError(msg, provider=_ID) from None


def _asked_columns(query: Query) -> tuple[str, ...]:
    """Return the columns to ask for, the date column among them; none is all."""
    if not isinstance(query, NasdaqDataLinkQuery) or not query.columns:
        return ()
    named = query.date_column
    if named is None or named in query.columns:
        return query.columns
    return (named, *query.columns)


def _datatable(body: object) -> tuple[list[str], list[str], list[list[Any]]]:
    """Return a table answer's column names, their types and its rows."""
    table = body.get("datatable") if isinstance(body, dict) else None
    if not isinstance(table, dict):
        msg = "nasdaq_data_link sent no datatable"
        raise ResponseError(msg, provider=_ID)
    names: list[str] = []
    types: list[str] = []
    for column in s.items(table.get("columns"), _ID, "columns"):
        name = column.get("name") if isinstance(column, dict) else None
        if not isinstance(name, str) or not name.strip():
            msg = "nasdaq_data_link sent a column without a name"
            raise ResponseError(msg, provider=_ID)
        names.append(name.strip())
        types.append(str(column.get("type") or "").strip())
    rows = s.items(table.get("data"), _ID, "rows")
    if not all(isinstance(row, list) and len(row) == len(names) for row in rows):
        msg = "nasdaq_data_link sent a row that does not match its columns"
        raise ResponseError(msg, provider=_ID)
    return names, types, rows


def _date_position(names: Sequence[str], types: Sequence[str], query: Query) -> int:
    """Return the position of the date column a frame is indexed by."""
    named = query.date_column if isinstance(query, NasdaqDataLinkQuery) else None
    if named is not None:
        if named not in names:
            msg = "the table's answer holds no column named by date_column"
            raise DataError(msg, provider=_ID)
        return names.index(named)
    for position, kind in enumerate(types):
        if kind.casefold() == "date":
            return position
    msg = (
        "the table's answer holds no Date column to index by: name one with "
        "date_column, or ask for one in columns"
    )
    raise DataError(msg, provider=_ID)


def _day(raw: object) -> dt.date | None:
    """Parse a cell of the date column; an empty one is ``None``."""
    if raw is None:
        return None
    if not isinstance(raw, str):
        msg = "nasdaq_data_link sent a date that is not text"
        raise ResponseError(msg, provider=_ID)
    try:
        return dt.date.fromisoformat(raw.strip()[:10])
    except ValueError:
        msg = "nasdaq_data_link sent a date it does not document"
        raise ResponseError(msg, provider=_ID) from None


def _by_day(rows: Sequence[list[Any]], at: int) -> tuple[dict[dt.date, list[Any]], int]:
    """Return the rows by their date, and how many rows have none."""
    by_day: dict[dt.date, list[Any]] = {}
    undated = 0
    for row in rows:
        day = _day(row[at])
        if day is None:
            undated += 1
        elif day in by_day:
            msg = (
                "the table's answer holds more than one row for a date: add "
                "filters until each date has one (describe gives the table's "
                "primary key)"
            )
            raise DataError(msg, provider=_ID)
        else:
            by_day[day] = row
    return by_day, undated


def _number(cell: object) -> float | None:
    """Read a cell as a number, sent as one or as text; an empty one is ``None``."""
    if isinstance(cell, bool):
        msg = "nasdaq_data_link sent a value that is not a number"
        raise ResponseError(msg, provider=_ID)
    return None if cell is None else s.number(cell, _ID)


def _numeric(kind: str, cells: Sequence[object]) -> bool:
    """Whether a column holds numbers: by its declared type, then by its cells."""
    if kind.casefold().startswith(_TEXT_TYPES):
        return False
    try:
        for cell in cells:
            _number(cell)
    except ResponseError:
        return False
    return True


def _names_note(code: str, names: Sequence[str]) -> str:
    """Return a note listing names, the first two dozen of them."""
    shown = ", ".join(name[:64] for name in names[:_NOTE_NAMES])
    more = len(names) - _NOTE_NAMES
    return f"{code}: {shown}" + (f" and {more} more" if more > 0 else "")


def _error_code(response: Response) -> str | None:
    """Return a ``quandl_error`` code, whose third letter names its kind."""
    try:
        body = response.json()
    except ValueError:
        return None
    error = body.get("quandl_error") if isinstance(body, dict) else None
    code = error.get("code") if isinstance(error, dict) else None
    found = _ERROR_CODE.fullmatch(code) if isinstance(code, str) else None
    return None if found is None else found.group(0)


def _named(request: Request) -> frozenset[str]:
    """Return the texts a request itself names: the values of its filters."""
    return frozenset(part for _, value in request.params for part in value.split(","))


def _synth_cell(seed: str, idx: int, cell: object, named: frozenset[str]) -> object:
    """Replace a number or a text; keep a date, a boolean, a null and a named text.

    A text the request itself named (a filter's value, such as a ticker) says
    nothing the request did not, so it stays; any other text is replaced.
    """
    if isinstance(cell, bool) or cell is None:
        return cell
    if isinstance(cell, int):
        made = 1_000_000 + int(9_000_000 * synthetic_value(seed, idx))
        return made + (made == cell)
    if isinstance(cell, float):
        value = round(1e6 + 9e6 * synthetic_value(seed, idx), 2)
        return round(value + 1.37, 2) if value == cell else value
    return _synth_text(seed, idx, cell, named) if isinstance(cell, str) else None


def _synth_text(seed: str, idx: int, cell: str, named: frozenset[str]) -> str:
    """Replace a text cell: a number sent as text, or any text not named."""
    if not cell.strip() or _DATE.fullmatch(cell) or cell in named:
        return cell
    try:
        s.number(cell, _ID)
    except ResponseError:
        return f"SYN{idx}"
    made_text = f"{1e6 + 9e6 * synthetic_value(seed, idx):.2f}"
    return f"{float(made_text) + 1.37:.2f}" if made_text == cell else made_text


class NasdaqDataLink(DataProvider):
    """Nasdaq Data Link's Tables API: one publisher's table, filtered, by date."""

    info = ProviderInfo(
        id=_ID,
        name="Nasdaq Data Link",
        homepage="https://data.nasdaq.com",
        terms=NASDAQ_DATA_LINK_TERMS,
        capabilities=(Capability.FETCH, Capability.DESCRIBE),
        auth=Authentication.key("x-api-token", KeyPlacement.HEADER),
        hosts=(HOST,),
        # 300 calls per 10 seconds, the Tables API's limit for a key; each
        # plan's ten-minute and daily limits come from NASDAQ_DATA_LINK_PLANS.
        rate_limits=(RateLimit(requests=30, per="second"),),
        plans=NASDAQ_DATA_LINK_PLANS,
        ttl_seconds=0,
    )
    query_type = NasdaqDataLinkQuery
    cases = (
        Case(
            name="fetch_table",
            operation=Capability.FETCH,
            argument=NasdaqDataLinkQuery(
                series=("SHARADAR/SF1:ticker=AAPL:dimension=MRY",),
                max_observations=4,
            ),
        ),
        Case(
            name="fetch_filters",
            operation=Capability.FETCH,
            argument=NasdaqDataLinkQuery(
                series=("SHARADAR/SF1",),
                filters=(("ticker", "AAPL"), ("dimension", "MRY")),
                columns=("revenue", "netinc", "eps"),
                date_column="datekey",
                max_observations=4,
            ),
        ),
        Case(
            name="describe_ok",
            operation=Capability.DESCRIBE,
            argument="SHARADAR/SF1",
        ),
        Case(
            name="empty_window",
            operation=Capability.FETCH,
            argument=NasdaqDataLinkQuery(
                series=("SHARADAR/SF1:ticker=AAPL:dimension=MRY",),
                start=dt.date(1900, 1, 1),
                end=dt.date(1900, 1, 10),
                max_observations=4,
            ),
        ),
        Case(
            name="error_not_found",
            operation=Capability.FETCH,
            argument=NasdaqDataLinkQuery(
                series=("ZZZZ/NOTATABLE99",), max_observations=4
            ),
            expect=SeriesNotFoundError,
        ),
        Case(
            name="error_unauthorized",
            operation=Capability.FETCH,
            argument=NasdaqDataLinkQuery(
                series=("SHARADAR/SF1:ticker=AAPL:dimension=MRY",),
                max_observations=4,
            ),
            expect=CredentialError,
            invalid_key=True,
        ),
        Case(
            name="error_rate_limited",
            operation=Capability.FETCH,
            argument=NasdaqDataLinkQuery(
                series=("SHARADAR/SF1:ticker=AAPL:dimension=MRY",),
                max_observations=4,
            ),
            expect=RateLimitError,
            simulate=429,
        ),
        Case(
            name="error_unavailable",
            operation=Capability.FETCH,
            argument=NasdaqDataLinkQuery(
                series=("SHARADAR/SF1:ticker=AAPL:dimension=MRY",),
                max_observations=4,
            ),
            expect=TransportError,
            simulate=503,
        ),
    )

    # --- fetch ---------------------------------------------------------------

    def build_requests(self, query: Query) -> Sequence[Request]:
        """Build one request for the table's rows under the filters."""
        if len(query.series) != 1:
            msg = "fetch one Nasdaq Data Link table at a time"
            raise DataError(msg, provider=_ID)
        series_id = query.series[0]
        publisher, table, _ = _parse_target(series_id)
        params = list(_all_filters(query))
        columns = _asked_columns(query)
        if columns:
            params.append(("qopts.columns", ",".join(columns)))
        params.append(("qopts.per_page", str(PAGE_ROWS)))
        return (
            Request(
                host=HOST,
                path=request_path(
                    "api", "v3", "datatables", publisher, f"{table}.json"
                ),
                params=tuple(params),
                series=series_id,
                expects="json",
            ),
        )

    def parse(self, responses: Sequence[Response], query: Query) -> Table:
        """Parse the table's rows into a frame indexed by its date column."""
        series_id = query.series[0]
        response = responses[0]
        body = response.json(provider=_ID)
        names, types, rows = _datatable(body)
        meta = body.get("meta") if isinstance(body, dict) else None
        if isinstance(meta, dict) and meta.get("next_cursor_id") is not None:
            msg = (
                f"the table's answer is over {PAGE_ROWS} rows, the most one "
                "request reads: narrow it with filters, a date range "
                "(<column>.gte=) among them"
            )
            raise DataError(msg, provider=_ID)
        at = _date_position(names, types, query)
        by_day, undated = _by_day(rows, at)
        index = tuple(sorted(by_day))
        kept = [
            position
            for position, kind in enumerate(types)
            if position != at
            and _numeric(kind, [by_day[day][position] for day in index])
        ]
        columns = tuple(
            ColumnMeta(
                name=names[position],
                unit=_UNIT,
                seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            )
            for position in kept
        )
        data = tuple(
            tuple(_number(by_day[day][position]) for day in index) for position in kept
        )
        notes = [f"index_column: {names[at]}"]
        filters = _all_filters(query)
        if filters:
            shown = ", ".join(f"{name}={value}" for name, value in filters)
            notes.append(f"filters: {shown}"[:900])
        left_out = [
            name
            for position, name in enumerate(names)
            if position != at and position not in kept
        ]
        if left_out:
            notes.append(_names_note("columns_left_out", left_out))
        if undated:
            notes.append(f"rows_without_date: {undated} rows have no {names[at]}")
        code = series_id.partition(":")[0]
        table_meta = TableMeta(
            provider=_ID,
            table_id=series_id,
            title=f"Nasdaq Data Link {code}",
            dataset=code,
            frequency=ObservationFrequency.IRREGULAR,
            source_dating=DateConvention.POINT_IN_TIME,
            terms=self.info.terms,
            retrieved_at=response.retrieved_at,
            notes=tuple(notes),
        )
        return Table(index, columns, data, table_meta)

    # --- describe ------------------------------------------------------------

    def build_describe(self, series_id: str) -> Sequence[Request]:
        """Request the table's metadata."""
        publisher, table, _ = _parse_target(series_id)
        return (
            Request(
                host=HOST,
                path=request_path(
                    "api", "v3", "datatables", publisher, table, "metadata.json"
                ),
                series=series_id,
                expects="json",
            ),
        )

    def parse_describe(
        self, responses: Sequence[Response], series_id: str
    ) -> SeriesMeta:
        """Turn the table's metadata into a SeriesMeta."""
        response = responses[0]
        table = s.body_object(response, _ID).get("datatable")
        if not isinstance(table, dict):
            msg = "nasdaq_data_link sent no datatable metadata"
            raise ResponseError(msg, provider=_ID)
        code = series_id.partition(":")[0]
        name = table.get("name")
        title = name.strip()[:256] if isinstance(name, str) and name.strip() else code
        notes: list[str] = []
        found = table.get("columns")
        columns = [
            f"{column['name']} ({column.get('type')})"
            for column in (found if isinstance(found, list) else ())
            if isinstance(column, dict) and isinstance(column.get("name"), str)
        ]
        for key, label in (
            ("filters", "filterable_columns"),
            ("primary_key", "primary_key"),
        ):
            listed = table.get(key)
            if isinstance(listed, list) and listed:
                notes.append(_names_note(label, [str(item) for item in listed]))
        if columns:
            notes.append(_names_note("columns", columns))
        return SeriesMeta(
            provider=_ID,
            series_id=series_id,
            dataset=code,
            title=title,
            unit=_UNIT,
            frequency=ObservationFrequency.IRREGULAR,
            seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            source_dating=DateConvention.POINT_IN_TIME,
            terms=self.info.terms,
            retrieved_at=response.retrieved_at,
            notes=tuple(notes),
        )

    # --- errors, recording & synthesis ---------------------------------------

    def classify_error(self, request: Request, response: Response) -> DataError | None:
        """Map a status and a ``quandl_error`` code's letter; quote nothing sent."""
        if response.ok:
            return None
        status = response.status
        code = _error_code(response)
        kind: str | None
        if code == _DISABLED:
            kind = "D"
        elif status == _HTTP_TOO_MANY:
            kind = "L"
        else:
            kind = code[2] if code else _KIND_BY_STATUS.get(status)
        if kind == "L":
            wait = retry_after_seconds(
                response.header("retry-after"), response.retrieved_at
            )
            msg = "nasdaq_data_link is rate limiting requests: a call limit was reached"
            return RateLimitError(msg, provider=_ID, retry_after=wait)
        if kind == "C":
            return SeriesNotFoundError(_ID, request.series or request.path)
        if kind in _REFUSALS:
            return CredentialError(_REFUSALS[kind], provider=_ID)
        if kind == "S":
            msg = (
                "nasdaq_data_link refused the request as invalid: a filter takes "
                "only a column the table marks filterable, and columns only the "
                "table's own (describe lists both)"
            )
            return DataError(msg, provider=_ID)
        return None

    def trim_recording(
        self, request: Request, response: Response, query: Query
    ) -> Response:
        """Keep the latest ``max_observations`` rows of a table's answer."""
        if (
            not response.ok
            or not response.body.strip()
            or request.path.endswith("/metadata.json")
        ):
            return response
        body = response.json(provider=_ID)
        names, types, rows = _datatable(body)
        at = _date_position(names, types, query)
        dated = sorted(
            (row for row in rows if row[at] is not None), key=lambda r: r[at]
        )
        trimmed = {
            "datatable": {
                "data": dated[-query.max_observations :],
                "columns": [
                    {"name": name, "type": kind}
                    for name, kind in zip(names, types, strict=True)
                ],
            },
            "meta": {"next_cursor_id": None},
        }
        return replace(
            response, body=json.dumps(trimmed, separators=(",", ":")).encode()
        )

    def synthesize(
        self, request: Request, response: Response, *, seed: str
    ) -> Response:
        """Replace every observed number and free text for synthetic cassettes."""
        payload = response.json(provider=_ID)
        table = payload.get("datatable") if isinstance(payload, dict) else None
        synthesized: object = payload
        if isinstance(table, dict) and request.path.endswith("/metadata.json"):
            synthesized = {"datatable": _synth_metadata(table, seed)}
        elif isinstance(table, dict):
            rows = table.get("data")
            named = _named(request)
            synthesized = {
                "datatable": {
                    "data": [
                        [
                            _synth_cell(seed, position * 1_009 + column, cell, named)
                            for column, cell in enumerate(row)
                        ]
                        for position, row in enumerate(
                            rows if isinstance(rows, list) else ()
                        )
                        if isinstance(row, list)
                    ],
                    "columns": _synth_columns(table.get("columns")),
                },
                "meta": {"next_cursor_id": None},
            }
        return Response(
            response.status,
            json.dumps(synthesized, separators=(",", ":")).encode(),
            response.retrieved_at,
            response.headers,
        )


def _synth_columns(found: object) -> list[dict[str, str]]:
    """Keep each column's name and declared type, and nothing else it carries."""
    return [
        {
            "name": "".join(str(column.get("name") or "").split()),
            "type": "".join(str(column.get("type") or "").split()),
        }
        for column in (found if isinstance(found, list) else ())
        if isinstance(column, dict)
    ]


def _synth_names(found: object) -> list[str]:
    """Keep a list of column names: the table's filters, or its primary key."""
    return [
        name
        for name in (found if isinstance(found, list) else ())
        if isinstance(name, str) and _COLUMN.fullmatch(name)
    ]


def _synth_metadata(table: dict[str, Any], seed: str) -> dict[str, object]:
    """Keep a table's shape (its columns, filters and key); replace its texts."""
    return {
        "name": f"Synthetic table {seed}",
        "description": f"Synthetic description for {seed}.",
        "columns": _synth_columns(table.get("columns")),
        "filters": _synth_names(table.get("filters")),
        "primary_key": _synth_names(table.get("primary_key")),
    }
