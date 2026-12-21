# src/pyeconomics/data/usage/ledger.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The usage ledger: a vendor's calls and symbols, counted on the user's machine.

ADR-0014 decision 6. One SQLite file, ``usage.sqlite3`` beside the cache
(:func:`~pyeconomics.data.config.cache_dir`), created on the first call it
counts and readable by its owner only. It counts each provider's calls per UTC
hour, day and month, under the plan in force, and the month's unique symbols as
salted digests (HMAC-SHA256 under a random salt the file keeps), never the
symbols themselves. It holds provider ids, plan names, periods and counts:
never a key, a URL, a query, a series id or a value. Every statement is
parameterized, and old periods are pruned as new ones are written.

Several processes may count at once: each write is one immediate transaction.
A ledger that cannot be used is reported once per process
(``usage_ledger_unavailable``) and counts nothing, so a vendor's own limits are
the only ones left; in a browser nothing is made at all.

Examples
--------
>>> FILE_NAME
'usage.sqlite3'

"""

from __future__ import annotations

import contextlib
import datetime as dt
import hmac
import os
import secrets
import sys
import threading
import warnings
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Final

from pyeconomics.core._fields import identifier
from pyeconomics.data.config import cache_dir
from pyeconomics.data.errors import DataWarning

if TYPE_CHECKING:
    import sqlite3
    from collections.abc import Generator, Iterable

__all__ = [
    "FILE_NAME",
    "SCHEMA_VERSION",
    "Usage",
    "Used",
    "listing",
    "override",
    "path",
    "record",
    "used",
]

#: The ledger file's name inside the cache directory.
FILE_NAME: Final = "usage.sqlite3"
#: The schema this code reads and writes.
SCHEMA_VERSION: Final = 1
#: How long a connection waits for another process's lock.
_BUSY_SECONDS: Final = 10.0
_POSIX: Final = os.name == "posix"
_BROWSER: Final = sys.platform == "emscripten"
_OWNER_ONLY: Final = 0o600
_PRIVATE_DIRECTORY: Final = 0o700
_OTHERS: Final = 0o077
# How far back each period is kept.
_KEEP_HOURS: Final = dt.timedelta(hours=48)
_KEEP_DAYS: Final = dt.timedelta(days=62)
_KEEP_MONTHS: Final = 13
_PERIODS: Final = ("hour", "day", "month")
_PACKAGE_DIR: Final = str(Path(__file__).parents[2])

_CREATE: Final = (
    "CREATE TABLE IF NOT EXISTS meta (name TEXT PRIMARY KEY, value TEXT NOT NULL)",
    (
        "CREATE TABLE IF NOT EXISTS calls (provider TEXT NOT NULL, period TEXT NOT"
        " NULL, bucket TEXT NOT NULL, plan TEXT NOT NULL, count INTEGER NOT NULL,"
        " PRIMARY KEY (provider, period, bucket))"
    ),
    (
        "CREATE TABLE IF NOT EXISTS symbols (provider TEXT NOT NULL, month TEXT NOT"
        " NULL, digest TEXT NOT NULL, PRIMARY KEY (provider, month, digest))"
    ),
)
_TABLES: Final = "SELECT name FROM sqlite_master WHERE type = 'table'"
_META: Final = "SELECT value FROM meta WHERE name = ?"
_SET_META: Final = "INSERT OR IGNORE INTO meta (name, value) VALUES (?, ?)"
_COUNT: Final = (
    "SELECT plan, count FROM calls WHERE provider = ? AND period = ? AND bucket = ?"
)
_ADD: Final = (
    "INSERT INTO calls (provider, period, bucket, plan, count) VALUES (?, ?, ?, ?, ?)"
    " ON CONFLICT (provider, period, bucket)"
    " DO UPDATE SET count = count + excluded.count, plan = excluded.plan"
)
_PRUNE: Final = "DELETE FROM calls WHERE period = ? AND bucket < ?"
_SYMBOLS: Final = "SELECT COUNT(*) FROM symbols WHERE provider = ? AND month = ?"
_HAS_SYMBOL: Final = (
    "SELECT 1 FROM symbols WHERE provider = ? AND month = ? AND digest = ?"
)
_ADD_SYMBOL: Final = (
    "INSERT OR IGNORE INTO symbols (provider, month, digest) VALUES (?, ?, ?)"
)
_PRUNE_SYMBOLS: Final = "DELETE FROM symbols WHERE month < ?"
_PROVIDERS: Final = "SELECT DISTINCT provider FROM calls ORDER BY provider"

_NOW: ContextVar[dt.datetime | None] = ContextVar("usage_now", default=None)
_LOCK: Final = threading.Lock()
_STATE: dict[str, bool] = {"reported": False}


@dataclass(frozen=True, slots=True)
class Used:
    """What a provider has used in the current day and month."""

    day: int
    """Calls in the current UTC day."""
    month: int
    """Calls in the current UTC month."""
    symbols: int
    """Unique symbols in the current month."""
    new_symbols: int
    """How many of the symbols asked about the month has not seen yet."""


@dataclass(frozen=True, slots=True)
class Usage:
    """One provider's line of ``pyeconomics data usage``: counts only."""

    provider: str
    plan: str
    """The plan the last call was counted under."""
    hour: int
    day: int
    month: int
    symbols: int
    """Unique symbols this month."""


@contextlib.contextmanager
def override(*, now: dt.datetime) -> Generator[None]:
    """Count as if the time were ``now`` (an aware time), inside the block."""
    if now.tzinfo is None:
        msg = "the ledger's time is an aware time"
        raise ValueError(msg)
    token = _NOW.set(now)
    try:
        yield
    finally:
        _NOW.reset(token)


def _now() -> dt.datetime:
    held = _NOW.get()
    return (held or dt.datetime.now(dt.UTC)).astimezone(dt.UTC)


def _buckets(now: dt.datetime) -> dict[str, str]:
    return {
        "hour": now.strftime("%Y-%m-%dT%H"),
        "day": now.strftime("%Y-%m-%d"),
        "month": now.strftime("%Y-%m"),
    }


def _months_back(now: dt.datetime, months: int) -> str:
    index = now.year * 12 + now.month - 1 - months
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def path() -> Path:
    """Return the ledger file's path. Nothing is created."""
    return cache_dir() / FILE_NAME


def _report(failure: str) -> None:
    """Say once per process that the ledger cannot be used."""
    with _LOCK:
        first = not _STATE["reported"]
        _STATE["reported"] = True
    if first:
        warnings.warn(
            DataWarning(
                "usage_ledger_unavailable",
                f"the usage ledger cannot be used ({failure}), so calls to paid "
                "sources are not counted in this process; the vendors' own "
                "limits still apply",
            ),
            stacklevel=2,
            skip_file_prefixes=(_PACKAGE_DIR,),
        )


def reset() -> None:
    """Forget that the ledger was reported unusable; the test suite calls this."""
    with _LOCK:
        _STATE["reported"] = False


def _create(file: Path) -> None:
    """Make the directory and an empty, owner-only file."""
    file.parent.mkdir(parents=True, exist_ok=True, mode=_PRIVATE_DIRECTORY)
    flags = os.O_WRONLY | os.O_CREAT | getattr(os, "O_BINARY", 0)
    os.close(os.open(file, flags, _OWNER_ONLY))


def _private(file: Path) -> None:
    """Make an existing file owner-only on POSIX (Windows uses the profile)."""
    if _POSIX:
        with contextlib.suppress(OSError):
            if file.stat().st_mode & _OTHERS:
                file.chmod(_OWNER_ONLY)


class _Unusable(Exception):  # noqa: N818 - internal signal, never raised out
    """The file is not a ledger this code can use."""


@contextlib.contextmanager
def _session(*, create: bool) -> Generator[sqlite3.Connection | None]:
    """Open the ledger for one operation, or yield ``None`` when there is none."""
    if _BROWSER:
        yield None
        return
    file = path()
    if not create and not file.is_file():
        yield None
        return
    import sqlite3 as driver  # noqa: PLC0415 - imported when first needed

    if not file.exists():
        _create(file)
    _private(file)
    connection = driver.connect(str(file), timeout=_BUSY_SECONDS, isolation_level=None)
    try:
        tables = {row[0] for row in connection.execute(_TABLES)}
        if not tables and create:
            connection.execute("BEGIN IMMEDIATE")
            for statement in _CREATE:
                connection.execute(statement)
            connection.execute(_SET_META, ("schema", str(SCHEMA_VERSION)))
            connection.execute(_SET_META, ("salt", secrets.token_hex(32)))
            connection.execute("COMMIT")
            tables = {"meta", "calls", "symbols"}
        if not tables:
            yield None
            return
        if not {"meta", "calls", "symbols"} <= tables:
            raise _Unusable
        row = connection.execute(_META, ("schema",)).fetchone()
        if row is None or row[0] != str(SCHEMA_VERSION):
            raise _Unusable
        yield connection
    finally:
        connection.close()


def _salt(connection: sqlite3.Connection) -> bytes:
    row = connection.execute(_META, ("salt",)).fetchone()
    try:
        return bytes.fromhex(row[0])
    except (TypeError, ValueError):
        raise _Unusable from None


def _digest(salt: bytes, provider: str, symbol: str) -> str:
    message = f"{provider}\x00{symbol}".encode()
    return hmac.new(salt, message, "sha256").hexdigest()


def _count(
    connection: sqlite3.Connection, provider: str, period: str, bucket: str
) -> int:
    row = connection.execute(_COUNT, (provider, period, bucket)).fetchone()
    count = None if row is None else row[1]
    return count if isinstance(count, int) and count >= 0 else 0


def used(provider: str, symbols: Iterable[str] = ()) -> Used:
    """Return a provider's calls this day and month, and its month's symbols.

    ``new_symbols`` says how many of ``symbols`` the month has not seen. A
    ledger that does not exist has counted nothing, and is not created.
    """
    checked = identifier(provider, "provider")
    wanted = tuple(dict.fromkeys(symbols))
    now = _now()
    buckets = _buckets(now)
    failure = ""
    try:
        with _session(create=False) as connection:
            if connection is None:
                return Used(0, 0, 0, len(wanted))
            salt = _salt(connection)
            month = buckets["month"]
            symbol_count = connection.execute(_SYMBOLS, (checked, month)).fetchone()[0]
            new = sum(
                connection.execute(
                    _HAS_SYMBOL, (checked, month, _digest(salt, checked, symbol))
                ).fetchone()
                is None
                for symbol in wanted
            )
            return Used(
                _count(connection, checked, "day", buckets["day"]),
                _count(connection, checked, "month", month),
                symbol_count if isinstance(symbol_count, int) else 0,
                new,
            )
    except _Unusable:
        failure = "it is not a pyeconomics usage ledger"
    except Exception as error:  # noqa: BLE001 - any driver or file failure
        failure = type(error).__name__
    _report(failure)
    return Used(0, 0, 0, len(wanted))


def record(
    provider: str, plan: str, *, calls: int, symbols: Iterable[str] = ()
) -> None:
    """Count a provider's calls under a plan, and the month's new symbols.

    Creates the ledger on the first call it counts.
    """
    checked = identifier(provider, "provider")
    plan_name = identifier(plan, "plan")
    wanted = tuple(dict.fromkeys(symbols))
    now = _now()
    buckets = _buckets(now)
    failure = ""
    try:
        with _session(create=True) as connection:
            if connection is None:
                return
            salt = _salt(connection)
            connection.execute("BEGIN IMMEDIATE")
            try:
                for period in _PERIODS:
                    connection.execute(
                        _ADD, (checked, period, buckets[period], plan_name, calls)
                    )
                for symbol in wanted:
                    connection.execute(
                        _ADD_SYMBOL,
                        (checked, buckets["month"], _digest(salt, checked, symbol)),
                    )
                connection.execute(
                    _PRUNE, ("hour", _buckets(now - _KEEP_HOURS)["hour"])
                )
                connection.execute(_PRUNE, ("day", _buckets(now - _KEEP_DAYS)["day"]))
                connection.execute(_PRUNE, ("month", _months_back(now, _KEEP_MONTHS)))
                connection.execute(_PRUNE_SYMBOLS, (buckets["month"],))
            except BaseException:
                connection.execute("ROLLBACK")
                raise
            connection.execute("COMMIT")
            return
    except _Unusable:
        failure = "it is not a pyeconomics usage ledger"
    except Exception as error:  # noqa: BLE001 - any driver or file failure
        failure = type(error).__name__
    _report(failure)


def listing(provider: str | None = None) -> tuple[Usage, ...]:
    """Return each counted provider's usage this hour, day and month.

    Raises
    ------
    InputError
        If ``provider`` is not snake_case.
    """
    wanted = None if provider is None else identifier(provider, "provider")
    now = _now()
    buckets = _buckets(now)
    failure = ""
    try:
        with _session(create=False) as connection:
            if connection is None:
                return ()
            providers = [
                row[0]
                for row in connection.execute(_PROVIDERS)
                if isinstance(row[0], str) and wanted in {None, row[0]}
            ]
            lines = []
            for name in providers:
                row = connection.execute(
                    _COUNT, (name, "month", buckets["month"])
                ).fetchone()
                plan = row[0] if row is not None and isinstance(row[0], str) else "-"
                symbol_count = connection.execute(
                    _SYMBOLS, (name, buckets["month"])
                ).fetchone()[0]
                lines.append(
                    Usage(
                        provider=name,
                        plan=plan,
                        hour=_count(connection, name, "hour", buckets["hour"]),
                        day=_count(connection, name, "day", buckets["day"]),
                        month=_count(connection, name, "month", buckets["month"]),
                        symbols=symbol_count if isinstance(symbol_count, int) else 0,
                    )
                )
            return tuple(lines)
    except _Unusable:
        failure = "it is not a pyeconomics usage ledger"
    except Exception as error:  # noqa: BLE001 - any driver or file failure
        failure = type(error).__name__
    _report(failure)
    return ()
