# src/pyeconomics/data/providers/treasury.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""Treasury par curves and the FiscalData API, using allowlisted datasets.

Query ids are ``par_nominal``, ``par_real``, ``debt``, ``statement`` and
``average_interest``. FiscalData columns retain their published units and
category identifiers; curve columns are decimal rates by tenor.

The par curves are Treasury's static XML archives (issue #446): since
2026-12-01 its monthly ``pages/xml`` feed answers 404, and the same Atom feed is
published as files of a decade to 2019, one for 2020 to 2023 and one a year
from 2024, the current year's holding every day to the latest
(``https://home.treasury.gov/api/rates/manifest.json``, read 2026-12-02). A
window asks for each file it touches. A year whose file Treasury has not yet
published (the first days of January) answers 404 until it exists.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import replace
from typing import TYPE_CHECKING, Final

from pyeconomics.core import UnitKind
from pyeconomics.core.provenance import LicenceClass, LlmUse
from pyeconomics.data.errors import DataError, RateLimitError, SeriesNotFoundError
from pyeconomics.data.providers import _shared as s
from pyeconomics.data.providers.base import (
    Capability,
    Case,
    DataProvider,
    ProviderInfo,
    Query,
    RateLimit,
)
from pyeconomics.data.terms import CachePolicy, Terms
from pyeconomics.data.transport import default_transport
from pyeconomics.data.transport.base import Request, Response, request_path
from pyeconomics.data.types import (
    ColumnMeta,
    DateConvention,
    ObservationFrequency,
    SeasonalAdjustment,
    Table,
    TableMeta,
    UnitRecord,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pyeconomics.data.credentials import Secret
    from pyeconomics.data.transport.base import Transport

__all__ = ["Treasury"]

_ID: Final = "treasury"

TERMS: Final = Terms(
    licence=LicenceClass.HOSTED_SAFE,
    terms_url="https://home.treasury.gov/footer/privacy-act",
    checked=dt.date(2026, 10, 16),
    attribution="Source: U.S. Department of the Treasury.",
    llm_use=LlmUse.ALLOWED,
    cache=CachePolicy.ALLOWED,
)
_ARCHIVES: Final = (
    "resource-center",
    "data-chart-center",
    "interest-rates",
    "daily-treasury-rate-archives",
)
#: Each curve's archive name and the years its multi-year files cover, as
#: Treasury's manifest lists them; every later year has a file of its own.
_CURVES: Final[dict[str, tuple[str, tuple[tuple[int, int], ...]]]] = {
    "par_nominal": (
        "par-yield-curve-rates",
        ((1990, 1999), (2000, 2009), (2010, 2019), (2020, 2023)),
    ),
    "par_real": (
        "par-real-yield-curve-rates",
        ((2003, 2009), (2010, 2019), (2020, 2023)),
    ),
}
_DATASETS: Final = {
    "debt": ("v2/accounting/od/debt_to_penny", ("tot_pub_debt_out_amt",)),
    "statement": (
        "v1/accounting/mts/mts_table_1",
        (
            "current_month_gross_rcpt_amt",
            "current_month_gross_outly_amt",
            "current_month_dfct_sur_amt",
        ),
    ),
    "average_interest": (
        "v2/accounting/od/avg_interest_rates",
        ("avg_interest_rate_amt",),
    ),
}
_RATE: Final = UnitRecord(text="Percent", kind=UnitKind.RATE)
_MONEY: Final = UnitRecord(text="Dollars", kind=UnitKind.MONEY, currency="USD")


def _unit(name: str) -> UnitRecord:
    """Return the unit of a FiscalData dataset's values."""
    if name == "average_interest":
        return _RATE
    if name == "statement":
        return replace(_MONEY, text="Millions of dollars", scale=1e6)
    return _MONEY


def _unpublished(request: Request, response: Response) -> bool:
    """Whether a curve file's 404 is a year Treasury has not published yet.

    Treasury adds a year's file once the year has begun, so its first days answer
    404 (issue #446). Only a single year's file, for the year the answer came in
    or a later one, counts: a past year's missing file is a missing file.
    """
    stem = request.path.rsplit("/", 1)[-1].removesuffix(".xml")
    year = stem.rsplit("-", 1)[-1]
    return (
        response.status == 404  # noqa: PLR2004 - HTTP not found
        and request.host == "home.treasury.gov"
        and year.isdigit()
        and not stem.removesuffix(year).rstrip("-")[-4:].isdigit()
        and int(year) >= response.retrieved_at.year
    )


def _archive_files(name: str, first: int, last: int) -> tuple[str, ...]:
    """Return the archive files that cover the years ``first`` to ``last``, in order.

    A window wholly before the curve's first year asks for its first file, whose
    answer then holds no observation in the window.
    """
    stem, spans = _CURVES[name]
    labels: list[str] = []
    for year in range(max(first, spans[0][0]), last + 1):
        span = next((s for s in spans if s[0] <= year <= s[1]), None)
        label = f"{span[0]}-{span[1]}" if span is not None else str(year)
        if label not in labels:
            labels.append(label)
    if not labels:
        labels.append(f"{spans[0][0]}-{spans[0][1]}")
    return tuple(f"{stem}-{label}.xml" for label in labels)


def _case(name: str) -> Case:
    return Case(
        name=name,
        operation=Capability.FETCH,
        argument=Query(
            series=(name,),
            start=dt.date(2025, 1, 1),
            end=dt.date(2025, 1, 31),
            max_observations=24,
        ),
    )


class Treasury(DataProvider):
    """Published Treasury par curves and three FiscalData datasets."""

    info = ProviderInfo(
        id="treasury",
        name="US Department of the Treasury",
        homepage="https://home.treasury.gov",
        terms=TERMS,
        hosts=("home.treasury.gov", "api.fiscaldata.treasury.gov"),
        capabilities=(Capability.FETCH, Capability.BULK),
        rate_limits=(RateLimit(requests=5, per="second"),),
        ttl_seconds=6 * 3600,
    )
    cases = (
        *(_case(name) for name in (*_CURVES, *_DATASETS)),
        Case(
            name="empty_window",
            operation=Capability.FETCH,
            argument=Query(
                series=("debt",),
                start=dt.date(1900, 1, 1),
                end=dt.date(1900, 1, 31),
                max_observations=24,
            ),
        ),
        Case(
            name="error_not_found",
            operation=Capability.FETCH,
            argument=Query(series=("unknown",), max_observations=24),
            expect=SeriesNotFoundError,
        ),
        Case(
            name="error_rate_limited",
            operation=Capability.FETCH,
            argument=Query(series=("debt",), max_observations=24),
            expect=RateLimitError,
            simulate=429,
        ),
    )

    def trim_recording(
        self, request: Request, response: Response, query: Query
    ) -> Response:
        """Keep a handful of genuine observations in the source's format."""
        from pyeconomics.data.transport.recording import trim_response  # noqa: PLC0415

        return trim_response(self.info.id, request, response, query)

    def build_requests(self, query: Query) -> Sequence[Request]:
        """Build fixed dataset requests; a caller cannot supply a path."""
        name = query.series[0]
        if len(query.series) != 1:
            msg = "treasury takes one dataset per query"
            raise DataError(msg, provider="treasury")
        if name in _CURVES:
            # Each archive file a window touches; dates are required because the
            # module reads no clock to choose the current year.
            if query.start is None or query.end is None:
                msg = "curve queries require start and end"
                raise DataError(msg, provider="treasury")
            return tuple(
                Request(
                    host="home.treasury.gov",
                    path=request_path(*_ARCHIVES, file),
                    series=name,
                    expects="xml",
                )
                for file in _archive_files(name, query.start.year, query.end.year)
            )
        if name not in _DATASETS:
            # Ask the fixed invalid endpoint to record the source's real 404.
            return (
                Request(
                    host="api.fiscaldata.treasury.gov",
                    path="/services/api/fiscal_service/v2/accounting/od/unknown",
                    series=name,
                    expects="json",
                ),
            )
        dataset, _ = _DATASETS[name]
        filters = []
        if query.start:
            filters.append(f"record_date:gte:{query.start.isoformat()}")
        if query.end:
            filters.append(f"record_date:lte:{query.end.isoformat()}")
        params = [
            ("format", "json"),
            ("sort", "-record_date"),
            ("page[size]", str(min(query.max_observations, 1000))),
            ("page[number]", "1"),
        ]
        if filters:
            params.append(("filter", ",".join(filters)))
        return (
            Request(
                host="api.fiscaldata.treasury.gov",
                path="/services/api/fiscal_service/" + dataset,
                params=tuple(params),
                series=name,
                expects="json",
            ),
        )

    def exchange(
        self,
        requests: Sequence[Request],
        *,
        key: str | Secret | None,
        transport: Transport | None,
    ) -> Sequence[Response]:
        """Send each request; a year Treasury has not published holds no rows yet.

        A curve window that reaches into a year whose file Treasury has not yet
        put up (the first days of January) answers the earlier years' rows, and
        one wholly inside it an empty frame (issue #131): that file's 404 stands
        as an empty answer. FiscalData's pages follow the default exchange.
        """
        if not requests or requests[0].host != "home.treasury.gov":
            return super().exchange(requests, key=key, transport=transport)
        active = transport if transport is not None else default_transport()
        responses: list[Response] = []
        for request in requests:
            response = active.send(self.info, request, key=key)
            if _unpublished(request, response):
                response = replace(response, status=200, body=b"", headers=())
            self._check_status(request, response)
            responses.append(response)
        return responses

    def next_page(self, request: Request, response: Response) -> Request | None:
        """Follow page numbers, ignoring upstream link URLs."""
        if request.host != "api.fiscaldata.treasury.gov":
            return None
        body = s.body_object(response, "treasury")
        params = dict(request.params)
        page = int(params["page[number]"])
        total = int(body.get("meta", {}).get("total-pages", 1))
        if page >= total:
            return None
        params["page[number]"] = str(page + 1)
        return replace(request, params=tuple(params.items()))

    def parse(self, responses: Sequence[Response], query: Query) -> Table:  # noqa: C901 - distinct XML curve and fiscal JSON formats
        """Parse safe XML or JSON, preserving categories as separate columns."""
        name = query.series[0]
        rows: dict[dt.date, dict[str, float | None]] = {}
        units: dict[str, UnitRecord] = {}
        if name in _CURVES:
            from defusedxml.ElementTree import fromstring  # noqa: PLC0415

            for response in responses:
                if not response.body.strip():
                    continue  # a year Treasury has not published yet (exchange)
                root = fromstring(response.body, forbid_dtd=True)
                for entry in root.iter():
                    if entry.tag.rsplit("}", 1)[-1] != "properties":
                        continue
                    cells = {c.tag.rsplit("}", 1)[-1]: c.text for c in entry}
                    tenors = [k for k in cells if k.startswith(("BC_", "TC_"))]
                    units.update(dict.fromkeys(tenors, _RATE))
                    day = dt.date.fromisoformat(str(cells["NEW_DATE"])[:10])
                    if (query.start and day < query.start) or (
                        query.end and day > query.end
                    ):
                        continue
                    row = rows.setdefault(day, {})
                    for key in tenors:
                        row[key] = s.rate_or_value(
                            s.number(cells[key] or "", "treasury", missing=("N/A",)),
                            percent=True,
                        )
        else:
            for response in responses:
                body = s.body_object(response, "treasury")
                for row in s.items(body.get("data"), "treasury", "data"):
                    day = dt.date.fromisoformat(s.text(row, "record_date", "treasury"))
                    category = str(
                        row.get("security_desc") or row.get("classification_id") or ""
                    )
                    for field in _DATASETS[name][1]:
                        key = (category + ":" if category else "") + field
                        amount = s.number(
                            row[field], "treasury", missing=("null", "N/A")
                        )
                        rows.setdefault(day, {})[key] = s.rate_or_value(
                            amount, percent=name == "average_interest"
                        )
                        units[key] = _unit(name)
            if not units:  # FiscalData sent no row for the window
                units = dict.fromkeys(_DATASETS[name][1], _unit(name))
        # A window that holds no row is an empty frame (issue #131): every name
        # that reaches here is a curve or a dataset Treasury publishes.
        index = tuple(sorted(rows))[-query.max_observations :]
        names = tuple(sorted(units))
        notes = (
            (
                (
                    "methodology_change: Treasury adopted a monotone convex spline "
                    "on December 6, 2021"
                ),
            )
            if name in _CURVES
            else ()
        )
        return Table(
            index,
            tuple(
                ColumnMeta(
                    name=n,
                    unit=units[n],
                    seasonal_adjustment=SeasonalAdjustment.NOT_SEASONALLY_ADJUSTED,
                )
                for n in names
            ),
            tuple(tuple(rows[d].get(n) for d in index) for n in names),
            TableMeta(
                provider="treasury",
                table_id=name,
                title=name,
                frequency=ObservationFrequency.IRREGULAR,
                source_dating=DateConvention.PERIOD_END,
                terms=self.info.terms,
                retrieved_at=responses[-1].retrieved_at,
                notes=notes,
            ),
        )
