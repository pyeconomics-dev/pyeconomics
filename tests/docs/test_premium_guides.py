# tests/docs/test_premium_guides.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Hold the premium-data guides and the capability matrix to the providers.

A guide states a vendor's class, terms, plans and storage in prose a user relies
on to stay within a licence, so each fact is compared with the provider's own
metadata here; so is every cell of the generated matrix.
"""

from __future__ import annotations

import importlib.util
import re
from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, Final

import pytest

from pyeconomics import data
from pyeconomics.data import (
    Authentication,
    CachePolicy,
    KeyPlacement,
    LlmUse,
    ProviderInfo,
    registry,
)
from pyeconomics.data.catalog.definitions import Candidate
from pyeconomics.data.providers.base import KeyPart, KeySlot, Platform
from pyeconomics.data.quota import VENDOR_CLASSES

if TYPE_CHECKING:
    from types import ModuleType

ROOT: Final = Path(__file__).resolve().parents[2]
PREMIUM: Final = ROOT / "docs" / "data" / "premium"
INFOS: Final = {info.id: info for info in registry.installed().infos()}
PAID: Final = tuple(
    name for name, info in INFOS.items() if info.terms.licence in VENDOR_CLASSES
)
#: The bridge's guide is its own page, whose tables test_provider_openbb.py holds.
ELSEWHERE: Final = {"openbb": "../openbb.md"}
GUIDES: Final = tuple(name for name in PAID if name not in ELSEWHERE)
SECTIONS: Final = [
    "At a glance",
    "What it covers",
    "Install and set the key",
    "Plans",
    "Usage and limits",
    "The terms that bind you",
    "What never leaves your machine",
]


def _load(name: str) -> ModuleType:
    path = ROOT / "docs" / "_ext" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"{name}_premium", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def generator() -> ModuleType:
    return _load("provider_pages")


def _text(name: str) -> str:
    return (PREMIUM / f"{name}.md").read_text(encoding="utf-8")


def _section(page: str, title: str) -> str:
    return page.split(f"\n## {title}\n", 1)[1].split("\n## ", 1)[0]


def _rows(table: str) -> list[list[str]]:
    """Return a Markdown table's rows under its header, cell by cell."""
    lines = [line for line in table.splitlines() if line.startswith("|")]
    return [line.strip("| ").split(" | ") for line in lines[2:]]


def _codes(names: list[str]) -> str:
    return ", ".join(f"`{name}`" for name in names)


def _concepts(provider: str) -> list[str]:
    return [
        concept
        for concept in data.catalog.ids()
        if any(
            isinstance(candidate, Candidate) and candidate.provider == provider
            for candidate in data.catalog.get(concept).candidates
        )
    ]


def facts(info: ProviderInfo) -> dict[str, str]:
    """What a guide's "At a glance" table must say, from the metadata alone."""
    terms = info.terms
    stored = [plan.name for plan in info.plans if plan.storage]
    fed = [plan.name for plan in info.plans if plan.models]
    if terms.cache is CachePolicy.FORBIDDEN or not stored:
        storage = "never written to disk, whatever `cache_licensed` says"
    else:
        storage = f"only with `cache_licensed` on, under {_codes(stored)}"
    concepts = _concepts(info.id)
    return {
        "Provider id": f"`{info.id}`",
        "Licence class": f"`{terms.licence.value}`",
        "Language-model use (`llm_use`)": f"`{terms.llm_use.value}`",
        "Storage": storage,
        "Live data in a model": f"under {_codes(fed)}" if fed else "refused",
        "Key": _codes(
            [
                name
                for variable, part in zip(
                    info.key_variables, info.auth.part_names, strict=True
                )
                for name in (variable, *info.auth.aliases_of(part))
            ]
        ),
        "Extra": f"`{info.extra}`" if info.extra else "none",
        "Concepts": _codes(concepts) or "none: ask for its series by id",
        "Terms": f"[terms page]({terms.terms_url}), read on "
        f"{terms.checked.isoformat()}",
        "Attribution": terms.attribution,
    }


def _stated(page: str) -> dict[str, str]:
    return {row[0]: row[1] for row in _rows(_section(page, "At a glance"))}


# --- the guides ----------------------------------------------------------------


def test_every_paid_provider_has_a_guide_and_the_index_lists_it() -> None:
    assert {path.stem for path in PREMIUM.glob("*.md")} - {"_matrix"} == {
        *GUIDES,
        "index",
    }
    index = _text("index")
    toctree = re.search(r"```\{toctree\}\n(.*?)```", index, re.DOTALL)
    assert toctree is not None
    listed = [line for line in toctree[1].split() if not line.startswith(":")]
    assert sorted(set(listed) - {"1"}) == sorted(GUIDES)
    for name in GUIDES:
        assert f"]({name}.md)" in index, name
        assert f'"{name}.md"' in (ROOT / "docs" / "conftest.py").read_text("utf-8")
    for name, page in ELSEWHERE.items():
        assert name in PAID
        assert f"]({page})" in index, name


def test_the_data_section_the_index_and_the_readme_lead_to_the_guides() -> None:
    docs = ROOT / "docs"
    assert "\ndata/premium/index\n" in (docs / "index.md").read_text("utf-8")
    for page in ("index", "keys", "fallback", "openbb"):
        text = (docs / "data" / f"{page}.md").read_text("utf-8")
        assert "](premium/index.md)" in text, page
    assert "/data/premium/index.html)" in (ROOT / "README.md").read_text("utf-8")


@pytest.mark.parametrize("name", GUIDES)
def test_a_guide_has_the_shared_shape(name: str) -> None:
    assert re.findall(r"^## (.+)$", _text(name), re.MULTILINE) == SECTIONS


@pytest.mark.parametrize("name", GUIDES)
def test_a_guides_facts_are_its_providers(name: str) -> None:
    assert _stated(_text(name)) == facts(INFOS[name])


@pytest.mark.parametrize("name", GUIDES)
def test_a_guides_plans_are_its_providers(name: str, generator: ModuleType) -> None:
    info = INFOS[name]
    section = _section(_text(name), "Plans")
    assert _rows(section) == [
        [
            f"`{plan.name}`",
            generator.plan_limits(plan),
            "yes" if plan.storage else "no",
            "yes" if plan.models else "no",
        ]
        for plan in info.plans
    ]
    assert f"`{info.plans[0].name}` is the" in section
    named = re.search(rf'\[plans\]\n{name} = "(\w+)"', section)
    assert named is not None
    assert named[1] in {plan.name for plan in info.plans}


@pytest.mark.parametrize("name", GUIDES)
def test_a_guide_quotes_the_notice_and_names_every_host(name: str) -> None:
    info, page = INFOS[name], _text(name)
    quoted = " ".join(
        line.removeprefix("> ")
        for line in _section(page, "The terms that bind you").splitlines()
        if line.startswith("> ")
    )
    assert info.terms.notice == quoted
    kept = _section(page, "What never leaves your machine")
    for host in info.hosts:
        assert f"`{host}`" in kept, host


@pytest.mark.parametrize("name", GUIDES)
def test_a_guide_says_how_its_usage_is_counted(name: str) -> None:
    section = " ".join(_section(_text(name), "Usage and limits").split())
    assert f"`pyeconomics data usage {name}`" in section
    assert ("`track_usage`" in section) is INFOS[name].usage_opt_in
    quota = any(
        plan.per_day or plan.per_month or plan.symbols_per_month
        for plan in INFOS[name].plans
    )
    assert ("`quota_exceeded`" in section) is quota


@pytest.mark.parametrize("name", GUIDES)
def test_a_guide_sets_a_key_only_from_a_prompt(name: str) -> None:
    page = _text(name)
    assert f"pyeconomics keys set {name}\n" in page
    assert f'Secret("{name}", getpass(' in page
    assert "session_key(" in page
    # No key, as a value or as an assignment.
    assert re.search(r"[A-Z]+_API_KEY\s*=", page) is None
    assert re.search(r"(token|password|secret)\s*=", page, re.IGNORECASE) is None


@pytest.mark.parametrize("name", GUIDES)
def test_an_example_shows_no_answer_a_vendor_sent(name: str) -> None:
    for block in re.findall(r"```pycon\n(.*?)```", _text(name), re.DOTALL):
        assert all(line.startswith((">>> ", "... ")) for line in block.splitlines())


def test_a_changed_term_no_longer_matches_its_guide() -> None:
    info = INFOS["tiingo"]
    changed = replace(info, terms=replace(info.terms, llm_use=LlmUse.FORBIDDEN))
    assert _stated(_text("tiingo")) != facts(changed)


# --- the capability matrix -----------------------------------------------------


def _tables(text: str) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    first, second = text.split("### Limits and terms\n")
    access = {row[1].strip("`"): row for row in _rows(first)}
    by_page = {re.sub(r".*/(\w+)\.md\)$", r"\1", row[0]): row for row in _rows(second)}
    return access, by_page


def test_the_matrix_has_every_provider_and_says_what_its_metadata_says(
    generator: ModuleType,
) -> None:
    access, terms = _tables(generator.matrix(registry.installed().infos()))
    assert set(access) == set(terms) == set(INFOS)
    assert tuple(access)[: len(PAID)] == tuple(sorted(PAID))
    for name, info in INFOS.items():
        _, _, licence, capabilities, credential, extra, platforms = access[name]
        assert licence == f"`{info.terms.licence.value}`", name
        assert capabilities.split(", ") == [c.value for c in info.capabilities]
        for variable in info.key_variables:
            assert f"`{variable}`" in credential, name
        assert (credential == "none") is (info.auth.kind.value == "none"), name
        assert extra == (f"`{info.extra}`" if info.extra else "none"), name
        assert platforms.split(", ") == [p.value for p in info.platforms], name
        _, plans, published, llm_use, caching, page = terms[name]
        assert re.findall(r"`(\w+)`:", plans) == [plan.name for plan in info.plans]
        for limit in info.rate_limits:
            assert f"{limit.requests:,}/{limit.per}" in published, name
        assert llm_use == f"`{info.terms.llm_use.value}`", name
        assert caching == f"`{info.terms.cache.value}`", name
        assert info.terms.terms_url in page, name
        assert info.terms.checked.isoformat() in page, name


@pytest.mark.parametrize(
    "changes",
    [
        {"extra": "keyring"},
        {"platforms": (Platform.LINUX,)},
        {"rate_limits": ()},
        {"plans": ()},
        {"auth": Authentication()},
    ],
    ids=lambda changes: next(iter(changes)),
)
def test_a_row_moves_with_its_provider(
    generator: ModuleType, changes: dict[str, object]
) -> None:
    info = INFOS["tiingo"]
    changed = replace(info, **changes)  # type: ignore[arg-type]
    assert generator.matrix([changed]) != generator.matrix([info])


def test_the_matrix_lists_each_part_of_a_credential_and_its_aliases(
    generator: ModuleType,
) -> None:
    auth = Authentication.in_parts(
        KeyPart(
            name="key_id",
            slot=KeySlot(KeyPlacement.HEADER, "X-Key-Id"),
            aliases=("VENDOR_ID",),
        ),
        KeyPart(name="secret", slot=KeySlot(KeyPlacement.HEADER, "X-Secret")),
    )
    info = replace(INFOS["tiingo"], auth=auth)
    assert generator.credential(info) == (
        "`TIINGO_KEY_ID`, `VENDOR_ID`, `TIINGO_SECRET`"
    )


def test_the_matrix_is_written_where_the_index_includes_it(
    generator: ModuleType, tmp_path: Path
) -> None:
    path = generator.write_matrix(tmp_path, registry.installed())
    assert path == tmp_path / "data" / "premium" / "_matrix.md"
    assert path.read_text(encoding="utf-8") == generator.matrix(INFOS.values())
    assert "```{include} _matrix.md\n```" in _text("index")
    ignored = (ROOT / ".gitignore").read_text("utf-8").splitlines()
    assert "docs/data/premium/_matrix.md" in ignored
