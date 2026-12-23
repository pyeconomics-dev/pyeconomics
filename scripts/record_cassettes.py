# scripts/record_cassettes.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Record a provider's cassettes live: a deliberate, local act (the Recording rule).

Usage, from the repository root, with the maintainer's keys in the key chain::

    uv run --no-config python scripts/record_cassettes.py <provider> [<case> ...]
    uv run --no-config python scripts/record_cassettes.py <provider> --list

Each *case* a provider declares (``DataProvider.cases``) is run live through the
real transport, and what the provider saw is written, scrubbed, to
``tests/providers/cassettes/<provider>/<case>.json`` as canonical JSON and one
line feed:

- every registered secret, credential parameter, credential header and cookie is
  removed (:meth:`~pyeconomics.data.transport.cassette.Cassette.from_exchanges`);
- a case asks for at most 24 observations per series, and a file holds at most
  32 KiB;
- a source that is not hosted-safe, or whose terms forbid storage, is recorded
  through the provider's ``synthesize()`` hook, which replaces every observed
  value, and the cassette is marked ``"synthetic": true``;
- a ``byok`` or ``premium-local`` source's synthetic cassette keeps no observed
  number and no free text from the source (ADR-0014 decision 9): each JSON leaf
  and CSV cell the hook left as it was must be a date, a boolean, a null, a short
  code or something the request itself named (:func:`leftovers`), and a body of
  another kind must change as a whole; a failure names where, never what, and
  such a source's failures name the error's class only; its ``ETag`` headers
  are dropped, because each is a fingerprint of the answer the source sent,
  not of the body the cassette keeps;
- a case that expects an error (``Case.expect``) must raise exactly it, and one
  that does not must not; only a series the provider refuses before asking
  (``SeriesNotFoundError`` for an id outside its allowlist) is written with no
  request; a case with ``invalid_key`` sends a random made-up key (one for each
  part of a credential in parts), to record a 401 or a 403, and a ``keyless``
  case runs with the key withheld;
- a case with ``simulate`` (a 429 or a 5xx, which no well-behaved client
  provokes on purpose) builds its real requests but sends none: each is
  answered with that status and a ``Retry-After`` of 60 seconds, and the
  cassette is marked synthetic;
- the scan every cassette must pass (``scan_text``) runs before anything is
  written, and a hit names the pattern, never the value.

It is a script, never a test: it refuses to run under pytest, and the tests only
ever read what it wrote. It prints no key and no URL.

Exit status: 0 when every case was recorded, 1 when a case failed, 2 when the
script refuses to run.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import re
import secrets
import sys
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Final

from pyeconomics.data import (
    DataError,
    DataProvider,
    LicenceClass,
    Query,
    Series,
    SeriesMeta,
    SeriesNotFoundError,
    Table,
    cache,
    registry,
)
from pyeconomics.data.transport import default_transport
from pyeconomics.data.transport.base import Response
from pyeconomics.data.transport.cassette import (
    MAX_CASSETTE_BYTES,
    MAX_OBSERVATIONS,
    Cassette,
    scan_text,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

    from pyeconomics.data import Terms
    from pyeconomics.data.credentials import KeyArgument
    from pyeconomics.data.providers.base import Case, ProviderInfo
    from pyeconomics.data.transport.base import Request, Transport

__all__ = [
    "CASSETTES",
    "FINGERPRINT_HEADERS",
    "RecordingTransport",
    "SimulatingTransport",
    "leftovers",
    "main",
    "needs_synthetic",
    "record_case",
    "without_fingerprints",
]

CASSETTES: Final = (
    Path(__file__).resolve().parents[1] / "tests" / "providers" / "cassettes"
)


#: The paid classes, whose cassettes keep no observed number or free text.
PAID: Final = frozenset({LicenceClass.BYOK, LicenceClass.PREMIUM_LOCAL})
#: A date or a time, which a synthetic body may keep: the index is not a value.
_DATE: Final = re.compile(r"\d{4}-\d{2}(-\d{2})?([T ][0-9:.]+)?(Z|[+-]\d{2}:?\d{2})?")
#: A period's label written as text (a year from 1700 to 2200, a half, a
#: quarter, a month or a week), which is the index too.
_PERIOD: Final = re.compile(
    r"(1[7-9]\d\d|2[01]\d\d|2200)(-?([HSQ][1-4]|M(0[1-9]|1[0-2])|W([0-4]\d|5[0-3])))?"
)
#: A number written as text, which a synthetic body must replace.
_NUMBER: Final = re.compile(r"[+-]?(\d[\d,]*(\.\d*)?|\.\d+)([eE][+-]?\d+)?%?")
#: The longest text with no space kept as a code (a currency, a status).
_CODE_LENGTH: Final = 24
#: A JSON key printed in a path; any other is shown as ``[?]``.
_KEY: Final = re.compile(r"[A-Za-z_][A-Za-z0-9_-]{0,39}")
#: The most paths an error names.
_MAX_PATHS: Final = 5


class RecordingError(Exception):
    """A case could not be recorded; the message says why and holds no secret."""


class RecordingTransport:
    """Wraps a transport and keeps every request and the response it got."""

    def __init__(self, inner: Transport) -> None:
        self.inner = inner
        self.exchanges: list[tuple[Request, Response]] = []

    def send(
        self,
        info: ProviderInfo,
        request: Request,
        *,
        key: KeyArgument = None,
    ) -> Response:
        """Send through the wrapped transport and remember the exchange."""
        response = self.inner.send(info, request, key=key)
        self.exchanges.append((request, response))
        return response


class SimulatingTransport:
    """Answers every request with one failure status, sending nothing.

    For a case with ``simulate``: the request is the provider's own, the answer
    the status the source documents for a limit or an outage.
    """

    def __init__(self, status: int, now: dt.datetime) -> None:
        self.status = status
        self.now = now

    def send(
        self,
        info: ProviderInfo,  # noqa: ARG002 - the protocol's signature
        request: Request,  # noqa: ARG002 - the protocol's signature
        *,
        key: KeyArgument = None,  # noqa: ARG002 - nothing is sent
    ) -> Response:
        """Return the simulated failure."""
        return Response(self.status, b"", self.now, (("retry-after", "60"),))


def needs_synthetic(provider: type[DataProvider]) -> bool:
    """Whether the Recording rule makes a provider's cassettes synthetic.

    That is a source not classed hosted-safe, or one whose terms forbid storage.
    """
    terms = provider.info.terms
    return (
        terms.licence is not LicenceClass.HOSTED_SAFE
        or terms.cache.value == "forbidden"
    )


def _asked(request: Request) -> frozenset[str]:
    """Return the texts the request itself named: a body may echo them."""
    named = {value for _, value in request.params}
    if isinstance(request.body, dict):  # a form's fields, or a flat JSON body's
        named.update(value for value in request.body.values() if isinstance(value, str))
    named.update(part for part in request.path.split("/") if part)
    if request.series:
        named.add(request.series)
    return frozenset(named)


def _observed(value: object, asked: frozenset[str]) -> bool:
    """Whether a value left as the source sent it carries an observed one."""
    if value is None or isinstance(value, bool):
        return False
    if isinstance(value, int | float):
        return str(value) not in asked
    if not isinstance(value, str):
        return False
    text = value.strip()
    if not text or text in asked or _DATE.fullmatch(text) or _PERIOD.fullmatch(text):
        return False
    if _NUMBER.fullmatch(text):
        return True
    return len(text) > _CODE_LENGTH or any(c.isspace() for c in text)


def _leaves(value: object, path: str = "$") -> Iterator[tuple[str, object]]:
    """Yield each JSON leaf with its path; a key that is not a plain name is ``?``."""
    if isinstance(value, dict):
        for key, item in value.items():
            shown = key if _KEY.fullmatch(str(key)) else "[?]"
            yield from _leaves(item, f"{path}.{shown}")
    elif isinstance(value, list):
        for position, item in enumerate(value):
            yield from _leaves(item, f"{path}[{position}]")
    else:
        yield path, value


def _json_leftovers(
    original: bytes, synthetic: bytes, asked: frozenset[str]
) -> list[str]:
    before = dict(_leaves(json.loads(original)))
    after = dict(_leaves(json.loads(synthetic)))
    return [
        path
        for path, value in before.items()
        if path in after
        and type(after[path]) is type(value)
        and after[path] == value
        and _observed(value, asked)
    ]


def _csv_leftovers(
    original: bytes, synthetic: bytes, asked: frozenset[str]
) -> list[str]:
    before = list(csv.reader(io.StringIO(original.decode("utf-8-sig"))))
    after = list(csv.reader(io.StringIO(synthetic.decode("utf-8-sig"))))
    return [
        f"row {row} column {column}"
        for row, cells in enumerate(before[1:], start=1)
        for column, cell in enumerate(cells)
        if row < len(after)
        and column < len(after[row])
        and after[row][column] == cell
        and _observed(cell, asked)
    ]


def leftovers(request: Request, original: bytes, synthetic: bytes) -> list[str]:
    """Return where a synthetic body still holds what the source observed.

    A JSON leaf or a CSV cell (the header row aside) the hook left unchanged
    counts when it is a number, a number written as text, or free text (a space,
    or more than a short code's length); a date, a period's label (``2023``,
    ``2023-Q1``, ``2023M04``), a boolean, a null and a text the request named do
    not. A body of another kind counts as a whole when it did
    not change. Each place is named by its path, never its value.
    """
    asked = _asked(request)
    if request.expects in {None, "json"}:
        try:
            return _json_leftovers(original, synthetic, asked)
        except (UnicodeDecodeError, ValueError):
            if request.expects == "json":
                return ["$ (the body is not JSON)"]
    if request.expects == "csv":
        try:
            return _csv_leftovers(original, synthetic, asked)
        except (UnicodeDecodeError, csv.Error):
            return ["the whole body (not CSV)"]
    return ["the whole body"] if original == synthetic and original else []


def _check_paid(
    case: Case,
    licence: LicenceClass,
    recorded: Sequence[tuple[Request, Response]],
    made: Sequence[tuple[Request, Response]],
) -> None:
    """Refuse a paid source's cassette that keeps an observed value."""
    kept = [
        place
        for (request, original), (_, response) in zip(recorded, made, strict=True)
        if original.ok
        for place in leftovers(request, original.body, response.body)
    ]
    if kept:
        more = " ..." if len(kept) > _MAX_PATHS else ""
        msg = (
            f"{case.name}: synthesize() left the source's values at "
            f"{', '.join(kept[:_MAX_PATHS])}{more}; a {licence.value} cassette "
            "keeps no observed number and no free text"
        )
        raise RecordingError(msg)


#: Response headers that fingerprint the body a source sent. A paid source's
#: cassette keeps none: an ETag is computed from every value of that body.
FINGERPRINT_HEADERS: Final = frozenset({"etag"})


def without_fingerprints(
    exchanges: Sequence[tuple[Request, Response]],
) -> list[tuple[Request, Response]]:
    """Drop the headers that fingerprint what a paid source sent."""
    return [
        (
            request,
            replace(
                response,
                headers=tuple(
                    (name, value)
                    for name, value in response.headers
                    if name.casefold() not in FINGERPRINT_HEADERS
                ),
            ),
        )
        for request, response in exchanges
    ]


def made_up_key(provider: DataProvider) -> KeyArgument:
    """Random keys no account holds: one for each part of a credential in parts."""
    names = provider.info.auth.part_names
    if names == (None,):
        return secrets.token_hex(16)
    return {str(name): secrets.token_hex(16) for name in names}


def _check_case(case: Case) -> None:
    if (
        isinstance(case.argument, Query)
        and case.argument.max_observations > MAX_OBSERVATIONS
    ):
        msg = (
            f"{case.name} asks for {case.argument.max_observations} observations; "
            f"a cassette keeps at most {MAX_OBSERVATIONS} per series"
        )
        raise RecordingError(msg)


def _synthesize(
    provider: DataProvider, exchanges: Sequence[tuple[Request, Response]], case: Case
) -> list[tuple[Request, Response]]:
    """Replace the observed values of every successful response."""
    out: list[tuple[Request, Response]] = []
    for position, (request, original) in enumerate(exchanges):
        response = original
        if original.ok:
            seed = request.series or f"{case.name}-{position}"
            try:
                response = provider.synthesize(request, original, seed=seed)
            except NotImplementedError:
                msg = (
                    f"{provider.info.id} is not hosted-safe or forbids storage, so its "
                    "cassettes are synthetic: implement synthesize()"
                )
                raise RecordingError(msg) from None
        out.append((request, response))
    return out


def _terms_of(result: object) -> Terms | None:
    """Return the terms a case's result came under, when it carries them."""
    if isinstance(result, Series | Table):
        return result.meta.terms
    if isinstance(result, SeriesMeta):
        return result.terms
    return None


def _paid_licence(provider: DataProvider, terms: Terms | None) -> LicenceClass | None:
    """Return the paid class of the provider, or of the result's own terms."""
    for licence in (provider.info.terms.licence, terms and terms.licence):
        if licence in PAID:
            return licence
    return None


def record_case(
    provider: DataProvider,
    case: Case,
    transport: Transport,
    now: dt.datetime,
) -> Cassette:
    """Run one case through ``transport`` and return its scrubbed cassette.

    Raises
    ------
    RecordingError
        If the case asks for too much, fails (or fails to fail) as declared,
        needs a ``synthesize`` hook the provider lacks, or the result is too big
        or fails the secret scan. Nothing is written.
    """
    _check_case(case)
    simulated = case.simulate is not None
    recorder = RecordingTransport(
        SimulatingTransport(case.simulate, now) if case.simulate else transport
    )
    key = made_up_key(provider) if case.invalid_key else None
    paid = provider.info.terms.licence in PAID
    result = None
    try:
        with cache.bypass():  # a recording must reach the source, not the cache
            result = provider.run_case(case, key=key, transport=recorder)
    except DataError as error:
        if case.expect is None or not isinstance(error, case.expect):
            # A paid source's message may quote what it sent: its class only.
            told = "" if paid else f": {error}"
            msg = f"{case.name} raised {type(error).__name__}{told}"
            raise RecordingError(msg) from None
    else:
        if case.expect is not None:
            msg = f"{case.name} should have raised {case.expect.__name__} and did not"
            raise RecordingError(msg)
    if not recorder.exchanges and case.expect is not SeriesNotFoundError:
        msg = f"{case.name} sent no request"
        raise RecordingError(msg)
    # A provider that refuses an id it does not know before asking (an allowlist
    # of files, a closed set of datasets) records that refusal with no request.
    if not simulated:
        recorder.exchanges = list(
            provider.trim_recordings(
                recorder.exchanges,
                case.argument
                if isinstance(case.argument, Query)
                else Query(series=("recording",), max_observations=24),
            )
        )
    terms = _terms_of(result)
    synthetic = (
        simulated
        or needs_synthetic(type(provider))
        or (
            terms is not None
            and (
                terms.licence is not LicenceClass.HOSTED_SAFE
                or terms.cache.value == "forbidden"
            )
        )
    )
    exchanges = (
        _synthesize(provider, recorder.exchanges, case)
        if synthetic and not simulated
        else recorder.exchanges
    )
    paying = _paid_licence(provider, terms)
    if paying is not None and not simulated:
        _check_paid(case, paying, recorder.exchanges, exchanges)
        exchanges = without_fingerprints(exchanges)
    cassette = Cassette.from_exchanges(
        provider.info.id,
        now.replace(microsecond=0),
        exchanges,
        synthetic=synthetic,
    )
    document = cassette.document()
    if len(document) > MAX_CASSETTE_BYTES:
        msg = (
            f"{case.name} is {len(document)} bytes; a cassette holds at most "
            f"{MAX_CASSETTE_BYTES}"
        )
        raise RecordingError(msg)
    found = scan_text(document.decode("utf-8", "replace"))
    if found:
        msg = (
            f"{case.name} matches the {', '.join(found)} pattern(s); it was not written"
        )
        raise RecordingError(msg)
    return cassette


def _parse(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("provider", help="a registered provider id")
    parser.add_argument("cases", nargs="*", help="case names; all of them by default")
    parser.add_argument("--list", action="store_true", help="list the provider's cases")
    parser.add_argument(
        "--directory",
        type=Path,
        default=CASSETTES,
        help="where cassettes are written (default: tests/providers/cassettes)",
    )
    return parser.parse_args(argv)


def main(
    argv: Sequence[str] | None = None, *, transport: Transport | None = None
) -> int:
    """Record the named cases (all by default); return the exit status.

    ``transport`` replaces the real HTTPS transport, for the script's own tests.
    """
    args = _parse(argv)
    if "pytest" in sys.modules and transport is None and not args.list:
        sys.stderr.write(
            "record: recording is a deliberate local act, never part of a test run\n"
        )
        return 2
    try:
        provider = registry.get(args.provider)
    except DataError as error:
        sys.stderr.write(f"record: {error}\n")
        return 2
    cases = {case.name: case for case in provider.cases}
    if args.list:
        for case in provider.cases:
            outcome = case.expect.__name__ if case.expect else "ok"
            sys.stdout.write(f"{case.name}\t{case.operation.value}\t{outcome}\n")
        return 0
    unknown = sorted(set(args.cases) - set(cases))
    if unknown:
        sys.stderr.write(f"record: {args.provider} has no case {', '.join(unknown)}\n")
        return 2
    chosen = (
        [cases[name] for name in args.cases] if args.cases else list(provider.cases)
    )
    active = transport if transport is not None else default_transport()
    failed = 0
    for case in chosen:
        try:
            cassette = record_case(provider, case, active, dt.datetime.now(dt.UTC))
        except RecordingError as error:
            sys.stderr.write(f"record: {error}\n")
            failed += 1
            continue
        path = args.directory / args.provider / f"{case.name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(cassette.document())
        label = "synthetic" if cassette.synthetic else "real"
        sys.stdout.write(
            f"recorded {case.name} ({len(cassette.requests)} request(s), "
            f"{path.stat().st_size} bytes, {label})\n"
        )
    return 1 if failed else 0


if __name__ == "__main__":  # pragma: no cover - exercised through main()
    raise SystemExit(main())
