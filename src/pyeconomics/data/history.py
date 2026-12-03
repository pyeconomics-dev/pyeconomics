# src/pyeconomics/data/history.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""Join the parts of one series' history that were read apart.

A source that serves a series by window answers its history in parts: the
snapshot writer reads Treasury's curves a year a run and BLS twenty years a run
(:mod:`pyeconomics.data.snapshots.writer`), and the ``bls`` provider reads a long
window as consecutive requests. The parts are joined by what their numbers are
(:func:`shape`), never by their terms: a notice may carry the day of the read
(BLS's does, as its terms ask), and a terms page read again moves a date;
neither makes a series another series. Taking it for one restarted each hosted
BLS history at its last 45 days on every run (staging, 2026-11-19).

A table may gain a column: Treasury's curves carry a tenor only from the day it
began (the 1.5-month from 2025-02-18, the 4-month from 2022-10-19, the 2-month
from 2018-10-16, the 1-month from 2001-07-31; the real curve's 20-year from
2004-07-27 and 30-year from 2010-02-22). A part whose columns are some of the
newest part's joins it, its rows holding ``None`` where a column did not yet
exist, since a tenor that did not exist has no value (issue #447). A part with
a column the newest lacks, or a column of another unit, is another shape.

This module is pure: it reads no file, clock or network.

Examples
--------
>>> import datetime as dt
>>> from pyeconomics.data import (
...     CachePolicy, DateConvention, LicenceClass, LlmUse, ObservationFrequency,
...     SeasonalAdjustment, Series, SeriesMeta, Terms, UnitRecord,
... )
>>> terms = Terms(licence=LicenceClass.HOSTED_SAFE, terms_url="https://example.org",
...     checked=dt.date(2026, 10, 15), attribution="Source: Example.",
...     llm_use=LlmUse.ALLOWED, cache=CachePolicy.ALLOWED)
>>> meta = SeriesMeta(provider="demo", series_id="X", title="X",
...     unit=UnitRecord(text="Index"), frequency=ObservationFrequency.ANNUAL,
...     seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
...     source_dating=DateConvention.PERIOD_END, terms=terms)
>>> older = Series((dt.date(2023, 12, 31), dt.date(2024, 12, 31)), (1.0, 2.0), meta)
>>> newer = Series((dt.date(2024, 12, 31), dt.date(2025, 12, 31)), (2.5, 3.0), meta)
>>> splice([older, newer]).values
(1.0, 2.5, 3.0)
>>> from dataclasses import replace
>>> splice([replace(older, meta=replace(meta, title="Y")), newer]) is None
True
"""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

from pyeconomics.data.types import Series, Table

if TYPE_CHECKING:
    import datetime as dt
    from collections.abc import Sequence

    from pyeconomics.data.terms import Terms

__all__ = ["alike", "shape", "splice"]


def shape(frame: Series | Table, terms: Terms) -> tuple[object, ...]:
    """Return what two parts of one history share: kind, what its numbers are, columns.

    Not their terms, which the caller sets alike on every part, nor their notes
    or retrieval time. Each part's own terms were checked where it was fetched,
    and a splice carries the newest part's.
    """
    meta = replace(frame.meta, retrieved_at=None, notes=(), terms=terms)
    columns = frame.columns if isinstance(frame, Table) else ()
    return (type(frame), meta, columns, frame.realtime is None)


def alike(part: Series | Table, newest: Series | Table) -> bool:
    """Say whether a part joins the newest part's history.

    It does when the two are the same shape, or when both are tables alike but
    for columns the newest gained since: every column of the part is one of the
    newest's, with the same unit and name.
    """
    terms = newest.meta.terms
    mine, theirs = shape(part, terms), shape(newest, terms)
    if mine == theirs:
        return True
    if not (isinstance(part, Table) and isinstance(newest, Table)):
        return False
    return (
        mine[:2] == theirs[:2]
        and mine[3] == theirs[3]
        and set(part.columns) <= set(newest.columns)
    )


def splice(parts: Sequence[Series | Table]) -> Series | Table | None:
    """Join parts of one history by day, the later part winning; ``None`` if unlike.

    The parts are in order, oldest first. The result carries the newest part's
    metadata, so its retrieval time, its terms and, for a table, its columns: an
    older part's row holds ``None`` in a column it did not have. A part that
    holds real-time periods is never spliced.
    """
    newest = parts[-1]
    if any(part.realtime or not alike(part, newest) for part in parts):
        return None
    if isinstance(newest, Series):
        values: dict[dt.date, float | None] = {}
        for part in parts:
            if isinstance(part, Series):
                values.update(zip(part.index, part.values, strict=True))
        days = tuple(sorted(values))
        return replace(newest, index=days, values=tuple(values[d] for d in days))
    names = [column.name for column in newest.columns]
    rows: dict[dt.date, tuple[float | None, ...]] = {}
    for part in parts:
        if not isinstance(part, Table):  # pragma: no cover - alike() refuses it
            continue
        position = {column.name: i for i, column in enumerate(part.columns)}
        for row, day in enumerate(part.index):
            rows[day] = tuple(
                part.data[position[name]][row] if name in position else None
                for name in names
            )
    days = tuple(sorted(rows))
    data = tuple(tuple(rows[d][c] for d in days) for c in range(len(names)))
    return replace(newest, index=days, data=data)
