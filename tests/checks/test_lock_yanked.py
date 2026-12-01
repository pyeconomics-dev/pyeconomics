# tests/checks/test_lock_yanked.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for scripts/checks/lock_yanked.py, the yanked-release check.

No test reaches PyPI: each hands the check a fetch in the JSON API's shape.
"""

from __future__ import annotations

import importlib.util
import sys
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from types import ModuleType

    import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "checks" / "lock_yanked.py"
PYPI = {"registry": "https://pypi.org/simple"}


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("lock_yanked_check", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


lock_yanked = load_script()


def answers(
    yanked: dict[tuple[str, str], str],
) -> Callable[[str, str], Mapping[str, Any]]:
    def fetch(name: str, version: str) -> Mapping[str, Any]:
        if (name, version) in yanked:
            return {"info": {"yanked": True, "yanked_reason": yanked[name, version]}}
        return {"info": {"yanked": False, "yanked_reason": None}}

    return fetch


def test_only_pypi_releases_are_read() -> None:
    lock = {
        "package": [
            {"name": "soupsieve", "version": "4.1.3", "source": PYPI},
            {
                "name": "pyeconomics",
                "version": "1.1.0.dev1",
                "source": {"editable": "."},
            },
            {"name": "app", "version": "1", "source": {"editable": "packages/app"}},
            {"name": "numpy", "version": "2.4.0", "source": PYPI},
            {"name": "numpy", "version": "2.4.0", "source": PYPI},
        ]
    }
    assert lock_yanked.locked_releases(lock) == [
        ("numpy", "2.4.0"),
        ("soupsieve", "4.1.3"),
    ]


def test_a_yanked_release_fails_with_its_reason() -> None:
    fetch = answers({("soupsieve", "3.0"): "broken possessive quantifiers"})
    problems = lock_yanked.check([("numpy", "2.4.0"), ("soupsieve", "3.0")], fetch)
    assert problems == ["soupsieve 3.0 is yanked: broken possessive quantifiers"]


def test_a_yank_without_a_reason_still_fails() -> None:
    fetch = answers({("a", "1"): ""})
    assert lock_yanked.check([("a", "1")], fetch) == ["a 1 is yanked: no reason given"]


def test_an_unreadable_answer_fails_closed() -> None:
    def fetch(_name: str, _version: str) -> Mapping[str, Any]:
        raise TimeoutError

    assert lock_yanked.check([("a", "1")], fetch) == [
        "a 1: PyPI could not be read (TimeoutError)"
    ]


def test_an_answer_without_info_fails_closed() -> None:
    def fetch(_name: str, _version: str) -> Mapping[str, Any]:
        return {"message": "Not Found"}

    assert lock_yanked.check([("a", "1")], fetch) == [
        "a 1: PyPI could not be read (KeyError)"
    ]


def test_main_reports_and_exits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "uv.lock").write_bytes(
        b'version = 1\n[[package]]\nname = "soupsieve"\nversion = "3.0"\n'
        b'source = { registry = "https://pypi.org/simple" }\n'
    )
    monkeypatch.setattr(
        lock_yanked, "fetch_release", answers({("soupsieve", "3.0"): "old"})
    )
    assert lock_yanked.main(tmp_path) == 1
    assert "soupsieve 3.0 is yanked: old" in capsys.readouterr().err


def test_main_passes_a_clean_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "uv.lock").write_bytes(
        b'version = 1\n[[package]]\nname = "a"\nversion = "1"\n'
        b'source = { registry = "https://pypi.org/simple" }\n'
    )
    monkeypatch.setattr(lock_yanked, "fetch_release", answers({}))
    assert lock_yanked.main(tmp_path) == 0
    assert "none of 1 releases" in capsys.readouterr().out


def test_the_repository_lock_parses() -> None:
    lock = tomllib.loads((REPO / "uv.lock").read_text(encoding="utf-8"))
    assert len(lock_yanked.locked_releases(lock)) > 100
