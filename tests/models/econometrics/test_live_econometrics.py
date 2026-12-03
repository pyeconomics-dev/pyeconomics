# tests/models/econometrics/test_live_econometrics.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""The Step 17 models bind their demonstration data live (``pytest -m live``).

``econometrics.garch`` binds 1,000 trading days of the Ken French daily market
factor (library-only, fetched inside ``cache.bypass()`` so nothing is stored);
``econometrics.time_series`` binds 240 months of US headline and core PCE
inflation by default (issue #158), real-time through ALFRED with the tester's FRED
key, over a window that spans October 2025; its ``us_cpi_unemployment`` profile
binds CPI inflation and the unemployment rate, whose window ends before October
2025, which BLS never published. The weekly live run (providers-live.yml)
executes them.
"""

from __future__ import annotations

import datetime as dt
import math
from typing import Any

import pytest

from pyeconomics.core import run_model
from pyeconomics.core.binding import REVISED_DATA
from pyeconomics.data import cache
from pyeconomics.data.bindings import bind_model
from pyeconomics.models.econometrics import garch, time_series

pytestmark = pytest.mark.live

DAILY_AS_OF = dt.date(2025, 12, 31)
#: The default profile's PCE pair has no missing month, so its window may span
#: October 2025; the CPI and unemployment pair's must end before it.
PCE_AS_OF = dt.date(2026, 11, 30)
MONTHLY_AS_OF = dt.date(2025, 9, 30)
#: The month BLS published no CPI or unemployment rate (the federal shutdown).
SHUTDOWN = dt.date(2025, 10, 31)


def _bind(model: Any, as_of: dt.date, **options: Any) -> Any:  # noqa: ANN401
    with cache.bypass():
        return bind_model(model, as_of=as_of, **options)


@pytest.mark.parametrize("calculation", ["garch", "gjr", "egarch"])
def test_garch_binds_the_daily_market_factor(calculation: str) -> None:
    given = {"calculation": calculation, "periods_per_year": 252}
    bound = _bind(garch, DAILY_AS_OF, overrides=given)
    assert len(bound.values["returns"]) == 1000
    (record,) = bound.sources
    assert record.provider == "ken_french"
    assert record.concept == "factors.ff3_market.us.daily"
    assert record.observation_end <= DAILY_AS_OF
    assert REVISED_DATA in record.warnings  # the library keeps no vintages
    outputs = run_model(garch, bound).outputs
    assert 0.0 < outputs.last_volatility_annualized < 2.0
    assert outputs.persistence < 1.05
    assert all(math.isfinite(v) for v in outputs.variance_forecasts)


def test_garch_rebinds_to_another_daily_return_series() -> None:
    given = {"calculation": "garch", "periods_per_year": 252}
    bound = _bind(
        garch,
        DAILY_AS_OF,
        concepts={"returns": "factors.ff3_smb.us.daily"},
        overrides=given,
    )
    (record,) = bound.sources
    assert record.concept == "factors.ff3_smb.us.daily"
    assert len(bound.values["returns"]) == 1000


@pytest.mark.parametrize("calculation", ["arima", "var", "engle_granger", "johansen"])
def test_time_series_binds_headline_and_core_pce_by_default(calculation: str) -> None:
    bound = _bind(time_series, PCE_AS_OF, overrides={"calculation": calculation})
    expected = {"series"} if calculation == "arima" else {"series", "second"}
    assert set(bound.values) - {"calculation"} == expected
    assert all(len(bound.values[field]) == 240 for field in expected)
    concepts = {record.field: record.concept for record in bound.sources}
    assert concepts["series"] == "us.inflation.pce.yoy"
    if calculation != "arima":
        assert concepts["second"] == "us.inflation.pce_core.yoy"
    ends = {record.observation_end for record in bound.sources}
    assert len(ends) == 1
    starts = {record.observation_start for record in bound.sources}
    assert max(starts) < SHUTDOWN < min(ends), "the window spans October 2025"
    outputs = run_model(time_series, bound).outputs
    assert outputs.calculation == calculation


def test_time_series_keeps_cpi_and_unemployment_as_a_named_profile() -> None:
    bound = _bind(
        time_series,
        MONTHLY_AS_OF,
        profile="us_cpi_unemployment",
        overrides={"calculation": "var", "max_lags": 6},
    )
    assert all(len(bound.values[field]) == 240 for field in ("series", "second"))
    concepts = {record.field: record.concept for record in bound.sources}
    assert concepts == {
        "series": "us.inflation.cpi.yoy",
        "second": "us.unemployment.rate",
    }
    outputs = run_model(time_series, bound).outputs
    assert 1 <= outputs.lags <= 6


def test_time_series_rebinds_to_another_monthly_rate() -> None:
    bound = _bind(
        time_series,
        MONTHLY_AS_OF,
        concepts={"second": "us.inflation.cpi_core.yoy"},
        overrides={"calculation": "var", "max_lags": 6},
    )
    concepts = {record.field: record.concept for record in bound.sources}
    assert concepts["second"] == "us.inflation.cpi_core.yoy"
    outputs = run_model(time_series, bound).outputs
    assert 1 <= outputs.lags <= 6
