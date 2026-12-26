# tests/providers/test_provider_openbb.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The openbb provider without OpenBB: ids, terms, and what a session may answer.

No test here loads OpenBB. Its session is a made-up transport that answers what
``data/transport/openbb.py`` answers; that module over the real core is tested in
``tests/integrations/test_openbb_bridge.py``.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

from pyeconomics import registry as models
from pyeconomics.core.provenance import LicenceClass, LlmUse
from pyeconomics.data import (
    CachePolicy,
    CredentialError,
    DataError,
    Query,
    RateLimitError,
    ResponseError,
    SeriesNotFoundError,
    Table,
    TransportError,
    catalog,
)
from pyeconomics.data.providers.openbb import (
    OPENBB_TERMS,
    SOURCES,
    OpenBB,
    Selection,
    parse_selection,
    series_terms,
)
from pyeconomics.data.transport.base import Response

if TYPE_CHECKING:
    from pyeconomics.data.credentials import KeyArgument
    from pyeconomics.data.providers.base import ProviderInfo
    from pyeconomics.data.transport.base import Request

pytestmark = pytest.mark.filterwarnings(r"ignore:.*\[terms_notice\]")

GUIDE = Path(__file__).resolve().parents[2] / "docs" / "data" / "openbb.md"
NOW = dt.datetime(2026, 12, 25, 12, tzinfo=dt.UTC)
SOFR = "federal_reserve:federal_reserve.ny.sofr"
SOFR_COLUMN = {"name": "rate", "measure": "percent", "multiply": "x100"}


class Answers:
    """Answers each request with the next of the given bodies, as a session does."""

    def __init__(self, *answers: tuple[int, Any]) -> None:
        self._answers = list(answers)
        self.asked: list[Request] = []

    def send(
        self, info: ProviderInfo, request: Request, *, key: KeyArgument = None
    ) -> Response:
        """Return the next answer; the provider passes no key at all."""
        del info
        assert key is None
        self.asked.append(request)
        status, body = self._answers.pop(0)
        return Response(status, json.dumps(body).encode(), NOW)


def table(**changes: Any) -> dict[str, Any]:
    """Return a session's answer with one column over two days."""
    return {
        "index": "date",
        "columns": [SOFR_COLUMN],
        "rows": [["2026-11-03", 0.0403], ["2026-11-02", 0.0402]],
        "left_out": [],
        "undated": 0,
        "warnings": 0,
        **changes,
    }


def fetch(answer: Any, *more: Any, series_id: str = SOFR, **window: Any) -> Table:
    """Fetch over made-up answers: a body alone is a 200."""
    answers = [a if isinstance(a, tuple) else (200, a) for a in (answer, *more)]
    found = OpenBB().fetch(
        Query(series=(series_id,), **window), transport=Answers(*answers)
    )
    assert isinstance(found, Table)
    return found


# --- the series id -----------------------------------------------------------------


def test_an_id_names_the_provider_the_command_and_its_parameters() -> None:
    assert parse_selection(SOFR) == Selection(
        "federal_reserve", "federal_reserve.ny.sofr", ()
    )
    assert parse_selection(
        "fmp:equity.price.historical:symbol=BRK-B,^GSPC:adjustment=splits_only"
    ).parameters == (("symbol", "BRK-B,^GSPC"), ("adjustment", "splits_only"))


@pytest.mark.parametrize(
    ("series_id", "words"),
    [
        ("federal_reserve", "an openbb id is"),
        ("federal_reserve:sofr", "an openbb id is"),
        ("Federal_Reserve:federal_reserve.ny.sofr", "an openbb id is"),
        ("federal_reserve:obb/fixedincome/rate", "an openbb id is"),
        ("federal_reserve:fixedincome.__class__.mro", "an openbb id is"),
        (f"{SOFR}:", "<name>=<value>"),
        (f"{SOFR}:symbol", "<name>=<value>"),
        (f"{SOFR}:symbol=", "<name>=<value>"),
        (f"{SOFR}:Symbol=A", "<name>=<value>"),
        (f"{SOFR}:symbol=https://example.org", "<name>=<value>"),
        (f"{SOFR}:symbol=A:symbol=B", "given once"),
        (f"{SOFR}:api_key=A", "never a credential"),
        (f"{SOFR}:token=A", "never a credential"),
        (f"{SOFR}:start_date=2026-01-01", "the window comes from start and end"),
        (f"{SOFR}:provider=fmp", "the window comes from start and end"),
        (f"{SOFR}:chart=true", "the window comes from start and end"),
        (SOFR + "".join(f":{name}=1" for name in "abcdefghijklmnopq"), "at most 16"),
    ],
)
def test_an_id_that_is_not_one_is_refused_before_any_request(
    series_id: str, words: str
) -> None:
    asked = Answers()
    with pytest.raises(DataError, match=words):
        OpenBB().fetch(Query(series=(series_id,)), transport=asked)
    assert asked.asked == []


def test_one_command_is_read_at_a_time() -> None:
    with pytest.raises(DataError, match="one OpenBB command at a time"):
        OpenBB().fetch(Query(series=(SOFR, SOFR + ":a=1")), transport=Answers())


# --- the class table ---------------------------------------------------------------


def _rows_of_the_guide() -> dict[str, tuple[str, str, str]]:
    """Read the guide's table: an OpenBB provider, its terms, class and llm_use."""
    row = re.compile(r"^\| `(\w+)` \| (.+?) \| `([\w-]+)` \| `(\w+)` \|$", re.MULTILINE)
    text = GUIDE.read_text(encoding="utf-8")
    return {name: (whose, *rest) for name, whose, *rest in row.findall(text)}


def test_the_guide_lists_the_class_table_as_it_is() -> None:
    assert _rows_of_the_guide() == {
        name: (source.info.name, source.licence.value, source.llm_use.value)
        for name, source in SOURCES.items()
    }


@pytest.mark.parametrize("name", sorted(SOURCES))
def test_a_listed_source_is_never_looser_than_its_own_provider(name: str) -> None:
    source, terms = SOURCES[name], series_terms(name)
    own = source.info.terms
    # As the source declares, or stricter where OpenBB drops a series' own mark.
    if (terms.licence, terms.llm_use) != (own.licence, own.llm_use):
        assert (terms.licence, terms.llm_use) == (
            LicenceClass.LIBRARY_ONLY,
            LlmUse.UNCLEAR,
        )
    assert terms.attribution.startswith(own.attribution)
    if own.notice is not None and name != "oecd":  # the OECD's is worded for OpenBB
        assert terms.notice is not None
        assert own.notice in terms.notice
    # The bridge's own page and day, and never a stored series (ADR-0011).
    assert (terms.terms_url, terms.checked, terms.cache) == (
        OPENBB_TERMS.terms_url,
        OPENBB_TERMS.checked,
        CachePolicy.FORBIDDEN,
    )


def test_an_unlisted_source_is_byok_and_unclear() -> None:
    for name in ("federal_reserve", "fmp", "a_source_nobody_wrote_yet"):
        terms = series_terms(name)
        assert (terms.licence, terms.llm_use, terms.cache) == (
            LicenceClass.BYOK,
            LlmUse.UNCLEAR,
            CachePolicy.FORBIDDEN,
        )
        assert name in terms.attribution


def test_the_bridge_joins_no_concept_and_no_binding() -> None:
    concepts = [catalog.get(concept_id) for concept_id in catalog.ids()]
    assert concepts
    assert not [
        concept.id
        for concept in concepts
        for candidate in concept.candidates
        if getattr(candidate, "provider", None) == "openbb"  # a Derived has none
    ]
    bound = [b for m in models.ids() for b in models.get(m).spec.bindings]
    assert bound
    assert not [b for b in bound if b.concept.startswith("openbb")]


# --- the table ---------------------------------------------------------------------


def test_the_rows_are_put_in_order_and_cut_to_the_window() -> None:
    found = fetch(table(), start=dt.date(2026, 11, 3))
    assert (found.index, found.data) == ((dt.date(2026, 11, 3),), ((0.0403,),))
    assert fetch(table()).index == (dt.date(2026, 11, 2), dt.date(2026, 11, 3))


@pytest.mark.parametrize(
    ("column", "value", "text", "scale"),
    [
        ({"measure": "percent", "multiply": "x100"}, 0.5, "Percent, held", 1.0),
        ({"measure": "percent", "multiply": None}, 0.005, "Percent, held", 1.0),
        ({"measure": "percent"}, 0.005, "Percent, held", 1.0),
        ({"measure": "currency", "multiply": "x1e+09"}, 0.5, "currency", 1e9),
        ({"measure": "currency", "multiply": "x7"}, 0.5, "currency, times 7", 1.0),
        ({"measure": "basis_points"}, 0.5, "basis points", 1.0),
        ({"measure": None}, 0.5, "Not stated by OpenBB", 1.0),
    ],
)
def test_a_unit_is_what_openbb_declares(
    column: dict[str, Any], value: float, text: str, scale: float
) -> None:
    found = fetch(table(columns=[{"name": "v", **column}], rows=[["2026-11-02", 0.5]]))
    assert found.data == ((value,),)
    assert found.columns[0].unit.text.startswith(text)
    assert found.columns[0].unit.scale == scale


def test_a_long_list_of_columns_left_out_is_cut_short() -> None:
    names = [f"text_{n}" for n in range(30)]
    (note,) = [
        note
        for note in fetch(table(left_out=names)).meta.notes
        if note.startswith("columns_left_out")
    ]
    assert note.endswith("text_23 and 6 more")


@pytest.mark.parametrize(
    ("changes", "error", "words"),
    [
        ({"index": None}, DataError, "no date or period_ending"),
        ({"rows": [["2026-11-02", 1.0], ["2026-11-02", 2.0]]}, DataError, "more than"),
        ({"rows": [["2026-11-02"]]}, ResponseError, "does not match its columns"),
        ({"rows": ["2026-11-02"]}, ResponseError, "does not match its columns"),
        ({"rows": [["yesterday", 1.0]]}, ResponseError, "without its date"),
        ({"rows": [[None, 1.0]]}, ResponseError, "without its date"),
        ({"rows": [["2026-11-02", "n/a"]]}, ResponseError, "number"),
        ({"columns": [{**SOFR_COLUMN, "multiply": "xx"}]}, ResponseError, "multiplier"),
        ({"columns": None}, ResponseError, "columns"),
    ],
)
def test_a_malformed_answer_is_an_error_and_not_a_guess(
    changes: dict[str, Any], error: type[DataError], words: str
) -> None:
    with pytest.raises(error, match=words):
        fetch(table(**changes))


# --- failures ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("status", "told", "error", "words"),
    [
        (404, {"error": "provider"}, DataError, "no provider federal_reserve"),
        (404, {"error": "command"}, SeriesNotFoundError, "federal_reserve"),
        (422, {"error": "parameters", "names": ["colour"]}, DataError, "colour"),
        (422, {"error": "parameters", "names": []}, DataError, "refuses the window"),
        (
            422,
            {"error": "missing_parameters", "names": ["symbol"]},
            DataError,
            "symbol",
        ),
        (422, {"error": "shape"}, DataError, "does not answer rows"),
        (401, {"error": "credential"}, CredentialError, "never reads"),
        (429, {"error": "rate_limited"}, RateLimitError, "rate limiting"),
        (503, {"error": "unreachable"}, TransportError, "could not reach"),
        (502, {"error": "failed"}, ResponseError, "run it in OpenBB"),
        (502, ["not an object"], DataError, "502"),
    ],
)
def test_each_failure_has_its_class(
    status: int, told: object, error: type[DataError], words: str
) -> None:
    with pytest.raises(error, match=words):
        fetch((status, told))


def test_a_name_that_is_not_plain_is_not_repeated() -> None:
    told = {"error": "parameters", "names": ["colour", "said by the source", 7]}
    with pytest.raises(DataError, match="refuses colour: ") as caught:
        fetch((422, told))
    assert "said by" not in str(caught.value)


def test_a_window_with_no_rows_is_told_from_a_symbol_that_is_not_there() -> None:
    window: dict[str, Any] = {
        "start": dt.date(1900, 1, 1),
        "end": dt.date(1900, 1, 10),
    }
    no_rows = (404, {"error": "no_rows", "names": []})
    found = fetch(no_rows, table(), **window)
    assert found.index == ()
    with pytest.raises(SeriesNotFoundError):
        fetch(no_rows, no_rows, **window)
    # Without a window there is nothing to tell apart, and one request.
    with pytest.raises(SeriesNotFoundError):
        fetch(no_rows)
