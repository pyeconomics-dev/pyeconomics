# src/pyeconomics/data/providers/openbb.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""OpenBB as a meta-provider: a command of the user's own OpenBB (ADR-0014).

Reads one command of one OpenBB provider through the OpenBB installed beside
pyeconomics, with the ``openbb`` extra (``openbb-core`` alone, Apache-2.0).
Which OpenBB providers exist is what the user installed: pyeconomics depends on
none of them, and many are AGPL-3.0-only (``docs/data/openbb.md``). OpenBB
sends the request, with OpenBB's own credential; pyeconomics reads neither that
credential nor OpenBB's settings file.

Series ids
----------
``<openbb provider>:<command>``, then the command's parameters, each after a
colon::

    federal_reserve:federal_reserve.ny.sofr
    famafrench:famafrench.factors:frequency=annual

The command is OpenBB's own path without ``obb.``, as the installed OpenBB lists
it: OpenBB's topic routers (``openbb[routers]``) move some commands, this one to
``fixedincome.rate.sofr``. A parameter is written ``<name>=<value>``. The window
(``start_date``, ``end_date``) comes from the query, never from the id, and a
parameter is never a credential.

The answer is a :class:`~pyeconomics.data.Table` by the rows' ``date`` (or
``period_ending``) under OpenBB's own field names. A field OpenBB declares in
percent points becomes a decimal; one it already scales to a decimal is left as
it is. A field that is not a number cannot be a column of numbers, so the
columns left out are in the frame's notes.

Terms and attribution
---------------------
OpenBB's documentation says that "OpenBB does not host or serve data" and that
"terms of use are set by those services" it connects to
(https://docs.openbb.co/odp/python/extensions/providers, read on 2026-12-25).
So each series' class and ``llm_use`` come from :data:`SOURCES`, a row for each
OpenBB provider whose every dated table falls under terms pyeconomics has read:
the terms are those of pyeconomics' own provider for that source. Any other
OpenBB provider is ``byok`` and ``unclear``: the user's own agreement with the
source decides. Nothing read through the bridge is written to disk, whatever
the source allows, and no concept has the bridge as a candidate. Hosted mode
refuses it before any request.

Examples
--------
>>> info = OpenBB.info
>>> info.id, info.terms.licence.value, info.terms.cache.value, info.hosts
('openbb', 'byok', 'forbidden', ())
>>> parse_selection("famafrench:famafrench.factors:frequency=annual")
Selection(provider='famafrench', command='famafrench.factors', \
parameters=(('frequency', 'annual'),))
>>> [(t.licence.value, t.llm_use.value) for t in map(series_terms, ("bls", "fmp"))]
[('hosted-safe', 'allowed'), ('byok', 'unclear')]

"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import replace
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Final, NamedTuple

from pyeconomics.core.provenance import LicenceClass, LlmUse
from pyeconomics.core.rates import percent_to_decimal
from pyeconomics.data.errors import (
    CredentialError,
    DataError,
    RateLimitError,
    ResponseError,
    SeriesNotFoundError,
    TransportError,
)
from pyeconomics.data.providers import _shared as s
from pyeconomics.data.providers.base import (
    Access,
    Capability,
    Case,
    DataProvider,
    Plan,
    Platform,
    ProviderInfo,
    Query,
)
from pyeconomics.data.providers.bls import Bls
from pyeconomics.data.providers.cboe import Cboe
from pyeconomics.data.providers.ecb import Ecb
from pyeconomics.data.providers.fred import Fred
from pyeconomics.data.providers.imf import Imf
from pyeconomics.data.providers.ken_french import KenFrench
from pyeconomics.data.providers.oecd import Oecd
from pyeconomics.data.providers.sec_edgar import SecEdgar
from pyeconomics.data.providers.tiingo import Tiingo
from pyeconomics.data.providers.yfinance import YFinance
from pyeconomics.data.redaction import is_credential_parameter
from pyeconomics.data.terms import CachePolicy, Terms
from pyeconomics.data.transport.base import Request, Response
from pyeconomics.data.transport.cassette import synthetic_value
from pyeconomics.data.transport.openbb import (
    OpenBBTransport,
    require_installed,
    require_yahoo_enabled,
)
from pyeconomics.data.types import (
    ColumnMeta,
    DateConvention,
    ObservationFrequency,
    SeasonalAdjustment,
    Table,
    TableMeta,
    UnitRecord,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from pyeconomics.data.credentials import KeyArgument
    from pyeconomics.data.transport.base import Transport

__all__ = ["OpenBB"]

_ID: Final = "openbb"
#: Where the session's requests are addressed: never a real host, and none is
#: declared, because OpenBB opens every connection itself.
SESSION_HOST: Final = "openbb-session.localhost"
#: What applies to every series, quoted from OpenBB's provider documentation as
#: read on 2026-12-25.
OPENBB_NOTICE: Final = (
    'Read through OpenBB, which says: "OpenBB does not host or serve data." '
    "Coverage, rate limits and terms of use are the source's own, and the user's "
    "agreement with it decides what the data may be used for."
)
OPENBB_TERMS: Final = Terms(
    licence=LicenceClass.BYOK,
    terms_url="https://docs.openbb.co/odp/python/extensions/providers",
    checked=dt.date(2026, 12, 25),
    attribution="Source: the user's own OpenBB installation.",
    notice=OPENBB_NOTICE,
    llm_use=LlmUse.UNCLEAR,
    cache=CachePolicy.FORBIDDEN,
)
#: The one plan: pyeconomics knows neither the user's limits with a source nor
#: what their agreement allows, so nothing is kept and no model is fed.
OPENBB_PLANS: Final = (
    Plan(name="own_agreement", storage=False, processing=True, models=False),
)


class Source(NamedTuple):
    """The terms one OpenBB provider's series carry, and where they were read."""

    info: ProviderInfo
    """pyeconomics' own provider for the same source, whose terms these are."""
    licence: LicenceClass
    llm_use: LlmUse
    notice: str | None
    """The notice the source asks for, where it has one."""


def _declared(provider: type[DataProvider]) -> Source:
    """Return a source whose terms hold for every series alike."""
    terms = provider.info.terms
    return Source(provider.info, terms.licence, terms.llm_use, terms.notice)


def _marked(provider: type[DataProvider], notice: str | None) -> Source:
    """Return a source that marks some series as restricted.

    pyeconomics' own provider reads those markers, and OpenBB does not pass them
    on, so every series is held to what a marked one is: ``library-only`` and
    ``unclear``.
    """
    return Source(provider.info, LicenceClass.LIBRARY_ONLY, LlmUse.UNCLEAR, notice)


#: Each OpenBB provider under terms pyeconomics has read, by its name in OpenBB.
#: A row joins only when those terms cover every dated table the OpenBB provider
#: serves; ``docs/data/openbb.md`` says which bundled providers have none, and why.
SOURCES: Final[Mapping[str, Source]] = MappingProxyType(
    {
        "bls": _declared(Bls),
        "cboe": _declared(Cboe),
        "ecb": _marked(Ecb, Ecb.info.terms.notice),
        "famafrench": _declared(KenFrench),
        "fred": _declared(Fred),
        "imf": _declared(Imf),
        "oecd": _marked(
            Oecd,
            "The OECD's terms ask that data without its own citation be cited as "
            '"OECD (year), (dataset name),(data source) DOI or URL (accessed on '
            '(date))."; OpenBB does not name the dataset, so look it up.',
        ),
        "sec": _declared(SecEdgar),
        "tiingo": _declared(Tiingo),
        "yfinance": _declared(YFinance),
    }
)
_PROVIDER: Final = re.compile(r"[a-z][a-z0-9_]{0,31}")
_COMMAND: Final = re.compile(r"[a-z][a-z0-9_]{0,63}(?:\.[a-z][a-z0-9_]{0,63}){1,7}")
_PARAMETER: Final = re.compile(r"[a-z][a-z0-9_]{0,63}")
#: A parameter's value. No colon and no space, so it is never a URL.
_VALUE: Final = re.compile(r"[A-Za-z0-9^._+*@/=,-]{1,100}")
#: Parameters the bridge sets, or that would change what a command returns.
_RESERVED: Final = frozenset(
    {"provider", "chart", "chart_params", "start_date", "end_date"}
)
_MAX_PARAMETERS: Final = 16
#: The most names a note lists before it says how many more there are.
_NOTE_NAMES: Final = 24
#: How OpenBB scales a percent it has already turned into a decimal.
_DECIMAL_MULTIPLY: Final = 100
_HTTP_NOT_FOUND: Final = 404


class Selection(NamedTuple):
    """What a series id chooses: an OpenBB provider, a command and its parameters."""

    provider: str
    command: str
    parameters: tuple[tuple[str, str], ...]


def _refuse(message: str) -> DataError:
    return DataError(message, provider=_ID)


def _parameters(clauses: Sequence[str]) -> tuple[tuple[str, str], ...]:
    """Read a series id's ``<name>=<value>`` clauses, each name given once."""
    if len(clauses) > _MAX_PARAMETERS:
        msg = f"an OpenBB command takes at most {_MAX_PARAMETERS} parameters here"
        raise _refuse(msg)
    pairs: list[tuple[str, str]] = []
    for clause in clauses:
        name, _, value = clause.partition("=")
        if not _PARAMETER.fullmatch(name) or not _VALUE.fullmatch(value):
            msg = "a parameter in an openbb id is <name>=<value>, after a colon"
            raise _refuse(msg)
        if is_credential_parameter(name):
            msg = (
                "a parameter is never a credential: OpenBB reads its own from its "
                "own settings"
            )
            raise _refuse(msg)
        if name in _RESERVED:
            msg = (
                "the window comes from start and end, and the provider from the "
                "id's first part; neither is a parameter, nor is a chart"
            )
            raise _refuse(msg)
        pairs.append((name, value))
    if len({name for name, _ in pairs}) != len(pairs):
        msg = "a parameter is given once"
        raise _refuse(msg)
    return tuple(pairs)


def parse_selection(series_id: str) -> Selection:
    """Read a series id into the OpenBB provider, the command and its parameters."""
    provider, _, rest = series_id.partition(":")
    command, *clauses = rest.split(":")
    if not _PROVIDER.fullmatch(provider) or not _COMMAND.fullmatch(command):
        msg = (
            "an openbb id is <openbb provider>:<command>, such as "
            "federal_reserve:federal_reserve.ny.sofr"
        )
        raise _refuse(msg)
    return Selection(provider, command, _parameters(clauses))


def series_terms(openbb_provider: str) -> Terms:
    """Return the terms a series of an OpenBB provider carries.

    A listed source's class, ``llm_use``, attribution and notice come from
    :data:`SOURCES`; the terms page and the date stay the bridge's (ADR-0011
    decision 7). Any other keeps the bridge's ``byok`` and
    ``unclear``, with an attribution that names the OpenBB provider.
    """
    source = SOURCES.get(openbb_provider)
    if source is None:
        return OPENBB_TERMS.with_overrides(
            attribution=f"Source: {openbb_provider}, read through OpenBB."
        )
    said = "" if source.notice is None else f" {source.notice}"
    return OPENBB_TERMS.with_overrides(
        licence=source.licence,
        llm_use=source.llm_use,
        attribution=f"{source.info.terms.attribution} Read through OpenBB.",
        notice=f"Read through OpenBB, under the terms of {source.info.name}.{said}",
    )


def _multiplier(column: Mapping[str, Any]) -> float:
    """Return what OpenBB multiplies a column by to show it; 1 where it says none."""
    said = column.get("multiply")
    if said is None:
        return 1.0
    try:
        return float(str(said).removeprefix("x"))
    except ValueError:
        msg = "the OpenBB session sent a column whose multiplier is not a number"
        raise ResponseError(msg, provider=_ID) from None


def _unit(column: Mapping[str, Any]) -> tuple[UnitRecord, bool]:
    """Return a column's unit, and whether its values are in percent points.

    OpenBB marks a percent field it has already divided by 100 with a display
    multiplier of 100; a percent field without one is in percent points.
    """
    measure, multiply = column.get("measure"), _multiplier(column)
    if measure == "percent":
        points = multiply != _DECIMAL_MULTIPLY
        return UnitRecord(text="Percent, held as a decimal"), points
    if not isinstance(measure, str):
        return UnitRecord(text="Not stated by OpenBB"), False
    text = measure.replace("_", " ")
    if multiply > 1:
        try:
            return UnitRecord(text=text, scale=multiply), False
        except ValueError:  # not a power of ten: say it in words
            return UnitRecord(text=f"{text}, times {multiply:g}"), False
    return UnitRecord(text=text), False


def _day(raw: object) -> dt.date:
    if isinstance(raw, str):
        try:
            return dt.date.fromisoformat(raw)
        except ValueError:
            pass
    msg = "the OpenBB session sent a row without its date"
    raise ResponseError(msg, provider=_ID)


def _by_day(rows: Sequence[Any], width: int) -> dict[dt.date, list[float | None]]:
    """Return the rows by their date; two rows for one date are refused."""
    by_day: dict[dt.date, list[float | None]] = {}
    for row in rows:
        if not isinstance(row, list) or len(row) != width + 1:
            msg = "the OpenBB session sent a row that does not match its columns"
            raise ResponseError(msg, provider=_ID)
        day = _day(row[0])
        if day in by_day:
            msg = (
                "the command answers more than one row for a date, which is no "
                "table by date: narrow it with its parameters (one symbol, one "
                "maturity) until each date has one"
            )
            raise _refuse(msg)
        by_day[day] = [
            None if cell is None else s.number(cell, _ID) for cell in row[1:]
        ]
    return by_day


def _names_note(code: str, names: Sequence[str]) -> str:
    shown = ", ".join(names[:_NOTE_NAMES])
    more = len(names) - _NOTE_NAMES
    return f"{code}: {shown}" + (f" and {more} more" if more > 0 else "")


def _error_of(response: Response) -> Mapping[str, Any]:
    """Return what the session said of a failure: codes and names, never text."""
    try:
        body = response.json()
    except ValueError:
        return {}
    return body if isinstance(body, dict) else {}


def _names(value: object) -> str:
    """Return the plain names a session's failure lists."""
    found = value if isinstance(value, list) else []
    return ", ".join(
        name for name in found if isinstance(name, str) and _PARAMETER.fullmatch(name)
    )


class OpenBB(DataProvider):
    """One command of the user's own OpenBB, read as a table by date."""

    info = ProviderInfo(
        id=_ID,
        name="OpenBB",
        homepage="https://openbb.co",
        terms=OPENBB_TERMS,
        access=Access.SESSION,
        extra="openbb",
        plans=OPENBB_PLANS,
        platforms=(Platform.LINUX, Platform.MACOS, Platform.WINDOWS),
        automated_collection=False,
        ttl_seconds=0,
    )
    cases = (
        Case(
            name="fetch_listed",
            operation=Capability.FETCH,
            argument=Query(
                series=("famafrench:famafrench.factors:frequency=annual",),
                max_observations=4,
            ),
        ),
        Case(
            name="fetch_unlisted",
            operation=Capability.FETCH,
            argument=Query(
                series=("federal_reserve:federal_reserve.ny.sofr",),
                start=dt.date(2026, 11, 2),
                end=dt.date(2026, 11, 6),
                max_observations=5,
            ),
        ),
        Case(
            name="empty_window",
            operation=Capability.FETCH,
            argument=Query(
                series=("federal_reserve:federal_reserve.ny.sofr",),
                start=dt.date(1900, 1, 1),
                end=dt.date(1900, 1, 10),
                max_observations=5,
            ),
        ),
        Case(
            name="error_not_found",
            operation=Capability.FETCH,
            argument=Query(
                series=("federal_reserve:federal_reserve.ny.nosuchrate",),
                max_observations=4,
            ),
            expect=SeriesNotFoundError,
        ),
        Case(
            name="error_unauthorized",
            operation=Capability.FETCH,
            argument=Query(
                series=("fmp:equity.price.historical:symbol=IBM",),
                max_observations=4,
            ),
            expect=CredentialError,
        ),
        Case(
            name="error_rate_limited",
            operation=Capability.FETCH,
            argument=Query(
                series=("fmp:equity.price.historical:symbol=IBM",),
                max_observations=4,
            ),
            expect=RateLimitError,
            simulate=429,
        ),
        Case(
            name="error_unavailable",
            operation=Capability.FETCH,
            argument=Query(
                series=("federal_reserve:federal_reserve.ny.sofr",),
                max_observations=4,
            ),
            expect=TransportError,
            simulate=503,
        ),
    )

    def check_configuration(self) -> None:
        """Need a supported ``openbb-core`` before a request or a cache read."""
        require_installed()

    # --- fetch ---------------------------------------------------------------

    def build_requests(self, query: Query) -> Sequence[Request]:
        """Build the session's one request: the command, its parameters, the window."""
        if len(query.series) != 1:
            msg = "read one OpenBB command at a time"
            raise _refuse(msg)
        series_id = query.series[0]
        selection = parse_selection(series_id)
        if selection.provider == YFinance.info.id:
            require_yahoo_enabled()
        window = (("start_date", query.start), ("end_date", query.end))
        return (
            Request(
                host=SESSION_HOST,
                path="/run",
                params=tuple((n, day.isoformat()) for n, day in window if day),
                body={
                    "provider": selection.provider,
                    "command": selection.command,
                    "parameters": dict(selection.parameters),
                },
                series=series_id,
                method="POST",
                expects="json",
            ),
        )

    def exchange(
        self,
        requests: Sequence[Request],
        *,
        key: KeyArgument,
        transport: Transport | None,
    ) -> Sequence[Response]:
        """Ask the OpenBB installed here, or a replay given in its place."""
        return super().exchange(
            requests, key=key, transport=transport or OpenBBTransport()
        )

    def probe_window(self, request: Request, response: Response) -> Request | None:
        """Ask once without the window when OpenBB answers it with no rows.

        OpenBB raises the same error for a window that holds nothing and for a
        symbol its source lacks; the series without its window tells them apart.
        """
        if (
            response.status != _HTTP_NOT_FOUND
            or not request.params
            or _error_of(response).get("error") != "no_rows"
        ):
            return None
        return replace(request, params=())

    def parse(self, responses: Sequence[Response], query: Query) -> Table:
        """Build the table by date from the session's numeric columns."""
        series_id = query.series[0]
        selection = parse_selection(series_id)
        response = responses[0]
        body = s.body_object(response, _ID)
        index_name = body.get("index")
        if not isinstance(index_name, str):
            msg = (
                "the command's rows carry no date or period_ending, so they are no "
                "series: read it in OpenBB itself"
            )
            raise _refuse(msg)
        found = s.items(body.get("columns"), _ID, "columns")
        by_day = _by_day(s.items(body.get("rows"), _ID, "rows"), len(found))
        index = tuple(sorted(by_day))
        columns: list[ColumnMeta] = []
        data: list[tuple[float | None, ...]] = []
        for position, column in enumerate(found):
            unit, points = _unit(column)
            cells = (by_day[day][position] for day in index)
            columns.append(
                ColumnMeta(
                    name=s.text(column, "name", _ID),
                    unit=unit,
                    seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
                )
            )
            data.append(
                tuple(
                    percent_to_decimal(cell) if points and cell is not None else cell
                    for cell in cells
                )
            )
        meta = TableMeta(
            provider=_ID,
            table_id=series_id,
            title=f"OpenBB {selection.command} from {selection.provider}",
            dataset=selection.command,
            frequency=ObservationFrequency.IRREGULAR,
            source_dating=DateConvention.POINT_IN_TIME,
            terms=series_terms(selection.provider),
            retrieved_at=response.retrieved_at,
            notes=self._notes(selection, index_name, body),
        )
        return Table(index, tuple(columns), tuple(data), meta)

    @staticmethod
    def _notes(
        selection: Selection, index_name: str, body: Mapping[str, Any]
    ) -> tuple[str, ...]:
        """Say which command answered, and what of its answer is not here."""
        notes = [
            f"openbb_provider: {selection.provider}",
            f"openbb_command: {selection.command}",
            f"index_column: {index_name}, dated as OpenBB dates it",
            "seasonal_adjustment_unknown: OpenBB does not state it",
        ]
        if selection.parameters:
            shown = ", ".join(f"{name}={value}" for name, value in selection.parameters)
            notes.append(f"openbb_parameters: {shown}")
        left_out = [str(n) for n in s.items(body.get("left_out"), _ID, "left_out")]
        if left_out:
            notes.append(_names_note("columns_left_out", left_out))
        for code, words in (
            ("undated", "rows_without_date: {} rows have no date"),
            ("warnings", "openbb_warnings: {}; run the command in OpenBB to read them"),
        ):
            count = body.get(code)
            if isinstance(count, int) and count > 0:
                notes.append(words.format(count))
        return tuple(notes)

    # --- errors, recording & synthesis ---------------------------------------

    def classify_error(self, request: Request, response: Response) -> DataError | None:  # noqa: PLR0911 - one return for each kind of failure
        """Map the session's failure code; OpenBB's own words are never quoted."""
        if response.ok:
            return None
        told = _error_of(response)
        code = told.get("error")
        selected = request.body if isinstance(request.body, dict) else {}
        provider = selected.get("provider")
        if code == "provider":
            msg = (
                f"the OpenBB installed here has no provider {provider}: install "
                "the OpenBB extension that adds it, under that package's own "
                "licence"
            )
            return _refuse(msg)
        if code == "parameters":
            names = _names(told.get("names")) or "the window"
            msg = (
                f"the OpenBB command refuses {names}: check the parameters it "
                f"takes for {provider}, and the values each allows"
            )
            return _refuse(msg)
        if code == "missing_parameters":
            msg = f"the OpenBB command needs {_names(told.get('names'))} as well"
            return _refuse(msg)
        if code == "shape":
            msg = "the OpenBB command does not answer rows, so it is no series"
            return _refuse(msg)
        if code == "credential":
            msg = (
                f"OpenBB has no working credential for {provider}: set it in "
                "OpenBB itself (obb.user.credentials), which pyeconomics never reads"
            )
            return CredentialError(msg, provider=_ID)
        if code == "failed":
            msg = (
                f"the OpenBB command failed for {provider}; run it in OpenBB "
                "itself to read why"
            )
            return ResponseError(msg, provider=_ID)
        if code == "rate_limited":
            msg = f"the source behind OpenBB's {provider} is rate limiting requests"
            return RateLimitError(msg, provider=_ID)
        if code == "unreachable":
            msg = f"OpenBB could not reach the source behind {provider}"
            return TransportError(msg, provider=_ID)
        return None

    def synthesize(
        self, request: Request, response: Response, *, seed: str
    ) -> Response:
        """Replace every number of the session's rows; keep dates and names.

        The two counts go: how many rows had no date, and how many warnings
        OpenBB gave, are what the source answered too.
        """
        del request
        body = s.body_object(response, _ID)
        for count in ("undated", "warnings"):
            body.pop(count, None)
        body["rows"] = [
            [
                row[0],
                *(
                    None
                    if cell is None
                    else round(1 + 9 * synthetic_value(seed, place * 1_009 + at), 6)
                    for at, cell in enumerate(row[1:])
                ),
            ]
            for place, row in enumerate(s.items(body.get("rows"), _ID, "rows"))
        ]
        return replace(response, body=json.dumps(body, separators=(",", ":")).encode())

    def trim_recording(
        self, request: Request, response: Response, query: Query
    ) -> Response:
        """Keep the latest ``max_observations`` rows of an answer."""
        del request
        if not response.ok:
            return response
        body = s.body_object(response, _ID)
        rows = sorted(s.items(body.get("rows"), _ID, "rows"), key=lambda row: row[0])
        body["rows"] = rows[-query.max_observations :]
        return replace(response, body=json.dumps(body, separators=(",", ":")).encode())
