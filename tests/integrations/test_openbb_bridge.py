# tests/integrations/test_openbb_bridge.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The openbb provider over a scripted OpenBB (ADR-0014 decision 18).

The real ``openbb-core`` runs scripted extensions (``openbb_support.py``), so
what is tested is what a user's OpenBB does: its runner, its credential, its
settings, its errors. The credential is planted through OpenBB's own settings
file and must reach no sink of pyeconomics'.
"""

from __future__ import annotations

import datetime as dt
import functools
import importlib.metadata
import socket
from dataclasses import replace
from typing import TYPE_CHECKING, Any

import pytest
from leakcheck import LeakCheck, Many
from openbb_support import (
    DOTENV_NAME,
    RECORDED,
    FixedClock,
    Session,
    UnknownKey,
    loaded,
    no_credential,
    recorder,
)
from server_support import LOOPBACK_ONLY

from pyeconomics import data
from pyeconomics.core.errors import MissingOptionalDependencyError
from pyeconomics.core.provenance import LicenceClass, LlmUse
from pyeconomics.data import (
    CredentialError,
    DataError,
    LicenceError,
    OfflineError,
    Query,
    RateLimitError,
    ResponseError,
    SeriesNotFoundError,
    Table,
    TransportError,
    cache,
    configure,
)
from pyeconomics.data.providers.openbb import OpenBB, series_terms
from pyeconomics.data.transport import openbb as bridge
from pyeconomics.data.usage import ledger, notices
from pyeconomics.surfaces import problems

if TYPE_CHECKING:
    from collections.abc import Sequence

pytestmark = [
    LOOPBACK_ONLY,
    pytest.mark.usefixtures("openbb"),
    pytest.mark.filterwarnings("ignore:.*terms_notice"),
]

FACTORS = "famafrench:famafrench.factors:frequency=annual"
SOFR = "federal_reserve:federal_reserve.ny.sofr"
PRICES = "fmp:equity.price.historical:symbol="
BLS = "bls:economy.survey.bls_series:symbol="
ODD = "toybox:economy.oddity:kind="
#: The words the scripted source puts in every failure: never to be repeated.
SAID = "said=by-the-source"


def fetch(series_id: str, **window: Any) -> Table:
    found = OpenBB().fetch(Query(series=(series_id,), **window))
    assert isinstance(found, Table)
    return found


def column(table: Table, name: str) -> tuple[float | None, ...]:
    names = [found.name for found in table.columns]
    return table.data[names.index(name)]


# --- what a series is --------------------------------------------------------------


def test_a_listed_source_s_series_carries_that_source_s_terms() -> None:
    table = fetch(FACTORS)
    terms = table.meta.terms
    assert terms == series_terms("famafrench")
    assert (terms.licence, terms.llm_use) == (
        LicenceClass.LIBRARY_ONLY,
        series_terms("famafrench").llm_use,
    )
    assert "Kenneth R. French" in terms.attribution
    assert terms.terms_url == OpenBB.info.terms.terms_url


def test_a_field_in_percent_points_becomes_a_decimal() -> None:
    table = fetch(FACTORS)
    assert table.index[0] == dt.date(2020, 12, 31)
    assert column(table, "mkt_rf")[:2] == (0.05, 0.06)
    assert column(table, "hml")[:2] == (None, 0.005)
    assert {found.unit.text for found in table.columns} == {
        "Percent, held as a decimal"
    }


def test_a_field_openbb_already_scaled_is_left_as_it_is() -> None:
    table = fetch(SOFR, start=dt.date(2026, 11, 3), end=dt.date(2026, 11, 4))
    assert table.index == (dt.date(2026, 11, 3), dt.date(2026, 11, 4))
    assert column(table, "rate") == (0.0403, 0.0404)
    volume = next(found for found in table.columns if found.name == "volume")
    assert (volume.unit.text, volume.unit.scale) == ("currency", 1e9)


def test_an_unlisted_source_s_series_is_byok_and_unclear() -> None:
    terms = fetch(SOFR).meta.terms
    assert (terms.licence, terms.llm_use) == (LicenceClass.BYOK, LlmUse.UNCLEAR)
    assert terms.attribution == "Source: federal_reserve, read through OpenBB."


def test_the_notes_say_which_command_answered_and_what_is_left_out() -> None:
    notes = fetch(f"{ODD}mixed").meta.notes
    assert "openbb_provider: toybox" in notes
    assert "openbb_command: economy.oddity" in notes
    assert "openbb_parameters: kind=mixed" in notes
    assert "columns_left_out: label, flag" in notes
    assert "rows_without_date: 1 rows have no date" in notes


def test_rows_dated_by_a_time_are_put_on_their_day_in_order() -> None:
    table = fetch(f"{ODD}mixed")
    assert table.index == (dt.date(2026, 11, 2), dt.date(2026, 11, 3))
    assert column(table, "level") == (1.0, 2.0)
    assert table.columns[0].unit.text == "currency, times 7"


def test_openbb_s_warnings_are_counted_and_never_shown() -> None:
    notes = fetch(f"{PRICES}WARNED").meta.notes
    assert "openbb_warnings: 1; run the command in OpenBB to read them" in notes


# --- a window with nothing in it, and a command that is not there ------------------


def test_an_empty_window_is_an_empty_frame() -> None:
    table = fetch(SOFR, start=dt.date(1900, 1, 1), end=dt.date(1900, 1, 10))
    assert table.index == ()
    assert [found.name for found in table.columns] == ["rate", "volume"]


@pytest.mark.parametrize(
    "series_id",
    [
        "federal_reserve:federal_reserve.ny.nosuchrate",
        # A command OpenBB has, which this provider does not serve.
        "federal_reserve:famafrench.factors",
    ],
)
def test_a_command_the_provider_does_not_serve_is_no_series(series_id: str) -> None:
    with pytest.raises(SeriesNotFoundError):
        fetch(series_id)


# --- the errors --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("series_id", "error", "words"),
    [
        ("nobody:federal_reserve.ny.sofr", DataError, "no provider nobody"),
        ("bls:economy.survey.bls_series", DataError, "needs symbol as well"),
        (f"{BLS}A:colour=red", DataError, "refuses colour"),
        (f"{BLS}A,B", DataError, "more than one row for a date"),
        ("famafrench:famafrench.factors:frequency=hourly", DataError, "frequency"),
        (f"{ODD}dateless", DataError, "no date or period_ending"),
        (f"{ODD}scalar", DataError, "does not answer rows"),
        (f"{ODD}blocked", CredentialError, "no working credential for toybox"),
        (f"{ODD}credential", CredentialError, "no working credential for toybox"),
        (f"{ODD}limit", RateLimitError, "rate limiting"),
        (f"{ODD}down", TransportError, "could not reach the source"),
        (f"{ODD}late", TransportError, "could not reach the source"),
        (f"{ODD}refused", TransportError, "could not reach the source"),
        (f"{ODD}broken", ResponseError, "command failed for toybox"),
        (f"{ODD}wrapped", ResponseError, "command failed for toybox"),
        (f"{PRICES}QUOTED", ResponseError, "command failed for fmp"),
    ],
)
def test_openbb_s_failures_map_to_the_taxonomy_and_quote_nothing(
    series_id: str, error: type[DataError], words: str
) -> None:
    with pytest.raises(error, match=words) as caught:
        fetch(series_id)
    assert SAID not in str(caught.value)
    assert caught.value.__cause__ is None
    assert caught.value.__context__ is None


def test_a_missing_credential_is_openbb_s_to_hold() -> None:
    with (
        no_credential(),
        pytest.raises(CredentialError, match="which pyeconomics never reads"),
    ):
        fetch(f"{PRICES}IBM")


# --- nothing of OpenBB's credential reaches pyeconomics ----------------------------


def test_loading_openbb_leaves_no_variable_behind(openbb: Session) -> None:
    # OpenBB copies its own dotenv file into the environment, where pyeconomics'
    # key chain would find FRED_API_KEY.
    assert openbb.variables_added == ()
    assert DOTENV_NAME == "FRED_API_KEY"
    # The planted file was read: OpenBB holds the value itself.
    credentials = loaded().user_settings.credentials
    held = getattr(credentials, DOTENV_NAME.lower()).get_secret_value()
    assert held in openbb.dotenv.needles()


def _sources_of(value: object) -> str:
    return repr(getattr(value, "sources", ""))


def test_openbb_s_credential_reaches_no_sink(
    openbb: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(*_: Any, **__: Any) -> Any:
        msg = "the test's socket guard refuses every connection"
        raise OSError(msg)

    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    check = LeakCheck(
        Many(
            (openbb.credential, openbb.dotenv, UnknownKey(SAID), UnknownKey("said%3D"))
        )
    )
    script = recorder()
    kinds = ("blocked", "broken", "credential", "limit", "down", "wrapped", "refused")
    asked = [f"{PRICES}{name}" for name in ("IBM", "QUOTED", "WARNED")]
    asked += [f"{ODD}{kind}" for kind in kinds]
    answered = 0
    for series_id in asked:
        recording = script.RecordingTransport(FixedClock(RECORDED))
        call = functools.partial(data.get, f"openbb:{series_id}")
        found = check.run(call)
        answered += found is not None
        check.add("sources", _sources_of(found))
        check.run(
            functools.partial(
                OpenBB().fetch, Query(series=(series_id,)), transport=recording
            )
        )
        # What a cassette would hold, before synthesize() replaces anything.
        for request, response in recording.exchanges:
            check.add("cassette:request", repr(request))
            check.add("cassette:response", response.body)
        try:
            call()
        except DataError as error:
            with check.logs():
                problem = problems.report(error)
            check.add("problem", problem.to_json())
    # The key was used: two of fmp's three commands answered with it.
    assert answered == 2
    for file in (ledger.path(), notices.path(), cache.path()):
        if file.exists():
            check.add(file.name, file.read_bytes())
    assert {"problem", "cassette:response", "result", "exception:ResponseError"} <= set(
        check.sinks
    )
    check.assert_clean()


def test_the_users_own_openbb_settings_are_left_as_they_were() -> None:
    kept = loaded().user_settings.preferences.model_dump()
    fetch(f"{PRICES}WARNED")
    assert loaded().user_settings.preferences.model_dump() == kept


def test_nothing_read_through_the_bridge_is_written_to_the_cache() -> None:
    # Cboe's and the BLS's own terms allow storage; read here, neither is kept.
    configure(cache_licensed=True)
    for series_id in (f"{BLS}A", FACTORS):
        data.get(f"openbb:{series_id}")
    assert not cache.path().exists()


# --- the gates ---------------------------------------------------------------------


@pytest.fixture
def nothing_runs(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Record, and refuse, any command that would reach OpenBB."""
    ran: list[str] = []

    def refuse(session: object, provider: str, *rest: Sequence[Any]) -> object:
        ran.append(provider)
        msg = "nothing may run"
        raise AssertionError(msg)

    monkeypatch.setattr(bridge, "_run", refuse)
    return ran


@pytest.mark.parametrize("series_id", [f"{BLS}A", FACTORS, SOFR])
def test_hosted_mode_refuses_every_series_whatever_its_class(
    series_id: str, nothing_runs: list[str]
) -> None:
    # The BLS's series is hosted-safe by its own terms, and still refused: the
    # bridge is not a source the hosted service may use.
    configure(mode="hosted")
    with pytest.raises(LicenceError, match="byok"):
        fetch(series_id)
    with pytest.raises(LicenceError, match="byok"):
        data.get(f"openbb:{series_id}")
    request = OpenBB().build_requests(Query(series=(series_id,)))[0]
    with pytest.raises(LicenceError, match="byok"):
        bridge.OpenBBTransport().send(OpenBB.info, request)
    assert nothing_runs == []
    assert not ledger.path().exists()


def test_offline_mode_runs_no_command(nothing_runs: list[str]) -> None:
    configure(offline=True)
    with pytest.raises(OfflineError):
        fetch(SOFR)
    assert nothing_runs == []


def test_yahoo_keeps_its_opt_in_through_openbb(nothing_runs: list[str]) -> None:
    series_id = "yfinance:equity.price.historical:symbol=IBM"
    with pytest.raises(LicenceError, match="enable_yfinance"):
        fetch(series_id)
    assert nothing_runs == []


def test_yahoo_opted_in_is_asked_of_openbb() -> None:
    configure(enable_yfinance=True)
    with pytest.raises(DataError, match="no provider yfinance"):
        fetch("yfinance:equity.price.historical:symbol=IBM")


def test_a_request_the_provider_would_not_build_is_refused(
    nothing_runs: list[str],
) -> None:
    built = OpenBB().build_requests(Query(series=(FACTORS,)))[0]
    other = {"provider": "fmp", "command": "famafrench.factors", "parameters": {}}
    for request in (replace(built, body=other), replace(built, path="/other")):
        with pytest.raises(TransportError):
            bridge.OpenBBTransport().send(OpenBB.info, request)
    assert nothing_runs == []


# --- what is installed --------------------------------------------------------------


def test_without_the_core_the_extra_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(name: str) -> str:
        raise importlib.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(importlib.metadata, "version", missing)
    with pytest.raises(MissingOptionalDependencyError, match=r"pyeconomics\[openbb\]"):
        fetch(SOFR)


def test_another_major_version_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(importlib.metadata, "version", lambda _: "3.0.0")
    with pytest.raises(MissingOptionalDependencyError, match=r"3\.0\.0.*2\.x"):
        fetch(SOFR)


def test_an_openbb_that_cannot_load_is_a_transport_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def broken() -> object:
        raise RuntimeError(SAID)

    monkeypatch.setattr(bridge, "_session", broken)
    with pytest.raises(TransportError, match="could not be loaded") as caught:
        fetch(SOFR)
    assert SAID not in str(caught.value)
