# src/pyeconomics/integrations/openbb/router.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The router OpenBB loads: ``obb.pyeconomics`` (ADR-0014 decision 18).

pyproject.toml names :data:`router` in the ``openbb_core_extension`` group, so
OpenBB imports this module, and with it pyeconomics, each time it starts or
rebuilds its package. Nothing in pyeconomics imports it.

OpenBB loads its extensions with no guard, so an exception here would stop
``import openbb`` altogether. So this module never raises: beside an
``openbb-core`` of another major version than :data:`SUPPORTED_MAJOR`, or one
whose modules are not where this release expects them, it warns once and
registers a router with no command.

It has no postponed annotations: OpenBB reads each command's real ones.
"""

import contextlib
import importlib
import importlib.metadata
import warnings
from collections.abc import Callable
from typing import Any, Final, TypeVar

from pyeconomics.core.warnings import PyeconomicsWarning
from pyeconomics.integrations.openbb import commands

__all__ = ["SUPPORTED_MAJOR", "router"]

#: The major version of ``openbb-core`` these commands are written for.
SUPPORTED_MAJOR: Final = 2
_T = TypeVar("_T")


def _installed_major() -> str:
    """Return the major version of the ``openbb-core`` installed, as text."""
    return importlib.metadata.version("openbb-core").partition(".")[0]


def _commands() -> Any:  # noqa: ANN401 - OpenBB's own router
    """Return the router with its three commands."""
    from openbb_core.app.model.abstract.error import OpenBBError  # noqa: PLC0415
    from openbb_core.app.model.obbject import OBBject  # noqa: PLC0415
    from openbb_core.app.router import Router  # noqa: PLC0415

    found = Router(prefix="", description="Pyeconomics: economics and finance models.")

    def answer(call: Callable[[], _T]) -> _T:
        """Run a command; report a failure as the error table words it."""
        said = ""
        try:
            return call()
        except Exception as error:  # noqa: BLE001 - every failure has its row
            said = commands.explain(error)
        # Raised outside the handler, so the original is not carried along.
        raise OpenBBError(said)

    @found.command(methods=["GET"])
    def models(domain: str | None = None) -> OBBject[list[dict[str, Any]]]:
        """List the pyeconomics models, all of them or one domain's.

        Parameters
        ----------
        domain : str | None
            A domain, such as "macro" or "fixed_income"; every domain by default.

        Returns
        -------
        OBBject[list[dict[str, Any]]]
            One entry per model: its id, title, domain, version and summary.
        """
        return OBBject(results=answer(lambda: commands.models(domain)))

    @found.command(methods=["GET"])
    def describe(model_id: str) -> OBBject[dict[str, Any]]:
        """Describe one pyeconomics model: its inputs, outputs, units and sources.

        Parameters
        ----------
        model_id : str
            The model's id, as `models` lists it.

        Returns
        -------
        OBBject[dict[str, Any]]
            The model's description, with the JSON Schema of its inputs.
        """
        return OBBject(results=answer(lambda: commands.describe(model_id)))

    @found.command(methods=["POST"])
    def run(model_id: str, inputs: dict[str, Any]) -> OBBject[dict[str, Any]]:
        """Run one pyeconomics model on your own inputs.

        Rates, returns and percentages are decimals: 0.05, not 5.

        Parameters
        ----------
        model_id : str
            The model's id, as `models` lists it.
        inputs : dict[str, Any]
            The model's inputs by name, as `describe` gives their schema.

        Returns
        -------
        OBBject[dict[str, Any]]
            The model's canonical result: its outputs, warnings and manifest.
        """
        return OBBject(results=answer(lambda: commands.run(model_id, inputs)))

    return found


def _empty() -> Any:  # noqa: ANN401 - a router of OpenBB's or of FastAPI's
    """Return a router with no command, of whichever kind can be imported.

    OpenBB takes a FastAPI router as well as its own, and passes over an entry
    point that is neither, so ``None`` is the last resort.
    """
    for module, name in (
        ("openbb_core.app.router", "Router"),
        ("fastapi", "APIRouter"),
    ):
        with contextlib.suppress(Exception):  # the next kind, then
            return getattr(importlib.import_module(module), name)()
    return None


def _build() -> Any:  # noqa: ANN401 - see _commands and _empty
    """Return the commands, or an empty router and a warning; never raise."""
    try:
        major = _installed_major()
        if major == str(SUPPORTED_MAJOR):
            return _commands()
        reason = f"openbb-core {major} is not a version it supports"
    except Exception as error:  # noqa: BLE001 - OpenBB must still start
        reason = f"openbb-core could not be used ({type(error).__name__})"
    warnings.warn(
        f"pyeconomics adds no command to OpenBB: {reason}. This release works "
        f"with openbb-core {SUPPORTED_MAJOR}.x.",
        PyeconomicsWarning,
        stacklevel=2,
    )
    return _empty()


#: What OpenBB loads through the entry point.
router = _build()
