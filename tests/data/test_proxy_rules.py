# tests/data/test_proxy_rules.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""Which proxy a request takes, its credential and the ``proxy`` setting (issue #113).

The rules alone, with no socket: ``Proxies.read`` and ``for_host`` over the
variables, a proxy URL's checks and the credential's handling. The loopback
proxy that carries real requests is ``tests/providers/test_proxy_transport.py``.
"""

from __future__ import annotations

import base64
import secrets
from typing import TYPE_CHECKING

import pytest

from pyeconomics.data import ConfigError, Settings, configure, redaction, settings
from pyeconomics.data.config import reset
from pyeconomics.data.credentials import Secret
from pyeconomics.data.transport.proxy import (
    PROXY_VARIABLES,
    SETTING,
    Proxies,
    ProxyRoute,
    proxy_address,
    proxy_route,
)

if TYPE_CHECKING:
    from config_isolation import Home

USER = "analyst.desk"


def password() -> str:
    """A random proxy password: a credential, so never a fixed literal."""
    return secrets.token_hex(10)


def shown(error: BaseException) -> tuple[str, ...]:
    return (str(error), repr(error))


def holding(texts: tuple[str, ...], *values: str) -> list[str]:
    """The texts that hold any value: compare with ``[]``, never print a value."""
    return [text for text in texts if any(value in text for value in values)]


# --- a proxy's address ----------------------------------------------------------


@pytest.mark.parametrize(
    ("value", "address"),
    [
        ("proxy.corp.example:3128", "http://proxy.corp.example:3128"),
        ("http://proxy.corp.example:3128/", "http://proxy.corp.example:3128"),
        ("HTTPS://Proxy.Corp.Example", "https://proxy.corp.example"),
        ("proxy", "http://proxy"),
        ("10.1.2.3:8080", "http://10.1.2.3:8080"),
        ("http://[::1]:3128", "http://[::1]:3128"),
        ("  proxy:8080  ", "http://proxy:8080"),
    ],
)
def test_an_address_is_normalized(value: str, address: str) -> None:
    assert proxy_address(value) == address


@pytest.mark.parametrize(
    ("template", "problem"),
    [
        ("socks5://{host}:1080", "only http:// and https:// proxies"),
        ("socks5h://{host}:1080", "not SOCKS"),
        ("ftp://{host}", "only http:// and https://"),
        ("http://{host}:3128/path", "no path or query"),
        ("http://{host}:3128/?q=1", "no path or query"),
        ("http://{host}:3128/#part", "no path or query"),
        ("http://{host}:0", "no path or query"),
        ("http://{host}:99999", "no path or query"),
        ("http://{host}:port", "no path or query"),
        ("http://{host}_under:3128", "no path or query"),
        ("http://{host} space:3128", "no space or control character"),
        ("http://{host}\n:3128", "no space or control character"),
        ("http://", "no path or query"),
        ("", "no space or control character"),
    ],
)
def test_a_bad_address_is_refused_quoting_nothing(template: str, problem: str) -> None:
    host = f"proxy-{secrets.token_hex(6)}"
    value = template.format(host=host)
    with pytest.raises(ConfigError, match=problem) as refused:
        proxy_address(value, "HTTPS_PROXY")
    assert str(refused.value).startswith("HTTPS_PROXY ")
    assert holding(shown(refused.value), host) == []


def test_an_overlong_or_non_text_address_is_refused() -> None:
    with pytest.raises(ConfigError, match="no space or control character"):
        proxy_address("http://" + "a" * 2_050)
    with pytest.raises(ConfigError, match=r"^the proxy setting must be the address"):
        proxy_address(3128)


@pytest.mark.parametrize(
    "template",
    ["http://{user}:{password}@proxy:3128", "http://{password}@proxy:3128"],
)
def test_the_setting_refuses_user_information_quoting_none_of_it(
    template: str,
) -> None:
    secret = password()
    value = template.format(user=USER, password=secret)
    with pytest.raises(ConfigError, match="must not hold a user name or password"):
        proxy_address(value)
    with pytest.raises(
        ConfigError, match="must not hold a user name or password"
    ) as by:
        configure(proxy=value)
    assert holding((*shown(by.value), str(by.value.__cause__)), secret, USER) == []
    assert (
        by.value.__cause__ is None or holding(shown(by.value.__cause__), secret) == []
    )


def test_the_setting_is_read_from_its_variable_and_the_file(
    home: Home, monkeypatch: pytest.MonkeyPatch
) -> None:
    home.write_config('proxy = "proxy.corp.example:3128"\n')
    assert settings().proxy == "http://proxy.corp.example:3128"
    monkeypatch.setenv("PYECONOMICS_PROXY", "https://other.corp.example:8443")
    reset()  # settings are read once; read the variable afresh
    assert settings().proxy == "https://other.corp.example:8443"


def test_the_setting_in_the_file_refuses_user_information(home: Home) -> None:
    secret = password()
    home.write_config(f'proxy = "http://{USER}:{secret}@proxy:3128"\n')
    with pytest.raises(ConfigError, match="must not hold a user name") as refused:
        settings()
    assert holding(shown(refused.value), secret) == []


def test_the_setting_variable_refuses_user_information(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = password()
    monkeypatch.setenv("PYECONOMICS_PROXY", f"http://{USER}:{secret}@proxy:3128")
    with pytest.raises(ConfigError, match="must not hold a user name") as refused:
        settings()
    assert holding(shown(refused.value), secret) == []


def test_the_setting_defaults_to_none() -> None:
    assert settings().proxy is None


# --- a variable's credential ----------------------------------------------------


def test_a_variable_with_a_password_holds_a_secret() -> None:
    secret = password()
    route = proxy_route(f"http://{USER}:{secret}@proxy:3128", "HTTPS_PROXY")
    assert route.url == "http://proxy:3128"
    assert isinstance(route.credential, Secret)
    token = base64.b64encode(f"{USER}:{secret}".encode()).decode()
    assert route.headers() == {"Proxy-Authorization": f"Basic {token}"}
    assert repr(route) == "<proxy from HTTPS_PROXY with a credential>"
    assert holding((repr(route), repr(Proxies(route))), secret, token) == []


def test_the_password_is_registered_plain_and_encoded() -> None:
    secret = f"{secrets.token_hex(5)}/@:{secrets.token_hex(5)}"
    encoded = secret.replace("/", "%2F").replace("@", "%40").replace(":", "%3A")
    route = proxy_route(f"http://{USER}:{encoded}@proxy:3128", "ALL_PROXY")
    token = base64.b64encode(f"{USER}:{secret}".encode()).decode()
    assert route.headers() == {"Proxy-Authorization": f"Basic {token}"}
    scrubbed = redaction.scrub_text(f"before {secret} middle {encoded} after")
    assert scrubbed == f"before {redaction.MASK} middle {redaction.MASK} after"


def test_a_user_name_alone_is_the_secret() -> None:
    token = secrets.token_hex(12)
    route = proxy_route(f"http://{token}@proxy:3128", "HTTPS_PROXY")
    expected = base64.b64encode(f"{token}:".encode()).decode()
    assert route.headers() == {"Proxy-Authorization": f"Basic {expected}"}
    assert redaction.scrub_text(token) == redaction.MASK


@pytest.mark.parametrize(
    ("template", "problem"),
    [
        ("http://{user}:short@proxy:3128", "password shorter than 8"),
        ("http://tiny@proxy:3128", "user name shorter than 8"),
        ("http://{user}:{password}é@proxy:3128", "percent-encode it"),
    ],
)
def test_a_credential_that_cannot_be_kept_out_of_logs_is_refused(
    template: str, problem: str
) -> None:
    value = template.format(user=USER, password=password())
    with pytest.raises(ConfigError, match=problem) as refused:
        proxy_route(value, "HTTPS_PROXY")
    assert holding(shown(refused.value), USER) == []


def test_an_overlong_credential_is_refused() -> None:
    value = f"http://{USER}:{secrets.token_hex(400)}@proxy:3128"
    with pytest.raises(ConfigError, match="too long"):
        proxy_route(value, "HTTPS_PROXY")


def test_a_route_without_a_credential_sends_no_header() -> None:
    route = ProxyRoute("https://proxy:443", SETTING)
    assert (route.headers(), route.tls, repr(route)) == (
        {},
        True,
        "<proxy from the proxy setting>",
    )


# --- which variable wins -------------------------------------------------------


def test_https_wins_over_all() -> None:
    proxies = Proxies.read(None, {"https": "first:1", "all": "second:2"})
    assert proxies.route is not None
    assert (proxies.route.url, proxies.route.origin) == (
        "http://first:1",
        "HTTPS_PROXY",
    )


def test_all_is_read_without_https() -> None:
    proxies = Proxies.read("setting:3", {"all": "second:2", "http": "plain:4"})
    assert proxies.route is not None
    assert (proxies.route.url, proxies.route.origin) == ("http://second:2", "ALL_PROXY")


def test_the_setting_is_read_only_without_a_variable() -> None:
    proxies = Proxies.read("setting:3", {"http": "plain:4", "no": "example.org"})
    assert proxies.route is not None
    assert (proxies.route.url, proxies.route.origin) == ("http://setting:3", SETTING)
    assert proxies.no_proxy == "example.org"
    assert repr(proxies) == "<proxies: <proxy from the proxy setting>>"


def test_nothing_named_routes_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in PROXY_VARIABLES:
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.lower(), raising=False)
    proxies = Proxies.read()
    assert (proxies.route, repr(proxies)) == (None, "<proxies: none>")
    assert proxies.for_host("api.example.org") is None


def test_an_empty_variable_unsets_its_name(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HTTPS_PROXY", "")
    monkeypatch.setenv("ALL_PROXY", "proxy:3128")
    proxies = Proxies.read()
    assert proxies.route is not None
    assert proxies.route.origin == "ALL_PROXY"


@pytest.mark.parametrize(
    ("no_proxy", "host", "direct"),
    [
        ("example.org", "api.example.org", True),
        (".example.org", "api.example.org", True),
        ("api.example.org", "api.example.org", True),
        ("example.org", "example.com", False),
        ("other.example, example.org", "data.example.org", True),
        ("*", "anything.example.net", True),
        ("", "api.example.org", False),
    ],
)
def test_no_proxy_follows_the_standard_library(
    no_proxy: str,
    host: str,
    direct: bool,  # noqa: FBT001 - a parametrized flag
) -> None:
    route = ProxyRoute("http://proxy:3128", "HTTPS_PROXY")
    chosen = Proxies(route, no_proxy or None).for_host(host)
    assert (chosen is None) is direct


def test_the_setting_takes_none_given_explicitly() -> None:
    assert Settings(proxy=None).proxy is None
