# scripts/openbb/check_bridge.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Check pyeconomics beside a real OpenBB 5 (the openbb-bridge workflow).

The test suite runs both directions of the bridge over the real ``openbb-core``
and scripted extensions. This script asks the released packages themselves, from
a clean environment that holds the pyeconomics wheel with its ``openbb`` extra
and OpenBB's own ``openbb`` package, so a new OpenBB release that breaks either
direction is seen here first. Each part runs in a process of its own:

``extension``
    ``from openbb import obb``, then ``obb.pyeconomics``: the models are the
    registry's, one model per domain runs to the same canonical bytes as
    ``surfaces.invoke``, and a hostile input is refused by the model.
``provider``
    ``data.get("openbb:...")`` over a source that needs no key. This part is the
    one that uses the network, so it tries a second source when the first does
    not answer.
``api``
    ``openbb-api`` starts on loopback, lists ``models`` and ``describe`` in
    ``/widgets.json`` (OpenBB makes no widget of a ``POST`` command, so ``run`` is
    looked for in ``/openapi.json``) and runs a model over HTTP.

It prints counts, names and versions, and no value a source sent.

    python -I scripts/openbb/check_bridge.py extension|provider|api
"""

from __future__ import annotations

import importlib.metadata
import json
import socket
import subprocess  # nosec B404 # starts the installed openbb-api with fixed arguments
import sys
import sysconfig
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Final

from pyeconomics import data, registry
from pyeconomics.core.canonical import canonical_json
from pyeconomics.surfaces import envelope, invoke

COMMANDS: Final = {"describe": "get", "models": "get", "run": "post"}
#: Keyless series, each asked in turn until one answers, and the class it takes.
SOURCES: Final = (
    ("openbb:federal_reserve:federal_reserve.ny.sofr", "byok"),
    ("openbb:famafrench:famafrench.factors:frequency=annual", "library-only"),
)
_LOCAL: Final = "127.0.0.1"
_START_SECONDS: Final = 240
_REQUEST_SECONDS: Final = 60


def _require(condition: object, what: str) -> None:
    """Fail the check with a sentence; ``assert`` would vanish under ``-O``."""
    if not condition:
        sys.exit(f"openbb-bridge: {what}")


def _say(what: str) -> None:
    sys.stdout.write(f"{what}\n")
    sys.stdout.flush()


def _first_model_of_each_domain() -> list[tuple[str, dict[str, Any]]]:
    """Return one model per domain, with its first example's inputs."""
    chosen: dict[str, str] = {}
    for model_id in registry.ids():
        chosen.setdefault(model_id.partition(".")[0], model_id)
    return [
        (model_id, registry.describe(model_id)["input_schema"]["examples"][0])
        for model_id in chosen.values()
    ]


def check_extension() -> None:
    """Run the three commands from OpenBB's Python API."""
    from openbb import obb  # noqa: PLC0415 - only this part loads the package
    from openbb_core.app.model.abstract.error import OpenBBError  # noqa: PLC0415

    listed = [entry["id"] for entry in obb.pyeconomics.models().results]
    _require(tuple(listed) == registry.ids(), "models() is not the registry")
    chosen = _first_model_of_each_domain()
    ran = 0
    for model_id, inputs in chosen:
        described = obb.pyeconomics.describe(model_id=model_id).results
        _require(
            described == registry.describe(model_id), f"describe({model_id}) differs"
        )
        try:
            expected = envelope.canonical_bytes(invoke(model_id, inputs))
        except Exception as error:  # noqa: BLE001 - a model whose extra is absent
            _say(f"  {model_id}: not run here ({type(error).__name__})")
            continue
        answer = obb.pyeconomics.run(model_id=model_id, inputs=inputs)
        _require(canonical_json(answer.results) == expected, f"run({model_id}) differs")
        ran += 1
    _require(ran >= len(chosen) // 2, "too few models ran to prove anything")
    model_id, inputs = chosen[0]
    said = ""
    try:
        obb.pyeconomics.run(
            model_id=model_id, inputs={**inputs, "url": "https://example.org"}
        )
    except OpenBBError as error:
        said = str(error)
    _require("invalid-input: " in said, "an unknown input was not refused")
    _say(f"extension: {len(listed)} models listed, {ran} run to the same bytes")


def check_provider() -> None:
    """Read a series through the bridge from a source that needs no key."""
    for series_id, licence in SOURCES:
        try:
            found = data.get(series_id)
        except (data.TransportError, data.RateLimitError) as error:
            _say(f"  {series_id}: no answer ({type(error).__name__}); the next one")
            continue
        frame = found.frame
        _require(isinstance(frame, data.Table), f"{series_id} is no table")
        names = [column.name for column in frame.columns]
        _require(frame.index and names, f"{series_id} holds no data")
        _require(found.source.licence.value == licence, f"{series_id} is not {licence}")
        _say(f"provider: {series_id}, {licence}, {len(frame.index)} rows of {names}")
        return
    sys.exit("openbb-bridge: no keyless source answered")


def _ask(url: str, body: object = None) -> Any:  # noqa: ANN401 - a JSON document
    """Return a loopback URL's JSON; a body makes it a POST."""
    request = urllib.request.Request(  # noqa: S310 - always http://127.0.0.1
        url,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(  # noqa: S310 # nosec B310 - loopback only
        request, timeout=_REQUEST_SECONDS
    ) as response:
        return json.load(response)


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind((_LOCAL, 0))
        return int(probe.getsockname()[1])


def _wait_for(process: subprocess.Popen[bytes], url: str) -> Any:  # noqa: ANN401
    """Return the URL's JSON once the server answers, or fail with its exit."""
    deadline = time.monotonic() + _START_SECONDS
    while time.monotonic() < deadline:
        _require(process.poll() is None, f"openbb-api stopped ({process.returncode})")
        try:
            return _ask(url)
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            time.sleep(1)
    sys.exit(f"openbb-bridge: openbb-api did not answer in {_START_SECONDS} s")


def check_api() -> None:
    """Start openbb-api once and read the commands from it."""
    launcher = Path(sysconfig.get_path("scripts")) / "openbb-api"
    _require(launcher.is_file(), "openbb-api is not installed")
    port = _free_port()
    base = f"http://{_LOCAL}:{port}"
    with (
        tempfile.TemporaryFile() as log,
        subprocess.Popen(  # noqa: S603 # nosec B603: fixed arguments, no shell
            [str(launcher), "--host", _LOCAL, "--port", str(port)],
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
        ) as process,
    ):
        try:
            widgets = _wait_for(process, f"{base}/widgets.json")
            endpoints = {
                str(widget.get("endpoint", "")).strip("/")
                for widget in widgets.values()
                if isinstance(widget, dict)
            }
            ours = sorted(e for e in endpoints if "/pyeconomics/" in f"/{e}")
            listed = {e.rpartition("/")[2] for e in ours}
            read = {name for name, method in COMMANDS.items() if method == "get"}
            _require(
                read <= listed <= set(COMMANDS), f"/widgets.json lists {sorted(listed)}"
            )
            served = {
                path.rpartition("/")[2]: method
                for path, methods in _ask(f"{base}/openapi.json")["paths"].items()
                if "/pyeconomics/" in path
                for method in methods
            }
            _require(served == COMMANDS, f"/openapi.json serves {served}")
            model_id, inputs = _first_model_of_each_domain()[0]
            query = urllib.parse.urlencode({"model_id": model_id})
            answer = _ask(f"{base}/api/v1/pyeconomics/run?{query}", inputs)
            _require(
                canonical_json(answer["results"])
                == envelope.canonical_bytes(invoke(model_id, inputs)),
                f"{model_id} over HTTP differs",
            )
        finally:
            process.terminate()
            try:
                process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                process.kill()
    _say(
        f"api: {len(endpoints)} widgets, ours {ours}; {model_id} runs to the same bytes"
    )


CHECKS: Final = {
    "extension": check_extension,
    "provider": check_provider,
    "api": check_api,
}


def main(arguments: list[str]) -> None:
    """Run the named check, after saying which versions it runs against."""
    if len(arguments) != 1 or arguments[0] not in CHECKS:
        sys.exit(f"usage: check_bridge.py {'|'.join(CHECKS)}")
    versions = {
        name: importlib.metadata.version(name)
        for name in ("pyeconomics", "openbb", "openbb-core")
    }
    _say(", ".join(f"{name} {version}" for name, version in versions.items()))
    _require(versions["openbb"].startswith("5."), "this checks OpenBB 5")
    CHECKS[arguments[0]]()


if __name__ == "__main__":
    main(sys.argv[1:])
