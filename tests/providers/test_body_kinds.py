# tests/providers/test_body_kinds.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""A request's body kind, and the base class's check of it (issues #163 and #430).

``unexpected_body`` reads a successful answer's first bytes and content type
and says when it is not the kind of body the request expects: a maintenance
page, or a file of another type. ``DataProvider`` raises ``TransportError``
(``upstream-unavailable``) on it before any parse hook runs, after
``classify_error`` has had its say, and quotes no byte of the body. The
contract suite (``check_body_kinds``) runs the same check over every provider;
these tests hold each kind's rule on its own.
"""

from __future__ import annotations

import gzip
from typing import TYPE_CHECKING, Final

import pytest
from stubs import HOST, NOW, Scripted, Stub

from pyeconomics.core.errors import InputError
from pyeconomics.data import RateLimitError, ResponseError, TransportError
from pyeconomics.data.transport.base import (
    BODY_KINDS,
    SNIFF_BYTES,
    Request,
    Response,
    unexpected_body,
)
from pyeconomics.surfaces.problems import problem_for

if TYPE_CHECKING:
    from collections.abc import Sequence

_ZIP: Final = b"PK\x03\x04" + bytes(26)
_OLE2: Final = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + bytes(24)
_PAGE: Final = b"<!DOCTYPE html><html><title>Site Maintenance</title></html>"
#: A body each kind accepts.
GOOD: Final = {
    "json": b' \n{"observations": []}',
    "csv": b"\xef\xbb\xbfdate,value\n2026-01-31,1.5\n",
    "zip": _ZIP,
    "xlsx": _ZIP,
    "xls": _OLE2,
    "xml": b'<?xml version="1.0"?>\n<feed xmlns="http://www.w3.org/2005/Atom"/>',
    "html": _PAGE,
    "text": b"2026-01-31 release\n",
}
#: A body of another type, for each kind.
BAD: Final = {
    "json": b"date,value\n2026-01-31,1.5\n",
    "csv": _ZIP,
    "zip": b"date,value\n",
    "xlsx": _OLE2,
    "xls": _ZIP,
    "xml": b'{"data": []}',
    "html": b"%PDF-1.7\n",
    "text": _OLE2,
}


def test_every_kind_has_a_good_and_a_bad_sample() -> None:
    assert set(GOOD) == set(BAD) == set(BODY_KINDS)


@pytest.mark.parametrize("kind", BODY_KINDS)
def test_a_body_of_the_kind_passes(kind: str) -> None:
    assert unexpected_body(kind, GOOD[kind]) is None


@pytest.mark.parametrize("kind", BODY_KINDS)
def test_a_body_of_another_type_is_named_by_its_kind(kind: str) -> None:
    found = unexpected_body(kind, BAD[kind])
    assert found is not None
    assert found.startswith("a body that is not ")


@pytest.mark.parametrize("kind", [k for k in BODY_KINDS if k != "html"])
@pytest.mark.parametrize(
    "page",
    [
        _PAGE,
        b"\xef\xbb\xbf\r\n  <!doctype HTML>\n<html lang=en>",
        b'<?xml version="1.0"?>\n<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0//EN">',
        b"<!-- served by the edge -->\n<HTML><body>Down for maintenance</body>",
    ],
)
def test_a_maintenance_page_is_an_html_page_wherever_data_belongs(
    kind: str, page: bytes
) -> None:
    assert unexpected_body(kind, page) == "an HTML page"


@pytest.mark.parametrize("kind", ["json", "csv", "text", "zip", "xlsx", "xls"])
def test_a_page_served_as_html_that_starts_with_a_tag_is_html(kind: str) -> None:
    body = b"<p>We will be back soon.</p>"
    assert unexpected_body(kind, body, "text/html; charset=utf-8") == "an HTML page"


def test_xml_served_with_the_wrong_media_type_is_still_xml() -> None:
    # Markup kinds trust the bytes: an Atom feed labelled text/html is a feed.
    assert unexpected_body("xml", GOOD["xml"], "text/html") is None


@pytest.mark.parametrize("kind", BODY_KINDS)
@pytest.mark.parametrize("body", [b"", b" \r\n\t", b"\xef\xbb\xbf"])
def test_an_empty_body_is_left_to_the_provider(kind: str, body: bytes) -> None:
    # The ECB answers a window with no observation with an empty 200.
    assert unexpected_body(kind, body) is None


def test_a_text_kind_looks_inside_a_gzip_stream() -> None:
    # Eurostat sends its SDMX structures gzipped, labelled XML, with no
    # Content-Encoding: the first bytes it inflates to decide.
    assert unexpected_body("xml", gzip.compress(GOOD["xml"])) is None
    assert unexpected_body("csv", gzip.compress(GOOD["csv"])) is None
    assert unexpected_body("xml", gzip.compress(_PAGE)) == "an HTML page"
    assert unexpected_body("json", gzip.compress(BAD["json"])) == (
        "a body that is not JSON"
    )
    assert unexpected_body("xml", b"\x1f\x8b" + bytes(30)) == "a body that is not XML"
    # A binary kind is never a gzip stream.
    zipped = gzip.compress(_ZIP)
    assert unexpected_body("zip", zipped) == "a body that is not a zip archive"


def test_only_the_first_bytes_are_read() -> None:
    late = b"a" * SNIFF_BYTES + b"\x00<!DOCTYPE html>"
    assert unexpected_body("csv", late) is None
    assert unexpected_body("csv", b"a\x00" + late) == "a body that is not CSV"


def test_a_request_names_only_a_known_kind() -> None:
    assert Request(host=HOST, path="/v1/x", expects="csv").expects == "csv"
    assert Request(host=HOST, path="/v1/x").expects is None
    with pytest.raises(InputError, match="expects one of"):
        Request(host=HOST, path="/v1/x", expects="parquet")


def _stub(kind: str | None) -> Stub:
    provider = Stub()
    provider.requests = (Request(host=HOST, path="/v1/x", series="S", expects=kind),)

    def never(*_args: object) -> object:
        msg = "parse ran on a body of the wrong kind"
        raise AssertionError(msg)

    provider.parsed = never
    return provider


def test_the_base_class_refuses_a_page_before_any_parse_as_an_outage() -> None:
    transport = Scripted(Response(200, _PAGE, NOW, (("content-type", "text/html"),)))
    with pytest.raises(TransportError) as caught:
        _stub("json").fetch({"series": ["S"]}, transport=transport)
    message = str(caught.value)
    assert "an HTML page where it serves JSON" in message
    assert "Site Maintenance" not in message
    assert problem_for(caught.value).slug == "upstream-unavailable"


def test_a_file_of_another_type_is_an_outage_too() -> None:
    # Penn World Table's host sent GitHub's runners something other than its
    # workbook in four of five live runs (#430).
    transport = Scripted(Response(200, b"date,value\n", NOW))
    with pytest.raises(TransportError, match="not an XLSX workbook"):
        _stub("xlsx").fetch({"series": ["S"]}, transport=transport)


def test_classify_error_sees_an_unexpected_body_first() -> None:
    provider = _stub("csv")

    def quota(_request: Request, response: Response) -> object:
        assert response.ok
        return RateLimitError("quota used up", provider="stub")

    provider.classify = quota
    with pytest.raises(RateLimitError, match="quota"):
        provider.fetch({"series": ["S"]}, transport=Scripted(Response(200, _PAGE, NOW)))


def test_a_request_that_names_no_kind_is_not_checked() -> None:
    provider = _stub(None)

    def parsed(*_args: object) -> object:
        msg = "parsed"
        raise ResponseError(msg, provider="stub")

    provider.parsed = parsed
    with pytest.raises(ResponseError, match="parsed"):
        provider.fetch({"series": ["S"]}, transport=Scripted(Response(200, _PAGE, NOW)))


def test_a_body_of_the_kind_reaches_parse() -> None:
    provider = _stub("json")
    seen: list[bytes] = []

    def record(responses: Sequence[Response], _query: object) -> object:
        seen.extend(r.body for r in responses)
        msg = "stop here"
        raise ResponseError(msg, provider="stub")

    provider.parsed = record
    with pytest.raises(ResponseError, match="stop here"):
        provider.fetch({"series": ["S"]}, transport=Scripted(Response(200, b"{}", NOW)))
    assert seen == [b"{}"]
