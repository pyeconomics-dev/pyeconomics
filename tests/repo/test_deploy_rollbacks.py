# tests/repo/test_deploy_rollbacks.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""The deploy workflows roll back a cancelled job, and bound what can hang (#294).

A job that reaches its ``timeout-minutes`` ends *cancelled*, not failed, so a
rollback step on ``failure()`` alone is skipped exactly when a deploy hung after
its new version took traffic (``deploy-production.yml`` run of 2026-11-11). Every
rollback step therefore runs on ``(failure() || cancelled()) && ...``: on a
cancel, GitHub re-evaluates the remaining steps' conditions and runs the true
ones within its five-minute cancellation window. A step that downloads from a
package mirror carries its own ``timeout-minutes``, at least ten minutes short of
its job's, so a hung mirror fails the step and leaves the job time to roll back.

The workflows are read as text, by their indentation (the repository's YAML has
one layout; actionlint and zizmor check the rest), so the test needs no YAML
library in the test environment.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
WORKFLOWS = {
    "deploy-staging.yml": {"deploy": 2, "site": 1},
    "deploy-production.yml": {"data": 1, "api": 2, "site": 1},
}
"""Each workflow's jobs that change what is served, with their rollback steps."""
ROLLBACK_MARKERS = ("wrangler rollback", "--to-revisions=", '--image="$PREVIOUS_IMAGE"')
"""What a step's command does when it puts the previous version back."""
ROLLBACK_CONDITION = "(failure() || cancelled()) && "
HANG_PRONE = re.compile(
    r"playwright install|\bapt-get\b|\bnpm (?:ci|install)\b|\buv (?:pip install|sync)\b"
    r"|\bpip install\b|\bdocker (?:build|pull)\b|\$TRIVY_IMAGE"
)
"""Commands that download from a package mirror, which can hang."""
ROLLBACK_TIME = 10
"""Minutes a job keeps after a hung step's own timeout, to verify and roll back."""


@dataclass
class Step:
    name: str
    keys: dict[str, str] = field(default_factory=dict)
    run: str = ""


@dataclass
class Job:
    name: str
    timeout: int | None = None
    steps: list[Step] = field(default_factory=list)


def parse(text: str) -> dict[str, Job]:
    """Read a workflow's jobs and steps from the repository's YAML layout."""
    jobs: dict[str, Job] = {}
    job: Job | None = None
    step: Step | None = None
    key = ""
    inside = False
    for line in text.splitlines():
        if line == "jobs:":
            inside = True
            continue
        if not inside or not line.strip() or line.lstrip().startswith("#"):
            continue
        if found := re.fullmatch(r"  ([a-z][\w-]*):", line):
            job, step = Job(found.group(1)), None
            jobs[job.name] = job
        elif job is not None and (
            found := re.fullmatch(r"    timeout-minutes: (\d+)", line)
        ):
            job.timeout = int(found.group(1))
        elif job is not None and (
            found := re.fullmatch(r"      - ([\w-]+):\s*(.*)", line)
        ):
            step = Step(found.group(2) if found.group(1) == "name" else "")
            job.steps.append(step)
            key = _key(step, found.group(1), found.group(2))
        elif step is not None and (
            found := re.fullmatch(r"        ([\w-]+):\s*(.*)", line)
        ):
            key = _key(step, found.group(1), found.group(2))
        elif step is not None and line.startswith(" " * 10) and key == "run":
            step.run += line.strip() + "\n"
    return jobs


def _key(step: Step, key: str, value: str) -> str:
    """Record one of a step's keys; a one-line ``run`` is its command."""
    step.keys[key] = value
    if key == "run" and value not in {"|", ">", "|-", ">-"}:
        step.run += value + "\n"
    return key


def rollbacks(job: Job) -> list[Step]:
    return [s for s in job.steps if any(m in s.run for m in ROLLBACK_MARKERS)]


def problems(text: str) -> list[str]:
    """Every breach of the rules above in one workflow's text."""
    found: list[str] = []
    for job in parse(text).values():
        for step in job.steps:
            where = f"{job.name}: {step.name or step.keys}"
            condition = step.keys.get("if", "")
            if "failure()" in condition and "cancelled()" not in condition:
                found.append(f"{where}: runs on failure() without cancelled()")
            if step in rollbacks(job) and not condition.startswith(ROLLBACK_CONDITION):
                found.append(
                    f"{where}: a rollback's condition is not {ROLLBACK_CONDITION}..."
                )
            if HANG_PRONE.search(step.run):
                limit = step.keys.get("timeout-minutes", "")
                if not limit.isdigit():
                    found.append(
                        f"{where}: can hang on a mirror and has no timeout-minutes"
                    )
                elif job.timeout is None or int(limit) + ROLLBACK_TIME > job.timeout:
                    found.append(
                        f"{where}: its timeout leaves the job no time to roll back"
                    )
    return found


def _text(name: str) -> str:
    return (REPO / ".github" / "workflows" / name).read_text(encoding="utf-8")


@pytest.mark.parametrize("name", sorted(WORKFLOWS))
def test_every_rollback_runs_on_a_failed_or_cancelled_job(name: str) -> None:
    assert problems(_text(name)) == []


@pytest.mark.parametrize("name", sorted(WORKFLOWS))
def test_each_deploying_job_has_its_rollbacks(name: str) -> None:
    jobs = parse(_text(name))
    assert {j: len(rollbacks(job)) for j, job in jobs.items() if rollbacks(job)} == (
        WORKFLOWS[name]
    )
    # The mirror-bound steps the check found, so a rename cannot empty it.
    hang_prone = [
        s.name for job in jobs.values() for s in job.steps if HANG_PRONE.search(s.run)
    ]
    assert "Install Playwright's Chromium" in hang_prone
    assert "Install the site's tools from their lockfile" in hang_prone


_GOOD = """\
jobs:
  site:
    timeout-minutes: 20
    steps:
      - name: Install Playwright's Chromium
        timeout-minutes: 5
        run: npx --no-install playwright install --with-deps chromium

      - name: Return the Worker to the previous version on failure
        if: (failure() || cancelled()) && steps.previous.outputs.previous_version != ''
        run: |
          npx --no-install wrangler rollback "$PREVIOUS_VERSION" --yes
"""


def test_a_well_formed_job_passes() -> None:
    assert problems(_GOOD) == []
    (job,) = parse(_GOOD).values()
    assert job.timeout == 20
    assert [s.name for s in rollbacks(job)] == [
        "Return the Worker to the previous version on failure"
    ]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            ("(failure() || cancelled()) && ", "failure() && "),
            "without cancelled()",
        ),
        (
            ("(failure() || cancelled()) && ", "always() && "),
            "a rollback's condition",
        ),
        (("        timeout-minutes: 5\n", ""), "has no timeout-minutes"),
        (("timeout-minutes: 5", "timeout-minutes: 15"), "no time to roll back"),
    ],
)
def test_a_breach_is_reported(change: tuple[str, str], message: str) -> None:
    broken = _GOOD.replace(*change)
    assert broken != _GOOD
    assert any(message in problem for problem in problems(broken)), problems(broken)
