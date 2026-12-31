# tests/providers/known_outages.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Reviewed, dated outages of a source that the weekly live run may skip.

A source that is down for weeks fails every live run, and a run that always
fails hides the next fault. An entry in :data:`OUTAGES` skips that source's live
checks while they fail exactly as the entry says: the same provider, the same
5xx status. Every other failure of the source still fails the run, and a check
that passes is never skipped, so the source's return needs no change here.

Add an entry only in a pull request the maintainer has approved, with the issue
that tracks the outage. It lasts :data:`LONGEST` at most and stops applying the
day after ``expires``, when the live run raises its alarm again. Remove it once
the source answers.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

import pytest

from pyeconomics.data import DataError

if TYPE_CHECKING:
    from collections.abc import Generator

#: The longest an entry may last.
LONGEST: Final = dt.timedelta(days=14)


@dataclass(frozen=True)
class Outage:
    """A source's outage: what it answers, and until when a check may skip on it."""

    provider: str
    status: int
    issue: int
    added: dt.date
    expires: dt.date

    def covers(self, provider: str, error: DataError, today: dt.date) -> bool:
        """Whether a check's failure is this outage, on a day the entry holds."""
        # The provider's own error and a strict concept's carry this one sentence
        # (DataProvider._check_status).
        said = rf"\b{re.escape(self.provider)} failed with HTTP {self.status}\b"
        return (
            provider == self.provider
            and self.added <= today <= self.expires
            and re.search(said, str(error)) is not None
        )


OUTAGES: Final = (
    # Every request to stats.bis.org answers 503, its host's "Application is not
    # available" page, since 2026-12-23.
    Outage(
        provider="bis",
        status=503,
        issue=575,
        added=dt.date(2026, 12, 31),
        expires=dt.date(2027, 1, 14),
    ),
)


@contextlib.contextmanager
def skipping_known_outages(
    provider: str,
    *,
    outages: tuple[Outage, ...] = OUTAGES,
    today: dt.date | None = None,
) -> Generator[None]:
    """Skip a live check that fails as a current entry says, and no other."""
    try:
        yield
    except DataError as error:
        day = today or dt.datetime.now(dt.UTC).date()
        for outage in outages:
            if outage.covers(provider, error, day):
                pytest.skip(
                    f"{provider} is down (HTTP {outage.status}, issue "
                    f"#{outage.issue}); skipped until {outage.expires}"
                )
        raise
