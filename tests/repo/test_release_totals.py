# tests/repo/test_release_totals.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The totals the README and the documentation's home page state are the code's.

Both pages say how many models, domains, providers and catalog concepts
pyeconomics has. Each number is derived here from the registries, so a new
provider or concept fails this test until both pages say so. The README's link
to the release notes must also name notes that exist.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Final

import pytest

from pyeconomics.core.registry import installed
from pyeconomics.data import catalog
from pyeconomics.data import registry as providers

REPO: Final = Path(__file__).resolve().parents[2]
PAGES: Final = ("README.md", "docs/index.md")
TOTALS: Final = re.compile(
    r"\b(?P<models>\d+) (?:tested, cited economics and finance )?model families"
    r" across (?P<domains>\d+) domains\b.*?"
    r"\b(?P<providers>\d+) (?:providers|sources), (?P<concepts>\d+) catalog concepts\b"
)


def totals() -> dict[str, int]:
    """Count what is registered."""
    models = installed().models()
    return {
        "models": len(models),
        "domains": len({model.id.split(".", 1)[0] for model in models}),
        "providers": len(providers.ids()),
        "concepts": len(catalog.ids()),
    }


@pytest.mark.parametrize("page", PAGES)
def test_a_page_states_the_registered_totals(page: str) -> None:
    text = " ".join((REPO / page).read_text(encoding="utf-8").split())
    (stated,) = TOTALS.finditer(text)
    assert {name: int(n) for name, n in stated.groupdict().items()} == totals()


def test_the_readme_links_release_notes_that_exist() -> None:
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    (notes,) = re.findall(r"/blob/main/(docs/releases/[^)]+\.md)", readme)
    assert (REPO / notes).is_file(), notes
