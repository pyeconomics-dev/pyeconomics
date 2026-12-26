# tests/integrations/scripted_openbb_providers.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Scripted OpenBB providers: made-up answers behind OpenBB's own machinery.

The tests run the real ``openbb-core`` (Apache-2.0, in the ``test`` group) with
this module and ``scripted_openbb_routers.py`` as the one distribution installed
beside it (``openbb_support.py`` writes its entry points). Nothing of OpenBB's
bundled extensions is copied: the command paths, model names and units are the ones
those extensions use, so an id that works here is one a user would write, and every
number is made up.

- ``famafrench`` answers ``famafrench.factors`` in percent points, the way
  OpenBB's own extension declares them (``percent`` with no multiplier).
- ``federal_reserve`` answers ``federal_reserve.ny.sofr`` in decimals, a volume in
  billions, and OpenBB's no-rows error for a window with nothing in it.
- ``bls`` answers a row for each symbol asked for, so two symbols give two rows
  for a date.
- ``fmp`` needs a credential, which OpenBB reads from its own settings.
- ``toybox`` fails, or answers an odd shape, in each way a source can.

It imports OpenBB, so only ``openbb_support.prepared`` may cause its import, and
only OpenBB's provider half: OpenBB loads its providers while its own application
half is still being imported.
"""

import datetime as dt
import warnings
from typing import Any, Literal

import aiohttp
from openbb_core.provider.abstract.data import Data
from openbb_core.provider.abstract.fetcher import Fetcher
from openbb_core.provider.abstract.provider import Provider
from openbb_core.provider.abstract.query_params import QueryParams
from openbb_core.provider.standard_models.bls_series import (
    SeriesData,
    SeriesQueryParams,
)
from openbb_core.provider.standard_models.equity_historical import (
    EquityHistoricalData,
    EquityHistoricalQueryParams,
)
from openbb_core.provider.standard_models.sofr import SOFRData, SOFRQueryParams
from openbb_core.provider.utils.errors import EmptyDataError, UnauthorizedError
from pydantic import Field

#: The days the scripted sources know: the working days of one November week.
WEEK = tuple(dt.date(2026, 11, day) for day in range(2, 7))
#: How a percent in points is declared, as OpenBB's extension for the library does.
POINTS: dict[str, Any] = {"x-unit_measurement": "percent"}
#: What a failing source says, which must never be repeated: a stand-in for a
#: request quoted with its key.
SAID = "https://example.org/data?said=by-the-source"


def _kept(days: list[dt.date], query: Any) -> list[dt.date]:
    """Return the days inside a query's window, or raise OpenBB's no-rows error."""
    first, last = query.start_date, query.end_date
    found = [
        day
        for day in days
        if (first is None or day >= first) and (last is None or day <= last)
    ]
    if not found:
        raise EmptyDataError
    return found


# --- famafrench ------------------------------------------------------------------


class FactorsQueryParams(QueryParams):
    """What the factor command takes."""

    region: Literal["america", "europe"] = Field(default="america", description="Area.")
    frequency: Literal["monthly", "annual"] = Field(
        default="monthly", description="Frequency."
    )
    start_date: dt.date | None = Field(default=None, description="First day.")
    end_date: dt.date | None = Field(default=None, description="Last day.")


class FactorsData(Data):
    """Factor returns, in percent points."""

    date: dt.date = Field(description="Date.")
    mkt_rf: float | None = Field(
        default=None, description="Market.", json_schema_extra=POINTS
    )
    smb: float | None = Field(
        default=None, description="Size.", json_schema_extra=POINTS
    )
    hml: float | None = Field(
        default=None, description="Value.", json_schema_extra=POINTS
    )
    rf: float | None = Field(
        default=None, description="Riskless.", json_schema_extra=POINTS
    )


class FactorsFetcher(Fetcher[FactorsQueryParams, list[FactorsData]]):
    """Six made-up years of factor returns."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> FactorsQueryParams:
        return FactorsQueryParams(**params)

    @staticmethod
    def extract_data(
        query: FactorsQueryParams, credentials: dict[str, str] | None, **kwargs: Any
    ) -> list[dt.date]:
        del credentials, kwargs
        return _kept([dt.date(year, 12, 31) for year in range(2020, 2026)], query)

    @staticmethod
    def transform_data(
        query: FactorsQueryParams, data: list[dt.date], **kwargs: Any
    ) -> list[FactorsData]:
        del query, kwargs
        return [
            FactorsData(
                date=day,
                mkt_rf=5.0 + at,
                smb=1.25 - at,
                hml=None if at == 0 else 0.5 * at,
                rf=2.5,
            )
            for at, day in enumerate(data)
        ]


# --- federal_reserve -------------------------------------------------------------


class SofrFetcher(Fetcher[SOFRQueryParams, list[SOFRData]]):
    """One made-up week of a rate that is already a decimal."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> SOFRQueryParams:
        return SOFRQueryParams(**params)

    @staticmethod
    async def aextract_data(
        query: SOFRQueryParams, credentials: dict[str, str] | None, **kwargs: Any
    ) -> list[dt.date]:
        del credentials, kwargs
        return _kept(list(WEEK), query)

    @staticmethod
    def transform_data(
        query: SOFRQueryParams, data: list[dt.date], **kwargs: Any
    ) -> list[SOFRData]:
        del query, kwargs
        return [
            SOFRData(date=day, rate=0.04 + day.day / 10_000, volume=2_000.0 + day.day)
            for day in data
        ]


# --- bls and fmp -----------------------------------------------------------------


class SeriesFetcher(Fetcher[SeriesQueryParams, list[SeriesData]]):
    """A row a day for each symbol asked for."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> SeriesQueryParams:
        return SeriesQueryParams(**params)

    @staticmethod
    def extract_data(
        query: SeriesQueryParams, credentials: dict[str, str] | None, **kwargs: Any
    ) -> list[dt.date]:
        del credentials, kwargs
        return _kept(list(WEEK), query)

    @staticmethod
    def transform_data(
        query: SeriesQueryParams, data: list[dt.date], **kwargs: Any
    ) -> list[SeriesData]:
        del kwargs
        return [
            SeriesData(date=day, symbol=symbol, title="Made up", value=300.0 + day.day)
            for symbol in query.symbol.split(",")
            for day in data
        ]


class PriceFetcher(Fetcher[EquityHistoricalQueryParams, list[EquityHistoricalData]]):
    """Prices behind a credential; the credential is never put in the answer."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> EquityHistoricalQueryParams:
        return EquityHistoricalQueryParams(**params)

    @staticmethod
    def extract_data(
        query: EquityHistoricalQueryParams,
        credentials: dict[str, str] | None,
        **kwargs: Any,
    ) -> list[dt.date]:
        del kwargs
        key = (credentials or {}).get("fmp_api_key", "")
        if query.symbol == "QUOTED":  # a source whose error quotes the request's key
            msg = f"{SAID}&key={key}"
            raise RuntimeError(msg)
        if query.symbol == "WARNED":
            # A source whose warning quotes the key: the canary that no sink may hold.
            # nosemgrep: credential-logging - the leak the bridge must stop
            warnings.warn(f"the key {key} is near its limit", UserWarning, stacklevel=1)
        return _kept(list(WEEK), query)

    @staticmethod
    def transform_data(
        query: EquityHistoricalQueryParams, data: list[dt.date], **kwargs: Any
    ) -> list[EquityHistoricalData]:
        del query, kwargs
        return [
            EquityHistoricalData(date=day, open=1.0, high=2.0, low=0.5, close=1.5)
            for day in data
        ]


# --- toybox: every way to fail, and the odd shapes -------------------------------

Kind = Literal[
    "blocked",
    "broken",
    "credential",
    "dateless",
    "down",
    "late",
    "limit",
    "mixed",
    "refused",
    "scalar",
    "wrapped",
]


class OddQueryParams(QueryParams):
    """Which odd thing to do; ``needed`` has no default."""

    kind: Kind = Field(description="What to do.")


class OddData(Data):
    """A row whose date may be missing and whose text is no number."""

    date: dt.datetime | None = Field(default=None, description="When.")
    label: str | None = Field(default=None, description="Text.")
    level: float | None = Field(
        default=None,
        description="A number.",
        json_schema_extra={"x-unit_measurement": "currency", "x-frontend_multiply": 7},
    )
    flag: bool | None = Field(default=None, description="A flag.")


class OddFetcher(Fetcher[OddQueryParams, list[OddData]]):
    """Fails, or answers an odd shape, as ``kind`` says."""

    @staticmethod
    def transform_query(params: dict[str, Any]) -> OddQueryParams:
        return OddQueryParams(**params)

    @staticmethod
    def extract_data(
        query: OddQueryParams, credentials: dict[str, str] | None, **kwargs: Any
    ) -> list[dict[str, Any]]:
        del credentials, kwargs
        kind = query.kind
        if kind == "credential":
            raise UnauthorizedError(SAID, provider_name="toybox")
        if kind in {"blocked", "limit", "down"}:
            status = {"blocked": 403, "limit": 429, "down": 503}[kind]
            raise aiohttp.ClientResponseError(
                request_info=None,  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
                history=(),
                status=status,
                message=SAID,
            )
        if kind == "late":
            raise TimeoutError(SAID)
        if kind == "refused":
            raise aiohttp.ClientConnectionError(SAID)
        if kind == "broken":
            raise RuntimeError(SAID)
        if kind == "wrapped":  # the source sent a row its own model refuses
            return [{"level": SAID}]
        if kind == "dateless":
            return [{"label": "a", "level": 1.0}]
        return [
            {
                "date": dt.datetime(2026, 11, 3, 16, tzinfo=dt.UTC),
                "level": 2.0,
                "label": "a",
            },
            {
                "date": dt.datetime(2026, 11, 2, 16, tzinfo=dt.UTC),
                "level": 1.0,
                "flag": True,
            },
            {"date": None, "level": 3.0},
        ]

    @staticmethod
    def transform_data(
        query: OddQueryParams, data: list[dict[str, Any]], **kwargs: Any
    ) -> list[OddData]:
        del kwargs
        if query.kind == "scalar":  # an answer that is no row at all
            return [3.0]  # type: ignore[list-item]  # ty: ignore[invalid-explicit-return]
        return [OddData.model_validate(row) for row in data]


# --- the entry points --------------------------------------------------------------

famafrench = Provider(
    name="famafrench",
    description="Made up.",
    fetcher_dict={"FamaFrenchFactors": FactorsFetcher},
)
federal_reserve = Provider(
    name="federal_reserve", description="Made up.", fetcher_dict={"SOFR": SofrFetcher}
)
bls = Provider(
    name="bls", description="Made up.", fetcher_dict={"BlsSeries": SeriesFetcher}
)
fmp = Provider(
    name="fmp",
    description="Made up.",
    credentials=["api_key"],
    fetcher_dict={"EquityHistorical": PriceFetcher},
)
toybox = Provider(
    name="toybox", description="Made up.", fetcher_dict={"Oddity": OddFetcher}
)
