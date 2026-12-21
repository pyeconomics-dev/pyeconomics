# tests/providers/test_record_paid.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The recorder's contract for paid sources (ADR-0014 decision 9).

A ``byok`` or ``premium-local`` cassette keeps no observed number and no free
text: the recorder checks what ``synthesize()`` left, names where it failed and
never what, and a paid source's failure names the error's class only. The answers
carry planted values (tests/providers/paid_planted.py) that must reach neither a
cassette nor an error.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from leakcheck import LeakCheck
from paid_planted import NOW, Planted
from paid_toys import ToyByok, ToyPremium

from pyeconomics.data.transport.base import Request, Response

if TYPE_CHECKING:
    from types import ModuleType

    from pyeconomics.data import DataProvider

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "record_cassettes.py"

pytestmark = pytest.mark.filterwarnings(r"ignore:.*\[terms_notice\]")


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("record_cassettes", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules["record_cassettes"] = module
    spec.loader.exec_module(module)
    return module


recorder = load_script()


def case_named(provider: type[DataProvider], name: str) -> Any:
    return next(case for case in provider.cases if case.name == name)


class KeepsTheName(ToyByok):
    """A toy whose ``synthesize`` replaces the numbers and forgets the name."""

    def synthesize(
        self, request: Request, response: Response, *, seed: str
    ) -> Response:
        payload = json.loads(response.body)
        for position, row in enumerate(payload["observations"]):
            row["value"] = 1.0 + position
        body = json.dumps(payload).encode()
        return Response(response.status, body, response.retrieved_at, response.headers)


@pytest.mark.parametrize("provider", [ToyByok, ToyPremium])
def test_a_paid_cassette_keeps_no_planted_value(provider: type[DataProvider]) -> None:
    planted = Planted()
    cassette = recorder.record_case(
        provider(), case_named(provider, "fetch_ok"), planted, NOW
    )
    assert cassette.synthetic
    check = LeakCheck(planted)
    check.add("cassette", cassette.document())
    check.assert_clean()


def test_a_synthesize_hook_that_leaves_free_text_is_refused() -> None:
    planted = Planted()
    with pytest.raises(recorder.RecordingError) as caught:
        recorder.record_case(
            KeepsTheName(), case_named(ToyByok, "fetch_ok"), planted, NOW
        )
    message = str(caught.value)
    assert message == (
        "fetch_ok: synthesize() left the source's values at $.name; a byok "
        "cassette keeps no observed number and no free text"
    )
    check = LeakCheck(planted)
    check.add("error", message)
    check.assert_clean()


def test_an_invalid_key_case_sends_a_made_up_key_for_each_part() -> None:
    planted = Planted()
    recorder.record_case(
        ToyByok(), case_named(ToyByok, "error_unauthorized"), planted, NOW
    )
    ((_, _, key),) = planted.sent
    assert isinstance(key, dict)
    assert sorted(key) == ["key_id", "secret"]
    assert key["key_id"] != key["secret"]
    assert isinstance(recorder.made_up_key(ToyPremium()), str)


def test_a_paid_source_s_failure_names_its_class_only() -> None:
    planted = Planted(status=500)
    with pytest.raises(recorder.RecordingError) as caught:
        recorder.record_case(
            ToyPremium(), case_named(ToyPremium, "fetch_ok"), planted, NOW
        )
    assert str(caught.value) == "fetch_ok raised TransportError"


def request(expects: str = "json", **params: str) -> Request:
    return Request(
        host="api.toybyok.example.org",
        path="/v1/series/TOYA",
        params=tuple(params.items()),
        series="TOYA",
        expects=expects,
    )


def as_json(document: object) -> bytes:
    return json.dumps(document).encode()


def test_json_leaves_kept_as_sent_are_found_by_path() -> None:
    original = {
        "id": "TOYA",
        "limit": 24,
        "currency": "USD",
        "adjusted": True,
        "note": None,
        "date": "2026-12-18",
        "stamp": "2026-12-18T21:00:00Z",
        "name": "Planted Holdings plc",
        "close": 101.25,
        "volume": "1,204,000",
        "rows": [{"value": 2.5}, {"value": 3.5}],
        "Planted Holdings": 7,
    }
    changed = {**original, "rows": [{"value": 2.5}, {"value": 9.0}]}
    found = recorder.leftovers(request(limit="24"), as_json(original), as_json(changed))
    assert found == ["$.name", "$.close", "$.volume", "$.rows[0].value", "$.[?]"]


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        ("2023", True),
        ("1700", True),
        ("2200", True),
        ("2023-Q1", True),
        ("2023Q4", True),
        ("2023-H2", True),
        ("2023M04", True),
        ("2023-W53", True),
        ("2023-12", True),
        ("1699", False),
        ("2201", False),
        ("2023.5", False),
        ("12023", False),
    ],
)
def test_a_period_label_is_the_index_and_may_stay(text: str, *, kept: bool) -> None:
    found = recorder.leftovers(request(), as_json({"p": text}), as_json({"p": text}))
    assert found == ([] if kept else ["$.p"])


def test_a_type_change_counts_as_a_replacement() -> None:
    found = recorder.leftovers(request(), as_json({"v": 1}), as_json({"v": 1.0}))
    assert found == []


def test_csv_cells_kept_as_sent_are_found_by_place() -> None:
    original = b"date,close,name\n2026-12-18,101.25,Planted Holdings plc\n"
    changed = b"date,close,name\n2026-12-18,99.5,Planted Holdings plc\n"
    found = recorder.leftovers(request("csv"), original, changed)
    assert found == ["row 1 column 2"]


@pytest.mark.parametrize(
    ("expects", "original", "synthetic", "found"),
    [
        ("xml", b"<a>1</a>", b"<a>1</a>", ["the whole body"]),
        ("xml", b"<a>1</a>", b"<a>2</a>", []),
        ("json", b"not json", b"not json", ["$ (the body is not JSON)"]),
        ("csv", b"\xff\xfe", b"\xff\xfe", ["the whole body (not CSV)"]),
    ],
)
def test_other_bodies_must_change_as_a_whole(
    expects: str, original: bytes, synthetic: bytes, found: list[str]
) -> None:
    assert recorder.leftovers(request(expects), original, synthetic) == found
