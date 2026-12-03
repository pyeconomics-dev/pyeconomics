# src/pyeconomics/data/providers/cbo.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""CBO economic projections and history, each report dated by its release.

Ids are ``quarterly:real_potential_gdp``, ``calendar:potential_lf``,
``fiscal:noncyclical_rate_of_unemployment``, ``quarterly:output_gap`` and
the other fields of CBO's economic_projections schema. The source's own
machine-readable repository is the automated-access route its data page
recommends. All five releases currently supplied there are retained.

Release dates: Budget and Economic Outlook 2024 (publication 59710),
June 2024 update (60039), January 2025 outlook (60870), September 2025
update (61236), February 2026 outlook (62105). A month label is never
silently interpreted as the first day of that month.

A quarterly series reads two files of each report (issue #142): its projection
file (``economic_projections``, from a few years before the report through the
projection years) for the quarters that file holds, and its historical file
(``historical_economic``, publication 55022, from 1949) for every quarter before
the projection file's first. A quarter both files hold agrees to the projection
file's precision, which is rounded (checked on 2026-12-02: within one unit of
its last decimal). The September 2025 update has no historical file. The
archive's vintages begin with its first report, 2024-02-07
(``ProviderInfo.vintages_from``): a read as of an earlier date has no vintage
to read (issue #195).

Examples
--------
>>> Cbo.info.vintages_from
datetime.date(2024, 2, 7)
>>> [day.isoformat() for day in HISTORICAL]
['2024-02-07', '2024-06-18', '2025-01-17', '2026-02-11']
"""

# ruff: noqa: PLR2004 - source calendar and fixed spreadsheet layout constants

from __future__ import annotations

import csv
import datetime as dt
import json
import re
from dataclasses import replace
from typing import TYPE_CHECKING, Final

from pyeconomics.core import UnitKind
from pyeconomics.core.provenance import LicenceClass, LlmUse
from pyeconomics.data.errors import ResponseError, SeriesNotFoundError
from pyeconomics.data.providers import _research as r
from pyeconomics.data.providers import _shared as s
from pyeconomics.data.providers.base import Capability, ProviderInfo, Query, RateLimit
from pyeconomics.data.terms import CachePolicy, Terms
from pyeconomics.data.transport.base import Request, Response
from pyeconomics.data.types import (
    DateConvention,
    ObservationFrequency,
    SeasonalAdjustment,
    Series,
    SeriesMeta,
    UnitRecord,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

PROVIDER: Final = "cbo"

__all__ = ["Cbo"]
HOST: Final = "raw.githubusercontent.com"
ROOT: Final = "/US-CBO/cbo-data/main/data/economic/economic_projections/"
#: The directory of CBO's Historical Data and Economic Projections files.
HISTORY_ROOT: Final = "/US-CBO/cbo-data/main/data/economic/historical_economic/"
RELEASES: Final = (
    dt.date(2024, 2, 7),
    dt.date(2024, 6, 18),
    dt.date(2025, 1, 17),
    dt.date(2025, 9, 12),
    dt.date(2026, 2, 11),
)
#: The reports with a quarterly historical file (the September 2025 update has
#: none), as the repository lists them on 2026-12-02.
HISTORICAL: Final = (
    dt.date(2024, 2, 7),
    dt.date(2024, 6, 18),
    dt.date(2025, 1, 17),
    dt.date(2026, 2, 11),
)
#: Rows a recording keeps on each side of a projection file's first quarter.
_BOUNDARY_ROWS: Final = 4
_FORMAT_NOTE: Final = (
    "source_format: CBO official machine-readable files: each report's "
    "historical file (publication 55022) for the quarters before its projection "
    "file's first, the projection file from then on; available archive begins "
    "2024-02"
)
_ANNUAL_NOTE: Final = (
    "source_format: CBO official machine-readable economic projections; "
    "available archive begins 2024-02"
)
NOTICE: Final = (
    "Government documents are in the public domain and are not "
    "protected by copyright law."
)
TERMS: Final = Terms(
    licence=LicenceClass.HOSTED_SAFE,
    terms_url="https://www.cbo.gov/about/privacy",
    checked=dt.date(2026, 10, 17),
    attribution="Source: Congressional Budget Office.",
    notice=NOTICE,
    llm_use=LlmUse.ALLOWED,
    cache=CachePolicy.ALLOWED,
)


def selection(series_id: str) -> tuple[str, str]:
    """Only CBO's three documented frequency files and snake_case fields."""
    match = re.fullmatch(
        r"(quarterly|calendar|fiscal):([a-z][a-z0-9_]{0,79})", series_id
    )
    if not match:
        raise SeriesNotFoundError(PROVIDER, series_id)
    return match[1], match[2]


def records(body: bytes) -> list[dict[str, str]]:
    """Bound the number of long-format records before constructing a frame."""
    reader = csv.DictReader(body.decode("utf-8-sig").splitlines())
    if reader.fieldnames is None or not {"date", "variable", "value"} <= set(
        reader.fieldnames
    ):
        msg = "CBO supplied no documented CSV fields"
        raise ResponseError(msg, provider="cbo")
    out: list[dict[str, str]] = []
    for row in reader:
        if len(out) >= 250_000:
            msg = "CBO CSV exceeds its record cap"
            raise ResponseError(msg, provider="cbo")
        out.append(row)
    return out


class Cbo(r.VintageResearch):
    """Potential output, labour inputs, output gap and ten-year projections."""

    info = ProviderInfo(
        id="cbo",
        name="Congressional Budget Office",
        homepage="https://www.cbo.gov",
        terms=TERMS,
        hosts=(HOST,),
        capabilities=(Capability.FETCH, Capability.VINTAGES),
        rate_limits=(RateLimit(requests=3, per="second"),),
        ttl_seconds=86400,
        vintages_from=RELEASES[0],
    )
    cases = (
        *r.cases(
            "quarterly:real_potential_gdp",
            missing="monthly:real_potential_gdp",
            vintages=True,
        ),
        *tuple(
            replace(c, name="labour_" + c.name)
            for c in r.cases("calendar:potential_lf")
            if c.expect is None and c.name != "empty_window"
        ),
        *tuple(
            replace(c, name="gap_" + c.name)
            for c in r.cases("quarterly:output_gap")
            if c.expect is None and c.name != "empty_window"
        ),
    )

    def build_requests(self, query: Query) -> Sequence[Request]:
        """Fetch metadata and every available report, preserving exact release days.

        A quarterly series also reads each report's historical file, after the
        projection files.
        """
        series_id = r.single(query, self.info.id)
        frequency, _ = selection(series_id)
        histories = HISTORICAL if frequency == "quarterly" else ()
        return (
            Request(
                host=HOST,
                path=ROOT + "schema.json",
                series=series_id,
                expects="json",
            ),
            *(
                Request(
                    host=HOST,
                    path=ROOT + frequency + "_" + day.strftime("%Y-%m") + ".csv",
                    series=series_id,
                    expects="csv",
                )
                for day in RELEASES
            ),
            *(
                Request(
                    host=HOST,
                    path=HISTORY_ROOT + "quarterly_" + day.strftime("%Y-%m") + ".csv",
                    series=series_id,
                    expects="csv",
                )
                for day in histories
            ),
        )

    def parse(self, responses: Sequence[Response], query: Query) -> Series:
        """Close intervals at the next report, including projections beyond release."""
        series_id = r.single(query, self.info.id)
        frequency, variable = selection(series_id)
        schema = s.body_object(responses[0], self.info.id)
        fields = schema.get("fields")
        field = fields.get(variable) if isinstance(fields, dict) else None
        if not isinstance(field, dict):
            raise SeriesNotFoundError(self.info.id, series_id)
        text = s.text(field, "unit", self.info.id)
        percent = "percent" in text.lower() or "%" in text
        if percent:
            unit = UnitRecord(text=text, kind=UnitKind.RATE)
        elif "bil" in text.lower() and ("dollar" in text.lower() or "$" in text):
            unit = UnitRecord(text=text, kind=UnitKind.MONEY, scale=1e9, currency="USD")
        elif "million" in text.lower():
            unit = UnitRecord(text=text, kind=UnitKind.COUNT, scale=1e6)
        else:
            unit = UnitRecord(
                text=text,
                kind=UnitKind.INDEX_LEVEL if "index" in text.lower() else None,
            )
        projected = responses[1 : 1 + len(RELEASES)]
        histories = HISTORICAL if frequency == "quarterly" else ()
        history = dict(zip(histories, responses[1 + len(RELEASES) :], strict=True))
        observations = []
        for published, response in zip(RELEASES, projected, strict=True):
            rows = self._rows(response, variable, percent=percent)
            observations += [(day, published, value) for day, value in rows]
            if published in history:
                # The historical file serves the quarters before the projection
                # file's first; a quarter both hold is the projection file's.
                first = min((day for day, _ in rows), default=None)
                observations += [
                    (day, published, value)
                    for day, value in self._rows(
                        history[published], variable, percent=percent
                    )
                    if first is None or day < first
                ]
        meta = SeriesMeta(
            provider=self.info.id,
            series_id=series_id,
            title=s.text(field, "description", self.info.id),
            unit=unit,
            frequency=ObservationFrequency.QUARTERLY
            if frequency == "quarterly"
            else ObservationFrequency.ANNUAL,
            year_ends_in=9 if frequency == "fiscal" else 12,
            seasonal_adjustment=SeasonalAdjustment.SEASONALLY_ADJUSTED_ANNUAL_RATE
            if "SAAR" in text
            else SeasonalAdjustment.NOT_APPLICABLE,
            source_dating=DateConvention.PERIOD_END,
            terms=TERMS,
            notes=(
                (
                    "release_dating: report publication day, not forecast period or "
                    "vintage month"
                ),
                _FORMAT_NOTE if frequency == "quarterly" else _ANNUAL_NOTE,
            ),
        )
        return r.frame(observations, meta, query)

    def _rows(
        self, response: Response, variable: str, *, percent: bool
    ) -> list[tuple[dt.date, float | None]]:
        """Read one file's dated values of a variable."""
        return [
            (
                r.period(row["date"], self.info.id),
                r.number(row["value"], self.info.id, percent=percent),
            )
            for row in records(response.body)
            if row["variable"] == variable
        ]

    def trim_recordings(
        self, exchanges: Sequence[tuple[Request, Response]], query: Query
    ) -> Sequence[tuple[Request, Response]]:
        """Keep each file's rows of the variable that show how the files join.

        A projection file keeps its first rows and its last ones (at most 24); a
        historical file keeps the rows on each side of its report's projection
        file's first quarter, so a recording holds history before it and
        quarters both files give.
        """
        firsts: dict[str, str] = {}
        trimmed: list[tuple[Request, Response]] = []
        for request, response in exchanges:
            if request.path.endswith("schema.json"):
                trimmed.append((request, self.trim_recording(request, response, query)))
                continue
            _, variable = selection(request.series or "")
            rows = [
                row for row in records(response.body) if row["variable"] == variable
            ]
            month = request.path[-11:-4]
            if request.path.startswith(ROOT):
                if rows:
                    firsts[month] = rows[0]["date"]
                head = rows[:_BOUNDARY_ROWS]
                tail = rows[-min(24, query.max_observations) :]
                selected = head + [row for row in tail if row not in head]
            else:
                dates = [row["date"] for row in rows]
                first = firsts.get(month)
                at = dates.index(first) if first in dates else len(rows)
                selected = rows[max(0, at - 2 * _BOUNDARY_ROWS) : at + _BOUNDARY_ROWS]
            trimmed.append((request, replace(response, body=_csv(selected))))
        return trimmed

    def trim_recording(
        self, request: Request, response: Response, query: Query
    ) -> Response:
        """Retain selected fields and at most 24 dated values per report."""
        _, variable = selection(request.series or "")
        if request.path.endswith("schema.json"):
            schema = s.body_object(response, self.info.id)
            fields = schema.get("fields", {})
            return replace(
                response,
                body=json.dumps({"fields": {variable: fields[variable]}}).encode(),
            )
        selected = [
            row for row in records(response.body) if row["variable"] == variable
        ][-min(24, query.max_observations) :]
        return replace(response, body=_csv(selected))


def _csv(rows: Sequence[dict[str, str]]) -> bytes:
    """Write selected long-format rows back as CBO's CSV.

    The fields are CBO's snake_case names, dates and numbers, so no quoting or
    newline is introduced.
    """
    lines = [
        "date,variable,value",
        *(f"{row['date']},{row['variable']},{row['value']}" for row in rows),
    ]
    return ("\n".join(lines) + "\n").encode()
