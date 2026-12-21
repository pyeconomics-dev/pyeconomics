# tests/server/test_local_keys.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The local app's key-settings routes (Phase 6 Step 9; ADR-0014 decision 17).

- ``GET /local/keys``, ``PUT /local/keys/{provider}`` and
  ``DELETE /local/keys/{provider}`` exist only in local mode, outside ``/v1/``
  and outside the OpenAPI document.
- Every guard (loopback Host even under ``--allow-remote``, no query,
  ``Sec-Fetch-Site: same-origin``, ``Origin`` matching the server,
  ``X-Pyeconomics-Local: 1``, ``Content-Type: application/json``, 4 KiB body
  cap) refuses before reading any byte of the body, answers a problem with no
  text quoted from the request and no ``Access-Control-*`` header, and
  ``OPTIONS`` answers 405.
- Storing validates every part into a ``Secret`` before writing any to the OS
  keyring; deleting removes every part; a missing ``keyring`` extra answers
  ``missing-extra``; hosted mode refuses ``ServerSettings(local_keys=True)``
  and mounts no route; and ``LeakCheck`` finds no planted key or unregistered
  secret in any log, header or problem.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import importlib.util
import json
import logging
import secrets
from typing import TYPE_CHECKING

import pytest
from leakcheck import LeakCheck, Many, canary
from paid_toys import ToyByok, ToyPremium
from server_support import (
    LOCAL,
    LOOPBACK_ONLY,
    Plant,
    client,
    openapi_of,
    problem,
    use_providers,
)

from pyeconomics.core.errors import InputError
from pyeconomics.data import config, configure, usage
from pyeconomics.data.credentials import KEYRING_SERVICE, Secret, has_key, store_key
from pyeconomics.server import ServerSettings, create_app, local_keys, logs
from pyeconomics.server.run_cache import NO_STORE

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from config_isolation import Isolation
    from httpx2 import Response
    from starlette.types import ASGIApp, Message, Scope

pytestmark = LOOPBACK_ONLY


def _headers(
    origin: str | None = LOCAL,
    *,
    site: str | None = "same-origin",
    marker: str | None = local_keys.HEADER_VALUE,
    content_type: str | None = None,
) -> dict[str, str]:
    headers: dict[str, str] = {}
    if origin is not None:
        headers["Origin"] = origin
    if site is not None:
        headers["Sec-Fetch-Site"] = site
    if marker is not None:
        headers[local_keys.HEADER] = marker
    if content_type is not None:
        headers["Content-Type"] = content_type
    return headers


def _assert_no_cors_and_no_store(response: Response) -> None:
    assert response.headers.get("cache-control") == NO_STORE
    cors = [
        name for name in response.headers if name.lower().startswith("access-control-")
    ]
    assert cors == []


# --- GET / PUT / DELETE round-trips -----------------------------------------------


def test_get_put_delete_round_trip_for_one_part_provider(
    isolated: Isolation,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    planted_env = canary("bls")
    planted_keyring = canary("fred")
    monkeypatch.setenv("BLS_API_KEY", planted_env.value)
    with client() as api:
        # Browsers omit Origin on same-origin GET; Sec-Fetch-Site + custom header hold.
        listed = api.get(local_keys.PREFIX, headers=_headers(origin=None))
        assert listed.status_code == 200
        _assert_no_cors_and_no_store(listed)
        doc = listed.json()
        assert doc["cache_licensed"] is False
        assert doc["track_usage"] is False
        assert doc["keyring_available"] is True
        by_id = {entry["id"]: entry for entry in doc["providers"]}
        assert {"fred", "bls", "bea", "census", "openfigi"} <= set(by_id)
        assert "treasury" not in by_id  # keyless provider excluded
        assert by_id["fred"]["licence"] == "library-only"
        assert by_id["fred"]["terms_url"].startswith("https://")
        assert by_id["fred"]["plan"] is None
        assert by_id["fred"]["usage"] is None
        assert by_id["fred"]["parts"] == [
            {
                "aliases": [],
                "name": local_keys.DEFAULT_PART,
                "required": True,
                "set": False,
                "source": None,
                "variable": "FRED_API_KEY",
            }
        ]
        assert by_id["bls"]["parts"][0]["set"] is True
        assert by_id["bls"]["parts"][0]["source"] == "environment"

        stored = api.put(
            f"{local_keys.PREFIX}/fred",
            headers=_headers(content_type="application/json"),
            content=json.dumps(
                {"parts": {local_keys.DEFAULT_PART: planted_keyring.value}}
            ),
        )
        assert stored.status_code == 204
        assert stored.content == b""
        _assert_no_cors_and_no_store(stored)
        assert isolated.keyring.get_password(KEYRING_SERVICE, "fred") == (
            planted_keyring.value
        )

        after_store = api.get(local_keys.PREFIX, headers=_headers())
        assert after_store.status_code == 200
        fred = next(p for p in after_store.json()["providers"] if p["id"] == "fred")
        assert fred["parts"][0]["set"] is True
        assert fred["parts"][0]["source"] == "keyring"

        removed = api.delete(f"{local_keys.PREFIX}/fred", headers=_headers())
        assert removed.status_code == 204
        assert removed.content == b""
        _assert_no_cors_and_no_store(removed)
        assert isolated.keyring.get_password(KEYRING_SERVICE, "fred") is None

        # Deleting again is idempotent (204), and env keys remain untouched.
        again = api.delete(f"{local_keys.PREFIX}/fred", headers=_headers())
        assert again.status_code == 204
        env_del = api.delete(f"{local_keys.PREFIX}/bls", headers=_headers())
        assert env_del.status_code == 204
        assert has_key("bls") is True


def test_paid_providers_report_parts_plans_usage_and_cache_opt_in(
    isolated: Isolation,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    use_providers(monkeypatch, ToyByok, ToyPremium)
    configure(plans={"toy_byok": "pro"}, cache_licensed=True, track_usage=True)
    now = dt.datetime(2026, 12, 21, 12, 0, tzinfo=dt.UTC)
    with usage.override(now=now):
        usage.record("toy_byok", "pro", calls=7, symbols=("AAPL", "MSFT"))
        usage.record("toy_premium", "terminal", calls=2, symbols=("SPX",))
        with client() as api:
            listed = api.get(local_keys.PREFIX, headers=_headers())
            assert listed.status_code == 200
            doc = listed.json()
            assert doc["cache_licensed"] is True
            assert doc["track_usage"] is True
            by_id = {entry["id"]: entry for entry in doc["providers"]}

            byok = by_id["toy_byok"]
            assert byok["licence"] == "byok"
            assert [p["name"] for p in byok["parts"]] == ["key_id", "secret"]
            assert byok["parts"][0]["aliases"] == ["TOYVENDOR_KEY_ID"]
            assert byok["parts"][0]["variable"] == "TOY_BYOK_KEY_ID"
            assert byok["plan"] == {
                "available": ["free", "pro"],
                "models": True,
                "name": "pro",
                "processing": True,
                "storage": True,
            }
            assert byok["usage"] == {
                "counted": True,
                "day": {"limit": 1000, "used": 7},
                "month": {"limit": None, "used": 7},
                "opt_in_required": False,
                "symbols_month": {"limit": None, "used": 2},
            }

            premium = by_id["toy_premium"]
            assert premium["licence"] == "premium-local"
            assert premium["plan"]["name"] == "terminal"
            assert premium["usage"]["day"] == {"limit": 5, "used": 2}
            assert premium["usage"]["month"] == {"limit": 50, "used": 2}

            # Partial bad parts: invalid second part stores nothing at all.
            first_key = canary("toy_byok")
            too_short = secrets.token_hex(2)
            bad = api.put(
                f"{local_keys.PREFIX}/toy_byok",
                headers=_headers(content_type="application/json; charset=utf-8"),
                content=json.dumps(
                    {"parts": {"key_id": first_key.value, "secret": too_short}}
                ),
            )
            assert bad.status_code == 422
            assert problem(bad)["type"].endswith("/invalid-input")
            assert (
                isolated.keyring.get_password(KEYRING_SERVICE, "toy_byok:key_id")
                is None
            )

            # Both parts valid -> stored atomically, then deleted together.
            second_key = canary("toy_byok")
            good = api.put(
                f"{local_keys.PREFIX}/toy_byok",
                headers=_headers(content_type="application/json"),
                content=json.dumps(
                    {"parts": {"key_id": first_key.value, "secret": second_key.value}}
                ),
            )
            assert good.status_code == 204
            assert (
                isolated.keyring.get_password(KEYRING_SERVICE, "toy_byok:key_id")
                == first_key.value
            )
            assert (
                isolated.keyring.get_password(KEYRING_SERVICE, "toy_byok:secret")
                == second_key.value
            )

            deleted = api.delete(f"{local_keys.PREFIX}/toy_byok", headers=_headers())
            assert deleted.status_code == 204
            assert (
                isolated.keyring.get_password(KEYRING_SERVICE, "toy_byok:key_id")
                is None
            )
            assert (
                isolated.keyring.get_password(KEYRING_SERVICE, "toy_byok:secret")
                is None
            )


def test_missing_keyring_extra_answers_missing_extra_problem(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    real_find_spec = importlib.util.find_spec

    def hide_keyring(name: str, package: str | None = None) -> object:
        if name == "keyring":
            return None
        return real_find_spec(name, package)

    monkeypatch.setattr(importlib.util, "find_spec", hide_keyring)
    monkeypatch.setitem(__import__("sys").modules, "keyring", None)
    key = canary("fred")
    with client() as api:
        listed = api.get(local_keys.PREFIX, headers=_headers())
        assert listed.status_code == 200
        assert listed.json()["keyring_available"] is False

        put = api.put(
            f"{local_keys.PREFIX}/fred",
            headers=_headers(content_type="application/json"),
            content=json.dumps({"parts": {local_keys.DEFAULT_PART: key.value}}),
        )
        assert put.status_code == 501
        put_problem = problem(put)
        assert put_problem["type"].endswith("/missing-extra")
        assert "pyeconomics[keyring]" in put_problem["detail"]

        removed = api.delete(f"{local_keys.PREFIX}/fred", headers=_headers())
        assert removed.status_code == 501
        del_problem = problem(removed)
        assert del_problem["type"].endswith("/missing-extra")
        assert "pyeconomics[keyring]" in del_problem["detail"]


def test_keyring_backend_failure_answers_credential_unavailable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import keyring.core  # noqa: PLC0415
    from keyring.backends import fail  # noqa: PLC0415

    monkeypatch.setattr(keyring.core, "_keyring_backend", fail.Keyring())  # type: ignore[no-untyped-call]
    key = canary("fred")
    with client() as api:
        put = api.put(
            f"{local_keys.PREFIX}/fred",
            headers=_headers(content_type="application/json"),
            content=json.dumps({"parts": {local_keys.DEFAULT_PART: key.value}}),
        )
        assert put.status_code == 503
        assert problem(put)["type"].endswith("/credential-unavailable")


# --- guards: every refusal, and before reading any body byte ----------------------


@pytest.mark.parametrize(
    "base_url",
    ["http://evil.example", "http://192.168.1.20:8000", "http://0.0.0.0:8000"],
)
def test_non_loopback_host_is_always_refused_even_with_allow_remote(
    base_url: str,
) -> None:
    for allow_remote in (False, True):
        with client(base_url=base_url, allow_remote=allow_remote) as api:
            response = api.get(
                local_keys.PREFIX,
                headers=_headers(origin=base_url),
            )
        assert response.status_code == 400
        assert problem(response)["type"].endswith("/host-not-allowed")
        _assert_no_cors_and_no_store(response)


@pytest.mark.parametrize(
    "base_url",
    ["http://127.0.0.1:8798", "http://localhost:8798", "http://[::1]:8798"],
)
def test_every_loopback_origin_matches_its_own_host(base_url: str) -> None:
    with client(base_url=base_url) as api:
        response = api.get(local_keys.PREFIX, headers=_headers(origin=base_url))
    assert response.status_code == 200
    _assert_no_cors_and_no_store(response)


@pytest.mark.parametrize(
    "bad_headers",
    [
        # Missing or wrong Sec-Fetch-Site
        _headers(site=None),
        _headers(site="cross-site"),
        _headers(site="same-site"),
        _headers(site="none"),
        # Wrong Origin (cross-origin, port, scheme, null, host, path, userinfo)
        _headers(origin="http://evil.example"),
        _headers(origin="http://127.0.0.1:9999"),
        _headers(origin="https://127.0.0.1"),
        _headers(origin="null"),
        _headers(origin="http://localhost"),
        _headers(origin="http://127.0.0.1/settings/"),
        _headers(origin="http://user@127.0.0.1"),
        _headers(origin="http://127.0.0.1:notaport"),
        # Missing or wrong custom header
        _headers(marker=None),
        _headers(marker="0"),
        _headers(marker="true"),
        # Wrong Referer on GET when Origin is omitted
        {**_headers(origin=None), "Referer": "http://evil.example/page"},
    ],
)
def test_get_guard_refuses_every_bad_origin_site_or_header(
    bad_headers: Mapping[str, str],
) -> None:
    with client() as api:
        response = api.get(local_keys.PREFIX, headers=bad_headers)
    assert response.status_code == 422
    body = problem(response)
    assert body["type"].endswith("/invalid-input")
    assert "evil.example" not in body["detail"]
    _assert_no_cors_and_no_store(response)


def test_get_with_matching_referer_and_no_origin_succeeds() -> None:
    with client() as api:
        headers = {**_headers(origin=None), "Referer": f"{LOCAL}/settings/"}
        response = api.get(local_keys.PREFIX, headers=headers)
    assert response.status_code == 200


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_mutating_routes_require_origin_header(method: str) -> None:
    headers = _headers(
        origin=None,
        content_type="application/json" if method == "PUT" else None,
    )
    with client() as api:
        response = api.request(method, f"{local_keys.PREFIX}/fred", headers=headers)
    assert response.status_code == 422
    assert problem(response)["type"].endswith("/invalid-input")
    _assert_no_cors_and_no_store(response)


@pytest.mark.parametrize(
    "content_type",
    [
        None,
        "text/plain",
        "application/x-www-form-urlencoded",
        "application/json; charset=latin-1",
        "application/json; bogus",
    ],
)
def test_put_requires_utf8_json_content_type(content_type: str | None) -> None:
    with client() as api:
        response = api.put(
            f"{local_keys.PREFIX}/fred",
            headers=_headers(content_type=content_type),
            content=b'{"parts":{"api_key":"12345678"}}',
        )
    assert response.status_code == 422
    assert problem(response)["type"].endswith("/invalid-input")
    _assert_no_cors_and_no_store(response)


def test_query_parameters_are_refused() -> None:
    with client() as api:
        response = api.get(f"{local_keys.PREFIX}?key=12345678", headers=_headers())
    assert response.status_code == 422
    body = problem(response)
    assert body["type"].endswith("/invalid-input")
    assert "12345678" not in body["detail"]


def test_options_preflight_answers_405_with_no_cors_headers() -> None:
    with client() as api:
        for path in (local_keys.PREFIX, f"{local_keys.PREFIX}/fred"):
            response = api.options(
                path,
                headers={
                    "Origin": "http://evil.example",
                    "Access-Control-Request-Method": "PUT",
                    "Access-Control-Request-Headers": local_keys.HEADER,
                },
            )
            assert response.status_code == 405
            assert problem(response)["type"].endswith("/method-not-allowed")
            _assert_no_cors_and_no_store(response)
            assert "allow" in response.headers


def test_body_over_4_kib_is_refused_both_by_header_and_by_stream() -> None:
    oversized = json.dumps(
        {"parts": {local_keys.DEFAULT_PART: "a" * (local_keys.MAX_BODY_BYTES + 10)}}
    ).encode()
    with client() as api:
        by_header = api.put(
            f"{local_keys.PREFIX}/fred",
            headers=_headers(content_type="application/json"),
            content=oversized,
        )
    assert by_header.status_code == 413
    assert problem(by_header)["type"].endswith("/input-too-large")
    _assert_no_cors_and_no_store(by_header)

    # Without Content-Length, streaming stops above MAX_BODY_BYTES.
    async def run_stream() -> int:
        app = create_app(mode="local", settings=ServerSettings(workers=0))
        app.state.service.start()
        try:
            chunks = [b"x" * 2048, b"x" * 2048, b"x" * 10]
            sent = 0
            status = 0

            async def receive() -> Message:
                nonlocal sent
                if sent < len(chunks):
                    body = chunks[sent]
                    sent += 1
                    return {
                        "type": "http.request",
                        "body": body,
                        "more_body": sent < len(chunks),
                    }
                return {"type": "http.request", "body": b"", "more_body": False}

            async def send(message: Message) -> None:
                nonlocal status
                if message["type"] == "http.response.start":
                    status = int(message["status"])

            scope: Scope = {
                "type": "http",
                "asgi": {"version": "3.0"},
                "http_version": "1.1",
                "method": "PUT",
                "scheme": "http",
                "path": f"{local_keys.PREFIX}/fred",
                "raw_path": f"{local_keys.PREFIX}/fred".encode(),
                "query_string": b"",
                "headers": [
                    (b"host", b"127.0.0.1"),
                    (b"origin", b"http://127.0.0.1"),
                    (b"sec-fetch-site", b"same-origin"),
                    (local_keys.HEADER.lower().encode(), b"1"),
                    (b"content-type", b"application/json"),
                ],
                "client": ("127.0.0.1", 12345),
                "server": ("127.0.0.1", 80),
            }
            await app(scope, receive, send)
            return status
        finally:
            app.state.service.close()

    assert asyncio.run(run_stream()) == 413


@pytest.mark.parametrize(
    "raw_headers",
    [
        # Bad Host
        [
            (b"host", b"evil.example"),
            (b"origin", b"http://evil.example"),
            (b"sec-fetch-site", b"same-origin"),
            (b"x-pyeconomics-local", b"1"),
            (b"content-type", b"application/json"),
        ],
        # Duplicate Host
        [
            (b"host", b"127.0.0.1"),
            (b"host", b"127.0.0.1"),
            (b"origin", b"http://127.0.0.1"),
            (b"sec-fetch-site", b"same-origin"),
            (b"x-pyeconomics-local", b"1"),
            (b"content-type", b"application/json"),
        ],
        # Missing Origin on PUT
        [
            (b"host", b"127.0.0.1"),
            (b"sec-fetch-site", b"same-origin"),
            (b"x-pyeconomics-local", b"1"),
            (b"content-type", b"application/json"),
        ],
        # Duplicate Origin
        [
            (b"host", b"127.0.0.1"),
            (b"origin", b"http://127.0.0.1"),
            (b"origin", b"http://127.0.0.1"),
            (b"sec-fetch-site", b"same-origin"),
            (b"x-pyeconomics-local", b"1"),
            (b"content-type", b"application/json"),
        ],
        # Wrong Sec-Fetch-Site
        [
            (b"host", b"127.0.0.1"),
            (b"origin", b"http://127.0.0.1"),
            (b"sec-fetch-site", b"cross-site"),
            (b"x-pyeconomics-local", b"1"),
            (b"content-type", b"application/json"),
        ],
        # Missing custom header
        [
            (b"host", b"127.0.0.1"),
            (b"origin", b"http://127.0.0.1"),
            (b"sec-fetch-site", b"same-origin"),
            (b"content-type", b"application/json"),
        ],
        # Wrong Content-Type
        [
            (b"host", b"127.0.0.1"),
            (b"origin", b"http://127.0.0.1"),
            (b"sec-fetch-site", b"same-origin"),
            (b"x-pyeconomics-local", b"1"),
            (b"content-type", b"text/plain"),
        ],
        # Oversized Content-Length
        [
            (b"host", b"127.0.0.1"),
            (b"origin", b"http://127.0.0.1"),
            (b"sec-fetch-site", b"same-origin"),
            (b"x-pyeconomics-local", b"1"),
            (b"content-type", b"application/json"),
            (b"content-length", str(local_keys.MAX_BODY_BYTES + 1).encode()),
        ],
        # Invalid Content-Length
        [
            (b"host", b"127.0.0.1"),
            (b"origin", b"http://127.0.0.1"),
            (b"sec-fetch-site", b"same-origin"),
            (b"x-pyeconomics-local", b"1"),
            (b"content-type", b"application/json"),
            (b"content-length", b"abc"),
        ],
    ],
)
def test_every_guard_refuses_before_reading_a_single_body_byte(
    raw_headers: list[tuple[bytes, bytes]],
) -> None:
    """A guard refusal never calls ASGI ``receive()`` to read the request body."""

    async def probe() -> tuple[int, bool]:
        app: ASGIApp = create_app(
            mode="local", settings=ServerSettings(workers=0, allow_remote=True)
        )
        body_read = False
        status = 0

        async def receive() -> Message:
            nonlocal body_read
            body_read = True
            return {"type": "http.request", "body": b"{}", "more_body": False}

        async def send(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = int(message["status"])

        scope: Scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "PUT",
            "scheme": "http",
            "path": f"{local_keys.PREFIX}/fred",
            "raw_path": f"{local_keys.PREFIX}/fred".encode(),
            "query_string": b"",
            "headers": raw_headers,
            "client": ("127.0.0.1", 12345),
            "server": ("127.0.0.1", 80),
        }
        await app(scope, receive, send)
        return status, body_read

    status, body_read = asyncio.run(probe())
    assert status in {400, 413, 422}
    assert body_read is False


# --- payload & provider validation ------------------------------------------------


@pytest.mark.parametrize(
    ("path", "payload", "expected_status", "expected_slug"),
    [
        (
            "nosuch_provider",
            b'{"parts":{"api_key":"12345678"}}',
            404,
            "provider-not-found",
        ),
        ("Bad-Id!", b'{"parts":{"api_key":"12345678"}}', 404, "provider-not-found"),
        ("treasury", b'{"parts":{"api_key":"12345678"}}', 422, "invalid-input"),
        ("fred", b"\xff\xfe", 422, "invalid-input"),
        ("fred", b"not json", 422, "invalid-input"),
        (
            "fred",
            b'{"parts":{"api_key":"12345678"},"parts":{"api_key":"87654321"}}',
            422,
            "invalid-input",
        ),
        ("fred", b'["parts"]', 422, "invalid-input"),
        ("fred", b'{"parts":{"api_key":"12345678"},"extra":1}', 422, "invalid-input"),
        ("fred", b'{"parts":{}}', 422, "invalid-input"),
        ("fred", b'{"parts":{"api_key":12345678}}', 422, "invalid-input"),
        ("fred", b'{"parts":{"wrong_part":"12345678"}}', 422, "invalid-input"),
        ("fred", b'{"parts":{"api_key":"short"}}', 422, "invalid-input"),
        ("fred", b'{"parts":{"api_key":"has space 123"}}', 422, "invalid-input"),
    ],
)
def test_put_rejects_invalid_providers_and_payloads(
    path: str, payload: bytes, expected_status: int, expected_slug: str
) -> None:
    with client() as api:
        response = api.put(
            f"{local_keys.PREFIX}/{path}",
            headers=_headers(content_type="application/json"),
            content=payload,
        )
    assert response.status_code == expected_status
    assert problem(response)["type"].endswith(f"/{expected_slug}")
    _assert_no_cors_and_no_store(response)


def test_put_rejects_missing_required_part_on_multipart_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    use_providers(monkeypatch, ToyByok)
    key = canary("toy_byok")
    with client() as api:
        response = api.put(
            f"{local_keys.PREFIX}/toy_byok",
            headers=_headers(content_type="application/json"),
            content=json.dumps({"parts": {"key_id": key.value}}),
        )
    assert response.status_code == 422
    assert "secret" in problem(response)["detail"]


# --- hosted mode, settings & OpenAPI exclusion ------------------------------------


def test_hosted_mode_has_no_local_keys_routes_and_refuses_setting() -> None:
    with pytest.raises(InputError, match="local_keys is a bool"):
        ServerSettings(local_keys="yes")  # type: ignore[arg-type] # ty: ignore[invalid-argument-type]
    with pytest.raises(InputError, match="hosted mode mounts no local key routes"):
        create_app(mode="hosted", settings=ServerSettings(workers=0, local_keys=True))
    with client(mode="hosted") as api:
        for method, path in (
            ("GET", local_keys.PREFIX),
            ("PUT", f"{local_keys.PREFIX}/fred"),
            ("DELETE", f"{local_keys.PREFIX}/fred"),
        ):
            response = api.request(method, path, headers=_headers())
            assert response.status_code == 404
            assert problem(response)["type"].endswith("/route-not-found")


def test_local_mode_can_opt_out_and_openapi_excludes_local_routes() -> None:
    with client(local_keys=False) as api:
        assert api.get(local_keys.PREFIX, headers=_headers()).status_code == 404
    with client() as api:
        document = openapi_of(api)
        paths = list(document["paths"])
        assert not any(path.startswith("/local") for path in paths)
        assert "/local/keys" not in json.dumps(document)


# --- LeakCheck: no key or secret text in logs, headers or problems ----------------


def test_no_key_or_secret_reaches_any_log_header_or_problem(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(logging.getLogger("httpx2"), "disabled", True)
    valid = canary("fred")
    # Unregistered random strings that will NEVER become a Secret (bad JSON,
    # bad part name, bad key with space, unknown provider, query param):
    # proves fixed problem text and template-only access logs never quote them.
    unregistered = Plant(f"unreg_{secrets.token_hex(10)}")
    spaced = Plant(f"bad {secrets.token_hex(10)}")
    store_key("fred", Secret("fred", valid.value))
    check = LeakCheck(Many((valid, unregistered, spaced)))
    with (
        check.logs("pyeconomics.server", "pyeconomics.data", "uvicorn"),
        client() as api,
    ):
        responses = {
            "get": api.get(local_keys.PREFIX, headers=_headers()),
            "put_valid": api.put(
                f"{local_keys.PREFIX}/fred",
                headers=_headers(content_type="application/json"),
                content=json.dumps({"parts": {local_keys.DEFAULT_PART: valid.value}}),
            ),
            "put_spaced": api.put(
                f"{local_keys.PREFIX}/fred",
                headers=_headers(content_type="application/json"),
                content=json.dumps({"parts": {local_keys.DEFAULT_PART: spaced.value}}),
            ),
            "put_bad_json": api.put(
                f"{local_keys.PREFIX}/fred",
                headers=_headers(content_type="application/json"),
                content=f'{{"parts":{{"api_key":"{unregistered.value}"'.encode(),
            ),
            "put_bad_part": api.put(
                f"{local_keys.PREFIX}/fred",
                headers=_headers(content_type="application/json"),
                content=json.dumps({"parts": {unregistered.value: valid.value}}),
            ),
            "put_bad_provider": api.put(
                f"{local_keys.PREFIX}/{unregistered.value}",
                headers=_headers(content_type="application/json"),
                content=json.dumps({"parts": {local_keys.DEFAULT_PART: valid.value}}),
            ),
            "get_bad_query": api.get(
                f"{local_keys.PREFIX}?{unregistered.value}={valid.value}",
                headers=_headers(),
            ),
            "get_bad_origin": api.get(
                local_keys.PREFIX,
                headers=_headers(origin=f"http://{unregistered.value}.example"),
            ),
            "delete": api.delete(f"{local_keys.PREFIX}/fred", headers=_headers()),
        }
        for name, response in responses.items():
            check.add(f"body:{name}", response.content)
            check.add(f"headers:{name}", repr(dict(response.headers)))
    assert any(sink.startswith(f"log:{logs.ACCESS_LOGGER}") for sink in check.sinks)
    assert any(sink.startswith(f"log:{logs.LOGGER}") for sink in check.sinks)
    check.assert_clean()


def test_site_mount_leaves_local_keys_to_the_api(tmp_path: Path) -> None:
    site_dir = tmp_path / "site"
    site_dir.mkdir()
    (site_dir / "index.html").write_text("<h1>home</h1>", encoding="utf-8")
    (site_dir / "404.html").write_text("<h1>404</h1>", encoding="utf-8")
    (site_dir / "_headers").write_text(
        "/*\n  Content-Security-Policy: default-src 'self'\n", encoding="utf-8"
    )
    with client(site=site_dir) as api:
        keys = api.get(local_keys.PREFIX, headers=_headers())
        missing = api.get("/local/unknown", headers=_headers())
    assert keys.status_code == 200
    assert "content-security-policy" not in keys.headers
    assert missing.status_code == 404
    assert problem(missing)["type"].endswith("/route-not-found")
    # Ensure config was never dirtied.
    assert config.settings().mode == "library"
