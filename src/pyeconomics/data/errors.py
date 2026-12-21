# src/pyeconomics/data/errors.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The exceptions the data layer raises (ADR-0011 decision 2).

Every one derives from :class:`DataError`, itself a
:class:`~pyeconomics.core.errors.PyeconomicsError`, and from the built-in
exception a caller would expect:

- :class:`ConceptNotFoundError` (``LookupError``): the catalog has no such concept;
- :class:`ProviderNotFoundError` (``LookupError``): no provider has the id;
- :class:`SeriesNotFoundError` (``LookupError``): the source has no such series;
- :class:`CredentialError` (``PermissionError``): a key is missing or refused;
- :class:`LicenceError` (``PermissionError``): a source's licence class bars
  the use, such as a library-only source in hosted mode;
- :class:`LlmUseError`, a ``LicenceError``: a source's terms do not let its
  data reach a language model (ADR-0012 decision 14);
- :class:`RateLimitError` (``RuntimeError``): the source's limit held after
  retries;
- :class:`QuotaExceededError` (``RuntimeError``): a ``premium-local`` source's
  plan has no calls left this day or month (Phase 6 Step 8);
- :class:`TransportError` (``ConnectionError``): the request failed;
- :class:`BrowserFetchError`, a ``TransportError``: pyeconomics runs in a browser
  (Pyodide), which cannot reach the sources, so no request is sent;
- :class:`OfflineError` (``ConnectionError``): offline mode has no cached
  copy;
- :class:`SourceDisabledError` (``ConnectionError``): the ``disabled_providers``
  setting turns the source off;
- :class:`SnapshotMissingError` (``LookupError``): the hosted snapshot does not
  hold the series, so hosted mode points to local mode (Phase 5 Step 8);
- :class:`ResponseError` (``ValueError``): the source's response is malformed;
- :class:`ConfigError` (``ValueError``): a setting is invalid.

A message never carries a credential, a URL's query or a file path. Callers
pass identifiers, setting names and reasons; as a second line of defence,
every message has the user information, query and fragment of any URL in it
removed, so ``https://api.example.org/v1/x?api_key=...`` reads
``https://api.example.org/v1/x``, and every registered secret replaced
(:mod:`~pyeconomics.data.redaction`).

:class:`DataWarning` is the data layer's warning: a stable ``code`` and a
sentence, scrubbed the same way.

Examples
--------
>>> from pyeconomics.data import SeriesNotFoundError
>>> error = SeriesNotFoundError("fred", "NO_SUCH_SERIES")
>>> print(error)
fred has no series 'NO_SUCH_SERIES'
>>> isinstance(error, LookupError), error.provider
(True, 'fred')

"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Final

from pyeconomics.core.errors import PyeconomicsError
from pyeconomics.core.warnings import PyeconomicsWarning
from pyeconomics.data.redaction import scrub_text, scrub_urls

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pyeconomics.core.provenance import LicenceClass, LlmUse

__all__ = [
    "LOCAL_APP",
    "BrowserFetchError",
    "ConceptNotFoundError",
    "ConfigError",
    "CredentialError",
    "DataError",
    "DataWarning",
    "LicenceError",
    "LlmUseError",
    "OfflineError",
    "ProviderNotFoundError",
    "QuotaExceededError",
    "RateLimitError",
    "ResponseError",
    "SeriesNotFoundError",
    "SnapshotMissingError",
    "SourceDisabledError",
    "TransportError",
    "local_data_command",
    "scrub_urls",
]

_CODE: Final = re.compile(r"[a-z][a-z0-9_]*")


def _clean(message: str) -> str:
    return scrub_text(scrub_urls(message))


class DataError(PyeconomicsError):
    """Base class of every exception the data layer raises on purpose.

    Parameters
    ----------
    message
        What went wrong. Name identifiers and settings, never a value read
        from the environment, a request URL or a path.
    provider
        The provider id the error concerns, if one.

    """

    def __init__(self, message: str, *, provider: str | None = None) -> None:
        super().__init__(_clean(message))
        self.provider = provider


class ProviderNotFoundError(DataError, LookupError):
    """No registered provider has the requested id.

    Examples
    --------
    >>> print(ProviderNotFoundError("fredd", close_matches=("fred",)))
    no data provider is registered with id 'fredd'; did you mean 'fred'?

    """

    def __init__(self, provider_id: str, *, close_matches: Sequence[str] = ()) -> None:
        message = f"no data provider is registered with id {provider_id!r}"
        if close_matches:
            message += "; did you mean " + " or ".join(map(repr, close_matches)) + "?"
        super().__init__(message, provider=provider_id)
        self.close_matches = tuple(close_matches)


class ConceptNotFoundError(DataError, LookupError):
    """The catalog has no concept with the requested id.

    Examples
    --------
    >>> print(ConceptNotFoundError("us.inflation.pce", close_matches=("us.prices.pce",)))
    no catalog concept has id 'us.inflation.pce'; did you mean 'us.prices.pce'?
    """  # noqa: E501 - doctest output lines cannot wrap

    def __init__(self, concept_id: str, *, close_matches: Sequence[str] = ()) -> None:
        message = f"no catalog concept has id {concept_id!r}"
        if close_matches:
            message += "; did you mean " + " or ".join(map(repr, close_matches)) + "?"
        super().__init__(message)
        self.concept_id = concept_id
        self.close_matches = tuple(close_matches)


class SeriesNotFoundError(DataError, LookupError):
    """The source has no series, or table, with the requested id."""

    def __init__(self, provider: str, series_id: str) -> None:
        super().__init__(f"{provider} has no series {series_id!r}", provider=provider)
        self.series_id = series_id


class CredentialError(DataError, PermissionError):
    """A credential a source needs is missing, invalid or refused.

    The message names where a key may be set (an environment variable or a
    setting), never the key.
    """


class LicenceError(DataError, PermissionError):
    """A source's licence class bars the requested use.

    Examples
    --------
    >>> from pyeconomics.core.provenance import LicenceClass
    >>> print(LicenceError(
    ...     "hosted mode serves only hosted-safe and user-supplied data",
    ...     provider="fred",
    ...     licence=LicenceClass.LIBRARY_ONLY,
    ...     terms_url="https://fred.stlouisfed.org/docs/api/terms_of_use.html",
    ... ))
    fred is library-only (terms: https://fred.stlouisfed.org/docs/api/terms_of_use.html): hosted mode serves only hosted-safe and user-supplied data

    """  # noqa: E501 - doctest output lines cannot wrap

    def __init__(
        self,
        reason: str,
        *,
        provider: str,
        licence: LicenceClass,
        terms_url: str | None = None,
    ) -> None:
        terms = f" (terms: {terms_url})" if terms_url else ""
        super().__init__(
            f"{provider} is {licence.value}{terms}: {reason}", provider=provider
        )
        self.licence = licence
        self.terms_url = terms_url


class LlmUseError(LicenceError):
    """A source's terms do not let its data reach a language model.

    The MCP server and the AI narrative resolve data under an
    :class:`~pyeconomics.core.provenance.LlmUsePolicy`: the resolver passes over
    each source the policy does not permit, and this is raised when none is left,
    or when a result about to reach the model still carries such a source's
    record. It carries the first refused source's licence class and terms page,
    as any licence refusal does, and its ``llm_use`` class.

    Parameters
    ----------
    message
        What was refused, naming the concept or the series.
    provider
        The first refused source's provider id.
    licence, terms_url
        That source's licence class and terms page.
    llm_use
        That source's ``llm_use`` class: ``forbidden``, or ``unclear`` without
        the opt-in.
    concept
        The concept that could not be resolved, if one.

    Examples
    --------
    >>> from pyeconomics.core.provenance import LicenceClass, LlmUse
    >>> print(LlmUseError(
    ...     "us.unemployment.rate has no source whose terms let its data reach a "
    ...     "language model",
    ...     provider="fred",
    ...     licence=LicenceClass.LIBRARY_ONLY,
    ...     llm_use=LlmUse.FORBIDDEN,
    ...     concept="us.unemployment.rate",
    ... ))
    us.unemployment.rate has no source whose terms let its data reach a language model

    """

    def __init__(  # noqa: PLR0913 - a licence refusal's facts and its concept
        self,
        message: str,
        *,
        provider: str,
        licence: LicenceClass,
        llm_use: LlmUse,
        terms_url: str | None = None,
        concept: str | None = None,
    ) -> None:
        DataError.__init__(self, message, provider=provider)
        self.licence = licence
        self.terms_url = terms_url
        self.llm_use = llm_use
        self.concept = concept


class RateLimitError(DataError, RuntimeError):
    """The source's rate limit still held after the permitted retries.

    Parameters
    ----------
    message
        What was limited.
    provider
        The provider id.
    retry_after
        Seconds the source asked the caller to wait, when it said.

    """

    def __init__(
        self, message: str, *, provider: str, retry_after: float | None = None
    ) -> None:
        super().__init__(message, provider=provider)
        self.retry_after = retry_after


class QuotaExceededError(DataError, RuntimeError):
    """A paid source's plan has no calls left in its day or month.

    Raised before any request, for a ``premium-local`` source whose plan's limit
    the call would pass (ADR-0014 decision 6), unless the caller is inside
    :func:`pyeconomics.data.quota.override`. A ``byok`` source warns instead.

    Parameters
    ----------
    message
        Which limit, of which plan.
    provider
        The provider id.
    plan
        The plan's name.

    Examples
    --------
    >>> error = QuotaExceededError("its day's 500 calls are used", provider="demo",
    ...     plan="starter")
    >>> isinstance(error, RuntimeError), error.plan
    (True, 'starter')

    """

    def __init__(self, message: str, *, provider: str, plan: str) -> None:
        super().__init__(message, provider=provider)
        self.plan = plan


class TransportError(DataError, ConnectionError):
    """A request to a source failed: a timeout, a refused connection or a 5xx."""


#: The command that installs and starts the local app, as the site's data explorer
#: gives it (``web/src/lib/explorer.ts`` ``LOCAL_APP``; a test holds them equal).
LOCAL_APP: Final = 'pip install "pyeconomics[app]" then pyeconomics serve'


class BrowserFetchError(TransportError):
    """A fetch was asked of pyeconomics running in a browser (issues #114, #116).

    Under Pyodide a page may read another site only where that site allows it
    (the browser's cross-origin rules), and no proxy can be set, so the transport
    refuses every fetch before it builds a request. The message points to the
    local app, which fetches on the user's own machine.

    Parameters
    ----------
    provider
        The provider id whose fetch was refused.

    Examples
    --------
    >>> error = BrowserFetchError("bls")
    >>> isinstance(error, TransportError), error.provider
    (True, 'bls')
    >>> "cross-origin" in str(error) and LOCAL_APP in str(error)
    True
    """

    def __init__(self, provider: str) -> None:
        super().__init__(
            f"{provider} cannot be fetched in a browser: pyeconomics is running in "
            "Pyodide, where a page may read another site only when that site "
            "allows it (the browser's cross-origin rules) and no proxy can be set. "
            "Pass the data in yourself, or fetch it with pyeconomics on your own "
            f"machine; the local app runs this site there: {LOCAL_APP}",
            provider=provider,
        )


class OfflineError(DataError, ConnectionError):
    """Offline mode was asked for data it has no cached copy of."""


class SourceDisabledError(DataError, ConnectionError):
    """The ``disabled_providers`` setting turns the source off (issue #162).

    An operator disables a source that fails or misparses, with
    ``PYECONOMICS_DISABLED_PROVIDERS`` or ``pyeconomics.toml``, so it is refused
    before any cache read or request and a concept fails over to its next
    candidate.

    Parameters
    ----------
    providers
        The disabled provider ids: one for a provider's own refusal, every
        candidate's for a concept none of whose candidates is enabled.
    concept
        That concept's id.

    Examples
    --------
    >>> print(SourceDisabledError("bls"))
    bls is disabled by the disabled_providers setting (PYECONOMICS_DISABLED_PROVIDERS)
    >>> print(SourceDisabledError("bls", "fred", concept="us.unemployment.rate"))
    us.unemployment.rate cannot be resolved: bls, fred are disabled by the disabled_providers setting (PYECONOMICS_DISABLED_PROVIDERS)
    """  # noqa: E501 - doctest output lines cannot wrap

    def __init__(self, *providers: str, concept: str | None = None) -> None:
        names = ", ".join(providers)
        what = f"{concept} cannot be resolved: {names}" if concept else names
        verb = "are" if len(providers) > 1 else "is"
        super().__init__(
            f"{what} {verb} disabled by the disabled_providers setting "
            "(PYECONOMICS_DISABLED_PROVIDERS)",
            provider=providers[0] if providers else None,
        )
        self.providers = providers


class SnapshotMissingError(DataError, LookupError):
    """The hosted service's snapshot does not hold the data asked for.

    Hosted mode with ``PYECONOMICS_SNAPSHOT_DIR`` answers every series from the
    snapshot the daily job writes (ADR-0013 decision 6) and never asks a source
    itself, so a series outside the snapshot set, or one the snapshot could not
    read, is refused with a pointer to local mode, which reads every source the
    user can access.

    Parameters
    ----------
    target
        What was asked for: ``provider:series``, or a concept id.
    reason
        Why the snapshot cannot answer, when it is more than the series being
        outside the set.
    command
        The command that does the same locally; ``pyeconomics data get
        <target>`` by default.

    Examples
    --------
    >>> print(SnapshotMissingError("treasury:par_nominal"))
    treasury:par_nominal is not in the hosted snapshot; run it locally, where every source you can access is read: pyeconomics data get treasury:par_nominal
    >>> isinstance(SnapshotMissingError("ecb:X"), LookupError)
    True
    """  # noqa: E501 - doctest output lines cannot wrap

    def __init__(
        self, target: str, *, reason: str | None = None, command: str | None = None
    ) -> None:
        provider, _, _ = target.partition(":")
        why = f" ({reason})" if reason else ""
        super().__init__(
            f"{target} is not in the hosted snapshot{why}; run it locally, where "
            f"every source you can access is read: "
            f"{command or local_data_command(target)}",
            provider=provider if ":" in target else None,
        )
        self.target = target
        self.reason = reason


def local_data_command(target: str) -> str:
    """Return the command that reads a series or a concept locally.

    ``pyeconomics.surfaces.budgets`` uses the same text for a series fetch that
    ran past its budget; a test holds the two equal.

    Examples
    --------
    >>> local_data_command("us.unemployment.rate")
    'pyeconomics data get us.unemployment.rate'
    """
    return f"pyeconomics data get {target}"


class ResponseError(DataError, ValueError):
    """A source's response is malformed or does not match what was asked."""


class ConfigError(DataError, ValueError):
    """A setting is invalid, or a configuration file holds a secret."""


class DataWarning(PyeconomicsWarning):
    """A condition in the data layer a user should know about.

    Parameters
    ----------
    code
        A stable snake_case identifier, such as
        ``"credentials_file_permissions"``.
    message
        A sentence for people. Like an error's message, it is scrubbed of
        URL queries and registered secrets.

    Raises
    ------
    ValueError
        If ``code`` is not snake_case.

    Examples
    --------
    >>> warning = DataWarning("keyring_backend_failed", "the keyring step was skipped")
    >>> print(warning)
    the keyring step was skipped [keyring_backend_failed]
    >>> warning.code
    'keyring_backend_failed'

    """

    def __init__(self, code: str, message: str) -> None:
        if not _CODE.fullmatch(code):
            msg = f"a warning code is snake_case, not {code!r}"
            raise ValueError(msg)
        text = _clean(message)
        super().__init__(f"{text} [{code}]")
        self.code = code
        self.text = text
