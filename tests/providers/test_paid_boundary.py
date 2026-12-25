# tests/providers/test_paid_boundary.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The paid sources' boundary (ADR-0014 decisions 4 and 9; Phase 6 Step 8).

Hosted mode refuses a ``byok`` or ``premium-local`` source before any request,
through the provider gate, the resolver and the snapshot set; and every paid
provider, the registered ones and the toys, reaches only the hosts it declares,
never a pyeconomics host, and no key it is given reaches a log, a warning, an
error or a file.
"""

from __future__ import annotations

import contextlib
import functools
import re
import socket
from dataclasses import replace
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

import pytest
from fakes import FakeClock, FakePool, FakeRaw
from leakcheck import LeakCheck, Many, canary
from paid_toys import ToyByok, ToyPremium
from stubs import Scripted
from toys import ToyJson

from pyeconomics.core import UnitKind
from pyeconomics.core.provenance import LicenceClass
from pyeconomics.data import (
    LicenceError,
    ObservationFrequency,
    Query,
    SeasonalAdjustment,
    cache,
    configure,
    registry,
    session_key,
)
from pyeconomics.data.catalog.definitions import Candidate, Concept, Tier
from pyeconomics.data.modes import Mode
from pyeconomics.data.providers.base import Access
from pyeconomics.data.registry import ProviderRegistry
from pyeconomics.data.resolver import resolve
from pyeconomics.data.snapshots import set as snapshot_set_module
from pyeconomics.data.transport.http import HttpTransport
from pyeconomics.data.usage import ledger, notices

if TYPE_CHECKING:
    from collections.abc import Generator

    from pyeconomics.data import DataProvider

PAID: frozenset[LicenceClass] = frozenset(
    {LicenceClass.BYOK, LicenceClass.PREMIUM_LOCAL}
)
#: A pyeconomics host: the site, the API and the service's Cloud Run origins.
PYECONOMICS_HOST = re.compile(r"(^|\.)pyeconomics\.dev$|\.run\.app$")
TOYS: tuple[type[DataProvider], ...] = (ToyByok, ToyPremium)


def paid_providers() -> list[type[DataProvider]]:
    """Every registered paid provider, then the toys."""
    installed = registry.installed()
    registered = [
        installed.provider_class(provider_id)
        for provider_id in installed.ids()
        if installed.provider_class(provider_id).info.terms.licence in PAID
    ]
    return [*registered, *TOYS]


PAID_CANDIDATES = (
    Candidate(provider="toy_byok", series="TOYA"),
    Candidate(provider="toy_premium", series="TOYA"),
)


def toy_concept(
    concept_id: str = "us.toy.paid_value", *candidates: Candidate
) -> Concept:
    """A concept the toys serve: the paid ones as originators by default."""
    return Concept(
        id=concept_id,
        title="A toy value",
        definition="A toy concept written to test the paid sources' boundary.",
        unit_kind=UnitKind.COUNT,
        frequency=ObservationFrequency.MONTHLY,
        seasonal_adjustment=SeasonalAdjustment.NOT_SEASONALLY_ADJUSTED,
        candidates=candidates or PAID_CANDIDATES,
    )


# --- (1) hosted mode refuses before any request -----------------------------------


@pytest.mark.parametrize("provider", TOYS)
def test_the_provider_gate_refuses_a_paid_source_in_hosted_mode(
    provider: type[DataProvider],
) -> None:
    configure(mode="hosted")
    sent = Scripted()
    with pytest.raises(LicenceError, match=provider.info.terms.licence.value):
        provider().fetch(Query(series=("TOYA",)), transport=sent)
    assert sent.sent == []
    assert not ledger.path().exists()
    assert not notices.path().exists()
    assert not cache.path().exists()


def test_the_resolver_refuses_the_paid_candidates_in_hosted_mode() -> None:
    world = ProviderRegistry.from_providers(ToyByok, ToyPremium)
    sent = Scripted()
    with pytest.raises(LicenceError) as caught:
        resolve(toy_concept(), mode=Mode.HOSTED, registry=world, transport=sent)
    text = str(caught.value)
    assert "byok" in text
    assert "premium-local" in text
    assert sent.sent == []
    assert not ledger.path().exists()


def test_the_snapshot_set_never_holds_a_paid_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    paid = toy_concept()
    mixed = toy_concept(
        "us.toy.mixed_value",
        Candidate(provider="toy_json", series="TOYA"),
        *(replace(candidate, tier=Tier.PREMIUM) for candidate in PAID_CANDIDATES),
    )
    concepts = {concept.id: concept for concept in (paid, mixed)}
    stand_in = SimpleNamespace(
        concepts=lambda: tuple(concepts.values()), get=concepts.__getitem__
    )
    monkeypatch.setattr(snapshot_set_module, "catalog", stand_in)
    world = ProviderRegistry.from_providers(ToyByok, ToyPremium, ToyJson)
    found = snapshot_set_module.snapshot_set(registry=world, models=())
    # The hosted-safe originator is kept; neither paid source, as an originator
    # or a premium candidate, is.
    assert [(entry.provider, entry.concepts) for entry in found.entries] == [
        ("toy_json", ("us.toy.mixed_value",))
    ]


# --- (2) a paid source reaches only its own hosts ---------------------------------


@pytest.fixture
def dns_guard(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Refuse and record any name lookup or connection outside the fake pool."""
    tried: list[str] = []

    def refuse(host: object, *_: Any, **__: Any) -> Any:
        name = host[0] if isinstance(host, tuple) else host
        tried.append(str(name))
        msg = "the test's socket guard refuses every connection"
        raise OSError(msg)

    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    return tried


def _transport(pool: FakePool) -> HttpTransport:
    clock = FakeClock()
    return HttpTransport(
        pool=pool,
        clock=clock.monotonic,
        sleep=clock.sleep,
        jitter=lambda ceiling: ceiling,
    )


@contextlib.contextmanager
def planted_keys(provider: type[DataProvider]) -> Generator[tuple[Any, ...]]:
    """Hold a canary key, or one per part, for the provider in this session."""
    names = provider.info.auth.part_names
    planted = tuple(canary(provider.info.id) for _ in names)
    with contextlib.ExitStack() as stack:
        for name, key in zip(names, planted, strict=True):
            stack.enter_context(session_key(provider.info.id, key.held, part=name))
        yield planted


@pytest.mark.parametrize(
    "provider", paid_providers(), ids=lambda provider: provider.info.id
)
def test_a_paid_provider_reaches_only_its_hosts_and_leaks_no_key(
    provider: type[DataProvider], dns_guard: list[str]
) -> None:
    def not_found(call: object) -> FakeRaw:
        return FakeRaw(404, b"{}")

    pool = FakePool(*(not_found for _ in range(64)))
    transport = _transport(pool)
    with planted_keys(provider) as planted:
        check = LeakCheck(Many(planted))
        for case in provider.cases:
            if case.simulate is not None or case.invalid_key:
                continue
            check.run(functools.partial(provider().run_case, case, transport=transport))
        for file in (ledger.path(), notices.path(), cache.path()):
            if file.exists():
                check.add(file.name, file.read_bytes())
    if provider.info.access is Access.SESSION:
        # A session's client sends for itself: this transport carries nothing for
        # it, not even refused. What OpenBB is given and what comes back is in
        # tests/integrations/test_openbb_bridge.py.
        assert provider.info.hosts == ()
        assert pool.calls == []
    else:
        assert pool.calls, f"{provider.info.id} sent no request"
    hosts = {urlsplit(call.url).hostname or "" for call in pool.calls}
    assert hosts <= set(provider.info.hosts)
    assert not [host for host in hosts if PYECONOMICS_HOST.search(host)]
    assert dns_guard == []
    check.assert_clean()


def test_the_pyeconomics_host_pattern_matches_the_service_s_hosts() -> None:
    for host in ("pyeconomics.dev", "api.pyeconomics.dev", "x-123-uc.a.run.app"):
        assert PYECONOMICS_HOST.search(host)
    for host in ("api.toybyok.example.org", "notpyeconomics.dev.example.org"):
        assert not PYECONOMICS_HOST.search(host)
