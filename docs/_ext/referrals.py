# docs/_ext/referrals.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Render a premium guide's referral link, labelled, when links are switched on.

ADR-0014 decision 19: referral links are declared in ``docs/data/referrals.toml``
alone, appear only in a provider's own guide under ``docs/data/premium/``, and
each has "(referral link)" beside it (ROADMAP section 5 "Affiliate disclosure").
:func:`load` refuses an entry for a broker-dealer, an investment adviser or an
issuer of securities, and any category but data or software. A guide holds
``{referral} <provider>`` in a directive's fence, which renders nothing while
``enabled`` is false.

Every HTML build is then read back (:func:`problems`): a page that carries a
declared link while the switch is off, outside its guide or without its label
fails the build, however the link got there.
"""

from __future__ import annotations

import html
import tomllib
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final
from urllib.parse import urlsplit

if TYPE_CHECKING:
    from collections.abc import Collection, Iterator, Mapping

#: The words beside every link.
LABEL: Final = "(referral link)"
CATEGORIES: Final = frozenset({"data", "software"})
#: Providers no referral link may name, whatever they also sell, each with why.
INELIGIBLE: Final[Mapping[str, str]] = {
    "alpaca": "a broker-dealer (Alpaca Securities LLC, FINRA CRD 288202)",
    "ib": "a broker-dealer (Interactive Brokers LLC)",
    "ibkr": "a broker-dealer (Interactive Brokers LLC)",
    "interactive_brokers": "a broker-dealer (Interactive Brokers LLC)",
    "nasdaq_data_link": "a listed issuer of securities that owns broker-dealers "
    "(Nasdaq, Inc.)",
}
_KEYS: Final = frozenset({"provider", "category", "programme", "url"})
#: Where a provider's guide is, as a built page's path without its suffix.
GUIDES: Final = "data/premium"


@dataclass(frozen=True, slots=True)
class Referral:
    """One vendor's referral link."""

    provider: str
    category: str
    programme: str
    """The vendor's public page about its programme."""
    url: str
    """The link the vendor issued, or ``programme`` until it has."""


@dataclass(frozen=True, slots=True)
class Referrals:
    """The declared links and whether the documentation shows them."""

    enabled: bool
    entries: tuple[Referral, ...]

    def of(self, provider: str) -> Referral | None:
        """Return a provider's link, or ``None`` when it has none to show."""
        if not self.enabled:
            return None
        return next((e for e in self.entries if e.provider == provider), None)


def _https(value: str) -> bool:
    parts = urlsplit(value)
    return (
        parts.scheme == "https"
        and bool(parts.hostname)
        and parts.username is None
        and not any(character.isspace() or character in "<>\"'" for character in value)
    )


def _entry(raw: Any, paid: Collection[str]) -> Referral:  # noqa: ANN401 - TOML
    if (
        not isinstance(raw, dict)
        or set(raw) != _KEYS
        or not all(isinstance(value, str) for value in raw.values())
    ):
        message = f"A referral has exactly the text keys {', '.join(sorted(_KEYS))}"
        raise ValueError(message)
    entry = Referral(**raw)
    reason = INELIGIBLE.get(entry.provider)
    if reason is not None:
        message = f"No referral link may go to {entry.provider}: it is {reason}"
        raise ValueError(message)
    if entry.category not in CATEGORIES:
        message = (
            f"{entry.provider}'s category is {entry.category!r}: only data and "
            "software companies may have a referral link"
        )
        raise ValueError(message)
    if entry.provider not in paid:
        message = f"{entry.provider} is not a paid provider pyeconomics ships"
        raise ValueError(message)
    if not (_https(entry.url) and _https(entry.programme)):
        message = f"{entry.provider}'s addresses must be plain https URLs"
        raise ValueError(message)
    return entry


def load(path: Path, paid: Collection[str]) -> Referrals:
    """Read and check the referral file; ``paid`` is every paid provider's id."""
    document = tomllib.loads(path.read_text(encoding="utf-8"))
    enabled = document.get("enabled")
    if set(document) - {"enabled", "referral"} or not isinstance(enabled, bool):
        message = "The referral file holds `enabled` (true or false) and `[[referral]]`"
        raise ValueError(message)
    entries = tuple(_entry(raw, paid) for raw in document.get("referral", []))
    if len({entry.provider for entry in entries}) != len(entries):
        message = "A provider has one referral link"
        raise ValueError(message)
    if enabled:
        for entry in entries:
            if entry.url == entry.programme:
                message = (
                    f"{entry.provider}'s url is still its programme's page: put the "
                    "link the vendor issued there before switching links on"
                )
                raise ValueError(message)
    return Referrals(enabled=enabled, entries=entries)


class _Links(HTMLParser):
    """Collect each link's address with the text that follows it."""

    def __init__(self) -> None:
        super().__init__()
        self.found: list[list[str]] = []
        self._inside = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "a":
            self.found.append([dict(attrs).get("href") or "", ""])
            self._inside = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "a":
            self._inside = False

    def handle_data(self, data: str) -> None:
        if self.found and not self._inside:
            self.found[-1][1] += data


def _wrong(name: str, entry: Referral, after: str, *, enabled: bool) -> str | None:
    """Say what is wrong with one declared link on a built page, if anything."""
    if not enabled:
        return "a referral link while they are switched off"
    if name != f"{GUIDES}/{entry.provider}":
        return f"{entry.provider}'s referral link outside its guide"
    if not after.lstrip().startswith(LABEL):
        return f"a referral link without {LABEL!r} beside it"
    return None


def problems(root: Path, referrals: Referrals) -> Iterator[str]:
    """Yield what is wrong with the declared links in a built HTML tree."""
    urls = {entry.url: entry for entry in referrals.entries}
    shown: set[str] = set()
    for page in sorted(root.rglob("*.html")):
        text = page.read_text(encoding="utf-8", errors="replace")
        if not any(url in text or html.escape(url) in text for url in urls):
            continue
        name = page.relative_to(root).with_suffix("").as_posix()
        links = _Links()
        links.feed(text)
        for href, after in links.found:
            entry = urls.get(href)
            if entry is None:
                continue
            shown.add(entry.provider)
            wrong = _wrong(name, entry, after, enabled=referrals.enabled)
            if wrong is not None:
                yield f"{name}: {wrong}"
    if referrals.enabled:
        for entry in referrals.entries:
            if entry.provider not in shown:
                yield f"{GUIDES}/{entry.provider}: its referral link is missing"


def setup(app: Any) -> dict[str, object]:  # noqa: ANN401
    """Install the directive and the check of the built pages."""
    from docutils import nodes  # noqa: PLC0415
    from sphinx.errors import ExtensionError  # noqa: PLC0415
    from sphinx.util.docutils import SphinxDirective  # noqa: PLC0415

    from pyeconomics.data import registry  # noqa: PLC0415
    from pyeconomics.data.quota import VENDOR_CLASSES  # noqa: PLC0415

    paid = {
        info.id: info.name
        for info in registry.installed().infos()
        if info.terms.licence in VENDOR_CLASSES
    }

    def declared(source: str, configured: str) -> Referrals:
        try:
            return load(Path(source, configured), paid)
        except ValueError as error:
            message = f"{configured}: {error}"
            raise ExtensionError(message) from error

    class ReferralDirective(SphinxDirective):
        """``{referral} <provider>``: the labelled link, or nothing."""

        required_arguments = 1

        def run(self) -> list[nodes.Node]:
            """Render the link with its label, where one is to be shown."""
            configured = self.config.referrals_file
            self.env.note_dependency(configured)
            provider = self.arguments[0]
            if provider not in paid:
                message = f"{provider} is not a paid provider"
                raise self.error(message)
            entry = declared(str(self.env.srcdir), configured).of(provider)
            if entry is None:
                return []
            link = nodes.reference(
                "", f"Sign up with {paid[provider]}", refuri=entry.url, internal=False
            )
            words = (
                f" {LABEL}. Pyeconomics LLC may be paid if you subscribe through it; "
                "you do not need it to use this provider."
            )
            return [nodes.paragraph("", "", link, nodes.Text(words))]

    def start(application: Any) -> None:  # noqa: ANN401
        declared(application.srcdir, application.config.referrals_file)

    def finish(application: Any, exception: Exception | None) -> None:  # noqa: ANN401
        if exception is not None or application.builder.format != "html":
            return
        referrals = declared(application.srcdir, application.config.referrals_file)
        found = list(problems(Path(application.outdir), referrals))
        if found:
            raise ExtensionError("\n".join(found))

    app.add_config_value("referrals_file", "data/referrals.toml", "env")
    app.add_directive("referral", ReferralDirective)
    app.connect("builder-inited", start)
    app.connect("build-finished", finish)
    return {"version": "1", "parallel_read_safe": True, "parallel_write_safe": True}
