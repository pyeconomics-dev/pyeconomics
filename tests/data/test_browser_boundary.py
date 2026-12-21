# tests/data/test_browser_boundary.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""In a browser the HTTPS transport refuses and the cache keeps nothing (#114, #116).

The transport and the store each read ``sys.platform == "emscripten"`` once, into
a module constant, so these tests patch both constants to run the browser's path
on CPython. They run ``scripts/browser_boundary.py``'s two checks, which ci.yml's
``pyodide`` job runs in Pyodide itself, and the pieces around them.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from fakes import BANNED, FakePool
from toys import ToyJson

from pyeconomics.data import (
    BrowserFetchError,
    ProviderInfo,
    Query,
    TransportError,
    cache,
    config,
)
from pyeconomics.data.cache import store
from pyeconomics.data.errors import LOCAL_APP
from pyeconomics.data.transport import http
from pyeconomics.data.transport.base import Request
from pyeconomics.surfaces.problems import problem_for

if TYPE_CHECKING:
    from types import ModuleType

    from pyeconomics.data.credentials import KeyArgument
    from pyeconomics.data.transport.base import Response

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "browser_boundary.py"


@pytest.fixture
def boundary() -> ModuleType:
    spec = importlib.util.spec_from_file_location("browser_boundary", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def browser(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
    """Run as Pyodide does, with a cache directory that does not exist yet."""
    monkeypatch.setattr(http, "_BROWSER", True)
    monkeypatch.setattr(store, "_BROWSER", True)
    where = tmp_path / "not-yet" / "cache"
    monkeypatch.setenv("PYECONOMICS_CACHE_DIR", str(where))
    config.reset()
    cache.reset()
    return where


def test_the_script_refuses_to_run_outside_a_browser(
    boundary: ModuleType, capsys: pytest.CaptureFixture[str]
) -> None:
    assert boundary.main() == 2
    assert capsys.readouterr().out.startswith("refused: this checks Pyodide")


@pytest.mark.usefixtures("browser")
def test_the_scripts_fetch_check_passes_in_a_browser(
    boundary: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The check proves nothing loaded urllib3; this process loaded it long ago.
    for name in [name for name in sys.modules if name.split(".")[0] == "urllib3"]:
        monkeypatch.delitem(sys.modules, name)
    boundary.check_fetch()


def test_the_scripts_cache_check_passes_in_a_browser(
    boundary: ModuleType, browser: Path
) -> None:
    boundary.check_cache()
    assert not browser.parent.exists()


def test_the_scripts_checks_fail_outside_a_browser(boundary: ModuleType) -> None:
    with pytest.raises(AssertionError, match="expected the refusal"):
        boundary.check_cache()


@pytest.mark.usefixtures("browser")
def test_send_refuses_before_any_request() -> None:
    pool = FakePool(BANNED)
    request = Request(host=ToyJson.info.hosts[0], path="/v1/observations")
    with pytest.raises(BrowserFetchError) as refused:
        http.HttpTransport(pool=pool).send(ToyJson.info, request, key="k" * 24)
    assert pool.calls == []
    error = refused.value
    assert isinstance(error, TransportError)
    assert error.provider == "toy_json"
    assert LOCAL_APP in str(error)
    problem = problem_for(error)
    assert (problem.slug, problem.status, problem.exit_code) == (
        "browser-cannot-fetch",
        501,
        7,
    )
    # The problem carries the refusal's own words, which point to the app.
    assert problem.detail == str(error)
    assert "cross-origin" in problem.detail


@pytest.mark.usefixtures("browser")
def test_a_provider_fetch_is_refused_and_the_cache_stays_shut(browser: Path) -> None:
    pool = FakePool(BANNED)
    with pytest.raises(BrowserFetchError):
        ToyJson().fetch(
            Query(series=("TOYRATE",)),
            key="k" * 24,
            transport=http.HttpTransport(pool=pool),
        )
    assert pool.calls == []
    assert not browser.parent.exists()
    assert cache.info().exists is False


@pytest.mark.usefixtures("browser")
def test_another_transport_still_runs_and_nothing_is_cached(browser: Path) -> None:
    from stubs import answer  # noqa: PLC0415

    body = (
        b'{"title": "Toy policy rate", "units": "Percent", "frequency": "monthly",'
        b' "seasonal_adjustment": "NSA",'
        b' "observations": [{"date": "2025-01-01", "value": "4.50"}]}'
    )

    class Answering:
        """A transport of the user's own, as a page might bring."""

        def send(
            self,
            info: ProviderInfo,
            request: Request,
            *,
            key: KeyArgument = None,
        ) -> Response:
            del info, request, key
            return answer(200, body, **{"content-type": "application/json"})

    series = ToyJson().fetch(
        Query(series=("TOYRATE",)), key="k" * 24, transport=Answering()
    )
    assert len(series) == 1
    assert not browser.parent.exists()


def test_the_browser_flags_follow_the_platform() -> None:
    assert http._BROWSER is (sys.platform == "emscripten")  # noqa: SLF001
    assert store._BROWSER is (sys.platform == "emscripten")  # noqa: SLF001
