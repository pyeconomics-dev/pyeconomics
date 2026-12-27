# tests/docs/test_referrals.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Referral links: off, declared in one file, eligible, and labelled when on.

ADR-0014 decision 19 and ROADMAP section 5 ("Affiliate disclosure", "No
securities referrals"). The last tests build a small documentation site with the
switch on and read its HTML. They need Sphinx, which only the ``docs`` group
installs: ci.yml's docs job runs this file with it.
"""

from __future__ import annotations

import importlib.util
import subprocess  # nosec B404
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Final

import pytest

from pyeconomics.data import registry
from pyeconomics.data.quota import VENDOR_CLASSES

if TYPE_CHECKING:
    from types import ModuleType

ROOT: Final = Path(__file__).resolve().parents[2]
SHIPPED: Final = ROOT / "docs" / "data" / "referrals.toml"
PREMIUM: Final = ROOT / "docs" / "data" / "premium"
PAID: Final = frozenset(
    info.id
    for info in registry.installed().infos()
    if info.terms.licence in VENDOR_CLASSES
)
#: An invented link in the form a vendor issues.
LINK: Final = "https://eodhd.com/?via=example&plan=a"
PROGRAMME: Final = "https://affiliates.eodhd.com/"

needs_sphinx = pytest.mark.skipif(
    importlib.util.find_spec("sphinx") is None,
    reason="ci.yml's docs job runs this with the docs group",
)


@pytest.fixture(scope="module")
def referrals() -> ModuleType:
    path = ROOT / "docs" / "_ext" / "referrals.py"
    spec = importlib.util.spec_from_file_location("referrals_test", path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # a slotted dataclass looks its module up
    spec.loader.exec_module(module)
    return module


def _toml(*, enabled: bool = True, **changes: str) -> str:
    entry = {
        "provider": "eodhd",
        "category": "data",
        "programme": PROGRAMME,
        "url": LINK,
        **changes,
    }
    lines = [f'{name} = "{value}"' for name, value in entry.items()]
    return "\n".join([f"enabled = {str(enabled).lower()}", "[[referral]]", *lines])


def _file(directory: Path, text: str) -> Path:
    path = directory / "referrals.toml"
    path.write_bytes(text.encode("utf-8"))
    return path


# --- the file ------------------------------------------------------------------


def test_the_shipped_file_is_switched_off(referrals: ModuleType) -> None:
    shipped = referrals.load(SHIPPED, PAID)
    assert shipped.enabled is False
    assert [entry.provider for entry in shipped.entries] == ["eodhd"]
    assert shipped.of("eodhd") is None


def test_every_guide_that_may_carry_a_link_has_its_place(
    referrals: ModuleType,
) -> None:
    for path in PREMIUM.glob("*.md"):
        if path.stem in {"index", "_matrix"}:
            continue
        held = f"```{{referral}} {path.stem}\n```" in path.read_text("utf-8")
        assert held is (path.stem not in referrals.INELIGIBLE), path.stem


@pytest.mark.parametrize(
    "provider", ["alpaca", "ib", "ibkr", "interactive_brokers", "nasdaq_data_link"]
)
@pytest.mark.parametrize("enabled", [True, False])
def test_a_broker_an_adviser_or_an_issuer_is_refused(
    referrals: ModuleType, tmp_path: Path, provider: str, *, enabled: bool
) -> None:
    path = _file(tmp_path, _toml(enabled=enabled, provider=provider))
    # Refused for what it is, even once pyeconomics ships its provider.
    with pytest.raises(ValueError, match="No referral link may go to"):
        referrals.load(path, PAID | {provider})


@pytest.mark.parametrize("category", ["brokerage", "adviser", "securities", "Data", ""])
def test_any_other_category_is_refused(
    referrals: ModuleType, tmp_path: Path, category: str
) -> None:
    with pytest.raises(ValueError, match="only data and software"):
        referrals.load(_file(tmp_path, _toml(category=category)), PAID)


def test_a_software_company_is_admitted(referrals: ModuleType, tmp_path: Path) -> None:
    loaded = referrals.load(_file(tmp_path, _toml(category="software")), PAID)
    assert loaded.of("eodhd").url == LINK
    assert loaded.of("tiingo") is None


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        (_toml(provider="bls"), "not a paid provider"),
        (_toml(provider="fmp"), "not a paid provider"),
        (_toml(url="http://eodhd.com/?via=a"), "plain https"),
        (_toml(url="https://someone" + "@" + "eodhd.com/"), "plain https"),
        (_toml(url="javascript:void(0)"), "plain https"),
        (_toml(url=PROGRAMME), "still its programme's page"),
        (_toml(note="x"), "exactly the text keys"),
        (_toml() + "\n" + _toml().partition("\n")[2], "one referral link"),
        ("referral = []", "`enabled`"),
        ('enabled = "false"', "`enabled`"),
        ("enabled = false\nshow = true", "`enabled`"),
    ],
)
def test_a_malformed_file_is_refused(
    referrals: ModuleType, tmp_path: Path, text: str, problem: str
) -> None:
    with pytest.raises(ValueError, match=problem):
        referrals.load(_file(tmp_path, text), PAID)


# --- the built pages -----------------------------------------------------------

ANCHOR: Final = f'<a href="{LINK.replace("&", "&amp;")}">Sign up with EODHD</a>'


def _problems(
    module: ModuleType, tmp_path: Path, page: str, body: str, *, enabled: bool = True
) -> list[str]:
    loaded = module.load(_file(tmp_path, _toml(enabled=enabled)), PAID)
    target = tmp_path / "html" / f"{page}.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(f"<p>{body}</p>".encode())
    return list(module.problems(tmp_path / "html", loaded))


GUIDE: Final = "data/premium/eodhd"


def test_a_labelled_link_in_its_guide_passes(
    referrals: ModuleType, tmp_path: Path
) -> None:
    body = f"{ANCHOR} (referral link). More."
    assert _problems(referrals, tmp_path, GUIDE, body) == []


@pytest.mark.parametrize(
    ("page", "body", "enabled", "problem"),
    [
        (GUIDE, f"{ANCHOR}.", True, "without '(referral link)'"),
        (GUIDE, f"{ANCHOR} is a (referral link)", True, "without '(referral link)'"),
        (GUIDE, f"{ANCHOR} (referral link) {ANCHOR}", True, "without"),
        (GUIDE, "Nothing.", True, "its referral link is missing"),
        ("index", f"{ANCHOR} (referral link)", True, "outside its guide"),
        ("data/premium/tiingo", f"{ANCHOR} (referral link)", True, "outside its"),
        (GUIDE, f"{ANCHOR} (referral link)", False, "switched off"),
    ],
)
def test_a_link_shown_wrongly_is_a_problem(  # noqa: PLR0913 - one row of a table
    referrals: ModuleType,
    tmp_path: Path,
    page: str,
    body: str,
    problem: str,
    *,
    enabled: bool,
) -> None:
    found = _problems(referrals, tmp_path, page, body, enabled=enabled)
    assert any(problem in line for line in found), found


def _build(directory: Path, toml: str, guide: str) -> subprocess.CompletedProcess[str]:
    """Build a small site that holds one real guide's directive."""
    source = directory / "docs"
    (source / "data" / "premium").mkdir(parents=True)
    _file(source / "data", toml)
    (source / "conf.py").write_bytes(
        f"import sys\nsys.path.insert(0, {str(ROOT / 'docs' / '_ext')!r})\n"
        'extensions = ["myst_parser", "referrals"]\n'.encode()
    )
    toctree = "```{toctree}\ndata/premium/eodhd\n```"
    (source / "index.md").write_bytes(f"# Index\n\n{toctree}\n".encode())
    (source / "data" / "premium" / "eodhd.md").write_bytes(guide.encode())
    # This interpreter, on files made above.
    return subprocess.run(  # noqa: S603  # nosec B603
        [sys.executable, "-m", "sphinx", "-W", "-b", "html", source, directory / "out"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
        timeout=120,
    )


DIRECTIVE: Final = "# EODHD\n\n```{referral} eodhd\n```\n"


@needs_sphinx
def test_a_build_with_links_on_labels_the_link(tmp_path: Path) -> None:
    built = _build(tmp_path, _toml(), DIRECTIVE)
    assert built.returncode == 0, built.stderr
    page = (tmp_path / "out" / "data/premium/eodhd.html").read_text("utf-8")
    assert "Sign up with EODHD</a> (referral link)." in page
    assert "https://eodhd.com/?via=example&amp;plan=a" in page


@needs_sphinx
def test_a_build_with_links_off_shows_none(tmp_path: Path) -> None:
    built = _build(tmp_path, _toml(enabled=False), DIRECTIVE)
    assert built.returncode == 0, built.stderr
    page = (tmp_path / "out" / "data/premium/eodhd.html").read_text("utf-8")
    assert "eodhd.com" not in page
    assert "referral link" not in page


@needs_sphinx
@pytest.mark.parametrize(
    ("toml", "guide", "problem"),
    [
        (_toml(), f"{DIRECTIVE}\n[EODHD]({LINK}) sells data.\n", "without"),
        (_toml(enabled=False), f"# E\n\n[EODHD]({LINK})\n", "switched off"),
        (_toml(provider="alpaca"), DIRECTIVE, "broker-dealer"),
        (_toml(), "# E\n\n```{referral} bls\n```\n", "not a paid provider"),
    ],
    ids=["unlabelled", "off", "broker", "free-source"],
)
def test_a_build_fails_on_a_link_shown_wrongly(
    tmp_path: Path, toml: str, guide: str, problem: str
) -> None:
    built = _build(tmp_path, toml, guide)
    assert built.returncode != 0
    assert problem in built.stderr
