# tests/integrations/openbb_support.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""An OpenBB of the tests' own: the real core, scripted extensions, a made-up home.

OpenBB works out where its files are when it is first imported, and keeps one
runner and one registry of extensions for the life of the process. So
:func:`prepared` sets all of that up once, before that first import: a home
directory of its own (OpenBB would otherwise read the settings of whoever runs
the tests), a distribution whose entry points name the ``scripted_openbb_*``
modules, and two canaries planted where OpenBB, and nothing else, looks for a
credential.

``tests/conftest.py`` makes it a session fixture, and ``build_openbb_cassettes.py``
uses it to write the provider's cassettes.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import importlib
import importlib.util
import json
import os
import secrets
import sys
import warnings
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final
from urllib.parse import quote, quote_plus

if TYPE_CHECKING:
    from collections.abc import Generator, Mapping
    from types import ModuleType

    from pyeconomics.data.credentials import KeyArgument
    from pyeconomics.data.providers.base import ProviderInfo
    from pyeconomics.data.transport.base import Request, Response

__all__ = [
    "CASSETTES",
    "DOTENV_NAME",
    "RECORDED",
    "FixedClock",
    "Session",
    "UnknownKey",
    "build_cassettes",
    "command",
    "loaded",
    "no_credential",
    "prepared",
    "recorder",
]

CASSETTES: Final = (
    Path(__file__).parents[1] / "providers" / "cassettes" / "openbb"
).resolve()
_RECORDER: Final = Path(__file__).parents[2] / "scripts" / "record_cassettes.py"
#: The time every cassette of the scripted OpenBB says it was recorded.
RECORDED: Final = dt.datetime(2026, 12, 25, 12, tzinfo=dt.UTC)
#: The variable planted in OpenBB's own dotenv file. pyeconomics' key chain reads
#: a variable of this name, so it is the one that must not stay in the process.
DOTENV_NAME: Final = "FRED_API_KEY"
_ENTRY_POINTS: Final = """\
[openbb_core_extension]
{routers}

[openbb_provider_extension]
{providers}
"""


@dataclass(frozen=True)
class UnknownKey:
    """A random key pyeconomics was never told of, so nothing scrubs it.

    A ``Canary`` is registered with the redaction layer, which would hide a leak
    of OpenBB's credential from the check: this one is not.
    """

    value: str = field(default_factory=lambda: secrets.token_hex(20), repr=False)

    def needles(self) -> tuple[str, ...]:
        """The key and the forms URL encoding gives it."""
        value = self.value
        return tuple(dict.fromkeys((value, quote(value, safe=""), quote_plus(value))))


@dataclass(frozen=True)
class Session:
    """The OpenBB the tests share, and what was planted in it."""

    home: Path
    credential: UnknownKey
    """In OpenBB's settings file, as the user's ``fmp`` key."""
    dotenv: UnknownKey
    """In OpenBB's dotenv file, under :data:`DOTENV_NAME`."""
    variables_added: tuple[str, ...]
    """The environment's names that loading OpenBB through the bridge left behind."""


def _write_distribution(root: Path) -> None:
    """Write the metadata that makes the scripted modules installed extensions."""
    # Named here, not imported: importing the modules would import OpenBB.
    routers = ("famafrench", "federal_reserve", "economy", "equity")
    providers = ("famafrench", "federal_reserve", "bls", "fmp", "toybox")
    info = root / "scripted_openbb-1.0.dist-info"
    info.mkdir(parents=True)
    (info / "METADATA").write_bytes(
        b"Metadata-Version: 2.1\nName: scripted-openbb\nVersion: 1.0\n"
    )
    (info / "entry_points.txt").write_bytes(
        _ENTRY_POINTS.format(
            routers="\n".join(
                f"{n} = scripted_openbb_routers:{n}_router" for n in routers
            ),
            providers="\n".join(
                f"{n} = scripted_openbb_providers:{n}" for n in providers
            ),
        ).encode()
    )


def _write_home(home: Path, credential: UnknownKey, dotenv: UnknownKey) -> None:
    """Plant the canaries where OpenBB keeps a user's settings and variables."""
    settings = home / ".openbb_platform"
    settings.mkdir(parents=True)
    (settings / "user_settings.json").write_bytes(
        json.dumps({"credentials": {"fmp_api_key": credential.value}}).encode()
    )
    (settings / ".env").write_bytes(f"{DOTENV_NAME}={dotenv.value}\n".encode())


@contextlib.contextmanager
def _patched(values: Mapping[str, str | None]) -> Generator[None]:
    """Set environment variables (``None`` removes one), then put them back."""

    def put(name: str, value: str | None) -> None:
        if value is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = value

    before = {name: os.environ.get(name) for name in values}
    for name, value in values.items():
        put(name, value)
    try:
        yield
    finally:
        for name, value in before.items():
            put(name, value)


@contextlib.contextmanager
def prepared(root: Path) -> Generator[Session]:
    """Set up the scripted OpenBB under ``root``, and load it through the bridge.

    Raises
    ------
    AssertionError
        If OpenBB was imported before: it would have read the real home.
    """
    loaded = sorted(name for name in sys.modules if name.startswith("openbb"))
    if [name for name in loaded if name.partition(".")[0] == "openbb_core"]:
        msg = "OpenBB was imported before its home directory was set for the tests"
        raise AssertionError(msg)
    from pyeconomics.data.transport import openbb as bridge  # noqa: PLC0415

    home, site = root / "home", str(root / "site")
    credential, dotenv = UnknownKey(), UnknownKey()
    _write_distribution(root / "site")
    _write_home(home, credential, dotenv)
    # OpenBB takes every variable that ends in API_KEY for a credential, so the
    # keys of whoever runs the tests are out of its reach while it loads.
    keys = {name: None for name in os.environ if name.upper().endswith("API_KEY")}
    own = {"HOME": str(home), "USERPROFILE": str(home), "OPENBB_AUTO_BUILD": "false"}
    sys.path.insert(0, site)
    importlib.invalidate_caches()
    try:
        with _patched({**keys, **own}), warnings.catch_warnings():
            warnings.simplefilter("ignore")
            before = frozenset(os.environ)
            bridge._session()  # noqa: SLF001 - the one place OpenBB is imported
            added = tuple(sorted(frozenset(os.environ) - before))
        yield Session(home, credential, dotenv, added)
    finally:
        sys.path.remove(site)


def loaded() -> Any:
    """Return the bridge's loaded OpenBB: its runner, settings and interface."""
    from pyeconomics.data.transport import openbb as bridge  # noqa: PLC0415

    return bridge._session()  # noqa: SLF001 - what the tests look into


def command(route: str, **arguments: object) -> Any:
    """Run a command through OpenBB's own runner, as ``obb.<route>`` does."""
    openbb = loaded()
    return openbb.runner.sync_run(route, openbb.user_settings, **arguments)


@contextlib.contextmanager
def no_credential() -> Generator[None]:
    """Take the planted credential out of OpenBB's settings for the body."""
    from pyeconomics.data.transport import openbb as bridge  # noqa: PLC0415

    openbb = loaded()
    kept = openbb.user_settings
    without = kept.model_copy(
        update={
            "credentials": kept.credentials.model_copy(update={"fmp_api_key": None})
        }
    )
    bridge._SESSIONS[0] = openbb._replace(user_settings=without)  # noqa: SLF001
    try:
        yield
    finally:
        bridge._SESSIONS[0] = openbb  # noqa: SLF001


class FixedClock:
    """The bridge's transport, its answers stamped with one time.

    A cassette holds no clock of the run that wrote it, so building it again
    gives the same bytes.
    """

    def __init__(self, now: dt.datetime) -> None:
        self._now = now

    def send(
        self, info: ProviderInfo, request: Request, *, key: KeyArgument = None
    ) -> Response:
        """Send through OpenBB and put the fixed time on the answer."""
        from pyeconomics.data.transport.openbb import (  # noqa: PLC0415
            OpenBBTransport,
        )

        answer = OpenBBTransport().send(info, request, key=key)
        return replace(answer, retrieved_at=self._now)


def recorder() -> ModuleType:
    """Load scripts/record_cassettes.py, which every recorded cassette goes through."""
    spec = importlib.util.spec_from_file_location("record_cassettes", _RECORDER)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build_cassettes() -> dict[str, bytes]:
    """Return every case's cassette by its name, as the scripted OpenBB answers."""
    from pyeconomics.data.providers.openbb import OpenBB  # noqa: PLC0415

    script = recorder()
    with no_credential():
        return {
            case.name: script.record_case(
                OpenBB(), case, FixedClock(RECORDED), RECORDED
            ).document()
            for case in OpenBB.cases
        }
