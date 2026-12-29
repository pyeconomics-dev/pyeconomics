# tests/data/catalog/test_fallback_tiers.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The four fallback tiers (ROADMAP §4 6.5; ADR-0014 decision 16; Phase 6 Step 15).

A concept's candidates run originator, then aggregator, then vendor (a ``byok``
source on the user's own key), then premium (a ``premium-local`` one on the
user's own terminal). These tests hold, over scripted providers and the paid
toys:

- the order, through a missing key at each tier, and ``strict``, which stops
  at the first candidate;
- hosted mode, which tries no vendor or premium candidate, ``strict`` or not,
  whatever the candidate's provider says of itself;
- the two rules ``registry.validate()`` reports: ``tier-order`` (candidates
  that go back a tier) and ``tier-class`` (a tier and a licence class that
  disagree);
- the chain a ``DataSource`` keeps: provider ids and skip reasons only, with a
  planted key for every registered paid provider under ``LeakCheck``.
"""

from __future__ import annotations

import contextlib
import json
import re
import secrets
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

import pytest
from catalog_support import HOSTED_TERMS, monthly
from fakes import FakeClock, FakePool, FakeRaw
from leakcheck import Canary, LeakCheck, Many, canary
from paid_toys import PREMIUM_HOST, ToyPremium, body
from scripted import calls_of, registry_of, scripted

from pyeconomics.core import UnitKind
from pyeconomics.core.errors import RegistryError
from pyeconomics.core.provenance import LicenceClass
from pyeconomics.data import (
    Capability,
    CredentialError,
    DataError,
    LicenceError,
    Mode,
    ObservationFrequency,
    SeasonalAdjustment,
    SeriesNotFoundError,
    candidates_by_mode,
    catalog,
    registry,
    resolve,
    session_key,
)
from pyeconomics.data.catalog import checks
from pyeconomics.data.catalog.definitions import (
    Candidate,
    Concept,
    Derived,
    Operand,
    Tier,
)
from pyeconomics.data.resolver import REASONS
from pyeconomics.data.transport.http import HttpTransport
from pyeconomics.data.usage import ledger, notices

if TYPE_CHECKING:
    from collections.abc import Generator

    from config_isolation import Isolation

    from pyeconomics.data import DataProvider
    from pyeconomics.data.registry import ProviderRegistry

# A paid source's first read warns its notice once, which its own tests hold
# (tests/data/test_paid_usage.py); these are about the order and the chain.
pytestmark = pytest.mark.filterwarnings(r"ignore:.*\[terms_notice\]")

#: The class a candidate of each tier names, in the order the tiers are tried.
CLASSES = {
    Tier.ORIGINATOR: LicenceClass.HOSTED_SAFE,
    Tier.AGGREGATOR: LicenceClass.LIBRARY_ONLY,
    Tier.VENDOR: LicenceClass.BYOK,
    Tier.PREMIUM: LicenceClass.PREMIUM_LOCAL,
}
ORDER = ("origin", "mirror", "seller", "terminal")
DATA = [100.0 + i for i in range(30)]
PAID = frozenset({LicenceClass.BYOK, LicenceClass.PREMIUM_LOCAL})


def concept(
    *candidates: Candidate | Derived,
    concept_id: str = "us.test.value",
    kind: UnitKind = UnitKind.INDEX_LEVEL,
    seasonal: SeasonalAdjustment = SeasonalAdjustment.NOT_APPLICABLE,
) -> Concept:
    return Concept(
        id=concept_id,
        title="A test concept",
        definition="A concept made for a test of the fallback tiers.",
        unit_kind=kind,
        frequency=ObservationFrequency.MONTHLY,
        seasonal_adjustment=seasonal,
        candidates=candidates,
    )


def source(
    name: str, tier: Tier, *, keyed: bool = True, answer: object = None
) -> type[DataProvider]:
    """A scripted provider of the class its tier names, serving the series ``name``."""
    licence = CLASSES[tier]
    frame = monthly(
        DATA,
        provider=name,
        series_id=name.upper(),
        terms=HOSTED_TERMS.with_overrides(licence=licence),
    )
    script = {name.upper(): frame if answer is None else answer}
    return scripted(name, script, licence=licence, keyed=keyed)  # type: ignore[arg-type]


def four_tiers() -> tuple[Concept, ProviderRegistry, dict[str, type[DataProvider]]]:
    """A concept with one keyed candidate at each tier, in order."""
    providers = {
        name: source(name, tier) for name, tier in zip(ORDER, Tier, strict=True)
    }
    candidates = tuple(
        Candidate(provider=name, series=name.upper(), tier=tier)
        for name, tier in zip(ORDER, Tier, strict=True)
    )
    return concept(*candidates), registry_of(*providers.values()), providers


def give_key(isolated: Isolation, provider: str) -> None:
    isolated.keyring.set_password("pyeconomics", provider, secrets.token_hex(16))


def asked(providers: dict[str, type[DataProvider]]) -> list[str]:
    """The providers that were sent a request."""
    return [name for name, provider in providers.items() if calls_of(provider)]


# --- the tiers ----------------------------------------------------------------


def test_the_tiers_are_declared_in_the_order_they_are_tried() -> None:
    assert [tier.value for tier in Tier] == [
        "originator",
        "aggregator",
        "vendor",
        "premium",
    ]
    assert [tier for tier in Tier if tier.paid] == [Tier.VENDOR, Tier.PREMIUM]
    assert checks.PAID_TIERS == {
        Tier.VENDOR: LicenceClass.BYOK,
        Tier.PREMIUM: LicenceClass.PREMIUM_LOCAL,
    }
    assert set(checks.PAID_TIERS) == {tier for tier in Tier if tier.paid}


def test_no_premium_candidate_ships_while_the_terminal_is_deferred() -> None:
    # Bloomberg is deferred (issue #444): the tier keeps its place, empty.
    tiers = {c.tier for found in catalog.concepts() for c in found.candidates}
    assert Tier.PREMIUM not in tiers
    assert Tier.VENDOR in tiers
    installed = registry.installed()
    classes = {installed.get(name).info.terms.licence for name in installed.ids()}
    assert LicenceClass.PREMIUM_LOCAL not in classes


# --- the order across four tiers ----------------------------------------------


def test_the_live_run_asks_no_paid_candidate() -> None:
    # The weekly run of 2026-12-28 asked Tiingo, whose key never reaches CI, and
    # failed (#594). This runs offline, so a new paid candidate fails here first.
    import test_live_concepts as live  # noqa: PLC0415 - the live suite's own list

    licences = {
        provider: registry.installed().provider_class(provider).info.terms.licence
        for concept in catalog.concepts()
        for candidate in concept.candidates
        if isinstance(candidate, Candidate)
        for provider in [candidate.provider]
    }
    paid = {provider for provider, licence in licences.items() if licence in PAID}
    assert paid, "the catalog names no paid candidate"
    assert {provider for _, provider in live.pairs()} == set(licences) - paid


@pytest.mark.parametrize("missing", range(4))
def test_a_missing_key_skips_to_the_next_tier(
    missing: int, isolated: Isolation
) -> None:
    found, world, providers = four_tiers()
    for name in ORDER[missing:]:
        give_key(isolated, name)
    result = resolve(found, registry=world)
    record = result.source
    assert record.provider == ORDER[missing]
    assert record.licence is CLASSES[list(Tier)[missing]]
    # The chain lists every tier tried, ending with the one that answered.
    assert record.fallback_chain == ORDER[: missing + 1]
    assert [(skip.provider, skip.reason) for skip in result.skipped] == [
        (name, "key_missing") for name in ORDER[:missing]
    ]
    assert [code for code in record.warnings if code.startswith("skipped_")] == [
        f"skipped_{name}_key_missing" for name in ORDER[:missing]
    ]
    assert asked(providers) == [ORDER[missing]]  # no key, no request


def test_no_key_at_any_tier_is_a_credential_error_naming_each() -> None:
    found, world, providers = four_tiers()
    with pytest.raises(CredentialError) as caught:
        resolve(found, registry=world)
    assert all(
        f"{name} {name.upper()}: key_missing" in str(caught.value) for name in ORDER
    )
    assert asked(providers) == []


def test_strict_stops_at_the_first_candidate(isolated: Isolation) -> None:
    found, world, providers = four_tiers()
    for name in ORDER[1:]:
        give_key(isolated, name)
    with pytest.raises(CredentialError, match="origin ORIGIN: key_missing") as caught:
        resolve(found, strict=True, registry=world)
    assert "mirror" not in str(caught.value)
    assert asked(providers) == []
    give_key(isolated, "origin")
    result = resolve(found, strict=True, registry=world)
    assert result.source.fallback_chain == ("origin",)
    assert result.skipped == ()
    assert asked(providers) == ["origin"]


def test_strict_never_falls_back_when_the_first_candidate_fails(
    isolated: Isolation,
) -> None:
    gone = source("origin", Tier.ORIGINATOR, answer=SeriesNotFoundError("origin", "X"))
    mirror = source("mirror", Tier.AGGREGATOR, keyed=False)
    seller = source("seller", Tier.VENDOR, keyed=False)
    give_key(isolated, "origin")
    found = concept(
        Candidate(provider="origin", series="ORIGIN"),
        Candidate(provider="mirror", series="MIRROR", tier=Tier.AGGREGATOR),
        Candidate(provider="seller", series="SELLER", tier=Tier.VENDOR),
    )
    world = registry_of(gone, mirror, seller)
    with pytest.raises(DataError, match="series_not_found"):
        resolve(found, strict=True, registry=world)
    assert (calls_of(mirror), calls_of(seller)) == ([], [])
    # Without strict the next tier answers, and the record says what was passed.
    record = resolve(found, registry=world).source
    assert record.fallback_chain == ("origin", "mirror")
    assert "skipped_origin_series_not_found" in record.warnings
    assert calls_of(seller) == []


# --- hosted mode --------------------------------------------------------------


@pytest.mark.parametrize("strict", [False, True])
def test_hosted_mode_tries_no_vendor_or_premium_candidate(
    strict: bool,  # noqa: FBT001 - the case's one parameter
    isolated: Isolation,
) -> None:
    gone = source("origin", Tier.ORIGINATOR, answer=SeriesNotFoundError("origin", "X"))
    rest = {
        name: source(name, tier)
        for name, tier in zip(ORDER[1:], list(Tier)[1:], strict=True)
    }
    found, _, _ = four_tiers()
    for name in ORDER:
        give_key(isolated, name)  # every key is present: only the mode refuses
    world = registry_of(gone, *rest.values())
    with pytest.raises(DataError) as caught:
        resolve(found, mode=Mode.HOSTED, strict=strict, registry=world)
    assert "origin ORIGIN: series_not_found" in str(caught.value)
    assert asked(rest) == []
    assert not ledger.path().exists()
    # Hosted mode lists the originator alone; library mode lists every tier.
    by_mode = candidates_by_mode(found, world)
    assert [info.provider for info in by_mode[Mode.HOSTED]] == ["origin"]
    assert [info.provider for info in by_mode[Mode.LIBRARY]] == list(ORDER)
    assert [info.tier for info in by_mode[Mode.LIBRARY]] == list(Tier)


@pytest.mark.parametrize("tier", [Tier.VENDOR, Tier.PREMIUM])
@pytest.mark.parametrize("strict", [False, True])
def test_hosted_mode_refuses_a_paid_tier_whatever_its_provider_declares(
    tier: Tier,
    strict: bool,  # noqa: FBT001 - the case's second parameter
) -> None:
    # A provider that calls itself hosted-safe, listed as a vendor or a premium
    # candidate: hosted mode goes by the tier too, so a wrong class cannot open it.
    sold = scripted("sold", {"S": monthly(DATA, provider="sold", series_id="S")})
    alone = concept(Candidate(provider="sold", series="S", tier=tier))
    world = registry_of(sold)
    with pytest.raises(LicenceError, match="no source hosted mode may serve"):
        resolve(alone, mode=Mode.HOSTED, strict=strict, registry=world)
    assert calls_of(sold) == []
    assert candidates_by_mode(alone, world)[Mode.HOSTED] == ()
    assert resolve(alone, registry=world).source.provider == "sold"


def test_hosted_mode_refuses_a_derived_candidate_of_a_paid_tier() -> None:
    part = scripted("part", {"P": monthly(DATA, provider="part", series_id="P")})
    parts = {
        "us.test.part": concept(
            Candidate(provider="part", series="P"), concept_id="us.test.part"
        )
    }
    ratio = concept(
        Derived(
            operands=(Operand("us.test.part"), Operand("us.test.part")),
            transform="ratio",
            tier=Tier.VENDOR,
        ),
        concept_id="us.test.ratio",
        kind=UnitKind.RATIO,
    )
    world = registry_of(part)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(catalog, "CONCEPTS", {**parts, ratio.id: ratio})
        with pytest.raises(LicenceError, match="no source hosted mode may serve"):
            resolve(ratio, mode=Mode.HOSTED, registry=world)
        assert calls_of(part) == []
        assert candidates_by_mode(ratio, world)[Mode.HOSTED] == ()
        assert len(resolve(ratio, registry=world).sources) == 2


# --- the rules registry.validate() reports ------------------------------------


def _pair(first: Tier, second: Tier) -> tuple[Concept, ProviderRegistry]:
    one, two = source("one", first, keyed=False), source("two", second, keyed=False)
    found = concept(
        Candidate(provider="one", series="ONE", tier=first),
        Candidate(provider="two", series="TWO", tier=second),
    )
    return found, registry_of(one, two)


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (later, earlier)
        for position, later in enumerate(Tier)
        for earlier in list(Tier)[:position]
    ],
)
def test_candidates_that_go_back_a_tier_are_reported(first: Tier, second: Tier) -> None:
    found, world = _pair(first, second)
    (problem,) = checks.problems(world, concepts={found.id: found})
    assert (problem.provider, problem.rule) == ("us.test.value", "tier-order")
    assert f"two:TWO is {second.value}, listed after {first.value};" in problem.detail


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (earlier, later)
        for position, earlier in enumerate(Tier)
        for later in list(Tier)[position:]
    ],
)
def test_candidates_in_tier_order_pass(first: Tier, second: Tier) -> None:
    found, world = _pair(first, second)
    assert checks.problems(world, concepts={found.id: found}) == []


def test_a_derived_candidate_keeps_the_order_too() -> None:
    part = concept(Candidate(provider="one", series="ONE"), concept_id="us.test.part")
    backwards = concept(
        Candidate(provider="two", series="TWO", tier=Tier.AGGREGATOR),
        Derived(
            operands=(Operand("us.test.part"), Operand("us.test.part")),
            transform="ratio",
        ),
        concept_id="us.test.ratio",
        kind=UnitKind.RATIO,
    )
    world = registry_of(
        source("one", Tier.ORIGINATOR, keyed=False),
        source("two", Tier.AGGREGATOR, keyed=False),
    )
    found = checks.problems(world, concepts={part.id: part, backwards.id: backwards})
    assert [(p.provider, p.rule) for p in found] == [("us.test.ratio", "tier-order")]
    assert "the derived candidate is originator, listed after aggregator;" in (
        found[0].detail
    )


@pytest.mark.parametrize(
    ("tier", "licence", "said"),
    [
        (Tier.VENDOR, LicenceClass.HOSTED_SAFE, "a vendor candidate names a byok"),
        (Tier.VENDOR, LicenceClass.PREMIUM_LOCAL, "a vendor candidate names a byok"),
        (Tier.PREMIUM, LicenceClass.BYOK, "a premium candidate names a premium-local"),
        (
            Tier.PREMIUM,
            LicenceClass.LIBRARY_ONLY,
            "a premium candidate names a premium",
        ),
        (Tier.ORIGINATOR, LicenceClass.BYOK, "a byok provider's candidate is vendor"),
        (Tier.AGGREGATOR, LicenceClass.BYOK, "a byok provider's candidate is vendor"),
        (
            Tier.AGGREGATOR,
            LicenceClass.PREMIUM_LOCAL,
            "a premium-local provider's candidate is premium",
        ),
    ],
)
def test_a_tier_and_a_licence_class_that_disagree_are_reported(
    tier: Tier, licence: LicenceClass, said: str
) -> None:
    one = scripted("one", {"ONE": monthly(DATA)}, licence=licence)
    found = concept(Candidate(provider="one", series="ONE", tier=tier))
    (problem,) = checks.problems(registry_of(one), concepts={found.id: found})
    assert (problem.provider, problem.rule) == ("us.test.value", "tier-class")
    assert said in problem.detail
    assert "one is " + licence.value in problem.detail


def test_validate_refuses_a_catalog_whose_candidates_go_back_a_tier(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    registry.validate()  # the shipped catalog keeps both rules
    assert {"tier-order", "tier-class"} <= set(checks.RULES)
    backwards = concept(
        Candidate(provider="fred", series="UNRATE", tier=Tier.AGGREGATOR),
        Candidate(provider="bls", series="LNS14000000"),
        Candidate(provider="tiingo", series="SPY", tier=Tier.AGGREGATOR),
        concept_id="us.toy.backwards",
        kind=UnitKind.RATE,
    )
    monkeypatch.setattr(
        checks, "CONCEPTS", {**catalog.CONCEPTS, backwards.id: backwards}
    )
    with pytest.raises(RegistryError) as caught:
        registry.validate()
    text = str(caught.value)
    assert (
        "us.toy.backwards: [tier-order] candidate bls:LNS14000000 is originator, "
        "listed after aggregator; candidates run originator, then aggregator, "
        "then vendor, then premium"
    ) in text
    assert (
        "us.toy.backwards: [tier-class] candidate tiingo:SPY is aggregator, but "
        "tiingo is byok: a byok provider's candidate is vendor"
    ) in text


# --- the chain a DataSource keeps ---------------------------------------------


def paid_providers() -> list[type[DataProvider]]:
    """Every registered paid provider: a vendor's key is planted for each."""
    installed = registry.installed()
    return [
        installed.provider_class(provider_id)
        for provider_id in installed.ids()
        if installed.provider_class(provider_id).info.terms.licence in PAID
    ]


def _first_series(provider: type[DataProvider]) -> str:
    """The series of a provider's first fetch case that is meant to succeed."""
    case = next(
        case
        for case in provider.cases
        if case.operation is Capability.FETCH and case.expect is None
    )
    argument = case.argument
    assert not isinstance(argument, str)
    return argument.series[0]


@contextlib.contextmanager
def planted_keys(*providers: type[DataProvider]) -> Generator[list[Canary]]:
    """Hold a canary key for every part of each provider's credential."""
    planted: list[Canary] = []
    with contextlib.ExitStack() as stack:
        for provider in providers:
            for part in provider.info.auth.part_names:
                key = canary(provider.info.id)
                planted.append(key)
                stack.enter_context(session_key(provider.info.id, key.held, part=part))
        yield planted


def _source_answers(call: object) -> FakeRaw:
    """The toy terminal answers; every other host has no such series."""
    host = urlsplit(call.url).hostname  # type: ignore[attr-defined]
    return FakeRaw(200, body()) if host == PREMIUM_HOST else FakeRaw(404, b"{}")


def _transport(pool: FakePool) -> HttpTransport:
    clock = FakeClock()
    return HttpTransport(
        pool=pool,
        clock=clock.monotonic,
        sleep=clock.sleep,
        jitter=lambda ceiling: ceiling,
    )


@pytest.mark.parametrize("paid", paid_providers(), ids=lambda paid: paid.info.id)
def test_the_chain_names_provider_ids_and_skip_reasons_only(
    paid: type[DataProvider],
) -> None:
    # Four tiers: an originator and an aggregator with no key, a registered paid
    # provider whose source has no such series, and the toy terminal, which answers.
    tier = Tier.VENDOR if paid.info.terms.licence is LicenceClass.BYOK else Tier.PREMIUM
    origin, mirror = (
        source("origin", Tier.ORIGINATOR),
        source("mirror", Tier.AGGREGATOR),
    )
    found = concept(
        Candidate(provider="origin", series="ORIGIN"),
        Candidate(provider="mirror", series="MIRROR", tier=Tier.AGGREGATOR),
        Candidate(provider=paid.info.id, series=_first_series(paid), tier=tier),
        Candidate(provider="toy_premium", series="TOYA", tier=Tier.PREMIUM),
        kind=UnitKind.COUNT,
        seasonal=SeasonalAdjustment.NOT_SEASONALLY_ADJUSTED,
    )
    world = registry_of(origin, mirror, paid, ToyPremium)
    pool = FakePool(*(_source_answers for _ in range(64)))
    with planted_keys(paid, ToyPremium) as planted:
        check = LeakCheck(Many(tuple(planted)))
        with check.logs(), check.warnings():
            result = resolve(found, registry=world, transport=_transport(pool))
            asked_before = len(pool.calls)
            with pytest.raises(DataError) as refused:
                resolve(
                    found, mode=Mode.HOSTED, registry=world, transport=_transport(pool)
                )
            assert len(pool.calls) == asked_before  # hosted mode asked no paid source
        check.exception(refused.value)
        for file in (ledger.path(), notices.path()):
            if file.exists():
                check.add(file.name, file.read_bytes())
    record = result.source
    chain = ("origin", "mirror", paid.info.id, "toy_premium")
    assert record.fallback_chain == chain
    skips = [code for code in record.warnings if code.startswith("skipped_")]
    assert skips[:2] == ["skipped_origin_key_missing", "skipped_mirror_key_missing"]
    # A code is ``skipped_<provider id>_<reason>`` and nothing more: no key, no
    # plan, no usage count and no URL has a place in it.
    reasons = "|".join(sorted(REASONS))
    assert len(skips) == len(chain) - 1
    assert re.fullmatch(rf"skipped_{paid.info.id}_({reasons})", skips[2])
    assert set(record.fallback_chain) <= set(world.ids())
    plans = {
        plan.name for provider in (paid, ToyPremium) for plan in provider.info.plans
    }
    assert not plans & set(record.fallback_chain)
    document = json.dumps(record.to_dict(), default=str)
    assert document.count("://") == 1  # the terms page, the one URL a record holds
    # The paid sources were asked on their own hosts, and hosted mode asked none.
    hosts = {urlsplit(call.url).hostname for call in pool.calls}
    assert hosts <= {*paid.info.hosts, PREMIUM_HOST}
    assert PREMIUM_HOST in hosts
    check.add("record", document)
    check.add("skips", json.dumps([skip.to_dict() for skip in result.skipped]))
    check.assert_clean()
