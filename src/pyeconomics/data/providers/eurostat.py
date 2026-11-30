# src/pyeconomics/data/providers/eurostat.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""Eurostat: structure-aware SDMX series, behind the sdmx extra.

Use agency/flow/key ids; search returns dataflows, whose structures define
ordered dimension codes. Source terms checked 2026-10-16. Dataset restrictions
travel with series metadata and are enforced by hosted mode.
"""

from __future__ import annotations

import datetime as dt
from typing import ClassVar

from pyeconomics.core.provenance import LicenceClass, LlmUse
from pyeconomics.data.providers._sdmx import SdmxProvider, cases
from pyeconomics.data.providers.base import (
    Capability,
    Platform,
    ProviderInfo,
    RateLimit,
)
from pyeconomics.data.terms import CachePolicy, Terms

__all__ = ["Eurostat"]

TERMS = Terms(
    licence=LicenceClass("hosted-safe"),
    terms_url="https://ec.europa.eu/eurostat/help/copyright-notice",
    checked=dt.date(2026, 11, 30),
    attribution="Source: Eurostat.",
    # The citation Eurostat's terms ask for, verbatim (reread 2026-11-30); each
    # series fills it with its dataset's DOI and access date (_sdmx).
    notice=(
        "Eurostat's terms ask that a dataset be cited as \"Source: [digital "
        'object identifier (DOI) number of the Eurostat dataset], [access date]"; '
        "each series carries its own citation."
    ),
    llm_use=LlmUse("allowed"),
    cache=CachePolicy.ALLOWED,
)


class Eurostat(SdmxProvider):
    """Eurostat's official statistical service."""

    info = ProviderInfo(
        id="eurostat",
        name="Eurostat",
        homepage="https://ec.europa.eu",
        terms=TERMS,
        hosts=("ec.europa.eu",),
        capabilities=(Capability.FETCH, Capability.SEARCH, Capability.DESCRIBE),
        extra="sdmx",
        platforms=(Platform.LINUX, Platform.MACOS, Platform.WINDOWS),
        rate_limits=(RateLimit(requests=1, per="second"),),
        max_response_bytes=20_000_000,
    )
    root = "/eurostat/api/dissemination/sdmx/2.1"
    search_agency = "ESTAT"
    references = "descendants"
    cases: ClassVar = cases("ESTAT/prc_hicp_midx/M.I15.CP00.DE", "HICP")
