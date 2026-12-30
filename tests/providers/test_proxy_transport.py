# tests/providers/test_proxy_transport.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""``HttpTransport`` through a proxy, on loopback (issue #113).

A real ``CONNECT`` proxy and a real TLS source run on 127.0.0.1
(``proxy_support``), so urllib3's ``ProxyManager`` does exactly what it does
behind a corporate proxy: the proxy sees one ``CONNECT host:443`` line, and TLS
ends at the source, whose certificate is checked for the provider's host.
"""

from __future__ import annotations

import base64
import secrets
import socket
import ssl
import threading
from collections import defaultdict
from typing import TYPE_CHECKING, Any

import pytest
from fakes import FIXED_NOW, FakeClock, FakePool, FakeRaw
from proxy_support import LOOPBACK, Authority, Proxy, Received, Source
from server_support import LOOPBACK_ONLY
from toys import ToyJson

from pyeconomics.data import ConfigError, CredentialError, TransportError, configure
from pyeconomics.data.transport.base import Request
from pyeconomics.data.transport.http import HttpTransport
from pyeconomics.surfaces.problems import problem_for

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

pytestmark = LOOPBACK_ONLY

INFO = ToyJson.info  # one host, the key in the query string
HOST = INFO.hosts[0]
REQUEST = Request(
    host=HOST, path="/v1/observations", params=(("series_id", "TOYRATE"),)
)
BODY = b'{"observations": []}'
KEY = secrets.token_hex(16)
USER = "analyst.desk"


def connect_line(host: str = HOST) -> str:
    return f"CONNECT {host}:443 HTTP/1.1"


def ok(_received: Received) -> tuple[int, tuple[tuple[str, str], ...], bytes]:
    return 200, (("Content-Type", "application/json"),), BODY


def basic(user: str, password: str) -> str:
    return "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()


def free_port() -> int:
    """A loopback port nothing listens on (bound, then released)."""
    with socket.create_server((LOOPBACK, 0)) as listener:
        return int(listener.getsockname()[1])


@pytest.fixture
def authority(tmp_path: Path) -> Authority:
    return Authority(tmp_path)


@pytest.fixture
def source(authority: Authority) -> Iterator[Source]:
    with Source(authority.server_context(HOST), ok) as running:
        yield running


def transport(authority: Authority, **options: Any) -> HttpTransport:
    clock = FakeClock()
    options.setdefault("max_attempts", 1)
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


def through(
    monkeypatch: pytest.MonkeyPatch, proxy: Proxy, *, name: str = "HTTPS_PROXY"
) -> None:
    monkeypatch.setenv(name, f"http://{LOOPBACK}:{proxy.port}")


def send(sender: HttpTransport, request: Request = REQUEST) -> Any:
    try:
        return sender.send(INFO, request, key=KEY)
    finally:
        sender.close()


# --- through the proxy ---------------------------------------------------------


def test_a_request_reaches_the_source_through_the_proxy(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    with Proxy({HOST: source.port}) as proxy:
        through(monkeypatch, proxy)
        response = send(transport(authority))
    assert (response.status, response.body) == (200, BODY)
    # The proxy saw the host and the port, and nothing of the path, query or key.
    assert proxy.lines == [connect_line()]
    [received] = source.received
    assert (received.method, received.host) == ("GET", HOST)
    assert received.target.startswith("/v1/observations?")
    assert "proxy-authorization" not in received.header_names


def test_the_credential_goes_to_the_proxy_alone(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    password = secrets.token_hex(12)
    with Proxy({HOST: source.port}, credential=basic(USER, password)) as proxy:
        monkeypatch.setenv(
            "HTTPS_PROXY", f"http://{USER}:{password}@{LOOPBACK}:{proxy.port}"
        )
        response = send(transport(authority))
    assert response.status == 200
    assert proxy.authorized == [True]
    assert "proxy-authorization" not in source.received[0].header_names


def test_a_percent_encoded_password_is_decoded_for_the_proxy(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    password = f"{secrets.token_hex(6)}@:/ {secrets.token_hex(6)}"
    encoded = "".join(
        char if char.isalnum() else f"%{ord(char):02X}" for char in password
    )
    with Proxy({HOST: source.port}, credential=basic(USER, password)) as proxy:
        monkeypatch.setenv(
            "HTTPS_PROXY", f"http://{USER}:{encoded}@{LOOPBACK}:{proxy.port}"
        )
        send(transport(authority))
    assert proxy.authorized == [True]


def test_all_proxy_is_read_when_https_proxy_is_not(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    with Proxy({HOST: source.port}) as proxy:
        through(monkeypatch, proxy, name="ALL_PROXY")
        send(transport(authority))
    assert proxy.lines == [connect_line()]


def test_the_lower_case_variable_is_read(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    with Proxy({HOST: source.port}) as proxy:
        through(monkeypatch, proxy, name="https_proxy")
        send(transport(authority))
    assert proxy.lines == [connect_line()]


def test_the_setting_names_a_proxy_when_no_variable_does(
    authority: Authority, source: Source
) -> None:
    with Proxy({HOST: source.port}) as proxy:
        configure(proxy=f"{LOOPBACK}:{proxy.port}")
        send(transport(authority))
    assert proxy.lines == [connect_line()]


def test_a_variable_wins_over_the_setting(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    with Proxy({HOST: source.port}) as proxy:
        configure(proxy=f"{LOOPBACK}:{free_port()}")
        through(monkeypatch, proxy)
        send(transport(authority))
    assert proxy.lines == [connect_line()]


def test_an_https_proxy_carries_tls_inside_tls(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    context = authority.server_context(LOOPBACK)
    with Proxy({HOST: source.port}, context=context) as proxy:
        monkeypatch.setenv("HTTPS_PROXY", f"https://{LOOPBACK}:{proxy.port}")
        response = send(transport(authority))
    assert response.status == 200
    assert proxy.lines == [connect_line()]


def test_one_thread_alone_uses_the_https_proxys_tls_connection(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    # OpenSSL allows one thread at a time on a connection. A relay with a thread
    # for each direction now and then closed a tunnel early (issue #531).
    users: defaultdict[ssl.SSLSocket, set[int]] = defaultdict(set)

    def watch(name: str) -> None:
        real = getattr(ssl.SSLSocket, name)

        def used(self: ssl.SSLSocket, *args: Any) -> Any:
            if self.server_side:
                users[self].add(threading.get_ident())
            return real(self, *args)

        monkeypatch.setattr(ssl.SSLSocket, name, used)

    watch("recv")
    watch("sendall")
    context = authority.server_context(LOOPBACK)
    with Proxy({HOST: source.port}, context=context) as proxy:
        monkeypatch.setenv("HTTPS_PROXY", f"https://{LOOPBACK}:{proxy.port}")
        response = send(transport(authority))
    assert response.status == 200
    # The proxy's connection and the source's, each with one thread.
    assert [len(threads) for threads in users.values()] == [1, 1]


def test_each_hop_of_a_redirect_goes_through_the_proxy(
    authority: Authority, monkeypatch: pytest.MonkeyPatch
) -> None:
    def moved(received: Received) -> tuple[int, tuple[tuple[str, str], ...], bytes]:
        if received.target.startswith("/v1/observations"):
            return 302, (("Location", f"https://{HOST}/v1/moved"),), b""
        return ok(received)

    with (
        Source(authority.server_context(HOST), moved) as source,
        Proxy({HOST: source.port}) as proxy,
    ):
        through(monkeypatch, proxy)
        response = send(transport(authority))
    assert (response.status, response.body) == (200, BODY)
    assert proxy.lines == [connect_line(), connect_line()]
    assert [seen.target for seen in source.received][1] == "/v1/moved"


# --- what goes around it --------------------------------------------------------


@pytest.mark.parametrize("no_proxy", ["toyjson.example.org", ".example.org", "*"])
def test_no_proxy_sends_directly(
    authority: Authority,
    source: Source,
    monkeypatch: pytest.MonkeyPatch,
    no_proxy: str,
) -> None:
    pool = FakePool(FakeRaw(200, BODY))
    with Proxy({HOST: source.port}) as proxy:
        through(monkeypatch, proxy)
        monkeypatch.setenv("NO_PROXY", no_proxy)
        response = send(transport(authority, pool=pool))
    assert response.body == BODY
    assert proxy.lines == []
    assert len(pool.calls) == 1


def test_no_proxy_applies_to_the_setting(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    pool = FakePool(FakeRaw(200, BODY))
    with Proxy({HOST: source.port}) as proxy:
        configure(proxy=f"{LOOPBACK}:{proxy.port}")
        monkeypatch.setenv("no_proxy", HOST)
        send(transport(authority, pool=pool))
    assert (proxy.lines, len(pool.calls)) == ([], 1)


def test_http_proxy_alone_routes_nothing(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    pool = FakePool(FakeRaw(200, BODY))
    with Proxy({HOST: source.port}) as proxy:
        through(monkeypatch, proxy, name="HTTP_PROXY")
        send(transport(authority, pool=pool))
    assert (proxy.lines, len(pool.calls)) == ([], 1)


# --- the allowlist still holds -------------------------------------------------


def test_another_host_is_refused_before_any_tunnel(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = "api.elsewhere.example.net"
    with Proxy({HOST: source.port, other: source.port}) as proxy:
        through(monkeypatch, proxy)
        with pytest.raises(TransportError, match="not a declared host"):
            send(transport(authority), Request(host=other, path="/v1/observations"))
    assert (proxy.lines, source.received) == ([], [])


def test_a_redirect_to_another_host_is_refused_through_the_proxy(
    authority: Authority, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = "api.elsewhere.example.net"

    def away(_received: Received) -> tuple[int, tuple[tuple[str, str], ...], bytes]:
        return 302, (("Location", f"https://{other}/v1/observations"),), b""

    with (
        Source(authority.server_context(HOST, other), away) as source,
        Proxy({HOST: source.port, other: source.port}) as proxy,
    ):
        through(monkeypatch, proxy)
        with pytest.raises(TransportError, match="not a declared host"):
            send(transport(authority))
    assert proxy.lines == [connect_line()]


def test_a_proxy_that_tunnels_elsewhere_fails_the_certificate_check(
    authority: Authority, monkeypatch: pytest.MonkeyPatch
) -> None:
    impostor = authority.server_context("api.elsewhere.example.net")
    with Source(impostor, ok) as source, Proxy({HOST: source.port}) as proxy:
        through(monkeypatch, proxy)
        with pytest.raises(TransportError, match="could not be reached"):
            send(transport(authority, max_attempts=3))
    assert source.received == []
    # A certificate failure is not retried.
    assert proxy.lines == [connect_line()]


# --- a proxy that refuses ------------------------------------------------------


def test_a_407_is_a_credential_error_naming_the_variable(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    password = secrets.token_hex(12)
    with Proxy({HOST: source.port}, credential=basic(USER, password)) as proxy:
        through(monkeypatch, proxy)
        with pytest.raises(CredentialError) as raised:
            send(transport(authority, max_attempts=3))
    assert "HTTPS_PROXY" in str(raised.value)
    assert "407" in str(raised.value)
    problem = problem_for(raised.value)
    assert problem.slug == "credential-unavailable"
    assert (proxy.lines, proxy.authorized) == ([connect_line()], [False])


def test_a_wrong_password_is_a_credential_error_that_quotes_nothing(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    wanted, given = secrets.token_hex(12), secrets.token_hex(12)
    with Proxy({HOST: source.port}, credential=basic(USER, wanted)) as proxy:
        monkeypatch.setenv(
            "HTTPS_PROXY", f"http://{USER}:{given}@{LOOPBACK}:{proxy.port}"
        )
        with pytest.raises(CredentialError) as raised:
            send(transport(authority))
    problem = problem_for(raised.value)
    shown = (str(raised.value), repr(raised.value), problem.detail, problem.title)
    assert problem.slug == "credential-unavailable"
    assert [text for text in shown if given in text or wanted in text] == []
    assert proxy.authorized == [False]


@pytest.mark.parametrize(("status", "attempts"), [(403, 1), (502, 3)])
def test_a_refused_tunnel_is_a_transport_error(
    authority: Authority,
    source: Source,
    monkeypatch: pytest.MonkeyPatch,
    status: int,
    attempts: int,
) -> None:
    with Proxy({HOST: source.port}, status=status) as proxy:
        through(monkeypatch, proxy)
        with pytest.raises(TransportError) as raised:
            send(transport(authority, max_attempts=3))
    assert f"refused to open a tunnel (HTTP {status})" in str(raised.value)
    assert "HTTPS_PROXY" in str(raised.value)
    assert proxy.lines == [connect_line()] * attempts
    assert source.received == []


def test_an_unreachable_proxy_is_retried_then_a_transport_error(
    authority: Authority, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("HTTPS_PROXY", f"http://{LOOPBACK}:{free_port()}")
    with pytest.raises(TransportError) as raised:
        send(transport(authority, max_attempts=2))
    assert "through the proxy HTTPS_PROXY names" in str(raised.value)
    assert "after 2 attempts" in str(raised.value)


def test_a_change_takes_effect_at_the_next_request(
    authority: Authority, source: Source, monkeypatch: pytest.MonkeyPatch
) -> None:
    pool = FakePool(FakeRaw(200, BODY), FakeRaw(200, BODY))
    sender = transport(authority, pool=pool)
    sender.send(INFO, REQUEST, key=KEY)
    with Proxy({HOST: source.port}) as proxy:
        through(monkeypatch, proxy)
        sender.send(INFO, REQUEST, key=KEY)
        monkeypatch.setenv("NO_PROXY", HOST)
        send(sender)
    assert (proxy.lines, len(pool.calls)) == ([connect_line()], 2)


def test_a_bad_variable_is_a_config_error_before_any_request(
    authority: Authority, monkeypatch: pytest.MonkeyPatch
) -> None:
    pool = FakePool()
    monkeypatch.setenv("HTTPS_PROXY", "socks5://127.0.0.1:1080")
    with pytest.raises(ConfigError, match="HTTPS_PROXY names a kind of proxy"):
        send(transport(authority, pool=pool))
    assert pool.calls == []


def test_a_proxy_pool_trusts_the_operating_system_by_default() -> None:
    import truststore  # noqa: PLC0415

    from pyeconomics.data.transport.proxy import ProxyRoute  # noqa: PLC0415

    sender = HttpTransport()
    route = ProxyRoute(f"https://{LOOPBACK}:3128", "HTTPS_PROXY")
    try:
        pool = sender._proxy_pool(route)  # noqa: SLF001 - no request is sent
        assert sender._proxy_pool(route) is pool  # noqa: SLF001 - built once
    finally:
        sender.close()
    assert isinstance(pool.connection_pool_kw["ssl_context"], truststore.SSLContext)
    assert pool.proxy_ssl_context is pool.connection_pool_kw["ssl_context"]
