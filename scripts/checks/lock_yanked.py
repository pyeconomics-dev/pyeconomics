# scripts/checks/lock_yanked.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""Fail if uv.lock pins a release PyPI has yanked.

Dependabot's uv updates move direct requirements only, so a transitive pin on a
release its authors later yanked stays in the lock until someone notices:
soupsieve 3.0 sat in uv.lock for six weeks (issues #110 and #184). This check
asks PyPI's JSON API about every package uv.lock pins from PyPI and fails on a
yanked one, naming its reason.

It fails closed: an answer it cannot read is a failure, never a pass, after
each request has waited TIMEOUT seconds for a slow PyPI (issue #364).

Usage, from the repository root (the `lock-yanked` prek hook runs it, and
security.yml's gate-deps job on every pull request):

    python scripts/checks/lock_yanked.py

Lift a yanked transitive pin with:

    uv lock --no-config --upgrade-package <package>
    uv export --no-config --all-groups --format pylock.toml --output-file pylock.toml
"""

from __future__ import annotations

import json
import sys
import tomllib
import urllib.request
from collections.abc import Callable, Iterable, Mapping
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from urllib.parse import quote

INDEX_URL = "https://pypi.org/simple"
API = "https://pypi.org/pypi"
TIMEOUT = 60
WORKERS = 16

Fetch = Callable[[str, str], Mapping[str, Any]]


def locked_releases(lock: Mapping[str, Any]) -> list[tuple[str, str]]:
    """Return every (name, version) the lock pins from PyPI, sorted."""
    return sorted(
        {
            (package["name"], package["version"])
            for package in lock.get("package", [])
            if str(package.get("source", {}).get("registry", "")).rstrip("/")
            == INDEX_URL
        }
    )


def fetch_release(name: str, version: str) -> Mapping[str, Any]:
    """Return PyPI's JSON for one release."""
    url = f"{API}/{quote(name, safe='')}/{quote(version, safe='')}/json"
    request = urllib.request.Request(  # noqa: S310 - a fixed https URL on PyPI
        url, headers={"Accept": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # nosec B310 # noqa: S310 - a fixed https URL on PyPI
        data: Mapping[str, Any] = json.load(response)
    return data


def problem(name: str, version: str, fetch: Fetch) -> str | None:
    """Return why one release fails the check, or None."""
    try:
        info = fetch(name, version)["info"]
    except Exception as error:  # noqa: BLE001 - every failure fails closed
        return f"{name} {version}: PyPI could not be read ({type(error).__name__})"
    if info.get("yanked"):
        reason = str(info.get("yanked_reason") or "no reason given").strip()
        return f"{name} {version} is yanked: {reason}"
    return None


def check(releases: Iterable[tuple[str, str]], fetch: Fetch) -> list[str]:
    """Return a line for each yanked or unreadable release."""
    pairs = list(releases)
    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        found = pool.map(lambda pair: problem(*pair, fetch), pairs)
        return [line for line in found if line is not None]


def main(root: Path = Path()) -> int:
    """Check the lock under ``root``; return the exit status."""
    lock = tomllib.loads((root / "uv.lock").read_text(encoding="utf-8"))
    releases = locked_releases(lock)
    problems = check(releases, fetch_release)
    for line in problems:
        print(f"uv.lock: {line}", file=sys.stderr)
    if problems:
        print(
            "Lift each with `uv lock --no-config --upgrade-package <package>`.",
            file=sys.stderr,
        )
        return 1
    print(f"uv.lock: none of {len(releases)} releases from PyPI is yanked")
    return 0


if __name__ == "__main__":
    sys.exit(main())
