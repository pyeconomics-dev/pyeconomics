# tests/providers/test_live_workflows.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The live provider workflows keep their shape (ADR-0011 decision 18).

``providers-live.yml`` and ``providers-heartbeat.yml`` run only on a schedule
and on dispatch, never on a pull request; they hold nothing at the top level
(``permissions: {}``); the live job's egress allowlist names every registered
provider's hosts whose terms allow automated collection; and the provider keys
reach the pytest step alone. The files are read as text, so the test needs no
YAML parser: a top-level key starts its line, and the allowlist is the block
under ``allowed-endpoints``.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Final

import pytest

from pyeconomics.data import registry

WORKFLOWS: Final = Path(__file__).resolve().parents[2] / ".github" / "workflows"
LIVE: Final = WORKFLOWS / "providers-live.yml"
HEARTBEAT: Final = WORKFLOWS / "providers-heartbeat.yml"
STAGING: Final = WORKFLOWS / "staging-health.yml"
KEYS: Final = (
    "FRED_API_KEY",
    "BLS_API_KEY",
    "BEA_API_KEY",
    "CENSUS_API_KEY",
    "SEC_CONTACT",
)


def top_level(text: str, key: str) -> list[str]:
    """Return the lines of a top-level YAML key's block, without the key."""
    lines = text.splitlines()
    start = lines.index(f"{key}:")
    block = []
    for line in lines[start + 1 :]:
        if line and not line.startswith((" ", "#")):
            break
        block.append(line)
    return block


def triggers(text: str) -> set[str]:
    """Return the events an ``on:`` block names."""
    return {
        match.group(1)
        for line in top_level(text, "on")
        if (match := re.fullmatch(r"  ([a-z_]+):.*", line))
    }


def allowed_endpoints(text: str, job: str) -> set[str]:
    """Return the hosts a job's harden-runner step lets out."""
    lines = top_level(text, "jobs")
    start = lines.index(f"  {job}:")
    found: set[str] = set()
    inside = False
    for line in lines[start + 1 :]:
        if re.fullmatch(r"  [a-z_]+:", line):
            break
        if line.strip() == "allowed-endpoints: >":
            inside = True
            continue
        if inside:
            match = re.fullmatch(r" +([*a-z0-9.-]+):443", line)
            if match is None:
                inside = False
                continue
            found.add(match.group(1))
    return found


@pytest.mark.parametrize("path", [LIVE, HEARTBEAT], ids=lambda path: path.name)
def test_a_live_workflow_runs_only_on_schedule_and_dispatch(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    assert triggers(text) == {"schedule", "workflow_dispatch"}
    assert "pull_request" not in "\n".join(top_level(text, "on"))


@pytest.mark.parametrize("path", [LIVE, HEARTBEAT], ids=lambda path: path.name)
def test_a_live_workflow_grants_nothing_at_the_top_level(path: Path) -> None:
    assert "\npermissions: {}\n" in path.read_text(encoding="utf-8")


def test_every_collectable_providers_hosts_are_in_the_live_egress_allowlist() -> None:
    allowed = allowed_endpoints(LIVE.read_text(encoding="utf-8"), "live")
    providers = [registry.get(provider_id).info for provider_id in registry.ids()]
    paid = {"byok", "premium-local"}
    wanted = {
        host
        for info in providers
        if info.automated_collection and info.terms.licence.value not in paid
        for host in info.hosts
    }
    paid_only = {
        host
        for info in providers
        if info.terms.licence.value in paid
        for host in info.hosts
    } - wanted
    assert wanted, "no registered provider declares a host"
    assert wanted <= allowed, f"not in the allowlist: {sorted(wanted - allowed)}"
    assert not (paid_only & allowed), (
        f"paid hosts must not be in live allowlist: {sorted(paid_only & allowed)}"
    )


def test_the_live_job_lets_setup_uv_fetch_its_manifest_and_uv() -> None:
    # setup-uv reads uv's version manifest from raw.githubusercontent.com and
    # downloads uv from Astral's mirror: the first live run failed without them.
    allowed = allowed_endpoints(LIVE.read_text(encoding="utf-8"), "live")
    assert {"raw.githubusercontent.com", "releases.astral.sh"} <= allowed


def test_the_keys_reach_only_the_pytest_step_of_the_live_job() -> None:
    text = LIVE.read_text(encoding="utf-8")
    for key in KEYS:
        assert text.count(f"secrets.{key}") == 1, key
    step = _live_step(text)
    assert all(f"secrets.{key}" in step for key in KEYS)
    assert "pytest -m live" in step


#: A secret in the live workflow that is no provider's key.
NOT_KEYS: Final = frozenset({"PYECONOMICS_SEC_CONTACT"})
#: An environment entry that reads a repository secret.
SECRET_ENTRY: Final = re.compile(
    r"^\s*([A-Z][A-Z0-9_]*):\s*\$\{\{\s*secrets\.", re.MULTILINE
)


def test_the_live_workflow_names_only_the_free_sources_keys() -> None:
    """Phase 6 Step 8: a paid source's key never reaches CI (ADR-0014 decision 9)."""
    text = LIVE.read_text(encoding="utf-8")
    infos = [registry.get(provider_id).info for provider_id in registry.ids()]
    paid = {"byok", "premium-local"}
    free = {
        name
        for info in infos
        if info.terms.licence.value not in paid
        for name in info.key_variables
    }
    named = set(SECRET_ENTRY.findall(text))
    assert named, "the live workflow reads no secret"
    assert named - NOT_KEYS <= free, sorted(named - NOT_KEYS - free)
    for info in infos:
        if info.terms.licence.value in paid:
            for name in (*info.key_variables, *info.auth.aliases):
                assert name not in text, f"{info.id}'s {name} is in the live run"


def test_only_the_report_job_may_write_issues_in_the_live_workflow() -> None:
    jobs = "\n".join(top_level(LIVE.read_text(encoding="utf-8"), "jobs"))
    live = jobs[: jobs.index("  report:")]
    report = jobs[jobs.index("  report:") :]
    assert "issues: write" not in live
    assert "contents: read" in live
    assert "environment: providers-live" in live
    assert "issues: write" in report
    assert "secrets." not in report


@pytest.mark.parametrize("path", [LIVE, STAGING], ids=lambda path: path.name)
def test_the_report_job_also_runs_after_a_timeout(path: Path) -> None:
    # A timed-out job ends cancelled, and failure() alone is false then: the
    # live run of 2026-11-02 hung until its timeout and nobody was told.
    jobs = "\n".join(top_level(path.read_text(encoding="utf-8"), "jobs"))
    report = jobs[jobs.index("  report:") :]
    condition = next(
        line.strip() for line in report.splitlines() if line.startswith("    if:")
    )
    assert condition.startswith("if: always() && ")
    assert "contains(needs.*.result, 'failure')" in condition
    assert "contains(needs.*.result, 'cancelled')" in condition


def _live_step(text: str) -> str:
    step = text[text.index("- name: Run the live suite") :]
    return step[: step.index("- name:", 1)]


def test_the_live_run_reruns_its_failed_tests_once_after_a_pause() -> None:
    # Issue #430: one glitch (a source's file missing for a minute) must not
    # raise the alarm, and a source that fails twice still must. The failed
    # tests run once more, after a pause, only when pytest says tests failed
    # (exit 1); the step ends with the second attempt's status.
    text = LIVE.read_text(encoding="utf-8")
    step = _live_step(text)
    first = step.index("--junitxml=live-junit-1.xml")
    gate = step.index('if [ "$first" -ne 1 ]; then')
    pause = step.index("sleep 600")
    rerun = step.index("--last-failed ")
    assert first < gate < pause < rerun
    assert step.count("pytest -m live") == 2
    assert step.count("--last-failed ") == 1
    assert "--last-failed-no-failures none" in step
    assert step.rstrip().endswith("--junitxml=live-junit-2.xml")
    # The rerun needs pytest's cache, kept outside the checkout.
    assert "no:cacheprovider" not in text
    assert step.count('-o cache_dir="$RUNNER_TEMP/pytest-cache"') == 2
    assert "set +e" in step


def test_the_live_job_has_time_for_the_pause_and_the_rerun() -> None:
    jobs = "\n".join(top_level(LIVE.read_text(encoding="utf-8"), "jobs"))
    live = jobs[: jobs.index("  report:")]
    found = re.search(r"\n    timeout-minutes: (\d+)\n", live)
    assert found is not None
    assert int(found[1]) >= 45 + 10 + 20


def test_the_report_names_both_attempts() -> None:
    text = LIVE.read_text(encoding="utf-8")
    assert "path: live-junit-*.xml" in text
    report = text[text.index("  report:") :]
    assert 'failed("live-junit-1.xml"), failed("live-junit-2.xml")' in report
    assert "Failed both attempts" in report
    assert "Failed the first attempt only, then passed" in report
    assert "the run stopped before the failed tests ran again" in report


def test_the_heartbeat_holds_no_secret_and_reads_only_actions() -> None:
    text = HEARTBEAT.read_text(encoding="utf-8")
    assert "secrets." not in text
    assert "actions: read" in text
    assert "issues: write" in text


def test_the_parsers_read_what_they_should() -> None:
    sample = (
        "name: x\non:\n  schedule:\n    - cron: '1 1 * * 1'\n  pull_request:\n"
        "permissions: {}\njobs:\n  live:\n    steps:\n      - with:\n"
        "          allowed-endpoints: >\n            a.example.org:443\n"
        "            b.example.org:443\n      - run: x\n  other:\n"
        "    steps:\n      - with:\n          allowed-endpoints: >\n"
        "            c.example.org:443\n"
    )
    assert triggers(sample) == {"schedule", "pull_request"}
    assert allowed_endpoints(sample, "live") == {"a.example.org", "b.example.org"}
