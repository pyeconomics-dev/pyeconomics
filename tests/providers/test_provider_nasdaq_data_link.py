# tests/providers/test_provider_nasdaq_data_link.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Nasdaq Data Link BYOK provider tests: tables, filters, metadata and errors."""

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
from pyeconomics.data.providers.nasdaq_data_link import (
    HOST,
    NASDAQ_DATA_LINK_PLANS,
    PAGE_ROWS,
    NasdaqDataLink,
    NasdaqDataLinkQuery,
)
from pyeconomics.data.transport.base import Request, Response
from pyeconomics.data.transport.http import HttpTransport
from pyeconomics.data.types import DateConvention
from pyeconomics.data.usage import ledger, notices

if TYPE_CHECKING:
    from types import ModuleType

pytestmark = pytest.mark.filterwarnings(r"ignore:.*\[terms_notice\]")

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "record_cassettes.py"
TERMS_URL = "https://data.nasdaq.com/terms"
SERIES = "SHARADAR/SF1:ticker=AAPL:dimension=MRY"
TABLE_PATH = "/api/v3/datatables/SHARADAR/SF1.json"
PAGE = ("qopts.per_page", str(PAGE_ROWS))


def _load_recorder() -> ModuleType:
    spec = importlib.util.spec_from_file_location("record_cassettes_ndl", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["record_cassettes_ndl"] = module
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


def _columns() -> list[dict[str, str]]:
    return [
        {"name": "ticker", "type": "String"},
        {"name": "dimension", "type": "String"},
        {"name": "calendardate", "type": "Date"},
        {"name": "reportperiod", "type": "Date"},
        {"name": "revenue", "type": "BigDecimal(38,0)"},
        {"name": "eps", "type": "BigDecimal(20,5)"},
        {"name": "shares", "type": "Integer"},
        {"name": "label", "type": "text"},
    ]


def _rows() -> list[list[Any]]:
    """Three rows as the API answers them, unsorted; every number is invented."""
    return [
        ["AAPL", "MRY", "2024-12-31", "2024-09-28", 1100.0, "55.5", None, "FY"],
        ["AAPL", "MRY", "2025-12-31", "2025-09-27", 1200.0, "60.25", 7, "FY"],
        ["AAPL", "MRY", "2023-12-31", "2023-09-30", 1000, "50", 5, "FY"],
    ]


def _table(
    rows: list[list[Any]] | None = None,
    columns: list[dict[str, str]] | None = None,
    cursor: str | None = None,
) -> dict[str, object]:
    """A table answer in the shape Nasdaq's own client reads."""
    return {
        "datatable": {
            "data": _rows() if rows is None else rows,
            "columns": _columns() if columns is None else columns,
        },
        "meta": {"next_cursor_id": cursor},
    }


def _metadata() -> dict[str, object]:
    """A table's metadata; the name and the description are invented."""
    return {
        "datatable": {
            "vendor_code": "SHARADAR",
            "datatable_code": "SF1",
            "name": "An Invented Table Of Fundamentals",
            "description": "An invented description of the table, in a sentence.",
            "columns": _columns(),
            "filters": ["ticker", "dimension", "calendardate"],
            "primary_key": ["ticker", "dimension", "calendardate"],
            "premium": True,
            "status": {
                "refreshed_at": "2025-12-19T22:10:11.000Z",
                "status": "ON TIME",
                "expected_at": "*",
                "update_frequency": "CONTINUOUS",
            },
        }
    }


def _error(code: str) -> bytes:
    return json.dumps(
        {"quandl_error": {"code": code, "message": "The source's own words."}}
    ).encode()


def _fetch(series_id: str, body: object, **options: object) -> Table:
    canned = _Canned(body)
    frame = NasdaqDataLink().fetch(
        NasdaqDataLinkQuery.model_validate({"series": (series_id,), **options}),
        transport=canned,
    )
    assert isinstance(frame, Table)
    return frame


# --- metadata, terms, plans and usage ------------------------------------------


def test_metadata_terms_plans_and_auth_match_the_2026_12_22_reading() -> None:
    info = NasdaqDataLink.info
    assert info.id == "nasdaq_data_link"
    assert info.hosts == (HOST,) == ("data.nasdaq.com",)
    assert info.terms.licence is LicenceClass.BYOK
    assert info.terms.llm_use is LlmUse.UNCLEAR
    assert info.terms.cache is CachePolicy.FORBIDDEN
    assert info.terms.terms_url == TERMS_URL
    assert info.terms.checked == dt.date(2026, 12, 22)
    assert info.terms.notice is not None
    assert info.terms.notice.startswith("This data stays on the subscriber's machine.")
    assert (info.auth.name, info.auth.placement) == (
        "x-api-token",
        KeyPlacement.HEADER,
    )
    assert info.auth.aliases == ()
    assert info.key_variable == "NASDAQ_DATA_LINK_API_KEY"
    assert info.usage_opt_in is False
    assert info.never_paid is False
    assert info.automated_collection is True
    assert info.capabilities == (Capability.FETCH, Capability.DESCRIBE)
    assert info.ttl_seconds == 0
    assert info.plans == NASDAQ_DATA_LINK_PLANS

    standard, premium = info.plans
    assert (standard.name, standard.per_minute, standard.per_day) == (
        "standard",
        200,
        50_000,
    )
    assert (premium.name, premium.per_minute, premium.per_day) == (
        "premium",
        500,
        720_000,
    )
    for plan in info.plans:
        assert (plan.storage, plan.processing, plan.models) == (False, True, True)


def test_the_data_is_never_stored_whatever_the_user_allows() -> None:
    query = NasdaqDataLinkQuery(series=(SERIES,))
    transport = _Canned(_table())
    NasdaqDataLink().fetch(query, transport=transport)
    assert not cache.path().exists()

    # No opt-in opens a store to terms that forbid it: every fetch asks again.
    configure(cache_licensed=True, plans={"nasdaq_data_link": "premium"})
    NasdaqDataLink().fetch(query, transport=transport)
    NasdaqDataLink().fetch(query, transport=transport)
    assert not cache.path().exists()
    assert len(transport.sent) == 3

    # Reuse inside one block of work stays in memory.
    with cache.memo():
        NasdaqDataLink().fetch(query, transport=transport)
        NasdaqDataLink().fetch(query, transport=transport)
    assert len(transport.sent) == 4
    assert not cache.path().exists()


def test_every_plan_allows_a_model_binding_and_usage_is_counted() -> None:
    transport = _Canned(_table())
    with quota.for_model():
        frame = NasdaqDataLink().fetch(
            NasdaqDataLinkQuery(series=(SERIES,)), transport=transport
        )
    assert isinstance(frame, Table)
    assert ledger.path().exists()
    assert usage.used("nasdaq_data_link").day == 1


def test_first_fetch_emits_terms_notice_once_per_terms_date() -> None:
    transport = _Canned(_table())
    with pytest.warns(UserWarning, match=r"\[terms_notice\]") as caught:
        NasdaqDataLink().fetch(
            NasdaqDataLinkQuery(series=(SERIES,)), transport=transport
        )
    NasdaqDataLink().fetch(NasdaqDataLinkQuery(series=(SERIES,)), transport=transport)
    assert notices.path().exists()
    # The notice promises no storage a setting could turn on: none ever stores it.
    text = " ".join(str(warning.message) for warning in caught)
    assert "never keeps any of it on disk, whatever cache_licensed says" in text
    assert "unless you turn" not in text


# --- tables ----------------------------------------------------------------------


def test_a_table_is_indexed_by_its_first_date_column_and_keeps_its_numbers() -> None:
    canned = _Canned(_table())
    table = NasdaqDataLink().fetch(
        NasdaqDataLinkQuery(series=(SERIES,)), transport=canned
    )
    assert isinstance(table, Table)
    # The API answers rows unsorted; the frame is by date.
    assert table.index == (
        dt.date(2023, 12, 31),
        dt.date(2024, 12, 31),
        dt.date(2025, 12, 31),
    )
    assert tuple(col.name for col in table.columns) == ("revenue", "eps", "shares")
    assert table.column("revenue").values == (1000.0, 1100.0, 1200.0)
    assert table.column("eps").values == (50.0, 55.5, 60.25)
    assert table.column("shares").values == (5.0, None, 7.0)
    unit = table.columns[0].unit
    assert (unit.text, unit.currency) == ("Not stated by the source", None)
    assert table.meta.frequency is ObservationFrequency.IRREGULAR
    assert table.meta.source_dating is DateConvention.POINT_IN_TIME
    assert (table.meta.table_id, table.meta.dataset) == (SERIES, "SHARADAR/SF1")
    assert table.meta.title == "Nasdaq Data Link SHARADAR/SF1"
    assert table.meta.terms == NasdaqDataLink.info.terms
    # The filters say what the rows are: a statement's period and basis here.
    assert table.meta.notes == (
        "index_column: calendardate",
        "filters: ticker=AAPL, dimension=MRY",
        "columns_left_out: ticker, dimension, reportperiod, label",
    )
    sent = canned.sent[0]
    assert (sent.host, sent.path, sent.expects) == (HOST, TABLE_PATH, "json")
    assert sent.params == (("ticker", "AAPL"), ("dimension", "MRY"), PAGE)
    assert sent.series == SERIES


def test_date_column_and_columns_choose_the_index_and_what_is_asked_for() -> None:
    canned = _Canned(_table())
    table = NasdaqDataLink().fetch(
        # A mapping of filters is accepted as well as pairs.
        NasdaqDataLinkQuery.model_validate(
            {
                "series": ("SHARADAR/SF1",),
                "filters": {"ticker": "AAPL", "dimension": "MRY"},
                "columns": ("revenue", "eps"),
                "date_column": "reportperiod",
            }
        ),
        transport=canned,
    )
    assert isinstance(table, Table)
    assert table.index == (
        dt.date(2023, 9, 30),
        dt.date(2024, 9, 28),
        dt.date(2025, 9, 27),
    )
    assert table.meta.notes[0] == "index_column: reportperiod"
    assert "columns_left_out: ticker, dimension, calendardate, label" in (
        table.meta.notes
    )
    # The date column joins the columns asked for, once.
    assert canned.sent[0].params == (
        ("ticker", "AAPL"),
        ("dimension", "MRY"),
        ("qopts.columns", "reportperiod,revenue,eps"),
        PAGE,
    )

    named = _Canned(_table())
    NasdaqDataLink().fetch(
        NasdaqDataLinkQuery(
            series=(SERIES,),
            columns=("calendardate", "revenue"),
            date_column="calendardate",
        ),
        transport=named,
    )
    assert ("qopts.columns", "calendardate,revenue") in named.sent[0].params

    plain = _Canned(_table())
    NasdaqDataLink().fetch(
        NasdaqDataLinkQuery(series=(SERIES,), columns=("calendardate", "eps")),
        transport=plain,
    )
    assert ("qopts.columns", "calendardate,eps") in plain.sent[0].params


def test_the_window_and_the_newest_rows_are_cut_from_what_the_table_answers() -> None:
    window = _fetch(SERIES, _table(), start="2024-01-01", end="2024-12-31")
    assert window.index == (dt.date(2024, 12, 31),)
    newest = _fetch(SERIES, _table(), max_observations=1)
    assert newest.index == (dt.date(2025, 12, 31),)
    # A window before the table's first row is an empty frame, not a failure.
    before = _fetch(SERIES, _table(), start="1900-01-01", end="1900-01-10")
    assert before.index == ()
    assert tuple(col.name for col in before.columns) == ("revenue", "eps", "shares")


def test_a_column_is_numbers_by_its_type_and_then_by_its_cells() -> None:
    columns = [
        {"name": "date", "type": "Date"},
        {"name": "untyped", "type": ""},
        {"name": "words", "type": "double"},
        {"name": "flags", "type": "double"},
        {"name": "stamp", "type": "DateTime"},
    ]
    rows = [
        ["2025-01-03", "1,250.5", "n/a", True, "2025-01-03T10:00:00Z"],
        ["2025-01-02", "", "7", False, None],
    ]
    table = _fetch("ZACKS/FC", _table(rows, columns))
    # A column without a type is read by its cells; text and flags are not numbers.
    assert tuple(col.name for col in table.columns) == ("untyped",)
    assert table.column("untyped").values == (None, 1250.5)
    assert table.meta.notes == (
        "index_column: date",
        "columns_left_out: words, flags, stamp",
    )
    assert table.meta.dataset == "ZACKS/FC"


def test_a_row_without_a_date_is_left_out_and_counted() -> None:
    rows = [*_rows(), ["AAPL", "MRY", None, None, 900.0, "40", 4, "FY"]]
    table = _fetch(SERIES, _table(rows))
    assert len(table.index) == 3
    assert table.meta.notes[-1] == "rows_without_date: 1 rows have no calendardate"


def test_many_left_out_columns_are_named_up_to_two_dozen() -> None:
    columns = [
        {"name": "date", "type": "Date"},
        {"name": "value", "type": "double"},
        *({"name": f"word{i}", "type": "String"} for i in range(30)),
    ]
    rows = [["2025-01-02", 1.5, *("x" for _ in range(30))]]
    table = _fetch("ZACKS/FC", _table(rows, columns))
    left_out = table.meta.notes[-1]
    assert left_out.startswith("columns_left_out: word0, word1, ")
    assert left_out.endswith("word23 and 6 more")


# --- filters and ids -----------------------------------------------------------


def test_filters_come_from_the_id_and_the_query_and_take_range_operators() -> None:
    canned = _Canned(_table())
    NasdaqDataLink().fetch(
        NasdaqDataLinkQuery(
            series=("SHARADAR/SF1:ticker=AAPL,MSFT",),
            filters=(("calendardate.gte", "2023-01-01"), ("dimension", "MRY")),
            date_column="reportperiod",
        ),
        transport=_Canned(_table()),
    )
    table = NasdaqDataLink().fetch(
        NasdaqDataLinkQuery(
            series=("SHARADAR/SF1:ticker=AAPL",),
            filters=(("calendardate.gte", "2023-01-01"), ("dimension", "MRY")),
        ),
        transport=canned,
    )
    assert isinstance(table, Table)
    assert canned.sent[0].params == (
        ("ticker", "AAPL"),
        ("calendardate.gte", "2023-01-01"),
        ("dimension", "MRY"),
        PAGE,
    )
    assert (
        "filters: ticker=AAPL, calendardate.gte=2023-01-01, dimension=MRY"
        in table.meta.notes
    )
    # A plain query reads the id's own filters.
    plain = _Canned(_table())
    NasdaqDataLink().fetch(Query(series=(SERIES,)), transport=plain)
    assert plain.sent[0].params == (("ticker", "AAPL"), ("dimension", "MRY"), PAGE)


@pytest.mark.parametrize(
    "series_id",
    [
        "SF1",
        "SHARADAR/SF-1",
        "SHARADAR/SF1/EXTRA",
        "SHARADAR/SF1:ticker",
        "SHARADAR/SF1:=AAPL",
        "SHARADAR/SF1:ticker.like=AAPL",
        "SHARADAR/SF1:ticker=",
        "SHARADAR/SF1:ticker=AAPL:ticker=MSFT",
        "SHARADAR/SF1:api_key=whatever",
        "SHARADAR/SF1:token.gte=whatever",
    ],
)
def test_an_id_the_tables_api_does_not_take_is_refused_before_any_request(
    series_id: str,
) -> None:
    canned = _Canned(_table())
    with pytest.raises(DataError, match=r"nasdaq_data_link|filter"):
        NasdaqDataLink().fetch(Query(series=(series_id,)), transport=canned)
    with pytest.raises(DataError):
        NasdaqDataLink().describe(series_id, transport=canned)
    assert canned.sent == []


def test_a_filter_given_in_the_id_and_in_the_query_is_refused() -> None:
    canned = _Canned(_table())
    with pytest.raises(DataError, match="a filter is given once"):
        NasdaqDataLink().fetch(
            NasdaqDataLinkQuery(series=(SERIES,), filters=(("ticker", "MSFT"),)),
            transport=canned,
        )
    with pytest.raises(DataError, match="one Nasdaq Data Link table at a time"):
        NasdaqDataLink().fetch(
            Query(series=("SHARADAR/SF1", "SHARADAR/SEP")), transport=canned
        )
    assert canned.sent == []


@pytest.mark.parametrize(
    "options",
    [
        {"filters": {"ticker name": "AAPL"}},
        {"filters": {"ticker": " AAPL"}},
        {"filters": {"ticker": "AAPL&dimension=MRY"}},
        {"filters": {"api_key": "whatever"}},
        {"filters": (("ticker", "AAPL"), ("ticker", "MSFT"))},
        {"filters": {f"c{i}": "x" for i in range(33)}},
        {"columns": ("revenue", "revenue")},
        {"columns": ("revenue,eps",)},
        {"date_column": "report period"},
    ],
)
def test_a_query_option_the_tables_api_does_not_take_is_refused(
    options: dict[str, object],
) -> None:
    with pytest.raises(ValueError, match=r"filter|columns|date_column"):
        NasdaqDataLinkQuery.model_validate({"series": ("SHARADAR/SF1",), **options})


# --- what a table cannot be read as --------------------------------------------


def test_more_rows_than_one_request_reads_is_refused_with_what_to_narrow() -> None:
    with pytest.raises(DataError, match=r"over 10000 rows.*narrow it with filters"):
        _fetch("SHARADAR/SEP", _table(cursor="djFfMTAwMDBfMTcwMDAwMDAwMA"))


def test_two_rows_for_one_date_ask_for_more_filters() -> None:
    rows = [*_rows(), ["MSFT", "MRY", "2025-12-31", "2025-06-30", 9.0, "1", 1, "FY"]]
    with pytest.raises(DataError, match="more than one row for a date"):
        _fetch("SHARADAR/SF1:dimension=MRY", _table(rows))


def test_a_table_needs_a_date_column_to_index_by() -> None:
    columns = [{"name": "ticker", "type": "String"}, {"name": "x", "type": "double"}]
    with pytest.raises(DataError, match="no Date column to index by"):
        _fetch("SHARADAR/TICKERS", _table([["AAPL", 1.0]], columns))
    with pytest.raises(DataError, match="no column named by date_column"):
        _fetch(SERIES, _table(), date_column="datekey")


@pytest.mark.parametrize(
    "body",
    [
        [],
        {"datatable": None},
        {"datatable": {"columns": "none", "data": []}},
        {"datatable": {"columns": [{"type": "Date"}], "data": []}},
        {"datatable": {"columns": ["calendardate"], "data": []}},
        {"datatable": {"columns": [{"name": "d", "type": "Date"}], "data": "x"}},
        {"datatable": {"columns": [{"name": "d", "type": "Date"}], "data": [[1, 2]]}},
        {"datatable": {"columns": [{"name": "d", "type": "Date"}], "data": ["x"]}},
        {
            "datatable": {
                "columns": [{"name": "d", "type": "Date"}],
                "data": [[20251231]],
            }
        },
        {
            "datatable": {
                "columns": [{"name": "d", "type": "Date"}],
                "data": [["2025-99-99"]],
            }
        },
    ],
)
def test_malformed_payloads_raise_response_error(body: object) -> None:
    with pytest.raises(ResponseError):
        _fetch(SERIES, body)


# --- describe ------------------------------------------------------------------


def test_describe_reads_the_tables_metadata() -> None:
    canned = _Canned(_metadata())
    meta = NasdaqDataLink().describe(SERIES, transport=canned)
    assert isinstance(meta, SeriesMeta)
    assert (meta.series_id, meta.dataset) == (SERIES, "SHARADAR/SF1")
    assert meta.title == "An Invented Table Of Fundamentals"
    assert meta.frequency is ObservationFrequency.IRREGULAR
    assert meta.unit.text == "Not stated by the source"
    assert meta.notes == (
        "filterable_columns: ticker, dimension, calendardate",
        "primary_key: ticker, dimension, calendardate",
        (
            "columns: ticker (String), dimension (String), calendardate (Date), "
            "reportperiod (Date), revenue (BigDecimal(38,0)), "
            "eps (BigDecimal(20,5)), shares (Integer), label (text)"
        ),
    )
    sent = canned.sent[0]
    assert (sent.host, sent.path, sent.params, sent.expects) == (
        HOST,
        "/api/v3/datatables/SHARADAR/SF1/metadata.json",
        (),
        "json",
    )


def test_describe_of_sparse_metadata_falls_back_to_the_tables_code() -> None:
    sparse = {"datatable": {"name": " ", "columns": "none", "filters": []}}
    meta = NasdaqDataLink().describe("SHARADAR/SF1", transport=_Canned(sparse))
    assert (meta.title, meta.notes) == ("SHARADAR/SF1", ())
    with pytest.raises(ResponseError, match="no datatable metadata"):
        NasdaqDataLink().describe("SHARADAR/SF1", transport=_Canned({"datatable": 1}))


# --- errors ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status", "body", "expected", "match"),
    [
        (400, _error("QEAx01"), CredentialError, "NASDAQ_DATA_LINK_API_KEY"),
        (401, b"", CredentialError, "NASDAQ_DATA_LINK_API_KEY"),
        (403, _error("QEPx04"), CredentialError, "not valid for this table"),
        (403, b"<html>Forbidden</html>", CredentialError, "subscriptions"),
        # Nasdaq's answer to a key it does not recognise (asked 2026-12-22).
        (429, _error("QELx06"), CredentialError, "does not accept the API key"),
        (403, _error("QELx06"), CredentialError, "does not accept the API key"),
        (404, _error("QECx02"), SeriesNotFoundError, "SHARADAR/SF1"),
        (404, b"", SeriesNotFoundError, "SHARADAR/SF1"),
        (400, _error("QECx05"), SeriesNotFoundError, "SHARADAR/SF1"),
        (400, _error("QESx04"), DataError, "refused the request as invalid"),
        (422, b"", DataError, "refused the request as invalid"),
        (429, _error("QELx01"), RateLimitError, "a call limit was reached"),
        (429, b"", RateLimitError, "a call limit was reached"),
        (403, _error("QELx04"), RateLimitError, "a call limit was reached"),
        (500, _error("QEXx01"), TransportError, "500"),
        (503, _error("QEMx01"), TransportError, "503"),
        (418, b"{}", ResponseError, "418"),
        (418, b'{"quandl_error": {"code": 7}}', ResponseError, "418"),
        (418, _error("QEZ"), ResponseError, "418"),
        (200, b"<!DOCTYPE html><title>Maintenance</title>", TransportError, "HTML"),
    ],
)
def test_error_classification_reads_the_codes_letter_and_never_quotes_the_body(
    status: int, body: bytes, expected: type[DataError], match: str
) -> None:
    with pytest.raises(DataError, match=match) as caught:
        NasdaqDataLink().fetch(
            Query(series=(SERIES,)), transport=_Canned(body, status=status)
        )
    assert type(caught.value) is expected
    assert "The source's own words" not in str(caught.value)


def test_a_rate_limit_says_how_long_to_wait() -> None:
    with pytest.raises(RateLimitError) as limited:
        NasdaqDataLink().fetch(
            Query(series=(SERIES,)),
            transport=_Canned(
                _error("QELx01"), status=429, headers=(("retry-after", "30"),)
            ),
        )
    assert limited.value.retry_after == 30.0


def test_hosted_mode_refuses_before_any_request() -> None:
    canned = _Canned(_table())
    configure(mode="hosted")
    with pytest.raises(LicenceError) as refused:
        NasdaqDataLink().fetch(Query(series=(SERIES,)), transport=canned)
    assert refused.value.terms_url == TERMS_URL
    with pytest.raises(LicenceError):
        NasdaqDataLink().describe("SHARADAR/SF1", transport=canned)
    assert canned.sent == []


# --- the recorded cassettes ----------------------------------------------------


def test_the_recorded_tables_and_metadata_parse() -> None:
    results = {}
    for case in NasdaqDataLink.cases:
        if case.expect is None:
            results[case.name] = NasdaqDataLink().run_case(
                case,
                key=replay_key(NasdaqDataLink, case),
                transport=replay("nasdaq_data_link", case),
            )
            assert load_cassette("nasdaq_data_link", case).synthetic is True
    for name in ("fetch_table", "fetch_filters"):
        table = results[name]
        assert isinstance(table, Table)
        assert 0 < len(table.index) <= 4
        assert len(table.columns) > 1
        assert table.meta.notes[0].startswith("index_column: ")
        assert any(note.startswith("filters: ticker=AAPL") for note in table.meta.notes)
    # The second case names its filters, its columns and its date column as fields.
    asked, whole = results["fetch_filters"], results["fetch_table"]
    assert isinstance(asked, Table)
    assert isinstance(whole, Table)
    assert asked.meta.notes[0] == "index_column: datekey"
    assert tuple(column.name for column in asked.columns) == (
        "revenue",
        "netinc",
        "eps",
    )
    assert whole.meta.notes[0] == "index_column: calendardate"
    described = results["describe_ok"]
    assert isinstance(described, SeriesMeta)
    assert described.title.startswith("Synthetic table")
    assert any(note.startswith("columns: ") for note in described.notes)
    empty = results["empty_window"]
    assert isinstance(empty, Table)
    assert empty.index == ()


# --- synthesis, trimming and the key ---------------------------------------------


def _table_request() -> Request:
    return Request(
        host=HOST,
        path=TABLE_PATH,
        params=(("ticker", "AAPL"), ("dimension", "MRY"), PAGE),
        series=SERIES,
        expects="json",
    )


def _metadata_request() -> Request:
    return Request(
        host=HOST,
        path="/api/v3/datatables/SHARADAR/SF1/metadata.json",
        series="SHARADAR/SF1",
        expects="json",
    )


def test_synthesize_leaves_zero_observed_values_in_a_table_and_its_metadata() -> None:
    recorder = _load_recorder()
    provider = NasdaqDataLink()
    wordy = [
        *_columns(),
        {"name": "note", "type": "String", "description": "Words about a column."},
    ]
    rows = [
        [*row, "Some words about the row", "not-a-row-cell"][: len(wordy)]
        for row in _rows()
    ]
    samples: list[tuple[Request, object, str]] = [
        (_table_request(), _table(), SERIES),
        (_table_request(), _table([*rows, "not-a-row"], wordy), SERIES),  # type: ignore[list-item]
        (_metadata_request(), _metadata(), "SHARADAR/SF1"),
    ]
    for request, payload, seed in samples:
        original = json.dumps(payload, separators=(",", ":")).encode()
        synthetic = provider.synthesize(
            request, Response(200, original, FIXED_NOW), seed=seed
        )
        assert recorder.leftovers(request, original, synthetic.body) == [], request.path
        assert json.loads(synthetic.body) != payload

    # The synthetic table still parses, and says what the request named.
    made = json.loads(
        provider.synthesize(
            _table_request(),
            Response(200, json.dumps(_table()).encode(), FIXED_NOW),
            seed=SERIES,
        ).body
    )
    assert [row[:4] for row in made["datatable"]["data"]] == [
        row[:4] for row in _rows()
    ]
    assert {row[7] for row in made["datatable"]["data"]} != {"FY"}
    assert made["datatable"]["data"][0][6] is None
    assert made["datatable"]["columns"] == _columns()
    table = _fetch(SERIES, made)
    assert tuple(col.name for col in table.columns) == ("revenue", "eps", "shares")

    kept = json.loads(
        provider.synthesize(
            _metadata_request(),
            Response(200, json.dumps(_metadata()).encode(), FIXED_NOW),
            seed="SHARADAR/SF1",
        ).body
    )["datatable"]
    assert sorted(kept) == ["columns", "description", "filters", "name", "primary_key"]
    assert kept["name"] == "Synthetic table SHARADAR/SF1"
    assert kept["filters"] == ["ticker", "dimension", "calendardate"]

    other = provider.synthesize(
        _table_request(), Response(200, b'{"unexpected":"object"}', FIXED_NOW), seed="x"
    )
    assert json.loads(other.body) == {"unexpected": "object"}


def test_a_synthetic_answer_never_repeats_the_value_it_replaces() -> None:
    provider = NasdaqDataLink()
    first = json.loads(
        provider.synthesize(
            _table_request(),
            Response(200, json.dumps(_table()).encode(), FIXED_NOW),
            seed="s",
        ).body
    )
    # Feed the synthetic answer back: every number must move again.
    again = json.loads(
        provider.synthesize(
            _table_request(),
            Response(200, json.dumps(first).encode(), FIXED_NOW),
            seed="s",
        ).body
    )
    for before, after in zip(
        first["datatable"]["data"], again["datatable"]["data"], strict=True
    ):
        assert before[:4] == after[:4]
        assert all(
            before[at] != after[at] for at in (4, 5, 6) if before[at] is not None
        )


def test_trim_recording_keeps_the_newest_rows_and_leaves_metadata_alone() -> None:
    provider = NasdaqDataLink()
    query = NasdaqDataLinkQuery(series=(SERIES,), max_observations=2)
    rows = [*_rows(), ["AAPL", "MRY", None, None, 900.0, "40", 4, "FY"]]
    raw = json.dumps(_table(rows, cursor="more")).encode()
    trimmed = json.loads(
        provider.trim_recording(
            _table_request(), Response(200, raw, FIXED_NOW), query
        ).body
    )
    assert [row[2] for row in trimmed["datatable"]["data"]] == [
        "2024-12-31",
        "2025-12-31",
    ]
    assert trimmed["datatable"]["columns"] == _columns()
    assert trimmed["meta"] == {"next_cursor_id": None}

    metadata = Response(200, json.dumps(_metadata()).encode(), FIXED_NOW)
    assert provider.trim_recording(_metadata_request(), metadata, query) == metadata
    failed = Response(404, _error("QECx02"), FIXED_NOW)
    assert provider.trim_recording(_table_request(), failed, query) == failed
    empty = Response(200, b"", FIXED_NOW)
    assert provider.trim_recording(_table_request(), empty, query) == empty


def test_http_transport_sends_the_key_in_a_header_and_leaks_no_canary() -> None:
    planted = canary("nasdaq_data_link")
    pool = FakePool(
        FakeRaw(200, json.dumps(_table()).encode()),
        FakeRaw(400, _error("QEAx01")),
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
    with session_key("nasdaq_data_link", planted.held):
        frame = check.run(
            lambda: NasdaqDataLink().fetch(
                NasdaqDataLinkQuery(series=(SERIES,)), transport=transport
            )
        )
        assert frame is not None
        check.add("frame", frame.canonical_json())
        check.run(
            lambda: NasdaqDataLink().fetch(
                NasdaqDataLinkQuery(series=("SHARADAR/SEP:ticker=MSFT",)),
                transport=transport,
            )
        )
    for file in (ledger.path(), notices.path(), cache.path()):
        if file.exists():
            check.add(file.name, file.read_bytes())
    assert len(pool.calls) == 2
    assert not cache.path().exists()
    headers = {name.casefold(): value for name, value in pool.calls[0].headers.items()}
    sent_in_header = headers.get("x-api-token") == planted.value
    assert sent_in_header
    kept_out_of_the_url = planted.value not in pool.calls[0].url
    assert kept_out_of_the_url
    assert pool.calls[0].url.startswith(
        "https://data.nasdaq.com/api/v3/datatables/SHARADAR/SF1.json?ticker=AAPL"
    )
    check.assert_clean()
