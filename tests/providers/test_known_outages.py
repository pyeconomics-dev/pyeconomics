# tests/providers/test_known_outages.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""A known outage skips a live check only as its dated entry says."""

from __future__ import annotations

import datetime as dt

import pytest
from known_outages import LONGEST, OUTAGES, Outage, skipping_known_outages

from pyeconomics.data import (
    DataError,
    RateLimitError,
    SeriesNotFoundError,
    TransportError,
    registry,
)

ADDED = dt.date(2026, 12, 31)
EXPIRES = dt.date(2027, 1, 14)
ENTRY = Outage("bis", 503, 575, ADDED, EXPIRES)
DOWN = "bis failed with HTTP 503"
STRICT = (
    "gb.policy_rate.headline cannot be resolved strictly: bis BIS/WS_CBPOL/D.GB: "
    f"unavailable ({DOWN})"
)


def check(error: Exception | None, provider: str = "bis", day: dt.date = ADDED) -> None:
    """Run a live check that fails with an error, or passes, on a day."""
    with skipping_known_outages(provider, outages=(ENTRY,), today=day):
        if error is not None:
            raise error


@pytest.mark.parametrize("day", [ADDED, EXPIRES])
@pytest.mark.parametrize(
    "error", [TransportError(DOWN, provider="bis"), DataError(STRICT)]
)
def test_the_named_outage_skips_and_names_its_issue(
    error: DataError, day: dt.date
) -> None:
    with pytest.raises(
        pytest.skip.Exception, match=r"#575\); skipped until 2027-01-14"
    ):
        check(error, day=day)


@pytest.mark.parametrize(
    "day", [ADDED - dt.timedelta(days=1), EXPIRES + dt.timedelta(days=1)]
)
def test_outside_its_dates_the_outage_fails_the_check(day: dt.date) -> None:
    with pytest.raises(TransportError):
        check(TransportError(DOWN, provider="bis"), day=day)


@pytest.mark.parametrize(
    "error",
    [
        TransportError("bis failed with HTTP 500", provider="bis"),
        TransportError("bis could not be reached: timed out", provider="bis"),
        RateLimitError("bis is rate limiting requests (HTTP 429)", provider="bis"),
        SeriesNotFoundError("bis", "BIS/WS_CBPOL/D.GB"),
        AssertionError(DOWN),
    ],
    ids=["500", "timeout", "429", "404", "assertion"],
)
def test_any_other_failure_of_the_source_still_fails(error: Exception) -> None:
    with pytest.raises(type(error)):
        check(error)


def test_another_source_with_the_same_status_still_fails() -> None:
    with pytest.raises(TransportError):
        check(TransportError("ecb failed with HTTP 503", provider="ecb"), "ecb")


def test_a_check_that_passes_is_not_skipped() -> None:
    check(None)


def test_every_entry_is_short_and_names_a_source_a_5xx_and_an_issue() -> None:
    for outage in OUTAGES:
        assert outage.provider in registry.ids()
        assert 500 <= outage.status < 600
        assert outage.issue > 0
        assert dt.timedelta(0) < outage.expires - outage.added <= LONGEST
