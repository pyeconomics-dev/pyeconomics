# scripts/checks/hosted_banned.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Fail if the hosted image installs a client of a source it may not serve.

The hosted service serves only hosted-safe data (ADR-0005, ADR-0014 decision 4),
so the image carries no library a provider of any other class needs: the banned
list is derived, never written by hand. It is the requirements of every extra a
provider that is not hosted-safe declares (yfinance's, a vendor's client), less
anything the base install, a hosted-safe provider's extra or any other extra
also needs (``sdmx`` serves hosted-safe sources too), plus :data:`ALWAYS`:
``keyring``, which hosted mode never reads, and ``blpapi``, Bloomberg's client,
which pyeconomics never declares as a requirement. A new vendor is banned by
declaring its extra on its provider.

ci.yml's ``container`` job runs it inside the image, from standard input::

    docker exec -i pyeconomics-smoke python - < scripts/checks/hosted_banned.py

and ``tests/server/test_container.py`` holds the Dockerfile to the same list.
Exit status: 0 when none is installed, 1 naming each installed one.
"""

from __future__ import annotations

import importlib.metadata
import re
import sys
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable, Mapping

__all__ = [
    "ALWAYS",
    "banned",
    "banned_extras",
    "derive",
    "installed_banned",
    "main",
    "normalized",
    "requirements_by_extra",
]

#: Banned whatever the providers declare: distribution names, normalized.
ALWAYS = ("blpapi", "keyring")

_NAME = re.compile(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)")
_EXTRA = re.compile(r"""\bextra\s*==\s*["']([^"']+)["']""")
#: The extra that gathers every other; it says nothing of a provider's needs.
_ALL = "all"


def normalized(name: str) -> str:
    """Return a distribution name as PEP 503 compares it."""
    return re.sub(r"[-_.]+", "-", name).lower()


def requirements_by_extra(
    requirements: Iterable[str],
) -> dict[str | None, frozenset[str]]:
    """Group requirement strings by the extra that asks for them (``None``: base)."""
    grouped: dict[str | None, set[str]] = {}
    for requirement in requirements:
        name = _NAME.match(requirement)
        if name is None:
            continue
        marker = requirement.partition(";")[2]
        extra = _EXTRA.search(marker)
        key = normalized(extra.group(1)) if extra else None
        grouped.setdefault(key, set()).add(normalized(name.group(1)))
    return {key: frozenset(names) for key, names in grouped.items()}


def banned_extras(infos: Iterable[Any]) -> tuple[str, ...]:
    """Return the extras only providers that are not hosted-safe declare."""
    held = [info for info in infos if getattr(info, "extra", None)]
    safe = {
        normalized(info.extra)
        for info in held
        if info.terms.licence.value == "hosted-safe"
    }
    others = {
        normalized(info.extra)
        for info in held
        if info.terms.licence.value != "hosted-safe"
    }
    return tuple(sorted(others - safe))


def derive(
    infos: Iterable[Any], requirements: Mapping[str | None, frozenset[str]]
) -> tuple[str, ...]:
    """Return the banned distribution names, normalized and sorted.

    ``infos`` are the providers' :class:`~pyeconomics.data.ProviderInfo`;
    ``requirements`` the package's requirements by extra
    (:func:`requirements_by_extra`).
    """
    extras = set(banned_extras(infos))
    wanted = set().union(*(requirements.get(extra, frozenset()) for extra in extras))
    needed = set().union(
        *(
            names
            for extra, names in requirements.items()
            if extra not in extras and extra != _ALL
        )
    )
    return tuple(sorted((wanted - needed) | set(ALWAYS)))


def banned() -> tuple[str, ...]:
    """Return the banned list for the installed providers and package."""
    from pyeconomics.data import registry  # noqa: PLC0415 - loaded when run

    requirements = importlib.metadata.requires("pyeconomics") or []
    return derive(registry.installed().infos(), requirements_by_extra(requirements))


def installed_banned(
    names: Iterable[str], distributions: Callable[[], Iterable[Any]]
) -> list[str]:
    """Return the banned names among the installed distributions, sorted."""
    present = {
        normalized(dist.metadata["Name"])
        for dist in distributions()
        if dist.metadata["Name"]
    }
    return sorted(set(names) & present)


def main() -> int:
    """Check the running environment; return the exit status."""
    names = banned()
    found = installed_banned(names, importlib.metadata.distributions)
    if found:
        sys.stderr.write(
            f"hosted_banned: the image installs {', '.join(found)}, a client of a "
            "source hosted mode may not serve\n"
        )
        return 1
    sys.stdout.write(f"hosted_banned: none of {', '.join(names)} is installed\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
