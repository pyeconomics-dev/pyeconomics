# src/pyeconomics/data/credentials/chain.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The key chain: where a provider's key is looked up, in order.

ADR-0011 decision 12, with ADR-0014 decisions 3 and 4. :func:`resolve_key`
takes the first key it finds:

1. an explicit argument (for a credential in parts, a mapping of part names
   to keys);
2. a session key, set for a block with :func:`session_key`, which writes
   nothing;
3. the provider's environment variable, ``<PROVIDER>_API_KEY``
   (:func:`key_variable`: ``FRED_API_KEY``, ``BLS_API_KEY``, ...), or for a
   part ``<PROVIDER>_<PART>``;
4. the vendor's own variables for it (its aliases), in the order declared;
5. those variables, the provider's first, in the ``.env`` file in the user's
   configuration directory (:func:`~pyeconomics.data.config.config_dir`),
   parsed strictly (:mod:`~pyeconomics.data.credentials.dotenv`). A variable
   set in the real environment always wins over the file, and the file is
   never loaded into the environment;
6. the OS keyring, service ``pyeconomics`` and user the provider id (for a
   part, ``<provider>:<part>``), when the ``keyring`` extra is installed.

An empty value counts as unset. The key comes back as a
:class:`~pyeconomics.data.credentials.Secret`, and the first resolution in a
process installs the redacting log-record factory
(:func:`pyeconomics.data.redaction.install`). The chain logs, at DEBUG, only
which kind of source answered. :func:`has_key` answers the same question
without creating a secret, so a presence check prints only ``True`` or
``False``, and :func:`key_source` names the kind of source that would answer.
Inside :func:`withheld`, the chain finds no key for the named providers, so a
source whose key is optional runs keyless.

:func:`store_key` and :func:`delete_key` write the keyring step, the one
source pyeconomics writes: ``pyeconomics keys set`` and ``keys delete`` call
them (Phase 4 Step 4), and nothing else does.

Examples
--------
>>> key_variable("fred")
'FRED_API_KEY'
>>> key_variable("demo", part="key_id")
'DEMO_KEY_ID'
>>> keyring_user("demo", "key_id")
'demo:key_id'
>>> sorted(source.value for source in KeySource)
['alias', 'argument', 'dotenv', 'environment', 'keyring', 'session']

"""

from __future__ import annotations

import contextlib
import logging
import os
import re
import stat
import warnings
from collections.abc import Mapping
from contextvars import ContextVar
from enum import StrEnum
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Final

from pyeconomics.core._fields import identifier
from pyeconomics.core._optional import import_optional
from pyeconomics.core.errors import InputError, MissingOptionalDependencyError
from pyeconomics.data import redaction
from pyeconomics.data.config import DOTENV_FILE, ENV_PREFIX, GUIDE_URL, config_dir
from pyeconomics.data.credentials.dotenv import (
    DOTENV_LOCATION,
    MAX_DOTENV_CHARACTERS,
    parse_dotenv,
)
from pyeconomics.data.credentials.secret import Secret, key_problem
from pyeconomics.data.errors import ConfigError, CredentialError, DataWarning

if TYPE_CHECKING:
    from collections.abc import Generator, Sequence
    from types import ModuleType

__all__ = [
    "KEYRING_SERVICE",
    "KeyArgument",
    "KeySource",
    "delete_key",
    "has_key",
    "key_source",
    "key_variable",
    "keyring_user",
    "resolve_key",
    "session_key",
    "store_key",
    "withheld",
]

#: The keyring service every key is stored under; the user is the provider id.
KEYRING_SERVICE: Final = "pyeconomics"

type KeyArgument = str | Secret | Mapping[str, str | Secret] | None
"""A key a caller passes: text or a :class:`Secret` for a one-part key, a
mapping of part names to keys for a credential in parts, or ``None``."""

_logger = logging.getLogger(__name__)
# Warnings point at the first frame outside the package: the caller's code.
_PACKAGE_DIR: Final = str(Path(__file__).parents[2])
# The providers whose keys the chain does not find in this context.
_WITHHELD: ContextVar[frozenset[str]] = ContextVar("withheld", default=frozenset())
# The session keys of this context, by provider and part.
_SESSION: ContextVar[Mapping[tuple[str, str | None], Secret]] = ContextVar(
    "session_keys", default=MappingProxyType({})
)
# A vendor's own variable: an environment variable name in capitals.
_ALIAS: Final = re.compile(r"[A-Z][A-Z0-9_]{0,63}")


class KeySource(StrEnum):
    """The kinds of source the chain reads a key from, in lookup order."""

    ARGUMENT = "argument"
    SESSION = "session"
    ENVIRONMENT = "environment"
    ALIAS = "alias"
    DOTENV = "dotenv"
    KEYRING = "keyring"


_DESCRIBED: Final = {
    KeySource.ARGUMENT: "the argument",
    KeySource.SESSION: "the session key",
    KeySource.ENVIRONMENT: "the environment variable {variable}",
    KeySource.ALIAS: "the environment variable {variable}",
    KeySource.DOTENV: f"{{variable}} in {DOTENV_LOCATION}",
    KeySource.KEYRING: f"the OS keyring (service {KEYRING_SERVICE!r})",
}


def _part(part: str | None) -> str | None:
    return None if part is None else identifier(part, "a key part")


def key_variable(provider_id: str, *, part: str | None = None) -> str:
    """Return the environment variable that holds a provider's key, or a part.

    A one-part key is ``<PROVIDER>_API_KEY``; a part of a credential in parts
    is ``<PROVIDER>_<PART>``.

    Raises
    ------
    InputError
        If the provider id or the part is not snake_case.
    """
    provider = identifier(provider_id, "provider_id").upper()
    named = _part(part)
    return f"{provider}_API_KEY" if named is None else f"{provider}_{named.upper()}"


def keyring_user(provider_id: str, part: str | None = None) -> str:
    """Return the keyring user a key, or a part, is stored under.

    The provider id for a one-part key, ``<provider>:<part>`` for a part.

    Raises
    ------
    InputError
        If the provider id or the part is not snake_case.
    """
    provider = identifier(provider_id, "provider_id")
    named = _part(part)
    return provider if named is None else f"{provider}:{named}"


def _aliases(aliases: Sequence[str]) -> tuple[str, ...]:
    """Check a vendor's own variable names; none may take the settings' prefix."""
    names = tuple(aliases)
    for name in names:
        held: object = name
        if (
            not isinstance(held, str)
            or not _ALIAS.fullmatch(held)
            or held.startswith(ENV_PREFIX)
        ):
            msg = (
                "an alias is an environment variable name in capitals outside "
                f"{ENV_PREFIX}*"
            )
            raise InputError(msg)
    return names


def _warn(code: str, message: str) -> None:
    warnings.warn(
        DataWarning(code, message), stacklevel=2, skip_file_prefixes=(_PACKAGE_DIR,)
    )


def _readable_by_others(mode: int) -> bool:
    """Return whether a file mode lets the group or other users read it."""
    return bool(mode & (stat.S_IRGRP | stat.S_IROTH))


def _read_dotenv(path: Path, *, posix: bool) -> str | None:
    """Return the ``.env`` file's text, or ``None`` when there is none."""
    failure = ""
    data: bytes | None = None
    mode = 0
    try:
        if path.is_file():
            with path.open("rb") as handle:
                data = handle.read(4 * MAX_DOTENV_CHARACTERS + 1)
            mode = path.stat().st_mode
    except OSError as error:
        failure = type(error).__name__
    if failure:
        msg = f"{DOTENV_LOCATION} cannot be read ({failure})"
        raise ConfigError(msg)
    if data is None:
        return None
    if posix and _readable_by_others(mode):
        _warn(
            "credentials_file_permissions",
            f"{DOTENV_LOCATION} can be read by other users; make it readable "
            "by its owner only (chmod 600)",
        )
    text: str | None = None
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text = None
    if text is None:
        msg = f"{DOTENV_LOCATION} is not UTF-8 text"
        raise ConfigError(msg)
    return text


def _from_dotenv(variables: Sequence[str], *, posix: bool) -> tuple[str, str] | None:
    """Return the first of the variables the ``.env`` file sets, and its value."""
    text = _read_dotenv(config_dir() / DOTENV_FILE, posix=posix)
    if text is None:
        return None
    parsed = parse_dotenv(text)
    for variable in variables:
        value = parsed.get(variable, "").strip()
        if value:
            return variable, value
    return None


def _backend_name(keyring: ModuleType) -> str:
    try:
        backend = keyring.get_keyring()
    except Exception:  # noqa: BLE001 - a broken backend still gets a name
        return "unknown"
    kind = type(backend)
    return f"{kind.__module__}.{kind.__qualname__}"


def _from_keyring(provider: str, part: str | None) -> str:
    try:
        keyring = import_optional("keyring", extra="keyring")
    except MissingOptionalDependencyError:
        _logger.debug(
            "the keyring step is skipped: install pyeconomics[keyring] to use it"
        )
        return ""
    user = keyring_user(provider, part)
    failure = ""
    found: object = None
    try:
        found = keyring.get_password(KEYRING_SERVICE, user)
    except Exception as error:  # noqa: BLE001 - any backend failure skips the step
        failure = type(error).__name__
    if failure:
        _warn(
            "keyring_backend_failed",
            f"the {_backend_name(keyring)} keyring backend failed ({failure}); "
            f"the keyring step was skipped for {user}",
        )
        return ""
    return found.strip() if isinstance(found, str) else ""


@contextlib.contextmanager
def withheld(provider_id: str) -> Generator[None]:
    """Find no key for a provider inside the block, wherever one is stored.

    A source whose key is optional (BLS) then runs keyless, as it does for a
    user without a key; the recorder and the live suite use it for a keyless
    case. Every part and any session key are withheld too; an explicit argument
    still counts.

    Examples
    --------
    >>> with withheld("bls"):
    ...     has_key("bls")
    False

    """
    provider = identifier(provider_id, "provider_id")
    token = _WITHHELD.set(_WITHHELD.get() | {provider})
    try:
        yield
    finally:
        _WITHHELD.reset(token)


@contextlib.contextmanager
def session_key(
    provider: str, secret: Secret | str, part: str | None = None
) -> Generator[None]:
    """Use a key for a provider, or one part of its credential, inside the block.

    The session key answers before the environment, the ``.env`` file and the
    keyring, for this block (and the threads and tasks it starts with its
    context) only. Nothing is written anywhere: when the block ends, the chain
    reads its other sources again. Text is wrapped in a :class:`Secret` at once.

    Parameters
    ----------
    provider
        The provider id, such as ``"fred"``.
    secret
        The key, as a :class:`Secret` for that provider or as text.
    part
        The part of a credential in parts, such as ``"key_id"``; ``None`` for a
        one-part key.

    Raises
    ------
    CredentialError
        If the text is not a usable key, or the secret is another provider's.
    InputError
        If the provider id or the part is not snake_case.

    Examples
    --------
    >>> import secrets
    >>> with session_key("fred", secrets.token_hex(16)):
    ...     key_source("fred").value
    'session'
    >>> key_source("fred") is None
    True

    """
    checked = identifier(provider, "provider")
    named = _part(part)
    held: object = secret
    if isinstance(held, Secret):
        if held.provider != checked:
            msg = f"the session key is for {held.provider}, not {checked}"
            raise CredentialError(msg, provider=checked)
        key = held
    elif isinstance(held, str):
        key = Secret(checked, held.strip())
    else:
        msg = f"a session key is a Secret or text, not {type(held).__name__}"
        raise InputError(msg)
    redaction.install()
    token = _SESSION.set(MappingProxyType({**_SESSION.get(), (checked, named): key}))
    try:
        yield
    finally:
        _SESSION.reset(token)


type _Found = tuple[KeySource, str | Secret, str | None]


def _first(
    provider: str,
    part: str | None,
    aliases: tuple[str, ...],
    *,
    posix: bool | None,
) -> _Found | None:
    """Return the first value in the chain after the argument, and where it was."""
    if provider in _WITHHELD.get():
        return None
    session = _SESSION.get().get((provider, part))
    if session is not None:
        return KeySource.SESSION, session, None
    posix = os.name == "posix" if posix is None else posix
    variable = key_variable(provider, part=part)
    for name in (variable, *aliases):
        value = os.environ.get(name, "").strip()
        if value:
            source = KeySource.ENVIRONMENT if name == variable else KeySource.ALIAS
            return source, value, name
    found = _from_dotenv((variable, *aliases), posix=posix)
    if found is not None:
        return KeySource.DOTENV, found[1], found[0]
    value = _from_keyring(provider, part)
    if value:
        return KeySource.KEYRING, value, None
    return None


def _missing(provider: str, part: str | None, aliases: tuple[str, ...]) -> str:
    variable = key_variable(provider, part=part)
    what = f"{provider} key" if part is None else f"{provider} {part}"
    also = f" (or {', '.join(aliases)})" if aliases else ""
    return (
        f"no {what} was found. Set the {variable} environment variable{also}, "
        f"add {variable} to {DOTENV_LOCATION}, store it in the OS keyring with "
        f"`pyeconomics keys set {provider}` (pyeconomics[keyring]), or "
        f"pass it as an argument; see {GUIDE_URL}"
    )


def _given(
    explicit: KeyArgument, provider: str, part: str | None
) -> str | Secret | None:
    """Return the argument's key for the part asked for, or ``None``."""
    held: object = explicit
    if isinstance(held, Mapping):
        if part is None:
            msg = f"{provider} takes one key, as text or a Secret, not a mapping"
            raise CredentialError(msg, provider=provider)
        held = held.get(part)
    elif isinstance(held, str | Secret) and part is not None:
        msg = (
            f"{provider}'s credential is in parts: pass a mapping of part names to keys"
        )
        raise CredentialError(msg, provider=provider)
    if held is None or isinstance(held, str | Secret):
        return held
    msg = f"a key is text, a Secret or a mapping of parts, not {type(held).__name__}"
    raise InputError(msg)


def resolve_key(
    provider_id: str,
    explicit: KeyArgument = None,
    *,
    part: str | None = None,
    aliases: Sequence[str] = (),
    posix: bool | None = None,
) -> Secret:
    """Return a provider's key, or one part, from the first source that has it.

    Parameters
    ----------
    provider_id
        The provider whose key to find, such as ``"fred"``.
    explicit
        A key passed by the caller, as text or a :class:`Secret`, or for a
        credential in parts a mapping of part names to keys; it wins over
        every other source. A mapping without the part asked for leaves it to
        the rest of the chain.
    part
        The part of a credential in parts to find; ``None`` for a one-part key.
    aliases
        The vendor's own environment variables for the key or the part, read
        after the provider's own variable and before the ``.env`` file.
    posix
        Whether to check the ``.env`` file's permissions, as on Linux and
        macOS; ``None``, the default, follows the operating system.

    Returns
    -------
    Secret
        The key.

    Raises
    ------
    CredentialError
        If no source has a key, or the first key found is not usable. The
        message names the provider, its environment variable, the keyring
        command and the guide, never a value.
    ConfigError
        If the ``.env`` file cannot be read or breaks its format.
    """
    provider = identifier(provider_id, "provider_id")
    named = _part(part)
    names = _aliases(aliases)
    redaction.install()
    given = _given(explicit, provider, named)
    if isinstance(given, Secret):
        if given.provider != provider:
            msg = (
                f"the key given as an argument is for {given.provider}, not {provider}"
            )
            raise CredentialError(msg, provider=provider)
        _logger.debug("%s key read from the argument", provider)
        return given
    found: _Found | None = (
        (KeySource.ARGUMENT, given.strip(), None)
        if isinstance(given, str)
        else _first(provider, named, names, posix=posix)
    )
    if found is None:
        raise CredentialError(_missing(provider, named, names), provider=provider)
    source, value, variable = found
    if isinstance(value, Secret):
        _logger.debug("%s key read from the %s", provider, source.value)
        return value
    problem = key_problem(value)
    if problem is not None:
        where = _DESCRIBED[source].format(variable=variable)
        what = "key" if named is None else named
        msg = f"the {provider} {what} from {where} {problem}"
        raise CredentialError(msg, provider=provider)
    _logger.debug("%s key read from the %s", provider, source.value)
    return Secret(provider, value)


def has_key(
    provider_id: str,
    *,
    part: str | None = None,
    aliases: Sequence[str] = (),
    posix: bool | None = None,
) -> bool:
    """Return whether the chain holds a usable key for a provider, or a part.

    It reads the same sources as :func:`resolve_key`, after the argument,
    without creating a :class:`Secret`; it returns ``False`` when the first
    key found is not usable.

    Raises
    ------
    ConfigError
        If the ``.env`` file cannot be read or breaks its format.
    """
    found = _first(
        identifier(provider_id, "provider_id"),
        _part(part),
        _aliases(aliases),
        posix=posix,
    )
    if found is None:
        return False
    value = found[1]
    return isinstance(value, Secret) or key_problem(value) is None


def key_source(
    provider_id: str,
    *,
    part: str | None = None,
    aliases: Sequence[str] = (),
    posix: bool | None = None,
) -> KeySource | None:
    """Return the kind of source the chain would read a key, or a part, from.

    It reads the same sources as :func:`resolve_key`, after the argument, and
    returns only the kind of the first that holds a value: never the value. A
    value there that is not a usable key still names its source, and
    :func:`resolve_key` then says what is wrong with it. ``None`` means no
    source holds one.

    Raises
    ------
    ConfigError
        If the ``.env`` file cannot be read or breaks its format.

    Examples
    --------
    >>> key_source("fred") is None
    True

    """
    found = _first(
        identifier(provider_id, "provider_id"),
        _part(part),
        _aliases(aliases),
        posix=posix,
    )
    return None if found is None else found[0]


def _keyring_failure(
    keyring: ModuleType, action: str, provider: str, failure: str
) -> CredentialError:
    msg = (
        f"the {_backend_name(keyring)} keyring backend could not {action} the "
        f"{provider} key ({failure})"
    )
    return CredentialError(msg, provider=provider)


def store_key(provider_id: str, secret: Secret, *, part: str | None = None) -> None:
    """Store a provider's key, or one part, in the OS keyring, the chain's last step.

    The key goes under service ``pyeconomics`` and the provider id as the user
    (``<provider>:<part>`` for a part), where :func:`resolve_key` looks for it
    when no environment variable or ``.env`` entry holds one. Only the type of
    a backend's failure is reported, never its message.

    Parameters
    ----------
    provider_id
        The provider the key belongs to, such as ``"fred"``.
    secret
        The key, already checked by :class:`Secret`.
    part
        The part of a credential in parts; ``None`` for a one-part key.

    Raises
    ------
    MissingOptionalDependencyError
        Without the keyring extra: ``pip install 'pyeconomics[keyring]'``.
    CredentialError
        If the secret is another provider's, or the keyring backend fails.
    InputError
        If the provider id or the part is not snake_case, or ``secret`` is not
        a Secret.
    """
    provider = identifier(provider_id, "provider_id")
    user = keyring_user(provider, part)
    held: object = secret  # a caller may pass something that is no Secret
    if not isinstance(held, Secret):
        msg = f"a key is stored as a Secret, not {type(held).__name__}"
        raise InputError(msg)
    if secret.provider != provider:
        msg = f"the key is for {secret.provider}, not {provider}"
        raise CredentialError(msg, provider=provider)
    keyring = import_optional("keyring", extra="keyring")
    failure = ""
    try:
        keyring.set_password(KEYRING_SERVICE, user, secret.reveal())
    except Exception as error:  # noqa: BLE001 - any backend failure is reported by type
        failure = type(error).__name__
    if failure:
        raise _keyring_failure(keyring, "store", provider, failure)
    _logger.debug("%s key stored in the keyring", user)


def delete_key(provider_id: str, *, part: str | None = None) -> bool:
    """Delete a key, or one part, from the OS keyring; return whether one was there.

    Only the keyring step changes: a key in the environment or the ``.env``
    file stays where it is, and :func:`key_source` still finds it.

    Raises
    ------
    MissingOptionalDependencyError
        Without the keyring extra: ``pip install 'pyeconomics[keyring]'``.
    CredentialError
        If the keyring backend fails.
    InputError
        If the provider id or the part is not snake_case.
    """
    provider = identifier(provider_id, "provider_id")
    user = keyring_user(provider, part)
    keyring = import_optional("keyring", extra="keyring")
    failure = ""
    removed = False
    try:
        if keyring.get_password(KEYRING_SERVICE, user) is not None:
            keyring.delete_password(KEYRING_SERVICE, user)
            removed = True
    except Exception as error:  # noqa: BLE001 - any backend failure is reported by type
        failure = type(error).__name__
    if failure:
        raise _keyring_failure(keyring, "delete", provider, failure)
    _logger.debug("%s key deleted from the keyring: %s", user, removed)
    return removed
