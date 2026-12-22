# tests/providers/test_provider_eodhd.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""EODHD BYOK provider tests: plans, bars, corporate actions, statements, errors."""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from fakes import FIXED_NOW, FakeClock, FakePool, FakeRaw
from leakcheck import LeakCheck, canary
from provider_contract import load_cassette, replay, replay_key

from pyeconomics.core import UnitKind
from pyeconomics.core.provenance import LicenceClass, LlmUse
from pyeconomics.data import (
    CachePolicy,
    CredentialError,
    DataError,
    LicenceError,
    ObservationFrequency,
    Query,
    RateLimitError,
    ResponseError,
    SearchHit,
    SeriesMeta,
    SeriesNotFoundError,
    Table,
    TransportError,
    cache,
    configure,
    quota,
    session_key,
    usage,
)
from pyeconomics.data.providers.base import Capability, KeyPlacement
from pyeconomics.data.providers.eodhd import (
    ADJUSTMENT_NOTE,
    BASIS_NOTE,
    DIVIDEND_NOTES,
    EODHD_PLANS,
    HOST,
    Eodhd,
    EodhdQuery,
)
from pyeconomics.data.transport.base import Request, Response
from pyeconomics.data.transport.http import HttpTransport
from pyeconomics.data.types import DateConvention, Weekday
from pyeconomics.data.usage import ledger, notices

if TYPE_CHECKING:
    from types import ModuleType

pytestmark = pytest.mark.filterwarnings(r"ignore:.*\[terms_notice\]")

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "record_cassettes.py"
TERMS_URL = "https://eodhd.com/financial-apis/terms-conditions"


def _load_recorder() -> ModuleType:
    spec = importlib.util.spec_from_file_location("record_cassettes_eodhd", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["record_cassettes_eodhd"] = module
    spec.loader.exec_module(module)
    return module


class _Canned:
    def __init__(
        self,
        body: object,
        *,
        status: int = 200,
        headers: tuple[tuple[str, str], ...] = (),
    ) -> None:
        self.raw = (
            body
            if isinstance(body, bytes)
            else json.dumps(body, separators=(",", ":")).encode()
        )
        self.status = status
        self.headers = headers
        self.sent: list[Request] = []

    def send(self, info: object, request: Request, *, key: object = None) -> Response:
        del info, key
        self.sent.append(request)
        return Response(self.status, self.raw, FIXED_NOW, self.headers)


def _bars() -> list[dict[str, object]]:
    """Two daily bars in the shape EODHD documents; the numbers are invented."""
    return [
        {
            "date": "2025-12-18",
            "open": 101.0,
            "high": 103.5,
            "low": 100.2,
            "close": 102.75,
            "adjusted_close": 100.75,
            "volume": 450_000,
        },
        {
            "date": "2025-12-19",
            "open": 102.8,
            "high": 104.0,
            "low": 102.0,
            "close": 103.5,
            "adjusted_close": 101.5,
            "volume": 510_000,
        },
    ]


def _dividends() -> list[dict[str, object]]:
    return [
        {
            "date": "2025-08-11",
            "declarationDate": "2025-07-31",
            "recordDate": "2025-08-11",
            "paymentDate": "2025-08-14",
            "period": "Quarterly",
            "value": 0.26,
            "unadjustedValue": 0.26,
            "currency": "USD",
        },
        {
            "date": "2025-11-10",
            "declarationDate": None,
            "recordDate": None,
            "paymentDate": None,
            "period": None,
            "value": 0.27,
            "unadjustedValue": 0.54,
            "currency": "USD",
        },
    ]


def _statement() -> dict[str, object]:
    """An income statement in the shape of EODHD's documentation page.

    The numbers are invented; EODHD sends a line item as text.
    """
    return {
        "currency_symbol": "USD",
        "yearly": {
            "2025-09-30": {
                "date": "2025-09-30",
                "filing_date": "2025-10-31",
                "currency_symbol": "USD",
                "totalRevenue": "1200.00",
                "netIncome": "310.50",
                "commonStockSharesOutstanding": "150.00",
                "researchDevelopment": None,
                "reportLabel": "FY 2025 annual",
            },
            "2024-09-30": {
                "date": "2024-09-30",
                "filing_date": "2024-11-01",
                "currency_symbol": "USD",
                "totalRevenue": 1100,
                "netIncome": "290.25",
                "commonStockSharesOutstanding": "152.00",
                "researchDevelopment": "80.00",
                "reportLabel": "FY 2024 annual",
            },
        },
        "quarterly": {
            "2025-09-30": {
                "date": "2025-09-30",
                "filing_date": "2025-10-31",
                "totalRevenue": "330.00",
            },
        },
    }


def _search_rows() -> list[dict[str, object]]:
    return [
        {
            "Code": "AAPL",
            "Exchange": "US",
            "Name": "Apple Inc",
            "Type": "Common Stock",
            "Country": "USA",
            "Currency": "USD",
            "ISIN": "US0378331005",
            "isPrimary": True,
            "previousClose": 277.9,
            "previousCloseDate": "2025-12-19",
        },
        {
            "Code": "AAPL",
            "Exchange": "BA",
            "Name": "Apple Inc DRC",
            "Type": "Common Stock",
            "Country": "Argentina",
            "Currency": "ARS",
            "ISIN": "US0378331005",
            "isPrimary": False,
            "previousClose": 15_000.0,
            "previousCloseDate": "2025-12-19",
        },
    ]


def _fetch(series_id: str, body: object, **options: object) -> Table:
    canned = _Canned(body)
    frame = Eodhd().fetch(
        EodhdQuery.model_validate({"series": (series_id,), **options}),
        transport=canned,
    )
    assert isinstance(frame, Table)
    return frame


# --- metadata, terms, plans and usage ------------------------------------------


def test_metadata_terms_plans_and_auth_match_the_2026_12_22_reading() -> None:
    info = Eodhd.info
    assert info.id == "eodhd"
    assert info.hosts == (HOST,) == ("eodhd.com",)
    assert info.terms.licence is LicenceClass.BYOK
    assert info.terms.llm_use is LlmUse.UNCLEAR
    assert info.terms.cache is CachePolicy.ALLOWED
    assert info.terms.terms_url == TERMS_URL
    assert info.terms.checked == dt.date(2026, 12, 22)
    assert (info.auth.name, info.auth.placement) == ("api_token", KeyPlacement.QUERY)
    assert info.auth.aliases == ()
    assert info.key_variable == "EODHD_API_KEY"
    assert info.usage_opt_in is False
    assert info.never_paid is False
    assert info.automated_collection is True
    assert info.capabilities == (
        Capability.FETCH,
        Capability.SEARCH,
        Capability.DESCRIBE,
    )
    assert info.plans == EODHD_PLANS

    free, subscription, enterprise = info.plans
    assert (free.name, free.per_minute, free.per_day) == ("free", 20, 20)
    assert (subscription.name, subscription.per_minute, subscription.per_day) == (
        "subscription",
        1_000,
        100_000,
    )
    assert (enterprise.name, enterprise.per_minute, enterprise.per_day) == (
        "enterprise",
        1_000,
        None,
    )
    for plan in info.plans:
        assert (plan.storage, plan.processing, plan.models) == (True, True, True)


def test_data_is_stored_only_under_cache_licensed() -> None:
    query = EodhdQuery(
        series=("AAPL.US",), start=dt.date(2025, 12, 18), end=dt.date(2025, 12, 19)
    )
    transport = _Canned(_bars())
    Eodhd().fetch(query, transport=transport)
    assert not cache.path().exists()

    configure(cache_licensed=True)
    with pytest.warns(UserWarning, match=r"\[licence_notice\]"):
        Eodhd().fetch(query, transport=transport)
    assert cache.path().exists()
    assert len(cache.entries("eodhd")) == 1


def test_every_plan_allows_a_model_binding_and_usage_is_counted() -> None:
    transport = _Canned(_bars())
    with quota.for_model():
        frame = Eodhd().fetch(EodhdQuery(series=("AAPL.US",)), transport=transport)
    assert isinstance(frame, Table)
    assert ledger.path().exists()
    assert usage.used("eodhd").day == 1


def test_first_fetch_emits_terms_notice_once_per_terms_date() -> None:
    transport = _Canned(_bars())
    with pytest.warns(UserWarning, match=r"\[terms_notice\]") as caught:
        Eodhd().fetch(EodhdQuery(series=("AAPL.US",)), transport=transport)
    Eodhd().fetch(EodhdQuery(series=("AAPL.US",)), transport=transport)
    assert notices.path().exists()
    # EODHD's terms allow storage, so the notice names the setting that turns it on.
    text = " ".join(str(warning.message) for warning in caught)
    assert "keeps none of it on disk unless you turn cache_licensed on" in text


# --- bars ----------------------------------------------------------------------


def test_daily_bars_are_a_table_with_step_10s_columns_and_the_adjustment_note() -> None:
    canned = _Canned(_bars())
    table = Eodhd().fetch(
        EodhdQuery(
            series=("eod:BRK-B.US",),
            start=dt.date(2025, 12, 1),
            end=dt.date(2025, 12, 31),
        ),
        transport=canned,
    )
    assert isinstance(table, Table)
    assert tuple(col.name for col in table.columns) == (
        "open",
        "high",
        "low",
        "close",
        "volume",
        "adj_close",
    )
    assert table.index == (dt.date(2025, 12, 18), dt.date(2025, 12, 19))
    assert table.column("adj_close").values == (100.75, 101.5)
    assert table.column("volume").values == (450_000.0, 510_000.0)
    assert table.columns[0].unit.kind is UnitKind.MONEY
    assert table.columns[4].unit.kind is UnitKind.COUNT
    assert table.meta.frequency is ObservationFrequency.DAILY
    assert table.meta.source_dating is DateConvention.POINT_IN_TIME
    assert table.meta.notes == (ADJUSTMENT_NOTE,)
    assert table.meta.dataset == "eod"
    sent = canned.sent[0]
    assert (sent.host, sent.path, sent.expects) == (HOST, "/api/eod/BRK-B.US", "json")
    assert sent.params == (
        ("fmt", "json"),
        ("from", "2025-12-01"),
        ("to", "2025-12-31"),
    )


def test_weekly_and_monthly_bars_are_indexed_by_their_periods_last_day() -> None:
    # EODHD dates a week or a month by its first trading day.
    canned = _Canned([{**_bars()[0], "date": "2025-12-15"}])
    weekly = Eodhd().fetch(
        EodhdQuery(
            series=("AAPL.US",),
            start=dt.date(2025, 12, 17),
            end=dt.date(2025, 12, 31),
            period="weekly",
        ),
        transport=canned,
    )
    assert isinstance(weekly, Table)
    assert weekly.meta.frequency is ObservationFrequency.WEEKLY
    assert weekly.meta.week_ends_on is Weekday.FRIDAY
    assert weekly.meta.source_dating is DateConvention.PERIOD_START
    assert weekly.index == (dt.date(2025, 12, 19),)
    # The week that holds the start is asked for whole.
    assert canned.sent[0].params == (
        ("fmt", "json"),
        ("period", "w"),
        ("from", "2025-12-11"),
        ("to", "2025-12-31"),
    )

    canned = _Canned([{**_bars()[0], "date": "2025-12-01"}])
    monthly = Eodhd().fetch(
        EodhdQuery(
            series=("AAPL.US",),
            start=dt.date(2025, 12, 17),
            end=dt.date(2025, 12, 31),
            period="monthly",
        ),
        transport=canned,
    )
    assert isinstance(monthly, Table)
    assert monthly.meta.frequency is ObservationFrequency.MONTHLY
    assert monthly.index == (dt.date(2025, 12, 31),)
    assert ("period", "m") in canned.sent[0].params
    assert ("from", "2025-12-01") in canned.sent[0].params


def test_an_empty_history_is_no_series_and_an_empty_window_is_an_empty_frame() -> None:
    # EODHD answers a renamed ticker, and a window with no bar, with [].
    with pytest.raises(SeriesNotFoundError, match=r"FB\.US"):
        Eodhd().fetch(EodhdQuery(series=("FB.US",)), transport=_Canned([]))
    empty = _fetch("AAPL.US", [], start=dt.date(2100, 1, 4), end=dt.date(2100, 1, 8))
    assert empty.index == ()
    assert len(empty.columns) == 6


# --- dividends and splits ------------------------------------------------------


def test_dividends_are_a_table_by_ex_date_in_the_currency_eodhd_names() -> None:
    canned = _Canned(_dividends())
    table = Eodhd().fetch(
        EodhdQuery(
            series=("dividends:AAPL.US",),
            start=dt.date(2025, 1, 1),
            end=dt.date(2025, 12, 31),
        ),
        transport=canned,
    )
    assert isinstance(table, Table)
    assert tuple(col.name for col in table.columns) == ("value", "unadjusted_value")
    assert table.index == (dt.date(2025, 8, 11), dt.date(2025, 11, 10))
    assert table.column("value").values == (0.26, 0.27)
    assert table.column("unadjusted_value").values == (0.26, 0.54)
    unit = table.columns[0].unit
    assert (unit.text, unit.kind, unit.currency) == (
        "USD per share",
        UnitKind.MONEY,
        "USD",
    )
    assert table.meta.frequency is ObservationFrequency.IRREGULAR
    assert table.meta.notes == DIVIDEND_NOTES
    assert canned.sent[0].path == "/api/div/AAPL.US"
    assert canned.sent[0].params == (
        ("fmt", "json"),
        ("from", "2025-01-01"),
        ("to", "2025-12-31"),
    )

    assert _fetch("dividends:BRK-A.US", []).index == ()


def test_same_day_dividends_are_summed_and_mixed_currencies_are_named() -> None:
    rows: list[dict[str, object]] = [
        {"date": "2025-05-15", "value": 0.5, "unadjustedValue": 0.5, "currency": "GBP"},
        {
            "date": "2025-05-15",
            "value": 1.0,
            "unadjustedValue": None,
            "currency": "USD",
        },
        {"date": "2025-11-14", "value": None, "unadjustedValue": "0.25"},
    ]
    table = _fetch("dividends:BP.LSE", rows)
    assert table.index == (dt.date(2025, 5, 15), dt.date(2025, 11, 14))
    assert table.column("value").values == (1.5, None)
    assert table.column("unadjusted_value").values == (0.5, 0.25)
    assert table.columns[0].unit.currency is None
    assert table.columns[0].unit.text == "Currency per share"
    notes = table.meta.notes
    assert "mixed_currencies: dividends are in GBP, USD; the unit names none" in notes
    assert (
        "same_day_dividends: dividends with one ex-dividend date are summed "
        "(2025-05-15)"
    ) in notes

    # A quote unit that is no ISO 4217 currency is named in the text only.
    pence = _fetch("dividends:BP.LSE", [{**rows[0], "currency": "GBX"}])
    assert (pence.columns[0].unit.text, pence.columns[0].unit.currency) == (
        "GBX per share",
        None,
    )


def test_splits_are_a_table_of_new_shares_over_old() -> None:
    canned = _Canned(
        [
            {"date": "2014-06-09", "split": "7.000000/1.000000"},
            {"date": "2020-08-31", "split": "4.000000/1.000000"},
            {"date": "2005-02-28", "split": "3.000000/2.000000"},
        ]
    )
    table = Eodhd().fetch(EodhdQuery(series=("splits:AAPL.US",)), transport=canned)
    assert isinstance(table, Table)
    assert tuple(col.name for col in table.columns) == (
        "ratio",
        "new_shares",
        "old_shares",
    )
    assert table.index == (
        dt.date(2005, 2, 28),
        dt.date(2014, 6, 9),
        dt.date(2020, 8, 31),
    )
    assert table.column("ratio").values == (1.5, 7.0, 4.0)
    assert table.column("old_shares").values == (2.0, 1.0, 1.0)
    assert table.columns[0].unit.kind is UnitKind.RATIO
    assert table.meta.dataset == "splits"
    assert canned.sent[0].path == "/api/splits/AAPL.US"
    assert canned.sent[0].params == (("fmt", "json"),)


@pytest.mark.parametrize(
    "rows",
    [
        [{"date": "2020-08-31", "split": "four for one"}],
        [{"date": "2020-08-31", "split": "4.000000/0.000000"}],
        [{"date": "2020-08-31", "split": 4}],
        [{"date": "2020-08-31", "split": "4.000000"}],
        [
            {"date": "2020-08-31", "split": "4.000000/1.000000"},
            {"date": "2020-08-31", "split": "2.000000/1.000000"},
        ],
    ],
)
def test_a_split_eodhd_does_not_document_is_a_response_error(rows: object) -> None:
    with pytest.raises(ResponseError):
        Eodhd().fetch(EodhdQuery(series=("splits:AAPL.US",)), transport=_Canned(rows))


# --- statements ----------------------------------------------------------------


def test_a_statement_is_a_table_by_period_end_with_period_basis_and_currency() -> None:
    canned = _Canned(_statement())
    table = Eodhd().fetch(
        EodhdQuery(series=("income_statement:AAPL.US",)), transport=canned
    )
    assert isinstance(table, Table)
    assert table.index == (dt.date(2024, 9, 30), dt.date(2025, 9, 30))
    # EODHD's own line-item names, the newest report's order first.
    assert tuple(col.name for col in table.columns) == (
        "totalRevenue",
        "netIncome",
        "commonStockSharesOutstanding",
        "researchDevelopment",
    )
    assert table.column("totalRevenue").values == (1100.0, 1200.0)
    assert table.column("researchDevelopment").values == (80.0, None)
    revenue, _, shares, _ = table.columns
    assert (revenue.unit.text, revenue.unit.kind, revenue.unit.currency) == (
        "USD",
        UnitKind.MONEY,
        "USD",
    )
    assert shares.unit.kind is UnitKind.COUNT
    assert table.meta.frequency is ObservationFrequency.IRREGULAR
    assert table.meta.source_dating is DateConvention.PERIOD_END
    assert table.meta.dataset == "income_statement"
    assert table.meta.title == "EODHD AAPL.US annual income statement"
    assert table.meta.notes == (
        "period: annual",
        BASIS_NOTE,
        "reporting_currency: USD",
        "text_fields_omitted: reportLabel",
    )
    sent = canned.sent[0]
    assert sent.path == "/api/v1.1/fundamentals/AAPL.US"
    assert sent.params == (
        ("filter", "Financials::Income_Statement"),
        ("fmt", "json"),
    )


def test_a_quarterly_statement_is_named_in_the_id_and_reads_the_openapi_shape() -> None:
    canned = _Canned(_statement())
    quarterly = Eodhd().fetch(
        EodhdQuery(series=("balance_sheet:AAPL.US:quarterly",)), transport=canned
    )
    assert isinstance(quarterly, Table)
    assert quarterly.index == (dt.date(2025, 9, 30),)
    assert quarterly.meta.notes[0] == "period: quarterly"
    assert quarterly.meta.title == "EODHD AAPL.US quarterly balance sheet"
    assert canned.sent[0].params[0] == ("filter", "Financials::Balance_Sheet")

    # EODHD's OpenAPI file shows an array under "annual" and no currency.
    listed = _fetch(
        "cash_flow:AAPL.US:annual",
        {
            "annual": [
                {"date": "2024-09-30", "freeCashFlow": 400},
                {"date": "2025-09-30", "freeCashFlow": "450.00"},
            ]
        },
    )
    assert listed.column("freeCashFlow").values == (400.0, 450.0)
    assert listed.columns[0].unit.currency is None
    assert listed.meta.notes == ("period: annual", BASIS_NOTE)


def test_only_the_shares_outstanding_are_a_count_and_not_money() -> None:
    report = {
        "date": "2025-09-30",
        "preferredSharesRedeemed": "10.00",
        "commonStockSharesOutstanding": "5.00",
    }
    table = _fetch(
        "balance_sheet:AAPL.US",
        {"currency_symbol": "USD", "yearly": {"2025-09-30": report}},
    )
    assert {col.name: col.unit.kind for col in table.columns} == {
        "preferredSharesRedeemed": UnitKind.MONEY,
        "commonStockSharesOutstanding": UnitKind.COUNT,
    }


@pytest.mark.parametrize("body", [[], {}, {"currency_symbol": "USD", "yearly": {}}])
def test_a_ticker_without_the_statement_is_not_found(body: object) -> None:
    with pytest.raises(SeriesNotFoundError, match=r"income_statement:VTI\.US"):
        Eodhd().fetch(
            EodhdQuery(series=("income_statement:VTI.US",)), transport=_Canned(body)
        )


@pytest.mark.parametrize(
    "body",
    [
        ["not-an-object"],
        {"yearly": "text"},
        {"yearly": ["not-an-object"]},
        {"yearly": {"2025-09-30": {"date": 20250930}}},
        {"yearly": {"not-a-date": {"totalRevenue": "1.00"}}},
    ],
)
def test_a_statement_eodhd_does_not_document_is_a_response_error(body: object) -> None:
    with pytest.raises(ResponseError):
        Eodhd().fetch(
            EodhdQuery(series=("income_statement:AAPL.US",)), transport=_Canned(body)
        )


# --- ids and queries -----------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "match"),
    [
        (EodhdQuery(series=("AAPL.US", "MSFT.US")), "one EODHD symbol"),
        (EodhdQuery(series=("fx:EURUSD",)), "start with one of"),
        (EodhdQuery(series=("^GSPC",)), "a code and an exchange"),
        (EodhdQuery(series=("eod:AAPL.US:quarterly",)), "a code and an exchange"),
        (
            EodhdQuery(series=("income_statement:AAPL.US:monthly",)),
            "':annual' or ':quarterly'",
        ),
        (
            EodhdQuery(series=("dividends:AAPL.US",), period="weekly"),
            "end-of-day bars only",
        ),
        (
            EodhdQuery(series=("income_statement:AAPL.US",), period="monthly"),
            "end-of-day bars only",
        ),
    ],
)
def test_an_id_or_a_period_eodhd_does_not_take_is_refused_before_any_request(
    query: EodhdQuery, match: str
) -> None:
    canned = _Canned(_bars())
    with pytest.raises(DataError, match=match):
        Eodhd().fetch(query, transport=canned)
    assert canned.sent == []


def test_a_plain_query_reads_daily_bars() -> None:
    canned = _Canned(_bars())
    frame = Eodhd().fetch(Query(series=("AAPL",)), transport=canned)
    assert isinstance(frame, Table)
    assert canned.sent[0].path == "/api/eod/AAPL"


# --- describe and search -------------------------------------------------------


def test_describe_reads_the_symbols_own_search_row() -> None:
    canned = _Canned(_search_rows())
    meta = Eodhd().describe("aapl.us", transport=canned)
    assert isinstance(meta, SeriesMeta)
    assert meta.title == "Apple Inc"
    assert (meta.unit.text, meta.unit.currency) == ("USD per share", "USD")
    assert meta.frequency is ObservationFrequency.DAILY
    assert meta.dataset == "eod"
    assert meta.notes == (ADJUSTMENT_NOTE, "instrument_type: Common Stock")
    sent = canned.sent[0]
    assert sent.path == "/api/search/aapl"
    assert sent.params == (("exchange", "us"), ("limit", "500"), ("fmt", "json"))

    # A symbol without a suffix is a US one; another exchange has its own row.
    assert Eodhd().describe("AAPL", transport=_Canned(_search_rows())).title == (
        "Apple Inc"
    )
    other = Eodhd().describe("dividends:AAPL.BA", transport=_Canned(_search_rows()))
    assert (other.title, other.unit.currency) == ("Apple Inc DRC", "ARS")
    assert other.frequency is ObservationFrequency.IRREGULAR
    assert other.dataset == "dividends"

    with pytest.raises(SeriesNotFoundError, match=r"MSFT\.US"):
        Eodhd().describe("MSFT.US", transport=_Canned(_search_rows()))


def test_describe_of_a_statement_or_of_splits_names_its_own_unit_and_notes() -> None:
    statement = Eodhd().describe(
        "cash_flow:AAPL.US:quarterly", transport=_Canned(_search_rows())
    )
    assert (statement.unit.text, statement.unit.currency) == ("USD", "USD")
    assert statement.source_dating is DateConvention.PERIOD_END
    assert statement.notes == (
        "period: quarterly",
        BASIS_NOTE,
        "instrument_type: Common Stock",
    )
    splits = Eodhd().describe(
        "splits:AAPL.US", transport=_Canned([{"Code": "AAPL", "Exchange": "US"}])
    )
    assert splits.unit.kind is UnitKind.COUNT
    assert splits.title == "AAPL.US"
    assert splits.notes == ()


def test_search_gives_each_hit_its_code_and_exchange() -> None:
    rows = [
        *_search_rows(),
        {"Code": "BAD CODE", "Exchange": "US", "Name": "Skipped"},
        {"Code": None, "Exchange": "US"},
        {"Code": "VTI", "Exchange": "US", "Name": "", "Type": ""},
    ]
    canned = _Canned(rows)
    hits = Eodhd().search("Apple Inc", limit=10, transport=canned)
    assert hits == (
        SearchHit(
            series_id="AAPL.US",
            title="Apple Inc",
            dataset="Common Stock",
            frequency=ObservationFrequency.DAILY,
        ),
        SearchHit(
            series_id="AAPL.BA",
            title="Apple Inc DRC",
            dataset="Common Stock",
            frequency=ObservationFrequency.DAILY,
        ),
        SearchHit(
            series_id="VTI.US",
            title="VTI.US",
            dataset=None,
            frequency=ObservationFrequency.DAILY,
        ),
    )
    assert canned.sent[0].path == "/api/search/Apple%20Inc"
    assert canned.sent[0].params == (("limit", "10"), ("fmt", "json"))
    assert len(Eodhd().search("apple", limit=1, transport=_Canned(rows))) == 1


# --- errors ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status", "body", "expected", "match"),
    [
        (401, b"Unauthenticated", CredentialError, "EODHD_API_KEY"),
        (403, b"Forbidden", CredentialError, "plan does not include"),
        (404, b"Ticker Not Found.", SeriesNotFoundError, "ZZZ.US"),
        (402, b"API Rate Limit Exceeded.", RateLimitError, "midnight GMT"),
        (500, b"", TransportError, "500"),
        (503, b"", TransportError, "503"),
        (418, b"", ResponseError, "418"),
        (200, b"<!DOCTYPE html><title>Maintenance</title>", TransportError, "HTML"),
    ],
)
def test_error_classification_covers_every_status_and_never_quotes_the_body(
    status: int, body: bytes, expected: type[DataError], match: str
) -> None:
    with pytest.raises(expected, match=match) as caught:
        Eodhd().fetch(
            EodhdQuery(series=("ZZZ.US",)), transport=_Canned(body, status=status)
        )
    assert body.decode() not in str(caught.value) or not body


def test_the_days_limit_and_the_minutes_limit_say_how_long_to_wait() -> None:
    with pytest.raises(RateLimitError, match="402") as spent:
        Eodhd().fetch(
            EodhdQuery(series=("AAPL.US",)), transport=_Canned(b"", status=402)
        )
    # FIXED_NOW is 15:00 UTC: nine hours to midnight GMT, when the day resets.
    assert spent.value.retry_after == 9 * 3_600.0

    with pytest.raises(RateLimitError, match="429") as limited:
        Eodhd().fetch(
            EodhdQuery(series=("AAPL.US",)),
            transport=_Canned(b"", status=429, headers=(("retry-after", "45"),)),
        )
    assert limited.value.retry_after == 45.0


def test_hosted_mode_refuses_before_any_request() -> None:
    canned = _Canned(_bars())
    configure(mode="hosted")
    with pytest.raises(LicenceError) as refused:
        Eodhd().fetch(EodhdQuery(series=("AAPL.US",)), transport=canned)
    assert refused.value.terms_url == TERMS_URL
    assert canned.sent == []


@pytest.mark.parametrize(
    ("series_id", "body"),
    [
        ("AAPL.US", {"not": "an array"}),
        ("AAPL.US", ["not-an-object"]),
        ("AAPL.US", [{"date": 20251219}]),
        ("AAPL.US", [{"date": "2025-99-99"}]),
        ("AAPL.US", [{**_bars()[0], "close": "n/a"}]),
        ("dividends:AAPL.US", ["not-an-object"]),
        ("dividends:AAPL.US", [{"date": "2025-08-11", "value": True}]),
        ("splits:AAPL.US", {"not": "an array"}),
    ],
)
def test_malformed_payloads_raise_response_error(series_id: str, body: object) -> None:
    with pytest.raises(ResponseError):
        Eodhd().fetch(EodhdQuery(series=(series_id,)), transport=_Canned(body))
    with pytest.raises(ResponseError):
        Eodhd().describe("AAPL.US", transport=_Canned({"not": "an array"}))


# --- recorded cases --------------------------------------------------------------


def test_the_recorded_statements_carry_period_basis_and_currency() -> None:
    for name, period in (
        ("fetch_statement", "annual"),
        ("fetch_statement_quarterly", "quarterly"),
    ):
        case = next(c for c in Eodhd.cases if c.name == name)
        table = Eodhd().run_case(
            case, key=replay_key(Eodhd, case), transport=replay("eodhd", case)
        )
        assert isinstance(table, Table)
        assert load_cassette("eodhd", case).synthetic is True
        assert f"period: {period}" in table.meta.notes
        assert BASIS_NOTE in table.meta.notes
        assert any(note.startswith("reporting_currency: ") for note in table.meta.notes)
        assert len(table.index) == 4
        assert len(table.columns) > 1
        assert all(
            col.unit.kind in {UnitKind.MONEY, UnitKind.COUNT} for col in table.columns
        )


def test_the_recorded_bars_actions_describe_and_search_parse() -> None:
    results = {}
    for case in Eodhd.cases:
        if case.expect is None:
            results[case.name] = Eodhd().run_case(
                case, key=replay_key(Eodhd, case), transport=replay("eodhd", case)
            )
            assert load_cassette("eodhd", case).synthetic is True
    bars = results["fetch_eod"]
    assert isinstance(bars, Table)
    assert 0 < len(bars.index) <= 24
    monthly = results["fetch_monthly"]
    assert isinstance(monthly, Table)
    assert monthly.meta.frequency is ObservationFrequency.MONTHLY
    assert 0 < len(monthly.index) <= 12
    dividends = results["fetch_dividends"]
    assert isinstance(dividends, Table)
    assert len(dividends.index) > 0
    assert dividends.columns[0].unit.currency == "USD"
    splits = results["fetch_splits"]
    assert isinstance(splits, Table)
    assert len(splits.index) > 0
    described = results["describe_ok"]
    assert isinstance(described, SeriesMeta)
    assert described.title.startswith("Synthetic security")
    hits = results["search_ok"]
    assert isinstance(hits, tuple)
    assert 0 < len(hits) <= 5
    empty = results["empty_window"]
    assert isinstance(empty, Table)
    assert empty.index == ()


# --- synthesis, trimming and the key ---------------------------------------------


def test_synthesize_leaves_zero_observed_values_across_every_endpoint() -> None:
    recorder = _load_recorder()
    provider = Eodhd()
    samples: list[tuple[Request, object, str]] = [
        (
            Request(
                host=HOST, path="/api/eod/AAPL.US", series="AAPL.US", expects="json"
            ),
            _bars(),
            "AAPL.US",
        ),
        (
            Request(
                host=HOST,
                path="/api/div/AAPL.US",
                series="dividends:AAPL.US",
                expects="json",
            ),
            [
                *_dividends(),
                {
                    "date": "2025-05-12",
                    "period": "A long description of the period",
                    "value": "0.25",
                    "unadjustedValue": 0.25,
                    "currency": "US dollars",
                },
                "not-an-object",
            ],
            "dividends:AAPL.US",
        ),
        (
            Request(
                host=HOST,
                path="/api/splits/AAPL.US",
                series="splits:AAPL.US",
                expects="json",
            ),
            [
                {"date": "2020-08-31", "split": "4.000000/1.000000"},
                {"date": "2014-06-09", "split": "7.000000/1.000000"},
                {"date": "2005-02-28", "split": "2.000000/1.000000"},
                {"date": "2000-06-21", "split": "3.000000/1.000000"},
                {"date": "1987-06-16", "split": "5.000000/1.000000"},
                {"date": "1980-01-02", "split": "6.000000/1.000000"},
                "not-an-object",
            ],
            "splits:AAPL.US",
        ),
        (
            Request(
                host=HOST,
                path="/api/v1.1/fundamentals/AAPL.US",
                params=(("filter", "Financials::Income_Statement"),),
                series="income_statement:AAPL.US",
                expects="json",
            ),
            {
                **_statement(),
                "annual": [
                    {
                        "date": "2025-09-30",
                        "totalRevenue": 1200,
                        "note": "NA",
                        "flag": True,
                        "comment": "",
                    },
                    "not-an-object",
                ],
            },
            "income_statement:AAPL.US",
        ),
        (
            Request(
                host=HOST,
                path="/api/search/AAPL",
                params=(("exchange", "US"),),
                series="AAPL.US",
                expects="json",
            ),
            [*_search_rows()[:1], "not-an-object"],
            "AAPL.US",
        ),
        (
            Request(host=HOST, path="/api/search/apple", expects="json"),
            _search_rows(),
            "search_ok-0",
        ),
    ]
    for request, payload, seed in samples:
        original = json.dumps(payload, separators=(",", ":")).encode()
        response = Response(200, original, FIXED_NOW)
        synthetic = provider.synthesize(request, response, seed=seed)
        assert recorder.leftovers(request, original, synthetic.body) == [], request.path
        # A synthetic answer still parses as the source's own.
        assert json.loads(synthetic.body) != payload

    kept = json.loads(
        provider.synthesize(
            samples[4][0], Response(200, b"{}", FIXED_NOW), seed="x"
        ).body
    )
    assert kept == {}


def test_a_synthetic_answer_never_repeats_the_value_it_replaces() -> None:
    provider = Eodhd()
    request = Request(
        host=HOST, path="/api/eod/AAPL.US", series="AAPL.US", expects="json"
    )
    first = json.loads(
        provider.synthesize(
            request, Response(200, json.dumps(_bars()).encode(), FIXED_NOW), seed="s"
        ).body
    )
    # Feed the synthetic answer back: every number must move again.
    again = json.loads(
        provider.synthesize(
            request, Response(200, json.dumps(first).encode(), FIXED_NOW), seed="s"
        ).body
    )
    for before, after in zip(first, again, strict=True):
        assert before["date"] == after["date"]
        assert all(before[name] != after[name] for name in before if name != "date")

    statement = Request(
        host=HOST,
        path="/api/v1.1/fundamentals/AAPL.US",
        series="income_statement:AAPL.US",
        expects="json",
    )
    body = {"yearly": {"2025-09-30": {"date": "2025-09-30", "a": "1.00", "b": 2.5}}}
    once = json.loads(
        provider.synthesize(
            statement, Response(200, json.dumps(body).encode(), FIXED_NOW), seed="s"
        ).body
    )
    twice = json.loads(
        provider.synthesize(
            statement, Response(200, json.dumps(once).encode(), FIXED_NOW), seed="s"
        ).body
    )
    assert once["yearly"]["2025-09-30"]["a"] != twice["yearly"]["2025-09-30"]["a"]
    assert once["yearly"]["2025-09-30"]["b"] != twice["yearly"]["2025-09-30"]["b"]

    splits = Request(
        host=HOST, path="/api/splits/AAPL.US", series="splits:AAPL.US", expects="json"
    )
    made = json.loads(
        provider.synthesize(
            splits,
            Response(
                200, b'[{"date":"2020-08-31","split":"4.000000/1.000000"}]', FIXED_NOW
            ),
            seed="s",
        ).body
    )
    remade = json.loads(
        provider.synthesize(
            splits, Response(200, json.dumps(made).encode(), FIXED_NOW), seed="s"
        ).body
    )
    assert made[0]["split"] != remade[0]["split"]


def test_trim_recording_bounds_every_endpoint() -> None:
    provider = Eodhd()
    query = Query(series=("AAPL.US",), max_observations=2)

    def trimmed(request: Request, body: object, query: Query = query) -> Any:
        raw = json.dumps(body).encode()
        return json.loads(
            provider.trim_recording(request, Response(200, raw, FIXED_NOW), query).body
        )

    eod = Request(host=HOST, path="/api/eod/AAPL.US", series="AAPL.US", expects="json")
    rows = [{"date": f"2025-12-0{day}", "close": day} for day in range(1, 6)]
    assert trimmed(eod, rows) == rows[-2:]
    assert trimmed(eod, {"unexpected": "object"}) == {"unexpected": "object"}

    search = Request(host=HOST, path="/api/search/apple", expects="json")
    assert (
        len(trimmed(search, [{"Code": f"T{i}", "Exchange": "US"} for i in range(9)]))
        == 5
    )

    describe = Request(
        host=HOST, path="/api/search/AAPL", series="AAPL.US", expects="json"
    )
    assert trimmed(describe, [*_search_rows(), "not-an-object"]) == _search_rows()[:1]

    statement = Request(
        host=HOST,
        path="/api/v1.1/fundamentals/AAPL.US",
        series="income_statement:AAPL.US",
        expects="json",
    )
    one = Query(series=("income_statement:AAPL.US",), max_observations=1)
    kept = trimmed(statement, _statement(), one)
    assert isinstance(kept, dict)
    assert list(kept) == ["currency_symbol", "yearly"]
    assert list(kept["yearly"]) == ["2025-09-30"]
    quarterly = Query(
        series=("income_statement:AAPL.US:quarterly",), max_observations=4
    )
    assert list(trimmed(statement, _statement(), quarterly)) == [
        "currency_symbol",
        "quarterly",
    ]

    failed = Response(404, b"Ticker Not Found.", FIXED_NOW)
    assert provider.trim_recording(eod, failed, query) == failed
    empty = Response(200, b"", FIXED_NOW)
    assert provider.trim_recording(eod, empty, query) == empty


def test_http_transport_sends_the_token_as_a_query_parameter_and_leaks_no_canary() -> (
    None
):
    planted = canary("eodhd")
    pool = FakePool(
        FakeRaw(200, json.dumps(_bars()).encode()),
        FakeRaw(401, b"Unauthenticated"),
    )
    clock = FakeClock()
    transport = HttpTransport(
        pool=pool,
        clock=clock.monotonic,
        sleep=clock.sleep,
        now=lambda: FIXED_NOW,
        jitter=lambda ceiling: ceiling,
    )
    check = LeakCheck(planted)
    configure(cache_licensed=True)
    with session_key("eodhd", planted.held):
        frame = check.run(
            lambda: Eodhd().fetch(EodhdQuery(series=("AAPL.US",)), transport=transport)
        )
        assert frame is not None
        check.add("frame", frame.canonical_json())
        check.run(
            lambda: Eodhd().fetch(EodhdQuery(series=("MSFT.US",)), transport=transport)
        )
    for file in (ledger.path(), notices.path(), cache.path()):
        if file.exists():
            check.add(file.name, file.read_bytes())
    assert len(pool.calls) == 2
    sent_in_query = f"api_token={planted.value}" in pool.calls[0].url
    assert sent_in_query
    assert pool.calls[0].url.startswith("https://eodhd.com/api/eod/AAPL.US?")
    check.assert_clean()
