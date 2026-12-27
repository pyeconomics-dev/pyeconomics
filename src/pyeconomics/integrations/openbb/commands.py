# src/pyeconomics/integrations/openbb/commands.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""What ``obb.pyeconomics`` answers, without OpenBB (ADR-0014 decision 18).

Three questions, each answered as the other surfaces answer it: which models
there are, what one takes and gives, and what it computes on the caller's own
inputs. A run goes through :func:`pyeconomics.surfaces.invoke` alone, so the
codec's checks and the model's own validation hold, and its answer is the
canonical JSON, parsed: writing it back canonically gives the same bytes.

No command reads data. OpenBB has its own way to fetch, and a model bound to
pyeconomics' data is run by pyeconomics' own surfaces, which show each source.

Examples
--------
>>> from pyeconomics.integrations.openbb import commands
>>> commands.models("macro")[0]["domain"]
'macro'
>>> commands.explain(ValueError("no value is quoted"))
'internal-error: ...'

"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["describe", "explain", "models", "run"]


def models(domain: str | None = None) -> list[dict[str, Any]]:
    """Return every registered model's entry, optionally of one domain."""
    from pyeconomics.surfaces.listing import list_models  # noqa: PLC0415 - on use

    return list_models(domain)


def describe(model_id: str) -> dict[str, Any]:
    """Return a model's description: its schemas, units, citations and card."""
    from pyeconomics import registry  # noqa: PLC0415 - discovers the models

    found: dict[str, Any] = registry.describe(model_id)
    return found


def run(model_id: str, inputs: Mapping[str, Any]) -> dict[str, Any]:
    """Run a model on ``inputs`` and return its canonical JSON, parsed."""
    from pyeconomics.surfaces import envelope, invoke  # noqa: PLC0415 - on use

    result = invoke(model_id, dict(inputs))
    document: dict[str, Any] = json.loads(envelope.canonical_bytes(result))
    return document


def explain(error: BaseException) -> str:
    """Return the one line an error is reported as, and log its scrubbed record.

    The text is the error table's, as on every surface: never a traceback, and
    never the raw message of an error the table does not know.
    """
    from pyeconomics.surfaces import problems  # noqa: PLC0415 - on use

    return problems.report(error).cli_message
