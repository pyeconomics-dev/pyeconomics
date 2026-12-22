# src/pyeconomics/data/providers/eodhd.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""EODHD: bring-your-own-key prices, corporate actions and statements (ADR-0014).

Reads EODHD's REST API (``https://eodhd.com/api``) with the user's own API
token (``EODHD_API_KEY``). EODHD takes the token only as the query parameter
``api_token``, so the transport attaches it there and the redaction layer
scrubs it by name and by value everywhere else. Intraday bars, live quotes and
the bulk endpoints stay out of scope (ROADMAP §6; ADR-0014 decision 11).

Series ids
----------
A symbol is EODHD's own, ``<CODE>.<EXCHANGE>`` (``AAPL.US``, ``BP.LSE``,
``GSPC.INDX``); EODHD reads a symbol without a suffix as a US one.

- ``<symbol>`` or ``eod:<symbol>``: daily end-of-day bars as a
  :class:`~pyeconomics.data.Table` with columns ``open``, ``high``, ``low``,
  ``close``, ``volume`` and ``adj_close``. The prices are as traded;
  ``adj_close`` is adjusted for splits and dividends and ``volume`` for splits,
  as the frame's notes say. :class:`EodhdQuery` also takes ``period`` in
  ``daily``, ``weekly`` or ``monthly``; EODHD dates a week or a month by its
  first trading day, and the frame indexes it by its last day.
- ``dividends:<symbol>``: dividends per share as a table indexed by the
  ex-dividend date, with columns ``value`` (adjusted for splits) and
  ``unadjusted_value``.
- ``splits:<symbol>``: splits as a table indexed by the ex-split date, with
  columns ``ratio`` (new shares for one old share), ``new_shares`` and
  ``old_shares``.
- ``income_statement:<symbol>``, ``balance_sheet:<symbol>`` and
  ``cash_flow:<symbol>``: annual statements as a table indexed by the fiscal
  period's end, one column for each of EODHD's line items under EODHD's own
  name. End the id with ``:quarterly`` for quarterly statements
  (``income_statement:AAPL.US:quarterly``). The frame's notes give the period,
  the basis and the reporting currency, which is the unit of every line item
  but a count of shares. EODHD's documentation does not say whether its
  figures are as reported or restated, and the basis note says so.

``search`` queries ``/api/search/<text>``; ``describe`` asks the same endpoint
for the symbol's own row (one API call, where a fundamentals request costs
ten). EODHD's search lists active tickers only and no index of its ``INDX``
exchange, so ``describe`` does not find a delisted ticker or such an index
whose history ``fetch`` still reads.

Terms and plans (read 2026-12-22)
---------------------------------
- **Terms & Conditions** (https://eodhd.com/financial-apis/terms-conditions,
  undated): ``byok``. "Non-Professional Users are permitted to store,
  manipulate, and analyze the data for private, non-commercial purposes", and
  may not sell, redistribute or display it; anyone using it "As part of a
  business activity" is a Professional User, who needs a commercial plan,
  whose internal-use package keeps the data inside one company. Storage and
  analysis are allowed (``cache`` allowed; every plan ``storage`` and
  ``models``). The terms say nothing about use with AI, so ``llm_use`` is
  ``unclear``; nothing about attribution, so the attribution is pyeconomics'
  own wording; and nothing about tracking usage (``usage_opt_in`` false).
- **Pricing** (https://eodhd.com/pricing) and **API limits**
  (https://eodhd.com/financial-apis/api-limits): ``free`` (20 API calls a day,
  20 requests a minute, the past year of data), ``subscription`` (every paid
  personal or commercial package: from 100,000 API calls a day, 1,000 requests
  a minute) and ``enterprise`` (no daily limit, 1,000 requests a minute). The
  day's count resets at midnight GMT. A request is not a call: an end-of-day,
  dividend, split or search request costs 1 call and a fundamentals request
  10, whatever its filter. pyeconomics counts requests, so EODHD's own count
  runs ahead of the usage ledger's for statements.
- **Limit answers:** HTTP 402 when the day's calls are spent (``RateLimitError``,
  ``upstream-rate-limited``) and HTTP 429 with ``Retry-After`` past the
  minute's requests. HTTP 401 is a missing or wrong token, 403 a token whose
  plan lacks the data, 404 a ticker EODHD does not carry (a failed lookup is
  still billed).
- **Authentication:** the query parameter ``api_token``. EODHD's documentation
  names no environment variable, so the provider declares no alias.

Examples
--------
>>> Eodhd.info.id, Eodhd.info.terms.licence.value, Eodhd.info.terms.llm_use.value
('eodhd', 'byok', 'unclear')
>>> tuple(plan.name for plan in Eodhd.info.plans)
('free', 'subscription', 'enterprise')
>>> EodhdQuery(series=("AAPL.US",), period="monthly").period
'monthly'

"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Final, Literal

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
    SERIES_ID_PATTERN,
    Authentication,
    Capability,
    Case,
    DataProvider,
    KeyPlacement,
    Plan,
    ProviderInfo,
    Query,
    RateLimit,
    SearchHit,
)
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
    Weekday,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

__all__ = ["Eodhd"]

_ID: Final = "eodhd"
HOST: Final = "eodhd.com"
#: The use the terms give a subscriber, quoted from EODHD's Terms & Conditions
#: as read on 2026-12-22 (the page carries no date of its own).
EODHD_NOTICE: Final = (
    'EODHD Terms & Conditions: "Non-Professional Users are permitted to store, '
    "manipulate, and analyze the data for private, non-commercial purposes. "
    "However, they are prohibited from: [...] Selling, reselling, retransmitting, "
    "redistributing, displaying, or granting access to the Information or "
    'Services, whether in its original or repackaged form." Use as part of a '
    "business activity needs one of EODHD's commercial plans."
)
EODHD_TERMS: Final = Terms(
    licence=LicenceClass.BYOK,
    terms_url="https://eodhd.com/financial-apis/terms-conditions",
    checked=dt.date(2026, 12, 22),
    attribution="Source: EODHD (eodhd.com).",
    notice=EODHD_NOTICE,
    llm_use=LlmUse.UNCLEAR,
    cache=CachePolicy.ALLOWED,
)
#: EODHD's plans by their limits, the free tier first (read 2026-12-22). Every
#: paid personal or commercial package shares ``subscription``'s limits.
EODHD_PLANS: Final = (
    Plan(
        name="free",
        per_minute=20,
        per_day=20,
        storage=True,
        processing=True,
        models=True,
    ),
    Plan(
        name="subscription",
        per_minute=1_000,
        per_day=100_000,
        storage=True,
        processing=True,
        models=True,
    ),
    Plan(
        name="enterprise",
        per_minute=1_000,
        storage=True,
        processing=True,
        models=True,
    ),
)
#: Recorded on every table of bars: what EODHD adjusts and what it does not.
ADJUSTMENT_NOTE: Final = (
    "adjustment_basis: open, high, low and close are as traded; adj_close is "
    "adjusted for splits and dividends; volume is adjusted for splits"
)
#: Recorded on every table of dividends.
DIVIDEND_NOTES: Final = (
    "event_date: rows are indexed by the ex-dividend date",
    "adjustment_basis: value is adjusted for splits; unadjusted_value is as declared",
)
#: Recorded on every statement: EODHD's documentation states no basis.
BASIS_NOTE: Final = (
    "basis: the source does not say whether its figures are as reported or restated"
)
_PRICE_UNIT: Final = UnitRecord(text="Currency per share", kind=UnitKind.MONEY)
_ADJ_PRICE_UNIT: Final = UnitRecord(
    text="Adjusted currency per share", kind=UnitKind.MONEY
)
_VOLUME_UNIT: Final = UnitRecord(text="Shares traded", kind=UnitKind.COUNT)
_SHARES_UNIT: Final = UnitRecord(text="Shares", kind=UnitKind.COUNT)
_RATIO_UNIT: Final = UnitRecord(text="New shares per old share", kind=UnitKind.RATIO)
_EOD_COLUMNS: Final = (
    ("open", "open", _PRICE_UNIT),
    ("high", "high", _PRICE_UNIT),
    ("low", "low", _PRICE_UNIT),
    ("close", "close", _PRICE_UNIT),
    ("volume", "volume", _VOLUME_UNIT),
    ("adj_close", "adjusted_close", _ADJ_PRICE_UNIT),
)
_DIVIDEND_COLUMNS: Final = (
    ("value", "value"),
    ("unadjusted_value", "unadjustedValue"),
)
#: The section of EODHD's fundamentals each statement kind reads.
_STATEMENTS: Final = {
    "income_statement": "Income_Statement",
    "balance_sheet": "Balance_Sheet",
    "cash_flow": "Cash_Flow",
}
_STATEMENT_TITLES: Final = {
    "income_statement": "income statement",
    "balance_sheet": "balance sheet",
    "cash_flow": "cash flow statement",
}
#: A statement report's fields that are not line items.
_REPORT_FIELDS: Final = frozenset({"date", "filing_date", "currency_symbol"})
#: The keys EODHD's documentation and its OpenAPI file give a period's reports.
_REPORT_KEYS: Final = {"annual": ("yearly", "annual"), "quarterly": ("quarterly",)}
#: What EODHD sends for a value it does not have, under a filter.
_MISSING: Final = ("NA",)
#: Quote units EODHD names like currencies that are not ISO 4217 codes: pence,
#: South African cents and Israeli agorot.
_MINOR_UNITS: Final = frozenset({"GBX", "ZAC", "ILA"})
_BAR_PERIODS: Final = {
    "daily": ("d", ObservationFrequency.DAILY, None),
    "weekly": ("w", ObservationFrequency.WEEKLY, Weekday.FRIDAY),
    "monthly": ("m", ObservationFrequency.MONTHLY, None),
}
_SYMBOL: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}")
_CURRENCY: Final = re.compile(r"[A-Z]{3}")
_SERIES_ID: Final = re.compile(f"^{SERIES_ID_PATTERN}$")
_KINDS: Final = ("eod", "dividends", "splits", *_STATEMENTS)
_FUNDAMENTALS_PATH: Final = "/api/v1.1/fundamentals/"
_SEARCH_PATH: Final = "/api/search/"
#: The most rows EODHD's search answers, which a describe asks for: the
#: symbol's own row is one of those sharing its code on its exchange.
_SEARCH_MOST: Final = 500
#: The longest line item's name a column takes, and the longest code kept.
_MAX_NAME: Final = 128
_MAX_CODE: Final = 12
_MAX_SEARCH_RECORDED: Final = 5
_FRIDAY: Final = 4
_HTTP_UNAUTHORIZED: Final = 401
_HTTP_PAYMENT_REQUIRED: Final = 402
_HTTP_FORBIDDEN: Final = 403
_HTTP_NOT_FOUND: Final = 404
_HTTP_TOO_MANY: Final = 429


class EodhdQuery(Query):
    """An EODHD fetch query: end-of-day bars by day, week or month.

    ``period`` applies to bars only; a statement's period is part of its id.
    Intraday intervals are refused (ROADMAP §6; ADR-0014 decision 11).
    """

    period: Literal["daily", "weekly", "monthly"] = "daily"


@dataclass(frozen=True, slots=True)
class _Target:
    """A parsed series id: what to read, for which symbol and reporting period."""

    kind: str
    symbol: str
    reports: str = "annual"

    @property
    def statement(self) -> bool:
        return self.kind in _STATEMENTS


def _parse_target(series_id: str) -> _Target:
    """Read a series id into its kind, its symbol and a statement's period."""
    kind, colon, rest = series_id.partition(":")
    if not colon:
        kind, rest = "eod", series_id
    elif kind not in _KINDS:
        msg = f"eodhd ids start with one of {', '.join(_KINDS)}, then ':'"
        raise DataError(msg, provider=_ID)
    reports = "annual"
    if kind in _STATEMENTS and ":" in rest:
        rest, _, reports = rest.rpartition(":")
        if reports not in _REPORT_KEYS:
            msg = (
                "an eodhd statement id ends with ':annual' or ':quarterly', or neither"
            )
            raise DataError(msg, provider=_ID)
    if not _SYMBOL.fullmatch(rest):
        msg = "an eodhd symbol is a code and an exchange, such as AAPL.US"
        raise DataError(msg, provider=_ID)
    return _Target(kind, rest, reports)


def _code_and_exchange(symbol: str) -> tuple[str, str]:
    """Split a symbol at its last dot; EODHD reads one without a suffix as US."""
    code, dot, exchange = symbol.rpartition(".")
    return (code, exchange) if dot and code else (symbol, "US")


def _parse_day(raw: object) -> dt.date:
    """Parse the ISO date EODHD gives a row."""
    if not isinstance(raw, str):
        msg = "eodhd sent a row without a date"
        raise ResponseError(msg, provider=_ID)
    try:
        return dt.date.fromisoformat(raw.strip()[:10])
    except ValueError:
        msg = "eodhd sent a date it does not document"
        raise ResponseError(msg, provider=_ID) from None


def _period_end(day: dt.date, period: str) -> dt.date:
    """Return the last day of the week or month a bar's first trading day opens."""
    if period == "weekly":
        return day + dt.timedelta(days=(_FRIDAY - day.weekday()) % 7)
    if period == "monthly":
        return s.month_end(day.year, day.month)
    return day


def _first_day(start: dt.date, period: str) -> dt.date:
    """Return the day to ask from, so the period holding ``start`` comes whole."""
    if period == "weekly":
        return start - dt.timedelta(days=6)
    if period == "monthly":
        return start.replace(day=1)
    return start


def _rows(body: object, what: str) -> list[dict[str, Any]]:
    """Return a JSON array of objects, or fail naming what was expected."""
    rows = s.items(body, _ID, what)
    if not all(isinstance(row, dict) for row in rows):
        msg = f"eodhd sent {what} that are not objects"
        raise ResponseError(msg, provider=_ID)
    return rows


def _value(raw: object) -> float | None:
    """Read a number EODHD sends as a number or as text; nothing is ``None``."""
    return None if raw is None else s.number(raw, _ID, missing=_MISSING)


def _money(code: object, *, per_share: bool) -> UnitRecord:
    """Return a money unit in the currency EODHD names, when it is an ISO code."""
    suffix = " per share" if per_share else ""
    if isinstance(code, str) and _CURRENCY.fullmatch(code.strip()):
        name = code.strip()
        if name in _MINOR_UNITS:
            return UnitRecord(text=f"{name}{suffix}", kind=UnitKind.MONEY)
        return UnitRecord(text=f"{name}{suffix}", kind=UnitKind.MONEY, currency=name)
    return UnitRecord(text=f"Currency{suffix}", kind=UnitKind.MONEY)


def _request_spec(
    target: _Target, query: Query, period: str
) -> tuple[str, tuple[tuple[str, str], ...]]:
    """Build the path and the query parameters for one parsed target."""
    if target.statement:
        section = _STATEMENTS[target.kind]
        return (
            request_path("api", "v1.1", "fundamentals", target.symbol),
            (("filter", f"Financials::{section}"), ("fmt", "json")),
        )
    params = [("fmt", "json")]
    if target.kind == "eod" and period != "daily":
        params.append(("period", _BAR_PERIODS[period][0]))
    if query.start is not None:
        params.append(("from", _first_day(query.start, period).isoformat()))
    if query.end is not None:
        params.append(("to", query.end.isoformat()))
    endpoint = {"eod": "eod", "dividends": "div", "splits": "splits"}[target.kind]
    return request_path("api", endpoint, target.symbol), tuple(params)


def _counts_shares(name: str) -> bool:
    """Whether a line item is a count of shares, not money: EODHD names one so."""
    return name.casefold().endswith("sharesoutstanding")


def _reports(
    body: dict[str, Any], reports: str
) -> list[tuple[dt.date, dict[str, Any]]]:
    """Return a statement's reports of one period, each with its period's end.

    EODHD's documentation shows an object keyed by date under ``yearly`` or
    ``quarterly``; its OpenAPI file shows an array under ``annual``. Both read.
    """
    found: object = None
    for key in _REPORT_KEYS[reports]:
        found = body.get(key)
        if found is not None:
            break
    if found is None:
        return []
    if isinstance(found, dict):
        pairs = list(found.items())
    elif isinstance(found, list):
        pairs = [(None, row) for row in found]
    else:
        msg = "eodhd sent statement reports that are neither an object nor an array"
        raise ResponseError(msg, provider=_ID)
    out: list[tuple[dt.date, dict[str, Any]]] = []
    for key, row in pairs:
        if not isinstance(row, dict):
            msg = "eodhd sent a statement report that is not an object"
            raise ResponseError(msg, provider=_ID)
        out.append((_parse_day(row.get("date") or key), row))
    return out


def _line_items(
    reports: Sequence[tuple[dt.date, dict[str, Any]]],
) -> tuple[list[str], list[str]]:
    """Return the line items, newest report's order first, and the text fields.

    A field that holds text which is not a number in any report is not a line
    item: a table holds numbers, so the field is left out and named in a note.
    """
    names: list[str] = []
    texts: set[str] = set()
    for _, row in sorted(reports, key=lambda pair: pair[0], reverse=True):
        for name, raw in row.items():
            if name in _REPORT_FIELDS or len(name) > _MAX_NAME:
                continue
            if name not in names:
                names.append(name)
            if isinstance(raw, bool | list | dict):
                texts.add(name)
            elif isinstance(raw, str):
                try:
                    _value(raw)
                except ResponseError:
                    texts.add(name)
    return [name for name in names if name not in texts], sorted(texts)


def _synth_float(
    seed: str, idx: int, original: object, *, base: float, span: float
) -> float:
    """Return a deterministic float guaranteed not to equal ``original``."""
    value = round(base + span * synthetic_value(seed, idx), 4)
    if (
        isinstance(original, int | float)
        and not isinstance(original, bool)
        and float(value) == float(original)
    ):
        value = round(value + 0.0137, 4)
    return value


def _synth_text(seed: str, idx: int, original: str) -> str | None:
    """Return a number as text in place of one; keep a code, drop other text."""
    try:
        observed = _value(original)
    except ResponseError:
        return _code(original)
    if observed is None:
        return original  # an empty text or the marker for a missing value
    made = f"{1e8 + 9e8 * synthetic_value(seed, idx):.2f}"
    return f"{float(made) + 1.37:.2f}" if made == original else made


def _code(raw: object) -> str | None:
    """Keep a short code (a currency, a period's name); drop anything longer."""
    if isinstance(raw, str) and 0 < len(raw) <= _MAX_CODE and raw.isalnum():
        return raw
    return None


class Eodhd(DataProvider):
    """EODHD's API: end-of-day bars, dividends, splits, statements and search."""

    info = ProviderInfo(
        id=_ID,
        name="EODHD",
        homepage="https://eodhd.com",
        terms=EODHD_TERMS,
        capabilities=(Capability.FETCH, Capability.SEARCH, Capability.DESCRIBE),
        auth=Authentication.key("api_token", KeyPlacement.QUERY),
        hosts=(HOST,),
        # EODHD's published ceiling for every paid plan; the free plan's lower
        # per-minute limit and each plan's daily one come from EODHD_PLANS.
        rate_limits=(RateLimit(requests=1_000, per="minute"),),
        plans=EODHD_PLANS,
        ttl_seconds=86_400,
    )
    query_type = EodhdQuery
    cases = (
        Case(
            name="fetch_eod",
            operation=Capability.FETCH,
            argument=EodhdQuery(
                series=("AAPL.US",),
                start=dt.date(2025, 11, 1),
                end=dt.date(2025, 12, 31),
                max_observations=24,
            ),
        ),
        Case(
            name="fetch_monthly",
            operation=Capability.FETCH,
            argument=EodhdQuery(
                series=("eod:AAPL.US",),
                start=dt.date(2025, 1, 1),
                end=dt.date(2025, 12, 31),
                max_observations=12,
                period="monthly",
            ),
        ),
        Case(
            name="fetch_dividends",
            operation=Capability.FETCH,
            argument=EodhdQuery(
                series=("dividends:AAPL.US",),
                start=dt.date(2020, 1, 1),
                end=dt.date(2025, 12, 31),
                max_observations=24,
            ),
        ),
        Case(
            name="fetch_splits",
            operation=Capability.FETCH,
            argument=EodhdQuery(series=("splits:AAPL.US",), max_observations=24),
        ),
        Case(
            name="fetch_statement",
            operation=Capability.FETCH,
            argument=EodhdQuery(
                series=("income_statement:AAPL.US",), max_observations=4
            ),
        ),
        Case(
            name="fetch_statement_quarterly",
            operation=Capability.FETCH,
            argument=EodhdQuery(
                series=("balance_sheet:AAPL.US:quarterly",), max_observations=4
            ),
        ),
        Case(
            name="describe_ok",
            operation=Capability.DESCRIBE,
            argument="AAPL.US",
        ),
        Case(
            name="search_ok",
            operation=Capability.SEARCH,
            argument="apple",
        ),
        Case(
            name="empty_window",
            operation=Capability.FETCH,
            # EODHD documents that a window lying entirely in the future
            # answers HTTP 200 with an empty array.
            argument=EodhdQuery(
                series=("AAPL.US",),
                start=dt.date(2100, 1, 4),
                end=dt.date(2100, 1, 8),
                max_observations=24,
            ),
        ),
        Case(
            name="error_not_found",
            operation=Capability.FETCH,
            argument=EodhdQuery(
                series=("ZZZNOTATICKER99.US",),
                start=dt.date(2025, 12, 1),
                end=dt.date(2025, 12, 15),
                max_observations=24,
            ),
            expect=SeriesNotFoundError,
        ),
        Case(
            name="error_unauthorized",
            operation=Capability.FETCH,
            argument=EodhdQuery(
                series=("AAPL.US",),
                start=dt.date(2025, 12, 1),
                end=dt.date(2025, 12, 15),
                max_observations=24,
            ),
            expect=CredentialError,
            invalid_key=True,
        ),
        Case(
            name="error_rate_limited",
            operation=Capability.FETCH,
            argument=EodhdQuery(
                series=("AAPL.US",),
                start=dt.date(2025, 12, 1),
                end=dt.date(2025, 12, 15),
                max_observations=24,
            ),
            expect=RateLimitError,
            simulate=429,
        ),
        Case(
            name="error_unavailable",
            operation=Capability.FETCH,
            argument=EodhdQuery(
                series=("AAPL.US",),
                start=dt.date(2025, 12, 1),
                end=dt.date(2025, 12, 15),
                max_observations=24,
            ),
            expect=TransportError,
            simulate=503,
        ),
    )

    # --- fetch ---------------------------------------------------------------

    def build_requests(self, query: Query) -> Sequence[Request]:
        """Build one HTTPS request for bars, dividends, splits or a statement."""
        if len(query.series) != 1:
            msg = "fetch one EODHD symbol at a time"
            raise DataError(msg, provider=_ID)
        series_id = query.series[0]
        target = _parse_target(series_id)
        period = query.period if isinstance(query, EodhdQuery) else "daily"
        if target.kind != "eod" and period != "daily":
            msg = "eodhd's weekly and monthly periods are for end-of-day bars only"
            raise DataError(msg, provider=_ID)
        path, params = _request_spec(target, query, period)
        return (
            Request(
                host=HOST,
                path=path,
                params=params,
                series=series_id,
                expects="json",
            ),
        )

    def parse(self, responses: Sequence[Response], query: Query) -> Table:
        """Parse bars, dividends, splits or a statement into a table."""
        series_id = query.series[0]
        target = _parse_target(series_id)
        response = responses[0]
        body = response.json(provider=_ID)
        if target.statement:
            return self._parse_statement(body, series_id, target, response)
        if target.kind == "dividends":
            return self._parse_dividends(body, series_id, response)
        if target.kind == "splits":
            return self._parse_splits(body, series_id, response)
        period = query.period if isinstance(query, EodhdQuery) else "daily"
        rows = _rows(body, "end-of-day bars")
        if not rows and query.start is None and query.end is None:
            # EODHD answers a ticker it has renamed with an empty history.
            raise SeriesNotFoundError(_ID, series_id)
        return self._parse_eod(rows, series_id, period, response)

    def _parse_eod(
        self,
        rows: Sequence[dict[str, Any]],
        series_id: str,
        period: str,
        response: Response,
    ) -> Table:
        by_day: dict[dt.date, dict[str, float | None]] = {}
        for row in rows:
            day = _period_end(_parse_day(row.get("date")), period)
            by_day[day] = {
                col: _value(row.get(field)) for col, field, _ in _EOD_COLUMNS
            }
        index = tuple(sorted(by_day))
        _, frequency, week_ends_on = _BAR_PERIODS[period]
        columns = tuple(
            ColumnMeta(
                name=col,
                unit=unit,
                seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            )
            for col, _, unit in _EOD_COLUMNS
        )
        data = tuple(
            tuple(by_day[day][col] for day in index) for col, _, _ in _EOD_COLUMNS
        )
        meta = TableMeta(
            provider=_ID,
            table_id=series_id,
            title=f"EODHD {series_id} end-of-day bars",
            dataset="eod",
            frequency=frequency,
            week_ends_on=week_ends_on,
            source_dating=(
                DateConvention.POINT_IN_TIME
                if period == "daily"
                else DateConvention.PERIOD_START
            ),
            terms=self.info.terms,
            retrieved_at=response.retrieved_at,
            notes=(ADJUSTMENT_NOTE,),
        )
        return Table(index, columns, data, meta)

    def _parse_dividends(
        self, body: object, series_id: str, response: Response
    ) -> Table:
        by_day: dict[dt.date, dict[str, float | None]] = {}
        repeated: list[dt.date] = []
        currencies: list[str] = []
        for row in _rows(body, "dividends"):
            day = _parse_day(row.get("date"))
            currency = row.get("currency")
            if isinstance(currency, str) and currency.strip() not in currencies:
                currencies.append(currency.strip())
            paid = {col: _value(row.get(field)) for col, field in _DIVIDEND_COLUMNS}
            held = by_day.get(day)
            if held is None:
                by_day[day] = paid
                continue
            if day not in repeated:
                repeated.append(day)
            for col, value in paid.items():
                if value is not None:
                    held[col] = value + (held[col] or 0.0)
        index = tuple(sorted(by_day))
        unit = _money(currencies[0] if len(currencies) == 1 else None, per_share=True)
        notes = list(DIVIDEND_NOTES)
        if len(currencies) > 1:
            shown = ", ".join(sorted(code[:8] for code in currencies)[:8])
            notes.append(
                f"mixed_currencies: dividends are in {shown}; the unit names none"
            )
        if repeated:
            notes.append(
                s.dates_note(
                    "same_day_dividends",
                    "dividends with one ex-dividend date are summed",
                    sorted(repeated),
                )
            )
        columns = tuple(
            ColumnMeta(
                name=col,
                unit=unit,
                seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            )
            for col, _ in _DIVIDEND_COLUMNS
        )
        data = tuple(
            tuple(by_day[day][col] for day in index) for col, _ in _DIVIDEND_COLUMNS
        )
        meta = TableMeta(
            provider=_ID,
            table_id=series_id,
            title=f"EODHD {series_id} per share",
            dataset="dividends",
            frequency=ObservationFrequency.IRREGULAR,
            source_dating=DateConvention.POINT_IN_TIME,
            terms=self.info.terms,
            retrieved_at=response.retrieved_at,
            notes=tuple(notes),
        )
        return Table(index, columns, data, meta)

    def _parse_splits(self, body: object, series_id: str, response: Response) -> Table:
        by_day: dict[dt.date, tuple[float, float, float]] = {}
        for row in _rows(body, "splits"):
            day = _parse_day(row.get("date"))
            raw = row.get("split")
            # "2.000000/1.000000": the new shares over the old ones.
            new, _, old = raw.partition("/") if isinstance(raw, str) else ("", "", "")
            gained, held = _value(new), _value(old)
            if gained is None or not held or day in by_day:
                msg = "eodhd sent a split it does not document"
                raise ResponseError(msg, provider=_ID)
            by_day[day] = (gained / held, gained, held)
        index = tuple(sorted(by_day))
        named = (
            ("ratio", _RATIO_UNIT),
            ("new_shares", _SHARES_UNIT),
            ("old_shares", _SHARES_UNIT),
        )
        columns = tuple(
            ColumnMeta(
                name=name,
                unit=unit,
                seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            )
            for name, unit in named
        )
        data = tuple(
            tuple(by_day[day][position] for day in index)
            for position in range(len(named))
        )
        meta = TableMeta(
            provider=_ID,
            table_id=series_id,
            title=f"EODHD {series_id}",
            dataset="splits",
            frequency=ObservationFrequency.IRREGULAR,
            source_dating=DateConvention.POINT_IN_TIME,
            terms=self.info.terms,
            retrieved_at=response.retrieved_at,
            notes=("event_date: rows are indexed by the ex-split date",),
        )
        return Table(index, columns, data, meta)

    def _parse_statement(
        self, body: object, series_id: str, target: _Target, response: Response
    ) -> Table:
        if body in (None, "NA", [], {}):
            # What EODHD's filter answers for a section the ticker lacks.
            raise SeriesNotFoundError(_ID, series_id)
        if not isinstance(body, dict):
            msg = "eodhd sent a statement that is not an object"
            raise ResponseError(msg, provider=_ID)
        reports = dict(_reports(body, target.reports))
        if not reports:
            # A statement's window is not the source's: it holds no such report.
            raise SeriesNotFoundError(_ID, series_id)
        index = tuple(sorted(reports))
        items, texts = _line_items(tuple(reports.items()))
        money = _money(body.get("currency_symbol"), per_share=False)
        columns = tuple(
            ColumnMeta(
                name=name,
                unit=_SHARES_UNIT if _counts_shares(name) else money,
                seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            )
            for name in items
        )
        data = tuple(
            tuple(_value(reports[day].get(name)) for day in index) for name in items
        )
        notes = [f"period: {target.reports}", BASIS_NOTE]
        if money.currency is not None:
            notes.append(f"reporting_currency: {money.currency}")
        if texts:
            shown = ", ".join(texts[:12])
            notes.append(f"text_fields_omitted: {shown}")
        section = _STATEMENT_TITLES[target.kind]
        meta = TableMeta(
            provider=_ID,
            table_id=series_id,
            title=f"EODHD {target.symbol} {target.reports} {section}",
            dataset=target.kind,
            frequency=ObservationFrequency.IRREGULAR,
            source_dating=DateConvention.PERIOD_END,
            terms=self.info.terms,
            retrieved_at=response.retrieved_at,
            notes=tuple(notes),
        )
        return Table(index, columns, data, meta)

    # --- describe & search ---------------------------------------------------

    def build_describe(self, series_id: str) -> Sequence[Request]:
        """Ask EODHD's search for the rows sharing the symbol's code and exchange."""
        code, exchange = _code_and_exchange(_parse_target(series_id).symbol)
        return (
            Request(
                host=HOST,
                path=request_path("api", "search", code),
                params=(
                    ("exchange", exchange),
                    ("limit", str(_SEARCH_MOST)),
                    ("fmt", "json"),
                ),
                series=series_id,
                expects="json",
            ),
        )

    def parse_describe(
        self, responses: Sequence[Response], series_id: str
    ) -> SeriesMeta:
        """Turn the symbol's own search row into a SeriesMeta."""
        target = _parse_target(series_id)
        response = responses[0]
        rows = _rows(response.json(provider=_ID), "search results")
        found = _own_rows(rows, *_code_and_exchange(target.symbol))
        if not found:
            raise SeriesNotFoundError(_ID, series_id)
        row = found[0]
        title = str(row.get("Name") or target.symbol).strip()[:256] or target.symbol
        notes = [] if target.statement or target.kind == "splits" else [ADJUSTMENT_NOTE]
        if target.statement:
            notes += [f"period: {target.reports}", BASIS_NOTE]
        kind = row.get("Type")
        if isinstance(kind, str) and kind.strip():
            notes.append(f"instrument_type: {kind.strip()[:64]}")
        bars = target.kind == "eod"
        return SeriesMeta(
            provider=_ID,
            series_id=series_id,
            dataset=target.kind,
            title=title,
            unit=(
                _SHARES_UNIT
                if target.kind == "splits"
                else _money(row.get("Currency"), per_share=not target.statement)
            ),
            frequency=(
                ObservationFrequency.DAILY if bars else ObservationFrequency.IRREGULAR
            ),
            seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            source_dating=(
                DateConvention.PERIOD_END
                if target.statement
                else DateConvention.POINT_IN_TIME
            ),
            terms=self.info.terms,
            retrieved_at=response.retrieved_at,
            notes=tuple(notes),
        )

    def build_search(self, text: str, limit: int) -> Sequence[Request]:
        """Query EODHD's search by ticker, name or ISIN."""
        return (
            Request(
                host=HOST,
                path=request_path("api", "search", text),
                params=(("limit", str(limit)), ("fmt", "json")),
                expects="json",
            ),
        )

    def parse_search(
        self, responses: Sequence[Response], text: str, limit: int
    ) -> Sequence[SearchHit]:
        """Read search hits, each id a code and its exchange."""
        del text  # already applied by EODHD's search
        hits: list[SearchHit] = []
        for row in _rows(responses[0].json(provider=_ID), "search results"):
            code, exchange = row.get("Code"), row.get("Exchange")
            if not isinstance(code, str) or not isinstance(exchange, str):
                continue
            symbol = f"{code.strip()}.{exchange.strip()}"
            if not _SYMBOL.fullmatch(symbol) or not _SERIES_ID.fullmatch(symbol):
                continue
            kind = row.get("Type")
            hits.append(
                SearchHit(
                    series_id=symbol,
                    title=str(row.get("Name") or symbol).strip()[:256] or symbol,
                    dataset=(
                        kind.strip()[:64]
                        if isinstance(kind, str) and kind.strip()
                        else None
                    ),
                    frequency=ObservationFrequency.DAILY,
                )
            )
            if len(hits) >= limit:
                break
        return tuple(hits)

    # --- errors, recording & synthesis ---------------------------------------

    def classify_error(self, request: Request, response: Response) -> DataError | None:
        """Map EODHD's statuses without quoting what it sent."""
        status = response.status
        if status == _HTTP_UNAUTHORIZED:
            msg = (
                "eodhd refused the API token (HTTP 401): set EODHD_API_KEY or "
                "run pyeconomics keys set eodhd"
            )
            return CredentialError(msg, provider=_ID)
        if status == _HTTP_PAYMENT_REQUIRED:
            now = response.retrieved_at.astimezone(dt.UTC)
            midnight = dt.datetime.combine(
                now.date() + dt.timedelta(days=1), dt.time(), tzinfo=dt.UTC
            )
            msg = (
                "eodhd's API calls for the day are spent (HTTP 402): the daily "
                "limit resets at midnight GMT, and a fundamentals request costs "
                "10 calls"
            )
            return RateLimitError(
                msg, provider=_ID, retry_after=(midnight - now).total_seconds()
            )
        if status == _HTTP_FORBIDDEN:
            msg = (
                "eodhd refused the request (HTTP 403): the token's plan does not "
                "include this data; name your plan under [plans] eodhd in "
                "pyeconomics.toml once it does"
            )
            return CredentialError(msg, provider=_ID)
        if status == _HTTP_NOT_FOUND:
            return SeriesNotFoundError(_ID, request.series or request.path)
        if status == _HTTP_TOO_MANY:
            wait = retry_after_seconds(
                response.header("retry-after"), response.retrieved_at
            )
            msg = "eodhd is rate limiting requests (HTTP 429): the minute's are spent"
            return RateLimitError(msg, provider=_ID, retry_after=wait)
        return None

    def trim_recording(
        self, request: Request, response: Response, query: Query
    ) -> Response:
        """Keep the last ``max_observations`` rows, a few hits or the symbol's row."""
        if not response.ok or not response.body.strip():
            return response
        body = response.json(provider=_ID)
        trimmed: object = body
        if request.path.startswith(_SEARCH_PATH) and isinstance(body, list):
            trimmed = body[:_MAX_SEARCH_RECORDED]
            if request.series is not None:  # a describe: the symbol's own row
                symbol = _parse_target(request.series).symbol
                found = [row for row in body if isinstance(row, dict)]
                trimmed = _own_rows(found, *_code_and_exchange(symbol))[:1]
        elif request.path.startswith(_FUNDAMENTALS_PATH) and isinstance(body, dict):
            reports = _parse_target(query.series[0]).reports
            kept = sorted(_reports(body, reports), key=lambda pair: pair[0])
            trimmed = {
                "currency_symbol": body.get("currency_symbol"),
                _REPORT_KEYS[reports][0]: {
                    day.isoformat(): row for day, row in kept[-query.max_observations :]
                },
            }
        elif isinstance(body, list):
            trimmed = body[-query.max_observations :]
        return replace(
            response, body=json.dumps(trimmed, separators=(",", ":")).encode()
        )

    def synthesize(
        self, request: Request, response: Response, *, seed: str
    ) -> Response:
        """Replace every observed number and free text for synthetic cassettes."""
        payload = response.json(provider=_ID)
        path = request.path
        synthesized: object = payload
        if path.startswith(_SEARCH_PATH) and isinstance(payload, list):
            own = request.series is not None  # a describe keeps its symbol
            synthesized = _synth_search(payload, seed, own=own)
        elif path.startswith(_FUNDAMENTALS_PATH) and isinstance(payload, dict):
            synthesized = _synth_statement(payload, seed)
        elif path.startswith("/api/div/") and isinstance(payload, list):
            synthesized = _synth_dividends(payload, seed)
        elif path.startswith("/api/splits/") and isinstance(payload, list):
            synthesized = _synth_splits(payload, seed)
        elif isinstance(payload, list):
            synthesized = _synth_bars(payload, seed)
        return Response(
            response.status,
            json.dumps(synthesized, separators=(",", ":")).encode(),
            response.retrieved_at,
            response.headers,
        )


def _own_rows(
    rows: Iterable[dict[str, Any]], code: str, exchange: str
) -> list[dict[str, Any]]:
    """Return the search rows whose code and exchange are the symbol's own."""
    wanted = (code.casefold(), exchange.casefold())
    return [
        row
        for row in rows
        if isinstance(row.get("Code"), str)
        and isinstance(row.get("Exchange"), str)
        and (row["Code"].strip().casefold(), row["Exchange"].strip().casefold())
        == wanted
    ]


def _synth_bars(rows: list[Any], seed: str) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        open_p = _synth_float(seed, i * 6, row.get("open"), base=100.0, span=20.0)
        low_p = _synth_float(seed, i * 6 + 1, row.get("low"), base=open_p - 2, span=1.5)
        high_p = _synth_float(
            seed, i * 6 + 2, row.get("high"), base=open_p + 0.5, span=2.0
        )
        close_p = _synth_float(
            seed, i * 6 + 3, row.get("close"), base=low_p, span=max(0.5, high_p - low_p)
        )
        volume = 100_000 + int(500_000 * synthetic_value(seed, i * 6 + 5))
        out.append(
            {
                "date": row.get("date"),
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "close": close_p,
                "adjusted_close": _synth_float(
                    seed,
                    i * 6 + 4,
                    row.get("adjusted_close"),
                    base=close_p * 0.95,
                    span=1.0,
                ),
                "volume": volume + (volume == row.get("volume")),
            }
        )
    return out


def _synth_dividends(rows: list[Any], seed: str) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        value = _synth_float(seed, i * 2, row.get("value"), base=0.1, span=0.5)
        out.append(
            {
                "date": row.get("date"),
                "declarationDate": row.get("declarationDate"),
                "recordDate": row.get("recordDate"),
                "paymentDate": row.get("paymentDate"),
                "period": _code(row.get("period")),
                "value": value,
                "unadjustedValue": _synth_float(
                    seed,
                    i * 2 + 1,
                    row.get("unadjustedValue"),
                    base=value * 2,
                    span=0.5,
                ),
                "currency": _code(row.get("currency")),
            }
        )
    return out


def _synth_splits(rows: list[Any], seed: str) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        new = 2 + int(5 * synthetic_value(seed, i))
        split = f"{new}.000000/1.000000"
        if split == row.get("split"):
            split = f"{new + 1}.000000/1.000000"
        out.append({"date": row.get("date"), "split": split})
    return out


def _synth_statement(payload: dict[str, Any], seed: str) -> dict[str, object]:
    out: dict[str, object] = {"currency_symbol": _code(payload.get("currency_symbol"))}
    for key in ("yearly", "annual", "quarterly"):
        found = payload.get(key)
        if isinstance(found, dict):
            out[key] = {
                day: _synth_report(row, f"{seed}-{key}", position)
                for position, (day, row) in enumerate(found.items())
                if isinstance(row, dict)
            }
        elif isinstance(found, list):
            out[key] = [
                _synth_report(row, f"{seed}-{key}", position)
                for position, row in enumerate(found)
                if isinstance(row, dict)
            ]
    return out


def _synth_report(row: dict[str, Any], seed: str, position: int) -> dict[str, object]:
    out: dict[str, object] = {}
    for column, (name, raw) in enumerate(row.items()):
        idx = position * 257 + column
        if name in {"date", "filing_date"}:
            out[name] = raw
        elif name == "currency_symbol":
            out[name] = _code(raw)
        elif isinstance(raw, str):
            out[name] = _synth_text(seed, idx, raw)
        elif isinstance(raw, int | float) and not isinstance(raw, bool):
            out[name] = _synth_float(seed, idx, raw, base=1e8, span=9e8)
        else:
            out[name] = None
    return out


def _synth_search(rows: list[Any], seed: str, *, own: bool) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        out.append(
            {
                "Code": row.get("Code") if own else f"SYN{i + 1}",
                "Exchange": row.get("Exchange") if own else "XX",
                "Name": f"Synthetic security {seed if own else i + 1}",
                "Type": "SyntheticAsset",
                "Country": "XX",
                "Currency": _code(row.get("Currency")),
                "ISIN": None,
                "isPrimary": isinstance(row.get("isPrimary"), bool)
                and row["isPrimary"],
                "previousClose": _synth_float(
                    seed, i, row.get("previousClose"), base=100.0, span=20.0
                ),
                "previousCloseDate": row.get("previousCloseDate"),
            }
        )
    return out
