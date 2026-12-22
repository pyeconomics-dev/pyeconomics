# src/pyeconomics/data/usage/notices.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The first-use terms notice of a paid source (ADR-0014 decision 7).

The first time a ``byok`` or ``premium-local`` provider is used under a given
date of its terms, :func:`issue` warns once (``terms_notice``): the provider, its
terms page, and the rules that bind the user. ``notices.json`` beside the cache
(:func:`~pyeconomics.data.config.cache_dir`), an owner-only file made on the
first notice, records each provider's id and the terms date it was shown
under, so the notice returns only when a provider's terms date changes. The
file holds those two things and nothing else. One that cannot be read is
treated as empty, and one that cannot be written leaves the notice to show
again in the next process; in a browser nothing is written.

Examples
--------
>>> FILE_NAME
'notices.json'

"""

from __future__ import annotations

import contextlib
import json
import os
import re
import sys
import threading
import warnings
from pathlib import Path
from typing import TYPE_CHECKING, Final

from pyeconomics.core.provenance import LicenceClass
from pyeconomics.data.config import cache_dir
from pyeconomics.data.errors import DataWarning
from pyeconomics.data.terms import CachePolicy

if TYPE_CHECKING:
    from pyeconomics.data.providers.base import ProviderInfo

__all__ = ["FILE_NAME", "issue", "path", "shown"]

#: The state file's name inside the cache directory.
FILE_NAME: Final = "notices.json"
#: The largest state file read, in bytes.
_MAX_BYTES: Final = 64 * 1024
_VENDOR: Final = frozenset({LicenceClass.BYOK, LicenceClass.PREMIUM_LOCAL})
_POSIX: Final = os.name == "posix"
_BROWSER: Final = sys.platform == "emscripten"
_OWNER_ONLY: Final = 0o600
_PRIVATE_DIRECTORY: Final = 0o700
_PROVIDER: Final = re.compile(r"[a-z][a-z0-9_]{0,63}")
_DATE: Final = re.compile(r"\d{4}-\d{2}-\d{2}")
_PACKAGE_DIR: Final = str(Path(__file__).parents[2])
_LOCK: Final = threading.Lock()
# The (provider, terms date) pairs this process has already shown or found.
_SHOWN: set[tuple[str, str]] = set()


def path() -> Path:
    """Return the state file's path. Nothing is created."""
    return cache_dir() / FILE_NAME


def _read(file: Path) -> dict[str, str]:
    """Return the recorded terms date of each provider; anything unreadable is none."""
    try:
        with file.open("rb") as handle:
            data = handle.read(_MAX_BYTES + 1)
    except OSError:
        return {}
    if len(data) > _MAX_BYTES:
        return {}
    try:
        parsed = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return {}
    notices = parsed.get("notices") if isinstance(parsed, dict) else None
    if not isinstance(notices, dict):
        return {}
    return {
        provider: day
        for provider, day in notices.items()
        if isinstance(provider, str)
        and _PROVIDER.fullmatch(provider)
        and isinstance(day, str)
        and _DATE.fullmatch(day)
    }


def _write(file: Path, notices: dict[str, str]) -> None:
    """Replace the state file with an owner-only one; a failure leaves it."""
    body = json.dumps(
        {"version": 1, "notices": dict(sorted(notices.items()))},
        separators=(",", ":"),
    ).encode()
    temporary = file.with_name(f".{FILE_NAME}.{os.getpid()}.tmp")
    with contextlib.suppress(OSError):
        file.parent.mkdir(parents=True, exist_ok=True, mode=_PRIVATE_DIRECTORY)
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_BINARY", 0)
        descriptor = os.open(temporary, flags, _OWNER_ONLY)
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(body)
        if _POSIX:
            temporary.chmod(_OWNER_ONLY)
        temporary.replace(file)
    with contextlib.suppress(OSError):
        temporary.unlink(missing_ok=True)


def shown(provider: str) -> str | None:
    """Return the terms date a provider's notice was last shown under, or ``None``."""
    return _read(path()).get(provider)


def _message(info: ProviderInfo) -> str:
    terms = info.terms
    if terms.cache is CachePolicy.FORBIDDEN:  # no setting stores such a source
        storage = "never keeps any of it on disk, whatever cache_licensed says"
    else:
        storage = "keeps none of it on disk unless you turn cache_licensed on"
    return (
        f"{info.name} ({info.id}) is {terms.licence.value} data, yours to use only "
        f"under its terms ({terms.terms_url}, read {terms.checked.isoformat()}) "
        f"and your plan: pyeconomics {storage}, never sends it to a hosted "
        "service, and hands it to a "
        f"language model only as its terms say (llm_use {terms.llm_use.value}); "
        f"the attribution it asks for is {terms.attribution!r}"
    )


def issue(info: ProviderInfo) -> None:
    """Warn ``terms_notice`` the first time a paid source is used under its terms date.

    Nothing for a source of any other class. The notice shows once per
    provider and terms date, across processes, and again when the date changes.
    """
    if info.terms.licence not in _VENDOR:
        return
    day = info.terms.checked.isoformat()
    key = (info.id, day)
    with _LOCK:
        if key in _SHOWN:
            return
    file = None if _BROWSER else path()
    if file is not None and _read(file).get(info.id) == day:
        with _LOCK:
            _SHOWN.add(key)
        return
    warnings.warn(
        DataWarning("terms_notice", _message(info)),
        stacklevel=2,
        skip_file_prefixes=(_PACKAGE_DIR,),
    )
    with _LOCK:
        _SHOWN.add(key)
    if file is not None:
        # Read again just before writing, so another process's entries stay.
        _write(file, {**_read(file), info.id: day})


def reset() -> None:
    """Forget what this process has shown; the test suite calls this."""
    with _LOCK:
        _SHOWN.clear()
