# tests/providers/test_proxy_canary.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""A proxy password reaches no sink (issue #113; ADR-0011 decision 13).

A random password, with characters a URL must percent-encode, goes in
``HTTPS_PROXY``'s address and is never registered by the test: the transport must
hold it as a secret itself. Real requests then go through a loopback ``CONNECT``
proxy that checks it (``proxy_support``): a fetch the cache stores, a bound run
with its manifest and every export, a proxy that refuses the password with 407 and
one that cannot be reached. The logs of every logger (urllib3's own included), the
warnings, the exceptions with their tracebacks, the cache file and its listings,
the result's manifest and exports and the transport's ``repr`` are searched for
the password, its encoded forms and the Basic token built from it. A failing
assertion names the sinks, never the password.
"""

from __future__ import annotations

import base64
import datetime as dt
import json
import secrets
import socket
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import TYPE_CHECKING, Any
from urllib.parse import quote, quote_plus

import bound_support as bs
import pytest
from fakes import FIXED_NOW, FakeClock
from leakcheck import LeakCheck
from proxy_support import LOOPBACK, Authority, Proxy, Received, Source
from server_support import LOOPBACK_ONLY
from toys import JSON_HOST, ToyJson

from pyeconomics.core import UnitKind, run_model
from pyeconomics.data import (
    ObservationFrequency,
    Query,
    SeasonalAdjustment,
    bind_model,
    cache,
    catalog,
    settings,
)
from pyeconomics.data.catalog.definitions import Candidate, Concept
from pyeconomics.data.registry import ProviderRegistry
from pyeconomics.data.transport.http import HttpTransport

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

pytestmark = [LOOPBACK_ONLY, pytest.mark.usefixtures("wall")]

CONCEPT = "us.toy.proxy_rate"
USER = "analyst.desk"
SERIES = json.dumps(
    {
        "title": "Toy policy rate",
        "units": "Percent",
        "frequency": "monthly",
        "seasonal_adjustment": "NSA",
        "observations": [{"date": "2025-01-01", "value": "4.50"}],
    }
).encode()


@dataclass(frozen=True)
class ProxyPassword:
    """A random proxy password, never registered by the test."""

    value: str = field(repr=False)

    @property
    def token(self) -> str:
        """The Basic token a proxy is sent for it."""
        return base64.b64encode(f"{USER}:{self.value}".encode()).decode()

    def needles(self) -> tuple[str, ...]:
        """The password, the forms URL encoding gives it and its Basic token."""
        forms = (self.value, quote(self.value, safe=""), quote_plus(self.value))
        return tuple(dict.fromkeys((*forms, self.token)))


@pytest.fixture
def secret() -> ProxyPassword:
    return ProxyPassword(f"{secrets.token_hex(8)}@:/ %{secrets.token_hex(8)}")


@pytest.fixture
def authority(tmp_path: Path) -> Authority:
    return Authority(tmp_path)


@pytest.fixture
def source(authority: Authority) -> Iterator[Source]:
    def series(_received: Received) -> tuple[int, tuple[tuple[str, str], ...], bytes]:
        return 200, (("Content-Type", "application/json"),), SERIES

    with Source(authority.server_context(JSON_HOST), series) as running:
        yield running


@pytest.fixture(autouse=True)
def toy_concept(monkeypatch: pytest.MonkeyPatch) -> None:
    """Add a concept the keyed toy provider answers to the catalog, for the test."""
    concept = Concept(
        id=CONCEPT,
        title="A toy rate",
        definition="A rate a test fixture publishes with invented numbers.",
        unit_kind=UnitKind.RATE,
        frequency=ObservationFrequency.MONTHLY,
        seasonal_adjustment=SeasonalAdjustment.NOT_SEASONALLY_ADJUSTED,
        candidates=(Candidate(provider="toy_json", series="TOYRATE"),),
    )
    monkeypatch.setattr(catalog, "CONCEPTS", MappingProxyType({CONCEPT: concept}))


def plant(monkeypatch: pytest.MonkeyPatch, secret: ProxyPassword, port: int) -> None:
    encoded = quote(secret.value, safe="")
    monkeypatch.setenv("HTTPS_PROXY", f"http://{USER}:{encoded}@{LOOPBACK}:{port}")


def wire(authority: Authority, **options: Any) -> HttpTransport:
    clock = FakeClock()
    return HttpTransport(
        clock=clock.monotonic,
        sleep=clock.sleep,
        now=lambda: FIXED_NOW,
        jitter=lambda ceiling: ceiling,
        ssl_context=authority.client_context(),
        connect_timeout=5.0,
        read_timeout=5.0,
        **options,
    )


def add_cache_sinks(check: LeakCheck) -> None:
    """Every place the cache keeps or shows anything."""
    path = cache.info().path
    assert path.is_file()
    for suffix in ("", "-wal", "-shm"):
        side = path.with_name(path.name + suffix)
        if side.exists():
            check.add(f"cache:file{suffix}", side.read_bytes())
    check.add("cache:entries", repr(cache.entries()))
    check.add("cache:info", repr(cache.info()))


def test_a_fetch_and_a_bound_run_through_the_proxy_leave_no_trace(
    authority: Authority,
    source: Source,
    secret: ProxyPassword,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("TOY_JSON_API_KEY", secrets.token_hex(16))
    check = LeakCheck(secret)
    with Proxy({JSON_HOST: source.port}, credential=f"Basic {secret.token}") as proxy:
        plant(monkeypatch, secret, proxy.port)
        transport = wire(authority)
        fetched = check.run(
            lambda: ToyJson().fetch_with_origin(
                Query(series=("TOYRATE",)),
                key=secrets.token_hex(16),
                transport=transport,
            )
        )
        model = bs.bound_to(CONCEPT)
        with cache.bypass():
            bound = check.run(
                lambda: bind_model(
                    model,
                    as_of=dt.date(2025, 3, 31),
                    registry=ProviderRegistry.from_providers(ToyJson),
                    transport=transport,
                )
            )
        check.add("transport", repr(transport) + repr(transport._proxies()))  # noqa: SLF001
        transport.close()
    # Both went through the proxy, with the password it wanted.
    assert proxy.authorized == [True, True]
    assert fetched is not None
    assert bound is not None
    check.add("fetch", fetched.source().canonical_json())
    add_cache_sinks(check)
    check.bound(bound)
    result = run_model(model, bound)
    check.result(result, tmp_path)
    check.exports(result)
    check.add("settings", repr(settings()))
    check.assert_clean()
    assert {"cache:file", "manifest", "log:urllib3.connectionpool"} <= set(check.sinks)


def test_a_proxy_that_refuses_the_password_leaves_it_out_of_the_error(
    authority: Authority,
    source: Source,
    secret: ProxyPassword,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    check = LeakCheck(secret)
    wanted = f"Basic {base64.b64encode(b'someone:else-entirely').decode()}"
    with Proxy({JSON_HOST: source.port}, credential=wanted) as proxy:
        plant(monkeypatch, secret, proxy.port)
        transport = wire(authority)
        outcome = check.run(
            lambda: ToyJson().fetch(
                Query(series=("TOYRATE",)),
                key=secrets.token_hex(16),
                transport=transport,
            )
        )
        transport.close()
    assert outcome is None
    assert proxy.authorized == [False]
    assert "exception:CredentialError" in check.sinks
    check.assert_clean()


def test_an_unreachable_proxy_leaves_the_password_out_of_the_error(
    authority: Authority, secret: ProxyPassword, monkeypatch: pytest.MonkeyPatch
) -> None:
    with socket.create_server((LOOPBACK, 0)) as listener:
        port = int(listener.getsockname()[1])
    plant(monkeypatch, secret, port)
    check = LeakCheck(secret)
    transport = wire(authority, max_attempts=2)
    outcome = check.run(
        lambda: ToyJson().fetch(
            Query(series=("TOYRATE",)), key=secrets.token_hex(16), transport=transport
        )
    )
    transport.close()
    assert outcome is None
    assert "exception:TransportError" in check.sinks
    check.assert_clean()
