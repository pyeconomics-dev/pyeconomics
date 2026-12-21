# src/pyeconomics/data/__init__.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The data layer: licence-aware data for pyeconomics models (ADR-0011).

This package holds the value types every provider returns and every later
layer stores, binds and records: :class:`Series` and :class:`Table` with their
metadata (:mod:`~pyeconomics.data.types`), a source's :class:`Terms` and
:class:`CachePolicy` (:mod:`~pyeconomics.data.terms`), the :class:`Vintage`
selector (:mod:`~pyeconomics.data.vintage`) and the error taxonomy
(:mod:`~pyeconomics.data.errors`). It re-exports the provenance vocabulary that
lives in :mod:`pyeconomics.core.provenance`, because core never imports this
package: :class:`DataSource`, :class:`RealtimePeriod`, :class:`LicenceClass`
and :class:`LlmUse`, with :class:`LlmUsePolicy`.

Keys and settings (Phase 3 Step 3): :func:`resolve_key` reads a provider's
key through the chain of ADR-0011 decision 12 and returns it as a
:class:`Secret`; :func:`has_key` checks for one without reading it; and
:func:`settings` and :func:`configure` read and override the layered
``pyeconomics.toml`` (:mod:`~pyeconomics.data.config`). Every registered key
is scrubbed from log records, URLs, headers and messages
(:mod:`~pyeconomics.data.redaction`).

The cache (Phase 3 Step 5): :mod:`pyeconomics.data.cache` keeps what a source's
terms allow in one SQLite file and serves it within its time-to-live; a source or
series whose terms forbid storage has no cache path at all. Offline mode
(``configure(offline=True)``) serves the cache only and raises
:class:`OfflineError` on a miss. :meth:`DataProvider.fetch_with_origin` returns a
:class:`Fetched`, the frame with an :class:`Origin` and a ``DataSource`` record.

Snapshots (Phase 5 Step 8): the hosted service reads every series from the
snapshot a daily job writes (:mod:`pyeconomics.data.snapshots`) when
``PYECONOMICS_SNAPSHOT_DIR`` names it, and refuses one outside the snapshot
set with :class:`SnapshotMissingError`, pointing to local mode.

Paid sources (Phase 6 Step 8, ADR-0014): a ``byok`` or ``premium-local``
provider runs on the user's own key, which may come in parts (:class:`KeyPart`)
and may be held for a block of code only (:func:`session_key`). It lists its
plans (:class:`Plan`); :mod:`pyeconomics.data.quota` holds each call to the
chosen plan's terms and limits, counted in the usage ledger
(:mod:`pyeconomics.data.usage`), and refuses a ``premium-local`` call past them
with :class:`QuotaExceededError`. Its data is cached only under the
``cache_licensed`` setting, and its terms are shown once, on first use.

Bindings (Phase 3 Step 12): :func:`bind` resolves a model's data bindings
(:class:`Binding`, declared in :mod:`pyeconomics.core.binding`) through the
catalog as of a date, on real-time vintages by default, and returns a
:class:`Bound` of the values and one ``DataSource`` record per bound field, which
``pyeconomics.run`` puts in the result's manifest. :func:`validate_bindings`
checks every model's bindings against the installed catalog.

Providers (Phase 3 Step 4): a source is a :class:`DataProvider` subclass with a
:class:`ProviderInfo`, registered through the ``pyeconomics.providers``
entry-point group and found with :mod:`pyeconomics.data.registry`. Its
:class:`Request` values go through a :class:`Transport`
(:mod:`~pyeconomics.data.transport`): the one code that opens a socket, reveals
a key and builds a URL. :class:`Mode` selects library or hosted mode, and
hosted mode refuses every source not classed hosted-safe or user-supplied.
Only the configuration, credential and transport modules read files, the
environment, the network or the clock (ADR-0011 decision 1). Importing this
package imports neither urllib3 nor truststore.

Examples
--------
>>> import pyeconomics.data as data
>>> data.LicenceClass("hosted-safe").hosted_allowed
True
>>> data.ObservationFrequency.QUARTERLY.pandas_alias()
'QE-DEC'

"""

from pyeconomics.core.binding import AsOf, Binding, Bound, VintagePolicy
from pyeconomics.core.provenance import (
    DATA_DATE_BOUNDS,
    DataSource,
    LicenceClass,
    LlmUse,
    LlmUsePolicy,
    RealtimePeriod,
)
from pyeconomics.data import cache, catalog, quota, registry, usage
from pyeconomics.data.api import (
    CandidateInfo,
    ConceptInfo,
    Hit,
    SearchResult,
    SourceInfo,
    candidates_by_mode,
    describe,
    get,
    search,
    sources,
    vintages,
)
from pyeconomics.data.bindings import (
    bind,
    bind_model,
    candidate_notes,
    validate_bindings,
)
from pyeconomics.data.cache.policy import Fetched, Origin
from pyeconomics.data.config import Settings, configure, settings
from pyeconomics.data.credentials import (
    KeySource,
    Secret,
    has_key,
    key_variable,
    resolve_key,
    session_key,
)
from pyeconomics.data.errors import (
    BrowserFetchError,
    ConceptNotFoundError,
    ConfigError,
    CredentialError,
    DataError,
    DataWarning,
    LicenceError,
    LlmUseError,
    OfflineError,
    ProviderNotFoundError,
    QuotaExceededError,
    RateLimitError,
    ResponseError,
    SeriesNotFoundError,
    SnapshotMissingError,
    SourceDisabledError,
    TransportError,
)
from pyeconomics.data.modes import Mode, current_mode, require_allowed
from pyeconomics.data.providers import (
    Access,
    Authentication,
    AuthKind,
    Capability,
    Case,
    DataProvider,
    KeyPart,
    KeyPlacement,
    KeySlot,
    Plan,
    Platform,
    ProviderInfo,
    Query,
    RateLimit,
    SearchHit,
)
from pyeconomics.data.records import FigiMapping, Filing, Records
from pyeconomics.data.resolver import Resolved, Skip, resolve
from pyeconomics.data.terms import TERMS_MAX_AGE_MONTHS, CachePolicy, Terms
from pyeconomics.data.transport.base import Request, Response, Transport
from pyeconomics.data.types import (
    MAX_COLUMNS,
    MAX_OBSERVATIONS,
    ColumnMeta,
    DateConvention,
    ObservationFrequency,
    SeasonalAdjustment,
    Series,
    SeriesMeta,
    Table,
    TableMeta,
    UnitRecord,
    Weekday,
)
from pyeconomics.data.vintage import Vintage, VintageKind

__all__ = [
    "DATA_DATE_BOUNDS",
    "MAX_COLUMNS",
    "MAX_OBSERVATIONS",
    "TERMS_MAX_AGE_MONTHS",
    "Access",
    "AsOf",
    "AuthKind",
    "Authentication",
    "Binding",
    "Bound",
    "BrowserFetchError",
    "CachePolicy",
    "CandidateInfo",
    "Capability",
    "Case",
    "ColumnMeta",
    "ConceptInfo",
    "ConceptNotFoundError",
    "ConfigError",
    "CredentialError",
    "DataError",
    "DataProvider",
    "DataSource",
    "DataWarning",
    "DateConvention",
    "Fetched",
    "FigiMapping",
    "Filing",
    "Hit",
    "KeyPart",
    "KeyPlacement",
    "KeySlot",
    "KeySource",
    "LicenceClass",
    "LicenceError",
    "LlmUse",
    "LlmUseError",
    "LlmUsePolicy",
    "Mode",
    "ObservationFrequency",
    "OfflineError",
    "Origin",
    "Plan",
    "Platform",
    "ProviderInfo",
    "ProviderNotFoundError",
    "Query",
    "QuotaExceededError",
    "RateLimit",
    "RateLimitError",
    "RealtimePeriod",
    "Records",
    "Request",
    "Resolved",
    "Response",
    "ResponseError",
    "SearchHit",
    "SearchResult",
    "SeasonalAdjustment",
    "Secret",
    "Series",
    "SeriesMeta",
    "SeriesNotFoundError",
    "Settings",
    "Skip",
    "SnapshotMissingError",
    "SourceDisabledError",
    "SourceInfo",
    "Table",
    "TableMeta",
    "Terms",
    "Transport",
    "TransportError",
    "UnitRecord",
    "Vintage",
    "VintageKind",
    "VintagePolicy",
    "Weekday",
    "bind",
    "bind_model",
    "cache",
    "candidate_notes",
    "candidates_by_mode",
    "catalog",
    "configure",
    "current_mode",
    "describe",
    "get",
    "has_key",
    "key_variable",
    "quota",
    "registry",
    "require_allowed",
    "resolve",
    "resolve_key",
    "search",
    "session_key",
    "settings",
    "sources",
    "usage",
    "validate_bindings",
    "vintages",
]
