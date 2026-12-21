# tests/providers/test_byok_smoke.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The owner smoke (scripts/byok_smoke.py) prints counts and names, never a value.

It runs over :class:`~paid_planted.Planted`, whose answers carry planted values
that must appear nowhere in what the script prints.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from leakcheck import LeakCheck
from paid_planted import Planted
from paid_toys import ToyByok, ToyPremium
from toys import ToyJson

from pyeconomics.data import SeriesNotFoundError, registry
from pyeconomics.data.registry import ProviderRegistry

if TYPE_CHECKING:
    from types import ModuleType

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "byok_smoke.py"


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("byok_smoke", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["byok_smoke"] = module
    spec.loader.exec_module(module)
    return module


smoke = load_script()


@pytest.fixture(autouse=True)
def _installed(monkeypatch: pytest.MonkeyPatch) -> None:
    world = ProviderRegistry.from_providers(ToyByok, ToyPremium, ToyJson)
    monkeypatch.setattr(registry, "installed", lambda: world)


def run(
    capsys: pytest.CaptureFixture[str], *argv: str, transport: Planted | None
) -> tuple[int, list[list[str]], str]:
    code = smoke.main(list(argv), transport=transport)
    out, err = capsys.readouterr()
    return code, [line.split("\t") for line in out.splitlines()], err


def test_every_case_prints_its_shape_and_no_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    planted = Planted()
    code, lines, err = run(capsys, "toy_byok", transport=planted)
    assert (code, err) == (0, "")
    assert lines == [
        [
            "fetch_ok",
            "pass",
            "rows=3",
            "columns=date,value",
            "types=date,float",
            "warnings=terms_notice",
        ],
        ["error_unauthorized", "pass", "problem=credential-unavailable"],
        ["error_not_found", "pass", "problem=series-not-found"],
    ]
    (_, _, made_up), *_ = (item for item in planted.sent if item[2] is not None)
    assert isinstance(made_up, dict)
    assert sorted(made_up) == ["key_id", "secret"]  # one made-up key per part
    check = LeakCheck(planted)
    check.add("stdout", "\n".join("\t".join(line) for line in lines))
    check.add("stderr", err)
    check.assert_clean()


def test_a_failed_case_prints_its_problem_slug_only(
    capsys: pytest.CaptureFixture[str],
) -> None:
    planted = Planted(status=500)
    code, lines, _ = run(capsys, "toy_premium", "fetch_ok", transport=planted)
    assert code == 1
    assert lines == [["fetch_ok", "fail", "problem=upstream-unavailable"]]
    check = LeakCheck(planted)
    check.add("stdout", str(lines))
    check.assert_clean()


def test_an_error_case_that_succeeds_fails() -> None:
    fetch_ok = next(c for c in ToyByok.cases if c.name == "fetch_ok")
    case = replace(fetch_ok, name="should_fail", expect=SeriesNotFoundError)
    outcome = smoke.run_case(ToyByok(), case, Planted())
    assert not outcome.passed
    assert outcome.line().split("\t")[:3] == ["should_fail", "fail", "rows=3"]
    assert outcome.problem == "expected-SeriesNotFoundError"
    assert outcome.warnings == ("terms_notice",)  # by its code, never its text


@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (("toy_json",), "toy_json is hosted-safe, not byok or premium-local"),
        (("toy_byok", "no_case"), "toy_byok has no case no_case"),
        (("no_such_provider",), "provider-not-found: no_such_provider"),
    ],
)
def test_it_refuses_what_it_does_not_run(
    capsys: pytest.CaptureFixture[str], argv: tuple[str, ...], message: str
) -> None:
    code, lines, err = run(capsys, *argv, transport=Planted())
    assert (code, lines) == (2, [])
    assert message in err


def test_it_refuses_to_run_inside_a_test(capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = run(capsys, "toy_byok", transport=None)
    assert code == 2
    assert "never part of a test run" in err


@dataclass(frozen=True)
class Row:
    when: dt.date
    label: str | None


def test_the_shape_of_other_results_names_fields_and_kinds() -> None:
    dates = (dt.date(2026, 1, 1), dt.date(2026, 2, 1))
    assert smoke.shape(dates) == (2, ("value",), ("date",))
    rows = (Row(dt.date(2026, 1, 1), "a"), Row(dt.date(2026, 1, 2), None))
    assert smoke.shape(rows) == (2, ("label", "when"), ("date", "null", "str"))
