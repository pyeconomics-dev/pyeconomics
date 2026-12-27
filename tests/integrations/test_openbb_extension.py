# tests/integrations/test_openbb_extension.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""obb.pyeconomics: the extension OpenBB loads (ADR-0014 decision 18).

The commands run through OpenBB's own runner (``openbb_support.py``), so their
signatures, their validation and their errors are what ``obb`` and
``openbb-api`` give. Two promises are held in fresh interpreters: pyeconomics
without OpenBB loads nothing of the extension, and an OpenBB the extension does
not support still starts.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import json
import re
import subprocess  # nosec B404: runs this interpreter with fixed arguments
import sys
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from openbb_support import command, loaded
from server_support import LOOPBACK_ONLY

from pyeconomics import registry
from pyeconomics.core.canonical import canonical_json
from pyeconomics.core.warnings import PyeconomicsWarning
from pyeconomics.data.transport import openbb as bridge
from pyeconomics.surfaces import envelope, invoke

if TYPE_CHECKING:
    from types import ModuleType

pytestmark = [LOOPBACK_ONLY, pytest.mark.usefixtures("openbb")]

PYPROJECT = Path(__file__).resolve().parents[2] / "pyproject.toml"
GROUP = "openbb_core_extension"
TIME_VALUE = "foundations.time_value"
FUTURE_VALUE = {
    "calculation": "future_value",
    "present_value": 100,
    "rate": 0.05,
    "periods": 2,
}


def router_module() -> ModuleType:
    """The module, imported here because the fixture must load OpenBB first."""
    return importlib.import_module("pyeconomics.integrations.openbb.router")


def refusal(route: str, **arguments: object) -> str:
    """Return what OpenBB reports for a command that is refused."""
    from openbb_core.app.model.abstract.error import (  # noqa: PLC0415 - after setup
        OpenBBError,
    )

    with pytest.raises(OpenBBError) as caught:
        command(route, **arguments)
    chain: list[BaseException | None] = [caught.value.__cause__]
    chain.append(caught.value.__context__)
    assert not [
        error for error in chain if type(error).__module__.startswith("pyeconomics")
    ]
    return str(caught.value)


# --- the entry point ---------------------------------------------------------------


def test_the_entry_point_names_the_router_openbb_loads() -> None:
    project = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["project"]
    target = "pyeconomics.integrations.openbb.router:router"
    assert project["entry-points"][GROUP] == {"pyeconomics": target}
    (found,) = [
        point
        for point in importlib.metadata.entry_points(group=GROUP)
        if point.name == "pyeconomics"
    ]
    assert found.value == target
    assert found.load() is router_module().router


def test_the_supported_major_is_the_one_the_extra_installs() -> None:
    project = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["project"]
    (requirement,) = project["optional-dependencies"]["openbb"]
    major = router_module().SUPPORTED_MAJOR
    assert major == bridge.SUPPORTED_MAJOR
    assert re.fullmatch(rf"openbb-core>={major}\.\d+\.\d+,<{major + 1}", requirement)


def test_openbb_lists_the_three_commands() -> None:
    routes = [r for r in loaded().runner.command_map.map if "pyeconomics" in r]
    assert sorted(routes) == [
        "/pyeconomics/describe",
        "/pyeconomics/models",
        "/pyeconomics/run",
    ]


# --- the commands ------------------------------------------------------------------


def test_models_lists_the_registry_or_one_domain() -> None:
    everything = command("/pyeconomics/models").results
    assert tuple(entry["id"] for entry in everything) == registry.ids()
    macro = command("/pyeconomics/models", domain="macro").results
    assert {entry["domain"] for entry in macro} == {"macro"}
    assert 0 < len(macro) < len(everything)


def test_describe_is_the_registry_s_own_description() -> None:
    found = command("/pyeconomics/describe", model_id=TIME_VALUE).results
    assert found == registry.describe(TIME_VALUE)


@pytest.mark.parametrize("model_id", registry.ids())
def test_a_run_from_openbb_is_the_canonical_result(model_id: str) -> None:
    inputs = registry.describe(model_id)["input_schema"]["examples"][0]
    answer = command("/pyeconomics/run", model_id=model_id, inputs=inputs)
    assert canonical_json(answer.results) == envelope.canonical_bytes(
        invoke(model_id, inputs)
    )
    assert answer.provider is None


# --- what a caller may send --------------------------------------------------------


@pytest.mark.parametrize(
    "inputs",
    [
        {**FUTURE_VALUE, "rate": "__import__('os').system('exit 1')"},
        {**FUTURE_VALUE, "rate": "https://example.org/rate.json"},
        {**FUTURE_VALUE, "rate": float("nan")},
        {**FUTURE_VALUE, "rate": {"$ref": "file:///etc/hostname"}},
        {**FUTURE_VALUE, "url": "https://example.org"},
        {**FUTURE_VALUE, "__class__": "object"},
        {"calculation": "../../secrets"},
        {},
    ],
    ids=["code", "url", "nan", "reference", "extra", "dunder", "path", "nothing"],
)
def test_a_hostile_input_meets_the_model_s_own_validation(
    inputs: dict[str, Any],
) -> None:
    said = refusal("/pyeconomics/run", model_id=TIME_VALUE, inputs=inputs)
    assert said.startswith("invalid-input: ")
    assert "Traceback" not in said


def test_an_input_nested_too_deep_is_refused_by_the_codec() -> None:
    deep: Any = 1
    for _ in range(100):
        deep = [deep]
    said = refusal(
        "/pyeconomics/run", model_id=TIME_VALUE, inputs={**FUTURE_VALUE, "rate": deep}
    )
    assert said.startswith("invalid-input: ")


@pytest.mark.parametrize("route", ["describe", "run"])
@pytest.mark.parametrize(
    "model_id", ["no.such_model", "../registry", "https://example.org/model", ""]
)
def test_an_unknown_model_is_not_found(route: str, model_id: str) -> None:
    arguments: dict[str, object] = {"model_id": model_id}
    if route == "run":
        arguments["inputs"] = FUTURE_VALUE
    said = refusal(f"/pyeconomics/{route}", **arguments)
    assert said.startswith("model-not-found: ")


def test_an_unknown_domain_is_refused_with_the_table_s_words() -> None:
    said = refusal("/pyeconomics/models", domain="astrology")
    assert re.match(r"[a-z-]+: ", said)


def test_an_error_the_table_does_not_know_is_not_quoted(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    commands = importlib.import_module("pyeconomics.integrations.openbb.commands")

    def broken(model_id: str, inputs: object) -> object:
        del model_id, inputs
        msg = "C:/private/path said this"
        raise RuntimeError(msg)

    monkeypatch.setattr(commands, "run", broken)
    said = refusal("/pyeconomics/run", model_id=TIME_VALUE, inputs=FUTURE_VALUE)
    assert said.startswith("internal-error: ")
    assert "private" not in said


# --- OpenBB's REST API -------------------------------------------------------------


def test_openbb_s_rest_api_answers_the_same_bytes_and_the_same_refusals() -> None:
    from fastapi.testclient import TestClient  # noqa: PLC0415 - after setup
    from openbb_core.api.rest_api import app  # noqa: PLC0415 - after setup

    api = TestClient(app)
    route = "/api/v1/pyeconomics"
    listed = api.get(f"{route}/models", params={"domain": "macro"})
    assert listed.status_code == 200
    assert {entry["domain"] for entry in listed.json()["results"]} == {"macro"}
    ran = api.post(f"{route}/run", params={"model_id": TIME_VALUE}, json=FUTURE_VALUE)
    assert ran.status_code == 200
    assert canonical_json(ran.json()["results"]) == envelope.canonical_bytes(
        invoke(TIME_VALUE, FUTURE_VALUE)
    )
    hostile = {**FUTURE_VALUE, "url": "https://example.org"}
    refused = api.post(f"{route}/run", params={"model_id": TIME_VALUE}, json=hostile)
    assert refused.status_code == 400
    assert refused.json()["detail"].startswith("invalid-input: ")


# --- OpenBB's generated package ----------------------------------------------------


def test_openbb_s_own_build_gives_the_commands_to_python(tmp_path: Path) -> None:
    # `openbb-build` writes this file into OpenBB's package: what obb.pyeconomics is.
    from openbb_core.app.static.package_builder import (  # noqa: PLC0415 - after setup
        PackageBuilder,
    )

    PackageBuilder(directory=tmp_path, lint=False).build()
    written = (tmp_path / "package" / "pyeconomics.py").read_text(encoding="utf-8")
    compile(written, "pyeconomics.py", "exec")
    for name in ("models", "describe", "run"):
        assert re.search(rf"^    def {name}\($", written, re.MULTILINE), name
    reference = json.loads(
        (tmp_path / "assets" / "reference.json").read_text(encoding="utf-8")
    )
    assert "/pyeconomics/run" in reference["paths"]


# --- an OpenBB it does not support, and none at all --------------------------------


def _routes(router: Any) -> list[object]:
    return list(getattr(router, "api_router", router).routes)


@pytest.mark.parametrize("version", ["1.6.13", "3.0.0", "", "dev"])
def test_another_major_version_gets_an_empty_router_and_a_warning(
    version: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    module = router_module()
    monkeypatch.setattr(importlib.metadata, "version", lambda _: version)
    with pytest.warns(PyeconomicsWarning, match=r"adds no command to OpenBB.*2\.x"):
        found = module._build()  # noqa: SLF001 - what the import runs
    assert _routes(found) == []
    assert _routes(module.router) != []


def test_a_core_whose_modules_moved_gets_an_empty_router(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = router_module()

    def moved() -> object:
        msg = "No module named 'openbb_core.app.router'"
        raise ModuleNotFoundError(msg)

    monkeypatch.setattr(module, "_commands", moved)
    with pytest.warns(PyeconomicsWarning, match=r"\(ModuleNotFoundError\)"):
        found = module._build()  # noqa: SLF001 - what the import runs
    assert _routes(found) == []


def _fresh(script: str, tmp_path: Path) -> list[str]:
    result = subprocess.run(  # noqa: S603 # nosec B603: fixed arguments, no shell
        [sys.executable, "-I", "-c", script],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
        timeout=120,
    )
    return result.stdout.splitlines()


#: Hides OpenBB, FastAPI or both from a fresh interpreter.
_WITHOUT = (
    "import sys, warnings\n"
    "class Hidden:\n"
    "    def find_spec(self, name, path=None, target=None):\n"
    "        if name.partition('.')[0] in {hidden!r}:\n"
    "            raise ModuleNotFoundError(name)\n"
    "sys.meta_path.insert(0, Hidden())\n"
)


@pytest.mark.parametrize(
    ("hidden", "kind"),
    [(("openbb_core",), "APIRouter"), (("openbb_core", "fastapi"), "NoneType")],
)
def test_the_module_never_raises_where_openbb_cannot_be_imported(
    hidden: tuple[str, ...], kind: str, tmp_path: Path
) -> None:
    script = (
        _WITHOUT.format(hidden=hidden)
        + "with warnings.catch_warnings(record=True) as seen:\n"
        "    warnings.simplefilter('always')\n"
        "    from pyeconomics.integrations.openbb.router import router\n"
        "print(type(router).__name__, [w.category.__name__ for w in seen])\n"
    )
    assert _fresh(script, tmp_path) == [f"{kind} ['PyeconomicsWarning']"]


def test_pyeconomics_loads_nothing_of_openbb(tmp_path: Path) -> None:
    # The core is installed here, so this is what a user of the extra gets as
    # well: OpenBB loads the extension, and the bridge loads OpenBB when it runs.
    script = (
        "import sys\n"
        "import pyeconomics\n"
        "from pyeconomics import registry, data\n"
        "from pyeconomics.data import registry as sources\n"
        "from pyeconomics.surfaces import invoke\n"
        "import pyeconomics.cli, pyeconomics.exports, pyeconomics.server\n"
        "registry.ids(); [sources.get(name) for name in sources.ids()]\n"
        f"invoke({TIME_VALUE!r}, {FUTURE_VALUE!r})\n"
        "print('openbb' in sources.ids())\n"
        "print(sorted(m for m in sys.modules if m.startswith("
        "('openbb', 'pyeconomics.integrations'))))\n"
    )
    assert _fresh(script, tmp_path) == ["True", "[]"]
