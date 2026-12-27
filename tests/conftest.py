# tests/conftest.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Suite-wide test configuration.

Hypothesis profiles, chosen by the ``HYPOTHESIS_PROFILE`` environment variable
(default ``dev``):

- ``ci``: derandomized, so a CI failure reproduces on any machine; no deadline,
  because shared runners time unevenly; and ``print_blob``, so a failure prints
  the ``@reproduce_failure`` blob.
- ``dev``: hypothesis' defaults, randomized, for local runs.

Every test also runs inside ``config_isolation.isolated_configuration``: its
own configuration and cache directories, no provider key or ``PYECONOMICS_*``
variable from the real environment, and an in-memory keyring (the Credential
rule). Request the ``isolated`` fixture for its paths and keyring. A test marked
``live`` keeps the real environment instead: it reads real keys through the key
chain, and only the opt-in live run (``-m live``) selects it.
"""

from __future__ import annotations

import os
from importlib.util import find_spec
from typing import TYPE_CHECKING

import pytest
from cache_support import WallClock
from config_isolation import Home, Isolation
from hypothesis import settings

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

    from openbb_support import Session

settings.register_profile("ci", derandomize=True, deadline=None, print_blob=True)
settings.register_profile("dev")
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "dev"))

# The API fuzz imports Schemathesis, from the fuzz dependency group that only
# ci.yml's api-fuzz job installs; with the group installed, the fuzz marker
# still deselects it unless -m fuzz asks for it.
collect_ignore = [] if find_spec("schemathesis") else ["server/test_api_fuzz.py"]
# Doctest collection imports every module it finds, and these two import OpenBB,
# which would then read the home of whoever runs the tests. OpenBB loads them
# itself, once the ``openbb`` fixture has given it a home of its own.
collect_ignore += [
    "integrations/scripted_openbb_providers.py",
    "integrations/scripted_openbb_routers.py",
]


@pytest.fixture
def wall() -> Iterator[WallClock]:
    """Give the cache a fake wall clock for the test (tests/data/cache)."""
    from pyeconomics.data import cache  # noqa: PLC0415 - imported per test

    clock = WallClock()
    with cache.override(clock=clock):
        yield clock


@pytest.fixture
def home(isolated: Isolation, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Home:
    """Run in an empty working directory, with ``isolated``'s settings and keyring.

    Its helpers write ``pyeconomics.toml`` and the ``.env`` file where the data
    layer looks for them (tests/data/credentials).
    """
    work_dir = tmp_path / "work"
    work_dir.mkdir()
    monkeypatch.chdir(work_dir)
    return Home(isolated, work_dir)


@pytest.fixture(scope="session")
def openbb(tmp_path_factory: pytest.TempPathFactory) -> Iterator[Session]:
    """Load the real core beside the scripted extensions, in a home of its own.

    One for the whole run, because OpenBB can be loaded only once in a process
    (tests/integrations).
    """
    from openbb_support import prepared  # noqa: PLC0415 - most runs need none of it

    with prepared(tmp_path_factory.mktemp("openbb")) as session:
        yield session
