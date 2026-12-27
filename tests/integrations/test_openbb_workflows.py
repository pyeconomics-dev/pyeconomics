# tests/integrations/test_openbb_workflows.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The workflows that run the bridge beside OpenBB's own package.

``openbb-bridge.yml`` is the check, ci.yml calls it on every pull request without
requiring it, and ``openbb-weekly.yml`` calls it once a week and opens an issue.
"""

from __future__ import annotations

import importlib.util
import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"
BRIDGE = "./.github/workflows/openbb-bridge.yml"
SCRIPT = ROOT / "scripts" / "openbb" / "check_bridge.py"
_JOB = re.compile(r"  [a-z0-9-]+:")


def text(name: str) -> str:
    return (WORKFLOWS / name).read_text(encoding="utf-8")


def job(name: str, job_id: str) -> str:
    """Return one job's lines, from its id to the next job's or the file's end."""
    lines = text(name).partition("\njobs:\n")[2].splitlines()
    start = lines.index(f"  {job_id}:")
    rest = [i for i, line in enumerate(lines) if i > start and _JOB.fullmatch(line)]
    return "\n".join(lines[start : rest[0] if rest else None])


def test_ci_runs_the_bridge_and_never_requires_it() -> None:
    called = job("ci.yml", "openbb-bridge")
    assert f"uses: {BRIDGE}" in called
    assert "permissions:\n      contents: read\n" in called
    needs = re.search(r"^    needs: \[(.+)\]$", job("ci.yml", "test"), re.MULTILINE)
    assert needs is not None
    required = needs.group(1).split(", ")
    assert "parity" in required
    assert "openbb-bridge" not in required


def test_the_check_covers_the_pythons_openbb_supports_with_no_secret() -> None:
    check = job("openbb-bridge.yml", "bridge")
    assert 'python: ["3.12", "3.13", "3.14"]' in check
    assert "permissions:\n      contents: read\n" in check
    assert "secrets." not in check
    assert '"${wheel}[openbb]" "openbb>=5,<6"' in check
    for part in ("extension", "provider", "api"):
        assert f'-I "$CHECK" {part}' in check


def test_a_weekly_failure_or_timeout_opens_an_issue() -> None:
    weekly = text("openbb-weekly.yml")
    assert "  schedule:\n" in weekly
    assert "pull_request" not in weekly
    assert "\npermissions: {}\n" in weekly
    assert f"uses: {BRIDGE}" in job("openbb-weekly.yml", "bridge")
    report = job("openbb-weekly.yml", "report")
    assert "    needs: bridge\n" in report
    for outcome in ("failure", "cancelled"):
        assert f"contains(needs.*.result, '{outcome}')" in report
    assert "permissions:\n      issues: write\n" in report
    assert weekly.count("issues: write\n") == 1


def test_the_script_asks_the_sources_the_guide_shows() -> None:
    spec = importlib.util.spec_from_file_location("check_bridge", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    guide = (ROOT / "docs" / "data" / "openbb.md").read_text(encoding="utf-8")
    from pyeconomics.data.providers.openbb import (  # noqa: PLC0415 - beside its use
        parse_selection,
        series_terms,
    )

    for series_id, licence in script.SOURCES:
        assert series_id in guide
        selection = parse_selection(series_id.removeprefix("openbb:"))
        assert series_terms(selection.provider).licence.value == licence
    with pytest.raises(SystemExit, match="usage"):
        script.main([])


def test_openbb_5_is_the_core_the_extra_installs() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    (requirement,) = project["project"]["optional-dependencies"]["openbb"]
    assert requirement.startswith("openbb-core>=2.")
