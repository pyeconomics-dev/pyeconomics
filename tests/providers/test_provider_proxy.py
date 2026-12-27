# tests/providers/test_provider_proxy.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Every HTTPS provider reaches its source through a proxy (issue #113).

Each registered provider that sends through the HTTPS transport runs its first
success case through a loopback ``CONNECT`` proxy (``proxy_support``) to a TLS
source holding a certificate for every host the provider declares. The source
reads each request off the wire, takes the key back out (the transport attached
it), and answers from the case's cassette, so the provider builds, sends and
parses exactly what it does live. The result must equal the plain replay's, and
the proxy must have seen one ``CONNECT`` line per request and nothing more.

yfinance and openbb declare no host: each sends through its own session, never
this transport, so neither is here.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any
from urllib.parse import parse_qsl

import pytest
from fakes import FakeClock
from leakcheck import contact_canary
from provider_contract import load_cassette, replay, replay_key
from proxy_support import LOOPBACK, Authority, Proxy, Received, Source
from server_support import LOOPBACK_ONLY

from pyeconomics.data import AuthKind, TransportError, cache, config, registry
from pyeconomics.data.transport.base import Request, declared_hosts, request_key
from pyeconomics.data.transport.http import HttpTransport
from pyeconomics.data.transport.replay import ReplayTransport

if TYPE_CHECKING:
    from pathlib import Path

    from pyeconomics.data import DataProvider
    from pyeconomics.data.providers.base import Case
    from pyeconomics.data.transport.cassette import Cassette

pytestmark = [
    LOOPBACK_ONLY,
    pytest.mark.filterwarnings(r"ignore:.*\[terms_notice\]"),
]

PROVIDERS: tuple[type[DataProvider], ...] = tuple(
    type(registry.get(provider_id))
    for provider_id in registry.ids()
    if registry.get(provider_id).info.hosts
)


def first_success(provider: type[DataProvider]) -> Case:
    return next(
        case for case in provider.cases if case.expect is None and case.simulate is None
    )


class Replaying:
    """Answers each request read off the wire from a cassette."""

    def __init__(self, provider: type[DataProvider], cassette: Cassette) -> None:
        self.provider = provider.info.id
        self.replay = ReplayTransport([cassette])
        auth = provider.info.auth
        self.slots = {
            name
            for name in (auth.name, *(slot.name for slot in auth.alternates))
            if name
        }
        #: The request keys no recording answered (none holds a credential).
        self.misses: list[str] = []

    def request(self, received: Received) -> Request:
        """Rebuild the request a provider made: the wire's, without its key."""
        path, _, query = received.target.partition("?")
        params = tuple(
            (name, value)
            for name, value in parse_qsl(query, keep_blank_values=True)
            if name not in self.slots
        )
        body: Any = None
        form = False
        if received.body:
            try:
                body = json.loads(received.body)
            except ValueError:
                # The transport sends JSON or an HTML form, nothing else
                # (``Request(form=True)``, which Databento's endpoints read).
                fields = parse_qsl(
                    received.body.decode("ascii"),
                    keep_blank_values=True,
                    strict_parsing=True,
                )
                body, form = dict(fields), True
            if isinstance(body, dict):
                body = {k: v for k, v in body.items() if k not in self.slots}
        return Request(
            host=received.host,
            path=path,
            method=received.method,
            params=params,
            body=body,
            form=form,
        )

    def __call__(
        self, received: Received
    ) -> tuple[int, tuple[tuple[str, str], ...], bytes]:
        request = self.request(received)
        try:
            response = self.replay.answer(self.provider, request)
        except TransportError:
            self.misses.append(request_key(request))
            return 501, (), b""
        return response.status, response.headers, response.body


@pytest.mark.parametrize("provider", PROVIDERS, ids=lambda p: p.info.id)
def test_the_first_success_case_runs_through_a_proxy(
    provider: type[DataProvider],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    if provider.info.auth.kind is AuthKind.CONTACT:
        monkeypatch.setenv("PYECONOMICS_SEC_CONTACT", contact_canary().value)
        config.reset()
    case = first_success(provider)
    cassette = load_cassette(provider.info.id, case)
    key = replay_key(provider, case)
    with cache.bypass():
        plain = provider().run_case(
            case, key=key, transport=replay(provider.info.id, case)
        )

    hosts = sorted(declared_hosts(provider.info))
    authority = Authority(tmp_path)
    answer = Replaying(provider, cassette)
    clock = FakeClock()
    with (
        Source(authority.server_context(*hosts), answer) as source,
        Proxy(dict.fromkeys(hosts, source.port)) as proxy,
    ):
        monkeypatch.setenv("HTTPS_PROXY", f"http://{LOOPBACK}:{proxy.port}")
        transport = HttpTransport(
            clock=clock.monotonic,
            sleep=clock.sleep,
            now=lambda: cassette.recorded_on,
            jitter=lambda ceiling: ceiling,
            ssl_context=authority.client_context(),
            connect_timeout=5.0,
            read_timeout=5.0,
            max_attempts=1,
        )
        try:
            with cache.bypass():
                through = provider().run_case(case, key=key, transport=transport)
        finally:
            transport.close()

    assert answer.misses == []
    assert through == plain
    assert source.received, "no request reached the source"
    assert proxy.lines == [
        f"CONNECT {received.host}:443 HTTP/1.1" for received in source.received
    ]
    assert {received.host for received in source.received} <= set(hosts)
