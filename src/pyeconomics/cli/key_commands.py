# src/pyeconomics/cli/key_commands.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""``pyeconomics keys``: store, list and delete providers' keys (the Credential rule).

A key is never an argument, an option value or an echo. ``keys set`` reads it
from a hidden prompt, or with ``--stdin`` from the first line of standard input,
wraps it in a :class:`~pyeconomics.data.credentials.Secret` at once and stores it
in the OS keyring through :func:`~pyeconomics.data.credentials.store_key`, the
only code that reveals it. A credential in parts (a key id and a secret, ADR-0014
decision 3) is prompted for part by part, or read one part per line from
standard input, and every part is checked before any is stored. ``keys list``
names the kind of source each key, or each part, would be read from
(environment, alias, dotenv, keyring or none), never a value, and ``keys
delete`` removes the keyring's copy of every part. These commands call nothing
else that touches a key: :func:`~pyeconomics.data.credentials.store_key`,
:func:`~pyeconomics.data.credentials.delete_key` and
:func:`~pyeconomics.data.credentials.key_source`.

The AI narrative's providers (:mod:`pyeconomics.ai.providers`) take their keys
the same way and are listed after the data providers.

Storing and deleting need the keyring extra (``pyeconomics[keyring]``); without
it the command exits with code 8 and says so.
"""

from pathlib import Path
from typing import Annotated, Any, Final

from cyclopts import Parameter

from pyeconomics.cli.context import Context, ContextParameter, UsageError
from pyeconomics.cli.output import Format, Grid, emit_json, show
from pyeconomics.core.errors import InputError

__all__ = ["delete_key", "list_keys", "set_key"]

#: The most bytes read from standard input for one key: room for the longest
#: key the checks accept, so a longer one is refused as too long.
_MAX_READ: Final = 4 * 1024 + 2


def _parts(info: Any) -> list[tuple[str | None, str, tuple[str, ...], bool]]:  # noqa: ANN401
    """Return each part's name, variable, aliases and whether it is required.

    A one-part key is one entry whose name is ``None``.
    """
    from pyeconomics.data.credentials import key_variable  # noqa: PLC0415

    auth = info.auth
    entries = []
    for name in auth.part_names:
        part = auth.part(name)
        entries.append(
            (
                name,
                key_variable(info.id, part=name),
                auth.aliases_of(name),
                auth.required if part is None else part.required,
            )
        )
    return entries


def _infos() -> list[Any]:
    """Return every data provider's info, then every AI provider's."""
    from pyeconomics.ai.providers import PROVIDERS  # noqa: PLC0415
    from pyeconomics.data import registry as provider_registry  # noqa: PLC0415

    return [
        *provider_registry.installed().infos(),
        *(PROVIDERS[name].info for name in sorted(PROVIDERS)),
    ]


def _keyed(provider: str) -> Any:  # noqa: ANN401 - a provider's info
    """Return the info of a data or AI provider that uses a key."""
    from pyeconomics.ai.providers import PROVIDERS  # noqa: PLC0415
    from pyeconomics.data import registry as provider_registry  # noqa: PLC0415
    from pyeconomics.data.providers.base import AuthKind  # noqa: PLC0415

    model = PROVIDERS.get(provider)
    info = (
        model.info
        if model is not None
        else provider_registry.installed().provider_class(provider).info
    )
    if info.auth.kind is not AuthKind.KEY:
        msg = f"{provider} takes no key"
        raise InputError(msg)
    return info


def _read_values(
    context: Context,
    provider: str,
    names: list[str | None],
    *,
    from_stdin: bool,
) -> list[str]:
    """Read each part's text from standard input, one per line, or a hidden prompt."""
    streams = context.streams
    if not from_stdin:
        if not streams.interactive:
            msg = (
                "standard input is not a terminal, so there is no hidden prompt; "
                "pass --stdin to read the key from standard input"
            )
            raise UsageError(msg)
        return [
            streams.ask_secret(
                f"{provider} key (input hidden): "
                if name is None
                else f"{provider} {name} (input hidden): "
            )
            for name in names
        ]
    data = streams.stdin.read(_MAX_READ * len(names))
    failed = False
    text = ""
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        failed = True
    if failed:
        msg = "the key read from standard input is not UTF-8 text"
        raise InputError(msg)
    lines = text.splitlines()
    if len(names) > 1 and len(lines) < len(names):
        msg = (
            f"{provider}'s credential has {len(names)} parts "
            f"({', '.join(str(name) for name in names)}): give one per line"
        )
        raise InputError(msg)
    return [*lines[: len(names)], *[""] * (len(names) - len(lines))]


def _secret(provider: str, value: str) -> Any:  # noqa: ANN401 - a Secret
    """Wrap the value in a Secret; a value that is no usable key is invalid input."""
    from pyeconomics.data.credentials import Secret  # noqa: PLC0415
    from pyeconomics.data.errors import CredentialError  # noqa: PLC0415

    problem = ""
    try:
        return Secret(provider, value.strip())
    except CredentialError as error:
        problem = str(error)
    raise InputError(problem)


def _where(source: Any, variable: str, aliases: tuple[str, ...]) -> str:  # noqa: ANN401 - a KeySource
    from pyeconomics.data.credentials import KeySource  # noqa: PLC0415

    if source is KeySource.ENVIRONMENT:
        return f"the environment variable {variable}"
    if source is KeySource.ALIAS:
        return f"the vendor's variable {' or '.join(aliases)}"
    return f"{variable} in the .env file"


def set_key(
    provider: str,
    /,
    *,
    stdin: Annotated[bool, Parameter(negative="")] = False,
    context: ContextParameter,
) -> None:
    """Store a provider's key, or every part of its credential, in the OS keyring.

    The key is read from a hidden prompt, or with --stdin from the first line
    of standard input: never from an argument, which shell history would keep.
    A credential in parts is prompted for part by part, or read one part per
    line. Every part is checked before any is stored, and it needs the keyring
    extra.

    Parameters
    ----------
    provider
        The provider id, such as fred.
    stdin
        Read the key from standard input instead of a hidden prompt.
    """
    from pyeconomics.data.credentials import (  # noqa: PLC0415
        KEYRING_SERVICE,
        KeySource,
        key_source,
        store_key,
    )

    info = _keyed(provider)
    parts = _parts(info)
    names = [name for name, *_ in parts]
    values = _read_values(context, info.id, names, from_stdin=stdin)
    secrets = [_secret(info.id, value) for value in values]
    for name, secret in zip(names, secrets, strict=True):
        store_key(info.id, secret, part=name)
    what = (
        "key"
        if names == [None]
        else f"key's parts {', '.join(str(name) for name in names)}"
    )
    message = (
        f"Stored the {info.id} {what} in the OS keyring (service {KEYRING_SERVICE!r})."
    )
    for name, variable, aliases, _ in parts:
        source = key_source(info.id, part=name, aliases=aliases)
        if source is not None and source is not KeySource.KEYRING:
            message += f" {_where(source, variable, aliases)} still takes precedence."
    context.streams.write(f"{message}\n".encode())


def list_keys(
    *,
    output_format: Annotated[Format, Parameter(name="--format")] = "table",
    out: Annotated[Path | None, Parameter(name="--out")] = None,
    context: ContextParameter,
) -> None:
    """List the data and AI providers that use a key, and where each is read from.

    The source is the kind of place the key chain would read the key from
    (environment, alias, dotenv, keyring) or none; a key's value is never
    shown. A credential in parts has a row for each part, named by its
    variable.

    Parameters
    ----------
    output_format
        table, or json for the same fields.
    out
        Write the output to this file instead.
    """
    from pyeconomics.data.credentials import key_source  # noqa: PLC0415
    from pyeconomics.data.providers.base import AuthKind  # noqa: PLC0415

    entries = []
    for info in _infos():
        if info.auth.kind is not AuthKind.KEY:
            continue
        for name, variable, aliases, required in _parts(info):
            source = key_source(info.id, part=name, aliases=aliases)
            entries.append(
                {
                    "provider": info.id,
                    "part": name,
                    "variable": variable,
                    "required": required,
                    "source": "none" if source is None else source.value,
                }
            )
    if output_format == "json":
        emit_json(context.streams, entries, out)
        return
    grid = Grid(
        "Keys",
        ("Provider", "Variable", "Required", "Source"),
        tuple(
            (
                str(entry["provider"]),
                str(entry["variable"]),
                "yes" if entry["required"] else "no",
                str(entry["source"]),
            )
            for entry in entries
        ),
    )
    show(context.streams, [grid], out)


def delete_key(provider: str, /, *, context: ContextParameter) -> None:
    """Delete a provider's key, or every part of its credential, from the OS keyring.

    A key in the environment or the .env file is left where it is. It needs the
    keyring extra.

    Parameters
    ----------
    provider
        The provider id, such as fred.
    """
    from pyeconomics.data.credentials import delete_key as delete  # noqa: PLC0415

    info = _keyed(provider)
    names = [name for name, *_ in _parts(info)]
    deleted = [name for name in names if delete(info.id, part=name)]
    if names == [None]:
        message = (
            f"Deleted the {info.id} key from the OS keyring."
            if deleted
            else f"The OS keyring held no {info.id} key."
        )
    elif deleted:
        message = (
            f"Deleted the {info.id} key's parts "
            f"{', '.join(str(name) for name in deleted)} from the OS keyring."
        )
    else:
        message = f"The OS keyring held no part of the {info.id} key."
    context.streams.write(f"{message}\n".encode())
