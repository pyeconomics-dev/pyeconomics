# src/pyeconomics/server/settings.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""How a server runs: its mode, workers, queue, budgets, limits and cache.

A server runs in one of two modes (ADR-0012 decision 11):

- ``local`` (``pyeconomics serve``): every source the user can access, the data
  layer in library mode, no run budget unless one is configured, and answers
  only for loopback host names unless ``allow_remote`` is set;
- ``hosted`` (the container, Step 12): the data layer in hosted mode, so only
  hosted-safe and user-supplied data, every run held to its cost class's budget
  (:data:`~pyeconomics.surfaces.budgets.HOSTED_BUDGETS`), every client to its
  rate limits (:data:`~pyeconomics.server.limits.HOSTED_LIMITS`), and, when
  ``PYECONOMICS_EDGE_CREDENTIAL`` is set, only requests from its edge
  (:mod:`~pyeconomics.server.edge`).

:class:`ServerSettings` holds the rest. Two values come from the environment
when the settings leave them unset: ``PYECONOMICS_WORKERS``, the number of
worker processes (default: the CPU count; ``0`` runs every task inline, in the
app's own process, for tests), and ``PYECONOMICS_GIT_SHA``, the commit the
container was built from, which ``/version`` reports.

A hosted process starts its errors and telemetry
(:mod:`~pyeconomics.server.observability`) when :func:`telemetry_wanted` says
so: in hosted mode, with ``PYECONOMICS_SENTRY_DSN`` or
``PYECONOMICS_OTLP_ENDPOINT`` set. The answer comes without importing that
module, so a local server never loads it.

Examples
--------
>>> settings = ServerSettings(workers=0)
>>> worker_count(settings), budgets_for("local", settings) is None
(0, True)
>>> budgets_for("hosted", settings)[CostClass.HEAVY]
30.0
>>> limits_for("local", settings).enabled, limits_for("hosted", settings).runs
(False, '60/minute')
"""

from __future__ import annotations

import math
import os
import re
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Final, Literal

from pyeconomics.core.errors import InputError
from pyeconomics.core.spec import CostClass
from pyeconomics.surfaces.budgets import HOSTED_BUDGETS

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from pyeconomics.server.limits import RateLimits

__all__ = [
    "DEFAULT_CACHE_BYTES",
    "DEFAULT_CACHE_ENTRIES",
    "DEFAULT_QUEUE_LIMIT",
    "DEPLOYMENT_VARIABLE",
    "GIT_SHA_VARIABLE",
    "MODES",
    "OTLP_ENDPOINT_VARIABLE",
    "OTLP_HEADERS_VARIABLE",
    "SENTRY_DSN_VARIABLE",
    "WORKERS_VARIABLE",
    "ServerMode",
    "ServerSettings",
    "budgets_for",
    "data_mode",
    "git_sha",
    "limits_for",
    "telemetry_wanted",
    "worker_count",
]

#: A server's mode.
ServerMode = Literal["local", "hosted"]
#: Every mode, in the order the documentation lists them.
MODES: Final[tuple[ServerMode, ...]] = ("local", "hosted")

#: The environment variable that sets the number of worker processes.
WORKERS_VARIABLE: Final = "PYECONOMICS_WORKERS"
#: The environment variable that names the commit ``/version`` reports.
GIT_SHA_VARIABLE: Final = "PYECONOMICS_GIT_SHA"
#: Sentry's DSN: a hosted process sends errors only when it is set (Step 14).
SENTRY_DSN_VARIABLE: Final = "PYECONOMICS_SENTRY_DSN"
#: Grafana Cloud's OTLP endpoint: metrics and traces only when it is set.
OTLP_ENDPOINT_VARIABLE: Final = "PYECONOMICS_OTLP_ENDPOINT"
#: The OTLP headers, as OpenTelemetry writes them: ``Authorization=Basic%20<token>``.
OTLP_HEADERS_VARIABLE: Final = "PYECONOMICS_OTLP_HEADERS"
#: The deployment errors and metrics name: ``production`` or ``staging``.
DEPLOYMENT_VARIABLE: Final = "PYECONOMICS_DEPLOYMENT"
#: How many tasks may wait for a worker before the server answers 503.
DEFAULT_QUEUE_LIMIT: Final = 32
#: How many GET runs the run cache keeps by default.
DEFAULT_CACHE_ENTRIES: Final = 1_024
#: How many bytes of bodies the run cache keeps by default: 64 MiB.
DEFAULT_CACHE_BYTES: Final = 64 * 1024 * 1024

_GIT_SHA: Final = re.compile(r"[0-9a-f]{7,40}")
_UNKNOWN: Final = "unknown"


@dataclass(frozen=True, slots=True, kw_only=True)
class ServerSettings:
    """What a server needs besides its mode.

    Parameters
    ----------
    workers
        Worker processes; ``None`` reads ``PYECONOMICS_WORKERS``, else uses the
        CPU count. ``0`` runs every task inline, in the app's process, with no
        budget and no queue: for tests.
    queue_limit
        How many tasks may wait for a free worker; one more is answered with the
        ``server-busy`` problem (503).
    budgets
        Wall-clock seconds by cost class. ``None`` means the mode's default: the
        hosted budgets in hosted mode, none in local mode.
    offline
        Serve only cached data; ``None`` keeps the configured setting.
    allow_remote
        In local mode, answer requests addressed to any host name, not only to
        a loopback one (``pyeconomics serve --allow-remote``).
    git_sha
        The commit ``/version`` reports; ``None`` reads ``PYECONOMICS_GIT_SHA``.
        Anything but 7 to 40 lowercase hexadecimal digits reads as ``unknown``.
    worker_setup
        A function each worker process calls once, before its first task. The
        workers are spawned, so it must be importable by its module and name;
        the tests install toy models with it.
    rate_limits
        Each client's limits (:class:`~pyeconomics.server.limits.RateLimits`).
        ``None`` means the mode's default: the hosted limits in hosted mode,
        none in local mode; ``RateLimits.off()`` turns them off.
    cache_entries, cache_bytes
        The GET run cache's bounds (:mod:`~pyeconomics.server.run_cache`): how
        many runs and how many bytes of bodies it keeps. ``0`` keeps none.
    mcp_result_limit
        The largest canonical result, in bytes, a hosted MCP run returns whole
        (larger ones answer a notice with the REST download); ``None`` keeps
        the MCP server's default.
    mcp_series_limit
        The most observations the MCP ``get_series`` tool returns per fetch;
        ``None`` keeps the MCP server's default.
    site
        In local mode, a built web app's directory to serve at ``/`` behind
        every API route (:mod:`~pyeconomics.server.site`; ``pyeconomics serve``
        passes the installed ``pyeconomics-app``'s). Hosted mode refuses one:
        Cloudflare serves the site there (ADR-0013 decision 3).
    local_keys
        Whether to mount the loopback-only ``/local/keys`` routes
        (:mod:`~pyeconomics.server.local_keys`; ADR-0014 decision 17).
        ``None`` (the default) mounts them in local mode only; ``True`` is
        refused in hosted mode.

    Raises
    ------
    InputError
        For a negative worker count, a queue limit below 1, a budget that is
        not a positive finite number of seconds, a cache bound that is not a
        whole number from 0, an MCP limit that is not a whole number from 1,
        limits that are not ``RateLimits``, a site that is not a ``Path``, or
        a ``local_keys`` value that is not a boolean or ``None``.
    """

    workers: int | None = None
    queue_limit: int = DEFAULT_QUEUE_LIMIT
    budgets: Mapping[CostClass, float] | None = None
    offline: bool | None = None
    allow_remote: bool = False
    git_sha: str | None = None
    worker_setup: Callable[[], object] | None = None
    rate_limits: RateLimits | None = None
    cache_entries: int = DEFAULT_CACHE_ENTRIES
    cache_bytes: int = DEFAULT_CACHE_BYTES
    mcp_result_limit: int | None = None
    mcp_series_limit: int | None = None
    site: Path | None = None
    local_keys: bool | None = None

    def __post_init__(self) -> None:
        """Check the counts, bounds, limits and budgets; hold the budgets read-only."""
        for name, floor, optional in (
            ("workers", 0, True),
            ("queue_limit", 1, False),
            ("cache_entries", 0, False),
            ("cache_bytes", 0, False),
            ("mcp_result_limit", 1, True),
            ("mcp_series_limit", 1, True),
        ):
            count = getattr(self, name)
            if not (optional and count is None) and not _whole(count, floor):
                msg = f"{name} is a whole number from {floor}, not {count!r}"
                raise InputError(msg)
        if self.rate_limits is not None:
            from pyeconomics.server.limits import RateLimits  # noqa: PLC0415

            limits: object = self.rate_limits
            if not isinstance(limits, RateLimits):
                msg = f"rate_limits is a RateLimits, not {limits!r}"
                raise InputError(msg)
        site: object = self.site
        if site is not None and not isinstance(site, Path):
            msg = f"site is a Path, not {site!r}"
            raise InputError(msg)
        local_keys: object = self.local_keys
        if local_keys is not None and not isinstance(local_keys, bool):
            msg = f"local_keys is a bool or None, not {local_keys!r}"
            raise InputError(msg)
        if self.budgets is not None:
            checked = {}
            for cost, seconds in self.budgets.items():
                value: object = seconds
                if (
                    isinstance(value, bool)
                    or not isinstance(value, int | float)
                    or not math.isfinite(value)
                    or value <= 0
                ):
                    msg = f"a budget is a positive number of seconds, not {value!r}"
                    raise InputError(msg)
                checked[CostClass(cost)] = float(value)
            object.__setattr__(self, "budgets", MappingProxyType(checked))


def _whole(value: object, floor: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= floor


def worker_count(settings: ServerSettings) -> int:
    """Return how many worker processes to start.

    Raises
    ------
    ConfigError
        If ``PYECONOMICS_WORKERS`` is set to anything but a whole number from 0.
    """
    if settings.workers is not None:
        return settings.workers
    text = os.environ.get(WORKERS_VARIABLE)
    if text is None or not text.strip():
        # process_cpu_count (3.13) honours the CPU affinity; 3.12 has cpu_count.
        count = getattr(os, "process_cpu_count", os.cpu_count)()
        return int(count or 1)
    stripped = text.strip()
    if not stripped.isdigit():
        from pyeconomics.data.errors import ConfigError  # noqa: PLC0415

        msg = f"{WORKERS_VARIABLE} is a whole number from 0"
        raise ConfigError(msg)
    return int(stripped)


def git_sha(settings: ServerSettings) -> str:
    """Return the commit ``/version`` reports, or ``unknown``."""
    text = settings.git_sha
    if text is None:
        text = os.environ.get(GIT_SHA_VARIABLE, "")
    text = text.strip()
    return text if _GIT_SHA.fullmatch(text) else _UNKNOWN


def budgets_for(
    mode: ServerMode, settings: ServerSettings
) -> Mapping[CostClass, float] | None:
    """Return the run budgets: the settings' own, else the mode's default."""
    if settings.budgets is not None:
        return settings.budgets
    return HOSTED_BUDGETS if mode == "hosted" else None


def limits_for(mode: ServerMode, settings: ServerSettings) -> RateLimits:
    """Return the rate limits: the settings' own, else the mode's default."""
    from pyeconomics.server.limits import HOSTED_LIMITS, RateLimits  # noqa: PLC0415

    if settings.rate_limits is not None:
        return settings.rate_limits
    return HOSTED_LIMITS if mode == "hosted" else RateLimits.off()


def telemetry_wanted(
    mode: ServerMode, environ: Mapping[str, str] | None = None
) -> bool:
    """Return whether a process starts its errors and telemetry.

    Only in hosted mode, and only with Sentry's DSN or the OTLP endpoint set.
    Nothing is imported to answer, so a local server never loads the module.

    >>> telemetry_wanted("local", {"PYECONOMICS_SENTRY_DSN": "set"})
    False
    >>> telemetry_wanted("hosted", {})
    False
    >>> telemetry_wanted("hosted", {"PYECONOMICS_OTLP_ENDPOINT": "x"})
    True
    """
    if mode != "hosted":
        return False
    env = os.environ if environ is None else environ
    return any(
        env.get(name, "").strip()
        for name in (SENTRY_DSN_VARIABLE, OTLP_ENDPOINT_VARIABLE)
    )


def data_mode(mode: ServerMode) -> Literal["library", "hosted"]:
    """Return the data layer's mode for a server mode: local serves as the library."""
    return "hosted" if mode == "hosted" else "library"
