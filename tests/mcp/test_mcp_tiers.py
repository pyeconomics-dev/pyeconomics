# tests/mcp/test_mcp_tiers.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The ``llm_use`` gate over the paid tiers (Phase 6 Step 15; ROADMAP §4 6.5).

A vendor's or a terminal's data is the user's own, licensed to them and not to a
language model: the gate decides by each source's terms, whatever tier answers.
Here a scripted terminal stands in for the deferred premium source (issue #444),
its terms ``forbidden`` as a terminal agreement's are, beside a vendor whose
terms are ``unclear`` and a keyed originator. Through ``get_series``:

- the terminal's data never reaches a tool's answer, with the opt-in or without,
  ``strict`` or not, as a concept or as a provider series, and the terminal is
  never even asked;
- the vendor's data is withheld without the opt-in and answered with it;
- ``strict`` reads the first candidate only, through the tool as elsewhere.
"""

from __future__ import annotations

import secrets
from types import MappingProxyType
from typing import TYPE_CHECKING, Any

import pytest
from catalog_support import HOSTED_TERMS, monthly
from mcp_support import LOOPBACK_ONLY, call, problem_of
from scripted import calls_of, registry_of, scripted

from pyeconomics.core import LlmUsePolicy, UnitKind
from pyeconomics.core.provenance import LicenceClass, LlmUse
from pyeconomics.data import ObservationFrequency, SeasonalAdjustment, catalog
from pyeconomics.data import registry as data_registry
from pyeconomics.data.catalog.definitions import Candidate, Concept, Tier
from pyeconomics.mcp import build_server

if TYPE_CHECKING:
    from config_isolation import Isolation

    from pyeconomics.data import DataProvider

pytestmark = [
    LOOPBACK_ONLY,
    # A paid source's first read warns its notice once (tests/data/test_paid_usage.py).
    pytest.mark.filterwarnings(r"ignore:.*\[terms_notice\]"),
]

PREMIUM_ONLY = "us.toy.premium_only"
VENDOR_ONLY = "us.toy.vendor_only"
ALL_TIERS = "us.toy.all_tiers"
STRICT: tuple[dict[str, Any], ...] = ({}, {"strict": False}, {"strict": True})
DATA = [100.0 + i for i in range(30)]


def _provider(
    name: str, licence: LicenceClass, use: LlmUse, *, keyed: bool = False
) -> type[DataProvider]:
    terms = HOSTED_TERMS.with_overrides(licence=licence, llm_use=use)
    frame = monthly(DATA, provider=name, series_id=name.upper(), terms=terms)
    return scripted(
        name, {name.upper(): frame}, licence=licence, llm_use=use, keyed=keyed
    )


def _concept(concept_id: str, *candidates: Candidate) -> Concept:
    return Concept(
        id=concept_id,
        title="A toy concept of the paid tiers",
        definition="A concept made for a test of the gate over the paid tiers.",
        unit_kind=UnitKind.INDEX_LEVEL,
        frequency=ObservationFrequency.MONTHLY,
        seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
        candidates=candidates,
    )


ORIGIN = Candidate(provider="origin", series="ORIGIN")
SELLER = Candidate(provider="seller", series="SELLER", tier=Tier.VENDOR)
TERMINAL = Candidate(provider="terminal", series="TERMINAL", tier=Tier.PREMIUM)


@pytest.fixture
def world(monkeypatch: pytest.MonkeyPatch) -> dict[str, type[DataProvider]]:
    """Make three scripted sources the installed providers, and three concepts."""
    providers = {
        "origin": _provider(
            "origin", LicenceClass.HOSTED_SAFE, LlmUse.ALLOWED, keyed=True
        ),
        "seller": _provider("seller", LicenceClass.BYOK, LlmUse.UNCLEAR),
        "terminal": _provider("terminal", LicenceClass.PREMIUM_LOCAL, LlmUse.FORBIDDEN),
    }
    concepts = {
        PREMIUM_ONLY: _concept(PREMIUM_ONLY, TERMINAL),
        VENDOR_ONLY: _concept(VENDOR_ONLY, SELLER),
        ALL_TIERS: _concept(ALL_TIERS, ORIGIN, SELLER, TERMINAL),
    }
    monkeypatch.setattr(catalog, "CONCEPTS", MappingProxyType(concepts))
    monkeypatch.setattr(
        data_registry._CACHE,  # noqa: SLF001
        "registry",
        registry_of(*providers.values()),
    )
    return providers


def _refused(result: Any) -> None:  # noqa: ANN401 - the SDK's result
    problem = problem_of(result)
    assert problem["type"].endswith("/llm-use-forbidden")
    assert problem["status"] == 403
    assert result.structured_content is None


@pytest.mark.parametrize("policy", list(LlmUsePolicy))
@pytest.mark.parametrize("strict", STRICT)
@pytest.mark.parametrize("target", [PREMIUM_ONLY, "terminal:TERMINAL"])
def test_a_terminals_forbidden_data_never_reaches_a_tools_answer(
    world: dict[str, type[DataProvider]],
    policy: LlmUsePolicy,
    strict: dict[str, Any],
    target: str,
) -> None:
    server = build_server(policy=policy)
    _refused(call(server, "get_series", {"target": target, **strict}))
    assert calls_of(world["terminal"]) == []  # refused before any request


@pytest.mark.parametrize("strict", STRICT)
def test_a_vendors_unclear_data_needs_the_opt_in(
    world: dict[str, type[DataProvider]], strict: dict[str, Any]
) -> None:
    arguments = {"target": VENDOR_ONLY, **strict}
    _refused(
        call(build_server(policy=LlmUsePolicy.ALLOWED_ONLY), "get_series", arguments)
    )
    assert calls_of(world["seller"]) == []
    opted = call(
        build_server(policy=LlmUsePolicy.ALLOW_UNCLEAR), "get_series", arguments
    )
    assert not opted.is_error
    document = opted.structured_content
    assert document is not None
    (record,) = document["sources"]
    assert (record["provider"], record["licence"], record["llm_use"]) == (
        "seller",
        "byok",
        "unclear",
    )
    assert record["fallback_chain"] == ["seller"]


def test_the_gate_decides_whatever_tier_answers(
    world: dict[str, type[DataProvider]], isolated: Isolation
) -> None:
    opted = build_server(policy=LlmUsePolicy.ALLOW_UNCLEAR)
    plain = build_server(policy=LlmUsePolicy.ALLOWED_ONLY)
    # No key for the originator: with the opt-in the vendor answers, and the
    # chain says which tiers were tried; without it nothing may answer.
    answered = call(opted, "get_series", {"target": ALL_TIERS})
    assert not answered.is_error
    document = answered.structured_content
    assert document is not None
    (record,) = document["sources"]
    assert record["fallback_chain"] == ["origin", "seller"]
    assert [skip["reason"] for skip in document["skipped"]] == ["key_missing"]
    withheld = call(plain, "get_series", {"target": ALL_TIERS})
    assert withheld.is_error
    assert withheld.structured_content is None
    # strict stops at the originator, which has no key.
    stopped = call(opted, "get_series", {"target": ALL_TIERS, "strict": True})
    assert problem_of(stopped)["type"].endswith("/credential-unavailable")
    assert len(calls_of(world["seller"])) == 1
    assert calls_of(world["terminal"]) == []
    # With its key the originator answers under either policy, strict or not.
    isolated.keyring.set_password("pyeconomics", "origin", secrets.token_hex(16))
    for server in (opted, plain):
        for strict in STRICT:
            first = call(server, "get_series", {"target": ALL_TIERS, **strict})
            assert not first.is_error
            assert first.structured_content is not None
            (record,) = first.structured_content["sources"]
            assert record["fallback_chain"] == ["origin"]
    assert calls_of(world["terminal"]) == []


def test_strict_is_a_boolean_and_nothing_else(
    world: dict[str, type[DataProvider]],
) -> None:
    server = build_server(policy=LlmUsePolicy.ALLOW_UNCLEAR)
    for value in ("true", 1, 0, "yes"):
        result = call(server, "get_series", {"target": VENDOR_ONLY, "strict": value})
        assert "strict" in problem_of(result)["detail"]
        assert result.structured_content is None
    assert calls_of(world["seller"]) == []
    # A null is an argument left out, as for every other option of the tool.
    absent = call(server, "get_series", {"target": VENDOR_ONLY, "strict": None})
    assert not absent.is_error
