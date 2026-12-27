# tests/integrations/scripted_openbb_routers.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Scripted OpenBB commands over the scripted providers.

The paths and model names are the ones OpenBB's own extensions use; see
``scripted_openbb_providers.py``, which answers them. ``Router.command`` reads a
command's real annotations, so this module has no postponed ones.
"""

from openbb_core.app.model.command_context import CommandContext
from openbb_core.app.model.obbject import OBBject
from openbb_core.app.provider_interface import (
    ExtraParams,
    ProviderChoices,
    StandardParams,
)
from openbb_core.app.query import Query
from openbb_core.app.router import Router

famafrench_router = Router(prefix="", description="Factor returns.")
federal_reserve_router = Router(prefix="", description="Rates.")
economy_router = Router(prefix="", description="Series.")
equity_router = Router(prefix="", description="Prices.")
_new_york = Router(prefix="/ny")
_survey = Router(prefix="/survey")
_price = Router(prefix="/price")


@famafrench_router.command(model="FamaFrenchFactors")
async def factors(
    cc: CommandContext,
    provider_choices: ProviderChoices,
    standard_params: StandardParams,
    extra_params: ExtraParams,
) -> OBBject:  # type: ignore[type-arg]
    """Return factor returns."""
    return await OBBject.from_query(Query(**locals()))


@_new_york.command(model="SOFR")
async def sofr(
    cc: CommandContext,
    provider_choices: ProviderChoices,
    standard_params: StandardParams,
    extra_params: ExtraParams,
) -> OBBject:  # type: ignore[type-arg]
    """Return the rate."""
    return await OBBject.from_query(Query(**locals()))


@_survey.command(model="BlsSeries")
async def bls_series(
    cc: CommandContext,
    provider_choices: ProviderChoices,
    standard_params: StandardParams,
    extra_params: ExtraParams,
) -> OBBject:  # type: ignore[type-arg]
    """Return series."""
    return await OBBject.from_query(Query(**locals()))


@_price.command(model="EquityHistorical")
async def historical(
    cc: CommandContext,
    provider_choices: ProviderChoices,
    standard_params: StandardParams,
    extra_params: ExtraParams,
) -> OBBject:  # type: ignore[type-arg]
    """Return prices."""
    return await OBBject.from_query(Query(**locals()))


@economy_router.command(model="Oddity")
async def oddity(
    cc: CommandContext,
    provider_choices: ProviderChoices,
    standard_params: StandardParams,
    extra_params: ExtraParams,
) -> OBBject:  # type: ignore[type-arg]
    """Do something odd."""
    return await OBBject.from_query(Query(**locals()))


federal_reserve_router.include_router(_new_york, prefix="")
economy_router.include_router(_survey, prefix="")
equity_router.include_router(_price, prefix="")
