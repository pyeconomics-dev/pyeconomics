# tests/data/test_openbb_closure.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""What the ``openbb`` extra installs (ADR-0014 decision 18; ADR-0004).

Many of OpenBB's own packages are AGPL-3.0-only, the ``openbb`` bundle depends
on some of them, and pyeconomics depends on none. The licence allowlist
(``scripts/checks/licences.py``) already holds every extra; this test says it of
this one by name, from ``uv.lock`` and each package's own metadata, so a later
``openbb-core`` that pulled one in fails here with the reason beside it.
"""

from __future__ import annotations

import importlib.metadata
import re
import tomllib
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
LOCK = tomllib.loads((ROOT / "uv.lock").read_text(encoding="utf-8"))
#: GPL, LGPL and AGPL, by identifier or in words, wherever the metadata says so.
COPYLEFT = re.compile(r"\b[AL]?GPL|GNU (?:Affero|General|Lesser)", re.IGNORECASE)


def _name(raw: str) -> str:
    return re.sub(r"[-_.]+", "-", raw).lower()


def closure(extra: str) -> dict[str, dict[str, Any]]:
    """Return every package an extra adds, on any platform, by its name."""
    packages: dict[str, dict[str, Any]] = {}
    for package in LOCK["package"]:
        packages.setdefault(_name(package["name"]), package)
    found: dict[str, dict[str, Any]] = {}
    pending = list(packages["pyeconomics"]["optional-dependencies"][extra])
    while pending:
        edge = pending.pop()
        name = _name(edge["name"])
        package = packages[name]
        for part in edge.get("extra", []):
            pending += package.get("optional-dependencies", {}).get(part, [])
        if name not in found:
            found[name] = package
            pending += package.get("dependencies", [])
    return found


def licence_text(name: str) -> str:
    """Return everything a package's metadata says of its licence, on one line."""
    metadata = importlib.metadata.metadata(name)
    said = [metadata.get("License-Expression") or "", metadata.get("License") or ""]
    said += [
        text
        for text in metadata.get_all("Classifier") or []
        if text.startswith("License ::")
    ]
    return " | ".join(text for text in said if text)


CLOSURE = closure("openbb")


def test_the_extra_is_openbb_core_and_no_other_openbb_package() -> None:
    assert [name for name in CLOSURE if name.startswith("openbb")] == ["openbb-core"]
    # A walk that stopped at the first package would prove nothing.
    assert {"openbb-core", "fastapi", "pydantic", "aiohttp"} <= set(CLOSURE)


@pytest.mark.parametrize("name", sorted(CLOSURE))
def test_no_package_of_the_extra_is_under_a_gnu_licence(name: str) -> None:
    try:
        said = licence_text(name)
    except importlib.metadata.PackageNotFoundError:
        # The lock covers every platform; one that belongs to another is read
        # there, and its markers say so.
        assert _elsewhere(name), f"{name} is in the extra and is not installed"
        return
    assert said, f"{name} declares no licence"
    assert not COPYLEFT.search(said), f"{name} is under {said}"


def _elsewhere(name: str) -> bool:
    """Whether every edge to a package in the extra carries a marker."""
    edges = [
        edge
        for package in CLOSURE.values()
        for edge in package.get("dependencies", [])
        if _name(edge["name"]) == name
    ]
    return bool(edges) and all("marker" in edge for edge in edges)


@pytest.mark.parametrize(
    "said",
    [
        "AGPL-3.0-only",
        "GNU Affero General Public License v3",
        "License :: OSI Approved :: GNU General Public License v3 (GPLv3)",
        "MIT AND LGPL-2.1-or-later",
    ],
)
def test_the_pattern_finds_each_way_a_gnu_licence_is_written(said: str) -> None:
    assert COPYLEFT.search(said)


@pytest.mark.parametrize("said", ["Apache-2.0", "MIT", "BSD-3-Clause", "PSF-2.0"])
def test_the_pattern_leaves_a_permissive_licence_alone(said: str) -> None:
    assert not COPYLEFT.search(said)


def test_the_extra_stays_out_of_all_and_out_of_the_hosted_group() -> None:
    project = PROJECT["project"]
    everything = " ".join(project["optional-dependencies"]["all"])
    assert "openbb" not in everything
    assert "openbb" not in " ".join(PROJECT["dependency-groups"]["hosted"])
    assert "openbb" not in " ".join(project["dependencies"])
