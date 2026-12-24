# tests/data/bindings/test_bind_tiers.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""A bound model across the fallback tiers, and ``strict`` (Phase 6 Step 15).

``pyeconomics.bind`` and ``bind_model`` take ``strict`` and pass it to every
field's resolution, so a bound run reads each concept from its first candidate
only; without it, the manifest's record of a field lists every tier the
resolver tried, by provider id, ending with the one that answered (ROADMAP §4
6.5). The world is a toy concept with one scripted candidate at each tier.
"""

from __future__ import annotations

import datetime as dt
import secrets
from types import MappingProxyType
from typing import TYPE_CHECKING

import bound_support as bs
import pytest
from catalog_support import HOSTED_TERMS, monthly
from scripted import calls_of, registry_of, scripted

import pyeconomics
from pyeconomics.core import InputError, LicenceClass, UnitKind, run_model
from pyeconomics.core import registry as core_registry
from pyeconomics.data import (
    CredentialError,
    DataError,
    Mode,
    ObservationFrequency,
    SeasonalAdjustment,
    SeriesNotFoundError,
    bind_model,
    catalog,
)
from pyeconomics.data import registry as provider_registry
from pyeconomics.data.catalog.definitions import Candidate, Concept, Tier

if TYPE_CHECKING:
    from config_isolation import Isolation

    from pyeconomics.data import DataProvider
    from pyeconomics.data.registry import ProviderRegistry

# A paid source's first read warns its notice once, which its own tests hold
# (tests/data/test_paid_usage.py); these are about the tiers a bind tries.
pytestmark = pytest.mark.filterwarnings(r"ignore:.*\[terms_notice\]")

CONCEPT = "us.toy.tiered_rate"
ORDER = ("origin", "mirror", "seller", "terminal")
CLASSES = (
    LicenceClass.HOSTED_SAFE,
    LicenceClass.LIBRARY_ONLY,
    LicenceClass.BYOK,
    LicenceClass.PREMIUM_LOCAL,
)
#: Each tier's own latest value, so a test can tell which one a bind read.
VALUES = dict(zip(ORDER, (0.041, 0.042, 0.043, 0.044), strict=True))
PAST = dt.date(2024, 3, 20)


def provider(
    name: str, licence: LicenceClass, *, answer: Exception | None = None
) -> type[DataProvider]:
    series = monthly(
        [0.04, 0.04, VALUES[name]],
        provider=name,
        series_id=name.upper(),
        unit=bs.RATE,
        seasonal_adjustment=SeasonalAdjustment.NOT_SEASONALLY_ADJUSTED,
        terms=HOSTED_TERMS.with_overrides(licence=licence),
    )
    script = {name.upper(): series if answer is None else answer}
    return scripted(name, script, licence=licence, keyed=True)


def tiers(
    **answers: Exception,
) -> tuple[ProviderRegistry, dict[str, type[DataProvider]]]:
    providers = {
        name: provider(name, licence, answer=answers.get(name))
        for name, licence in zip(ORDER, CLASSES, strict=True)
    }
    return registry_of(*providers.values()), providers


def give_keys(isolated: Isolation, *names: str) -> None:
    for name in names:
        isolated.keyring.set_password("pyeconomics", name, secrets.token_hex(16))


def asked(providers: dict[str, type[DataProvider]]) -> list[str]:
    return [name for name, found in providers.items() if calls_of(found)]


@pytest.fixture(autouse=True)
def tiered_concept(monkeypatch: pytest.MonkeyPatch) -> None:
    """Add a concept with a candidate at each tier to the catalog, for the test."""
    concept = Concept(
        id=CONCEPT,
        title="A toy rate with four tiers",
        definition="A rate a test fixture publishes with invented numbers.",
        unit_kind=UnitKind.RATE,
        frequency=ObservationFrequency.MONTHLY,
        seasonal_adjustment=SeasonalAdjustment.NOT_SEASONALLY_ADJUSTED,
        candidates=tuple(
            Candidate(provider=name, series=name.upper(), tier=tier)
            for name, tier in zip(ORDER, Tier, strict=True)
        ),
    )
    concepts = {**catalog.CONCEPTS, CONCEPT: concept}
    monkeypatch.setattr(catalog, "CONCEPTS", MappingProxyType(concepts))


MODEL = bs.bound_to(CONCEPT, model_id="macro.toy_tiered")


@pytest.mark.parametrize("missing", range(4))
def test_the_manifest_lists_every_tier_tried(missing: int, isolated: Isolation) -> None:
    world, providers = tiers()
    give_keys(isolated, *ORDER[missing:])
    bound = bind_model(MODEL, registry=world)
    assert bound.values["unemployment"] == VALUES[ORDER[missing]]
    result = run_model(MODEL, bound)
    (record,) = result.manifest.data_sources
    assert (record.field, record.concept) == ("unemployment", CONCEPT)
    assert (record.provider, record.licence) == (ORDER[missing], CLASSES[missing])
    assert record.fallback_chain == ORDER[: missing + 1]
    skipped = [code for code in record.warnings if code.startswith("skipped_")]
    assert skipped == [f"skipped_{name}_key_missing" for name in ORDER[:missing]]
    written = result.manifest.to_dict()["data_sources"]
    assert isinstance(written, list)
    assert written[0]["fallback_chain"] == list(ORDER[: missing + 1])
    assert asked(providers) == [ORDER[missing]]


def test_a_strict_bind_reads_the_first_candidate_or_fails(isolated: Isolation) -> None:
    world, providers = tiers()
    give_keys(isolated, *ORDER[1:])
    with pytest.raises(CredentialError, match="origin ORIGIN: key_missing") as caught:
        bind_model(MODEL, strict=True, registry=world)
    assert "mirror" not in str(caught.value)
    assert asked(providers) == []
    # Without strict the aggregator answers, and the record says so.
    record = bind_model(MODEL, registry=world).sources[0]
    assert record.fallback_chain == ("origin", "mirror")
    give_keys(isolated, "origin")
    bound = bind_model(MODEL, strict=True, registry=world)
    assert bound.values["unemployment"] == VALUES["origin"]
    assert bound.sources[0].fallback_chain == ("origin",)


def test_a_strict_bind_never_falls_back_when_the_first_candidate_fails(
    isolated: Isolation,
) -> None:
    world, providers = tiers(origin=SeriesNotFoundError("origin", "ORIGIN"))
    give_keys(isolated, *ORDER)
    with pytest.raises(DataError, match="series_not_found"):
        bind_model(MODEL, strict=True, registry=world)
    assert asked(providers) == ["origin"]


@pytest.mark.parametrize("strict", [False, True])
def test_a_hosted_bind_tries_no_vendor_or_premium_candidate(
    strict: bool,  # noqa: FBT001 - the case's one parameter
    isolated: Isolation,
) -> None:
    world, providers = tiers(origin=SeriesNotFoundError("origin", "ORIGIN"))
    give_keys(isolated, *ORDER)
    with pytest.raises(DataError, match="origin ORIGIN: series_not_found"):
        bind_model(MODEL, mode=Mode.HOSTED, strict=strict, registry=world)
    assert asked(providers) == ["origin"]


def test_a_strict_bind_judges_real_time_by_the_first_candidate() -> None:
    # us.unemployment.rate: bls first (no vintages), then fred (every vintage).
    world = bs.world()
    real_time = bind_model(bs.unemployment, as_of=PAST, registry=world)
    assert real_time.sources[0].provider == "fred"
    assert "revised_data" not in real_time.sources[0].warnings
    fred_calls = len(calls_of(world.provider_class("fred")))
    strict = bind_model(bs.unemployment, as_of=PAST, strict=True, registry=world)
    (record,) = strict.sources
    # The first candidate keeps no vintages, so its data is read and labelled
    # revised: never passed off as real time, and never read from the aggregator.
    assert (record.provider, record.fallback_chain) == ("bls", ("bls",))
    assert "revised_data" in record.warnings
    assert len(calls_of(world.provider_class("fred"))) == fred_calls


def test_the_public_bind_takes_strict(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(core_registry._CACHE, "registry", bs.model_registry())  # noqa: SLF001
    monkeypatch.setattr(provider_registry._CACHE, "registry", bs.world())  # noqa: SLF001
    loose = pyeconomics.bind("macro.toy_unemployment", as_of=PAST)
    strict = pyeconomics.bind("macro.toy_unemployment", as_of=PAST, strict=True)
    assert (loose.sources[0].provider, strict.sources[0].provider) == ("fred", "bls")
    with pytest.raises(InputError, match="strict"):
        pyeconomics.bind("macro.toy_unemployment", strict="yes")  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
