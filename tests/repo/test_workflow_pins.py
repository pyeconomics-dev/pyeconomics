# tests/repo/test_workflow_pins.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""One uv for every build: the workflows, the image and the documentation.

Dependabot's github-actions group moves `astral-sh/setup-uv`'s commit SHA, not
the uv its `version:` input installs, so the pins drifted apart: the release
built with an older uv than CI tested with (issue #431). Every `setup-uv` step
in every workflow names a version, and all of them, the Dockerfile's uv image
and Read the Docs' `pip install uv==` name the same one. Each package's `uv_build`
range admits that version too, because uv builds with its bundled backend only
then, and otherwise downloads one no pin names. To move uv, move them all in
one pull request.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest
from packaging.requirements import Requirement

REPO = Path(__file__).resolve().parents[2]
WORKFLOWS = sorted((REPO / ".github" / "workflows").glob("*.y*ml"))
SETUP_UV = re.compile(r"^(\s*)(-\s+)?uses:\s*astral-sh/setup-uv@[0-9a-f]{40}\b")
VERSION = re.compile(r'^\s+version:\s*"([^"]+)"\s*$')


def setup_uv_versions(path: Path) -> list[tuple[int, str | None]]:
    """Each `setup-uv` step's line number and its `version:` input."""
    lines = path.read_text(encoding="utf-8").splitlines()
    found: list[tuple[int, str | None]] = []
    for number, line in enumerate(lines, start=1):
        match = SETUP_UV.match(line)
        if match is None:
            continue
        # The step's keys sit where `uses:` does; the step ends at the next
        # line indented less than they are.
        keys = len(match.group(1)) + len(match.group(2) or "")
        version = None
        for following in lines[number:]:
            if following.strip() and len(following) - len(following.lstrip()) < keys:
                break
            if (pinned := VERSION.match(following)) is not None:
                version = pinned.group(1)
                break
        found.append((number, version))
    return found


def all_pins() -> dict[str, str | None]:
    return {
        f"{path.name}:{number}": version
        for path in WORKFLOWS
        for number, version in setup_uv_versions(path)
    }


def dockerfile_uv() -> str:
    text = (REPO / "Dockerfile").read_text(encoding="utf-8")
    match = re.search(r"ghcr\.io/astral-sh/uv:([0-9][^@\s]*)@sha256:[0-9a-f]{64}", text)
    assert match is not None
    return match.group(1)


def readthedocs_uv() -> str:
    text = (REPO / ".readthedocs.yaml").read_text(encoding="utf-8")
    match = re.search(r"pip install uv==(\S+)", text)
    assert match is not None
    return match.group(1)


def test_every_workflow_that_installs_uv_is_read() -> None:
    pins = all_pins()
    files = {key.split(":")[0] for key in pins}
    for name in ("ci.yml", "release.yml", "security.yml", "deploy-staging.yml"):
        assert name in files
    assert len(pins) >= 20


def test_every_setup_uv_step_names_a_version() -> None:
    assert [key for key, version in all_pins().items() if version is None] == []


def test_every_uv_pin_is_the_same_version() -> None:
    versions = set(all_pins().values()) | {dockerfile_uv(), readthedocs_uv()}
    assert len(versions) == 1, sorted(map(str, versions))


@pytest.mark.parametrize(
    "path", ["pyproject.toml", "packages/pyeconomics-app/pyproject.toml"]
)
def test_the_build_backend_range_admits_the_pinned_uv(path: str) -> None:
    project = tomllib.loads((REPO / path).read_text(encoding="utf-8"))
    (backend,) = map(Requirement, project["build-system"]["requires"])
    assert backend.name == "uv_build"
    assert backend.specifier.contains(dockerfile_uv())


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (
            "    steps:\n"
            "      - uses: astral-sh/setup-uv@" + "a" * 40 + " # v1\n"
            "        with:\n"
            '          version: "1.2.3"\n'
            "      - run: echo\n",
            [(2, "1.2.3")],
        ),
        (
            "      - name: uv\n"
            "        uses: astral-sh/setup-uv@" + "b" * 40 + " # v1\n"
            "        with:\n"
            "          enable-cache: false\n"
            "      - run: echo\n"
            '          version: "9.9.9"\n',
            [(2, None)],
        ),
    ],
)
def test_the_reader_finds_a_step_and_its_version(
    tmp_path: Path, text: str, expected: list[tuple[int, str | None]]
) -> None:
    workflow = tmp_path / "w.yml"
    workflow.write_bytes(text.encode())
    assert setup_uv_versions(workflow) == expected
