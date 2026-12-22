# src/pyeconomics/data/providers/tiingo.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Tiingo: bring-your-own-key market data over HTTPS (ADR-0014).

Reads Tiingo's REST API (``https://api.tiingo.com``) with the user's own API
token sent in the ``Authorization: Token <key>`` header (``TIINGO_API_KEY``).
Intraday bars and streaming stay out of scope (ROADMAP §6; ADR-0014 decision
11).

Series ids
----------
- ``<ticker>`` or ``eod:<ticker>`` (such as ``AAPL`` or ``BRK-A``): daily
  end-of-day equity, ETF or mutual fund bars as a :class:`~pyeconomics.data.Table`
  with columns ``open``, ``high``, ``low``, ``close``, ``volume`` and
  ``adj_close``. ``adj_close`` follows the CRSP split- and dividend-adjustment
  methodology, recorded in the frame's notes. :class:`TiingoQuery` also accepts
  ``resample`` in ``daily``, ``weekly``, ``monthly`` or ``annually``.
- ``fx:<pair>`` (such as ``fx:eurusd`` or ``fx:EUR/USD``): daily FX close as a
  :class:`~pyeconomics.data.Series`.
- ``crypto:<pair>`` (such as ``crypto:btcusd`` or ``crypto:BTC/USD``): daily
  crypto close as a :class:`~pyeconomics.data.Series`.
- ``fundamentals:<ticker>``: daily valuation ratios table (requires Tiingo's
  Fundamental Data add-on; accounts without the add-on receive HTTP 400 or 403
  outside Tiingo's sample tickers).

``search`` queries ``/tiingo/utilities/search``; ``describe`` queries
``/tiingo/daily/<ticker>`` (or ``/tiingo/crypto`` for ``crypto:<pair>``).

Terms and plans (re-read 2026-12-21)
------------------------------------
- **Terms of Use** (https://app.tiingo.com/tos/, Last Updated December 3, 2026):
  ``byok``. Starter and trial plans allow no persistent storage (§1.6(a),
  ``storage=False``) and do not include predictive, statistical or econometric
  model use (§1.7(c), ``models=False``). Paid plans allow storage while active
  and require deletion on cancellation or downgrade (§1.6(b)), and Power /
  Power Commercial plans permit internal predictive models (§1.7(c)). Section
  1.7(b) allows passing Tiingo data in an AI tool call only to an Approved
  Inference Provider under zero data retention or training-off terms, so
  ``llm_use`` is ``unclear``. Section 7.3 restricts API data to internal
  consumption and specifies attribution ``"Data sourced by Tiingo"``.
- **Developer Program** (https://www.tiingo.com/documentation/appendix/developers):
  admits software in which each user supplies their own token without prior
  permission; §5.1.4 forbids tracking API usage metadata without explicit
  opt-in (``usage_opt_in=True``), requires clear attribution and states that
  Tiingo does not endorse third-party software.
- **Pricing** (https://www.tiingo.com/pricing): ``starter`` (free: 50 req/hr,
  1,000 req/day, 500 unique symbols/month, 1 GB/month), ``power`` ($30/month:
  10,000 req/hr, 100,000 req/day, 40 GB/month) and ``power_commercial``
  ($50/month: 20,000 req/hr, 150,000 req/day, 100 GB/month).
- **Rate-limit headers:** TBD — Tiingo's documentation
  (https://www.tiingo.com/documentation/general/overview and ``connecting``)
  documents no rate-limit response status code or quota headers; the transport
  honours ``Retry-After`` on HTTP 429 and holds requests to the active plan's
  hourly limit.
- **Authentication:** ``Authorization: Token <key>`` header. Tiingo's docs name
  no separate environment variable; Python clients (``tiingo-python``,
  ``pandas-datareader``) read ``TIINGO_API_KEY``, which is already the primary
  variable.

Examples
--------
>>> Tiingo.info.id, Tiingo.info.terms.licence.value, Tiingo.info.terms.llm_use.value
('tiingo', 'byok', 'unclear')
>>> Tiingo.info.usage_opt_in, tuple(p.name for p in Tiingo.info.plans)
(True, ('starter', 'power', 'power_commercial'))
>>> TiingoQuery(series=("AAPL",), resample="monthly").resample
'monthly'

"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import replace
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
    Series,
    SeriesMeta,
    Table,
    TableMeta,
    UnitRecord,
    Weekday,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["Tiingo"]

_ID: Final = "tiingo"
HOST: Final = "api.tiingo.com"
#: Required wording from Tiingo Terms of Use §7.3 and Developer Program §5.1.4,
#: re-read 2026-12-21 (Terms Last Updated December 3, 2026).
TIINGO_NOTICE: Final = (
    'Tiingo Terms of Use (§7.3): "All data via the API is for internal '
    'consumption only." Tiingo Developer Program (§5.1.4): "Tiingo does not '
    'endorse your software, library, or software created by you or your organization."'
)
TIINGO_TERMS: Final = Terms(
    licence=LicenceClass.BYOK,
    terms_url="https://app.tiingo.com/tos/",
    checked=dt.date(2026, 12, 21),
    attribution="Data sourced by Tiingo (www.tiingo.com).",
    notice=TIINGO_NOTICE,
    llm_use=LlmUse.UNCLEAR,
    cache=CachePolicy.ALLOWED,
)
#: Tiingo's self-serve plans, most restrictive first (re-read 2026-12-21).
TIINGO_PLANS: Final = (
    Plan(
        name="starter",
        per_hour=50,
        per_day=1_000,
        symbols_per_month=500,
        storage=False,
        processing=True,
        models=False,
    ),
    Plan(
        name="power",
        per_hour=10_000,
        per_day=100_000,
        storage=True,
        processing=True,
        models=True,
    ),
    Plan(
        name="power_commercial",
        per_hour=20_000,
        per_day=150_000,
        storage=True,
        processing=True,
        models=True,
    ),
)
#: Recorded on every EOD table to document Tiingo's split/dividend adjustment.
ADJUSTMENT_NOTE: Final = (
    "adjustment_basis: adj_close is adjusted for splits and dividends using the "
    "CRSP methodology"
)
_PRICE_UNIT: Final = UnitRecord(text="Currency per share", kind=UnitKind.MONEY)
_ADJ_PRICE_UNIT: Final = UnitRecord(
    text="Adjusted currency per share", kind=UnitKind.MONEY
)
_VOLUME_UNIT: Final = UnitRecord(text="Shares traded", kind=UnitKind.COUNT)
_EOD_COLUMNS: Final = (
    ("open", "open", _PRICE_UNIT),
    ("high", "high", _PRICE_UNIT),
    ("low", "low", _PRICE_UNIT),
    ("close", "close", _PRICE_UNIT),
    ("volume", "volume", _VOLUME_UNIT),
    ("adj_close", "adjClose", _ADJ_PRICE_UNIT),
)
_FUNDAMENTAL_COLUMNS: Final = (
    (
        "market_cap",
        "marketCap",
        UnitRecord(text="Currency", kind=UnitKind.MONEY),
    ),
    (
        "enterprise_value",
        "enterpriseVal",
        UnitRecord(text="Currency", kind=UnitKind.MONEY),
    ),
    ("pe_ratio", "peRatio", UnitRecord(text="Ratio", kind=UnitKind.RATIO)),
    ("pb_ratio", "pbRatio", UnitRecord(text="Ratio", kind=UnitKind.RATIO)),
    (
        "trailing_peg_1y",
        "trailingPEG1Y",
        UnitRecord(text="Ratio", kind=UnitKind.RATIO),
    ),
)
_FIAT_CURRENCIES: Final = frozenset(
    {
        "AUD",
        "BRL",
        "CAD",
        "CHF",
        "CNY",
        "EUR",
        "GBP",
        "HKD",
        "INR",
        "JPY",
        "KRW",
        "MXN",
        "NOK",
        "NZD",
        "SEK",
        "SGD",
        "USD",
        "ZAR",
    }
)
_TICKER: Final = re.compile(r"[A-Za-z0-9][A-Za-z0-9.-]{0,23}")
_FX_PAIR: Final = re.compile(r"[A-Za-z]{6}")
_CRYPTO_PAIR: Final = re.compile(r"[A-Za-z0-9]{4,16}")
_SERIES_ID: Final = re.compile(f"^{SERIES_ID_PATTERN}$")
_RESAMPLE_FREQUENCIES: Final = {
    "daily": (ObservationFrequency.DAILY, None),
    "weekly": (ObservationFrequency.WEEKLY, Weekday.FRIDAY),
    "monthly": (ObservationFrequency.MONTHLY, None),
    "annually": (ObservationFrequency.ANNUAL, None),
}
_PLAN_WORDS: Final = (
    "plan",
    "upgrade",
    "subscription",
    "entitlement",
    "add-on",
    "addon",
    "permission",
    "fundamental",
    "news",
    "power",
    "not authorized",
    "not allowed",
)
_LIMIT_WORDS: Final = ("limit", "allocation", "throttle", "rate", "quota", "hourly")
_NOT_FOUND_WORDS: Final = ("not found", "invalid ticker", "does not exist", "no data")
_MAX_SEARCH_RECORDED: Final = 5
_FRIDAY: Final = 4
_HTTP_BAD_REQUEST: Final = 400
_HTTP_UNAUTHORIZED: Final = 401
_HTTP_FORBIDDEN: Final = 403
_HTTP_NOT_FOUND: Final = 404
_HTTP_TOO_MANY: Final = 429


class TiingoQuery(Query):
    """A Tiingo fetch query with optional EOD resampling (daily or coarser).

    Intraday frequencies are refused (ROADMAP §6; ADR-0014 decision 11).
    ``fx:`` and ``crypto:`` targets accept ``resample="daily"`` only.
    """

    resample: Literal["daily", "weekly", "monthly", "annually"] = "daily"


def _parse_target(series_id: str) -> tuple[str, str]:
    """Return ``(kind, normalized_symbol)`` for a Tiingo series id."""
    if ":" in series_id:
        kind, _, raw = series_id.partition(":")
        if kind in {"eod", "fundamentals"}:
            if not _TICKER.fullmatch(raw):
                msg = f"tiingo {kind} target is not a valid ticker"
                raise DataError(msg, provider=_ID)
            return kind, raw.lower()
        if kind == "fx":
            cleaned = raw.replace("/", "").replace("-", "")
            if not _FX_PAIR.fullmatch(cleaned):
                msg = "tiingo fx target must be a 6-letter pair such as fx:eurusd"
                raise DataError(msg, provider=_ID)
            return "fx", cleaned.lower()
        if kind == "crypto":
            cleaned = raw.replace("/", "").replace("-", "")
            if not _CRYPTO_PAIR.fullmatch(cleaned):
                msg = "tiingo crypto target must be a pair such as crypto:btcusd"
                raise DataError(msg, provider=_ID)
            return "crypto", cleaned.lower()
        msg = "tiingo target prefix must be eod:, fx:, crypto: or fundamentals:"
        raise DataError(msg, provider=_ID)
    if not _TICKER.fullmatch(series_id):
        msg = "tiingo ticker must be letters, digits, dots or dashes"
        raise DataError(msg, provider=_ID)
    return "eod", series_id.lower()


def _detail_text(response: Response) -> str:
    """Read a Tiingo JSON or plain-text error detail, lower-cased, never quoted."""
    try:
        parsed = response.json()
    except ValueError:
        return response.body.decode("utf-8", "replace")[:256].casefold()
    if isinstance(parsed, dict):
        detail = parsed.get("detail") or parsed.get("error") or parsed.get("message")
        if isinstance(detail, str):
            return detail[:256].casefold()
    return ""


def _parse_day(raw: object, resample: str = "daily") -> dt.date:
    """Parse a Tiingo ISO date or timestamp into a period-end date."""
    if not isinstance(raw, str) or len(raw) < 10:  # noqa: PLR2004 - YYYY-MM-DD
        msg = "tiingo sent a row without an ISO date"
        raise ResponseError(msg, provider=_ID)
    try:
        day = dt.date.fromisoformat(raw[:10])
    except ValueError as error:
        msg = "tiingo sent a date it does not document"
        raise ResponseError(msg, provider=_ID) from error
    if resample == "weekly":
        return day + dt.timedelta(days=(_FRIDAY - day.weekday()) % 7)
    if resample == "monthly":
        return s.month_end(day.year, day.month)
    if resample == "annually":
        return dt.date(day.year, 12, 31)
    return day


def _check_body_error(body: object, series_id: str, path: str) -> None:
    """Map an HTTP 200 JSON error object to the error taxonomy without quoting it."""
    if not isinstance(body, dict):
        return
    detail = body.get("detail")
    if not isinstance(detail, str):
        return
    lowered = detail.casefold()
    if any(word in lowered for word in _LIMIT_WORDS):
        msg = "tiingo's request allocation was reached"
        raise RateLimitError(msg, provider=_ID)
    if any(word in lowered for word in _NOT_FOUND_WORDS):
        raise SeriesNotFoundError(_ID, series_id)
    if path.startswith("/tiingo/fundamentals/") or any(
        word in lowered for word in _PLAN_WORDS
    ):
        msg = (
            "tiingo refused the request: this endpoint requires a higher Tiingo plan "
            "(Power or the Fundamental Data add-on) than the starter plan"
        )
        raise CredentialError(msg, provider=_ID)
    msg = "tiingo returned an error payload in place of data"
    raise ResponseError(msg, provider=_ID)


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


def _synth_int(seed: str, idx: int, original: object, *, base: int, span: int) -> int:
    """Return a deterministic int guaranteed not to equal ``original``."""
    value = base + int(span * synthetic_value(seed, idx))
    if (
        isinstance(original, int)
        and not isinstance(original, bool)
        and value == original
    ):
        value += 1
    return value


def _crypto_unit(base: str, quote: str) -> UnitRecord:
    """Return a unit for a crypto pair: money for ISO fiat quotes, ratio otherwise."""
    if quote in _FIAT_CURRENCIES:
        return UnitRecord(
            text=f"{quote} per {base}", kind=UnitKind.MONEY, currency=quote
        )
    return UnitRecord(text=f"{quote} per {base}", kind=UnitKind.RATIO)


def _request_spec(
    kind: str, symbol: str, query: Query, resample: str
) -> tuple[str, tuple[tuple[str, str], ...]]:
    """Build the Tiingo path and query parameters for one parsed target."""
    if kind != "eod" and resample != "daily":
        msg = f"tiingo {kind} supports daily observations only"
        raise DataError(msg, provider=_ID)
    dates: list[tuple[str, str]] = []
    if query.start is not None:
        dates.append(("startDate", query.start.isoformat()))
    if query.end is not None:
        dates.append(("endDate", query.end.isoformat()))
    if kind == "eod":
        if not dates:
            # Without a startDate or endDate Tiingo returns only the latest
            # single bar; ask from 1900-01-01 to return full history.
            dates.append(("startDate", "1900-01-01"))
        if resample != "daily":
            dates.append(("resampleFreq", resample))
        return request_path("tiingo", "daily", symbol, "prices"), tuple(dates)
    if kind == "fx":
        return (
            request_path("tiingo", "fx", symbol, "prices"),
            (("resampleFreq", "1day"), *dates),
        )
    if kind == "crypto":
        return (
            request_path("tiingo", "crypto", "prices"),
            (("tickers", symbol), ("resampleFreq", "1day"), *dates),
        )
    return request_path("tiingo", "fundamentals", symbol, "daily"), tuple(dates)


def _classify_403(request: Request, detail: str) -> CredentialError:
    """Map Tiingo HTTP 403 to a plan-gate or key CredentialError."""
    if request.path.startswith("/tiingo/fundamentals/") or any(
        word in detail for word in _PLAN_WORDS
    ):
        msg = (
            "tiingo refused the request (HTTP 403): this endpoint requires "
            "a higher Tiingo plan (Power or the Fundamental Data add-on) "
            "than the starter plan; set [plans] tiingo in pyeconomics.toml "
            "once subscribed"
        )
        return CredentialError(msg, provider=_ID)
    msg = (
        "tiingo refused the request (HTTP 403): check TIINGO_API_KEY and "
        "your Tiingo plan entitlements"
    )
    return CredentialError(msg, provider=_ID)


def _classify_400(request: Request, detail: str) -> DataError | None:
    """Map Tiingo HTTP 400 detail text without quoting the response body."""
    if any(word in detail for word in _NOT_FOUND_WORDS):
        return SeriesNotFoundError(_ID, request.series or request.path)
    if any(word in detail for word in _PLAN_WORDS):
        msg = (
            "tiingo refused the request (HTTP 400): this endpoint requires "
            "a higher Tiingo plan than the starter plan"
        )
        return CredentialError(msg, provider=_ID)
    if any(word in detail for word in _LIMIT_WORDS):
        msg = "tiingo's request allocation was reached (HTTP 400)"
        return RateLimitError(msg, provider=_ID)
    return None


class Tiingo(DataProvider):
    """Tiingo market-data API: end-of-day equities/funds, FX, crypto and search."""

    info = ProviderInfo(
        id=_ID,
        name="Tiingo",
        homepage="https://www.tiingo.com",
        terms=TIINGO_TERMS,
        capabilities=(Capability.FETCH, Capability.SEARCH, Capability.DESCRIBE),
        auth=Authentication.key("Authorization", KeyPlacement.HEADER, scheme="Token"),
        hosts=(HOST,),
        # Polite per-second ceiling shared by all plans; each plan's hourly,
        # daily and monthly-symbol limits come from TIINGO_PLANS (ADR-0014 #6).
        rate_limits=(RateLimit(requests=10, per="second"),),
        plans=TIINGO_PLANS,
        usage_opt_in=True,
        ttl_seconds=86_400,
    )
    query_type = TiingoQuery
    cases = (
        Case(
            name="fetch_eod",
            operation=Capability.FETCH,
            argument=TiingoQuery(
                series=("AAPL",),
                start=dt.date(2025, 11, 1),
                end=dt.date(2025, 12, 31),
                max_observations=24,
            ),
        ),
        Case(
            name="fetch_fx",
            operation=Capability.FETCH,
            argument=TiingoQuery(
                series=("fx:eurusd",),
                start=dt.date(2025, 11, 1),
                end=dt.date(2025, 12, 31),
                max_observations=24,
            ),
        ),
        Case(
            name="fetch_crypto",
            operation=Capability.FETCH,
            argument=TiingoQuery(
                series=("crypto:btcusd",),
                start=dt.date(2025, 11, 1),
                end=dt.date(2025, 12, 31),
                max_observations=24,
            ),
        ),
        Case(
            name="describe_ok",
            operation=Capability.DESCRIBE,
            argument="AAPL",
        ),
        Case(
            name="search_ok",
            operation=Capability.SEARCH,
            argument="apple",
        ),
        Case(
            name="empty_window",
            operation=Capability.FETCH,
            argument=TiingoQuery(
                series=("AAPL",),
                start=dt.date(1900, 1, 1),
                end=dt.date(1900, 1, 10),
                max_observations=24,
            ),
        ),
        Case(
            name="error_not_found",
            operation=Capability.FETCH,
            argument=TiingoQuery(
                series=("ZZZNOTATICKER99",),
                start=dt.date(2025, 12, 1),
                end=dt.date(2025, 12, 15),
                max_observations=24,
            ),
            expect=SeriesNotFoundError,
        ),
        Case(
            name="error_unauthorized",
            operation=Capability.FETCH,
            argument=TiingoQuery(
                series=("AAPL",),
                start=dt.date(2025, 12, 1),
                end=dt.date(2025, 12, 15),
                max_observations=24,
            ),
            expect=CredentialError,
            invalid_key=True,
        ),
        Case(
            name="error_plan_gated",
            operation=Capability.FETCH,
            argument=TiingoQuery(
                series=("fundamentals:COST",),
                start=dt.date(2025, 12, 1),
                end=dt.date(2025, 12, 15),
                max_observations=24,
            ),
            expect=CredentialError,
        ),
        Case(
            name="error_rate_limited",
            operation=Capability.FETCH,
            argument=TiingoQuery(
                series=("AAPL",),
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
            argument=TiingoQuery(
                series=("AAPL",),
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
        """Build one HTTPS request for EOD, FX, crypto or daily fundamentals."""
        if len(query.series) != 1:
            msg = "fetch one Tiingo symbol or pair at a time"
            raise DataError(msg, provider=_ID)
        series_id = query.series[0]
        kind, symbol = _parse_target(series_id)
        resample = query.resample if isinstance(query, TiingoQuery) else "daily"
        path, params = _request_spec(kind, symbol, query, resample)
        return (
            Request(
                host=HOST,
                path=path,
                params=params,
                series=series_id,
                expects="json",
            ),
        )

    def parse(self, responses: Sequence[Response], query: Query) -> Series | Table:
        """Parse EOD or fundamentals as a Table, and FX or crypto as a Series."""
        series_id = query.series[0]
        kind, symbol = _parse_target(series_id)
        resample = query.resample if isinstance(query, TiingoQuery) else "daily"
        response = responses[0]
        body = response.json(provider=_ID)
        _check_body_error(body, series_id, f"/tiingo/{kind}/")
        if kind == "eod":
            return self._parse_eod(body, series_id, resample, response)
        if kind == "fx":
            return self._parse_fx(body, series_id, symbol, response)
        if kind == "crypto":
            return self._parse_crypto(body, series_id, symbol, query, response)
        return self._parse_fundamentals(body, series_id, response)

    def _parse_eod(
        self,
        body: object,
        series_id: str,
        resample: str,
        response: Response,
    ) -> Table:
        items = s.items(body, _ID, "daily price bars")
        by_day: dict[dt.date, dict[str, float | None]] = {}
        for row in items:
            if not isinstance(row, dict):
                msg = "tiingo sent a price bar that is not an object"
                raise ResponseError(msg, provider=_ID)
            day = _parse_day(row.get("date"), resample)
            by_day[day] = {
                col: None if row.get(field) is None else s.number(row.get(field), _ID)
                for col, field, _ in _EOD_COLUMNS
            }
        index = tuple(sorted(by_day))
        frequency, week_ends_on = _RESAMPLE_FREQUENCIES[resample]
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
            title=f"Tiingo {series_id} end-of-day bars",
            dataset="daily",
            frequency=frequency,
            week_ends_on=week_ends_on,
            source_dating=DateConvention.PERIOD_END,
            terms=self.info.terms,
            retrieved_at=response.retrieved_at,
            notes=(ADJUSTMENT_NOTE,),
        )
        return Table(index, columns, data, meta)

    def _parse_fx(
        self,
        body: object,
        series_id: str,
        symbol: str,
        response: Response,
    ) -> Series:
        items = s.items(body, _ID, "fx daily bars")
        by_day: dict[dt.date, float | None] = {}
        for row in items:
            if not isinstance(row, dict):
                msg = "tiingo sent an fx bar that is not an object"
                raise ResponseError(msg, provider=_ID)
            day = _parse_day(row.get("date"))
            raw = row.get("close")
            by_day[day] = None if raw is None else s.number(raw, _ID)
        index = tuple(sorted(by_day))
        base, quote = symbol[:3].upper(), symbol[3:].upper()
        meta = SeriesMeta(
            provider=_ID,
            series_id=series_id,
            dataset="fx",
            title=f"Tiingo {base}/{quote} daily close",
            unit=UnitRecord(text=f"{quote} per {base}", kind=UnitKind.RATIO),
            frequency=ObservationFrequency.DAILY,
            seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            source_dating=DateConvention.PERIOD_END,
            terms=self.info.terms,
            retrieved_at=response.retrieved_at,
        )
        return Series(index, tuple(by_day[day] for day in index), meta)

    def _parse_crypto(
        self,
        body: object,
        series_id: str,
        symbol: str,
        query: Query,
        response: Response,
    ) -> Series:
        entries = s.items(body, _ID, "crypto series")
        if not entries:
            if query.start is None and query.end is None:
                raise SeriesNotFoundError(_ID, series_id)
            base, quote = symbol[:-3].upper(), symbol[-3:].upper()
            meta = SeriesMeta(
                provider=_ID,
                series_id=series_id,
                dataset="crypto",
                title=f"Tiingo {symbol.upper()} daily close",
                unit=_crypto_unit(base, quote),
                frequency=ObservationFrequency.DAILY,
                seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
                source_dating=DateConvention.PERIOD_END,
                terms=self.info.terms,
                retrieved_at=response.retrieved_at,
            )
            return Series((), (), meta)
        first = entries[0]
        if not isinstance(first, dict):
            msg = "tiingo sent a crypto entry that is not an object"
            raise ResponseError(msg, provider=_ID)
        base = str(first.get("baseCurrency") or symbol[:-3]).strip().upper()
        quote = str(first.get("quoteCurrency") or symbol[-3:]).strip().upper()
        rows = s.items(first.get("priceData"), _ID, "crypto priceData")
        by_day: dict[dt.date, float | None] = {}
        for row in rows:
            if not isinstance(row, dict):
                msg = "tiingo sent a crypto bar that is not an object"
                raise ResponseError(msg, provider=_ID)
            day = _parse_day(row.get("date"))
            raw = row.get("close")
            by_day[day] = None if raw is None else s.number(raw, _ID)
        index = tuple(sorted(by_day))
        meta = SeriesMeta(
            provider=_ID,
            series_id=series_id,
            dataset="crypto",
            title=f"Tiingo {base}/{quote} daily close",
            unit=_crypto_unit(base, quote),
            frequency=ObservationFrequency.DAILY,
            seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            source_dating=DateConvention.PERIOD_END,
            terms=self.info.terms,
            retrieved_at=response.retrieved_at,
        )
        return Series(index, tuple(by_day[day] for day in index), meta)

    def _parse_fundamentals(
        self,
        body: object,
        series_id: str,
        response: Response,
    ) -> Table:
        items = s.items(body, _ID, "daily fundamentals")
        by_day: dict[dt.date, dict[str, float | None]] = {}
        for row in items:
            if not isinstance(row, dict):
                msg = "tiingo sent a fundamentals row that is not an object"
                raise ResponseError(msg, provider=_ID)
            day = _parse_day(row.get("date"))
            by_day[day] = {
                col: None if row.get(field) is None else s.number(row.get(field), _ID)
                for col, field, _ in _FUNDAMENTAL_COLUMNS
            }
        index = tuple(sorted(by_day))
        columns = tuple(
            ColumnMeta(
                name=col,
                unit=unit,
                seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            )
            for col, _, unit in _FUNDAMENTAL_COLUMNS
        )
        data = tuple(
            tuple(by_day[day][col] for day in index)
            for col, _, _ in _FUNDAMENTAL_COLUMNS
        )
        meta = TableMeta(
            provider=_ID,
            table_id=series_id,
            title=f"Tiingo {series_id} daily fundamentals",
            dataset="fundamentals",
            frequency=ObservationFrequency.DAILY,
            source_dating=DateConvention.PERIOD_END,
            terms=self.info.terms,
            retrieved_at=response.retrieved_at,
        )
        return Table(index, columns, data, meta)

    # --- describe & search ---------------------------------------------------

    def build_describe(self, series_id: str) -> Sequence[Request]:
        """Request Tiingo metadata for an EOD ticker or a crypto pair."""
        kind, symbol = _parse_target(series_id)
        if kind == "eod":
            return (
                Request(
                    host=HOST,
                    path=request_path("tiingo", "daily", symbol),
                    series=series_id,
                    expects="json",
                ),
            )
        if kind == "crypto":
            return (
                Request(
                    host=HOST,
                    path=request_path("tiingo", "crypto"),
                    params=(("tickers", symbol),),
                    series=series_id,
                    expects="json",
                ),
            )
        msg = "tiingo describe supports equity/ETF/fund tickers and crypto pairs"
        raise DataError(msg, provider=_ID)

    def parse_describe(
        self, responses: Sequence[Response], series_id: str
    ) -> SeriesMeta:
        """Turn Tiingo ticker or crypto metadata into a SeriesMeta."""
        kind, symbol = _parse_target(series_id)
        response = responses[0]
        if kind == "crypto":
            entries = s.items(response.json(provider=_ID), _ID, "crypto metadata")
            if not entries or not isinstance(entries[0], dict):
                raise SeriesNotFoundError(_ID, series_id)
            entry = entries[0]
            base = str(entry.get("baseCurrency") or symbol[:-3]).strip().upper()
            quote = str(entry.get("quoteCurrency") or symbol[-3:]).strip().upper()
            title = str(entry.get("name") or f"{base}/{quote}").strip()[:256]
            return SeriesMeta(
                provider=_ID,
                series_id=series_id,
                dataset="crypto",
                title=title or series_id,
                unit=_crypto_unit(base, quote),
                frequency=ObservationFrequency.DAILY,
                seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
                source_dating=DateConvention.PERIOD_END,
                terms=self.info.terms,
                retrieved_at=response.retrieved_at,
            )
        body = s.body_object(response, _ID)
        _check_body_error(body, series_id, "/tiingo/daily/")
        title = str(body.get("name") or body.get("ticker") or series_id).strip()[:256]
        notes = [ADJUSTMENT_NOTE]
        exchange = body.get("exchangeCode")
        if isinstance(exchange, str) and exchange.strip():
            notes.append(f"exchange: {exchange.strip()[:32]}")
        start_date = body.get("startDate")
        if isinstance(start_date, str) and start_date.strip():
            notes.append(f"start_date: {start_date.strip()[:10]}")
        return SeriesMeta(
            provider=_ID,
            series_id=series_id,
            dataset="daily",
            title=title or series_id,
            unit=_PRICE_UNIT,
            frequency=ObservationFrequency.DAILY,
            seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
            source_dating=DateConvention.PERIOD_END,
            terms=self.info.terms,
            retrieved_at=response.retrieved_at,
            notes=tuple(notes),
        )

    def build_search(self, text: str, limit: int) -> Sequence[Request]:
        """Query Tiingo's utility search endpoint."""
        return (
            Request(
                host=HOST,
                path=request_path("tiingo", "utilities", "search"),
                params=(("query", text), ("limit", str(limit))),
                expects="json",
            ),
        )

    def parse_search(
        self, responses: Sequence[Response], text: str, limit: int
    ) -> Sequence[SearchHit]:
        """Read search hits from ``/tiingo/utilities/search``."""
        del text  # already applied by Tiingo's search endpoint
        body = responses[0].json(provider=_ID)
        _check_body_error(body, "search", "/tiingo/utilities/search")
        rows = s.items(body, _ID, "search results")
        hits: list[SearchHit] = []
        for row in rows:
            if not isinstance(row, dict):
                continue
            ticker = str(row.get("ticker") or "").strip()
            if not ticker or not _SERIES_ID.fullmatch(ticker):
                continue
            title = str(row.get("name") or ticker).strip()[:256] or ticker
            asset_type = row.get("assetType")
            dataset = (
                asset_type.strip()[:64]
                if isinstance(asset_type, str) and asset_type.strip()
                else None
            )
            hits.append(
                SearchHit(
                    series_id=ticker,
                    title=title,
                    dataset=dataset,
                    frequency=ObservationFrequency.DAILY,
                )
            )
            if len(hits) >= limit:
                break
        return tuple(hits)

    # --- errors, recording & synthesis ---------------------------------------

    def classify_error(self, request: Request, response: Response) -> DataError | None:
        """Map Tiingo status codes and plan gates without quoting the response body."""
        status = response.status
        detail = _detail_text(response)
        if status == _HTTP_UNAUTHORIZED:
            msg = (
                "tiingo refused the API token (HTTP 401): set TIINGO_API_KEY or "
                "run pyeconomics keys set tiingo"
            )
            return CredentialError(msg, provider=_ID)
        if status == _HTTP_FORBIDDEN:
            return _classify_403(request, detail)
        if status == _HTTP_NOT_FOUND:
            return SeriesNotFoundError(_ID, request.series or request.path)
        if status == _HTTP_BAD_REQUEST:
            return _classify_400(request, detail)
        if status == _HTTP_TOO_MANY:
            wait = retry_after_seconds(
                response.header("retry-after"), response.retrieved_at
            )
            msg = "tiingo is rate limiting requests (HTTP 429)"
            return RateLimitError(msg, provider=_ID, retry_after=wait)
        return None

    def trim_recording(
        self, request: Request, response: Response, query: Query
    ) -> Response:
        """Keep at most ``max_observations`` rows (or 5 search hits) per recording."""
        if not response.ok or not response.body.strip():
            return response
        body = response.json(provider=_ID)
        if request.path == "/tiingo/utilities/search" and isinstance(body, list):
            trimmed: object = body[:_MAX_SEARCH_RECORDED]
        elif request.path == "/tiingo/crypto/prices" and isinstance(body, list):
            kept = []
            for entry in body[:1]:
                if isinstance(entry, dict):
                    copied = {k: v for k, v in entry.items() if k != "exchangeData"}
                    if isinstance(copied.get("priceData"), list):
                        copied["priceData"] = copied["priceData"][
                            -query.max_observations :
                        ]
                    kept.append(copied)
            trimmed = kept
        elif isinstance(body, list):
            trimmed = body[-query.max_observations :]
        else:
            trimmed = body
        return replace(
            response, body=json.dumps(trimmed, separators=(",", ":")).encode()
        )

    def synthesize(
        self, request: Request, response: Response, *, seed: str
    ) -> Response:
        """Replace every observed number and free text for synthetic cassettes."""
        payload = response.json(provider=_ID)
        path = request.path
        if path == "/tiingo/utilities/search" and isinstance(payload, list):
            synthesized: object = _synth_search(payload)
        elif path == "/tiingo/crypto/prices" and isinstance(payload, list):
            synthesized = _synth_crypto_prices(payload, seed)
        elif path == "/tiingo/crypto" and isinstance(payload, list):
            synthesized = _synth_crypto_meta(payload, seed)
        elif path.startswith("/tiingo/fx/") and isinstance(payload, list):
            synthesized = _synth_fx_prices(payload, seed)
        elif path.startswith("/tiingo/fundamentals/") and isinstance(payload, list):
            synthesized = _synth_fundamentals(payload, seed)
        elif path.endswith("/prices") and isinstance(payload, list):
            synthesized = _synth_eod_prices(payload, seed)
        elif isinstance(payload, dict):
            synthesized = _synth_eod_meta(payload, seed)
        else:
            synthesized = payload
        return Response(
            response.status,
            json.dumps(synthesized, separators=(",", ":")).encode(),
            response.retrieved_at,
            response.headers,
        )


def _synth_eod_prices(rows: list[Any], seed: str) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        open_p = _synth_float(seed, i * 11, row.get("open"), base=100.0, span=20.0)
        low_p = _synth_float(
            seed, i * 11 + 1, row.get("low"), base=open_p - 2.0, span=1.5
        )
        high_p = _synth_float(
            seed, i * 11 + 2, row.get("high"), base=open_p + 0.5, span=2.0
        )
        close_p = _synth_float(
            seed,
            i * 11 + 3,
            row.get("close"),
            base=low_p,
            span=max(0.5, high_p - low_p),
        )
        vol = _synth_int(
            seed, i * 11 + 4, row.get("volume"), base=100_000, span=500_000
        )
        out.append(
            {
                "date": row.get("date"),
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "close": close_p,
                "volume": vol,
                "adjOpen": _synth_float(
                    seed, i * 11 + 5, row.get("adjOpen"), base=open_p * 0.95, span=1.0
                ),
                "adjHigh": _synth_float(
                    seed, i * 11 + 6, row.get("adjHigh"), base=high_p * 0.95, span=1.0
                ),
                "adjLow": _synth_float(
                    seed, i * 11 + 7, row.get("adjLow"), base=low_p * 0.95, span=1.0
                ),
                "adjClose": _synth_float(
                    seed, i * 11 + 8, row.get("adjClose"), base=close_p * 0.95, span=1.0
                ),
                "adjVolume": _synth_int(
                    seed, i * 11 + 9, row.get("adjVolume"), base=105_000, span=500_000
                ),
                "divCash": _synth_float(
                    seed, i * 11 + 10, row.get("divCash"), base=0.05, span=0.25
                ),
                "splitFactor": _synth_float(
                    seed, i * 11 + 11, row.get("splitFactor"), base=1.01, span=0.05
                ),
            }
        )
    return out


def _synth_fx_prices(rows: list[Any], seed: str) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        open_p = _synth_float(seed, i * 4, row.get("open"), base=1.05, span=0.1)
        high_p = _synth_float(seed, i * 4 + 1, row.get("high"), base=open_p, span=0.02)
        low_p = _synth_float(
            seed, i * 4 + 2, row.get("low"), base=open_p - 0.02, span=0.015
        )
        close_p = _synth_float(seed, i * 4 + 3, row.get("close"), base=low_p, span=0.02)
        out.append(
            {
                "date": row.get("date"),
                "ticker": row.get("ticker"),
                "open": open_p,
                "high": high_p,
                "low": low_p,
                "close": close_p,
            }
        )
    return out


def _synth_crypto_prices(entries: list[Any], seed: str) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        bars: list[dict[str, object]] = []
        for i, row in enumerate(entry.get("priceData") or ()):
            if not isinstance(row, dict):
                continue
            open_p = _synth_float(
                seed, i * 7, row.get("open"), base=50_000.0, span=5_000.0
            )
            high_p = _synth_float(
                seed, i * 7 + 1, row.get("high"), base=open_p + 100.0, span=500.0
            )
            low_p = _synth_float(
                seed, i * 7 + 2, row.get("low"), base=open_p - 500.0, span=400.0
            )
            close_p = _synth_float(
                seed, i * 7 + 3, row.get("close"), base=low_p + 100.0, span=400.0
            )
            bars.append(
                {
                    "date": row.get("date"),
                    "open": open_p,
                    "high": high_p,
                    "low": low_p,
                    "close": close_p,
                    "volume": _synth_float(
                        seed, i * 7 + 4, row.get("volume"), base=100.0, span=500.0
                    ),
                    "volumeNotional": _synth_float(
                        seed,
                        i * 7 + 5,
                        row.get("volumeNotional"),
                        base=5_000_000.0,
                        span=1_000_000.0,
                    ),
                    "tradesDone": _synth_float(
                        seed, i * 7 + 6, row.get("tradesDone"), base=1_000.0, span=500.0
                    ),
                }
            )
        out.append(
            {
                "ticker": entry.get("ticker"),
                "baseCurrency": entry.get("baseCurrency"),
                "quoteCurrency": entry.get("quoteCurrency"),
                "priceData": bars,
            }
        )
    return out


def _synth_fundamentals(rows: list[Any], seed: str) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            continue
        out.append(
            {
                "date": row.get("date"),
                "marketCap": _synth_float(
                    seed, i * 5, row.get("marketCap"), base=1e11, span=5e10
                ),
                "enterpriseVal": _synth_float(
                    seed, i * 5 + 1, row.get("enterpriseVal"), base=1.1e11, span=5e10
                ),
                "peRatio": _synth_float(
                    seed, i * 5 + 2, row.get("peRatio"), base=15.0, span=10.0
                ),
                "pbRatio": _synth_float(
                    seed, i * 5 + 3, row.get("pbRatio"), base=3.0, span=5.0
                ),
                "trailingPEG1Y": _synth_float(
                    seed, i * 5 + 4, row.get("trailingPEG1Y"), base=1.2, span=1.0
                ),
            }
        )
    return out


def _synth_eod_meta(entry: dict[str, Any], seed: str) -> dict[str, object]:
    return {
        "ticker": entry.get("ticker"),
        "name": f"Synthetic security {seed}",
        "exchangeCode": "SYNTH",
        "startDate": entry.get("startDate"),
        "endDate": entry.get("endDate"),
        "description": f"Synthetic description for {seed}.",
    }


def _synth_crypto_meta(entries: list[Any], seed: str) -> list[dict[str, object]]:
    return [
        {
            "ticker": entry.get("ticker"),
            "baseCurrency": entry.get("baseCurrency"),
            "quoteCurrency": entry.get("quoteCurrency"),
            "name": f"Synthetic crypto {seed}",
            "description": f"Synthetic crypto description for {seed}.",
        }
        for entry in entries
        if isinstance(entry, dict)
    ]


def _synth_search(rows: list[Any]) -> list[dict[str, object]]:
    return [
        {
            "ticker": f"SYN{i + 1}",
            "name": f"Synthetic security {i + 1}",
            "assetType": "SyntheticAsset",
            "countryCode": "XX",
            "isActive": True,
            "openFIGI": None,
            "permaTicker": f"SYN{i + 1:010d}",
        }
        for i, row in enumerate(rows)
        if isinstance(row, dict)
    ]
