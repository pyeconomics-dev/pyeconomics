# tests/data/snapshots/test_snapshot_deadlines.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""One dead or slow source can no longer outlast the snapshot job (issue #403).

On 2026-11-21 each Penn World Table series waited about 155 s for the transport
to give up, and both jobs reached their 1,800 s task timeout without writing
``current.json`` or sending the heartbeat. The writer now stops asking a provider
after its first outage, and gives each provider a deadline: a share of the task
timeout, and never later than the reserve before it. These runs go through a
transport whose requests cost scripted seconds on a fake clock.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from scripted import scripted
from snapshot_support import (
    HEARTBEAT_URL,
    STARTED,
    WHEN,
    chosen,
    entry,
    frame,
    hosted,
    manifest_of,
)

from pyeconomics.data import DataProvider, TransportError
from pyeconomics.data.snapshots import writer
from pyeconomics.data.transport.base import Request, Response, request_path

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from pyeconomics.data import ProviderInfo, Query
    from pyeconomics.data.credentials import KeyArgument

REPO = Path(__file__).resolve().parents[3]
#: What one dead request cost each Penn World Table series on 2026-11-21.
DEAD_REQUEST = 155.0
RUN_LIMIT = (writer.TASK_TIMEOUT - writer.RESERVE).total_seconds()
SHARE = writer.PROVIDER_SHARE * writer.TASK_TIMEOUT.total_seconds()


class Clock:
    """Monotonic seconds that only the upstream moves."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class Upstream:
    """Answer the wired providers after ``cost`` seconds each, or fail; and beats."""

    def __init__(
        self, clock: Clock, cost: float, *, down: frozenset[str] = frozenset()
    ) -> None:
        self.clock, self.cost, self.down = clock, cost, down
        self.asked: list[tuple[str, str]] = []
        self.beats: list[Request] = []

    def send(
        self,
        info: ProviderInfo,
        request: Request,
        *,
        key: KeyArgument = None,  # noqa: ARG002 - the Transport protocol's
    ) -> Response:
        if request.host == writer.HEARTBEAT_HOST:
            self.beats.append(request)
            return Response(200, b"", WHEN)
        self.asked.append((info.id, request.series or ""))
        self.clock.now += self.cost
        if info.id in self.down:
            msg = f"{info.id} could not be reached: read timed out (after 5 attempts)"
            raise TransportError(msg, provider=info.id)
        return Response(200, b"{}", WHEN)


def wired(provider_id: str, series: Sequence[str]) -> type[DataProvider]:
    """A scripted provider whose requests go through the run's transport."""
    base = scripted(provider_id, {s: frame(provider_id, s) for s in series})

    def build_requests(self: DataProvider, query: Query) -> Sequence[Request]:  # noqa: ARG001 - a method of the provider
        name = query.series[0]
        return (
            Request(host="api.example.org", path=request_path("v1", name), series=name),
        )

    namespace = {"exchange": DataProvider.exchange, "build_requests": build_requests}
    return type(f"Wired_{provider_id}", (base,), namespace)


def _write(
    directory: Path,
    upstream: Upstream,
    providers: Mapping[str, Sequence[str]],
    nonce: str,
) -> writer.Report:
    from scripted import registry_of  # noqa: PLC0415 - the scripted helpers' registry

    classes = [wired(p, s) for p, s in providers.items()]
    entries = [entry(p, s) for p, names in providers.items() for s in names]
    return writer.write(
        directory,
        chosen=chosen(*entries),
        registry=registry_of(*classes),
        transport=upstream,
        clock=lambda: STARTED,
        nonce=nonce,
        monotonic=upstream.clock,
    )


PWT = [f"CAN:{v}" for v in ("emp", "hc", "labsh", "rgdpna", "rkna", "rnna", "rtfpna")]


@pytest.fixture
def snapshot(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "snapshots"
    directory.mkdir()
    hosted(monkeypatch, directory)
    monkeypatch.setenv("PYECONOMICS_SNAPSHOT_HEARTBEAT", HEARTBEAT_URL)
    return directory


def test_a_dead_provider_costs_one_request_and_keeps_its_last_good_object(
    snapshot: Path, caplog: pytest.LogCaptureFixture
) -> None:
    providers = {"penn": PWT, "zulu": ["Z"]}
    first = _write(snapshot, Upstream(Clock(), 1.0), providers, "0000000a")
    good = first.manifest.providers["penn"].object
    assert good is not None

    clock = Clock()
    dead = Upstream(clock, DEAD_REQUEST, down=frozenset({"penn"}))
    report = _write(snapshot, dead, providers, "0000000b")

    # One request to the dead host, then none: the run ends in minutes.
    assert dead.asked == [("penn", "CAN:emp"), ("zulu", "Z")]
    assert report.seconds == clock.now < RUN_LIMIT
    # current.json is this run's, written after every provider, and keeps the
    # last good object with each series marked and its old observations.
    manifest = manifest_of(snapshot)
    assert manifest.run == report.manifest.run != first.manifest.run
    penn = manifest.providers["penn"]
    assert (penn.object, penn.failure) == (good, "upstream-unavailable")
    assert {s.failure for s in penn.series.values()} == {"upstream-unavailable"}
    assert all(s.last_observation is not None for s in penn.series.values())
    assert manifest.providers["zulu"].object is not None
    assert manifest.providers["zulu"].failure is None
    assert (report.succeeded, report.failed) == (("zulu",), ("penn",))
    # The heartbeat still beats, and says the run worked.
    assert report.heartbeat == "sent"
    assert not dead.beats[-1].path.endswith("/fail")
    assert "penn: 6 series were not asked after its first outage" in caplog.text

    # On the next run the provider answers again and is read again.
    back = Upstream(Clock(), 1.0)
    recovered = _write(snapshot, back, providers, "0000000c")
    assert [s for p, s in back.asked if p == "penn"] == PWT
    penn = recovered.manifest.providers["penn"]
    assert penn.failure is None
    assert penn.object not in {None, good}
    assert {s.failure for s in penn.series.values()} == {None}


def test_a_dead_provider_alone_fails_the_heartbeat_but_still_writes_current_json(
    snapshot: Path,
) -> None:
    _write(snapshot, Upstream(Clock(), 1.0), {"penn": PWT}, "0000000a")
    dead = Upstream(Clock(), DEAD_REQUEST, down=frozenset({"penn"}))
    report = _write(snapshot, dead, {"penn": PWT}, "0000000b")
    assert len(dead.asked) == 1
    assert manifest_of(snapshot).run == report.manifest.run
    assert (report.ok, report.heartbeat) == (False, "failure_sent")
    assert dead.beats[-1].path.endswith("/fail")


def test_a_slow_provider_stops_at_its_share_and_the_run_before_its_reserve(
    snapshot: Path, caplog: pytest.LogCaptureFixture
) -> None:
    names = [f"S{i:02d}" for i in range(20)]
    providers = {"slow": names, "tardy": names, "zulu": ["Z"]}
    clock = Clock()
    upstream = Upstream(clock, 100.0)
    report = _write(snapshot, upstream, providers, "0000000a")

    asked = {p: [s for q, s in upstream.asked if q == p] for p in providers}
    # The first takes its 15 minutes and no more; the second what is left of the
    # run's 25; the third is reached only after the run's deadline, and asks nothing.
    assert len(asked["slow"]) == SHARE / 100
    assert len(asked["tardy"]) == (RUN_LIMIT - SHARE) / 100
    assert asked["zulu"] == []
    assert report.seconds == clock.now == RUN_LIMIT
    manifest = manifest_of(snapshot)
    slow = manifest.providers["slow"].series
    assert [n for n in names if slow[n].failure is None] == asked["slow"]
    assert {slow[n].failure for n in names[len(asked["slow"]) :]} == {
        "upstream-unavailable"
    }
    assert manifest.providers["zulu"].failure == "upstream-unavailable"
    assert report.heartbeat == "sent"
    assert (
        "slow: 11 series were not asked after its time in this run ran out"
        in caplog.text
    )


def test_a_late_request_is_never_sent_but_a_held_answer_still_serves() -> None:
    clock = Clock()
    upstream = Upstream(clock, 10.0)
    shared = writer._RunTransport(upstream, deadline=15.0, clock=clock)  # noqa: SLF001 - the run's own transport
    info = wired("penn", ["A"]).info
    first = Request(host="api.example.org", path="/v1/A", series="A")
    assert shared.send(info, first).ok
    assert shared.send(info, first).ok
    assert not shared.expired()
    shared.send(info, Request(host="api.example.org", path="/v1/B", series="B"))
    assert shared.expired()
    with pytest.raises(TransportError, match="its time in this snapshot run ran out"):
        shared.send(info, Request(host="api.example.org", path="/v1/C", series="C"))
    assert shared.send(info, first).ok
    assert upstream.asked == [("penn", "A"), ("penn", "B")]


def test_the_task_timeout_is_the_one_both_deploy_workflows_pin() -> None:
    minutes = int(writer.TASK_TIMEOUT.total_seconds() // 60)
    for name in ("deploy-staging.yml", "deploy-production.yml"):
        text = (REPO / ".github" / "workflows" / name).read_text(encoding="utf-8")
        assert re.findall(r"--task-timeout=(\d+)m", text) == [str(minutes)], name
    assert writer.RESERVE < writer.TASK_TIMEOUT * (1 - writer.PROVIDER_SHARE)
