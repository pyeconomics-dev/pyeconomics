# src/pyeconomics/data/transport/http.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""``HttpTransport``: the one place a request leaves the process (ADR-0011).

Every request in the project passes through :meth:`HttpTransport.send`. It is
the only code that opens a socket, reveals a key and builds a request URL, and
it is built so that nothing a provider or a caller passes can change where a
request goes or leak what it carries:

- **HTTPS only, allowlisted hosts.** The URL is ``https://`` plus a host the
  provider declared and a path built from validated segments. A redirect is
  followed only to ``https`` on the same allowlist, at most five times; anything
  else is refused. No input reaches the scheme or the host.
- **The key is attached here.** From the provider's authentication spec: a query
  parameter, a body field or a header, or the user's contact in the User-Agent.
  A header whose scheme is ``Basic`` carries the key as RFC 7617 credentials,
  the user name with no password, and that token is registered with redaction
  as the key is. The key chain supplies the key as a
  :class:`~pyeconomics.data.credentials.Secret`; it is revealed in this module
  only.
- **Bounded.** Connect and read timeouts, a per-provider response size cap that
  also bounds decompression, and at most five attempts.
- **Retried politely.** Connection errors, 429 and 5xx back off exponentially with
  full jitter, honouring ``Retry-After`` up to a cap; a request is never sent
  faster than the provider's declared limits (:mod:`.ratelimit`). After the last
  attempt the final response is returned; mapping its status to an error is
  :class:`~pyeconomics.data.providers.base.DataProvider`'s job.
- **Scrubbed errors.** A failure is caught, reduced to its type and a message
  scrubbed of keys and URL queries, and raised after the ``except`` block ends,
  so no exception carries the original as its context or cause.
- **Hosted mode.** It refuses a source hosted mode may not serve before it
  builds anything.
- **Through a proxy, by CONNECT only.** ``HTTPS_PROXY``, ``ALL_PROXY`` and
  ``NO_PROXY`` (or the ``proxy`` setting) choose a proxy per request
  (:mod:`.proxy`, issue #113). The request goes through urllib3's
  ``ProxyManager`` in a ``CONNECT`` tunnel, so TLS still ends at the source,
  whose certificate is checked as before, and the proxy sees only its host and
  port: never the path, a header or the key. The allowlist is checked on the
  target before the tunnel opens, and on every redirect; the proxy's own host is
  never added to it. The proxy's credential is a ``Proxy-Authorization`` header
  on the ``CONNECT`` request alone, built here from its
  :class:`~pyeconomics.data.credentials.Secret`; a proxy that answers 407 is a
  :class:`~pyeconomics.data.errors.CredentialError` naming the variable.
- **Never in a browser.** Under Pyodide a page may read another site only where
  that site allows it, and no proxy can be set, so :meth:`HttpTransport.send`
  refuses every request before it builds one
  (:class:`~pyeconomics.data.errors.BrowserFetchError`, issues #114 and #116).

urllib3 and truststore are imported when the first request needs them, never at
import, so the data layer imports without either (Pyodide has no truststore).
One connection pool serves the process's direct requests, and each transport
keeps a pool per proxy; a test passes a fake ``pool``, a fake ``clock`` and
``sleep``, a seeded ``jitter`` and, for a tunnel, an ``ssl_context`` that trusts
its own authority.
"""

from __future__ import annotations

import base64
import contextlib
import datetime as dt
import json
import logging
import re
import secrets
import sys
import threading
import time
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Final
from urllib.parse import quote, urlencode, urljoin, urlsplit

import pyeconomics
from pyeconomics.data import modes, quota, redaction
from pyeconomics.data.config import settings
from pyeconomics.data.credentials import has_key, resolve_key
from pyeconomics.data.errors import (
    BrowserFetchError,
    CredentialError,
    ResponseError,
    TransportError,
)
from pyeconomics.data.providers.base import (
    AuthKind,
    KeyPlacement,
    KeySlot,
    sends_key,
)
from pyeconomics.data.transport.base import (
    KEPT_HEADERS,
    Request,
    Response,
    check_host,
    declared_hosts,
    retry_after_seconds,
)
from pyeconomics.data.transport.proxy import Proxies
from pyeconomics.data.transport.ratelimit import DEFAULT_MAX_WAIT, RateLimiters

if TYPE_CHECKING:
    from collections.abc import Callable

    from pyeconomics.data.credentials import KeyArgument
    from pyeconomics.data.providers.base import ProviderInfo
    from pyeconomics.data.transport.proxy import ProxyRoute
    from pyeconomics.data.transport.ratelimit import ProviderLimiter

__all__ = ["MAX_ATTEMPTS", "HttpTransport", "user_agent"]

#: The most attempts one request gets.
MAX_ATTEMPTS: Final = 5
_REPOSITORY: Final = "https://github.com/pyeconomics-dev/pyeconomics"
_REDIRECT_STATUSES: Final = frozenset({301, 302, 303, 307, 308})
_SWITCH_TO_GET: Final = frozenset({301, 302, 303})
_CHUNK: Final = 64 * 1024
_HTTPS_PORT: Final = 443
_TOO_MANY: Final = 429
_SERVER_ERROR: Final = 500
_PROXY_AUTHENTICATION: Final = 407
#: The scheme of RFC 7617, compared without case.
_BASIC: Final = "basic"
#: How http.client reports a proxy's refusal of a CONNECT request.
_TUNNEL_STATUS: Final = re.compile(r"Tunnel connection failed: (\d{3})")
#: Whether this process runs in a browser, through Pyodide, where nothing is sent.
#: A constant so a test can exercise both ways.
_BROWSER: Final = sys.platform == "emscripten"

_logger = logging.getLogger(__name__)
_RANDOM: Final = secrets.SystemRandom()
_POOL_LOCK: Final = threading.Lock()
_SHARED_POOL: dict[str, Any] = {}


def user_agent(contact: str | None = None) -> str:
    """Return the User-Agent every request carries.

    ``pyeconomics/<version> (+https://github.com/pyeconomics-dev/pyeconomics)``,
    or, for a source that requires the user's contact, ``pyeconomics/<version>
    <contact>``: SEC EDGAR refuses a declared User-Agent that also carries a URL.
    """
    product = f"pyeconomics/{pyeconomics.__version__}"
    return f"{product} {contact}" if contact else f"{product} (+{_REPOSITORY})"


def _utc_now() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


def _full_jitter(ceiling: float) -> float:
    """Return a random wait between zero and ``ceiling`` seconds."""
    return _RANDOM.uniform(0.0, ceiling)


def _trust_context() -> Any:  # noqa: ANN401 - a truststore SSLContext
    """Return a TLS context on the operating system's trust store.

    Never reached under Emscripten, which has no truststore: there ``send``
    refuses before any pool is built.
    """
    import ssl  # noqa: PLC0415 - imported when first needed

    import truststore  # noqa: PLC0415 - not installed in Pyodide

    return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


def _shared_pool() -> Any:  # noqa: ANN401 - a urllib3 PoolManager
    """Return the process's one connection pool, building it on first use."""
    with _POOL_LOCK:
        pool = _SHARED_POOL.get("pool")
        if pool is None:
            import urllib3  # noqa: PLC0415 - imported when first needed

            pool = _SHARED_POOL["pool"] = urllib3.PoolManager(
                num_pools=16, maxsize=4, retries=False, ssl_context=_trust_context()
            )
        return pool


def _credential_header(info: ProviderInfo, scheme: str | None, revealed: str) -> str:
    """Return the value of the header a key goes in: bare, or after its scheme.

    ``Basic`` is RFC 7617's scheme, not a prefix: the key is the user name and
    the password is empty (Databento's convention), so the value is the base64
    of ``<key>:``. That token opens the account as the key does; it is
    registered with redaction before it is used, so no scrubber misses it.

    Raises
    ------
    CredentialError
        For a key with a colon, which a Basic user name cannot hold. The
        message never holds the key.
    """
    if scheme is None:
        return revealed
    if scheme.casefold() != _BASIC:
        return f"{scheme} {revealed}"
    if ":" in revealed:
        msg = (
            f"{info.id} takes its key as a user name, which holds no colon: "
            "check the key"
        )
        raise CredentialError(msg, provider=info.id)
    token = base64.b64encode(f"{revealed}:".encode()).decode("ascii")
    redaction.register(token)
    return f"Basic {token}"


def _tunnel_status(error: BaseException) -> int | None:
    """Return the status a proxy refused a ``CONNECT`` request with, if it did."""
    texts = (str(error), str(getattr(error, "original_error", "")))
    for text in texts:
        found = _TUNNEL_STATUS.search(text)
        if found:
            return int(found.group(1))
    return None


@dataclass(frozen=True, slots=True, repr=False)
class _Wire:
    """A request as it will leave the process; it may hold the key, so it is private."""

    method: str
    url: str
    headers: dict[str, str]
    payload: bytes | None
    keyed: bool = False

    def __repr__(self) -> str:
        """Show nothing of the URL or headers, which may carry the key."""
        return f"<wire request {self.method}>"


@dataclass(frozen=True, slots=True)
class _Outcome:
    """One attempt: a response, or a scrubbed failure and whether to try again."""

    response: Response | None = None
    failure: str = ""
    retryable: bool = False


class HttpTransport:
    """Sends requests over HTTPS with urllib3 (see the module docstring).

    Parameters
    ----------
    pool
        An object with urllib3's ``PoolManager.request`` for requests sent
        directly; the process's shared pool by default. Tests pass a fake. A
        request through a proxy goes through the transport's own
        ``ProxyManager`` instead.
    clock, sleep
        A monotonic clock and a sleep, for the rate limiter and the backoff.
    now
        The time to stamp on a response.
    jitter
        Maps a backoff ceiling to the wait; full jitter by default.
    max_attempts
        Attempts per request, at most :data:`MAX_ATTEMPTS`.
    max_retry_after
        The longest ``Retry-After`` honoured, in seconds; a longer one ends the
        retries and returns the response.
    backoff_base, backoff_cap
        Seconds: the first backoff ceiling, doubling per attempt up to the cap.
    max_redirects
        Redirects followed per attempt.
    connect_timeout, read_timeout
        Seconds.
    max_wait
        The longest rate-limit wait to sleep through before refusing.
    max_duration
        The longest, in seconds, one response body may take to arrive; a body
        that dribbles in slower is dropped and the request retried.
    ssl_context
        The TLS context of the connections made through a proxy, to the proxy
        (an ``https://`` one) and to the source inside the tunnel; the
        operating system's trust store by default. Tests pass one that trusts
        their own authority.

    The proxy variables and the ``proxy`` setting are read at each request, as
    curl and requests read them, so a change takes effect at the next one;
    what they name is parsed again only when they change.
    """

    def __init__(  # noqa: PLR0913 - every knob is for a test or an operator
        self,
        *,
        pool: Any = None,  # noqa: ANN401 - a urllib3 PoolManager or a fake
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
        now: Callable[[], dt.datetime] = _utc_now,
        jitter: Callable[[float], float] = _full_jitter,
        max_attempts: int = MAX_ATTEMPTS,
        max_retry_after: float = 60.0,
        backoff_base: float = 0.5,
        backoff_cap: float = 30.0,
        max_redirects: int = 5,
        connect_timeout: float = 10.0,
        read_timeout: float = 30.0,
        max_wait: float = DEFAULT_MAX_WAIT,
        max_duration: float = 120.0,
        ssl_context: Any = None,  # noqa: ANN401 - an ssl.SSLContext or truststore's
    ) -> None:
        self._pool_object = pool
        self._ssl_context = ssl_context
        self._lock = threading.Lock()
        self._proxy_choice: Proxies | None = None
        self._proxy_stamp: int | None = None
        self._proxy_pools: dict[str, Any] = {}
        self._clock = clock
        self._max_duration = max_duration
        self._sleep = sleep
        self._now = now
        self._jitter = jitter
        self._max_attempts = max(1, min(max_attempts, MAX_ATTEMPTS))
        self._max_retry_after = max_retry_after
        self._backoff_base = backoff_base
        self._backoff_cap = backoff_cap
        self._max_redirects = max_redirects
        self._connect_timeout = connect_timeout
        self._read_timeout = read_timeout
        self._limiters = RateLimiters(clock, max_wait=max_wait)

    # --- sending ---------------------------------------------------------------

    def send(
        self,
        info: ProviderInfo,
        request: Request,
        *,
        key: KeyArgument = None,
    ) -> Response:
        """Send one request on a provider's behalf and return the final answer.

        Returns
        -------
        Response
            The answer, of any HTTP status: after a retryable status
            (429, 5xx) it is the last attempt's.

        Raises
        ------
        BrowserFetchError
            Under Pyodide, before anything else: a browser cannot reach the
            sources.
        LicenceError
            In hosted mode, for a source hosted mode may not serve.
        OfflineError
            In offline mode, which sends no request.
        TransportError
            For a host off the allowlist, a refused redirect, a proxy that
            refuses the tunnel, or a connection that failed on every attempt.
        CredentialError
            If the provider needs a key or a contact and none is configured, or
            the proxy answers 407 to its credential.
        ConfigError
            If a proxy variable or the ``proxy`` setting names a proxy that
            cannot be used.
        RateLimitError
            If the provider's declared limit would make the request wait longer
            than the cap.
        ResponseError
            If the body exceeds the provider's size cap.
        """
        if _BROWSER:
            raise BrowserFetchError(info.id)
        modes.require_allowed(info.terms, provider=info.id)
        modes.require_online(provider=info.id)
        check_host(info, request)
        self._proxies()
        wire = self._wire(info, request, key)
        limiter = self._limiters.for_provider(info, quota.rate_limits(info))
        for attempt in range(1, self._max_attempts + 1):
            outcome = self._attempt(info, wire, limiter)
            last = attempt == self._max_attempts
            if outcome.response is None:
                if last or not outcome.retryable:
                    msg = f"{info.id} could not be reached: {outcome.failure}"
                    if attempt > 1:
                        msg += f" (after {attempt} attempts)"
                    raise TransportError(msg, provider=info.id)
                self._pause(info, attempt, None)
                continue
            response = outcome.response
            if not self._retryable(response.status) or last:
                return response
            advice = retry_after_seconds(
                response.header("retry-after"), response.retrieved_at
            )
            if advice is not None and advice > self._max_retry_after:
                return response
            self._pause(info, attempt, advice)
        msg = "unreachable: the last attempt returns or raises"  # pragma: no cover
        raise AssertionError(msg)  # pragma: no cover

    @staticmethod
    def _retryable(status: int) -> bool:
        return status == _TOO_MANY or status >= _SERVER_ERROR

    def _pause(self, info: ProviderInfo, attempt: int, advice: float | None) -> None:
        """Sleep before the next attempt: jittered backoff, or the advised wait."""
        ceiling = min(self._backoff_cap, self._backoff_base * 2 ** (attempt - 1))
        delay = max(self._jitter(ceiling), advice or 0.0)
        _logger.debug(
            "retrying %s in %.2f s (attempt %d failed)", info.id, delay, attempt
        )
        self._sleep(delay)

    # --- building the wire request -----------------------------------------------

    def _wire(self, info: ProviderInfo, request: Request, key: KeyArgument) -> _Wire:
        """Build the URL, headers and body, attaching the key or the contact."""
        params = list(request.params)
        headers = {
            "User-Agent": user_agent(self._contact(info)),
            "Accept-Encoding": "gzip",
        }
        headers.update(request.headers)
        body: Any = request.body
        keyed = sends_key(info, key)
        for slot, revealed in self._credentials(info, request, key) if keyed else ():
            name, scheme = slot.name, slot.scheme
            if slot.placement is KeyPlacement.QUERY:
                params.append((name, revealed))
            elif slot.placement is KeyPlacement.HEADER:
                headers[name] = _credential_header(info, scheme, revealed)
            elif body is None or isinstance(body, dict):  # the body placement
                body = {**(body or {}), name: revealed}
            else:
                msg = f"{info.id} sends its key in a body, which this request has not"
                raise CredentialError(msg, provider=info.id)
        url = f"https://{request.host}{request.path}"
        if params:
            url += "?" + urlencode(params, quote_via=quote)
        payload = None
        if body is not None and request.form:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            payload = urlencode(body, quote_via=quote).encode("ascii")
        elif body is not None:
            headers["Content-Type"] = "application/json"
            payload = json.dumps(body, separators=(",", ":")).encode("ascii")
        return _Wire(request.method, url, headers, payload, keyed)

    @staticmethod
    def _credentials(
        info: ProviderInfo, request: Request, key: KeyArgument
    ) -> list[tuple[KeySlot, str]]:
        """Return each slot a request's key goes in, with the key revealed.

        A one-part key goes where the request asks (``key_placement``); each
        part of a credential in parts goes in its own slot, an optional part
        only when the argument or the chain holds it.
        """
        auth = info.auth
        if not auth.parts:
            slot = auth.slot(request.key_placement)
            if slot is None:
                msg = (
                    f"{info.id} declares no {request.key_placement} placement "
                    "for its key"
                )
                raise CredentialError(msg, provider=info.id)
            revealed = resolve_key(info.id, key, aliases=auth.aliases).reveal()
            return [(slot, revealed)]
        given = key if isinstance(key, Mapping) else {}
        return [
            (
                part.slot,
                resolve_key(
                    info.id, key, part=part.name, aliases=part.aliases
                ).reveal(),
            )
            for part in auth.parts
            if part.required
            or given.get(part.name) is not None
            or has_key(info.id, part=part.name, aliases=part.aliases)
        ]

    def _contact(self, info: ProviderInfo) -> str | None:
        """Return the user's contact for a source that requires it."""
        if info.auth.kind is not AuthKind.CONTACT:
            return None
        contact = settings().sec_contact
        if contact is None:
            msg = (
                f"{info.id} requires your contact (a name and an email address) in "
                "its User-Agent; set PYECONOMICS_SEC_CONTACT or sec_contact in "
                "pyeconomics.toml"
            )
            raise CredentialError(msg, provider=info.id)
        return contact.get_secret_value()

    # --- one attempt ---------------------------------------------------------------

    def _timeout(self) -> Any:  # noqa: ANN401 - a urllib3 Timeout
        import urllib3  # noqa: PLC0415 - imported when first needed

        return urllib3.Timeout(connect=self._connect_timeout, read=self._read_timeout)

    def _pool(self) -> Any:  # noqa: ANN401 - a urllib3 PoolManager or a fake
        return self._pool_object if self._pool_object is not None else _shared_pool()

    def _proxies(self) -> Proxies:
        """Return which proxy each host goes through, as things stand now.

        The variables and the setting are read each time; they are parsed again,
        and the proxies' pools closed, only when they have changed. What is kept
        to tell is Python's salted hash of them, never the values, which may
        hold a credential.
        """
        from urllib.request import getproxies_environment  # noqa: PLC0415 - lazy

        found = getproxies_environment()
        setting = settings().proxy
        stamp = hash((tuple(sorted(found.items())), setting))
        stale: list[Any] = []
        with self._lock:
            choice = self._proxy_choice
            if choice is None or stamp != self._proxy_stamp:
                choice = Proxies.read(setting, found)
                stale = list(self._proxy_pools.values())
                self._proxy_pools.clear()
                self._proxy_choice, self._proxy_stamp = choice, stamp
        for pool in stale:
            pool.clear()
        return choice

    def _proxy_pool(self, route: ProxyRoute) -> Any:  # noqa: ANN401 - a ProxyManager
        """Return the pool that tunnels through a proxy, building it on first use.

        HTTPS requests through urllib3's ``ProxyManager`` always use ``CONNECT``
        (``use_forwarding_for_https`` stays off); the ``Proxy-Authorization``
        header goes on the ``CONNECT`` request alone.
        """
        with self._lock:
            pool = self._proxy_pools.get(route.url)
            if pool is None:
                import urllib3  # noqa: PLC0415 - imported when first needed

                context = self._ssl_context
                if context is None:
                    context = _trust_context()
                pool = self._proxy_pools[route.url] = urllib3.ProxyManager(
                    route.url,
                    num_pools=16,
                    maxsize=4,
                    retries=False,
                    ssl_context=context,
                    proxy_ssl_context=context if route.tls else None,
                    proxy_headers=route.headers(),
                    use_forwarding_for_https=False,
                )
            return pool

    def _attempt(
        self, info: ProviderInfo, wire: _Wire, limiter: ProviderLimiter
    ) -> _Outcome:
        """Send once, following allowlisted HTTPS redirects, and read the body.

        Every request on the wire, a redirect's included, takes a place in the
        provider's limit.
        """
        method, url, headers, payload = (
            wire.method,
            wire.url,
            wire.headers,
            wire.payload,
        )
        for _hop in range(self._max_redirects + 1):
            limiter.acquire(self._sleep, keyed=wire.keyed)
            raw, failure = self._open(info, method, url, headers, payload)
            if raw is None:
                return failure
            status = int(raw.status)
            location = raw.headers.get("location")
            if status in _REDIRECT_STATUSES and location and info.follow_redirects:
                self._discard(raw)
                url = self._follow(info, url, location)
                if status in _SWITCH_TO_GET:
                    method, payload = "GET", None
                    headers = {
                        name: value
                        for name, value in headers.items()
                        if name.casefold() != "content-type"
                    }
                continue
            return self._read(info, raw, status)
        msg = f"{info.id} redirected more than {self._max_redirects} times"
        raise TransportError(msg, provider=info.id)

    def _open(
        self,
        info: ProviderInfo,
        method: str,
        url: str,
        headers: dict[str, str],
        payload: bytes | None,
    ) -> tuple[Any, _Outcome]:
        """Issue the request, through the host's proxy if it has one.

        A failure comes back scrubbed, never raised here, but for a proxy that
        refuses the credential, which raises a ``CredentialError`` after the
        ``except`` block has ended.
        """
        import ssl  # noqa: PLC0415 - imported when first needed

        import urllib3  # noqa: PLC0415 - imported when first needed

        route = self._proxies().for_host(urlsplit(url).hostname or "")
        pool = self._pool() if route is None else self._proxy_pool(route)
        failure = ""
        retryable = False
        status: int | None = None
        try:
            raw = pool.request(
                method,
                url,
                body=payload,
                headers=headers,
                redirect=False,
                retries=False,
                preload_content=False,
                timeout=self._timeout(),
            )
        except (ssl.SSLError, urllib3.exceptions.SSLError) as error:
            failure = redaction.describe_exception(error)
        except (urllib3.exceptions.HTTPError, OSError) as error:
            failure, retryable = redaction.describe_exception(error), True
            if route is not None:
                status = _tunnel_status(error)
        except Exception as error:  # noqa: BLE001 - nothing else may carry the URL out
            failure = redaction.describe_exception(error)
        else:
            return raw, _Outcome()
        if route is None:
            return None, _Outcome(failure=failure, retryable=retryable)
        if status == _PROXY_AUTHENTICATION:
            msg = (
                f"the proxy {route.origin} names answered 407 (Proxy Authentication "
                f"Required) to the request for {info.id}: give its user name and "
                "password in the HTTPS_PROXY or ALL_PROXY variable's address, "
                "percent-encoded"
            )
            raise CredentialError(msg, provider=info.id)
        if status is not None:
            failure = (
                f"the proxy {route.origin} names refused to open a tunnel "
                f"(HTTP {status})"
            )
            retryable = status >= _SERVER_ERROR
        else:
            failure = f"through the proxy {route.origin} names: {failure}"
        return None, _Outcome(failure=failure, retryable=retryable)

    def _follow(self, info: ProviderInfo, current: str, location: str) -> str:
        """Resolve a redirect and refuse anything but HTTPS on the allowlist."""
        target = urljoin(current, location)
        parts = urlsplit(target)
        if parts.scheme != "https":
            msg = f"{info.id} was redirected to an address that is not HTTPS"
            raise TransportError(msg, provider=info.id)
        host = parts.hostname or ""
        if (
            parts.username is not None
            or parts.password is not None
            or parts.port not in {None, _HTTPS_PORT}
            or host not in declared_hosts(info)
        ):
            where = host or "an invalid host"
            msg = f"{info.id} was redirected to {where}, which is not a declared host"
            raise TransportError(msg, provider=info.id)
        return target

    @staticmethod
    def _discard(raw: Any, *, close: bool = False) -> None:  # noqa: ANN401
        """Release a response whose body is not wanted, or close an unread one."""
        with contextlib.suppress(Exception):
            raw.close() if close else raw.release_conn()

    def _read(self, info: ProviderInfo, raw: Any, status: int) -> _Outcome:  # noqa: ANN401
        """Read the body up to the provider's size cap and build the response."""
        cap = info.max_response_bytes
        declared = raw.headers.get("content-length")
        if declared is not None and declared.isdecimal() and int(declared) > cap:
            self._discard(raw, close=True)
            msg = f"{info.id} sent a response larger than {cap} bytes"
            raise ResponseError(msg, provider=info.id)
        chunks: list[bytes] = []
        total = 0
        failure = ""
        retryable = False
        oversize = slow = False
        deadline = self._clock() + self._max_duration
        try:
            for chunk in raw.stream(_CHUNK, decode_content=True):
                total += len(chunk)
                if total > cap:
                    oversize = True
                    break
                chunks.append(chunk)
                if self._clock() > deadline:
                    slow, retryable = True, True
                    failure = f"the response took longer than {self._max_duration:g} s"
                    break
        except Exception as error:  # noqa: BLE001 - scrubbed, then re-raised below
            failure = redaction.describe_exception(error)
            retryable = not _is_tls(error)
        finally:
            self._discard(raw, close=oversize or slow)
        if oversize:
            msg = f"{info.id} sent a response larger than {cap} bytes"
            raise ResponseError(msg, provider=info.id)
        if failure:
            return _Outcome(failure=failure, retryable=retryable)
        headers = tuple(
            (name, raw.headers[name]) for name in KEPT_HEADERS if name in raw.headers
        )
        response = Response(status, b"".join(chunks), self._now(), headers)
        _logger.debug("%s -> HTTP %d (%d bytes)", info.id, status, total)
        return _Outcome(response=response)

    def close(self) -> None:
        """Close this transport's own pools: the one it was given, its proxies'."""
        with self._lock:
            pools = [self._pool_object, *self._proxy_pools.values()]
            self._proxy_pools.clear()
        for pool in pools:
            if pool is not None and hasattr(pool, "clear"):
                pool.clear()


def _is_tls(error: BaseException) -> bool:
    import ssl  # noqa: PLC0415 - imported when first needed

    return isinstance(error, ssl.SSLError)
