# src/pyeconomics/data/providers/rules.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The rules ``pyeconomics.data.registry.validate()`` holds every provider to.

Each rule has a slug, and each problem a rule reports names the provider and the
slug (``<id>: [<rule>] <detail>``), so a failure says what to fix. The rules
encode ADR-0005 (a licence class, terms and attribution are required, and a
vendor's data is closed by default), ADR-0011 decisions 7 to 10 (terms, the
provider contract, exact HTTPS hosts and published limits), ADR-0014 decisions 3
and 6 (a credential in parts, and a paid source's plans) and ADR-0003 (a
released id is permanent).

``ProviderInfo`` accepts what it is given, so a flaw is reported here, once and
by name, instead of failing at construction. For that reason every rule reads a
field as an ``object`` and checks its type: a hand-built or corrupted
``ProviderInfo`` is the case a rule exists for. A rule never reads the clock: the
13-month freshness of a provider's terms is a test
(``tests/providers/test_provider_terms.py``), not a rule.
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

from pyeconomics.core import _fields as f
from pyeconomics.core.errors import InputError
from pyeconomics.core.provenance import (
    CONCEPT_ID_PATTERN,
    DATA_DATE_BOUNDS,
    LicenceClass,
    LlmUse,
)
from pyeconomics.data.config import ENV_PREFIX, MAX_TTL_SECONDS
from pyeconomics.data.providers.base import (
    Access,
    Authentication,
    AuthKind,
    Capability,
    DataProvider,
    KeyPart,
    KeyPlacement,
    KeySlot,
    Plan,
    Platform,
    ProviderInfo,
    RateLimit,
)
from pyeconomics.data.redaction import is_credential_header, is_credential_parameter
from pyeconomics.data.terms import CachePolicy, Terms
from pyeconomics.data.transport.base import HOST_PATTERN

if TYPE_CHECKING:
    from collections.abc import Mapping

    from pyeconomics.core._released import Released
    from pyeconomics.core.registry import Provider

__all__ = [
    "RULES",
    "Problem",
    "check_provider",
    "check_released",
    "check_released_concepts",
]

#: Every rule slug ``validate()`` can report. Tests hold each to a toy violation.
RULES: Final = (
    "provider-id",
    "terms",
    "attribution",
    "notice",
    "llm-use",
    "cache-policy",
    "hosts",
    "rate-limit",
    "capabilities",
    "auth",
    "plans",
    "extra",
    "platforms",
    "size-cap",
    "released",
    "released-concept",
    "duplicate-id",
    "spec",
)

_ID: Final = re.compile(r"[a-z][a-z0-9_]{0,63}")
_RESERVED_IDS: Final = frozenset({"index"})
_VERSION: Final = re.compile(r"\d+(?:\.\d+)*(?:(?:a|b|rc)\d+)?")
_PLACEHOLDERS: Final = frozenset(
    {
        "fixme",
        "n/a",
        "na",
        "none",
        "placeholder",
        "tbc",
        "tbd",
        "todo",
        "unknown",
        "xxx",
    }
)
_TOKEN: Final = re.compile(r"[A-Za-z][A-Za-z0-9_.$\[\]-]{0,63}")
_SCHEME: Final = re.compile(r"[A-Za-z][A-Za-z0-9-]{0,31}")
_WINDOWS: Final = ("second", "minute", "hour", "day")
_MAX_HOSTS: Final = 16
_MAX_LIMITS: Final = 4
_MAX_REQUESTS_PER_WINDOW: Final = 1_000_000
_MIN_SIZE_CAP: Final = 1_024
_MAX_SIZE_CAP: Final = 1_073_741_824
_VENDOR_CLASSES: Final = frozenset({LicenceClass.BYOK, LicenceClass.PREMIUM_LOCAL})
_ALIAS: Final = re.compile(r"[A-Z][A-Z0-9_]{0,63}")
_MAX_ALIASES: Final = 4
_MIN_PARTS: Final = 2
_MAX_PARTS: Final = 4
_MAX_PLANS: Final = 12
#: Each limit a plan may set, and its largest value.
_PLAN_LIMITS: Final = {
    "per_minute": _MAX_REQUESTS_PER_WINDOW,
    "per_hour": _MAX_REQUESTS_PER_WINDOW,
    "per_day": 1_000_000_000,
    "per_month": 1_000_000_000,
    "symbols_per_month": 1_000_000_000,
}
_PLAN_TERMS: Final = ("storage", "processing", "models")

#: Each capability and the hook pairs a provider overrides to implement it.
_HOOKS: Final = {
    Capability.FETCH: ("build_requests", "parse"),
    Capability.RECORDS: ("build_records", "parse_records"),
    Capability.SEARCH: ("build_search", "parse_search"),
    Capability.DESCRIBE: ("build_describe", "parse_describe"),
    Capability.VINTAGES: ("build_vintages", "parse_vintages"),
}


@dataclass(frozen=True, slots=True)
class Problem:
    """One thing wrong with a provider, naming the provider and the rule."""

    provider: str
    rule: str
    detail: str

    def __str__(self) -> str:
        """Render as ``<provider>: [<rule>] <detail>``."""
        return f"{self.provider}: [{self.rule}] {self.detail}"


class _Report:
    def __init__(self, provider_id: str) -> None:
        self.provider_id = provider_id
        self.problems: list[Problem] = []

    def add(self, rule: str, detail: str) -> None:
        self.problems.append(Problem(self.provider_id, rule, detail))


def _get(obj: object, name: str) -> object:
    """Read a field as an ``object``, so a rule may check its type."""
    return getattr(obj, name, None)


def _is_placeholder(text: str) -> bool:
    return text.strip(" .:;-").casefold() in _PLACEHOLDERS


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _whole(value: object, low: int, high: int) -> bool:
    return (
        isinstance(value, int) and not isinstance(value, bool) and low <= value <= high
    )


# --- the rules -------------------------------------------------------------------


def _check_id(info: ProviderInfo, report: _Report) -> None:
    provider_id = _get(info, "id")
    if not isinstance(provider_id, str) or not _ID.fullmatch(provider_id):
        report.add(
            "provider-id",
            f"the id {provider_id!r} must be snake_case: a letter, then letters, "
            "digits and underscores, at most 64 characters",
        )
    elif provider_id in _RESERVED_IDS:
        report.add("provider-id", f"{provider_id!r} is reserved (it names a docs page)")
    if not _is_text(_get(info, "name")):
        report.add("provider-id", "the provider needs a name")
    try:
        f.terms_url(_get(info, "homepage"), "homepage")
    except InputError as error:
        report.add("provider-id", f"the homepage is not a public https page: {error}")


def _check_terms(info: ProviderInfo, report: _Report) -> Terms | None:
    terms = _get(info, "terms")
    if not isinstance(terms, Terms):
        report.add(
            "terms",
            "the provider has no complete Terms: a licence class, the terms page, "
            "the date it was read, attribution, llm_use and a cache policy "
            "(ADR-0005 rule 1)",
        )
        return None
    licence = _get(terms, "licence")
    if not isinstance(licence, LicenceClass):
        report.add("terms", f"the licence class {licence!r} is not a LicenceClass")
    try:
        f.terms_url(_get(terms, "terms_url"))
    except InputError as error:
        report.add("terms", f"the terms page is not a public https page: {error}")
    checked = _get(terms, "checked")
    if not isinstance(checked, dt.date) or isinstance(checked, dt.datetime):
        report.add("terms", "the date the terms were read must be a date")
    return terms


def _check_terms_fields(terms: Terms, report: _Report) -> None:
    attribution = _get(terms, "attribution")
    if not isinstance(attribution, str) or not _is_text(attribution):
        report.add("attribution", "the attribution is required: whom to credit")
    elif _is_placeholder(attribution):
        report.add(
            "attribution",
            "the attribution travels with the data and must say whom to credit, "
            "not be a placeholder",
        )
    notice = _get(terms, "notice")
    if notice is not None:
        if (
            not isinstance(notice, str)
            or not _is_text(notice)
            or _is_placeholder(notice)
        ):
            report.add("notice", "a required notice must be the source's own text")
        elif notice == attribution:
            report.add(
                "notice",
                "the notice repeats the attribution; leave it out or give the "
                "source's required wording",
            )
    llm_use, licence = _get(terms, "llm_use"), _get(terms, "licence")
    if not isinstance(llm_use, LlmUse):
        report.add("llm-use", f"llm_use {llm_use!r} is not an LlmUse")
    elif licence in _VENDOR_CLASSES and llm_use is LlmUse.ALLOWED:
        report.add(
            "llm-use",
            f"a {licence} source is closed to language models by default: declare "
            "forbidden or unclear, and allowed only after the vendor's written "
            "permission and an ADR",
        )
    cache = _get(terms, "cache")
    if not isinstance(cache, CachePolicy):
        report.add("cache-policy", f"the cache policy {cache!r} is not a CachePolicy")


def _check_hosts(info: ProviderInfo, report: _Report) -> None:
    hosts, access = _get(info, "hosts"), _get(info, "access")
    if not isinstance(hosts, tuple) or not all(isinstance(host, str) for host in hosts):
        report.add("hosts", "hosts must be a tuple of host names")
        return
    if access is Access.SESSION:
        if hosts:
            report.add(
                "hosts",
                "a session provider contacts no host through the transport, so it "
                "declares none",
            )
        return
    if access is not Access.HTTPS:
        report.add("hosts", f"access {access!r} is not https or session")
        return
    if not hosts:
        report.add("hosts", "an HTTPS provider declares the exact hosts it may contact")
    if len(hosts) > _MAX_HOSTS or len(set(hosts)) != len(hosts):
        report.add("hosts", f"declare at most {_MAX_HOSTS} distinct hosts")
    for host in hosts:
        if not HOST_PATTERN.fullmatch(host):
            report.add(
                "hosts",
                f"{host!r} is not an exact lower-case host name (no scheme, port, "
                "path or wildcard; every request is HTTPS)",
            )


def _limit_problem(limit: object) -> str | None:
    if not isinstance(limit, RateLimit):
        return f"{limit!r} is not a RateLimit"
    requests, per = _get(limit, "requests"), _get(limit, "per")
    if not _whole(requests, 1, _MAX_REQUESTS_PER_WINDOW):
        return (
            f"{requests!r} requests is not a whole number from 1 to "
            f"{_MAX_REQUESTS_PER_WINDOW}"
        )
    if per not in _WINDOWS:
        return f"per {per!r} is not second, minute, hour or day"
    if not isinstance(_get(limit, "without_key"), bool):
        return "without_key is true or false"
    return None


def _check_rate_limits(info: ProviderInfo, report: _Report) -> None:
    limits, access = _get(info, "rate_limits"), _get(info, "access")
    if not isinstance(limits, tuple):
        report.add("rate-limit", "rate limits must be a tuple of RateLimit")
        return
    if access is Access.HTTPS and not limits:
        report.add(
            "rate-limit",
            "an HTTPS provider declares the source's published limits, which the "
            "transport holds it to",
        )
    windows: list[object] = []
    for limit in limits:
        problem = _limit_problem(limit)
        if problem is not None:
            report.add("rate-limit", problem)
        else:
            windows.append((_get(limit, "per"), _get(limit, "without_key")))
    if len(limits) > _MAX_LIMITS or len(set(windows)) != len(windows):
        report.add(
            "rate-limit",
            f"at most {_MAX_LIMITS} limits, one per second, minute, hour or day "
            "(and one more of each for requests without a key)",
        )
    if not isinstance(_get(info, "follow_redirects"), bool):
        report.add("hosts", "follow_redirects is true or false")
    auth = _get(info, "auth")
    optional_key = (
        isinstance(auth, Authentication)
        and _get(auth, "kind") is AuthKind.KEY
        and _get(auth, "required") is False
    )
    if not optional_key and any(
        isinstance(limit, RateLimit) and _get(limit, "without_key") is True
        for limit in limits
    ):
        report.add(
            "rate-limit",
            "a limit without a key belongs to a source whose key is optional",
        )


def _hooks_overridden(
    provider: type[DataProvider], hooks: tuple[str, ...]
) -> list[str]:
    return [
        name
        for name in hooks
        if getattr(provider, name) is not getattr(DataProvider, name)
    ]


def _check_capabilities(
    provider: type[DataProvider], info: ProviderInfo, report: _Report
) -> None:
    caps = _get(info, "capabilities")
    if (
        not isinstance(caps, tuple)
        or not caps
        or not all(isinstance(cap, Capability) for cap in caps)
    ):
        report.add("capabilities", "declare at least one Capability")
        return
    if len(set(caps)) != len(caps):
        report.add("capabilities", "a capability is declared once")
    if Capability.BULK in caps and Capability.FETCH not in caps:
        report.add("capabilities", "bulk is a way of fetching, so it requires fetch")
    if Capability.VINTAGES in caps and Capability.FETCH not in caps:
        report.add("capabilities", "vintages requires fetch")
    _check_vintages_from(info, caps, report)
    for capability, hooks in _HOOKS.items():
        present = _hooks_overridden(provider, hooks)
        if capability in caps and len(present) != len(hooks):
            missing = ", ".join(sorted(set(hooks) - set(present)))
            report.add(
                "capabilities",
                f"declares {capability.value} but does not override {missing}",
            )
        elif capability not in caps and present:
            report.add(
                "capabilities",
                f"overrides {', '.join(present)} but does not declare "
                f"{capability.value}",
            )


def _check_vintages_from(
    info: ProviderInfo, caps: tuple[Capability, ...], report: _Report
) -> None:
    """Check where a provider says its vintages begin (issue #195)."""
    since = _get(info, "vintages_from")
    if since is None:
        return
    if not isinstance(since, dt.date) or isinstance(since, dt.datetime):
        report.add("capabilities", "vintages_from must be a date")
    elif not DATA_DATE_BOUNDS.contains(since):
        report.add("capabilities", f"vintages_from {since} is out of bounds")
    if Capability.VINTAGES not in caps:
        report.add(
            "capabilities",
            "vintages_from says where vintages begin, so it requires vintages",
        )


def _check_aliases(aliases: object, report: _Report) -> list[str]:
    """Check a vendor's own variable names, and return the good ones."""
    if not isinstance(aliases, tuple) or len(aliases) > _MAX_ALIASES:
        report.add("auth", f"aliases must be a tuple of at most {_MAX_ALIASES} names")
        return []
    good = [
        alias
        for alias in aliases
        if isinstance(alias, str)
        and _ALIAS.fullmatch(alias)
        and not alias.startswith(ENV_PREFIX)
    ]
    if len(good) != len(aliases):
        report.add(
            "auth",
            "an alias is the vendor's own environment variable, in capitals and "
            f"outside {ENV_PREFIX}*, which holds the settings",
        )
    return good


def _check_part(part: KeyPart, report: _Report) -> tuple[object, object]:
    """Check one part of a credential; return its name and its slot's place."""
    name, slot = _get(part, "name"), _get(part, "slot")
    if not isinstance(name, str) or not _ID.fullmatch(name):
        report.add("auth", f"a part's name, {name!r}, is not snake_case")
    if not isinstance(_get(part, "required"), bool):
        report.add("auth", f"part {name!r}: required is true or false")
    if not isinstance(slot, KeySlot):
        report.add("auth", f"part {name!r} declares the KeySlot it goes in")
        return name, None
    _check_slot(slot.placement, slot.name, slot.scheme, report)
    slot_name = _get(slot, "name")
    named = slot_name.casefold() if isinstance(slot_name, str) else None
    return name, (slot.placement, named)


def _check_parts(auth: Authentication, parts: object, report: _Report) -> None:
    """Check a credential in parts (ADR-0014 decision 3)."""
    if (
        any(_get(auth, field) is not None for field in ("placement", "name", "scheme"))
        or _get(auth, "alternates") != ()
        or _get(auth, "aliases") != ()
    ):
        report.add(
            "auth",
            "a credential in parts gives each part its slot and aliases, and "
            "declares none of its own",
        )
    if (
        not isinstance(parts, tuple)
        or not _MIN_PARTS <= len(parts) <= _MAX_PARTS
        or not all(isinstance(part, KeyPart) for part in parts)
    ):
        report.add(
            "auth",
            f"parts must be a tuple of {_MIN_PARTS} to {_MAX_PARTS} KeyPart; one "
            "key is Authentication.key",
        )
        return
    places = [_check_part(part, report) for part in parts]
    names = [str(name) for name, _ in places]
    slots = [repr(slot) for _, slot in places if slot is not None]
    aliases = [
        alias for part in parts for alias in _check_aliases(part.aliases, report)
    ]
    if (
        len(set(names)) != len(names)
        or len(set(slots)) != len(slots)
        or len(set(aliases)) != len(aliases)
    ):
        report.add("auth", "each part has its own name, slot and aliases")
    needed = any(_get(part, "required") is True for part in parts)
    if _get(auth, "required") is not needed:
        report.add("auth", "a credential in parts is required when a part is")


def _check_key_auth(auth: Authentication, report: _Report) -> None:
    parts = _get(auth, "parts")
    if parts != ():
        _check_parts(auth, parts, report)
        return
    _check_aliases(_get(auth, "aliases"), report)
    _check_slot(
        _get(auth, "placement"), _get(auth, "name"), _get(auth, "scheme"), report
    )
    alternates = _get(auth, "alternates")
    if not isinstance(alternates, tuple) or not all(
        isinstance(slot, KeySlot) for slot in alternates
    ):
        report.add("auth", "alternates must be a tuple of KeySlot")
        return
    placements = [_get(auth, "placement"), *(slot.placement for slot in alternates)]
    if len(set(placements)) != len(placements):
        report.add("auth", "each key placement is declared once")
    for slot in alternates:
        _check_slot(slot.placement, slot.name, slot.scheme, report)


def _check_slot(
    placement: object, name: object, scheme: object, report: _Report
) -> None:
    if not isinstance(placement, KeyPlacement) or not isinstance(name, str):
        report.add(
            "auth", "a key declares where it goes (query, body or header) and its name"
        )
        return
    if not _TOKEN.fullmatch(name):
        report.add("auth", f"{name!r} is not a plain parameter or header name")
        return
    scrubbable = (
        is_credential_header(name)
        if placement is KeyPlacement.HEADER
        else is_credential_parameter(name)
    )
    if not scrubbable:
        report.add(
            "auth",
            f"{name!r} is not a name the redaction layer recognises as a "
            "credential, so a URL or a cassette could keep the key; add it to "
            "pyeconomics.data.redaction first",
        )
    if scheme is not None and (
        placement is not KeyPlacement.HEADER
        or not isinstance(scheme, str)
        or not _SCHEME.fullmatch(scheme)
    ):
        report.add("auth", "a scheme such as Bearer belongs to a header only")


def _check_auth(info: ProviderInfo, report: _Report) -> None:
    auth = _get(info, "auth")
    kind = _get(auth, "kind")
    if not isinstance(auth, Authentication) or not isinstance(kind, AuthKind):
        report.add("auth", "authentication must be an Authentication of a known kind")
        return
    required = _get(auth, "required")
    if not isinstance(required, bool):
        report.add("auth", "required is true or false")
    if kind is AuthKind.KEY:
        _check_key_auth(auth, report)
    elif (
        any(_get(auth, field) is not None for field in ("placement", "name", "scheme"))
        or required is False
        or any(_get(auth, field) != () for field in ("alternates", "parts", "aliases"))
    ):
        report.add(
            "auth",
            f"a {kind.value} source declares no key placement, name, scheme, part "
            "or alias",
        )
    terms = _get(info, "terms")
    if (
        isinstance(terms, Terms)
        and _get(terms, "licence") is LicenceClass.BYOK
        and not (kind is AuthKind.KEY and required is True)
        # A session's own client holds the user's credential (OpenBB's): the
        # provider declares none, because pyeconomics never reads it.
        and not (_get(info, "access") is Access.SESSION and kind is AuthKind.NONE)
    ):
        report.add("auth", "a byok source is on the user's own key: it requires one")


def _check_plan(plan: Plan, report: _Report) -> str | None:
    """Check one plan's name, limits and terms; return its name when good."""
    name = _get(plan, "name")
    good = name if isinstance(name, str) and _ID.fullmatch(name) else None
    if good is None:
        report.add("plans", f"a plan's name, {name!r}, is not snake_case")
    for field, most in _PLAN_LIMITS.items():
        value = _get(plan, field)
        if value is not None and not _whole(value, 1, most):
            report.add(
                "plans",
                f"plan {name!r}: {field} is a whole number from 1 to {most}, or None "
                "where the plan sets no such limit",
            )
    for field in _PLAN_TERMS:
        if not isinstance(_get(plan, field), bool):
            report.add("plans", f"plan {name!r}: {field} is true or false")
    if _get(plan, "models") is True and _get(plan, "processing") is not True:
        report.add(
            "plans",
            f"plan {name!r}: feeding a model is processing, so a plan that allows "
            "models allows processing",
        )
    return good


def _check_plans(info: ProviderInfo, report: _Report) -> None:
    """Check a paid source's plans (ADR-0014 decision 6)."""
    plans, opt_in, terms = (
        _get(info, "plans"),
        _get(info, "usage_opt_in"),
        _get(info, "terms"),
    )
    if not isinstance(opt_in, bool):
        report.add("plans", "usage_opt_in is true or false")
    if (
        not isinstance(plans, tuple)
        or len(plans) > _MAX_PLANS
        or not all(isinstance(plan, Plan) for plan in plans)
    ):
        report.add("plans", f"plans must be a tuple of at most {_MAX_PLANS} Plan")
        return
    vendor = isinstance(terms, Terms) and _get(terms, "licence") in _VENDOR_CLASSES
    if vendor and not plans:
        report.add(
            "plans",
            "a byok or premium-local source lists its plans, the free tier first",
        )
    elif plans and not vendor:
        report.add("plans", "only a byok or premium-local source has plans")
    if opt_in is True and not plans:
        report.add("plans", "usage_opt_in belongs to a source with plans")
    names = [_check_plan(plan, report) for plan in plans]
    good = [name for name in names if name is not None]
    if len(set(good)) != len(good):
        report.add("plans", "each plan has its own name")


def _check_extra(info: ProviderInfo, distribution: Provider, report: _Report) -> None:
    extra = _get(info, "extra")
    if extra is None:
        return
    if not isinstance(extra, str) or not _is_text(extra):
        report.add("extra", "extra must be the name of an extra, a string literal")
    elif not distribution.declares(extra):
        report.add(
            "extra",
            f"extra {extra!r} is not declared by {distribution.name!r} "
            "(Provides-Extra)",
        )


def _check_platforms_and_size(info: ProviderInfo, report: _Report) -> None:
    platforms = _get(info, "platforms")
    if (
        not isinstance(platforms, tuple)
        or not platforms
        or not all(isinstance(item, Platform) for item in platforms)
        or len(set(platforms)) != len(platforms)
    ):
        report.add("platforms", "declare the distinct Platform values it runs on")
    if not isinstance(_get(info, "automated_collection"), bool):
        report.add("platforms", "automated_collection is true or false")
    if not _whole(_get(info, "ttl_seconds"), 0, MAX_TTL_SECONDS):
        report.add(
            "cache-policy",
            f"ttl_seconds must be between 0 and {MAX_TTL_SECONDS} seconds",
        )
    if not _whole(_get(info, "max_response_bytes"), _MIN_SIZE_CAP, _MAX_SIZE_CAP):
        report.add(
            "size-cap",
            f"max_response_bytes must be between {_MIN_SIZE_CAP} and {_MAX_SIZE_CAP}",
        )


def check_provider(
    provider: type[DataProvider], distribution: Provider
) -> list[Problem]:
    """Check one provider class against every rule except the ledger's.

    Parameters
    ----------
    provider
        A :class:`~pyeconomics.data.providers.base.DataProvider` subclass.
    distribution
        The distribution that registered it, which must declare its extra.
    """
    info = getattr(provider, "info", None)
    if not isinstance(info, ProviderInfo):
        report = _Report(provider.__name__)
        report.add(
            "spec", "a provider sets `info` to a ProviderInfo as a class attribute"
        )
        return report.problems
    provider_id = _get(info, "id")
    report = _Report(provider_id if isinstance(provider_id, str) else provider.__name__)
    _check_id(info, report)
    terms = _check_terms(info, report)
    if terms is not None:
        _check_terms_fields(terms, report)
    _check_hosts(info, report)
    _check_rate_limits(info, report)
    _check_capabilities(provider, info, report)
    _check_auth(info, report)
    _check_plans(info, report)
    _check_extra(info, distribution, report)
    _check_platforms_and_size(info, report)
    return report.problems


def check_released(
    released: Mapping[str, Released], provider_ids: set[str]
) -> list[Problem]:
    """Check the released-provider ledger against the registry (ADR-0003).

    A released id never disappears and is never renamed: providers have no
    aliases, so each entry's canonical id is the id itself.
    """
    problems: list[Problem] = []
    for released_id in sorted(released):
        entry = released[released_id]
        detail: str | None = None
        if (
            not _ID.fullmatch(entry.canonical_id)
            or not _VERSION.fullmatch(entry.first_version)
            or entry.canonical_id != released_id
        ):
            detail = "the ledger entry is malformed: a provider id names itself"
        elif released_id not in provider_ids:
            detail = (
                "no longer registered; a released provider id is never deleted or "
                "renamed (ADR-0003)"
            )
        if detail is not None:
            problems.append(Problem(released_id, "released", detail))
    return problems


def check_released_concepts(
    released: Mapping[str, Released], concept_ids: set[str]
) -> list[Problem]:
    """Check the released-concept ledger against the catalog (ADR-0011 decision 15).

    A released concept id never disappears and is never renamed: a concept has
    no aliases, so each entry's canonical id is the id itself. The problem names
    the concept id and the rule ``released-concept``.
    """
    problems: list[Problem] = []
    for released_id in sorted(released):
        entry = released[released_id]
        detail: str | None = None
        if (
            not CONCEPT_ID_PATTERN.fullmatch(released_id)
            or not _VERSION.fullmatch(entry.first_version)
            or entry.canonical_id != released_id
        ):
            detail = "the ledger entry is malformed: a concept id names itself"
        elif released_id not in concept_ids:
            detail = (
                "no longer in the catalog; a released concept id is never "
                "deleted or renamed (ADR-0011 decision 15)"
            )
        if detail is not None:
            problems.append(Problem(released_id, "released-concept", detail))
    return problems
