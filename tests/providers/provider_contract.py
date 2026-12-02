# tests/providers/provider_contract.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""The contract every data provider keeps, checked offline and, under ``-m live``, live.

``tests/providers/test_provider_contract.py`` parametrizes these checks over the toy
providers and every registered provider. Each check takes a provider class:

- :func:`check_registered`: the provider validates, alone in a registry;
- :func:`check_cases`: every declared capability has a success case and every
  case has a cassette; every provider has a 404 and a 429 error case, and a 401
  or 403 case when it needs a key or a contact; every provider that fetches has
  an ``empty_window`` case, which answers an empty frame (issue #131);
- :func:`check_success_case`: the recorded response parses into a valid result
  with units, frequency, seasonal adjustment, licence class, attribution, a
  retrieval time that is the cassette's ``recorded_on``, decimal rates, ``None``
  for missing values and, for a provider that keeps vintages, real-time periods;
- :func:`check_error_case`: an error cassette raises the taxonomy's error;
- :func:`check_foreign_hosts_refused`: the real transport refuses a foreign host
  and ``http://``, redirects included;
- :func:`check_rate_limits_hold`: on a fake clock, the declared limits hold;
- :func:`check_hosted_mode`: hosted mode refuses every class but hosted-safe and
  user-supplied before any request, whatever called it;
- :func:`check_synthesize`: a source not hosted-safe, or that forbids storage,
  has the ``synthesize`` hook the recorder needs;
- :func:`check_body_kinds`: every request names the kind of body it expects,
  and for each kind a maintenance page and a body of another type (synthetic,
  never recorded) are an outage (``TransportError``) before any parse hook
  runs, quoting nothing of the body (issues #163 and #430).

A live run (``uv run pytest -m live --force-enable-socket tests/providers``)
sends the same cases through the real transport and the maintainer's or CI's
keys; it skips the error cases only a replay can provoke (429 and 5xx, the
simulated ones). A replay sends a stand-in key (:func:`replay_key`), so a
source whose key is optional builds the keyed requests it recorded; a keyless
case runs with the key withheld, live and replayed alike.
"""

from __future__ import annotations

import datetime as dt
import math
import secrets
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

import pytest
from fakes import BANNED, FIXED_NOW, FakeClock, FakePool, FakeRaw

from pyeconomics.data import (
    DataProvider,
    LicenceClass,
    LicenceError,
    Mode,
    Query,
    RateLimitError,
    SearchHit,
    Series,
    SeriesMeta,
    SeriesNotFoundError,
    Table,
    TransportError,
    cache,
    configure,
    current_mode,
)
from pyeconomics.data.errors import CredentialError
from pyeconomics.data.providers.base import AuthKind, Capability, Case
from pyeconomics.data.records import Records
from pyeconomics.data.registry import ProviderRegistry
from pyeconomics.data.transport.base import BODY_KINDS, Request, Response, Transport
from pyeconomics.data.transport.cassette import Cassette
from pyeconomics.data.transport.http import HttpTransport
from pyeconomics.data.transport.ratelimit import ProviderLimiter
from pyeconomics.data.transport.replay import ReplayTransport
from pyeconomics.data.types import DECIMAL_KINDS

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pyeconomics.data.credentials import Secret
    from pyeconomics.data.providers.base import ProviderInfo

__all__ = [
    "CASSETTES",
    "EMPTY_WINDOW",
    "MAINTENANCE_PAGE",
    "RATE_BOUND",
    "WRONG_BODIES",
    "SpyTransport",
    "Substituting",
    "check_body_kinds",
    "check_cases",
    "check_error_case",
    "check_foreign_hosts_refused",
    "check_hosted_mode",
    "check_rate_limits_hold",
    "check_registered",
    "check_success_case",
    "check_synthesize",
    "live_key",
    "load_cassette",
    "replay",
    "replay_key",
]

#: Where every provider's cassettes live: ``CASSETTES / <provider> / <case>.json``.
CASSETTES: Final = Path(__file__).resolve().parent / "cassettes"
#: A rate or return beyond this is almost surely percent, not a decimal.
RATE_BOUND: Final = 2.0
#: A volatility's bound: an option's implied volatility reaches several hundred
#: percent near expiry (IBM's call chain held some above 2.0, read live through
#: Yahoo's session on 2026-12-02, #164), and a percent one is tens.
VOLATILITY_BOUND: Final = 10.0
#: A key long enough for the key chain, for sending through a fake pool.
_PLAIN_KEY: Final = "k" * 24
#: Errors only a replay can provoke: a live source is not made to fail on request.
_REPLAY_ONLY: Final = (RateLimitError, TransportError)
#: The case every fetching provider declares: a window outside its series'
#: observations, which answers an empty frame, never "not found" (issue #131).
EMPTY_WINDOW: Final = "empty_window"
#: A maintenance page in the shape FRED sent at HTTP 200 on 2026-10-21 (#163);
#: synthetic, as every body below is: a source is never made to fail.
MAINTENANCE_PAGE: Final = (
    b"<!DOCTYPE html>\n<html><head><title>Site Maintenance</title></head><body>"
    b"<p>This web site is currently undergoing proactive maintenance.</p>"
    b"</body></html>\n"
)
_CSV: Final = b"date,value\n2026-01-31,1.5\n"
_ZIPPED: Final = b"PK\x03\x04" + bytes(26)
#: For each kind, a body of another type: what Penn World Table's host sent
#: GitHub's runners in place of its workbook (#430), and its likes.
WRONG_BODIES: Final = {
    "json": _CSV,
    "csv": _ZIPPED,
    "zip": _CSV,
    "xlsx": _CSV,
    "xls": _CSV,
    "xml": b'{"data": []}',
    "html": _ZIPPED,
    "text": _ZIPPED,
}
#: Words of the bodies above that no error may repeat.
_BODY_WORDS: Final = ("Site Maintenance", "proactive", "2026-01-31", '"data"')
#: The hooks that read an answer; none may run on a body of the wrong kind.
_PARSE_HOOKS: Final = (
    "parse",
    "parse_records",
    "parse_search",
    "parse_describe",
    "parse_vintages",
)


class SpyTransport:
    """Wraps a transport and records the requests that reached it."""

    def __init__(self, inner: Transport) -> None:
        self.inner = inner
        self.sent: list[Request] = []

    def send(
        self,
        info: ProviderInfo,
        request: Request,
        *,
        key: str | Secret | None = None,
    ) -> Response:
        """Record the request, then send it through the wrapped transport."""
        self.sent.append(request)
        return self.inner.send(info, request, key=key)


class Substituting:
    """Answers the requests that expect one kind of body with another body.

    Every other request goes to the wrapped transport (a replay), so a case
    reaches the request under test as it would live.
    """

    def __init__(
        self, inner: Transport, kind: str, body: bytes, content_type: str
    ) -> None:
        self.inner = inner
        self.kind = kind
        self.body = body
        self.content_type = content_type
        self.substituted = 0

    def send(
        self,
        info: ProviderInfo,
        request: Request,
        *,
        key: str | Secret | None = None,
    ) -> Response:
        """Answer a request of the kind under test with the body; pass the rest."""
        if request.expects != self.kind:
            return self.inner.send(info, request, key=key)
        self.substituted += 1
        return Response(
            200, self.body, FIXED_NOW, (("content-type", self.content_type),)
        )


def cassette_path(provider_id: str, case: Case) -> Path:
    """Return the file a case's cassette is stored in."""
    return CASSETTES / provider_id / f"{case.name}.json"


def load_cassette(provider_id: str, case: Case) -> Cassette:
    """Read a case's cassette."""
    return Cassette.from_json(cassette_path(provider_id, case).read_bytes())


def replay(provider_id: str, case: Case) -> ReplayTransport:
    """Return a transport that replays a case's cassette."""
    return ReplayTransport([load_cassette(provider_id, case)])


def replay_key(provider: type[DataProvider], case: Case) -> str | None:
    """The key a replay sends: a stand-in for a keyed source, none for a keyless case.

    A replay never reads a key, but a source whose key is optional builds its
    keyed requests only when one is sent, as it was when recorded.
    """
    if case.keyless or provider.info.auth.kind is not AuthKind.KEY:
        return None
    return _PLAIN_KEY


def live_key(case: Case) -> str | None:
    """The key a live run sends: a random made-up one for an invalid-key case.

    Otherwise ``None``, so the key chain supplies the maintainer's or CI's.
    """
    return secrets.token_hex(16) if case.invalid_key else None


def _registry(provider: type[DataProvider]) -> ProviderRegistry:
    extra = provider.info.extra
    return ProviderRegistry.from_providers(
        provider, extras={extra: ()} if extra else None
    )


def check_registered(provider: type[DataProvider]) -> None:
    """The provider passes every validate() rule and can be fetched by id."""
    registry = _registry(provider)
    # The contract checks each provider in its own isolated registry.
    registry.validate(released={})
    assert registry.get(provider.info.id).info == provider.info


def _first(cases: Sequence[Case], capability: Capability) -> Case | None:
    return next(
        (c for c in cases if c.operation is capability and c.expect is None), None
    )


def check_cases(provider: type[DataProvider]) -> None:
    """Every capability and every required error has a case with a cassette."""
    info, cases = provider.info, provider.cases
    for capability in info.capabilities:
        if capability is not Capability.BULK:
            assert _first(cases, capability), f"no success case for {capability.value}"
    undeclared = [c.name for c in cases if c.operation not in info.capabilities]
    assert undeclared == [], f"cases for undeclared capabilities: {undeclared}"
    expected = {c.expect for c in cases if c.expect}
    required = {SeriesNotFoundError, RateLimitError}
    if info.auth.kind in {AuthKind.KEY, AuthKind.CONTACT}:
        required.add(CredentialError)
    assert required <= expected, (
        f"error cases needed: {sorted(e.__name__ for e in required - expected)}"
    )
    if Capability.FETCH in info.capabilities:
        empty = next((c for c in cases if c.name == EMPTY_WINDOW), None)
        assert empty is not None, f"no {EMPTY_WINDOW} case (issue #131)"
        assert empty.operation is Capability.FETCH
        assert empty.expect is None, f"{EMPTY_WINDOW} answers an empty frame"
        assert isinstance(empty.argument, Query)
        assert empty.argument.start or empty.argument.end, "it names a window"
    forged = [
        c.name
        for c in cases
        if c.simulate == 403 and info.auth.kind is not AuthKind.CONTACT
    ]
    assert forged == [], f"only a contact source simulates its 403: {forged}"
    names = [case.name for case in cases]
    assert len(set(names)) == len(names), "case names are unique"
    missing = [c.name for c in cases if not cassette_path(info.id, c).is_file()]
    assert missing == [], f"no cassette for {missing}"


def _check_decimals(
    unit_kind: object, scale: float, values: Sequence[float | None]
) -> None:
    if unit_kind not in DECIMAL_KINDS:
        return
    assert scale == 1.0, "a rate is a decimal with scale 1"
    present = [v for v in values if v is not None]
    assert all(math.isfinite(v) for v in present)
    bound = (
        1.0
        if str(unit_kind) == "probability"
        else VOLATILITY_BOUND
        if str(unit_kind) == "volatility"
        else RATE_BOUND
    )
    assert all(abs(v) <= bound for v in present), (
        f"a rate beyond {bound} is percent, not a decimal"
    )


def check_frame(
    provider: type[DataProvider],
    case: Case,
    frame: object,
    *,
    recorded_on: dt.datetime | None,
) -> None:
    """A fetched series or table is valid, labelled and in the right units."""
    info = provider.info
    assert isinstance(frame, Series | Table)
    meta = frame.meta
    assert meta.provider == info.id
    terms = meta.terms
    assert (terms.terms_url, terms.checked) == (
        info.terms.terms_url,
        info.terms.checked,
    )
    assert terms.attribution.strip()
    assert meta.retrieved_at is not None
    if recorded_on is not None:
        assert meta.retrieved_at == recorded_on
    if isinstance(frame, Series):
        _check_decimals(frame.meta.unit.kind, frame.meta.unit.scale, frame.values)
    else:
        for column, values in zip(frame.columns, frame.data, strict=True):
            _check_decimals(column.unit.kind, column.unit.scale, values)
            assert column.seasonal_adjustment is not None
    if meta.frequency.pandas_alias() is not None:
        assert len(frame.periods()) == len(frame)
    assert not any(
        isinstance(v, float) and math.isnan(v)
        for column in ([frame.values] if isinstance(frame, Series) else frame.data)
        for v in column
    ), "a missing value is None, never NaN"
    query = case.argument
    assert isinstance(query, Query)
    assert len(frame) <= query.max_observations
    if Capability.VINTAGES in info.capabilities and query.vintage == "all":
        assert frame.has_realtime, (
            "a source that keeps vintages returns real-time periods"
        )
    assert type(frame).from_json(frame.canonical_json()) == frame


def check_success_case(
    provider: type[DataProvider],
    case: Case,
    transport: Transport | None,
    *,
    recorded_on: dt.datetime | None = None,
    key: str | None = None,
) -> None:
    """Run a success case and check what comes back."""
    if provider.info.id == "yfinance":
        configure(enable_yfinance=True)
    instance = provider()
    result: Any = instance.run_case(case, key=key, transport=transport)
    if case.operation is Capability.RECORDS:
        assert isinstance(result, Records)
        assert result.provider == provider.info.id
        assert result.terms == provider.info.terms
        assert type(result).from_json(result.canonical_json()) == result
        assert isinstance(case.argument, Query)
        assert len(result.rows) <= case.argument.max_observations
    elif case.operation is Capability.FETCH:
        check_frame(provider, case, result, recorded_on=recorded_on)
        if case.name == EMPTY_WINDOW:
            # Issue #131: a window before or after a series' observations is an
            # empty frame with all its metadata, from every provider alike.
            assert len(result) == 0, f"{EMPTY_WINDOW} answered observations"
        terms = result.meta.terms
        if recorded_on is not None and (
            terms.licence is not LicenceClass.HOSTED_SAFE
            or terms.cache.value == "forbidden"
        ):
            assert load_cassette(provider.info.id, case).synthetic
    elif case.operation is Capability.SEARCH:
        assert result
        assert all(isinstance(hit, SearchHit) for hit in result)
    elif case.operation is Capability.DESCRIBE:
        assert isinstance(result, SeriesMeta)
        assert result.provider == provider.info.id
        assert result.retrieved_at is not None
        if recorded_on is not None:
            assert result.retrieved_at == recorded_on
    else:
        assert result == tuple(sorted(set(result)))
        assert all(isinstance(day, dt.date) for day in result)


def check_error_case(
    provider: type[DataProvider],
    case: Case,
    transport: Transport | None,
    *,
    key: str | None = None,
) -> None:
    """An error cassette raises the taxonomy's error, naming the provider."""
    assert case.expect is not None
    if provider.info.id == "yfinance":
        configure(enable_yfinance=True)
    with pytest.raises(case.expect) as caught:
        provider().run_case(case, key=key, transport=transport)
    assert caught.value.provider == provider.info.id
    assert str(caught.value)


def check_foreign_hosts_refused(provider: type[DataProvider]) -> None:
    """The real transport refuses a foreign host and ``http://``, even on a redirect."""
    info = provider.info
    if not info.hosts:
        return
    clock = FakeClock()

    def transport(pool: FakePool) -> HttpTransport:
        return HttpTransport(
            pool=pool, clock=clock.monotonic, sleep=clock.sleep, now=lambda: FIXED_NOW
        )

    foreign = FakePool(BANNED)
    with pytest.raises(TransportError):
        transport(foreign).send(
            info, Request(host="foreign.example.net", path="/v1/x"), key=_PLAIN_KEY
        )
    assert foreign.calls == []
    own = Request(host=info.hosts[0], path="/v1/x")
    if not info.follow_redirects:
        # A source that follows no redirect gets the redirect back, unfollowed.
        pool = FakePool(
            FakeRaw(302, headers={"Location": "http://x.example.net/"}), BANNED
        )
        assert transport(pool).send(info, own, key=_PLAIN_KEY).status == 302
        assert len(pool.calls) == 1
        return
    for target in (
        f"http://{info.hosts[0]}/v1/x",
        "https://foreign.example.net/v1/x",
        "https://user@" + info.hosts[0] + "/v1/x",
    ):
        pool = FakePool(FakeRaw(302, headers={"Location": target}), BANNED)
        with pytest.raises(TransportError):
            transport(pool).send(info, own, key=_PLAIN_KEY)
        assert len(pool.calls) == 1, "the redirect was not followed"


def check_rate_limits_hold(provider: type[DataProvider]) -> None:
    """On a fake clock, no window ever holds more requests than its limit."""
    info = provider.info
    if not info.rate_limits:
        return
    clock = FakeClock()
    limiter = ProviderLimiter(info.id, info.rate_limits, clock.monotonic)
    grants: list[float] = []
    biggest = max(limit.requests for limit in info.rate_limits)
    for _ in range(3 * biggest + 5):
        try:
            limiter.acquire(clock.sleep)
        except RateLimitError:
            break
        grants.append(clock.now)
    assert len(grants) > 1
    for limit in info.rate_limits:
        window = float(limit.window_seconds)
        for first, later in zip(grants, grants[limit.requests :], strict=False):
            assert later - first >= window - 1e-9, (
                f"more than {limit.requests} requests within a {limit.per}"
            )


def check_hosted_mode(provider: type[DataProvider]) -> None:
    """Hosted mode refuses all but hosted-safe and user-supplied, before a request."""
    case = next(
        (
            c
            for c in provider.cases
            if c.expect is None
            and c.operation in {Capability.FETCH, Capability.RECORDS}
        ),
        None,
    )
    assert case is not None, "a provider needs a fetch case"
    if provider.info.id == "yfinance":
        configure(enable_yfinance=True)
    instance = provider()
    build = (
        instance.build_records
        if case.operation is Capability.RECORDS
        else instance.build_requests
    )
    request = build(case.argument)[0]  # type: ignore[arg-type]
    key = replay_key(provider, case)
    configure(mode="hosted")
    assert current_mode() is Mode.HOSTED
    for licence in LicenceClass:
        info = replace(
            provider.info, terms=replace(provider.info.terms, licence=licence)
        )
        variant = type(f"As{licence.name.title()}", (provider,), {"info": info})
        spy = SpyTransport(replay(provider.info.id, case))
        if licence.hosted_allowed:
            try:
                variant().run_case(case, key=key, transport=spy)
            except LicenceError:
                # A series may carry its own class (the terms of one series); that
                # check follows the request, so the request was sent.
                assert spy.sent
            assert spy.sent, f"{licence.value} is allowed, so the request is sent"
            continue
        with pytest.raises(LicenceError) as refused:
            variant().run_case(case, key=key, transport=spy)
        assert spy.sent == [], f"{licence.value} reached the transport"
        assert licence.value in str(refused.value)
        assert info.terms.terms_url in str(refused.value)
        # Whatever called it: the transports refuse on their own too.
        with pytest.raises(LicenceError):
            replay(provider.info.id, case).send(info, request)
        with pytest.raises(LicenceError):
            HttpTransport(pool=FakePool(BANNED)).send(info, request, key=_PLAIN_KEY)


def check_synthesize(provider: type[DataProvider]) -> None:
    """A source the Recording rule makes synthetic has a ``synthesize`` hook."""
    terms = provider.info.terms
    if terms.licence is LicenceClass.HOSTED_SAFE and terms.cache.value != "forbidden":
        return
    assert provider.synthesize is not DataProvider.synthesize, (
        "a source that is not hosted-safe, or forbids storage, records synthetic "
        "values: implement synthesize()"
    )


def _blind(provider: type[DataProvider]) -> type[DataProvider]:
    """A copy of the provider whose every parse hook fails the test if it runs."""

    def reached(*_args: object, **_kwargs: object) -> None:
        msg = "a parse hook read a body of the wrong kind"
        raise AssertionError(msg)

    hooks: dict[str, Any] = dict.fromkeys(_PARSE_HOOKS, reached)
    return type(f"Blind{provider.__name__}", (provider,), hooks)


def check_body_kinds(provider: type[DataProvider]) -> None:
    """Every request names its body kind; another kind is an outage before parsing.

    Each success case replays with every request it sends recorded, and each
    must expect one of ``BODY_KINDS``. Then, for each kind those requests
    expect, the first case that sends one runs again with that request answered
    by a maintenance page and by a body of another type: each must raise
    ``TransportError`` (``upstream-unavailable``) before any parse hook runs,
    naming no word of the body. A source that serves HTML gets only the second:
    its maintenance page is the kind it expects, and its parse refuses it.
    """
    if provider.info.id == "yfinance":
        configure(enable_yfinance=True)
    kinds: dict[str, Case] = {}
    with cache.bypass():  # every run below must reach the transport
        for case in provider.cases:
            if case.expect is not None:
                continue
            spy = SpyTransport(replay(provider.info.id, case))
            provider().run_case(case, key=replay_key(provider, case), transport=spy)
            for request in spy.sent:
                assert request.expects in BODY_KINDS, (
                    f"{case.name} sends a request that names no body kind"
                )
                kinds.setdefault(request.expects, case)
        assert kinds, "no success case sent a request"
        blind = _blind(provider)
        for kind, case in kinds.items():
            bodies = [("a body of another type", WRONG_BODIES[kind], "text/plain")]
            if kind != "html":
                page = ("a maintenance page", MAINTENANCE_PAGE, "text/html")
                bodies.insert(0, page)
            for label, body, content_type in bodies:
                transport = Substituting(
                    replay(provider.info.id, case), kind, body, content_type
                )
                with pytest.raises(TransportError) as caught:
                    blind().run_case(
                        case, key=replay_key(provider, case), transport=transport
                    )
                assert transport.substituted == 1, f"{kind}: {label} was not sent"
                assert caught.value.provider == provider.info.id
                message = str(caught.value)
                assert not any(word in message for word in _BODY_WORDS), (
                    f"{kind}: the error repeats {label}"
                )
