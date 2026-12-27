# tests/docs/test_program_names.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""No built page names a program its issuer has not cleared (ADR-0016 decision 7).

The documentation build reads every page back with ``docs/_ext/program_names.py``;
the site's built pages are read by ``web/tests/site/site.test.ts``, whose list is
held here to the loader's.
"""

from __future__ import annotations

import importlib
import sys
import types
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

import pytest

if TYPE_CHECKING:
    from collections.abc import Iterator
    from types import ModuleType

ROOT: Final = Path(__file__).resolve().parents[2]


@pytest.fixture
def scanner(monkeypatch: pytest.MonkeyPatch) -> Iterator[ModuleType]:
    monkeypatch.syspath_prepend(str(ROOT / "docs" / "_ext"))
    yield importlib.import_module("program_names")
    sys.modules.pop("program_names", None)
    sys.modules.pop("model_pages", None)


def _names(scanner: ModuleType) -> tuple[str, ...]:
    names: tuple[str, ...] = scanner.syllabus_loader().UNCLEARED_NAMES
    return names


def test_a_page_that_names_one_is_found(scanner: ModuleType, tmp_path: Path) -> None:
    names = _names(scanner)
    (tmp_path / "sub").mkdir()
    (tmp_path / "clean.html").write_text("<p>Confirm a firm GARCH fit.</p>", "utf-8")
    for index, name in enumerate(names):
        page = tmp_path / "sub" / f"{index}.html"
        page.write_text(f"<p>For the {name}® exam</p>", "utf-8")
    assert list(scanner.problems(tmp_path, names)) == [
        f"sub/{index}.html names {name}" for index, name in enumerate(names)
    ]


def test_the_site_holds_its_pages_to_the_same_names(scanner: ModuleType) -> None:
    text = (ROOT / "web" / "tests" / "site" / "site.test.ts").read_text("utf-8")
    assert rf"/\b(?:{'|'.join(_names(scanner))})\b/" in text


def test_a_html_build_that_names_one_fails(
    scanner: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake = types.ModuleType("sphinx.errors")
    fake.ExtensionError = ValueError  # type: ignore[attr-defined]  # ty: ignore[missing-attribute]
    monkeypatch.setitem(sys.modules, "sphinx.errors", fake)

    class App:
        outdir = tmp_path
        builder = types.SimpleNamespace(format="html")
        callback: Any = None

        def connect(self, event: str, callback: Any) -> None:  # noqa: ANN401
            assert event == "build-finished"
            self.callback = callback

    app = App()
    assert scanner.setup(app)["parallel_read_safe"]
    app.callback(app, None)
    (tmp_path / "index.html").write_text(f"<p>{_names(scanner)[0]}</p>", "utf-8")
    with pytest.raises(ValueError, match=r"index\.html names"):
        app.callback(app, None)
    app.callback(app, RuntimeError("the build failed first"))
    app.builder = types.SimpleNamespace(format="text")
    app.callback(app, None)
