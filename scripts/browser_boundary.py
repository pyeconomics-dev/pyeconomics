# scripts/browser_boundary.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""Prove what pyeconomics refuses in a browser (issues #114 and #116).

ci.yml's ``pyodide`` job runs this in Pyodide, from a directory outside the
checkout, against the built wheel. Under Emscripten a page may read another site
only when that site allows it, and no proxy can be set, so the HTTPS transport
refuses before any request and the cache keeps nothing. This attempts one of each:

1. **A fetch.** A registered provider's fetch through the default transport, and
   a request straight to ``HttpTransport.send`` over a pool that fails the run if
   it is ever asked, must each raise ``BrowserFetchError``, a ``TransportError``
   whose message names the browser's limits (the cross-origin rules, no proxy)
   and the local app, and whose problem is ``browser-cannot-fetch`` (501, exit
   7). Nothing may have imported urllib3.
2. **A cache write.** ``Store.write`` must raise ``BrowserStoreError``; the
   cache's own ``save`` must keep nothing; ``info``, ``entries`` and ``clear``
   must find nothing; and no cache file or directory may exist afterwards.

It prints one line per check and exits 0 when every check passes, 1 when one
fails and 2 when it is not running under Emscripten, so a run on the wrong
interpreter can never pass. ``tests/data/test_browser_boundary.py`` runs both
checks on CPython with the browser flags patched. Usage, in Pyodide::

    python browser_boundary.py
"""

from __future__ import annotations

import datetime as dt
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, NoReturn

#: The provider whose fetch is attempted: keyless and hosted-safe, so nothing
#: but the browser refuses it.
PROVIDER = "treasury"
_WHEN = dt.datetime(2026, 12, 2, 12, 0, tzinfo=dt.UTC)


class _Refusing:
    """A connection pool that fails the run if any request reaches it."""

    def request(self, *_args: object, **_kwargs: object) -> NoReturn:
        msg = "a request reached the connection pool in a browser"
        raise AssertionError(msg)


def _fail(message: str) -> NoReturn:
    """Fail the check: an explicit raise, which ``python -O`` keeps."""
    raise AssertionError(message)


def _require(condition: bool, message: str) -> None:  # noqa: FBT001 - a check
    if not condition:
        _fail(message)


def _expect_refusal(error: BaseException | None, provider: str) -> None:
    from pyeconomics.data import BrowserFetchError, TransportError  # noqa: PLC0415
    from pyeconomics.data.errors import LOCAL_APP  # noqa: PLC0415
    from pyeconomics.surfaces.problems import problem_for  # noqa: PLC0415

    if not isinstance(error, BrowserFetchError):
        _fail(f"expected the refusal, not {type(error).__name__}")
    _require(isinstance(error, TransportError), "the refusal is no TransportError")
    _require(error.provider == provider, "the refusal names another provider")
    message = str(error)
    for words in ("cross-origin", "no proxy", LOCAL_APP):
        _require(words in message, f"the refusal does not say {words!r}")
    problem = problem_for(error)
    found = (problem.slug, problem.status, problem.exit_code)
    _require(found == ("browser-cannot-fetch", 501, 7), f"its problem is {found}")


def check_fetch() -> None:
    """Attempt a fetch: it must be refused before any request or urllib3."""
    from pyeconomics.data import registry  # noqa: PLC0415
    from pyeconomics.data.transport.base import Request  # noqa: PLC0415
    from pyeconomics.data.transport.http import HttpTransport  # noqa: PLC0415

    provider = registry.get(PROVIDER)
    case = next(case for case in provider.cases if case.expect is None)
    raised: BaseException | None = None
    try:
        provider.run_case(case)
    except Exception as error:  # noqa: BLE001 - the refusal is checked below
        raised = error
    _expect_refusal(raised, PROVIDER)

    info = provider.info
    raised = None
    try:
        HttpTransport(pool=_Refusing()).send(
            info, Request(host=info.hosts[0], path="/")
        )
    except Exception as error:  # noqa: BLE001 - the refusal is checked below
        raised = error
    _expect_refusal(raised, PROVIDER)
    _require("urllib3" not in sys.modules, "a fetch in a browser imported urllib3")


def _series(info: Any) -> Any:  # noqa: ANN401 - a ProviderInfo, then a Series
    from pyeconomics.data import (  # noqa: PLC0415
        DateConvention,
        ObservationFrequency,
        SeasonalAdjustment,
        Series,
        SeriesMeta,
        UnitRecord,
    )

    meta = SeriesMeta(
        provider=info.id,
        series_id="BOUNDARY",
        title="A browser boundary check",
        unit=UnitRecord(text="Index"),
        frequency=ObservationFrequency.ANNUAL,
        seasonal_adjustment=SeasonalAdjustment.NOT_APPLICABLE,
        source_dating=DateConvention.PERIOD_END,
        terms=info.terms,
        retrieved_at=_WHEN,
    )
    return Series((dt.date(2023, 12, 31), dt.date(2024, 12, 31)), (1.0, 2.0), meta)


def check_cache() -> None:
    """Attempt a cache write: nothing may be written, made or found."""
    from pyeconomics.data import Query, cache, registry  # noqa: PLC0415
    from pyeconomics.data.cache.policy import Fetched, Origin  # noqa: PLC0415
    from pyeconomics.data.cache.store import BrowserStoreError, Store  # noqa: PLC0415

    where = cache.path()
    _require(not where.parent.exists(), "the cache directory existed already")
    info = registry.get(PROVIDER).info
    found = cache.lookup(info, Query(series=("BOUNDARY",)))
    if found.key is None:
        _fail("the check's query is not one the cache keeps")
    _require(found.fetched is None, "the cache answered in a browser")

    raised: BaseException | None = None
    try:
        Store(where).write(
            found.key,
            kind="series",
            payload=b"{}",
            retrieved_at=_WHEN,
            expires_at=None,
            licence=info.terms.licence.value,
            package_version="0",
        )
    except Exception as error:  # noqa: BLE001 - the refusal is checked below
        raised = error
    if not isinstance(raised, BrowserStoreError):
        _fail(f"expected the refusal, not {type(raised).__name__}")

    cache.reset()  # the lookup turned the cache off; save must refuse on its own
    cache.save(info, found, Fetched(_series(info), Origin(), found.key.vintage))
    summary = cache.info()
    _require(not summary.exists, "the cache reports a file in a browser")
    _require(summary.entry_count == 0, "the cache reports entries in a browser")
    _require(cache.entries() == (), "the cache lists entries in a browser")
    _require(cache.clear() == 0, "the cache cleared entries in a browser")
    _require(not where.exists(), "a cache file was made in a browser")
    _require(not where.parent.exists(), "a cache directory was made in a browser")


def main() -> int:
    """Run both checks under Emscripten; print one line each."""
    if sys.platform != "emscripten":
        print(f"refused: this checks Pyodide, and this is {sys.platform}")
        return 2
    with tempfile.TemporaryDirectory() as home:
        os.environ["PYECONOMICS_CACHE_DIR"] = str(Path(home) / "cache")
        failed = 0
        for check in (check_fetch, check_cache):
            try:
                check()
            except AssertionError as error:
                failed += 1
                print(f"FAIL {check.__name__}: {error}")
            else:
                print(f"ok   {check.__name__}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
