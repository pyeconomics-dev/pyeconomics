# tests/repo/test_file_headers.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Every copyright line names Pyeconomics LLC (Phase 6 Step 7; ADR-0009).

The maintainer assigned the project to Pyeconomics LLC in writing, so the LLC is
the copyright holder. Ruff's ``CPY001`` requires a notice in every Python file
but checks no holder; this test holds the holder:

- every tracked Python file's second line is ``# Copyright <year> Pyeconomics
  LLC``;
- any copyright line in any tracked text file (``Copyright <year>[-<year>]
  <holder>``, as a comment or bare) names Pyeconomics LLC;
- ``NOTICE`` and its byte copy in ``packages/pyeconomics-app/`` say so.

Third-party code keeps its own notice: the vendored tracker under
``web/vendor/``, and ``planning/``, roadmodel's kit, which the assignment
excludes. The files ruff excludes carry no header at all (the semgrep rules'
test cases, and ``scripts/legacy`` and ``tests/fixtures/legacy``, byte-exact).
``CITATION.cff`` and ``pyproject.toml``'s ``authors`` record authorship, not
ownership, and are not copyright lines.
"""

from __future__ import annotations

import re
import shutil
import subprocess  # nosec B404: runs git with fixed arguments
from pathlib import Path
from typing import Final

import pytest

REPO: Final = Path(__file__).resolve().parents[2]
HOLDER: Final = "Pyeconomics LLC"
HEADER: Final = re.compile(r"# Copyright (?P<year>20\d\d) Pyeconomics LLC")
# A copyright line: optional comment marker, "Copyright", optional (c) or ©,
# a year or a range of years, then the holder.
COPYRIGHT: Final = re.compile(
    r"^\s*(?:#|//|\*|<!--)?\s*Copyright\s+(?:\(c\)\s+|©\s+)?"
    r"\d{4}(?:\s*-\s*\d{4})?,?\s+(?P<holder>.+?)\s*(?:-->)?$",
    re.IGNORECASE,
)
THIRD_PARTY: Final = ("planning/", "web/vendor/")
# Ruff's own exclusions (pyproject.toml [tool.ruff]), which carry no header:
# the semgrep rules' deliberately unsafe test cases and the byte-exact 0.2.x
# recorder and its output. A copyright line there would still be checked.
NO_HEADER: Final = (".semgrep/tests/", "scripts/legacy/", "tests/fixtures/legacy/")


def _tracked() -> list[str]:
    git = shutil.which("git")
    if git is None:
        pytest.skip("git is not on PATH")
    listed = subprocess.run(  # noqa: S603  # nosec B603: git, fixed arguments, no shell
        [git, "ls-files", "-z"],
        cwd=REPO,
        capture_output=True,
        check=True,
    ).stdout
    return [name for name in listed.decode("utf-8").split("\0") if name]


def _ours(name: str) -> bool:
    return not name.startswith(THIRD_PARTY)


def _text(name: str) -> str | None:
    path = REPO / name
    if not path.is_file():
        return None
    data = path.read_bytes()
    if b"\0" in data[:8192]:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def test_every_python_file_names_the_llc_on_its_second_line() -> None:
    wrong = []
    for name in _tracked():
        if not name.endswith(".py") or not _ours(name) or name.startswith(NO_HEADER):
            continue
        text = _text(name)
        if text is None:
            continue
        lines = text.splitlines()
        if len(lines) < 2 or not HEADER.fullmatch(lines[1]):
            wrong.append(name)
    assert wrong == []


def test_every_copyright_line_names_the_llc() -> None:
    wrong = []
    for name in _tracked():
        if not _ours(name):
            continue
        text = _text(name)
        if text is None:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            found = COPYRIGHT.match(line)
            if found and found["holder"] != HOLDER:
                wrong.append(f"{name}:{number}")
    assert wrong == []


def _holder(line: str) -> str | None:
    found = COPYRIGHT.match(line)
    return None if found is None else found["holder"]


def test_the_pattern_catches_another_holder() -> None:
    assert _holder("# Copyright 2026 Someone Else") == "Someone Else"
    assert _holder("Copyright 2024-2026 Pyeconomics LLC") == HOLDER
    assert _holder("// Copyright (c) 2025 Other, Inc.") == "Other, Inc."
    # Prose that mentions copyright is not a copyright line.
    assert _holder("a source's copyright tags set its notice") is None


def test_notice_and_its_copy_name_the_llc() -> None:
    notice = (REPO / "NOTICE").read_bytes()
    assert notice == (REPO / "packages" / "pyeconomics-app" / "NOTICE").read_bytes()
    assert notice.decode("utf-8").splitlines()[1] == f"Copyright 2024-2026 {HOLDER}"
