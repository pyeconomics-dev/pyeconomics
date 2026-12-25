# tests/server/test_server_snapshots.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The hosted API reading the snapshot (Phase 5 Step 8; ADR-0013 decision 6).

With ``PYECONOMICS_SNAPSHOT_DIR`` set, a hosted series of a real provider answers
from the snapshot, with its retrieval time and ``served_from_snapshot``, while
sockets are disabled, so no source is asked; a series outside the set answers
``not-in-snapshot`` (404) with the local command; and a library-only source is
still refused by the licence gate first (403). A concept read with ``strict``
(Phase 6 Step 15) answers from its originator's snapshot with a chain of one,
the request the staging deploy repeats through the edge.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import replace
from typing import TYPE_CHECKING

import pytest
from catalog_support import monthly
from server_support import LOOPBACK_ONLY, client, problem
from snapshot_support import WHEN, hosted

from pyeconomics.data import registry as provider_registry
from pyeconomics.data.snapshots import codec, reader

if TYPE_CHECKING:
    from pathlib import Path

    from pyeconomics.data import Series

pytestmark = LOOPBACK_ONLY

RUN = "20261015T233000Z-0000000a"
CPI = "CUSR0000SA0"  # us.prices.cpi's originator candidate


def _held(provider: str, series_id: str, values: list[float]) -> Series:
    """Return a frame as the snapshot holds it: the provider's terms, read at WHEN."""
    terms = provider_registry.installed().provider_class(provider).info.terms
    frame = monthly(values, provider=provider, series_id=series_id)
    return replace(frame, meta=replace(frame.meta, terms=terms, retrieved_at=WHEN))


def _snapshot(directory: Path) -> None:
    """Write a snapshot of Treasury's debt and BLS's seasonally adjusted CPI."""
    held = {
        "treasury": _held("treasury", "debt", [3.1e13 + i * 1e11 for i in range(12)]),
        "bls": _held("bls", CPI, [300.0 + i for i in range(12)]),
    }
    (directory / RUN).mkdir()
    providers = {}
    for provider, frame in held.items():
        series_id = frame.meta.series_id
        data = codec.encode_object(provider, RUN, {series_id: codec.Entry(frame)})
        name = codec.object_name(RUN, provider)
        (directory / name).write_bytes(data)
        providers[provider] = codec.ProviderStatus(
            object=codec.ObjectRef(name=name, sha256=codec.digest(data)),
            series={
                series_id: codec.SeriesStatus(
                    last_observation=frame.index[-1], retrieved_at=WHEN
                )
            },
        )
    manifest = codec.Manifest(run=RUN, completed_at=WHEN, providers=providers)
    (directory / codec.CURRENT).write_bytes(codec.encode_manifest(manifest))


@pytest.fixture
def snapshot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "snapshots"
    directory.mkdir()
    _snapshot(directory)
    hosted(monkeypatch, directory)
    return directory


@pytest.mark.usefixtures("snapshot")
def test_a_hosted_series_answers_from_the_snapshot_without_asking_the_source() -> None:
    fresh = WHEN + dt.timedelta(hours=6)
    with reader.override(clock=lambda: fresh), client(mode="hosted") as api:
        response = api.get("/v1/series/treasury:debt?start=2024-03-01&end=2024-06-30")
    assert response.status_code == 200, response.text
    document = response.json()
    (source,) = document["sources"]
    assert source["provider"] == "treasury"
    assert source["retrieved_at"] == WHEN.isoformat()
    assert source["warnings"] == ["served_from_snapshot"]
    assert any("Treasury" in a for a in document["attributions"])


def test_a_series_outside_the_snapshot_is_404_with_the_local_command(
    snapshot: Path,
) -> None:
    with client(mode="hosted") as api:
        response = api.get("/v1/series/treasury:statement")
    assert response.status_code == 404
    body = problem(response)
    assert body["type"].endswith("/problems/not-in-snapshot")
    assert "pyeconomics data get treasury:statement" in body["detail"]
    assert str(snapshot) not in response.text
    assert response.headers["cache-control"] == "no-store"


@pytest.mark.usefixtures("snapshot")
def test_a_library_only_source_is_refused_before_the_snapshot() -> None:
    with client(mode="hosted") as api:
        response = api.get("/v1/series/fred:UNRATE")
    assert response.status_code == 403
    assert problem(response)["type"].endswith("/problems/licence-refused")


@pytest.mark.usefixtures("snapshot")
def test_a_strict_concept_answers_from_its_originators_snapshot() -> None:
    # What deploy-staging.yml asks of the deployed service (its check 12).
    fresh = WHEN + dt.timedelta(hours=6)
    path = "/v1/series/us.prices.cpi"
    with reader.override(clock=lambda: fresh), client(mode="hosted") as api:
        strict = api.get(path, params={"strict": "true"})
        loose = api.get(path)
    assert strict.status_code == 200, strict.text
    (source,) = strict.json()["sources"]
    assert (source["provider"], source["series_id"]) == ("bls", CPI)
    assert source["fallback_chain"] == ["bls"]
    assert "served_from_snapshot" in source["warnings"]
    assert not [code for code in source["warnings"] if code.startswith("skipped_")]
    # Hosted mode tries no later candidate anyway, so `strict` changes nothing.
    assert loose.content == strict.content
