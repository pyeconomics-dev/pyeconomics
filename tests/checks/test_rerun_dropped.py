# tests/checks/test_rerun_dropped.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for scripts/checks/rerun_dropped.py and the workflow that runs it.

No test calls GitHub: each hands the script answers in the REST API's shape.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from types import ModuleType

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "checks" / "rerun_dropped.py"
WORKFLOWS = REPO / ".github" / "workflows"
SLUG = "pyeconomics-dev/pyeconomics"
RUN = 500


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("rerun_dropped", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


rerun_dropped = load_script()


def job(name: str, conclusion: str = "success", runner: str = "r1") -> dict[str, Any]:
    steps = [{"name": "Set up job"}] if runner else []
    return {
        "name": name,
        "conclusion": conclusion,
        "runner_name": runner,
        "steps": steps,
    }


DROPPED = job("tests (macos-latest, Python 3.14)", "cancelled", "")
AGGREGATE = job("test", "failure")


def run(**changes: object) -> dict[str, Any]:
    source = {"full_name": SLUG, "owner": {"login": "pyeconomics-dev"}}
    return {
        "id": RUN,
        "workflow_id": 7,
        "status": "completed",
        "conclusion": "failure",
        "run_attempt": 1,
        "event": "pull_request",
        "head_branch": "fix/a&b",
        "head_repository": source,
    } | changes


class GitHub:
    """The API's answers, with every call recorded."""

    def __init__(
        self,
        jobs: list[dict[str, Any]],
        *,
        newest: list[list[int]] | None = None,
        pulls: list[Any] | None = None,
        **changes: object,
    ) -> None:
        self.run = run(**changes)
        self.jobs = jobs
        self.newest = newest or [[RUN]]
        self.pulls = [{"number": 1}] if pulls is None else pulls
        self.calls: list[tuple[str, str]] = []

    def __call__(self, path: str, *, method: str = "GET") -> Any:  # noqa: ANN401 # JSON
        self.calls.append((method, path))
        if method == "POST":
            return None
        if "/jobs?" in path:
            page = int(path.rpartition("page=")[2])
            chunk = self.jobs[(page - 1) * 100 : page * 100]
            return {"total_count": len(self.jobs), "jobs": chunk}
        if "/workflows/" in path:
            ids = self.newest.pop(0) if len(self.newest) > 1 else self.newest[0]
            return {"workflow_runs": [run(id=number) for number in ids]}
        if "/pulls?" in path:
            return self.pulls
        return self.run

    @property
    def posts(self) -> list[str]:
        return [path for method, path in self.calls if method == "POST"]


def call(github: GitHub, *extra: str) -> list[float]:
    slept: list[float] = []
    arguments = [SLUG, str(RUN), *extra]
    assert rerun_dropped.main(arguments, api=github, sleep=slept.append) == 0
    return slept


def test_a_run_with_only_dropped_jobs_is_rerun_after_the_pause() -> None:
    github = GitHub([job("lint"), job("dco", "skipped", ""), DROPPED, AGGREGATE])
    assert call(github, "--pause", "600") == [600]
    assert github.posts == [f"repos/{SLUG}/actions/runs/{RUN}/rerun-failed-jobs"]


@pytest.mark.parametrize(
    "other",
    [
        job("web", "failure"),
        job("web", "cancelled"),
        job("web", "timed_out"),
        job("web", "failure", ""),
    ],
    ids=["failed", "cancelled on a machine", "timed out", "failed with no machine"],
)
def test_a_job_that_did_not_pass_on_a_machine_stops_the_rerun(
    other: dict[str, Any], capsys: pytest.CaptureFixture[str]
) -> None:
    github = GitHub([DROPPED, other, AGGREGATE])
    assert call(github, "--pause", "600") == []
    assert github.posts == []
    assert "web" in capsys.readouterr().out


def test_a_failed_aggregate_alone_is_not_rerun() -> None:
    github = GitHub([job("lint"), AGGREGATE])
    call(github)
    assert github.posts == []


@pytest.mark.parametrize(
    "changes",
    [
        {"run_attempt": 6},
        {"conclusion": "cancelled"},
        {"status": "in_progress", "conclusion": None},
    ],
)
def test_a_run_past_its_attempts_or_not_failed_is_left_alone(
    changes: dict[str, Any],
) -> None:
    github = GitHub([DROPPED, AGGREGATE], **changes)
    call(github)
    assert github.posts == []


def test_a_superseded_run_is_left_alone() -> None:
    github = GitHub([DROPPED, AGGREGATE], newest=[[RUN + 1, RUN]])
    call(github)
    assert github.posts == []


def test_a_push_during_the_pause_stops_the_rerun() -> None:
    github = GitHub([DROPPED, AGGREGATE], newest=[[RUN], [RUN + 1, RUN]])
    assert call(github, "--pause", "600") == [600]
    assert github.posts == []


def test_a_closed_pull_requests_run_is_left_alone_and_mains_is_not() -> None:
    closed = GitHub([DROPPED, AGGREGATE], pulls=[])
    call(closed)
    assert closed.posts == []
    main = GitHub([DROPPED, AGGREGATE], pulls=[], event="push", head_branch="main")
    call(main)
    assert len(main.posts) == 1


def test_another_forks_branch_of_the_same_name_does_not_supersede() -> None:
    fork = {"full_name": "someone/pyeconomics", "owner": {"login": "someone"}}
    newest = [run(id=RUN + 1, head_repository=fork), run(id=RUN + 2)]
    assert rerun_dropped.superseded(run(), [newest[0], run()], [1]) is None
    assert rerun_dropped.superseded(run(), [*newest, run()], [1]) is not None


def test_a_real_failure_on_the_second_page_of_jobs_is_seen() -> None:
    passed = [job(f"job {number}") for number in range(100)]
    github = GitHub([DROPPED, *passed, job("web", "failure")])
    call(github)
    assert github.posts == []


def test_the_branch_name_travels_url_encoded() -> None:
    github = GitHub([DROPPED, AGGREGATE])
    call(github)
    queries = [path for _, path in github.calls if "fix" in path]
    assert len(queries) == 2
    assert all("fix%2Fa%26b" in path for path in queries)


def test_the_workflow_and_ci_agree_with_the_script() -> None:
    text = (WORKFLOWS / "rerun-dropped.yml").read_text(encoding="utf-8")
    bound = re.search(r"run_attempt < (\d+)", text)
    assert bound is not None
    assert int(bound.group(1)) == rerun_dropped.MAX_ATTEMPTS
    watched = re.search(r"^    workflows: \[(\w+)\]$", text, re.MULTILINE)
    assert watched is not None
    ci = (WORKFLOWS / f"{watched.group(1)}.yml").read_text(encoding="utf-8")
    assert f"\nname: {watched.group(1)}\n" in ci
    assert f"\n    name: {rerun_dropped.AGGREGATE}\n" in ci
    # The one write, and nothing of the event's free text in the file.
    assert re.findall(r"^\s+([\w-]+): write$", text, re.MULTILINE) == ["actions"]
    fields = set(re.findall(r"github\.event\.workflow_run\.(\w+)", text))
    assert fields == {"id", "conclusion", "run_attempt"}
