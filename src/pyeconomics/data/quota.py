# src/pyeconomics/data/quota.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Plans and quotas: what a vendor's plan lets the user do (ADR-0014 decision 6).

A ``byok`` or ``premium-local`` provider lists its plans
(:attr:`~pyeconomics.data.providers.base.ProviderInfo.plans`), the free tier
first. The user names theirs in the ``plans`` setting
(``[plans] <provider> = "<plan>"`` in ``pyeconomics.toml``, or
``PYECONOMICS_PLAN_<PROVIDER>``); until they do, the provider is held to the
free tier. :func:`chosen` reads the choice and refuses a provider or a plan
that does not exist.

The plan decides four things before any request:

- whether its terms allow programmatic processing at all, and, for a binding
  (inside :func:`for_model`), feeding a model: :func:`check_use` refuses with
  a :class:`~pyeconomics.data.errors.LicenceError` naming the plan;
- the per-minute and per-hour limits the transport holds requests to
  (:func:`rate_limits`);
- the day's and the month's calls, and the month's unique symbols, which the
  usage ledger (:mod:`pyeconomics.data.usage`) counts: :func:`reserve` warns
  ``quota_near`` at 80% and ``quota_exceeded`` past the limit for a ``byok``
  source, and raises :class:`~pyeconomics.data.errors.QuotaExceededError` for a
  ``premium-local`` one unless the caller is inside :func:`override`.

A vendor whose terms forbid logging usage without the user's opt-in declares
``usage_opt_in``: it is counted only under the ``track_usage`` setting, and
until then its limits are the vendor's to hold.

Examples
--------
>>> with override():
...     overridden()
True
>>> overridden()
False

"""

from __future__ import annotations

import contextlib
import threading
import warnings
from contextvars import ContextVar
from typing import TYPE_CHECKING, Final, Literal

import pyeconomics
from pyeconomics.core.provenance import LicenceClass
from pyeconomics.data import usage
from pyeconomics.data.config import settings
from pyeconomics.data.errors import (
    ConfigError,
    DataWarning,
    LicenceError,
    ProviderNotFoundError,
    QuotaExceededError,
)

if TYPE_CHECKING:
    from collections.abc import Generator, Iterable, Mapping

    from pyeconomics.data.providers.base import Plan, ProviderInfo, RateLimit

__all__ = [
    "NEAR",
    "VENDOR_CLASSES",
    "check_use",
    "chosen",
    "counted",
    "feeding_model",
    "for_model",
    "overridden",
    "override",
    "rate_limits",
    "record_pages",
    "reserve",
    "reset",
]

#: The licence classes whose sources have plans: a vendor's, on the user's terms.
VENDOR_CLASSES: Final = frozenset({LicenceClass.BYOK, LicenceClass.PREMIUM_LOCAL})
#: The share of a limit at which a call warns ``quota_near``.
NEAR: Final = 0.8

# Warnings point at the first frame outside the package: the caller's code.
_PACKAGE_DIR: Final = pyeconomics.__path__[0]
_OVERRIDE: ContextVar[bool] = ContextVar("quota_override", default=False)
_FOR_MODEL: ContextVar[bool] = ContextVar("quota_for_model", default=False)
_LOCK: Final = threading.Lock()
# The plans tables already checked against the registry, so each is checked once.
_CHECKED: set[tuple[tuple[str, str], ...]] = set()


def _warn(code: str, message: str) -> None:
    warnings.warn(
        DataWarning(code, message), stacklevel=2, skip_file_prefixes=(_PACKAGE_DIR,)
    )


@contextlib.contextmanager
def override() -> Generator[None]:
    """Let a ``premium-local`` source pass its plan's quota inside the block.

    The call is still counted, and warns ``quota_exceeded``; outside the block
    the same call raises :class:`~pyeconomics.data.errors.QuotaExceededError`.
    """
    token = _OVERRIDE.set(True)
    try:
        yield
    finally:
        _OVERRIDE.reset(token)


def overridden() -> bool:
    """Return whether the caller is inside :func:`override`."""
    return _OVERRIDE.get()


@contextlib.contextmanager
def for_model() -> Generator[None]:
    """Mark the reads inside the block as feeding a model (a binding's).

    A source whose plan's terms forbid feeding a model then refuses before any
    request (:func:`check_use`).

    Examples
    --------
    >>> with for_model():
    ...     feeding_model()
    True

    """
    token = _FOR_MODEL.set(True)
    try:
        yield
    finally:
        _FOR_MODEL.reset(token)


def feeding_model() -> bool:
    """Return whether the reads now running feed a model."""
    return _FOR_MODEL.get()


def _installed_plans(provider: str) -> tuple[str, ...] | None:
    """Return a registered provider's plan names, or ``None`` if it is unknown."""
    from pyeconomics.data import registry  # noqa: PLC0415 - avoids an import cycle

    try:
        info = registry.get(provider).info
    except ProviderNotFoundError:
        return None
    return tuple(plan.name for plan in info.plans)


def _check_table(table: Mapping[str, str], info: ProviderInfo) -> None:
    """Refuse a ``plans`` entry for an unknown provider or plan, once per table."""
    key = tuple(sorted(table.items()))
    with _LOCK:
        if key in _CHECKED:
            return
    for provider, plan in key:
        names = (
            tuple(p.name for p in info.plans)
            if provider == info.id
            else _installed_plans(provider)
        )
        if names is None:
            msg = f"the plans setting names {provider}, which is no provider"
            raise ConfigError(msg)
        if plan not in names:
            offered = ", ".join(names) if names else "none"
            msg = (
                f"the plans setting names {plan!r} for {provider}, which is not "
                f"one of its plans ({offered})"
            )
            raise ConfigError(msg)
    with _LOCK:
        _CHECKED.add(key)


def chosen(info: ProviderInfo) -> Plan | None:
    """Return the plan a provider is held to, or ``None`` if it declares none.

    The user's named plan from the ``plans`` setting, else the first, the free
    tier.

    Raises
    ------
    ConfigError
        If the ``plans`` setting names a provider or a plan that does not exist.
    """
    plans = tuple(info.plans)
    if not plans:
        return None
    table = settings().plans
    if table:
        _check_table(table, info)
    name = table.get(info.id)
    return next((plan for plan in plans if plan.name == name), plans[0])


def rate_limits(info: ProviderInfo) -> tuple[RateLimit, ...]:
    """Return the per-minute and per-hour limits of the provider's chosen plan."""
    plan = chosen(info)
    if plan is None:
        return ()
    from pyeconomics.data.providers.base import RateLimit  # noqa: PLC0415 - a cycle

    windows: tuple[tuple[int | None, Literal["minute", "hour"]], ...] = (
        (plan.per_minute, "minute"),
        (plan.per_hour, "hour"),
    )
    return tuple(
        RateLimit(requests=limit, per=per)
        for limit, per in windows
        if limit is not None
    )


def _refuse(info: ProviderInfo, plan: Plan, what: str) -> LicenceError:
    return LicenceError(
        f"the {plan.name} plan's terms do not allow {what}; name a plan that does "
        f'in the plans setting ([plans] {info.id} = "<plan>")',
        provider=info.id,
        licence=info.terms.licence,
        terms_url=info.terms.terms_url,
    )


def check_use(info: ProviderInfo) -> None:
    """Refuse what the provider's plan does not allow, before any request.

    Raises
    ------
    LicenceError
        If the plan's terms forbid programmatic processing, or feeding a model
        while the reads feed one (inside :func:`for_model`).
    """
    plan = chosen(info)
    if plan is None:
        return
    if not plan.processing:
        raise _refuse(info, plan, "programmatic processing")
    if feeding_model() and not plan.models:
        raise _refuse(info, plan, "feeding its data to a model")


def counted(info: ProviderInfo) -> bool:
    """Return whether the usage ledger counts a provider's calls.

    A provider with plans is counted; one whose terms forbid logging usage
    without the user's opt-in only under the ``track_usage`` setting.
    """
    if not info.plans:
        return False
    return not info.usage_opt_in or settings().track_usage


def _limits(
    plan: Plan, used: usage.Used, calls: int, new: int
) -> Iterable[tuple[str, int, int]]:
    """Yield each limit's name, what the call would bring it to, and the limit."""
    for name, limit, now in (
        ("day's calls", plan.per_day, used.day + calls),
        ("month's calls", plan.per_month, used.month + calls),
        ("month's unique symbols", plan.symbols_per_month, used.symbols + new),
    ):
        if limit is not None:
            yield name, now, limit


def reserve(info: ProviderInfo, *, calls: int, symbols: Iterable[str] = ()) -> None:
    """Check a call against the plan's quota, then count it in the ledger.

    Before any request. A call that would bring a day's or a month's limit to
    80% or more warns ``quota_near``; one that would pass it warns
    ``quota_exceeded`` for a ``byok`` source and, for a ``premium-local`` one,
    raises unless the caller is inside :func:`override`. A refused call is not
    counted.

    Raises
    ------
    QuotaExceededError
        For a ``premium-local`` source over its plan's quota.
    """
    plan = chosen(info)
    if plan is None or not counted(info) or calls < 1:
        return
    wanted = tuple(dict.fromkeys(symbols))
    used = usage.used(info.id, wanted)
    for name, after, limit in _limits(plan, used, calls, used.new_symbols):
        if after <= limit and after < NEAR * limit:
            continue
        what = f"{info.id}'s {plan.name} plan allows {limit} for the {name}"
        if after <= limit:
            _warn("quota_near", f"{what}; this call brings it to {after}")
            continue
        if info.terms.licence is LicenceClass.PREMIUM_LOCAL and not overridden():
            msg = (
                f"{what}, and this call would bring it to {after}: wait for the "
                "next period, name a larger plan in the plans setting, or run it "
                "inside pyeconomics.data.quota.override()"
            )
            raise QuotaExceededError(msg, provider=info.id, plan=plan.name)
        _warn("quota_exceeded", f"{what}; this call brings it to {after}")
    usage.record(info.id, plan.name, calls=calls, symbols=wanted)


def record_pages(info: ProviderInfo, pages: int) -> None:
    """Count the further pages a source's answers took, after the requests."""
    plan = chosen(info)
    if plan is None or not counted(info) or pages < 1:
        return
    usage.record(info.id, plan.name, calls=pages)


def reset() -> None:
    """Forget which plans tables were checked; the test suite calls this."""
    with _LOCK:
        _CHECKED.clear()
