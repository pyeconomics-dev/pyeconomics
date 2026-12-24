# src/pyeconomics/data/catalog/checks.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The catalog's structural rules, reported as ``<concept>: [<rule>] <detail>``.

Importing the catalog already checks what one concept's own fields can say:
ids, transforms and placeholders. These rules read a concept's candidates
against one another, the provider registry or the rest of the catalog, so they
run in ``pyeconomics.data.registry.validate()`` for the installed registry (and
in a test):

``tier-order``
    A concept's candidates go back to an earlier tier. They run originator, then
    aggregator, then vendor, then premium (ADR-0014 decision 16), because the
    resolver tries them in the order written: free data first, then the user's
    own keys, then a terminal.
``tier-class``
    A candidate's tier and its provider's licence class disagree: a ``vendor``
    candidate names a ``byok`` provider and a ``premium`` candidate a
    ``premium-local`` one, and neither class stands in an earlier tier. Hosted
    mode never tries a vendor or a premium candidate, and this rule is what
    makes the tier say so.
``concept-provider``
    A candidate names a provider that is not registered or cannot fetch.
``concept-series``
    A candidate's series key is one its provider refuses to build a request for.
    The check builds the request and sends nothing; for a provider that needs an
    extra it runs only with ``deep=True``, since building the request imports the
    extra's client library.
``concept-operand``
    A derived candidate names a concept the catalog does not have, or one that
    is not a series.
``concept-cycle``
    Derived concepts depend on one another in a loop.

A concept that is library-only throughout is legitimate (the Dallas Fed's
trimmed-mean PCE), so the rules do not demand a hosted candidate.
"""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING, Final

from pyeconomics.core.errors import MissingOptionalDependencyError
from pyeconomics.core.provenance import LicenceClass
from pyeconomics.data.catalog import CONCEPTS
from pyeconomics.data.catalog.definitions import (
    Candidate,
    Concept,
    Derived,
    Shape,
    Tier,
)
from pyeconomics.data.errors import DataError, ProviderNotFoundError
from pyeconomics.data.providers.base import Capability
from pyeconomics.data.providers.rules import Problem

if TYPE_CHECKING:
    from collections.abc import Mapping

    from pyeconomics.data.providers.base import DataProvider
    from pyeconomics.data.registry import ProviderRegistry

__all__ = ["PAID_TIERS", "RULES", "problems"]

#: Every rule slug :func:`problems` can report.
RULES: Final = (
    "tier-order",
    "tier-class",
    "concept-provider",
    "concept-series",
    "concept-operand",
    "concept-cycle",
)

#: The licence class a paid tier's providers have, by tier.
PAID_TIERS: Final = {
    Tier.VENDOR: LicenceClass.BYOK,
    Tier.PREMIUM: LicenceClass.PREMIUM_LOCAL,
}
_TIERS: Final = tuple(Tier)
_SAMPLE_START: Final = dt.date(2020, 1, 1)
_SAMPLE_END: Final = dt.date(2020, 12, 31)


def _name(candidate: Candidate | Derived) -> str:
    """Name a candidate in a problem's detail."""
    if isinstance(candidate, Derived):
        return "the derived candidate"
    return f"candidate {candidate.provider}:{candidate.series}"


def _order_problems(concept: Concept) -> list[Problem]:
    """Report each candidate that stands before an earlier tier's place."""
    found: list[Problem] = []
    latest = Tier.ORIGINATOR
    for candidate in concept.candidates:
        if _TIERS.index(candidate.tier) < _TIERS.index(latest):
            found.append(
                Problem(
                    concept.id,
                    "tier-order",
                    f"{_name(candidate)} is {candidate.tier.value}, listed after "
                    f"{latest.value}; candidates run "
                    f"{', then '.join(tier.value for tier in _TIERS)}",
                )
            )
        else:
            latest = candidate.tier
    return found


def _class_problem(
    concept: Concept, candidate: Candidate, licence: LicenceClass
) -> list[Problem]:
    """Report a candidate whose tier and provider's licence class disagree."""
    wanted = PAID_TIERS.get(candidate.tier)
    paid = next((tier for tier, held in PAID_TIERS.items() if held is licence), None)
    if wanted is not None:
        if wanted is licence:
            return []
        rule = f"a {candidate.tier.value} candidate names a {wanted.value} provider"
    elif paid is None:
        return []
    else:
        rule = f"a {licence.value} provider's candidate is {paid.value}"
    detail = (
        f"{_name(candidate)} is {candidate.tier.value}, but {candidate.provider} "
        f"is {licence.value}: {rule}"
    )
    return [Problem(concept.id, "tier-class", detail)]


def _sample(concept: Concept, candidate: Candidate) -> str:
    """Fill a series key's placeholders with the parameters' examples."""
    examples = {p.name: p.example for p in concept.parameters}
    return candidate.series.format_map(examples)


def _series_problem(
    provider: DataProvider, concept: Concept, candidate: Candidate
) -> str | None:
    """Return why a provider refuses a candidate's series key, if it does."""
    fields: dict[str, object] = {
        "series": (_sample(concept, candidate),),
        "start": _SAMPLE_START,
        "end": _SAMPLE_END,
        **dict(candidate.options),
    }
    try:
        provider.build_requests(provider.query_type.model_validate(fields))
    except MissingOptionalDependencyError:
        return None  # the extra is not installed here; the key cannot be judged
    except (DataError, ValueError, TypeError, KeyError, IndexError) as error:
        lines = str(error).splitlines()
        return lines[0][:200] if lines else type(error).__name__
    return None


def _candidate_problems(
    concept: Concept, candidate: Candidate, registry: ProviderRegistry, *, deep: bool
) -> list[Problem]:
    try:
        provider = registry.get(candidate.provider)
    except ProviderNotFoundError:
        return [
            Problem(
                concept.id,
                "concept-provider",
                f"candidate {candidate.provider}:{candidate.series} names a "
                "provider that is not registered",
            )
        ]
    found = _class_problem(concept, candidate, provider.info.terms.licence)
    if Capability.FETCH not in provider.info.capabilities:
        return [
            *found,
            Problem(
                concept.id,
                "concept-provider",
                f"{candidate.provider} cannot fetch, so it cannot answer a concept",
            ),
        ]
    if provider.info.extra is not None and not deep:
        return found  # building its request imports the optional client library
    reason = _series_problem(provider, concept, candidate)
    if reason is None:
        return found
    return [
        *found,
        Problem(
            concept.id,
            "concept-series",
            f"{candidate.provider} refuses the series {candidate.series!r}: {reason}",
        ),
    ]


def _derived_problems(
    concept: Concept, candidate: Derived, concepts: Mapping[str, Concept]
) -> list[Problem]:
    found: list[Problem] = []
    for operand in candidate.operands:
        other = concepts.get(operand.concept)
        if other is None:
            found.append(
                Problem(
                    concept.id,
                    "concept-operand",
                    f"derived from {operand.concept}, which the catalog lacks",
                )
            )
        elif other.shape is not Shape.SERIES:
            found.append(
                Problem(
                    concept.id,
                    "concept-operand",
                    f"derived from {operand.concept}, which is a table",
                )
            )
    return found


def _cycles(concepts: Mapping[str, Concept]) -> list[Problem]:
    """Find derived concepts that depend on themselves, directly or not."""
    edges = {
        concept.id: [
            operand.concept
            for candidate in concept.candidates
            if isinstance(candidate, Derived)
            for operand in candidate.operands
        ]
        for concept in concepts.values()
    }
    found: list[Problem] = []
    for start in sorted(edges):
        seen: set[str] = set()
        stack = list(edges[start])
        while stack:
            current = stack.pop()
            if current == start:
                found.append(Problem(start, "concept-cycle", "is derived from itself"))
                break
            if current in seen:
                continue
            seen.add(current)
            stack.extend(edges.get(current, ()))
    return found


def problems(
    registry: ProviderRegistry,
    *,
    deep: bool = False,
    concepts: Mapping[str, Concept] | None = None,
) -> list[Problem]:
    """Return every structural problem of the catalog against a provider registry.

    Parameters
    ----------
    registry
        The providers to check the catalog against.
    deep
        Also build a request for the series of a provider that needs an extra,
        which imports its client library (and so the HTTP stack). The default
        leaves those to a test, because ``registry.validate()`` must not import
        the transport (ADR-0011 decision 10).
    concepts
        The concepts to check, by id; the shipped catalog by default. A test
        passes its own.
    """
    checked = CONCEPTS if concepts is None else concepts
    found: list[Problem] = []
    for concept in checked.values():
        found += _order_problems(concept)
        for candidate in concept.candidates:
            if isinstance(candidate, Candidate):
                found += _candidate_problems(concept, candidate, registry, deep=deep)
            else:
                found += _derived_problems(concept, candidate, checked)
    return found + _cycles(checked)
