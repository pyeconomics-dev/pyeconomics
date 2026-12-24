# tests/providers/test_byok_smoke.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The owner smoke (scripts/byok_smoke.py) prints counts and names, never a value.

It runs over :class:`~paid_planted.Planted`, whose answers carry planted values
that must appear nowhere in what the script prints. Its concept mode (Phase 6
Step 15) reads a catalog concept from one provider's candidate: the tests give
the catalog a toy concept on ``toy_byok`` and hold canary keys for the block.
"""

from __future__ import annotations

import contextlib
import datetime as dt
import importlib.util
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from leakcheck import Canary, LeakCheck, Many, canary
from paid_planted import Planted
from paid_toys import ToyByok, ToyPremium
from toys import ToyJson

from pyeconomics.core import UnitKind
from pyeconomics.data import (
    ObservationFrequency,
    SeasonalAdjustment,
    SeriesNotFoundError,
    catalog,
    registry,
)
from pyeconomics.data.catalog.definitions import Candidate, Concept, Parameter, Tier
from pyeconomics.data.credentials import session_key
from pyeconomics.data.registry import ProviderRegistry

if TYPE_CHECKING:
    from collections.abc import Generator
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


# --- a catalog candidate, read through data.get (Phase 6 Step 15) -------------

FIXED = "us.toy.vendor_series"
BY_SYMBOL = "us.toy.vendor_symbol"


def _toy_concept(concept_id: str, series: str, **fields: object) -> Concept:
    return Concept(
        id=concept_id,
        title="A toy vendor series",
        definition="A concept made for a test of the owner smoke.",
        unit_kind=UnitKind.COUNT,
        frequency=ObservationFrequency.MONTHLY,
        seasonal_adjustment=SeasonalAdjustment.NOT_SEASONALLY_ADJUSTED,
        candidates=(Candidate(provider="toy_byok", series=series, tier=Tier.VENDOR),),
        **fields,  # type: ignore[arg-type]
    )


@pytest.fixture
def toy_concepts(monkeypatch: pytest.MonkeyPatch) -> None:
    symbol = Parameter(
        name="symbol", pattern=r"[A-Z]{4,6}", summary="A toy symbol.", example="TOYA"
    )
    concepts = {
        FIXED: _toy_concept(FIXED, "TOYA"),
        BY_SYMBOL: _toy_concept(BY_SYMBOL, "{symbol}", parameters=(symbol,)),
    }
    monkeypatch.setattr(catalog, "CONCEPTS", concepts)


@contextlib.contextmanager
def toy_keys() -> Generator[tuple[Canary, ...]]:
    """Hold a canary key for each part of the toy vendor's credential."""
    names = ToyByok.info.auth.part_names
    planted = tuple(canary("toy_byok") for _ in names)
    with contextlib.ExitStack() as stack:
        for name, key in zip(names, planted, strict=True):
            stack.enter_context(session_key("toy_byok", key.held, part=name))
        yield planted


@pytest.mark.usefixtures("toy_concepts")
def test_a_concept_is_read_from_the_providers_candidate_and_prints_no_value(
    capsys: pytest.CaptureFixture[str],
) -> None:
    planted = Planted()
    with toy_keys() as keys:
        code, lines, err = run(
            capsys, "toy_byok", "--concept", FIXED, "--concept", BY_SYMBOL,
            transport=planted,
        )  # fmt: skip
    assert (code, err) == (0, "")
    shape = ["pass", "rows=3", "columns=date,value", "types=date,float"]
    assert [line[:5] for line in lines] == [[FIXED, *shape], [BY_SYMBOL, *shape]]
    # The parameter took the catalog's example, and each read asked the source.
    assert [request.series for _, request, _ in planted.sent] == ["TOYA", "TOYA"]
    check = LeakCheck(Many((planted, *keys)))
    check.add("stdout", "\n".join("\t".join(line) for line in lines))
    check.add("stderr", err)
    check.assert_clean()


@pytest.mark.usefixtures("toy_concepts")
def test_a_concept_the_candidate_cannot_answer_fails_by_its_problem_slug(
    capsys: pytest.CaptureFixture[str],
) -> None:
    planted = Planted()
    with toy_keys():
        code, lines, _ = run(
            capsys, "toy_byok", "--concept", BY_SYMBOL, "--param", "symbol=NOSUCH",
            transport=planted,
        )  # fmt: skip
    assert code == 1
    # The resolver's own problem: the one candidate asked could not answer.
    assert [line[:3] for line in lines] == [
        [BY_SYMBOL, "fail", "problem=data-unavailable"]
    ]
    assert [request.series for _, request, _ in planted.sent] == ["NOSUCH"]
    check = LeakCheck(planted)
    check.add("stdout", str(lines))
    check.assert_clean()


@pytest.mark.usefixtures("toy_concepts")
def test_a_concept_without_its_key_fails_before_any_request(
    capsys: pytest.CaptureFixture[str],
) -> None:
    planted = Planted()
    code, lines, _ = run(capsys, "toy_byok", "--concept", FIXED, transport=planted)
    assert code == 1
    assert [line[:3] for line in lines] == [
        [FIXED, "fail", "problem=credential-unavailable"]
    ]
    assert planted.sent == []


@pytest.mark.usefixtures("toy_concepts")
@pytest.mark.parametrize(
    ("argv", "message"),
    [
        (("toy_byok", "fetch_ok", "--concept", FIXED), "cases or --concept, not both"),
        (("toy_byok", "--concept", "us.no.such"), "concept-not-found: us.no.such"),
        (
            ("toy_premium", "--concept", FIXED),
            f"{FIXED} has no candidate from toy_premium",
        ),
        (
            ("toy_byok", "--concept", BY_SYMBOL, "--param", "ticker=TOYA"),
            f"{BY_SYMBOL} takes no parameter 'ticker'",
        ),
        (
            ("toy_byok", "--concept", BY_SYMBOL, "--param", "symbol"),
            f"{BY_SYMBOL} takes no parameter 'symbol'",
        ),
        (
            ("toy_byok", "--concept", BY_SYMBOL, "--param", "symbol=toy a"),
            "the parameter 'symbol' does not match the catalog's pattern",
        ),
        (("toy_byok", "--param", "symbol=TOYA"), "--param goes with --concept"),
    ],
)
def test_it_refuses_a_concept_it_cannot_ask(
    capsys: pytest.CaptureFixture[str], argv: tuple[str, ...], message: str
) -> None:
    planted = Planted()
    code, lines, err = run(capsys, *argv, transport=planted)
    assert (code, lines) == (2, [])
    assert message in err
    assert planted.sent == []
