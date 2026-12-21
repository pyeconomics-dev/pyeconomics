# tests/data/test_paid_usage.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Plans, the usage ledger, quotas and the terms notice (ADR-0014 decisions 6 and 7).

The toys (tests/providers/paid_toys.py) are ``toy_byok``, whose free plan allows
10 calls a day, 100 a month and 3 symbols a month, and ``toy_premium``, whose one
plan allows 5 calls a day. Requests go to a scripted transport, so the ledger and
the notice state are the only files these tests make, in the test's own cache
directory.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import secrets
import stat
import subprocess  # nosec B404: runs this interpreter with fixed arguments
import sys
from dataclasses import replace
from typing import TYPE_CHECKING, Any

import pytest
from leakcheck import LeakCheck, Many, canary
from paid_toys import FREE, PRO, ToyByok, ToyPremium, body
from stubs import Scripted, answer

from pyeconomics.core.provenance import LicenceClass
from pyeconomics.data import (
    ConfigError,
    DataError,
    DataWarning,
    LicenceError,
    Plan,
    Query,
    QuotaExceededError,
    config,
    configure,
    quota,
    session_key,
    usage,
)
from pyeconomics.data.transport.ratelimit import RateLimiters
from pyeconomics.data.usage import ledger, notices

if TYPE_CHECKING:
    from collections.abc import Sequence

    from config_isolation import Home, Isolation

    from pyeconomics.data import DataProvider

#: The terms notice shows on each toy's first fetch; these tests are about the
#: quota, so it is let through here, and tested by name below.
QUIET = pytest.mark.filterwarnings(r"ignore:.*\[terms_notice\]")
NOON = dt.datetime(2026, 12, 15, 12, 0, tzinfo=dt.UTC)


def fetch(
    provider: DataProvider, *series: str, transport: Scripted | None = None
) -> Scripted:
    """Fetch one series (``TOYA`` by default) through a scripted transport."""
    sent = transport or Scripted(*(answer(200, body()) for _ in series or ("TOYA",)))
    for name in series or ("TOYA",):
        provider.fetch(Query(series=(name,), max_observations=24), transport=sent)
    return sent


def with_plans(
    provider: type[DataProvider],
    *plans: Plan,
    **info: Any,  # noqa: ANN401 - ProviderInfo's own fields
) -> DataProvider:
    """Return an instance of ``provider`` whose info lists other plans."""
    changed = replace(provider.info, plans=plans or provider.info.plans, **info)
    made = type(provider.__name__, (provider,), {"info": changed})()
    assert isinstance(made, provider)
    return made


def spend(provider: str, plan: str, calls: int, symbols: Sequence[str] = ()) -> None:
    """Count calls in the ledger as if they had been made."""
    ledger.record(provider, plan, calls=calls, symbols=symbols)


# --- plans -----------------------------------------------------------------------


def test_a_provider_is_held_to_its_free_tier_until_the_user_names_a_plan() -> None:
    assert quota.chosen(ToyByok.info) is FREE
    assert quota.rate_limits(ToyByok.info) == ()
    configure(plans={"toy_byok": "pro"})
    assert quota.chosen(ToyByok.info) is PRO
    (limit,) = quota.rate_limits(ToyByok.info)
    assert (limit.requests, limit.per) == (60, "minute")
    chosen = quota.chosen(ToyPremium.info)
    assert chosen is not None
    assert chosen.name == "terminal"


def test_the_plan_comes_from_the_environment_or_the_settings_file(
    home: Home, monkeypatch: pytest.MonkeyPatch
) -> None:
    home.write_config('[plans]\ntoy_byok = "pro"\n')
    assert quota.chosen(ToyByok.info) is PRO
    monkeypatch.setenv("PYECONOMICS_PLAN_TOY_BYOK", "FREE")
    config.reset()  # the files and the environment are read once a process
    assert quota.chosen(ToyByok.info) is FREE
    configure(plans={"toy_byok": "pro"})  # and configure() wins over both
    assert quota.chosen(ToyByok.info) is PRO


@pytest.mark.parametrize(
    ("plans", "match"),
    [
        ({"toy_byok": "gold"}, r"'gold' for toy_byok, which is not one of its plans"),
        ({"no_such_source": "pro"}, "no_such_source, which is no provider"),
        ({"fred": "pro"}, r"not one of its plans \(none\)"),
    ],
)
def test_the_plans_setting_refuses_an_unknown_provider_or_plan(
    plans: dict[str, str], match: str
) -> None:
    configure(plans=plans)
    with pytest.raises(ConfigError, match=match):
        quota.chosen(ToyByok.info)


@pytest.mark.parametrize("plans", [{"Toy": "pro"}, {"toy_byok": "Pro Plan"}])
def test_a_plans_entry_is_two_identifiers(plans: dict[str, str]) -> None:
    with pytest.raises(ConfigError):
        configure(plans=plans)


def test_the_limiter_holds_the_chosen_plan_s_per_minute_limit() -> None:
    limiters = RateLimiters(lambda: 0.0)
    free = limiters.for_provider(ToyByok.info, quota.rate_limits(ToyByok.info))
    configure(plans={"toy_byok": "pro"})
    pro = limiters.for_provider(ToyByok.info, quota.rate_limits(ToyByok.info))
    assert pro is not free
    spans = {(w.size, w.span) for w in pro._windows}  # noqa: SLF001 - the windows
    assert spans == {(5, 1.0), (60, 60.0)}
    assert {(w.size, w.span) for w in free._windows} == {(5, 1.0)}  # noqa: SLF001


@QUIET
def test_a_plan_that_forbids_processing_is_refused_before_any_request() -> None:
    provider = with_plans(ToyByok, Plan(name="display", processing=False))
    sent = Scripted()
    with pytest.raises(LicenceError, match="display plan's terms do not allow"):
        fetch(provider, transport=sent)
    assert sent.sent == []


@QUIET
def test_a_binding_under_a_plan_that_forbids_models_is_refused() -> None:
    provider = ToyByok()
    sent = Scripted(answer(200, body()))
    with quota.for_model(), pytest.raises(LicenceError, match="feeding its data"):
        fetch(provider, transport=sent)
    assert sent.sent == []
    # The free plan still answers data.get, outside a binding.
    fetch(provider, transport=sent)
    configure(plans={"toy_byok": "pro"})
    with quota.for_model():
        fetch(provider)


# --- quotas ------------------------------------------------------------------------


@QUIET
def test_a_byok_source_warns_near_and_past_its_limit_and_still_sends() -> None:
    provider = ToyByok()
    spend("toy_byok", "free", 6)
    fetch(provider)  # 7 of 10: short of 80%
    with pytest.warns(DataWarning, match=r"brings it to 8\b.*\[quota_near\]"):
        fetch(provider)
    spend("toy_byok", "free", 1)
    with pytest.warns(DataWarning, match=r"brings it to 10\b.*\[quota_near\]"):
        fetch(provider)  # 10 of 10 is still within the plan
    with pytest.warns(DataWarning, match=r"brings it to 11\b.*\[quota_exceeded\]"):
        sent = fetch(provider)
    assert len(sent.sent) == 1
    assert usage.used("toy_byok").day == 11


@QUIET
def test_a_premium_local_source_refuses_past_its_quota_unless_overridden() -> None:
    provider = ToyPremium()
    spend("toy_premium", "terminal", 5)
    sent = Scripted()
    with pytest.raises(QuotaExceededError, match=r"would bring it to 6\b") as caught:
        fetch(provider, transport=sent)
    assert (caught.value.provider, caught.value.plan) == ("toy_premium", "terminal")
    assert sent.sent == []
    assert usage.used("toy_premium").day == 5  # a refused call is not counted
    with (
        quota.override(),
        pytest.warns(DataWarning, match=r"\[quota_exceeded\]"),
    ):
        sent = fetch(provider)
    assert len(sent.sent) == 1
    assert usage.used("toy_premium").day == 6
    assert not quota.overridden()


@QUIET
def test_the_month_s_unique_symbols_are_counted_once_each() -> None:
    provider = ToyByok()
    fetch(provider, "TOYA", "TOYB")
    fetch(provider, "TOYA")  # seen this month: not a new symbol
    with pytest.warns(DataWarning, match=r"unique symbols.*\[quota_near\]"):
        fetch(provider, "TOYC")
    with pytest.warns(DataWarning, match=r"brings it to 4.*\[quota_exceeded\]"):
        fetch(provider, "TOYD")
    assert usage.used("toy_byok", ["TOYA", "TOYE"]).new_symbols == 1


@QUIET
def test_a_plan_change_holds_the_same_counts_to_the_new_limits() -> None:
    provider = ToyByok()
    spend("toy_byok", "free", 10)
    configure(plans={"toy_byok": "pro"})
    fetch(provider)  # 11 of pro's 1,000: no warning
    (line,) = usage.listing("toy_byok")
    assert (line.plan, line.day) == ("pro", 11)
    configure(plans={"toy_byok": "free"})
    with pytest.warns(DataWarning, match=r"brings it to 12.*\[quota_exceeded\]"):
        fetch(provider)


@QUIET
def test_a_vendor_that_forbids_logging_usage_is_counted_only_on_opt_in() -> None:
    provider = with_plans(ToyByok, usage_opt_in=True)
    fetch(provider)
    assert not quota.counted(provider.info)
    assert usage.listing() == ()
    assert not ledger.path().exists()
    configure(track_usage=True)
    fetch(provider)
    assert quota.counted(provider.info)
    assert usage.used("toy_byok").day == 1


def test_the_further_pages_of_an_answer_are_counted_after() -> None:
    quota.record_pages(ToyByok.info, 2)
    quota.record_pages(ToyByok.info, 0)
    assert usage.used("toy_byok").day == 2


# --- the ledger --------------------------------------------------------------------


def test_the_ledger_is_made_on_the_first_count_and_is_owner_only() -> None:
    assert usage.used("toy_byok") == usage.Used(0, 0, 0, 0)
    assert usage.listing() == ()
    assert not ledger.path().exists()
    spend("toy_byok", "free", 1)
    file = ledger.path()
    assert file.is_file()
    if os.name == "posix":
        assert stat.S_IMODE(file.stat().st_mode) == 0o600
        assert stat.S_IMODE(file.parent.stat().st_mode) & 0o077 == 0


def test_the_ledger_counts_hours_days_and_months_and_prunes_old_periods() -> None:
    with ledger.override(now=NOON):
        spend("toy_byok", "free", 3, symbols=["TOYA"])
    with ledger.override(now=NOON + dt.timedelta(hours=1)):
        spend("toy_byok", "free", 2, symbols=["TOYA", "TOYB"])
        (line,) = usage.listing()
        assert (line.hour, line.day, line.month, line.symbols) == (2, 5, 5, 2)
    with ledger.override(now=NOON + dt.timedelta(days=40)):
        spend("toy_byok", "free", 1)
        (line,) = usage.listing("toy_byok")
        assert (line.hour, line.day, line.month, line.symbols) == (1, 1, 1, 0)
        assert usage.listing("toy_premium") == ()
    import sqlite3  # noqa: PLC0415 - read back only here

    connection = sqlite3.connect(ledger.path())
    try:
        hours = connection.execute(
            "SELECT bucket FROM calls WHERE period = 'hour'"
        ).fetchall()
    finally:
        connection.close()
    assert hours == [("2027-01-24T12",)]  # older hours were pruned
    assert _digests() == []  # and last month's symbols


_COUNT_SCRIPT = (
    "import sys\n"
    "from pyeconomics.data.usage import ledger\n"
    "for _ in range(int(sys.argv[1])):\n"
    "    ledger.record('toy_byok', 'free', calls=1, symbols=[sys.argv[2]])\n"
)


def test_the_ledger_counts_across_processes(isolated: Isolation) -> None:
    spend("toy_byok", "free", 1, symbols=["TOYA"])
    workers = [
        subprocess.Popen(  # noqa: S603 # nosec B603: this interpreter, fixed arguments
            [sys.executable, "-I", "-c", _COUNT_SCRIPT, "15", symbol],
            cwd=isolated.root,
            env={**os.environ, "PYECONOMICS_CACHE_DIR": str(isolated.cache_dir)},
        )
        for symbol in ("TOYA", "TOYB")
    ]
    for worker in workers:
        assert worker.wait(timeout=120) == 0
    used = usage.used("toy_byok", ["TOYA", "TOYB", "TOYC"])
    assert (used.day, used.month, used.symbols, used.new_symbols) == (31, 31, 2, 1)


def test_a_quota_spent_in_another_process_refuses_here(isolated: Isolation) -> None:
    script = (
        "from pyeconomics.data.usage import ledger\n"
        "ledger.record('toy_premium', 'terminal', calls=5)\n"
    )
    isolated.root.mkdir(parents=True, exist_ok=True)
    worker = subprocess.Popen(  # noqa: S603 # nosec B603: this interpreter, fixed arguments
        [sys.executable, "-I", "-c", script],
        cwd=isolated.root,
        env={**os.environ, "PYECONOMICS_CACHE_DIR": str(isolated.cache_dir)},
    )
    assert worker.wait(timeout=120) == 0
    sent = Scripted()
    with pytest.raises(QuotaExceededError, match=r"would bring it to 6\b"):
        fetch(ToyPremium(), transport=sent)
    assert sent.sent == []


def _digests() -> list[str]:
    """Return the symbol digests the ledger holds."""
    import sqlite3  # noqa: PLC0415 - read back only here

    connection = sqlite3.connect(ledger.path())
    try:
        return [row[0] for row in connection.execute("SELECT digest FROM symbols")]
    finally:
        connection.close()


def test_the_ledger_keeps_salted_digests_of_symbols_never_the_symbols() -> None:
    symbol = f"SYM{secrets.token_hex(6).upper()}"
    spend("toy_byok", "free", 1, symbols=[symbol])
    data = ledger.path().read_bytes()
    assert data.startswith(b"SQLite format 3")
    assert symbol.encode() not in data
    assert symbol.encode("utf-16-le") not in data
    (first,) = _digests()
    assert symbol.lower() not in first
    ledger.path().unlink()  # a new ledger draws a new salt
    spend("toy_byok", "free", 1, symbols=[symbol])
    (second,) = _digests()
    assert len(first) == len(second) == 64
    assert first != second


def test_an_unusable_ledger_is_reported_once_and_counts_nothing() -> None:
    file = ledger.path()
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(b"not a database, " * 64)
    with pytest.warns(DataWarning, match=r"\[usage_ledger_unavailable\]"):
        assert usage.used("toy_byok") == usage.Used(0, 0, 0, 0)
    spend("toy_byok", "free", 1)  # reported once per process: no second warning
    assert usage.listing() == ()


def test_a_browser_keeps_no_ledger(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(ledger, "_BROWSER", True)
    spend("toy_byok", "free", 1)
    assert usage.used("toy_byok").day == 0
    assert not ledger.path().exists()


def test_the_ledger_takes_an_aware_time_only() -> None:
    with (
        pytest.raises(ValueError, match="aware"),
        ledger.override(now=dt.datetime(2026, 12, 1)),  # noqa: DTZ001 - the error
    ):
        pass  # pragma: no cover - refused on entry


# --- the terms notice --------------------------------------------------------------


def test_the_terms_notice_shows_once_per_terms_date(isolated: Isolation) -> None:
    provider = ToyByok()
    with pytest.warns(DataWarning, match=r"\[terms_notice\]") as caught:
        fetch(provider)
    text = str(caught[0].message)
    assert "https://www.toybyok.example.org/terms" in text
    assert "read 2026-12-01" in text
    assert "cache_licensed" in text
    assert "Source: Toy Paid Data" in text
    fetch(provider)  # warnings are errors: a second notice would fail here
    notices.reset()  # as a new process would start
    fetch(provider)
    assert notices.shown("toy_byok") == "2026-12-01"
    document = json.loads(notices.path().read_bytes())
    assert document == {"version": 1, "notices": {"toy_byok": "2026-12-01"}}
    if os.name == "posix":
        assert stat.S_IMODE(notices.path().stat().st_mode) == 0o600
    assert notices.path().parent == isolated.cache_dir


def test_the_terms_notice_returns_when_the_terms_date_changes() -> None:
    first = ToyByok()
    with pytest.warns(DataWarning, match=r"\[terms_notice\]"):
        fetch(first)
    later = with_plans(
        ToyByok, terms=replace(ToyByok.info.terms, checked=dt.date(2027, 3, 1))
    )
    notices.reset()
    with pytest.warns(DataWarning, match=r"read 2027-03-01.*\[terms_notice\]"):
        fetch(later)
    assert notices.shown("toy_byok") == "2027-03-01"


def test_each_paid_provider_has_its_own_notice_and_free_sources_none() -> None:
    with pytest.warns(DataWarning, match=r"toy_premium.*\[terms_notice\]"):
        fetch(ToyPremium())
    with pytest.warns(DataWarning, match=r"toy_byok.*\[terms_notice\]"):
        fetch(ToyByok())
    for licence in LicenceClass:
        if licence in {LicenceClass.BYOK, LicenceClass.PREMIUM_LOCAL}:
            continue
        free = replace(
            ToyByok.info,
            id="toy_free",
            terms=replace(ToyByok.info.terms, licence=licence),
        )
        notices.issue(free)  # warnings are errors: a notice would fail here
    assert notices.shown("toy_free") is None


@QUIET
def test_a_failed_first_call_leaves_the_notice_for_the_next() -> None:
    with pytest.raises(DataError):
        fetch(ToyByok(), transport=Scripted(answer(500, b"{}")))
    assert notices.shown("toy_byok") is None


def test_a_corrupt_notice_file_counts_as_no_notice_shown() -> None:
    file = notices.path()
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_bytes(b'{"version": 9, "notices": "nonsense"}')
    with pytest.warns(DataWarning, match=r"\[terms_notice\]"):
        fetch(ToyByok())
    assert json.loads(file.read_bytes())["notices"] == {"toy_byok": "2026-12-01"}


def test_the_notice_state_holds_no_key_or_value() -> None:
    parts = (canary("toy_byok"), canary("toy_byok"))
    check = LeakCheck(Many(parts))
    with (
        session_key("toy_byok", parts[0].held, part="key_id"),
        session_key("toy_byok", parts[1].held, part="secret"),
        check.warnings(),
    ):
        fetch(ToyByok())
    check.add("notices", notices.path().read_bytes())
    check.add("ledger", ledger.path().read_bytes())
    check.assert_clean()
