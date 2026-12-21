# tests/data/cache/test_cache_licensed.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Opt-in caching of paid sources' data (ADR-0014 decision 8).

A ``byok`` or ``premium-local`` source's data reaches the cache only with the
user's ``cache_licensed`` setting on and a plan whose terms allow storage; a plan
that forbids it deletes what is held, and terms that forbid storage win over
everything. The toys are in tests/providers/paid_toys.py: ``toy_byok``'s free
plan forbids storage and its pro plan allows it; ``toy_premium``'s one plan
forbids it.
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from paid_toys import FREE, PRO, ToyByok, ToyPremium, body
from stubs import Scripted, answer

from pyeconomics.data import (
    CachePolicy,
    DataWarning,
    OfflineError,
    Plan,
    Query,
    Series,
    cache,
    configure,
)

if TYPE_CHECKING:
    from pyeconomics.data import DataProvider

pytestmark = pytest.mark.filterwarnings(r"ignore:.*\[terms_notice\]")


def fetch_twice(provider: DataProvider, series: str = "TOYA") -> int:
    """Fetch one series twice and return how many requests went out."""
    sent = Scripted(answer(200, body()), answer(200, body()))
    for _ in range(2):
        provider.fetch(Query(series=(series,), max_observations=24), transport=sent)
    return len(sent.sent)


def variant(provider: type[DataProvider], **info: object) -> DataProvider:
    """Return an instance of ``provider`` whose info differs as given."""
    changed = replace(provider.info, **info)  # type: ignore[arg-type]
    made = type(provider.__name__, (provider,), {"info": changed})()
    assert isinstance(made, provider)
    return made


def test_a_paid_source_is_not_cached_without_the_setting() -> None:
    configure(plans={"toy_byok": "pro"})
    assert fetch_twice(ToyByok()) == 2
    assert not cache.path().exists()


@pytest.mark.parametrize("provider", [ToyByok, ToyPremium])
def test_a_plan_that_forbids_storage_keeps_nothing_even_with_the_setting(
    provider: type[DataProvider],
) -> None:
    configure(cache_licensed=True)
    assert fetch_twice(provider()) == 2
    assert not cache.path().exists()


def test_the_setting_and_a_plan_that_allows_storage_cache_with_one_notice() -> None:
    configure(cache_licensed=True, plans={"toy_byok": "pro"})
    with pytest.warns(DataWarning, match=r"toy_byok's data is now kept.*licence_not"):
        assert fetch_twice(ToyByok()) == 1
    (entry,) = cache.entries("toy_byok")
    assert entry.licence == "byok"
    fetch_twice(ToyByok(), "TOYB")  # once per process: no second notice
    assert len(cache.entries("toy_byok")) == 2


def test_a_premium_local_source_is_cached_under_a_plan_that_allows_it() -> None:
    stored = Plan(name="terminal", per_day=5, storage=True)
    provider = variant(ToyPremium, plans=(stored,))
    configure(cache_licensed=True)
    with pytest.warns(DataWarning, match=r"\[licence_notice\]"):
        assert fetch_twice(provider) == 1
    (entry,) = cache.entries("toy_premium")
    assert entry.licence == "premium-local"


def test_the_environment_variable_turns_the_setting_on(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PYECONOMICS_CACHE_LICENSED", "true")
    monkeypatch.setenv("PYECONOMICS_PLAN_TOY_BYOK", "pro")
    with pytest.warns(DataWarning, match=r"\[licence_notice\]"):
        assert fetch_twice(ToyByok()) == 1


def test_terms_that_forbid_storage_win_over_the_setting_and_the_plan() -> None:
    terms = replace(ToyByok.info.terms, cache=CachePolicy.FORBIDDEN)
    configure(cache_licensed=True, plans={"toy_byok": "pro"})
    assert fetch_twice(variant(ToyByok, terms=terms)) == 2
    assert not cache.path().exists()


def test_a_plan_that_forbids_storage_deletes_what_was_kept() -> None:
    configure(cache_licensed=True, plans={"toy_byok": "pro"})
    with pytest.warns(DataWarning, match=r"\[licence_notice\]"):
        fetch_twice(ToyByok())
    fetch_twice(ToyByok(), "TOYB")
    assert len(cache.entries("toy_byok")) == 2
    configure(cache_licensed=True, plans={"toy_byok": "free"})
    with pytest.warns(
        DataWarning, match=r"2 cached entries.*\[licensed_cache_purged\]"
    ):
        assert fetch_twice(ToyByok()) == 2
    assert cache.entries("toy_byok") == ()


def test_turning_the_setting_off_keeps_entries_out_of_use() -> None:
    configure(cache_licensed=True, plans={"toy_byok": "pro"})
    with pytest.warns(DataWarning, match=r"\[licence_notice\]"):
        fetch_twice(ToyByok())
    configure(cache_licensed=False, plans={"toy_byok": "pro"})
    assert fetch_twice(ToyByok()) == 2  # held, but not served
    assert len(cache.entries("toy_byok")) == 1


def test_offline_mode_serves_only_what_was_stored() -> None:
    configure(cache_licensed=True, plans={"toy_byok": "pro"})
    with pytest.warns(DataWarning, match=r"\[licence_notice\]"):
        fetch_twice(ToyByok())
    configure(cache_licensed=True, plans={"toy_byok": "pro"}, offline=True)
    served = ToyByok().fetch(Query(series=("TOYA",), max_observations=24))
    assert isinstance(served, Series)
    assert served.meta.series_id == "TOYA"
    with pytest.raises(OfflineError):
        ToyByok().fetch(Query(series=("TOYB",), max_observations=24))


@pytest.mark.parametrize(
    ("cache_licensed", "plan"), [(False, PRO.name), (True, FREE.name)]
)
def test_offline_mode_says_why_a_paid_source_is_not_held(
    *, cache_licensed: bool, plan: str
) -> None:
    configure(cache_licensed=cache_licensed, plans={"toy_byok": plan}, offline=True)
    with pytest.raises(OfflineError, match="only with the cache_licensed setting on"):
        ToyByok().fetch(Query(series=("TOYA",), max_observations=24))
