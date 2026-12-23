# tests/providers/test_provider_databento.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Databento BYOK provider tests: the range-first fetch, its window and its errors.

Every answer here is made up in Databento's documented shapes; the cassettes
(the contract suite replays them) are the record of what the API sends.
"""

from __future__ import annotations

import base64
import csv
import datetime as dt
import importlib.util
import io
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qsl

import pytest
from fakes import FIXED_NOW, FakeClock, FakePool, FakeRaw
from leakcheck import LeakCheck, canary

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
    SeriesMeta,
    SeriesNotFoundError,
    Table,
    TransportError,
    cache,
    configure,
    session_key,
)
from pyeconomics.data.providers.databento import (
    BAR_NOTE,
    BARS_PATH,
    DATABENTO_PLANS,
    HOST,
    PRICE_NOTE,
    RANGE_PATH,
    RESOLVE_PATH,
    SCHEMA,
    Databento,
)
from pyeconomics.data.transport.base import Request, Response
from pyeconomics.data.transport.http import HttpTransport
from pyeconomics.data.transport.replay import ReplayTransport
from pyeconomics.data.types import DateConvention
from pyeconomics.data.usage import ledger, notices

if TYPE_CHECKING:
    from types import ModuleType

pytestmark = pytest.mark.filterwarnings(r"ignore:.*\[terms_notice\]")

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "record_cassettes.py"
AAPL = "XNAS.ITCH:AAPL"
HEADER = "ts_event,rtype,publisher_id,instrument_id,open,high,low,close,volume"
#: A word only the made-up error bodies hold: no error may repeat it.
BODY_WORD = "Unprocessable-detail"


def _load_recorder() -> ModuleType:
    name = "record_cassettes_databento"
    spec = importlib.util.spec_from_file_location(name, SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _stamp(day: str, clock: str = "00:00:00") -> str:
    """A timestamp as Databento prints one: nanoseconds, in UTC."""
    return f"{day}T{clock}.{'0' * 9}Z"


def _range(
    start: str = "2018-05-01",
    end: str = "2025-12-20",
    *,
    clock: str = "00:00:00",
    schemas: tuple[str, ...] = ("mbo", SCHEMA),
) -> dict[str, Any]:
    span = {"start": _stamp(start, clock), "end": _stamp(end, clock)}
    return {**span, "schema": {name: dict(span) for name in schemas}}


def _bar(day: str, *prices: float | None, volume: str = "450000") -> str:
    shown = prices or (101.25, 103.5, 100.5, 102.75)
    cells = ["" if price is None else f"{price:.9f}" for price in shown]
    return ",".join([_stamp(day), "35", "2", "38", *cells, volume])


def _csv(*rows: str) -> bytes:
    return ("\n".join([HEADER, *rows]) + "\n").encode()


def _resolved(
    symbol: str = "AAPL",
    *spans: tuple[str, str, str],
) -> dict[str, Any]:
    found = spans or (("2018-05-01", "2025-12-20", "38"),)
    return {
        "result": {symbol: [{"d0": d0, "d1": d1, "s": s} for d0, d1, s in found]},
        "symbols": [symbol],
        "stype_in": "raw_symbol",
        "stype_out": "instrument_id",
        "start_date": "2018-05-01",
        "end_date": "2025-12-20",
        "partial": [],
        "not_found": [],
        "message": "OK",
        "status": 0,
    }


def _unresolved(symbol: str = "AAPL") -> dict[str, Any]:
    return {
        **_resolved(symbol),
        "result": {},
        "not_found": [symbol],
        "message": "Not found",
        "status": 2,
    }


def _refusal(case: str, status: int) -> bytes:
    detail = {
        "case": case,
        "message": f"{BODY_WORD}: what the API said",
        "status_code": status,
        "docs": "https://databento.com/docs",
        "payload": None,
    }
    return json.dumps({"detail": detail}).encode()


def _bytes(body: object) -> bytes:
    return body if isinstance(body, bytes) else json.dumps(body).encode()


class _Scripted:
    """Answers each request by its path and records what was sent."""

    def __init__(
        self,
        *,
        ranged: object = None,
        bars: object = None,
        resolved: object = None,
        statuses: dict[str, int] | None = None,
        headers: tuple[tuple[str, str], ...] = (),
    ) -> None:
        self.bodies = {
            RANGE_PATH: _bytes(_range() if ranged is None else ranged),
            BARS_PATH: _bytes(_csv(_bar("2025-12-01")) if bars is None else bars),
            RESOLVE_PATH: _bytes(_resolved() if resolved is None else resolved),
        }
        self.statuses = statuses or {}
        self.headers = headers
        self.sent: list[Request] = []

    def send(self, info: object, request: Request, *, key: object = None) -> Response:
        del info, key
        self.sent.append(request)
        status = self.statuses.get(request.path, 200)
        return Response(status, self.bodies[request.path], FIXED_NOW, self.headers)

    @property
    def paths(self) -> list[str]:
        return [request.path for request in self.sent]


def _fetch(transport: _Scripted, series: str = AAPL, **window: Any) -> Table:
    frame = Databento().fetch(Query(series=(series,), **window), transport=transport)
    assert isinstance(frame, Table)
    return frame


# --- metadata, terms, plans and storage ---------------------------------------


def test_metadata_terms_plans_and_auth_match_the_2026_12_22_reading() -> None:
    info = Databento.info
    assert (info.id, info.hosts) == ("databento", (HOST,))
    assert info.terms.licence is LicenceClass.BYOK
    assert info.terms.llm_use is LlmUse.UNCLEAR
    assert info.terms.cache is CachePolicy.ALLOWED
    assert info.terms.terms_url == "https://databento.com/legal/user-agreement"
    assert info.terms.checked == dt.date(2026, 12, 22)
    assert "Databento" in info.terms.attribution
    notice = info.terms.notice or ""
    assert "§1.5(e)" in notice
    assert "§9.3" in notice
    assert (info.auth.name, info.auth.scheme) == ("Authorization", "Basic")
    # Databento's own client reads the variable pyeconomics reads first.
    assert info.key_variable == "DATABENTO_API_KEY"
    assert info.usage_opt_in is False
    assert info.plans == DATABENTO_PLANS
    assert [plan.name for plan in info.plans] == [
        "usage_based",
        "standard",
        "plus",
        "unlimited",
    ]
    assert all(
        (plan.storage, plan.processing, plan.models) == (True, True, True)
        and plan.per_day is None
        for plan in info.plans
    )


def test_bars_are_stored_only_under_the_licensed_cache_opt_in() -> None:
    transport = _Scripted()
    _fetch(transport, start=dt.date(2025, 12, 1), end=dt.date(2025, 12, 5))
    assert not cache.path().exists()

    configure(cache_licensed=True, plans={"databento": "standard"})
    with pytest.warns(UserWarning, match=r"\[licence_notice\]"):
        _fetch(transport, start=dt.date(2025, 12, 1), end=dt.date(2025, 12, 5))
    assert cache.path().exists()
    assert len(cache.entries("databento")) == 1


def test_hosted_mode_refuses_before_any_request() -> None:
    transport = _Scripted()
    configure(mode="hosted")
    with pytest.raises(LicenceError, match="byok"):
        Databento().fetch(Query(series=(AAPL,)), transport=transport)
    with pytest.raises(LicenceError, match="byok"):
        Databento().describe(AAPL, transport=transport)
    assert transport.sent == []


# --- series ids ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("series", "symbol", "stype"),
    [
        ("XNAS.ITCH:AAPL", "AAPL", "raw_symbol"),
        ("XNAS.ITCH:BRK.B", "BRK.B", "raw_symbol"),
        ("GLBX.MDP3:ESZ5:raw_symbol", "ESZ5", "raw_symbol"),
        ("GLBX.MDP3:ES.c.0:continuous", "ES.c.0", "continuous"),
    ],
)
def test_a_series_id_names_a_dataset_a_symbol_and_its_type(
    series: str, symbol: str, stype: str
) -> None:
    transport = _Scripted(resolved=_resolved(symbol))
    _fetch(transport, series, start=dt.date(2025, 12, 1), end=dt.date(2025, 12, 5))
    ranged, bars = transport.sent
    assert (ranged.method, ranged.path) == ("GET", RANGE_PATH)
    assert ranged.params == (("dataset", series.split(":", maxsplit=1)[0]),)
    assert (bars.method, bars.path, bars.form) == ("POST", BARS_PATH, True)
    assert bars.body == {
        "dataset": series.split(":", maxsplit=1)[0],
        "symbols": symbol,
        "schema": "ohlcv-1d",
        "stype_in": stype,
        "encoding": "csv",
        "pretty_px": "true",
        "pretty_ts": "true",
        "start": "2025-12-01",
        "end": "2025-12-06",  # exclusive: the day after the window's last
    }
    assert {request.series for request in transport.sent} == {series}
    assert (ranged.expects, bars.expects) == ("json", "csv")


@pytest.mark.parametrize(
    "series",
    [
        "AAPL",  # no dataset
        "XNAS.ITCH:AAPL:continuous:extra",
        "xnas.itch:AAPL",  # a dataset's code is upper case
        "XNASITCH:AAPL",
        "XNAS.ITCH:ALL_SYMBOLS",
        "XNAS.ITCH:AAPL,MSFT",
        "XNAS.ITCH:",
        "GLBX.MDP3:ES.FUT:parent",
        "GLBX.MDP3:12345:instrument_id",
    ],
)
def test_an_id_that_is_not_one_series_is_refused_before_any_request(
    series: str,
) -> None:
    transport = _Scripted()
    with pytest.raises(DataError) as caught:
        Databento().fetch(Query(series=(series,)), transport=transport)
    assert caught.value.provider == "databento"
    with pytest.raises(DataError):
        Databento().describe(series, transport=transport)
    assert transport.sent == []


def test_one_symbol_is_fetched_at_a_time() -> None:
    transport = _Scripted()
    with pytest.raises(DataError, match="one Databento symbol"):
        Databento().fetch(Query(series=(AAPL, "XNAS.ITCH:MSFT")), transport=transport)
    assert transport.sent == []


# --- the table ----------------------------------------------------------------


def test_daily_bars_are_a_table_by_utc_day_with_units_and_notes() -> None:
    transport = _Scripted(
        bars=_csv(
            _bar("2025-12-02", 102.5, 104.0, 101.75, 103.25, volume="512000"),
            _bar("2025-12-01"),
            _bar("2025-12-03", None, None, None, None, volume="0"),
        )
    )
    table = _fetch(transport, start=dt.date(2025, 12, 1), end=dt.date(2025, 12, 5))
    assert table.index == (
        dt.date(2025, 12, 1),
        dt.date(2025, 12, 2),
        dt.date(2025, 12, 3),
    )
    assert [column.name for column in table.columns] == [
        "open",
        "high",
        "low",
        "close",
        "volume",
    ]
    assert [column.unit.kind for column in table.columns] == [
        *[UnitKind.MONEY] * 4,
        UnitKind.COUNT,
    ]
    # A price Databento does not have is an empty cell, and None here.
    assert table.data == (
        (101.25, 102.5, None),
        (103.5, 104.0, None),
        (100.5, 101.75, None),
        (102.75, 103.25, None),
        (450000.0, 512000.0, 0.0),
    )
    meta = table.meta
    assert (meta.table_id, meta.dataset) == (AAPL, "XNAS.ITCH")
    assert meta.frequency is ObservationFrequency.DAILY
    assert meta.source_dating is DateConvention.PERIOD_START
    assert meta.terms == Databento.info.terms
    assert meta.retrieved_at == FIXED_NOW
    assert meta.notes == (
        BAR_NOTE,
        PRICE_NOTE,
        "symbol_type: raw_symbol",
        "available: daily bars from 2018-05-01 to 2025-12-19 under this key",
    )
    assert "UTC day" in BAR_NOTE
    assert "no adjustment" in PRICE_NOTE
    assert Table.from_json(table.canonical_json()) == table


def test_the_window_is_cut_to_the_whole_days_the_key_may_read() -> None:
    # No window: the whole range, which ends before its exclusive end.
    transport = _Scripted()
    _fetch(transport)
    assert transport.sent[1].body["start"] == "2018-05-01"
    assert transport.sent[1].body["end"] == "2025-12-20"

    # A window wider than the range on both sides is cut on both.
    transport = _Scripted()
    _fetch(transport, start=dt.date(1990, 1, 1), end=dt.date(2099, 1, 1))
    assert transport.sent[1].body["start"] == "2018-05-01"
    assert transport.sent[1].body["end"] == "2025-12-20"

    # A range that starts and ends inside a day gives whole days only: the
    # first day is the one after its start, the last the one before its end.
    transport = _Scripted(ranged=_range(clock="14:30:00"))
    table = _fetch(transport)
    assert transport.sent[1].body["start"] == "2018-05-02"
    assert transport.sent[1].body["end"] == "2025-12-20"
    assert table.meta.notes[-1] == (
        "available: daily bars from 2018-05-02 to 2025-12-19 under this key"
    )


def test_a_range_without_schemas_is_read_at_the_dataset_s_own() -> None:
    whole = {"start": _stamp("2020-01-01"), "end": _stamp("2025-12-20")}
    transport = _Scripted(ranged=whole)
    _fetch(transport)
    assert transport.sent[1].body["start"] == "2020-01-01"


def test_a_window_outside_the_range_asks_no_bars_and_is_an_empty_table() -> None:
    transport = _Scripted()
    table = _fetch(transport, start=dt.date(1900, 1, 1), end=dt.date(1900, 1, 10))
    # The symbology stands in the bars' place, over the whole range: it says
    # the dataset has the symbol, so the empty window is an empty table.
    assert transport.paths == [RANGE_PATH, RESOLVE_PATH]
    resolve = transport.sent[1]
    assert (resolve.method, resolve.form, resolve.expects) == ("POST", True, "json")
    assert resolve.body == {
        "dataset": "XNAS.ITCH",
        "symbols": "AAPL",
        "stype_in": "raw_symbol",
        "stype_out": "instrument_id",
        "start_date": "2018-05-01",
        "end_date": "2025-12-20",
    }
    assert len(table) == 0
    assert [column.name for column in table.columns][-1] == "volume"
    assert table.meta.notes[0] == BAR_NOTE

    # A window after the range is empty the same way.
    later = _Scripted()
    assert len(_fetch(later, start=dt.date(2026, 6, 1))) == 0
    assert later.paths == [RANGE_PATH, RESOLVE_PATH]

    # A symbol the dataset never had is not an empty table, whatever the window.
    unknown = _Scripted(resolved=_unresolved())
    with pytest.raises(SeriesNotFoundError):
        _fetch(unknown, start=dt.date(1900, 1, 1), end=dt.date(1900, 1, 10))
    assert unknown.paths == [RANGE_PATH, RESOLVE_PATH]


def test_a_range_with_no_whole_day_reads_no_bars() -> None:
    transport = _Scripted(ranged=_range("2025-12-20", "2025-12-20", clock="09:00:00"))
    table = _fetch(transport)
    assert transport.paths == [RANGE_PATH, RESOLVE_PATH]
    # The symbology still takes a start before its end.
    assert transport.sent[1].body["start_date"] == "2025-12-21"
    assert transport.sent[1].body["end_date"] == "2025-12-22"
    assert len(table) == 0
    assert not [note for note in table.meta.notes if note.startswith("available")]


@pytest.mark.parametrize("bars", [_csv(), b"", b"\n"])
def test_no_bar_in_the_window_asks_whether_the_symbol_exists(bars: bytes) -> None:
    known = _Scripted(bars=bars)
    table = _fetch(known, start=dt.date(2025, 12, 6), end=dt.date(2025, 12, 7))
    assert known.paths == [RANGE_PATH, BARS_PATH, RESOLVE_PATH]
    assert len(table) == 0

    unknown = _Scripted(bars=bars, resolved=_unresolved())
    with pytest.raises(SeriesNotFoundError) as caught:
        _fetch(unknown, start=dt.date(2025, 12, 6), end=dt.date(2025, 12, 7))
    assert caught.value.provider == "databento"
    assert AAPL in str(caught.value)


def test_a_symbol_mapped_to_nothing_is_not_found() -> None:
    # Spans without an instrument are no mapping.
    spans = _resolved("AAPL", ("2018-05-01", "2025-12-20", ""))
    transport = _Scripted(bars=_csv(), resolved=spans)
    with pytest.raises(SeriesNotFoundError):
        _fetch(transport)
    other = _Scripted(bars=_csv(), resolved=_resolved("MSFT"))
    with pytest.raises(SeriesNotFoundError):
        _fetch(other)


def test_more_than_one_bar_for_a_day_is_refused_with_what_to_ask() -> None:
    transport = _Scripted(bars=_csv(_bar("2025-12-01"), _bar("2025-12-01")))
    with pytest.raises(DataError, match="single venue's dataset") as caught:
        _fetch(transport)
    assert not isinstance(caught.value, ResponseError)


# --- what the bars endpoint refuses -------------------------------------------


def test_a_bars_404_is_an_empty_table_for_a_symbol_the_dataset_has() -> None:
    transport = _Scripted(
        bars=_refusal("data_not_found", 404), statuses={BARS_PATH: 404}
    )
    table = _fetch(transport, start=dt.date(2025, 12, 1), end=dt.date(2025, 12, 5))
    assert transport.paths == [RANGE_PATH, BARS_PATH, RESOLVE_PATH]
    assert len(table) == 0


@pytest.mark.parametrize("status", [400, 404, 422])
def test_a_bars_refusal_of_an_unknown_symbol_is_not_found(status: int) -> None:
    transport = _Scripted(
        bars=_refusal("symbology_invalid_request", status),
        resolved=_unresolved(),
        statuses={BARS_PATH: status},
    )
    with pytest.raises(SeriesNotFoundError) as caught:
        _fetch(transport)
    assert transport.paths == [RANGE_PATH, BARS_PATH, RESOLVE_PATH]
    assert BODY_WORD not in str(caught.value)


@pytest.mark.parametrize("status", [400, 422])
def test_a_bars_refusal_of_a_known_symbol_is_a_response_error(status: int) -> None:
    transport = _Scripted(
        bars=_refusal("data_schema_not_fully_available", status),
        statuses={BARS_PATH: status},
    )
    with pytest.raises(ResponseError, match=f"HTTP {status}") as caught:
        _fetch(transport)
    assert transport.paths == [RANGE_PATH, BARS_PATH, RESOLVE_PATH]
    assert BODY_WORD not in str(caught.value)


def test_a_licence_refusal_asks_no_symbology() -> None:
    transport = _Scripted(
        bars=_refusal("license_not_found_unauthorized", 422),
        statuses={BARS_PATH: 422},
    )
    with pytest.raises(CredentialError, match="does not cover") as caught:
        _fetch(transport)
    assert transport.paths == [RANGE_PATH, BARS_PATH]
    assert BODY_WORD not in str(caught.value)


@pytest.mark.parametrize(
    ("status", "error"),
    [(401, CredentialError), (403, CredentialError), (500, TransportError)],
)
def test_any_other_bars_failure_keeps_its_own_class(
    status: int, error: type[DataError]
) -> None:
    transport = _Scripted(bars=b"{}", statuses={BARS_PATH: status})
    with pytest.raises(error):
        _fetch(transport)
    assert transport.paths == [RANGE_PATH, BARS_PATH]


# --- malformed answers --------------------------------------------------------


@pytest.mark.parametrize(
    "bars",
    [
        b"ts_event,open,high,low,volume\n",  # no close
        (HEADER + "\n" + _stamp("2025-12-01") + ",35,2\n").encode(),  # short row
        (HEADER + "\n" + "17" + "0" * 17 + ",35,2,38,1,2,0.5,1.5,10\n").encode(),
        (HEADER + "\n" + "2025-13-45T00:00:00Z,35,2,38,1,2,0.5,1.5,10\n").encode(),
        (HEADER + "\n" + _stamp("2025-12-01") + ",35,2,38,n/a,2,1,1,10\n").encode(),
        b"ts_event,open\n\xe9\xe9",  # not UTF-8
        b'ts_event,open\n"unclosed\n',
    ],
)
def test_bars_that_are_not_what_databento_documents_fail_closed(bars: bytes) -> None:
    with pytest.raises(ResponseError) as caught:
        _fetch(_Scripted(bars=bars))
    assert caught.value.provider == "databento"
    assert "n/a" not in str(caught.value)


@pytest.mark.parametrize(
    "ranged",
    [
        [1, 2],
        {"start": 5, "end": _stamp("2025-12-20")},
        {"start": _stamp("2018-05-01"), "end": "tomorrow"},
        {"start": _stamp("2018-05-01"), "end": "2025-02-30"},
        {"schema": {SCHEMA: "all of it"}},
        {"start": _stamp("2018-05-01")},
    ],
)
def test_a_range_that_is_not_what_databento_documents_fails_closed(
    ranged: object,
) -> None:
    transport = _Scripted(ranged=ranged)
    with pytest.raises(ResponseError):
        _fetch(transport)
    assert transport.paths == [RANGE_PATH]


def test_a_dataset_without_daily_bars_has_no_such_series() -> None:
    transport = _Scripted(ranged=_range(schemas=("mbo", "trades")))
    with pytest.raises(SeriesNotFoundError):
        _fetch(transport)
    assert transport.paths == [RANGE_PATH]


def test_a_symbology_answer_that_is_not_an_object_fails_closed() -> None:
    with pytest.raises(ResponseError):
        _fetch(_Scripted(bars=_csv(), resolved=[]))
    with pytest.raises(ResponseError):
        _fetch(
            _Scripted(bars=_csv(), resolved=_resolved("AAPL", ("soon", "later", "38")))
        )


# --- describe -----------------------------------------------------------------


def test_describe_reads_the_range_and_the_symbology() -> None:
    spans = _resolved(
        "ES.c.0",
        ("2025-09-19", "2025-12-19", "4916"),
        ("2018-05-01", "2018-06-15", "2130"),
    )
    transport = _Scripted(resolved=spans)
    meta = Databento().describe("GLBX.MDP3:ES.c.0:continuous", transport=transport)
    assert isinstance(meta, SeriesMeta)
    assert transport.paths == [RANGE_PATH, RESOLVE_PATH]
    assert transport.sent[1].body["stype_in"] == "continuous"
    assert (meta.provider, meta.series_id) == (
        "databento",
        "GLBX.MDP3:ES.c.0:continuous",
    )
    assert meta.dataset == "GLBX.MDP3"
    assert meta.frequency is ObservationFrequency.DAILY
    assert meta.unit.kind is UnitKind.MONEY
    assert meta.retrieved_at == FIXED_NOW
    assert meta.notes == (
        BAR_NOTE,
        PRICE_NOTE,
        "symbol_type: continuous",
        "available: daily bars from 2018-05-01 to 2025-12-19 under this key",
        "symbol_mapped: 2018-05-01 to 2025-12-19",
    )


def test_describing_a_symbol_the_dataset_never_had_is_not_found() -> None:
    with pytest.raises(SeriesNotFoundError):
        Databento().describe(AAPL, transport=_Scripted(resolved=_unresolved()))
    refused = _Scripted(
        resolved=_refusal("symbology_invalid_symbol", 422),
        statuses={RESOLVE_PATH: 422},
    )
    with pytest.raises(SeriesNotFoundError):
        Databento().describe(AAPL, transport=refused)
    # The hook itself refuses an unmapped answer, whoever hands it one.
    answers = [
        Response(200, _bytes(_range()), FIXED_NOW),
        Response(200, _bytes(_unresolved()), FIXED_NOW),
    ]
    with pytest.raises(SeriesNotFoundError):
        Databento().parse_describe(answers, AAPL)


# --- errors -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status", "body", "error", "words"),
    [
        (401, _refusal("auth_authentication_failed", 401), CredentialError, "API key"),
        (
            400,
            _refusal("auth_invalid_username_in_basic_auth", 400),
            CredentialError,
            "DATABENTO_API_KEY",
        ),
        (402, _refusal("payment_required", 402), CredentialError, "payment"),
        (403, _refusal("auth_not_permitted", 403), CredentialError, "does not cover"),
        (400, _refusal("bad_request", 400), SeriesNotFoundError, AAPL),
        (404, b'{"detail":"Not Found"}', SeriesNotFoundError, AAPL),
        (422, b"not json at all", SeriesNotFoundError, AAPL),
        (500, b"", TransportError, "HTTP 500"),
        (418, b"[]", ResponseError, "HTTP 418"),
    ],
)
def test_a_range_refusal_is_classed_without_a_word_of_its_body(
    status: int, body: bytes, error: type[DataError], words: str
) -> None:
    transport = _Scripted(ranged=body, statuses={RANGE_PATH: status})
    with pytest.raises(error, match=words) as caught:
        _fetch(transport)
    assert type(caught.value) is error
    assert transport.paths == [RANGE_PATH]
    assert BODY_WORD not in str(caught.value)


def test_a_rate_limit_carries_the_wait_databento_names() -> None:
    transport = _Scripted(
        ranged=b"", statuses={RANGE_PATH: 429}, headers=(("retry-after", "7"),)
    )
    with pytest.raises(RateLimitError) as caught:
        _fetch(transport)
    assert caught.value.retry_after == 7.0


def test_classify_error_leaves_a_bars_refusal_and_any_success_alone() -> None:
    provider = Databento()
    bars = provider.build_requests(Query(series=(AAPL,)))[1]
    for status in (400, 404, 422, 500):
        refusal = Response(status, _refusal("data_not_found", status), FIXED_NOW)
        assert provider.classify_error(bars, refusal) is None
    # It is also asked about a success of the wrong kind of body.
    assert provider.classify_error(bars, Response(200, b"<html>", FIXED_NOW)) is None


def test_exchange_refuses_requests_it_did_not_build() -> None:
    provider = Databento()
    ranged, bars = provider.build_requests(Query(series=(AAPL,)))
    for requests in ([ranged], [bars, ranged], [ranged, bars, bars]):
        with pytest.raises(DataError, match="a dataset's range"):
            provider.exchange(requests, key=None, transport=_Scripted())


# --- the key ------------------------------------------------------------------


def test_the_key_travels_as_basic_credentials_and_reaches_no_sink() -> None:
    planted = canary("databento")
    pool = FakePool(
        FakeRaw(200, _bytes(_range())),
        FakeRaw(200, _csv(_bar("2025-12-01"))),
        FakeRaw(200, _bytes(_range())),
        FakeRaw(422, _refusal("symbology_invalid_request", 422)),
        FakeRaw(200, _bytes(_unresolved())),
        FakeRaw(401, _refusal("auth_authentication_failed", 401)),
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
    configure(track_usage=True)
    query = Query(series=(AAPL,), start=dt.date(2025, 12, 1))
    with session_key("databento", planted.held):
        frame = check.run(lambda: Databento().fetch(query, transport=transport))
        assert frame is not None
        check.add("frame", frame.canonical_json())
        for _ in range(2):  # an unknown symbol, then a key Databento refuses
            assert (
                check.run(lambda: Databento().fetch(query, transport=transport)) is None
            )
    for file in (ledger.path(), notices.path(), cache.path()):
        if file.exists():
            check.add(file.name, file.read_bytes())
    assert len(pool.calls) == 6
    for call in pool.calls:
        scheme, _, token = call.headers["Authorization"].partition(" ")
        sent = base64.b64decode(token, validate=True)
        assert scheme == "Basic"
        assert (sent == f"{planted.value}:".encode()) is True
        assert "?" not in call.url or call.method == "GET"
    bars = pool.calls[1]
    assert (bars.method, bars.url) == ("POST", f"https://{HOST}{BARS_PATH}")
    assert bars.headers["Content-Type"] == "application/x-www-form-urlencoded"
    assert dict(parse_qsl((bars.body or b"").decode()))["symbols"] == "AAPL"
    check.assert_clean()


# --- recording: trimming and synthesis ----------------------------------------


def _cells(body: bytes) -> list[list[str]]:
    return list(csv.reader(io.StringIO(body.decode())))


def test_a_recording_is_trimmed_to_the_last_bars_and_the_daily_range() -> None:
    provider = Databento()
    query = Query(series=(AAPL,), max_observations=2)
    ranged, bars = provider.build_requests(query)
    resolve = provider.build_describe(AAPL)[1]

    rows = _csv(*(_bar(f"2025-12-0{day}") for day in range(1, 6)))
    kept = _cells(
        provider.trim_recording(bars, Response(200, rows, FIXED_NOW), query).body
    )
    assert [row[0][:10] for row in kept] == ["ts_event", "2025-12-04", "2025-12-05"]

    answer = Response(200, _bytes(_range()), FIXED_NOW)
    trimmed = json.loads(provider.trim_recording(ranged, answer, query).body)
    assert trimmed == {
        "start": _stamp("2018-05-01"),
        "end": _stamp("2025-12-20"),
        "schema": {
            SCHEMA: {"start": _stamp("2018-05-01"), "end": _stamp("2025-12-20")}
        },
    }
    bare = Response(
        200, _bytes({"start": _stamp("2020-01-01"), "end": None}), FIXED_NOW
    )
    assert "schema" not in json.loads(provider.trim_recording(ranged, bare, query).body)

    spans = _resolved(
        "AAPL",
        ("2018-05-01", "2019-01-01", "1"),
        ("2019-01-01", "2020-01-01", "2"),
        ("2020-01-01", "2025-12-20", "3"),
    )
    answer = Response(200, _bytes(spans), FIXED_NOW)
    result = json.loads(provider.trim_recording(resolve, answer, query).body)["result"]
    assert [span["s"] for span in result["AAPL"]] == ["1", "3"]
    odd = Response(200, _bytes({"result": {"AAPL": "none"}}), FIXED_NOW)
    assert json.loads(provider.trim_recording(resolve, odd, query).body) == {
        "result": {"AAPL": "none"}
    }
    listless = Response(200, _bytes({"result": []}), FIXED_NOW)
    assert provider.trim_recording(resolve, listless, query).body == b'{"result":[]}'

    # A refusal and an empty answer are kept as they came.
    for kept_whole in (
        Response(404, _refusal("data_not_found", 404), FIXED_NOW),
        Response(200, b"", FIXED_NOW),
    ):
        assert provider.trim_recording(bars, kept_whole, query) is kept_whole


def test_synthesize_keeps_the_days_and_no_value_databento_sent() -> None:
    recorder = _load_recorder()
    provider = Databento()
    ranged, bars = provider.build_requests(Query(series=(AAPL,)))
    resolve = provider.build_describe(AAPL)[1]

    rows = _csv(
        _bar("2025-12-01"),
        _bar("2025-12-02", None, 103.5, 100.5, 102.75),
        _bar("2025-12-03"),
    )
    original = Response(200, rows, FIXED_NOW)
    made = provider.synthesize(bars, original, seed=AAPL)
    assert recorder.leftovers(bars, original.body, made.body) == []
    before, after = _cells(rows), _cells(made.body)
    assert after[0] == before[0]
    assert [row[0] for row in after] == [row[0] for row in before]
    assert after[2][4] == ""  # a missing price stays missing
    assert all(len(new) == len(old) for new, old in zip(after, before, strict=True))
    # It is the same every time, and still reads as bars.
    assert provider.synthesize(bars, original, seed=AAPL).body == made.body
    table = _fetch(_Scripted(bars=made.body))
    assert len(table) == 3
    low, high = table.data[2][0], table.data[1][0]
    assert low is not None
    assert high is not None
    assert low <= high

    answer = Response(200, _bytes(_resolved()), FIXED_NOW)
    made = provider.synthesize(resolve, answer, seed=AAPL)
    assert recorder.leftovers(resolve, answer.body, made.body) == []
    body = json.loads(made.body)
    assert body["result"]["AAPL"][0]["d0"] == "2018-05-01"
    assert body["result"]["AAPL"][0]["s"] != "38"
    assert "message" not in body
    assert "status" not in body
    assert body["symbols"] == ["AAPL"]
    missing = Response(200, _bytes(_unresolved()), FIXED_NOW)
    made = provider.synthesize(resolve, missing, seed=AAPL)
    assert recorder.leftovers(resolve, missing.body, made.body) == []
    assert json.loads(made.body)["not_found"] == ["AAPL"]
    odd = Response(200, _bytes({"result": {"AAPL": [1], "MSFT": "none"}}), FIXED_NOW)
    assert json.loads(provider.synthesize(resolve, odd, seed=AAPL).body) == {
        "result": {"AAPL": [], "MSFT": []}
    }
    assert provider.synthesize(
        resolve, Response(200, b"{}", FIXED_NOW), seed=AAPL
    ).body == (b'{"result":{}}')

    # A refusal and an empty answer are kept as they came.
    refused = Response(401, _refusal("auth_authentication_failed", 401), FIXED_NOW)
    assert provider.synthesize(ranged, refused, seed=AAPL) is refused
    empty = Response(200, b"", FIXED_NOW)
    assert provider.synthesize(bars, empty, seed=AAPL) is empty
    header_only = Response(200, _csv(), FIXED_NOW)
    assert _cells(provider.synthesize(bars, header_only, seed=AAPL).body) == [
        HEADER.split(",")
    ]


def test_a_synthetic_range_keeps_its_days_and_no_time_of_day() -> None:
    recorder = _load_recorder()
    provider = Databento()
    ranged = provider.build_requests(Query(series=(AAPL,)))[0]

    # A range keeps its days. The time of day of an end is the instant the
    # key could read up to when it asked, so it goes; the provider reads the
    # same days from either.
    late = "2025-12-20T21:32:06.841849000Z"
    sent = {
        "start": _stamp("2018-05-01"),
        "end": late,
        "schema": {
            SCHEMA: {"start": _stamp("2018-05-01"), "end": late},
            "trades": "none",
            "mbo": {"start": _stamp("2018-05-01"), "end": None},
        },
    }
    answer = Response(200, _bytes(sent), FIXED_NOW)
    made = provider.synthesize(ranged, answer, seed=AAPL)
    assert recorder.leftovers(ranged, answer.body, made.body) == []
    assert json.loads(made.body) == {
        "start": _stamp("2018-05-01"),
        "end": _stamp("2025-12-20"),
        "schema": {
            SCHEMA: {"start": _stamp("2018-05-01"), "end": _stamp("2025-12-20")},
            "trades": "none",
            "mbo": {"start": _stamp("2018-05-01"), "end": None},
        },
    }
    assert late.encode() not in made.body
    from pyeconomics.data.providers import databento as module  # noqa: PLC0415

    available = module._available  # noqa: SLF001 - the days the provider reads
    assert available(made, AAPL) == available(answer, AAPL)
    bare = Response(
        200, _bytes({"start": _stamp("2020-01-01"), "end": late}), FIXED_NOW
    )
    assert json.loads(provider.synthesize(ranged, bare, seed=AAPL).body) == {
        "start": _stamp("2020-01-01"),
        "end": _stamp("2025-12-20"),
    }


def test_a_synthetic_value_is_never_the_one_databento_sent() -> None:
    from pyeconomics.data.providers import databento as module  # noqa: PLC0415

    price = module._made("seed", 0, "", base=100.0, span=20.0)  # noqa: SLF001
    again = module._made("seed", 0, f"{price:.9f}", base=100.0, span=20.0)  # noqa: SLF001
    assert again == round(price + 0.01, 2)
    whole = module._whole("seed", 0, "n/a", base=1, span=97)  # noqa: SLF001
    assert module._whole("seed", 0, whole, base=1, span=97) == str(int(whole) + 1)  # noqa: SLF001
    # A whole number sent with a fraction of zero is the same number.
    assert module._whole("seed", 0, f"{whole}.0", base=1, span=97) != whole  # noqa: SLF001


@pytest.mark.parametrize(
    ("window", "resolved", "expect", "sent"),
    [
        ({"start": dt.date(2025, 12, 1)}, _resolved(), None, 2),
        (
            {"start": dt.date(1900, 1, 1), "end": dt.date(1900, 1, 9)},
            _resolved(),
            None,
            2,
        ),
        ({"start": dt.date(2025, 12, 1)}, _unresolved(), SeriesNotFoundError, 3),
    ],
)
def test_a_recorded_case_replays_as_it_ran(
    window: dict[str, Any],
    resolved: dict[str, Any],
    expect: type[DataError] | None,
    sent: int,
) -> None:
    recorder = _load_recorder()
    from pyeconomics.data.providers.base import Capability, Case  # noqa: PLC0415

    query = Query(series=(AAPL,), max_observations=3, **window)
    case = Case(
        name="made_up", operation=Capability.FETCH, argument=query, expect=expect
    )
    rows = () if expect else tuple(_bar(f"2025-12-0{day}") for day in range(1, 6))
    live = _Scripted(bars=_csv(*rows), resolved=resolved)
    cassette = recorder.record_case(Databento(), case, live, FIXED_NOW)
    assert cassette.synthetic is True
    assert len(live.sent) == sent
    assert len(cassette.requests) == sent
    document = cassette.document().decode()
    assert "102.75" not in document  # a price the made-up source sent
    assert '\\"38\\"' not in document  # and its instrument's id

    replayed = ReplayTransport([cassette])
    if expect is not None:
        with pytest.raises(expect):
            Databento().fetch(query, key="k" * 32, transport=replayed)
        return
    table = Databento().fetch(query, key="k" * 32, transport=replayed)
    assert isinstance(table, Table)
    assert len(table) == (3 if rows and window["start"].year > 2000 else 0)
