# src/pyeconomics/data/transport/openbb.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The session with the user's own OpenBB (ADR-0014 decisions 5 and 12).

OpenBB is imported here alone, and only when a command runs: importing this
module, listing the providers or building a request loads nothing of it. A
command runs through OpenBB's own runner over the extensions installed beside
it, so OpenBB opens every connection and reads every credential.

- **pyeconomics reads none of OpenBB's credentials.** Its settings file is
  OpenBB's alone to read. Importing OpenBB also copies its own dotenv file into
  the process's environment, where pyeconomics' key chain would find the names,
  so the names that import adds are taken out again
  (:func:`_environment_kept`). OpenBB keeps its own copy.
- **Nothing OpenBB says is passed on.** A failure is reduced to a code and plain
  names (:func:`_failure`), because a message may quote a request with its key;
  a warning is counted, never shown. Neither is logged here.
- **Only rows by date leave the session**: their numbers, their dates and the
  names of the columns. Text stays in OpenBB.

A command is run only when OpenBB lists it among those its provider serves, so
an id cannot name another of OpenBB's functions, and only with the parameters
that command declares.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import importlib.metadata
import json
import math
import os
import re
import threading
import warnings
from decimal import Decimal
from typing import TYPE_CHECKING, Any, Final, NamedTuple

from pyeconomics.core.errors import MissingOptionalDependencyError
from pyeconomics.core.provenance import LicenceClass
from pyeconomics.data import modes
from pyeconomics.data.config import settings
from pyeconomics.data.errors import LicenceError, TransportError
from pyeconomics.data.redaction import call_scrubbed
from pyeconomics.data.transport.base import Response

if TYPE_CHECKING:
    from collections.abc import Generator, Mapping, Sequence

    from pyeconomics.data.credentials import KeyArgument
    from pyeconomics.data.providers.base import ProviderInfo
    from pyeconomics.data.transport.base import Request

__all__ = ["SUPPORTED_MAJOR", "OpenBBTransport", "require_installed"]

#: The major version of ``openbb-core`` the session is written for, which the
#: ``openbb`` extra's requirement holds too.
SUPPORTED_MAJOR: Final = 2
#: The fields OpenBB dates its rows by, the first found first.
_DATED_BY: Final = ("date", "period_ending")
#: A column's name, and a unit's: plain words, never a sentence.
_NAME: Final = re.compile(r"[A-Za-z][A-Za-z0-9_.-]{0,63}")
#: The most columns an answer keeps; the frame's own limit is higher.
_MAX_COLUMNS: Final = 1_000
_LOCK: Final = threading.Lock()

#: The statuses a failure is reported under, by its code.
_STATUSES: Final = {
    "provider": 404,
    "command": 404,
    "no_rows": 404,
    "parameters": 422,
    "missing_parameters": 422,
    "shape": 422,
    "credential": 401,
    "rate_limited": 429,
    "unreachable": 503,
    "failed": 502,
}
_HTTP_UNAUTHORIZED: Final = frozenset({401, 403})
_HTTP_TOO_MANY: Final = 429
_HTTP_SERVER_ERROR: Final = 500


def require_installed() -> None:
    """Refuse without ``openbb-core``, or with a major version not supported here.

    Raises
    ------
    MissingOptionalDependencyError
        Naming the extra; and the version found, where it is another major.
    """
    package = "openbb-core"
    try:
        found = importlib.metadata.version(package)
    except importlib.metadata.PackageNotFoundError:
        found = ""
    if not found:
        raise MissingOptionalDependencyError(package, extra="openbb")
    if found.partition(".")[0] != str(SUPPORTED_MAJOR):
        raise MissingOptionalDependencyError(
            package,
            extra="openbb",
            note=(
                f"The version installed, {found}, is not one this release works "
                f"with ({SUPPORTED_MAJOR}.x)."
            ),
        )


def require_yahoo_enabled() -> None:
    """Hold Yahoo's data to the same opt-in when it comes through OpenBB.

    Raises
    ------
    LicenceError
        Unless ``enable_yfinance`` is on.
    """
    if not settings().enable_yfinance:
        msg = (
            "Yahoo's data is disabled, through OpenBB as well; set "
            "enable_yfinance=True after reviewing Yahoo's personal-use terms"
        )
        raise LicenceError(msg, provider="openbb", licence=LicenceClass.LIBRARY_ONLY)


class _Refused(Exception):  # noqa: N818 - an outcome of the session, not an error
    """A command the session does not run, or an answer it does not pass on."""

    def __init__(self, code: str, names: Sequence[str] = ()) -> None:
        super().__init__(code)
        self.code = code
        self.names = tuple(names)


class _Session(NamedTuple):
    """OpenBB's runner, its settings, and what is installed beside it."""

    runner: Any
    user_settings: Any
    interface: Any


_SESSIONS: Final[list[_Session]] = []


@contextlib.contextmanager
def _environment_kept() -> Generator[None]:
    """Take out the environment's names that importing OpenBB adds.

    OpenBB loads its own dotenv file into ``os.environ`` when it is imported. A
    name it adds there, ``FRED_API_KEY`` say, would then be read by pyeconomics'
    key chain, and by every child process.
    """
    before = frozenset(os.environ)
    try:
        yield
    finally:
        for name in frozenset(os.environ) - before:
            del os.environ[name]


def _session() -> _Session:
    """Load OpenBB once per process and keep its runner."""
    with _LOCK:
        if not _SESSIONS:
            with _environment_kept(), warnings.catch_warnings():
                warnings.simplefilter("ignore")
                from openbb_core.app.command_runner import (  # noqa: PLC0415
                    CommandRunner,
                )
                from openbb_core.app.provider_interface import (  # noqa: PLC0415
                    ProviderInterface,
                )

                runner = CommandRunner()
                _SESSIONS.append(
                    _Session(runner, runner.user_settings, ProviderInterface())
                )
        return _SESSIONS[0]


def _declared(session: _Session, model: str, source: str) -> Mapping[str, Any]:
    """Return the parameters a command's model declares for a source, by name."""
    query = session.interface.map[model].get(source, {}).get("QueryParams", {})
    fields: Mapping[str, Any] = query.get("fields", {})
    return fields


def _arguments(
    session: _Session,
    model: str,
    provider: str,
    parameters: Mapping[str, str],
    window: Mapping[str, str],
) -> dict[str, dict[str, str]]:
    """Sort the parameters as OpenBB's runner takes them, refusing any other."""
    standard = _declared(session, model, "openbb")
    fields = {**standard, **_declared(session, model, provider)}
    unknown = sorted(set(parameters) - set(fields))
    if unknown:
        raise _Refused(code="parameters", names=unknown)
    given = {**parameters, **{k: v for k, v in window.items() if k in fields}}
    missing = sorted(
        name
        for name, field in fields.items()
        if name not in given and field.is_required()
    )
    if missing:
        raise _Refused(code="missing_parameters", names=missing)
    return {
        "standard_params": {k: v for k, v in given.items() if k in standard},
        "extra_params": {k: v for k, v in given.items() if k not in standard},
    }


def _run(
    session: _Session,
    provider: str,
    command: str,
    parameters: Mapping[str, str],
    window: Mapping[str, str],
) -> Any:  # noqa: ANN401 - OpenBB's own result object
    """Run a command OpenBB lists for the provider, with nothing shown."""
    commands = session.runner.command_map
    served = commands.provider_coverage.get(provider)
    if served is None:
        raise _Refused(code="provider")
    route = "/" + command.replace(".", "/")
    if route not in served:
        raise _Refused(code="command")
    arguments = _arguments(
        session, commands.commands_model[route], provider, parameters, window
    )
    # The user's own settings, except that OpenBB prints no warning (it may quote
    # a request) and keeps no record of the arguments with the answer.
    kept = session.user_settings
    quiet = kept.model_copy(
        update={
            "preferences": kept.preferences.model_copy(
                update={"show_warnings": False, "metadata": False}
            )
        }
    )
    # OpenBB keeps the warnings its source gives, by the filters it finds: "always"
    # lets it count them, and recording here lets none past it reach the terminal.
    with warnings.catch_warnings(record=True):
        warnings.simplefilter("always")
        return session.runner.sync_run(
            route, quiet, provider_choices={"provider": provider}, **arguments
        )


def _status_of(error: BaseException) -> int | None:
    """Return the HTTP status an aiohttp or requests failure carries, if any."""
    found = getattr(error, "status", None)
    if not isinstance(found, int):
        found = getattr(getattr(error, "response", None), "status_code", None)
    return found if isinstance(found, int) else None


def _causes(error: BaseException) -> list[BaseException]:
    """Return an error and what it wraps, as OpenBB's errors do."""
    found: list[BaseException] = []
    pending: list[object] = [error]
    while pending and len(found) < 8:  # noqa: PLR2004 - a chain longer is a loop
        item = pending.pop(0)
        if isinstance(item, BaseException) and item not in found:
            found.append(item)
            pending += [getattr(item, "original", None), item.__cause__]
    return found


def _said(item: BaseException, asked: Mapping[str, Any]) -> _Refused | None:
    """Read one of OpenBB's or pydantic's own errors, by its type alone."""
    from openbb_core.app.model.abstract.error import OpenBBError  # noqa: PLC0415
    from openbb_core.provider.utils.errors import (  # noqa: PLC0415
        EmptyDataError,
        UnauthorizedError,
    )
    from pydantic import ValidationError  # noqa: PLC0415

    if isinstance(item, EmptyDataError):
        return _Refused("no_rows")
    if isinstance(item, ValidationError):
        if item.title.endswith("Data"):  # what the source sent, not what was asked
            return _Refused("failed")
        named = {str(part) for error in item.errors() for part in error["loc"]}
        return _Refused("parameters", sorted(named & set(asked)))
    # The first words of OpenBB's own text, before any name or value.
    missing = isinstance(item, OpenBBError) and str(item).startswith(
        "Missing credential"
    )
    if missing or isinstance(item, UnauthorizedError):
        return _Refused("credential")
    return None


def _failure(error: Exception, asked: Mapping[str, Any]) -> _Refused:
    """Reduce OpenBB's failure to a code and plain names; quote none of it."""
    if isinstance(error, _Refused):
        return error
    chain = _causes(error)
    for item in chain:
        known = _said(item, asked)
        if known is not None:
            return known
    statuses = [found for found in map(_status_of, chain) if found is not None]
    if _HTTP_UNAUTHORIZED & set(statuses):
        return _Refused("credential")
    if _HTTP_TOO_MANY in statuses:
        return _Refused("rate_limited")
    if any(status >= _HTTP_SERVER_ERROR for status in statuses) or any(
        isinstance(item, OSError)  # TimeoutError and requests' errors among them
        or type(item).__module__.partition(".")[0] == "aiohttp"
        for item in chain
    ):
        return _Refused("unreachable")
    return _Refused("failed")


def _cell(value: object) -> float | None:
    """Return a number, or ``None`` for a missing one; refuse anything else."""
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int | float | Decimal):
        msg = "not a number"
        raise TypeError(msg)
    number = float(value)
    return number if math.isfinite(number) else None


def _date(value: object) -> str | None:
    """Return a row's day, from a date, a time or an ISO text."""
    if isinstance(value, dt.datetime):
        return value.date().isoformat()
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, str):
        with contextlib.suppress(ValueError):
            return dt.date.fromisoformat(value[:10]).isoformat()
    return None


def _measure(row: object, name: str) -> dict[str, object]:
    """Return a field's unit and display multiplier as its OpenBB model says.

    The multiplier is a word (``"x100"``), because it is about the column: the
    only numbers in an answer are the source's, which a recording replaces.
    """
    field = getattr(type(row), "model_fields", {}).get(name)
    extra = getattr(field, "json_schema_extra", None)
    said = extra if isinstance(extra, dict) else {}
    measure, multiply = said.get("x-unit_measurement"), said.get("x-frontend_multiply")
    plain = isinstance(measure, str) and _NAME.fullmatch(measure) is not None
    number = isinstance(multiply, int | float) and not isinstance(multiply, bool)
    return {
        "measure": measure if plain else None,
        "multiply": f"x{multiply:g}" if number else None,
    }


def _table(answer: Any) -> dict[str, object]:  # noqa: ANN401 - OpenBB's result
    """Return the answer's numbers by date, and the names of what is left out."""
    found = getattr(answer, "results", None)
    listed = found if isinstance(found, list) else [] if found is None else [found]
    if not listed:
        raise _Refused(code="no_rows")
    try:
        rows: list[dict[str, Any]] = [dict(row) for row in listed]
    except (TypeError, ValueError):
        rows = []
    if not rows:
        raise _Refused(code="shape")
    names = list(dict.fromkeys(str(name) for row in rows for name in row))
    index = next(
        (name for name in _DATED_BY if any(_date(row.get(name)) for row in rows)), None
    )
    dated = [(day, row) for row in rows if index and (day := _date(row.get(index)))]
    columns: list[dict[str, object]] = []
    cells: list[list[float | None]] = []
    left_out: list[str] = []
    for name in names:
        if name == index or not _NAME.fullmatch(name):
            continue
        try:
            values = [_cell(row.get(name)) for _, row in dated]
        except TypeError:
            values = []
        if len(columns) < _MAX_COLUMNS and any(value is not None for value in values):
            columns.append({"name": name, **_measure(listed[0], name)})
            cells.append(values)
        else:
            left_out.append(name)
    said = getattr(answer, "warnings", None)
    return {
        "index": index,
        "columns": columns,
        "rows": [
            [day, *(column[at] for column in cells)]
            for at, (day, _) in enumerate(dated)
        ],
        "left_out": left_out,
        "undated": len(rows) - len(dated),
        "warnings": len(said) if isinstance(said, list) else 0,
    }


class OpenBBTransport:
    """Answers the ``openbb`` provider's requests from the OpenBB installed here."""

    def send(
        self, info: ProviderInfo, request: Request, *, key: KeyArgument = None
    ) -> Response:
        """Run the request's command; every gate holds outside a provider too."""
        del key
        modes.require_allowed(info.terms, provider=info.id)
        modes.require_online(provider=info.id)
        require_installed()
        provider, command, parameters = self._validate(request)
        window = dict(request.params)
        session = call_scrubbed(
            _session,
            lambda _: TransportError(
                "OpenBB could not be loaded; run it on its own to read why",
                provider=info.id,
            ),
        )
        refused: _Refused | None = None
        table: dict[str, object] = {}
        try:
            table = _table(_run(session, provider, command, parameters, window))
        except Exception as error:  # noqa: BLE001 - OpenBB raises what its source did
            refused = _failure(error, {**parameters, **window})
        now = dt.datetime.now(dt.UTC)
        if refused is None:
            body = json.dumps(table, allow_nan=False, separators=(",", ":"))
            return Response(200, body.encode(), now)
        told = {"error": refused.code, "names": list(refused.names)}
        return Response(_STATUSES[refused.code], json.dumps(told).encode(), now)

    @staticmethod
    def _validate(request: Request) -> tuple[str, str, dict[str, str]]:
        """Accept only a request the provider itself would build."""
        from pyeconomics.data.providers.base import Query  # noqa: PLC0415
        from pyeconomics.data.providers.openbb import (  # noqa: PLC0415
            OpenBB,
            parse_selection,
        )

        def check() -> tuple[str, str, dict[str, str]]:
            window = dict(request.params)
            query = Query.model_validate(
                {
                    "series": (request.series,),
                    "start": window.get("start_date"),
                    "end": window.get("end_date"),
                }
            )
            if request != OpenBB().build_requests(query)[0]:
                msg = "the OpenBB session's request is outside its declared contract"
                raise ValueError(msg)
            found = parse_selection(query.series[0])
            return found.provider, found.command, dict(found.parameters)

        return call_scrubbed(
            check, lambda message: TransportError(message, provider="openbb")
        )
