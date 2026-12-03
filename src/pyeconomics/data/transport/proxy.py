# src/pyeconomics/data/transport/proxy.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""Proxies: which one a request goes through, and its credential (issue #113).

A user behind a corporate proxy names it the way other tools read it:

- ``HTTPS_PROXY`` names the proxy for HTTPS requests, and ``ALL_PROXY`` the
  proxy for every scheme, read when no HTTPS proxy is named. ``HTTP_PROXY``
  names the proxy for plain-HTTP requests, which pyeconomics never sends, so on
  its own it routes nothing (curl, requests and urllib do the same).
- ``NO_PROXY`` lists the hosts reached directly: names and domain suffixes
  separated by commas, a leading dot ignored, or ``*`` for every host.

Each variable is read in upper or lower case with the standard library's rules
(:func:`urllib.request.getproxies_environment`: the lower-case variable wins, an
empty one unsets the name, and a CGI script ignores ``HTTP_PROXY``), and
:func:`urllib.request.proxy_bypass_environment` applies ``NO_PROXY``. The
operating system's own proxy settings (the Windows registry, macOS's network
preferences) are not read. Where no variable names a proxy, the ``proxy``
setting may (``pyeconomics.toml`` or ``PYECONOMICS_PROXY``); it refuses a user
name or password, and ``NO_PROXY`` applies to it too.

A proxy URL is ``http://`` or ``https://`` with a host and an optional port; a
bare ``host:port`` reads as ``http://``. SOCKS is not supported. The user
information in a variable's URL is a credential: it becomes the Basic token of
the ``Proxy-Authorization`` header and is held as a
:class:`~pyeconomics.data.credentials.Secret` at once, and the password, as
written and decoded, is registered with :mod:`~pyeconomics.data.redaction`, so
no log record, message or export carries it. A password shorter than
:data:`~pyeconomics.data.redaction.MIN_SECRET_LENGTH` characters is refused,
because scrubbing a shorter one would mangle unrelated text. No message quotes
any part of a proxy URL: each names the variable or the setting.

The transport (:mod:`.http`) tunnels every request through the proxy with
``CONNECT``, so TLS still ends at the source and the proxy sees the host and the
port, never a path, a header or a key.

Examples
--------
>>> proxy_address("proxy.example.net:3128")
'http://proxy.example.net:3128'
>>> proxies = Proxies(ProxyRoute("http://proxy.example.net:3128", "HTTPS_PROXY"),
...                   no_proxy="example.org")
>>> proxies.for_host("api.example.org") is None
True
>>> proxies.for_host("api.example.com")
<proxy from HTTPS_PROXY>

"""

from __future__ import annotations

import base64
import ipaddress
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final
from urllib.parse import SplitResult, unquote, urlsplit

from pyeconomics.data import redaction
from pyeconomics.data.credentials.secret import MAX_KEY_LENGTH, Secret
from pyeconomics.data.errors import ConfigError

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = [
    "PROXY_SCHEMES",
    "PROXY_VARIABLES",
    "SETTING",
    "Proxies",
    "ProxyRoute",
    "proxy_address",
    "proxy_route",
]

#: The variables a proxy is read from, named in upper case; each is also read in
#: lower case, which wins.
PROXY_VARIABLES: Final = ("HTTPS_PROXY", "ALL_PROXY", "HTTP_PROXY", "NO_PROXY")
#: The proxy schemes the transport speaks: CONNECT over TCP, or over TLS.
PROXY_SCHEMES: Final = ("http", "https")
#: How a message names the ``proxy`` setting.
SETTING: Final = "the proxy setting"
#: The names an HTTPS request's proxy is read under, in order.
_HTTPS_NAMES: Final = ("https", "all")
#: A host name: labels of letters, digits and hyphens; one label is enough, as a
#: corporate proxy is often named ``proxy``.
_NAME: Final = re.compile(
    r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*"
)
_UNSAFE: Final = re.compile(r"[\x00-\x20\x7f]")
_MAX_URL: Final = 2_048
_ADDRESS: Final = (
    "must be the address of an http:// or https:// proxy: a host and an optional "
    "port, with no path or query"
)


def _refused(origin: str, problem: str) -> ConfigError:
    return ConfigError(f"{origin} {problem}")


def _host(name: str | None) -> bool:
    if not name:
        return False
    try:
        ipaddress.ip_address(name)
    except ValueError:
        return len(name) <= 253 and bool(_NAME.fullmatch(name))  # noqa: PLR2004 - DNS
    return True


def _split(value: object, origin: str) -> tuple[str, str | None, str | None]:
    """Return a proxy URL's address and its user name and password, as written.

    Raises
    ------
    ConfigError
        If the value is not the address of an http:// or https:// proxy; the
        message names ``origin`` and quotes nothing of the value.
    """
    if not isinstance(value, str):
        raise _refused(origin, _ADDRESS)
    text = value.strip()
    if not text or len(text) > _MAX_URL or _UNSAFE.search(text):
        raise _refused(origin, _ADDRESS + ", and no space or control character")
    if "://" not in text:
        text = f"http://{text}"
    # Raised outside the handler, so the refusal carries no context that
    # could quote the value.
    parts: SplitResult | None = None
    port: int | None = None
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError:
        parts = None
    if parts is None:
        raise _refused(origin, _ADDRESS)
    scheme = parts.scheme.lower()
    if scheme not in PROXY_SCHEMES:
        raise _refused(
            origin,
            "names a kind of proxy pyeconomics cannot use: only http:// and "
            "https:// proxies are supported, not SOCKS",
        )
    host = parts.hostname
    if (
        not _host(host)
        or parts.path not in {"", "/"}
        or parts.query
        or parts.fragment
        or port == 0
    ):
        raise _refused(origin, _ADDRESS)
    shown = f"[{host}]" if host and ":" in host else host
    address = f"{scheme}://{shown}" + ("" if port is None else f":{port}")
    return address, parts.username, parts.password


def proxy_address(value: object, origin: str = SETTING) -> str:
    """Check a proxy URL that holds no credential and return its address.

    The ``proxy`` setting is read through this: it names a proxy, never a user
    name or password, which come only from a variable (:func:`proxy_route`).

    Raises
    ------
    ConfigError
        If the value is not a proxy's address or holds user information; the
        message quotes nothing of it.
    """
    address, username, password = _split(value, origin)
    if username is not None or password is not None:
        raise _refused(
            origin,
            "must not hold a user name or password: give them in the "
            "HTTPS_PROXY or ALL_PROXY variable, which only the environment sets",
        )
    return address


@dataclass(frozen=True, slots=True, repr=False)
class ProxyRoute:
    """The proxy a request goes through.

    Parameters
    ----------
    url
        The proxy's address: ``http://`` or ``https://``, its host and its port,
        with no user information.
    origin
        Where it was named, for a message: a variable or :data:`SETTING`.
    credential
        The Basic token of the ``Proxy-Authorization`` header, when the
        variable's URL held a user name; never printed.
    """

    url: str
    origin: str
    credential: Secret | None = None

    def __repr__(self) -> str:
        """Name where the proxy came from, and nothing of its credential."""
        held = " with a credential" if self.credential is not None else ""
        return f"<proxy from {self.origin}{held}>"

    @property
    def tls(self) -> bool:
        """Whether the connection to the proxy itself is TLS (an https:// proxy)."""
        return self.url.startswith("https://")

    def headers(self) -> dict[str, str]:
        """Return the headers the ``CONNECT`` request carries, and only it.

        ``Proxy-Authorization: Basic <token>`` when the URL held a user name;
        nothing otherwise. The proxy sees this header; the source never does.
        """
        if self.credential is None:
            return {}
        return {"Proxy-Authorization": f"Basic {self.credential.reveal()}"}


def _credential(username: str | None, password: str | None, origin: str) -> Secret:
    """Hold a URL's user information as a Secret and register its password."""
    raw_user, raw_password = username or "", password
    if not (raw_user + (raw_password or "")).isascii():
        raise _refused(
            origin,
            "holds a user name or password with a character a URL cannot carry: "
            "percent-encode it",
        )
    user = unquote(raw_user)
    secret = user if raw_password is None else unquote(raw_password)
    raw_secret = raw_user if raw_password is None else raw_password
    what = "user name" if raw_password is None else "password"
    if len(secret) < redaction.MIN_SECRET_LENGTH:
        raise _refused(
            origin,
            f"holds a {what} shorter than {redaction.MIN_SECRET_LENGTH} "
            "characters, too short to keep out of logs: use a longer one",
        )
    pair = f"{user}:{unquote(raw_password or '')}".encode()
    token = base64.b64encode(pair).decode("ascii")
    if len(token) > MAX_KEY_LENGTH:
        raise _refused(origin, "holds a user name and password that are too long")
    held = Secret("proxy", token)
    redaction.register(secret)
    if raw_secret != secret:
        redaction.register(raw_secret)
    return held


def proxy_route(value: str, origin: str) -> ProxyRoute:
    """Read a proxy URL from a variable: its address, and its credential if any.

    The user information becomes a :class:`~pyeconomics.data.credentials.Secret`
    before this returns, and its password is registered with redaction.

    Raises
    ------
    ConfigError
        If the value is not a proxy's address, or its password cannot be kept
        out of logs; the message names ``origin`` and quotes nothing of it.
    """
    address, username, password = _split(value, origin)
    credential = None
    if username is not None or password is not None:
        credential = _credential(username, password, origin)
    return ProxyRoute(address, origin, credential)


@dataclass(frozen=True, slots=True, repr=False)
class Proxies:
    """Which proxy, if any, each host's requests go through.

    Parameters
    ----------
    route
        The proxy for HTTPS requests, or ``None`` to send every request directly.
    no_proxy
        ``NO_PROXY``'s value: the hosts reached directly.
    """

    route: ProxyRoute | None = None
    no_proxy: str | None = None

    def __repr__(self) -> str:
        """Name the route, and nothing of its credential."""
        return f"<proxies: {self.route!r}>" if self.route else "<proxies: none>"

    @classmethod
    def read(
        cls, setting: str | None = None, found: Mapping[str, str] | None = None
    ) -> Proxies:
        """Read the proxy variables now; ``setting`` names a proxy when none does.

        Parameters
        ----------
        setting
            The ``proxy`` setting's address, used only when no variable names a
            proxy.
        found
            The variables as :func:`urllib.request.getproxies_environment`
            returns them (``{"https": ..., "no": ...}``), when already read.

        Raises
        ------
        ConfigError
            If the proxy a variable or the setting names cannot be used.
        """
        if found is None:
            from urllib.request import getproxies_environment  # noqa: PLC0415

            found = getproxies_environment()
        route: ProxyRoute | None = None
        for name in _HTTPS_NAMES:
            value = found.get(name)
            if value:
                route = proxy_route(value, f"{name.upper()}_PROXY")
                break
        if route is None and setting is not None:
            route = ProxyRoute(proxy_address(setting), SETTING)
        return cls(route, found.get("no") or None)

    def for_host(self, host: str) -> ProxyRoute | None:
        """Return the proxy a request to ``host`` goes through, or ``None``."""
        import urllib.request  # noqa: PLC0415 - lazy

        if self.route is None:
            return None
        # Public since Python 2 but missing from typeshed's stubs.
        bypass = urllib.request.proxy_bypass_environment  # type: ignore[attr-defined] # ty: ignore[missing-attribute]
        if self.no_proxy and bypass(host, {"no": self.no_proxy}):
            return None
        return self.route
