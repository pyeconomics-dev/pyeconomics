# src/pyeconomics/server/local_keys.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Local-only key settings routes for ``pyeconomics serve`` (ADR-0014 decision 17).

Mounted only in local mode, outside ``/v1/`` and outside the OpenAPI document
(``include_in_schema=False``), and never imported by a hosted-mode server:

- ``GET /local/keys``: lists every installed data provider that takes a key
  with its id, name, licence class, credential parts (name, variable, aliases,
  required, whether set, and chain source — never a value), active plan and
  available plans, this UTC day's and month's usage counts and limits, terms
  page and whether ``cache_licensed``, ``track_usage`` and the ``keyring``
  extra are active;
- ``PUT /local/keys/{provider}``: validates a JSON body ``{"parts": {...}}``
  (at most 4 KiB), wraps every value in a :class:`~pyeconomics.data.credentials.
  Secret` before storing any, writes each part to the OS keyring via
  :func:`~pyeconomics.data.credentials.store_key` and answers ``204``;
- ``DELETE /local/keys/{provider}``: removes every part of the provider's key
  from the OS keyring via :func:`~pyeconomics.data.credentials.delete_key` and
  answers ``204``.

Every request passes the guard before any body byte is read:

1. a loopback ``Host`` header (even when ``--allow-remote`` was passed);
2. no query parameters;
3. ``Sec-Fetch-Site: same-origin`` (absent is refused);
4. ``Origin`` equal to the server's own origin (required on ``PUT`` and
   ``DELETE``; browsers omit ``Origin`` on same-origin ``GET``, where a
   present ``Origin`` or ``Referer`` must still match);
5. ``X-Pyeconomics-Local: 1``;
6. ``Content-Type: application/json`` and a 4 KiB body cap for ``PUT``.

No response sends any ``Access-Control-*`` header, ``OPTIONS`` answers ``405``
with no CORS headers, every answer carries ``Cache-Control: no-store``, and no
problem detail ever quotes a header, path parameter, query, or body value.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import re
from typing import TYPE_CHECKING, Any, Final

from fastapi import Request  # noqa: TC002 - FastAPI inspects annotations at runtime
from starlette.responses import Response

from pyeconomics.core.canonical import canonical_json
from pyeconomics.core.errors import InputError
from pyeconomics.server.run_cache import NO_STORE
from pyeconomics.surfaces.codec import InputTooLargeError
from pyeconomics.surfaces.service import HostNotAllowedError, is_loopback

if TYPE_CHECKING:
    from fastapi import FastAPI

    from pyeconomics.data.providers.base import ProviderInfo

__all__ = [
    "DEFAULT_PART",
    "HEADER",
    "HEADER_VALUE",
    "MAX_BODY_BYTES",
    "PREFIX",
    "mount",
]

#: Route prefix, outside ``/v1/`` and outside the public API promise.
PREFIX: Final = "/local/keys"
#: Required custom header, triggering a CORS preflight from any other origin.
HEADER: Final = "X-Pyeconomics-Local"
#: Required value of :data:`HEADER`.
HEADER_VALUE: Final = "1"
#: Body cap for ``PUT /local/keys/{provider}``, in bytes (4 KiB).
MAX_BODY_BYTES: Final = 4 * 1024
#: Part name used in JSON for a provider whose credential has one part.
DEFAULT_PART: Final = "api_key"

_DEFAULT_PORTS: Final = {"http": 80, "https": 443}
_PORT_MIN: Final = 1
_PORT_MAX: Final = 65535
_PROVIDER_PATTERN: Final = re.compile(r"[a-z][a-z0-9_]{0,63}")
_NO_STORE_HEADERS: Final = {"Cache-Control": NO_STORE}


# --- origin & header guards -------------------------------------------------------


def _parse_host_port(authority: str, default_port: int) -> tuple[str, int] | None:
    """Parse ``host[:port]`` (including ``[::1][:port]``), refusing userinfo."""
    if not authority or "@" in authority or "\\" in authority:
        return None
    port_text: str | None = None
    if authority.startswith("["):
        host, sep, rest = authority[1:].partition("]")
        if not sep or not host or (rest and not rest.startswith(":")):
            return None
        port_text = rest[1:] if rest else None
    elif ":" in authority:
        host, _, port_text = authority.partition(":")
        if ":" in port_text or not host:
            return None
    else:
        host = authority
    if port_text is None:
        return host.lower(), default_port
    port = int(port_text) if port_text.isascii() and port_text.isdigit() else 0
    return (host.lower(), port) if _PORT_MIN <= port <= _PORT_MAX else None


def _parse_origin(
    text: str, *, allow_path: bool = False
) -> tuple[str, str, int] | None:
    """Parse an origin (or Referer when ``allow_path``) as ``(scheme, host, port)``."""
    cleaned = text.strip()
    if not cleaned or any(ch.isspace() for ch in cleaned):
        return None
    scheme, sep, rest = cleaned.partition("://")
    scheme = scheme.lower()
    if not sep or scheme not in _DEFAULT_PORTS:
        return None
    cut = min(
        (idx for ch in ("/", "?", "#") if (idx := rest.find(ch)) != -1),
        default=len(rest),
    )
    if not allow_path and cut != len(rest):
        return None
    host_port = _parse_host_port(rest[:cut], _DEFAULT_PORTS[scheme])
    if host_port is None:
        return None
    return scheme, host_port[0], host_port[1]


def _server_origin(request: Request) -> tuple[str, str, int]:
    """Return the server's loopback ``(scheme, host, port)`` or refuse."""
    hosts = request.headers.getlist("host")
    if len(hosts) != 1:
        raise HostNotAllowedError
    scheme = request.url.scheme.lower()
    if scheme not in _DEFAULT_PORTS:
        raise HostNotAllowedError
    parsed = _parse_origin(f"{scheme}://{hosts[0].strip()}")
    if parsed is None or not is_loopback(parsed[1]):
        raise HostNotAllowedError
    return parsed


def _check_origin(
    request: Request,
    expected: tuple[str, str, int],
    *,
    require_origin: bool,
) -> None:
    """Check ``Origin`` (and ``Referer`` on ``GET`` when ``Origin`` is absent)."""
    origins = request.headers.getlist("origin")
    if len(origins) > 1:
        msg = "local key routes accept requests only from the server's own origin"
        raise InputError(msg)
    if origins:
        if _parse_origin(origins[0]) != expected:
            msg = "local key routes accept requests only from the server's own origin"
            raise InputError(msg)
        return
    if require_origin:
        msg = "local key routes require an Origin header matching this server"
        raise InputError(msg)
    # Browsers omit Origin on same-origin GET; if Referer is sent, it must match.
    referers = request.headers.getlist("referer")
    if len(referers) > 1 or (
        referers and _parse_origin(referers[0], allow_path=True) != expected
    ):
        msg = "local key routes accept requests only from the server's own origin"
        raise InputError(msg)


def _check_content_type(request: Request) -> None:
    """Require ``Content-Type: application/json`` (UTF-8 when charset is given)."""
    values = request.headers.getlist("content-type")
    if len(values) != 1:
        msg = "PUT /local/keys requires Content-Type: application/json"
        raise InputError(msg)
    media, *params = [part.strip() for part in values[0].split(";")]
    if media.lower() != "application/json":
        msg = "PUT /local/keys requires Content-Type: application/json"
        raise InputError(msg)
    for param in params:
        if not param:
            continue
        key, sep, value = param.partition("=")
        if not sep:
            msg = "PUT /local/keys requires Content-Type: application/json"
            raise InputError(msg)
        if key.strip().lower() == "charset":
            charset = value.strip().strip('"').lower()
            if charset not in {"utf-8", "utf8"}:
                msg = "PUT /local/keys requires UTF-8 JSON"
                raise InputError(msg)


def _check_content_length(request: Request) -> None:
    """Refuse a declared body above :data:`MAX_BODY_BYTES` before reading."""
    lengths = request.headers.getlist("content-length")
    if not lengths:
        return
    if len(lengths) > 1 or not lengths[0].strip().isdigit():
        msg = "PUT /local/keys received an invalid Content-Length header"
        raise InputError(msg)
    declared = int(lengths[0].strip())
    if declared > MAX_BODY_BYTES:
        raise InputTooLargeError(
            declared,
            MAX_BODY_BYTES,
            advice="send only the provider's key parts",
        )


def _guard(
    request: Request,
    *,
    require_origin: bool,
    require_json: bool,
) -> None:
    """Enforce every local-keys guard before reading any body byte."""
    expected = _server_origin(request)
    if request.query_params:
        msg = "local key routes take no query parameters"
        raise InputError(msg)
    sites = request.headers.getlist("sec-fetch-site")
    if len(sites) != 1 or sites[0].strip().lower() != "same-origin":
        msg = "local key routes require Sec-Fetch-Site: same-origin"
        raise InputError(msg)
    _check_origin(request, expected, require_origin=require_origin)
    markers = request.headers.getlist(HEADER.lower())
    if len(markers) != 1 or markers[0].strip() != HEADER_VALUE:
        msg = f"local key routes require the {HEADER}: {HEADER_VALUE} header"
        raise InputError(msg)
    if require_json:
        _check_content_type(request)
        _check_content_length(request)


async def _body(request: Request) -> bytes:
    """Read at most :data:`MAX_BODY_BYTES` from the request stream."""
    chunks: list[bytes] = []
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > MAX_BODY_BYTES:
            raise InputTooLargeError(
                size,
                MAX_BODY_BYTES,
                advice="send only the provider's key parts",
            )
        chunks.append(chunk)
    return b"".join(chunks)


# --- data layer helpers -----------------------------------------------------------


def _part_specs(
    info: ProviderInfo,
) -> list[tuple[str, str | None, str, tuple[str, ...], bool]]:
    """Return ``(json_name, part_arg, variable, aliases, required)`` per part."""
    from pyeconomics.data.credentials import key_variable  # noqa: PLC0415

    auth = info.auth
    specs = []
    for raw_name in auth.part_names:
        part = auth.part(raw_name)
        json_name = DEFAULT_PART if raw_name is None else raw_name
        variable = key_variable(info.id, part=raw_name)
        aliases = auth.aliases_of(raw_name)
        required = auth.required if part is None else part.required
        specs.append((json_name, raw_name, variable, aliases, required))
    return specs


def _provider_info(provider_id: str) -> ProviderInfo:
    """Return a keyed data provider's info; never quote the request in errors."""
    from pyeconomics.data import registry as provider_registry  # noqa: PLC0415
    from pyeconomics.data.errors import ProviderNotFoundError  # noqa: PLC0415
    from pyeconomics.data.providers.base import AuthKind  # noqa: PLC0415

    by_id = {info.id: info for info in provider_registry.installed().infos()}
    if not _PROVIDER_PATTERN.fullmatch(provider_id) or provider_id not in by_id:
        missing = ProviderNotFoundError("unknown")
        missing.args = ("no data provider has that id",)
        raise missing
    info = by_id[provider_id]
    if info.auth.kind is not AuthKind.KEY:
        msg = f"{info.id} takes no key"
        raise InputError(msg)
    return info


def _provider_entry(info: ProviderInfo) -> dict[str, object]:
    """Build one provider's status document; never reads or returns a key value."""
    from pyeconomics.data import quota, usage  # noqa: PLC0415
    from pyeconomics.data.credentials import has_key, key_source  # noqa: PLC0415

    parts_list: list[dict[str, object]] = []
    for json_name, raw_name, variable, aliases, required in _part_specs(info):
        source = key_source(info.id, part=raw_name, aliases=aliases)
        is_set = (
            False
            if source is None
            else has_key(info.id, part=raw_name, aliases=aliases)
        )
        parts_list.append(
            {
                "aliases": list(aliases),
                "name": json_name,
                "required": required,
                "set": is_set,
                "source": None if source is None else source.value,
                "variable": variable,
            }
        )
    chosen = quota.chosen(info)
    plan_doc: dict[str, object] | None = None
    usage_doc: dict[str, object] | None = None
    if chosen is not None:
        plan_doc = {
            "available": [plan.name for plan in info.plans],
            "models": chosen.models,
            "name": chosen.name,
            "processing": chosen.processing,
            "storage": chosen.storage,
        }
        used = usage.used(info.id)
        usage_doc = {
            "counted": quota.counted(info),
            "day": {"limit": chosen.per_day, "used": used.day},
            "month": {"limit": chosen.per_month, "used": used.month},
            "opt_in_required": info.usage_opt_in,
            "symbols_month": {
                "limit": chosen.symbols_per_month,
                "used": used.symbols,
            },
        }
    return {
        "cache_policy": info.terms.cache.value,
        "id": info.id,
        "licence": info.terms.licence.value,
        "name": info.name,
        "parts": parts_list,
        "plan": plan_doc,
        "terms_checked": info.terms.checked.isoformat(),
        "terms_url": info.terms.terms_url,
        "usage": usage_doc,
    }


def _list_keys_document() -> dict[str, object]:
    """Build the full ``GET /local/keys`` response document."""
    from pyeconomics.data import config  # noqa: PLC0415
    from pyeconomics.data import registry as provider_registry  # noqa: PLC0415
    from pyeconomics.data.providers.base import AuthKind  # noqa: PLC0415

    current = config.settings()
    providers = [
        _provider_entry(info)
        for info in provider_registry.installed().infos()
        if info.auth.kind is AuthKind.KEY
    ]
    return {
        "cache_licensed": current.cache_licensed,
        "keyring_available": importlib.util.find_spec("keyring") is not None,
        "providers": providers,
        "track_usage": current.track_usage,
    }


def _no_duplicate_keys(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Reject duplicate JSON object keys without quoting any key."""
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            msg = "the request body repeats a JSON key"
            raise InputError(msg)
        result[key] = value
    return result


def _parse_parts_payload(raw: bytes) -> dict[str, str]:
    """Parse ``{"parts": {name: value}}`` strictly without quoting any request text."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        msg = "the request body must be UTF-8 JSON"
        raise InputError(msg) from None

    try:
        parsed: Any = json.loads(text, object_pairs_hook=_no_duplicate_keys)
    except InputError:
        raise
    except ValueError:
        msg = "the request body is not valid JSON"
        raise InputError(msg) from None

    if not isinstance(parsed, dict) or set(parsed) != {"parts"}:
        msg = 'the request body must be a JSON object with a single "parts" member'
        raise InputError(msg)
    parts = parsed["parts"]
    if not isinstance(parts, dict) or not parts:
        msg = '"parts" must be a non-empty JSON object mapping part names to values'
        raise InputError(msg)
    if not all(isinstance(k, str) and isinstance(v, str) for k, v in parts.items()):
        msg = 'each entry in "parts" must map a part name string to a string value'
        raise InputError(msg)
    return dict(parts)


def _store_parts(provider_id: str, raw: bytes) -> None:
    """Validate every part into a Secret, then write all of them to the OS keyring."""
    from pyeconomics.data.credentials import Secret, store_key  # noqa: PLC0415
    from pyeconomics.data.errors import CredentialError  # noqa: PLC0415

    info = _provider_info(provider_id)
    given = _parse_parts_payload(raw)
    specs = _part_specs(info)
    allowed = {
        json_name: (raw_name, required) for json_name, raw_name, _, _, required in specs
    }
    if not set(given) <= set(allowed):
        expected = ", ".join(sorted(allowed))
        msg = f"{info.id} accepts only these key parts: {expected}"
        raise InputError(msg)
    missing = [name for name, (_, req) in allowed.items() if req and name not in given]
    if missing:
        msg = f"{info.id} requires these key parts: {', '.join(sorted(missing))}"
        raise InputError(msg)
    prepared: list[tuple[str | None, Secret]] = []
    for json_name, raw_name, _, _, _ in specs:
        if json_name not in given:
            continue
        try:
            secret = Secret(info.id, given[json_name].strip())
        except CredentialError as error:
            raise InputError(str(error)) from None
        prepared.append((raw_name, secret))
    for raw_name, secret in prepared:
        store_key(info.id, secret, part=raw_name)


def _delete_parts(provider_id: str) -> None:
    """Delete every part of the provider's key from the OS keyring."""
    from pyeconomics.data.credentials import delete_key  # noqa: PLC0415

    info = _provider_info(provider_id)
    for _, raw_name, _, _, _ in _part_specs(info):
        delete_key(info.id, part=raw_name)


# --- HTTP endpoints & mount -------------------------------------------------------


async def _get_keys(request: Request) -> Response:
    _guard(request, require_origin=False, require_json=False)
    document = await asyncio.to_thread(_list_keys_document)
    return Response(
        canonical_json(document),
        media_type="application/json",
        headers=_NO_STORE_HEADERS,
    )


async def _put_key(request: Request) -> Response:
    _guard(request, require_origin=True, require_json=True)
    raw = await _body(request)
    provider = request.path_params["provider"]
    await asyncio.to_thread(_store_parts, provider, raw)
    return Response(status_code=204, headers=_NO_STORE_HEADERS)


async def _delete_key(request: Request) -> Response:
    _guard(request, require_origin=True, require_json=False)
    provider = request.path_params["provider"]
    await asyncio.to_thread(_delete_parts, provider)
    return Response(status_code=204, headers=_NO_STORE_HEADERS)


def mount(app: FastAPI) -> None:
    """Add the local-only key routes outside ``/v1/`` and the OpenAPI document."""
    app.add_api_route(
        PREFIX,
        _get_keys,
        methods=["GET"],
        name="local:keys:list",
        response_class=Response,
        include_in_schema=False,
    )
    app.add_api_route(
        f"{PREFIX}/{{provider}}",
        _put_key,
        methods=["PUT"],
        name="local:keys:put",
        response_class=Response,
        include_in_schema=False,
    )
    app.add_api_route(
        f"{PREFIX}/{{provider}}",
        _delete_key,
        methods=["DELETE"],
        name="local:keys:delete",
        response_class=Response,
        include_in_schema=False,
    )
