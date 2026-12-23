# src/pyeconomics/data/providers/databento.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Databento: bring-your-own-key daily bars over HTTPS (ADR-0014).

Reads Databento's historical API (``https://hist.databento.com/v0``) with the
user's own API key (``DATABENTO_API_KEY``, the variable Databento's own client
reads), sent as HTTP Basic credentials: the key as the user name, with no
password. Only the documented HTTPS API is read: no Databento client, no DBN
decoding, no live gateway and no batch download. Intraday bars, trades, quotes
and order-book schemas stay out of scope (ROADMAP §6; ADR-0014 decision 11).

**Databento bills by what it sends.** A usage-based account pays for the bytes
of every time-series answer; the dataset's range and the symbology endpoint
are free. A daily bar is a short line, so a year of one symbol is a few
kilobytes.

Series ids
----------
``<DATASET>:<SYMBOL>``, then optionally the symbol's type after a colon::

    XNAS.ITCH:AAPL
    GLBX.MDP3:ESZ5
    GLBX.MDP3:ES.c.0:continuous

The dataset is Databento's code for a venue's feed, in upper case. The symbol
is the venue's own (``raw_symbol``, the default) or, with ``continuous``, a
continuous contract in Databento's notation, ``<root>.<roll rule>.<rank>``:
``ES.c.0`` is the front E-mini S&P 500 future by calendar roll. A parent
symbol and ``ALL_SYMBOLS`` name many instruments for a day, so they are
refused, and a symbol that holds a colon, a comma or a space cannot be
written as an id.

The answer is a :class:`~pyeconomics.data.Table` of daily bars (Databento's
``ohlcv-1d`` schema) with columns ``open``, ``high``, ``low``, ``close`` and
``volume``. Its notes say what a reader must know before using one:

- A bar covers one **UTC day** and is dated by it. It is not an exchange
  session: a US equity's late trading can fall on the next UTC date.
- A bar is built from the dataset's own trades, so it is one venue's prices
  and volume, and no official closing or settlement price.
- Prices are as traded: no adjustment for a split, a dividend or a roll, a
  continuous contract's included.
- A day with no trade has no bar; nothing fills it.

A dataset that reports several venues apart answers more than one bar for a
day, which is refused with what to ask instead.

How a fetch is asked
--------------------
First the dataset's range (``metadata.get_dataset_range``), which Databento
answers "given the user's entitlements"; the window is cut to the whole UTC
days inside it, because the time-series endpoint needs a start and refuses a
window outside what the key may read. Then the bars
(``timeseries.get_range``, a form-encoded ``POST``). When no bar comes back,
or the window lies wholly outside the range, ``symbology.resolve`` is asked
whether the dataset has the symbol at all: one it never had is
``SeriesNotFoundError``, any other an empty table. ``describe`` asks the range
and the symbology only.

Terms and plans (read 2026-12-22)
---------------------------------
This is an AI review of the published terms, not counsel's.

- **User Agreement** (https://databento.com/legal/user-agreement, effective
  January 31, 2024): ``byok``. §1.1 licenses the platform and its data "solely
  for its internal business purposes ... for so long as Customer has a
  Customer Account ... in good standing"; §1.3 keeps the credentials with the
  customer; §1.5(e) limits "all use of Third-Party Data ... to internal
  Customer purposes" and calls "all other means of furnishing such data or
  other information derived from the same to entities other than Customer"
  Redistribution, allowed only where the venue's own agreement and this one
  permit it; §1.6 has any redistribution name Databento as the source, in
  words such as "Data Provided by Databento"; §9.3
  ends every use of the data with the account. It has no clause on storage
  (``cache`` allowed under the ``cache_licensed`` opt-in, every plan
  ``storage``), none on usage tracking (``usage_opt_in`` false) and none on
  AI: handing the data to a model another company runs may be furnishing it
  to another entity, so ``llm_use`` is ``unclear``.
- **Plans** (https://databento.com/pricing): usage-based (pay as you go, with
  credits for a new account), Standard, Plus and Unlimited. The agreement and
  the rate limits are the same on each, so the plans here differ in name only.
- **Rate limits** (the API reference's "Rate limits"): per team, 100
  time-series and 100 symbology requests a second and 20 metadata requests a
  second; the provider holds every request to the last.
- **Errors** (the API reference's table, and what the API answered a made-up
  key on 2026-12-22): 401 ``auth_authentication_failed`` for a key it does
  not know; 400 ``auth_*`` for a malformed one; 402 for the account's payment
  details; 403 for a key without the permission; 404 "a resource is not found,
  or a requested symbol does not exist"; 422 for a request it will not
  process; 429 with ``Retry-After``. The body is ``{"detail": ...}``, whose
  ``case`` names the error; no message of it is ever quoted.
- **What an account answered** (recorded 2026-12-23): the bars of a symbol
  the dataset never had came back HTTP 206 with the header row and nothing
  under it, not the table's 404, and the symbology then listed the symbol
  under ``not_found``. So the status of the bars never decides whether a
  symbol exists; the symbology does. A US equity's bars held a Saturday: the
  last hour of Friday's extended trading, which falls after midnight UTC.
  The range's ``end`` was an instant of the read itself, which a recording
  keeps only the day of.

Examples
--------
>>> Databento.info.id, Databento.info.terms.licence.value
('databento', 'byok')
>>> Databento.info.terms.llm_use.value, Databento.info.auth.scheme
('unclear', 'Basic')
>>> tuple(plan.name for plan in Databento.info.plans)
('usage_based', 'standard', 'plus', 'unlimited')

"""

from __future__ import annotations

import csv
import datetime as dt
import json
import re
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Final

from pyeconomics.core import UnitKind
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
from pyeconomics.data.terms import CachePolicy, Terms
from pyeconomics.data.transport import default_transport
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

    from pyeconomics.data.credentials import KeyArgument
    from pyeconomics.data.transport.base import Transport

__all__ = ["Databento"]

_ID: Final = "databento"
HOST: Final = "hist.databento.com"
#: The schema read: one bar for each UTC day.
SCHEMA: Final = "ohlcv-1d"
RANGE_PATH: Final = request_path("v0", "metadata.get_dataset_range")
BARS_PATH: Final = request_path("v0", "timeseries.get_range")
RESOLVE_PATH: Final = request_path("v0", "symbology.resolve")
#: The symbol types a series id may name; the first is the default.
SYMBOL_TYPES: Final = ("raw_symbol", "continuous")
#: The User Agreement's own words (effective January 31, 2024), read
#: 2026-12-22, and what follows from its §9.3 for data a user keeps.
DATABENTO_NOTICE: Final = (
    'Databento User Agreement (§1.5(e)): "Customer agrees to limit all use of '
    "Third-Party Data by itself and its Authorized Users to internal Customer "
    'purposes and not to engage in any Redistribution of Third-Party Data". '
    'When the account ends (§9.3), "Customer may no longer download, access, '
    'or use any Third-Party Data": delete what was kept. Databento bills the '
    "account for what each time-series request sends."
)
DATABENTO_TERMS: Final = Terms(
    licence=LicenceClass.BYOK,
    terms_url="https://databento.com/legal/user-agreement",
    checked=dt.date(2026, 12, 22),
    attribution="Data Provided by Databento (databento.com).",
    notice=DATABENTO_NOTICE,
    llm_use=LlmUse.UNCLEAR,
    cache=CachePolicy.ALLOWED,
)
#: Databento's self-serve plans (read 2026-12-22). One agreement and one set
#: of rate limits cover them all, so they differ here in name only.
DATABENTO_PLANS: Final = tuple(
    Plan(name=name, storage=True, processing=True, models=True)
    for name in ("usage_based", "standard", "plus", "unlimited")
)
BAR_NOTE: Final = (
    "bar_basis: one bar for each UTC day, built from the dataset's own trades "
    "and dated by that day; it is not an exchange session's bar and holds no "
    "official closing or settlement price"
)
PRICE_NOTE: Final = (
    "price_basis: prices as traded, with no adjustment for a split, a dividend "
    "or a contract roll"
)
_PRICE_UNIT: Final = UnitRecord(
    text="Price in the instrument's own currency", kind=UnitKind.MONEY
)
_VOLUME_UNIT: Final = UnitRecord(text="Units traded", kind=UnitKind.COUNT)
_COLUMNS: Final = (
    ("open", _PRICE_UNIT),
    ("high", _PRICE_UNIT),
    ("low", _PRICE_UNIT),
    ("close", _PRICE_UNIT),
    ("volume", _VOLUME_UNIT),
)
_DAY_COLUMN: Final = "ts_event"
#: The cells a synthetic recording keeps: the day, and a symbol the request named.
_KEPT_CELLS: Final = frozenset({_DAY_COLUMN, "symbol"})
_DATASET: Final = re.compile(r"[A-Z0-9]{2,16}\.[A-Z0-9]{2,16}")
_SYMBOL: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9._+*=@/^-]{0,63}")
_INSTANT: Final = re.compile(r"(\d{4}-\d{2}-\d{2})(T[0-9:.]+)?Z?")
_NONZERO: Final = re.compile(r"[1-9]")
#: A day's first instant, as Databento writes one (``pretty_ts``).
_MIDNIGHT: Final = "T00:00:00." + "0" * 9 + "Z"
_ALL_SYMBOLS: Final = "ALL_SYMBOLS"
_ONE_DAY: Final = dt.timedelta(days=1)
#: The statuses of a bars request that symbology explains: an unknown symbol.
_ASK_SYMBOLOGY: Final = frozenset({400, 404, 422})
_HTTP_BAD_REQUEST: Final = 400
_HTTP_UNAUTHORIZED: Final = 401
_HTTP_PAYMENT: Final = 402
_HTTP_FORBIDDEN: Final = 403
_HTTP_NOT_FOUND: Final = 404
_HTTP_TOO_MANY: Final = 429
_MANY_VENUES: Final = (
    "databento sent more than one bar for a day: the dataset reports each of "
    "its venues apart, or the symbol names more than one instrument; ask a "
    "single venue's dataset (XNAS.ITCH, say) and one instrument"
)


@dataclass(frozen=True, slots=True)
class _Target:
    """What a series id names: a dataset, a symbol and the symbol's type."""

    series_id: str
    dataset: str
    symbol: str
    stype: str


def _target(series_id: str) -> _Target:
    """Read ``<DATASET>:<SYMBOL>[:<type>]``, refusing what cannot be one series."""
    parts = series_id.split(":")
    if len(parts) not in {2, 3}:
        msg = (
            "a databento series is <DATASET>:<SYMBOL>, optionally followed by "
            ":continuous, such as XNAS.ITCH:AAPL or GLBX.MDP3:ES.c.0:continuous"
        )
        raise DataError(msg, provider=_ID)
    dataset, symbol = parts[0], parts[1]
    stype = parts[2] if len(parts) == 3 else SYMBOL_TYPES[0]  # noqa: PLR2004 - three parts
    if not _DATASET.fullmatch(dataset):
        msg = "a databento dataset is a code in upper case, such as XNAS.ITCH"
        raise DataError(msg, provider=_ID)
    if not _SYMBOL.fullmatch(symbol) or symbol == _ALL_SYMBOLS:
        msg = "a databento series names one symbol, such as AAPL or ES.c.0"
        raise DataError(msg, provider=_ID)
    if stype not in SYMBOL_TYPES:
        msg = (
            f"a databento symbol's type is one of {', '.join(SYMBOL_TYPES)}: a "
            "parent symbol names many instruments for a day"
        )
        raise DataError(msg, provider=_ID)
    return _Target(series_id, dataset, symbol, stype)


def _one(query: Query) -> _Target:
    if len(query.series) != 1:
        msg = "fetch one Databento symbol at a time"
        raise DataError(msg, provider=_ID)
    return _target(query.series[0])


def _range_request(target: _Target) -> Request:
    return Request(
        host=HOST,
        path=RANGE_PATH,
        params=(("dataset", target.dataset),),
        series=target.series_id,
        expects="json",
    )


def _bars_request(
    target: _Target, start: dt.date | None, end: dt.date | None
) -> Request:
    """Ask the daily bars from ``start`` up to, not including, ``end``."""
    body = {
        "dataset": target.dataset,
        "symbols": target.symbol,
        "schema": SCHEMA,
        "stype_in": target.stype,
        "encoding": "csv",
        "pretty_px": "true",
        "pretty_ts": "true",
    }
    return _dated(BARS_PATH, body, ("start", start), ("end", end), target, "csv")


def _resolve_request(
    target: _Target, start: dt.date | None, end: dt.date | None
) -> Request:
    """Ask which instrument the symbol named from ``start`` up to ``end``."""
    body = {
        "dataset": target.dataset,
        "symbols": target.symbol,
        "stype_in": target.stype,
        "stype_out": "instrument_id",
    }
    return _dated(
        RESOLVE_PATH, body, ("start_date", start), ("end_date", end), target, "json"
    )


def _dated(  # noqa: PLR0913, PLR0917 - one form: a path, its fields and its two dates
    path: str,
    body: dict[str, str],
    start: tuple[str, dt.date | None],
    end: tuple[str, dt.date | None],
    target: _Target,
    expects: str,
) -> Request:
    for name, day in (start, end):
        if day is not None:
            body[name] = day.isoformat()
    return Request(
        host=HOST,
        path=path,
        method="POST",
        body=body,
        form=True,
        series=target.series_id,
        expects=expects,
    )


def _case(response: Response) -> str:
    """Return the ``case`` a Databento error names, lower-cased; never its message."""
    try:
        parsed = response.json()
    except ValueError:
        return ""
    detail = parsed.get("detail") if isinstance(parsed, dict) else None
    found = detail.get("case") if isinstance(detail, dict) else None
    return found[:64].casefold() if isinstance(found, str) else ""


def _instant(raw: object) -> tuple[dt.date, bool]:
    """Read a UTC timestamp as its date and whether it is that day's midnight."""
    matched = _INSTANT.fullmatch(raw) if isinstance(raw, str) else None
    if matched is None:
        msg = "databento sent a time it does not document"
        raise ResponseError(msg, provider=_ID)
    try:
        day = dt.date.fromisoformat(matched.group(1))
    except ValueError:
        msg = "databento sent a date that is not one"
        raise ResponseError(msg, provider=_ID) from None
    return day, _NONZERO.search(matched.group(2) or "") is None


def _available(response: Response, series_id: str) -> tuple[dt.date, dt.date]:
    """Return the whole UTC days a key may read: the first, and the day after the last.

    Databento answers the range "given the user's entitlements", for the
    dataset and for each schema; the daily bars' own range is read where it
    is given. A dataset whose schemas hold no daily bars has no such series.
    """
    body = s.body_object(response, _ID)
    span: object = body
    schemas = body.get("schema")
    if isinstance(schemas, dict):
        span = schemas.get(SCHEMA)
        if span is None:
            raise SeriesNotFoundError(_ID, series_id)
    if not isinstance(span, dict):
        msg = "databento sent a range that is not an object"
        raise ResponseError(msg, provider=_ID)
    first, whole = _instant(span.get("start"))
    last, _ = _instant(span.get("end"))
    return (first if whole else first + _ONE_DAY), last


def _window(
    available: tuple[dt.date, dt.date], template: Request
) -> tuple[dt.date, dt.date] | None:
    """Cut the window a request asks to the days available, or ``None`` for none."""
    first, last = available
    asked = template.body
    start = (
        max(first, dt.date.fromisoformat(asked["start"])) if "start" in asked else first
    )
    end = min(last, dt.date.fromisoformat(asked["end"])) if "end" in asked else last
    return (start, end) if start < end else None


def _table(response: Response) -> list[list[str]]:
    """Read a CSV body as rows of cells, the header first; blank lines dropped."""
    try:
        lines = response.body.decode("utf-8-sig").splitlines()
        return [row for row in csv.reader(lines) if row]
    except (UnicodeDecodeError, csv.Error):
        msg = "databento sent daily bars that are not CSV"
        raise ResponseError(msg, provider=_ID) from None


def _bars(response: Response) -> list[tuple[dt.date, tuple[float | None, ...]]]:
    """Read the daily bars of an answer: each one's UTC day and its five values."""
    rows = _table(response)
    if not rows:
        return []
    header = [cell.strip() for cell in rows[0]]
    wanted = (_DAY_COLUMN, *(name for name, _ in _COLUMNS))
    missing = [name for name in wanted if name not in header]
    if missing:
        msg = f"databento sent daily bars without a {missing[0]} column"
        raise ResponseError(msg, provider=_ID)
    at = {name: header.index(name) for name in wanted}
    bars: list[tuple[dt.date, tuple[float | None, ...]]] = []
    for row in rows[1:]:
        if len(row) != len(header):
            msg = "databento sent a daily bar with cells its header does not name"
            raise ResponseError(msg, provider=_ID)
        day, _ = _instant(row[at[_DAY_COLUMN]].strip())
        bars.append((day, tuple(s.number(row[at[name]], _ID) for name, _ in _COLUMNS)))
    return bars


def _mapped(response: Response, target: _Target) -> list[tuple[dt.date, dt.date]]:
    """Return the spans over which the dataset maps the symbol to an instrument."""
    result = s.body_object(response, _ID).get("result")
    found = result.get(target.symbol) if isinstance(result, dict) else None
    return sorted(
        (_instant(item.get("d0"))[0], _instant(item.get("d1"))[0])
        for item in (found if isinstance(found, list) else ())
        if isinstance(item, dict) and item.get("s") not in {None, ""}
    )


def _notes(target: _Target, available: tuple[dt.date, dt.date]) -> list[str]:
    first, last = available
    notes = [BAR_NOTE, PRICE_NOTE, f"symbol_type: {target.stype}"]
    if first < last:
        notes.append(
            f"available: daily bars from {first.isoformat()} to "
            f"{(last - _ONE_DAY).isoformat()} under this key"
        )
    return notes


class Databento(DataProvider):
    """Databento's historical API: daily bars of one symbol of one dataset."""

    info = ProviderInfo(
        id=_ID,
        name="Databento",
        homepage="https://databento.com",
        terms=DATABENTO_TERMS,
        capabilities=(Capability.FETCH, Capability.DESCRIBE),
        auth=Authentication.key("Authorization", KeyPlacement.HEADER, scheme="Basic"),
        hosts=(HOST,),
        # 20 metadata requests a second for a team, the tightest of the three
        # limits Databento publishes; every request is held to it.
        rate_limits=(RateLimit(requests=20, per="second"),),
        plans=DATABENTO_PLANS,
        ttl_seconds=86_400,
    )
    cases = (
        Case(
            name="fetch_ok",
            operation=Capability.FETCH,
            argument=Query(
                series=("XNAS.ITCH:AAPL",),
                start=dt.date(2025, 11, 3),
                end=dt.date(2025, 12, 12),
                max_observations=24,
            ),
        ),
        Case(
            name="fetch_continuous",
            operation=Capability.FETCH,
            argument=Query(
                series=("GLBX.MDP3:ES.c.0:continuous",),
                start=dt.date(2025, 11, 3),
                end=dt.date(2025, 12, 12),
                max_observations=24,
            ),
        ),
        Case(
            name="describe_ok",
            operation=Capability.DESCRIBE,
            argument="XNAS.ITCH:AAPL",
        ),
        Case(
            name="empty_window",
            operation=Capability.FETCH,
            argument=Query(
                series=("XNAS.ITCH:AAPL",),
                start=dt.date(1900, 1, 1),
                end=dt.date(1900, 1, 10),
                max_observations=24,
            ),
        ),
        Case(
            name="error_not_found",
            operation=Capability.FETCH,
            # A symbol of a ticker's shape that no listing holds: what a typing
            # slip looks like, where a longer one may be refused as malformed.
            argument=Query(
                series=("XNAS.ITCH:ZZZZQQZZ",),
                start=dt.date(2025, 12, 1),
                end=dt.date(2025, 12, 12),
                max_observations=24,
            ),
            expect=SeriesNotFoundError,
        ),
        Case(
            name="error_unauthorized",
            operation=Capability.FETCH,
            argument=Query(
                series=("XNAS.ITCH:AAPL",),
                start=dt.date(2025, 12, 1),
                end=dt.date(2025, 12, 12),
                max_observations=24,
            ),
            expect=CredentialError,
            invalid_key=True,
        ),
        Case(
            name="error_rate_limited",
            operation=Capability.FETCH,
            argument=Query(
                series=("XNAS.ITCH:AAPL",),
                start=dt.date(2025, 12, 1),
                end=dt.date(2025, 12, 12),
                max_observations=24,
            ),
            expect=RateLimitError,
            simulate=429,
        ),
        Case(
            name="error_unavailable",
            operation=Capability.FETCH,
            argument=Query(
                series=("XNAS.ITCH:AAPL",),
                start=dt.date(2025, 12, 1),
                end=dt.date(2025, 12, 12),
                max_observations=24,
            ),
            expect=TransportError,
            simulate=503,
        ),
    )

    # --- fetch ---------------------------------------------------------------

    def build_requests(self, query: Query) -> Sequence[Request]:
        """Ask the dataset's range, then the bars of the window as it was asked.

        :meth:`exchange` sends the second cut to the days the range allows.
        """
        target = _one(query)
        end = None if query.end is None else query.end + _ONE_DAY
        return (_range_request(target), _bars_request(target, query.start, end))

    def build_describe(self, series_id: str) -> Sequence[Request]:
        """Ask the dataset's range, then what the symbol names over all of it."""
        target = _target(series_id)
        return (_range_request(target), _resolve_request(target, None, None))

    def exchange(
        self,
        requests: Sequence[Request],
        *,
        key: KeyArgument,
        transport: Transport | None,
    ) -> Sequence[Response]:
        """Send the range, then the bars or the symbology the range allows.

        The answers come back one to a request built, then one more when the
        symbology was asked after the bars. Where the window holds no day the
        key may read, no bars are asked and the symbology's answer stands in
        their place, which the hooks know from the range and the window. A
        symbol the dataset never had is ``SeriesNotFoundError`` here, so an
        empty table always means a symbol with no bar in the window.
        """
        if len(requests) != 2 or requests[0].path != RANGE_PATH:  # noqa: PLR2004 - a pair
            msg = "databento asks a dataset's range and one question of it"
            raise self._contract(msg)
        asked, template = requests
        active = transport if transport is not None else default_transport()
        ranged = active.send(self.info, asked, key=key)
        self._check_status(asked, ranged)
        target = _target(asked.series or "")
        available = _available(ranged, target.series_id)
        if template.path == RESOLVE_PATH:
            return (ranged, self._known(active, target, available, key))
        window = _window(available, template)
        if window is None:
            return (ranged, self._known(active, target, available, key))
        dates = {"start": window[0].isoformat(), "end": window[1].isoformat()}
        bars = replace(template, body={**template.body, **dates})
        answer = active.send(self.info, bars, key=key)
        if (
            not answer.ok
            and answer.status in _ASK_SYMBOLOGY
            and self.classify_error(bars, answer) is None
        ):
            # Databento's table gives 404 to "a requested symbol does not
            # exist" and 422 to a request it will not process: the symbology
            # says which this is. A symbol it knows had no bar to find (404),
            # or was refused for another reason, which the status check names.
            known = self._known(active, target, available, key)
            if answer.status == _HTTP_NOT_FOUND:
                return (ranged, Response(200, b"", answer.retrieved_at), known)
        self._check_status(bars, answer)
        if _bars(answer):
            return (ranged, answer)
        return (ranged, answer, self._known(active, target, available, key))

    def _known(
        self,
        active: Transport,
        target: _Target,
        available: tuple[dt.date, dt.date],
        key: KeyArgument,
    ) -> Response:
        """Ask the symbology over the whole range; fail for a symbol it never had."""
        first, last = available
        request = _resolve_request(target, first, max(last, first + _ONE_DAY))
        response = active.send(self.info, request, key=key)
        self._check_status(request, response)
        if not _mapped(response, target):
            raise SeriesNotFoundError(_ID, target.series_id)
        return response

    def parse(self, responses: Sequence[Response], query: Query) -> Table:
        """Read the daily bars as a table by UTC day; none is an empty table."""
        target = _one(query)
        available = _available(responses[0], target.series_id)
        asked = _window(available, self.build_requests(query)[1])
        by_day: dict[dt.date, tuple[float | None, ...]] = {}
        for day, values in _bars(responses[1]) if asked is not None else ():
            if day in by_day:
                raise DataError(_MANY_VENUES, provider=_ID)
            by_day[day] = values
        index = tuple(sorted(by_day))
        columns = tuple(
            ColumnMeta(
                name=name,
                unit=unit,
                seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            )
            for name, unit in _COLUMNS
        )
        data = tuple(
            tuple(by_day[day][position] for day in index)
            for position in range(len(_COLUMNS))
        )
        meta = TableMeta(
            provider=_ID,
            table_id=target.series_id,
            title=f"Databento {target.dataset} {target.symbol} daily bars",
            dataset=target.dataset,
            frequency=ObservationFrequency.DAILY,
            source_dating=DateConvention.PERIOD_START,
            terms=self.info.terms,
            retrieved_at=max(response.retrieved_at for response in responses),
            notes=tuple(_notes(target, available)),
        )
        return Table(index, columns, data, meta)

    def parse_describe(
        self, responses: Sequence[Response], series_id: str
    ) -> SeriesMeta:
        """Describe a symbol's daily bars: the days readable and the days it names."""
        target = _target(series_id)
        available = _available(responses[0], series_id)
        spans = _mapped(responses[1], target)
        if not spans:
            raise SeriesNotFoundError(_ID, series_id)
        notes = _notes(target, available)
        notes.append(
            f"symbol_mapped: {spans[0][0].isoformat()} to {spans[-1][1].isoformat()}"
        )
        return SeriesMeta(
            provider=_ID,
            series_id=series_id,
            dataset=target.dataset,
            title=f"Databento {target.dataset} {target.symbol} daily bars",
            unit=_PRICE_UNIT,
            frequency=ObservationFrequency.DAILY,
            seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            source_dating=DateConvention.PERIOD_START,
            terms=self.info.terms,
            retrieved_at=max(response.retrieved_at for response in responses),
            notes=tuple(notes),
        )

    # --- errors, recording & synthesis ---------------------------------------

    def classify_error(self, request: Request, response: Response) -> DataError | None:  # noqa: PLR0911 - one return for each kind of refusal
        """Map Databento's statuses and error cases; no word of the body is quoted."""
        status = response.status
        if response.ok:
            return None
        case = _case(response)
        if status == _HTTP_UNAUTHORIZED or (
            status == _HTTP_BAD_REQUEST and case.startswith("auth")
        ):
            msg = (
                f"databento refused the API key (HTTP {status}): set "
                "DATABENTO_API_KEY or run pyeconomics keys set databento"
            )
            return CredentialError(msg, provider=_ID)
        if status == _HTTP_PAYMENT:
            msg = (
                "databento refused the request (HTTP 402): the account's payment "
                "details need attention at databento.com"
            )
            return CredentialError(msg, provider=_ID)
        if status == _HTTP_FORBIDDEN or "license" in case or "entitle" in case:
            msg = (
                f"databento refused the request (HTTP {status}): the key or the "
                "account's plan does not cover this dataset or these days"
            )
            return CredentialError(msg, provider=_ID)
        if status == _HTTP_TOO_MANY:
            wait = retry_after_seconds(
                response.header("retry-after"), response.retrieved_at
            )
            msg = "databento is rate limiting requests (HTTP 429)"
            return RateLimitError(msg, provider=_ID, retry_after=wait)
        if request.path != BARS_PATH and status in _ASK_SYMBOLOGY:
            # The range takes a dataset and the symbology a symbol of it, with
            # dates the range gave: what either refuses is one it does not have.
            return SeriesNotFoundError(_ID, request.series or request.path)
        return None

    def trim_recording(
        self, request: Request, response: Response, query: Query
    ) -> Response:
        """Keep the daily range, the symbol's first and last span and the last bars."""
        if not response.ok or not response.body.strip():
            return response
        if request.path == BARS_PATH:
            rows = _table(response)
            return replace(
                response,
                body=_csv_bytes([*rows[:1], *rows[1:][-query.max_observations :]]),
            )
        body = s.body_object(response, _ID)
        if request.path == RANGE_PATH:
            kept: dict[str, Any] = {name: body.get(name) for name in ("start", "end")}
            if isinstance(body.get("schema"), dict):
                kept["schema"] = {
                    name: span
                    for name, span in body["schema"].items()
                    if name == SCHEMA
                }
            return replace(response, body=_json_bytes(kept))
        result = body.get("result")
        if isinstance(result, dict):
            body["result"] = {
                name: [*spans[:1], *spans[1:][-1:]]
                if isinstance(spans, list)
                else spans
                for name, spans in result.items()
            }
        return replace(response, body=_json_bytes(body))

    def synthesize(
        self, request: Request, response: Response, *, seed: str
    ) -> Response:
        """Replace every price, volume and identifier; keep the days and the shape.

        A range keeps its days and loses the time of day of each end: that
        instant is when the key's own entitlements let the data be read, which
        is the account's and no test's.
        """
        if not response.body.strip():
            return response
        if request.path == RANGE_PATH:
            if not response.ok:
                return response
            return replace(response, body=_synth_range(s.body_object(response, _ID)))
        if request.path == BARS_PATH:
            return replace(response, body=_synth_bars(_table(response), seed))
        return replace(
            response, body=_synth_symbology(s.body_object(response, _ID), seed)
        )


def _json_bytes(value: object) -> bytes:
    return json.dumps(value, separators=(",", ":")).encode()


def _synth_range(body: dict[str, Any]) -> bytes:
    """Set each span's end to its day's midnight; the provider reads the day alone.

    The starts are the days Databento publishes for a dataset. An end is the
    instant, to the microsecond, up to which this key could read when it
    asked.
    """
    schemas = body.get("schema")
    spans = [body, *(schemas.values() if isinstance(schemas, dict) else ())]
    for span in spans:
        if not isinstance(span, dict):
            continue
        end = span.get("end")
        matched = _INSTANT.fullmatch(end) if isinstance(end, str) else None
        if matched is not None:
            span["end"] = f"{matched.group(1)}{_MIDNIGHT}"
    return _json_bytes(body)


class _Lines:
    """The lines a CSV writer makes, kept in memory."""

    def __init__(self) -> None:
        self.parts: list[str] = []

    def write(self, text: str) -> None:
        self.parts.append(text)


def _csv_bytes(rows: Sequence[Sequence[str]]) -> bytes:
    lines = _Lines()
    csv.writer(lines, lineterminator="\n").writerows(rows)
    return "".join(lines.parts).encode()


def _same(original: str, value: float) -> bool:
    try:
        return float(original) == value
    except ValueError:
        return False


def _made(seed: str, index: int, original: str, *, base: float, span: float) -> float:
    """Return a deterministic price that is never the one the source sent."""
    value = round(base + span * synthetic_value(seed, index), 2)
    return round(value + 0.01, 2) if _same(original, value) else value


def _whole(seed: str, index: int, original: str, *, base: int, span: int) -> str:
    """Return a deterministic whole number that is never the one the source sent."""
    value = base + int(span * synthetic_value(seed, index))
    return str(value + 1 if _same(original, value) else value)


def _synth_bars(rows: list[list[str]], seed: str) -> bytes:
    """Invent each bar's cells: a coherent bar, and made-up identifiers."""
    header = [cell.strip() for cell in rows[0]] if rows else []
    out = rows[:1]
    for position, row in enumerate(rows[1:]):
        cells = dict(zip(header, row, strict=False))
        at = position * 5
        opened = _made(seed, at, cells.get("open", ""), base=100.0, span=20.0)
        low = _made(seed, at + 1, cells.get("low", ""), base=opened - 2.0, span=1.5)
        high = _made(seed, at + 2, cells.get("high", ""), base=opened + 0.5, span=2.0)
        close = _made(seed, at + 3, cells.get("close", ""), base=low, span=high - low)
        made = {
            "open": f"{opened:.9f}",
            "high": f"{high:.9f}",
            "low": f"{low:.9f}",
            "close": f"{close:.9f}",
            "volume": _whole(
                seed, at + 4, cells.get("volume", ""), base=100_000, span=500_000
            ),
        }
        # A cell beyond the header is dropped; an empty one stays empty, as a
        # price Databento does not have is sent.
        out.append(
            [
                cell
                if name in _KEPT_CELLS or not cell.strip()
                else made.get(name) or _whole(seed, at + column, cell, base=1, span=97)
                for column, (name, cell) in enumerate(zip(header, row, strict=False))
            ]
        )
    return _csv_bytes(out)


def _synth_symbology(body: dict[str, Any], seed: str) -> bytes:
    """Keep the symbols, their types and spans; invent each instrument's id."""
    result = body.get("result")
    made: dict[str, Any] = {}
    for name, spans in result.items() if isinstance(result, dict) else ():
        made[name] = [
            {
                "d0": span.get("d0"),
                "d1": span.get("d1"),
                "s": _whole(seed, position, str(span.get("s")), base=1_000, span=9_000),
            }
            for position, span in enumerate(spans if isinstance(spans, list) else ())
            if isinstance(span, dict)
        ]
    kept = ("symbols", "stype_in", "stype_out", "start_date", "end_date")
    out = {"result": made, **{name: body[name] for name in kept if name in body}}
    for name in ("partial", "not_found"):
        if isinstance(body.get(name), list):
            out[name] = body[name]
    return _json_bytes(out)
