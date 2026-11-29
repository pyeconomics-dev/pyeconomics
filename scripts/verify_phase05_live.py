# scripts/verify_phase05_live.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""Live checks for Phase 5; run explicitly by --live and --post, never in CI.

Subcommands:

- ``published <version> <console script>`` runs inside a clean venv holding the
  published release. The caller isolates configuration and cache and removes
  ambient keys; it checks the version, the console script's bytes and a keyless
  BLS read.
- ``staging <sha>`` checks staging through its edge with the Cloudflare Access
  service token read from the OS keyring (``service="pyeconomics"``): the site's
  and the API's commit, the site's headers, its fonts and design tokens, a series
  served from the snapshot, Access refusing a request without the token, and the
  edge's rate limit answering 429 to waves of 30 requests to ``/v1/models``.
- ``production`` checks the public production site with no token: the legal
  pages and ``security.txt`` answer, and a hosted series is served from the
  snapshot.
- ``launch <tag> <check,...>`` runs ``scripts/verify_launch.py``'s checks for
  that release tag, one PASS or FAIL line each.

Output holds fixed verdicts only: exception text, tokens, credentials and
environment values never reach the verifier's logs. Every request names a
non-default User-Agent, because Cloudflare refuses Python's own.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import importlib.util
import json
import os
import re
import subprocess  # nosec B404 # runs the release's own console script, fixed arguments
import sys
import time
import urllib.error
import urllib.request
from http import HTTPStatus
from importlib.metadata import version
from pathlib import Path
from typing import Any, Final

ROOT: Final = Path(__file__).resolve().parents[1]
STAGING: Final = "https://staging.pyeconomics.dev"
STAGING_API: Final = "https://staging-api.pyeconomics.dev"
PRODUCTION: Final = "https://pyeconomics.dev"
AGENT: Final = {"User-Agent": "pyeconomics-verify/1.0"}
RUN_INPUTS: Final = {
    "calculation": "future_value",
    "present_value": 1000.0,
    "rate": 0.05,
    "periods": 10,
}
#: Cloudflare Access refuses a request without the token by redirecting or denying it.
REFUSED: Final = {302, 303, 401, 403}
#: A concept the hosted snapshot serves (verify_launch.HOSTED_CONCEPT).
HOSTED_SERIES: Final = "/v1/series/us.unemployment.rate?start=2025-01-01"
#: The legal pages and security.txt (Phase 5 Step 16).
LEGAL: Final = (
    "/legal/",
    "/legal/privacy/",
    "/legal/terms/",
    "/legal/disclaimers/",
    "/legal/licence/",
    "/.well-known/security.txt",
)
#: Cloudflare's rule allows 50 requests in 10 seconds and its counters lag, so
#: the edge is probed in spaced waves inside one window until it answers 429.
EDGE_WAVE: Final = 30
EDGE_WAVES: Final = 6
EDGE_WAVE_GAP: Final = 1.5
CLOUDFLARE_WINDOW: Final = 12.0


def _fail(invariant: str) -> int:
    """Name the failed invariant with a fixed verdict and fail closed."""
    sys.stdout.write(json.dumps({invariant: "FAIL"}) + "\n")
    return 1


def _call(
    url: str, headers: dict[str, str] | None = None, *, follow: bool = True
) -> tuple[int, dict[str, str], bytes]:
    request = urllib.request.Request(url, headers={**AGENT, **(headers or {})})  # noqa: S310 # fixed https hosts
    opener = (
        urllib.request.build_opener()
        if follow
        else urllib.request.build_opener(_NoRedirect)
    )
    try:
        with opener.open(request, timeout=45) as response:
            return (
                response.status,
                {k.lower(): v for k, v in response.headers.items()},
                response.read(),
            )
    except urllib.error.HTTPError as error:
        return (
            error.code,
            {k.lower(): v for k, v in error.headers.items()},
            error.read(),
        )


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_: object, **__: object) -> None:
        return None


def published(expected: str, cli: str) -> int:  # noqa: PLR0911 # each invariant fails closed
    """Check the published release: its version, CLI bytes and keyless data."""
    from pyeconomics import data, run  # noqa: PLC0415 # the clean venv's release
    from pyeconomics.data import cache  # noqa: PLC0415
    from pyeconomics.data.credentials import has_key, withheld  # noqa: PLC0415

    if version("pyeconomics") != expected:
        return _fail("version")
    if any(name.endswith("_API_KEY") for name in os.environ):
        return _fail("ambient_key")
    answer = subprocess.run(  # noqa: S603 # nosec B603 # the release's console script
        [cli, "--version"], capture_output=True, text=True, check=True
    )
    if answer.stdout.strip() != f"pyeconomics {expected}":
        return _fail("cli_version")
    printed = subprocess.run(  # noqa: S603 # nosec B603
        [
            cli,
            "models",
            "run",
            "foundations.time_value",
            "--calculation",
            "future_value",
            "--present-value",
            "1000",
            "--rate",
            "0.05",
            "--periods",
            "10",
        ],
        capture_output=True,
        check=True,
    ).stdout.replace(b"\r\n", b"\n")
    if printed != run("foundations.time_value", RUN_INPUTS).to_json().encode() + b"\n":
        return _fail("cli_bytes")
    months = 12
    with cache.bypass(), withheld("fred"):
        if has_key("fred"):
            return _fail("fred_withheld")
        found = data.get(
            "bls:CUUR0000SA0", start=dt.date(2024, 1, 1), end=dt.date(2024, 12, 31)
        )
        if len(found.frame.index) != months or found.sources[0].provider != "bls":
            return _fail("bls_keyless")
    sys.stdout.write(
        json.dumps({"console_script": "PASS", "bls_keyless": "PASS"}) + "\n"
    )
    return 0


def _token() -> dict[str, str]:
    import keyring  # noqa: PLC0415 # the project environment's keyring extra

    names = ("CF_ACCESS_CLIENT_ID", "CF_ACCESS_CLIENT_SECRET")
    values = [keyring.get_password("pyeconomics", name) for name in names]
    if not all(values):
        msg = "the service token is not in the keyring"
        raise LookupError(msg)
    return {
        "CF-Access-Client-Id": str(values[0]),
        "CF-Access-Client-Secret": str(values[1]),
    }


def _from_snapshot(body: bytes) -> bool:
    """Say whether a series answer's source records came from the snapshot."""
    document = json.loads(body)
    return "served_from_snapshot" in json.dumps(document.get("sources", []))


def _fonts_and_tokens(site: str, headers: dict[str, str], page: bytes) -> bool:
    """Check the page preloads its text face from our origin and links its tokens."""
    html = page.decode("utf-8", "replace")
    preload = re.search(r'<link rel="preload"[^>]*href="(/[^"]+\.woff2)"', html)
    sheets = re.findall(r'<link rel="stylesheet" href="(/[^"]+\.css)"', html)
    if not preload or not sheets:
        return False
    status, found, _ = _call(site + preload[1], headers)
    if status != HTTPStatus.OK or "font" not in found.get("content-type", ""):
        return False
    css = b"".join(_call(site + sheet, headers)[2] for sheet in sheets).decode()
    return all(token in css for token in ("oklch(", "--link", "Literata"))


async def _burst(url: str, headers: dict[str, str], count: int) -> list[Any]:
    import httpx2  # noqa: PLC0415 # the project environment's HTTP client

    limits = httpx2.Limits(max_connections=count, max_keepalive_connections=count)
    async with httpx2.AsyncClient(
        headers={**AGENT, **headers}, timeout=30, limits=limits
    ) as client:
        await client.get(url)  # warm the connection pool's first connection
        return list(await asyncio.gather(*(client.get(url) for _ in range(count))))


def _edge_limit(url: str, headers: dict[str, str]) -> bool:
    time.sleep(CLOUDFLARE_WINDOW)
    for _ in range(EDGE_WAVES):
        answers = asyncio.run(_burst(url, headers, EDGE_WAVE))
        if any(r.status_code == HTTPStatus.TOO_MANY_REQUESTS for r in answers):
            return True
        time.sleep(EDGE_WAVE_GAP)
    return False


def staging(sha: str) -> int:  # noqa: PLR0911 # each independent live invariant fails closed
    """Check the staging site and API through the edge, with the service token."""
    headers = _token()
    status, found, page = _call(STAGING + "/", headers)
    if status != HTTPStatus.OK:
        return _fail("site")
    if "content-security-policy" not in found or found.get("x-robots-tag") != "noindex":
        return _fail("site_headers")
    status, _, body = _call(STAGING + "/version.json", headers)
    if status != HTTPStatus.OK or json.loads(body).get("git_sha") != sha:
        return _fail("site_sha")
    status, _, body = _call(STAGING_API + "/version", headers)
    answer = json.loads(body) if status == HTTPStatus.OK else {}
    if answer.get("git_sha") != sha or answer.get("mode") != "hosted":
        return _fail("api_sha")
    if not _fonts_and_tokens(STAGING, headers, page):
        return _fail("fonts_and_tokens")
    status, _, body = _call(STAGING + HOSTED_SERIES, headers)
    if status != HTTPStatus.OK or not _from_snapshot(body):
        return _fail("snapshot_series")
    for host in (STAGING, STAGING_API):
        status, _, _ = _call(host + "/version", follow=False)
        if status not in REFUSED:
            return _fail("access_refuses")
    if not _edge_limit(STAGING + "/v1/models", headers):
        return _fail("edge_limit")
    sys.stdout.write(
        json.dumps({"staging": "PASS", "access": "PASS", "edge_limit": "PASS"}) + "\n"
    )
    return 0


def production() -> int:
    """Check the public site's legal pages and a series served from the snapshot."""
    for path in LEGAL:
        status, found, _ = _call(PRODUCTION + path)
        if status != HTTPStatus.OK or "noindex" in found.get("x-robots-tag", ""):
            return _fail("legal_pages")
    status, _, body = _call(PRODUCTION + HOSTED_SERIES)
    if status != HTTPStatus.OK or not _from_snapshot(body):
        return _fail("snapshot_series")
    sys.stdout.write(json.dumps({"legal": "PASS", "snapshot": "PASS"}) + "\n")
    return 0


def launch(tag: str, checks: str) -> int:
    """Run scripts/verify_launch.py's named checks for ``tag``."""
    spec = importlib.util.spec_from_file_location(
        "verify_launch", ROOT / "scripts" / "verify_launch.py"
    )
    if spec is None or spec.loader is None:
        return _fail("verify_launch")
    module = importlib.util.module_from_spec(spec)
    sys.modules["verify_launch"] = module
    spec.loader.exec_module(module)
    status: int = module.main(["--tag", tag, "--only", checks])
    return status


def main(argv: list[str]) -> int:
    """Dispatch the subcommands the module docstring lists."""
    match argv:
        case ["published", expected, cli]:
            return published(expected, cli)
        case ["staging", sha]:
            return staging(sha)
        case ["production"]:
            return production()
        case ["launch", tag, checks]:
            return launch(tag, checks)
    sys.stderr.write(
        "usage: verify_phase05_live.py published VERSION CLI | staging SHA"
        " | production | launch TAG CHECK[,CHECK...]\n"
    )
    return 2


if __name__ == "__main__":
    try:
        status = main(sys.argv[1:])
    except Exception:  # noqa: BLE001  # external failures must not disclose token/URL text
        sys.stderr.write("Live check failed; inspect the service safely.\n")
        status = 1
    raise SystemExit(status)
