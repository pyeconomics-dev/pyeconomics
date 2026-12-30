# scripts/checks/rerun_dropped.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Rerun a ci run whose only trouble is jobs GitHub never gave a machine.

When GitHub has no macOS machine free it cancels the queued job after a wait of
15 to 94 minutes. The job has no runner and no steps, the `test` aggregate counts
it and fails, and the pull request cannot merge until somebody reruns it by hand
(issue #513). `.github/workflows/rerun-dropped.yml` runs this script when a `ci`
run ends in failure. It asks for the failed jobs again only when all of this holds:

- every job that did not succeed was dropped (cancelled, with no runner and no
  steps), the aggregate aside: a job that failed on a machine is a real failure,
  and nothing is rerun;
- the run has had fewer than MAX_ATTEMPTS attempts;
- the run is still the newest of its branch. ci.yml cancels a pull request's older
  run when a newer one starts, so rerunning a superseded run would cancel the run
  that counts;
- a pull request's run still has an open pull request.

It never cancels anything, and it changes nothing about what must pass. GitHub's
answers are read again after the pause, because a push may come in the meantime.

Usage, with the `gh` CLI signed in (GH_TOKEN in the workflow):

    python scripts/checks/rerun_dropped.py <owner/repo> <run id> [--pause SECONDS]
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess  # nosec B404 # runs the gh CLI with a fixed argument list
import sys
import time
from typing import TYPE_CHECKING, Any
from urllib.parse import urlencode

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    Api = Callable[..., Any]

#: The job that only reports the others: it fails whenever one was dropped.
AGGREGATE = "test"
#: A run is left alone once it has had this many attempts.
MAX_ATTEMPTS = 6
PASSED = frozenset({"success", "skipped", "neutral"})


def was_dropped(job: dict[str, Any]) -> bool:
    """Whether GitHub cancelled the job without ever giving it a machine."""
    return (
        job["conclusion"] == "cancelled"
        and not job.get("runner_name")
        and not job.get("steps")
    )


def refusal(run: dict[str, Any], jobs: Sequence[dict[str, Any]]) -> str | None:
    """Return why the run's jobs do not call for a rerun, or None when they do."""
    if run["status"] != "completed" or run["conclusion"] != "failure":
        return f"the run is {run['status']} ({run['conclusion']}), not failed"
    if run["run_attempt"] >= MAX_ATTEMPTS:
        return f"the run has had {run['run_attempt']} attempts, the most allowed"
    unfinished = [
        job
        for job in jobs
        if job["conclusion"] not in PASSED and job["name"] != AGGREGATE
    ]
    real = sorted(job["name"] for job in unfinished if not was_dropped(job))
    if real:
        return "these jobs did not pass on a machine: " + "; ".join(real)
    if not unfinished:
        return "no job was dropped"
    return None


def superseded(
    run: dict[str, Any], newest: Sequence[dict[str, Any]], pulls: Sequence[Any]
) -> str | None:
    """Return why the run no longer counts, or None when it does."""
    # Two forks may use one branch name: only runs of the same repository compete.
    source = run["head_repository"]["full_name"]
    ids = [
        other["id"]
        for other in newest
        if (other.get("head_repository") or {}).get("full_name") == source
    ]
    if not ids or max(ids) != run["id"]:
        return "a newer run of the branch has taken its place"
    if run["event"] == "pull_request" and not pulls:
        return "its pull request is no longer open"
    return None


def gh_api(path: str, *, method: str = "GET") -> Any:  # noqa: ANN401 # JSON
    """Call GitHub's REST API through the gh CLI."""
    gh = shutil.which("gh")
    if gh is None:
        message = "the gh CLI is not installed"
        raise RuntimeError(message)
    # bandit B603 / ruff S603: the arguments are a list, gh is resolved by
    # shutil.which, and no shell is involved.
    result = subprocess.run(  # nosec B603  # noqa: S603
        [gh, "api", "--method", method, path],
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    if result.returncode != 0:
        message = f"{method} {path.partition('?')[0]} failed: {result.stderr.strip()}"
        raise RuntimeError(message)
    return json.loads(result.stdout) if result.stdout.strip() else None


def read_jobs(repo: str, run: dict[str, Any], api: Api) -> list[dict[str, Any]]:
    """Return every job of the run's latest attempt."""
    base = f"repos/{repo}/actions/runs/{run['id']}/attempts/{run['run_attempt']}/jobs"
    jobs: list[dict[str, Any]] = []
    page = 1
    while True:
        answer = api(f"{base}?per_page=100&page={page}")
        jobs += answer["jobs"]
        if not answer["jobs"] or len(jobs) >= answer["total_count"]:
            return jobs
        page += 1


def check(repo: str, run_id: int, api: Api) -> str | None:
    """Read the run as GitHub has it now: why not to rerun it, or None."""
    run = api(f"repos/{repo}/actions/runs/{run_id}")
    reason = refusal(run, read_jobs(repo, run, api))
    if reason is not None:
        return reason
    # The branch name is the pull request author's: it travels only URL-encoded.
    branch = run["head_branch"]
    query = urlencode({"branch": branch, "event": run["event"], "per_page": 50})
    newest = api(f"repos/{repo}/actions/workflows/{run['workflow_id']}/runs?{query}")
    pulls: list[Any] = []
    if run["event"] == "pull_request":
        owner = run["head_repository"]["owner"]["login"]
        query = urlencode({"state": "open", "head": f"{owner}:{branch}"})
        pulls = api(f"repos/{repo}/pulls?{query}")
    return superseded(run, newest["workflow_runs"], pulls)


def main(
    argv: Sequence[str] | None = None,
    *,
    api: Api = gh_api,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """Rerun the run's dropped jobs, or say why not."""
    parser = argparse.ArgumentParser(description="Rerun jobs that got no machine.")
    parser.add_argument("repo", help="owner/repository")
    parser.add_argument("run_id", type=int)
    parser.add_argument("--pause", type=float, default=0, help="seconds to wait first")
    args = parser.parse_args(argv)

    reason = check(args.repo, args.run_id, api)
    if reason is None and args.pause > 0:
        print(f"Only dropped jobs: waiting {args.pause:.0f} seconds before the rerun.")
        sleep(args.pause)
        reason = check(args.repo, args.run_id, api)
    if reason is not None:
        print(f"No rerun: {reason}.")
        return 0
    path = f"repos/{args.repo}/actions/runs/{args.run_id}/rerun-failed-jobs"
    api(path, method="POST")
    print("Asked GitHub to run the dropped jobs again.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
