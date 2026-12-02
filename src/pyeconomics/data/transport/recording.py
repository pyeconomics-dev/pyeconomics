# src/pyeconomics/data/transport/recording.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""Trim genuine provider responses for the deliberate local cassette recorder.

No fetch calls this module. Spreadsheet writers are imported only here; xlwt
is a development dependency used solely to preserve the upstream XLS format.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from dataclasses import replace
from io import BytesIO
from typing import TYPE_CHECKING, Any
from zipfile import ZIP_DEFLATED, ZipFile

from pyeconomics.data.transport.files import archive

if TYPE_CHECKING:
    from pyeconomics.data.providers.base import Query
    from pyeconomics.data.transport.base import Request, Response


def _keep(day: str, query: Query) -> bool:
    return (query.start is None or day >= query.start.isoformat()) and (
        query.end is None or day <= query.end.isoformat()
    )


def _or_last[T](kept: list[T], every: list[T]) -> list[T]:
    """Return the rows a window kept, or the last row when it kept none.

    A recording of a window with no observation (an ``empty_window`` case) then
    still shows a series that exists, with its one row outside the window, so a
    replay answers an empty frame and not a missing series (issue #131).
    """
    return kept or every[-1:]


_ATOM_ENTRY = re.compile(rb"<entry>[\s\S]*?</entry>\s*")
_ATOM_DAY = re.compile(rb"<d:NEW_DATE[^>]*>([0-9]{4}-[0-9]{2}-[0-9]{2})")


def _atom(body: bytes, query: Query) -> bytes:
    """Keep a Treasury archive's feed header and its last entries in the window.

    A year's archive (issue #446) is far over a cassette's size, so its
    ``<entry>`` elements outside the query's window are left out, and of the
    rest the last 24 are kept, as they stand in the file.
    """
    entries = list(_ATOM_ENTRY.finditer(body))
    if not entries:
        return body
    kept = [
        match.group(0)
        for match in entries
        if (day := _ATOM_DAY.search(match.group(0))) is not None
        and _keep(day.group(1).decode("ascii"), query)
    ]
    kept = _or_last(kept, [match.group(0) for match in entries])
    head = body[: entries[0].start()]
    tail = body[entries[-1].end() :]
    return head + b"".join(kept[-min(query.max_observations, 24) :]) + tail


def _json(provider: str, body: bytes, query: Query) -> bytes:
    from pyeconomics.core import _fields  # noqa: PLC0415

    data: Any = _fields.load_json(body)
    limit = min(query.max_observations, 24)
    if provider == "sec_edgar":
        data = _edgar(data, query, limit)
    elif provider == "nyfed":
        if "refRates" in data:
            data["refRates"] = data["refRates"][:limit]
        elif "soma" in data:
            data["soma"]["summary"] = data["soma"]["summary"][-limit:]
        else:
            for root in ("repo", "reverseRepo"):
                if root in data:
                    data[root]["operations"] = data[root]["operations"][:limit]
    return json.dumps(data, separators=(",", ":")).encode("utf-8")


def _edgar(data: Any, query: Query, limit: int) -> Any:  # noqa: ANN401 - JSON
    """Keep the columns and facts the query reads, and no company details."""
    parts = query.series[0].split(":")
    if parts[0] == "submissions":
        recent = data["filings"]["recent"]
        kept = [i for i, day in enumerate(recent["filingDate"]) if _keep(day, query)][
            :limit
        ]
        columns = ("accessionNumber", "form", "filingDate", "reportDate")
        return {
            "cik": data["cik"],
            "filings": {"recent": {n: [recent[n][i] for i in kept] for n in columns}},
        }
    if parts[0] == "frame":
        company = int(parts[5])
        data["data"] = [row for row in data["data"] if row["cik"] == company]
        return data
    if parts[0] == "facts":
        concept = data["facts"][parts[2]][parts[3]]
        data["facts"] = {parts[2]: {parts[3]: concept}}
    else:
        concept = data
    unit = parts[4]
    every = [row for row in concept["units"][unit] if "frame" in row]
    framed = _or_last([row for row in every if _keep(row["end"], query)], every)
    concept["units"] = {unit: framed[-limit:]}
    return data


def _h15(body: bytes, query: Query) -> bytes:
    from defusedxml.ElementTree import fromstring, tostring  # noqa: PLC0415

    files = archive(body, "fed_board")
    root = fromstring(files["H15_data.xml"], forbid_dtd=True)
    wanted = {n[4:] for n in query.series}
    for parent in root.iter():
        for child in list(parent):
            if "SERIES_NAME" not in child.attrib:
                continue
            if child.attrib["SERIES_NAME"] not in wanted:
                parent.remove(child)
                continue
            observations = [o for o in child if "TIME_PERIOD" in o.attrib]
            kept = [o for o in observations if _keep(o.attrib["TIME_PERIOD"], query)][
                -min(24, query.max_observations) :
            ]
            for obs in observations:
                if obs not in kept:
                    child.remove(obs)
    output = BytesIO()
    with ZipFile(output, "w", ZIP_DEFLATED) as zipped:
        zipped.writestr("H15_data.xml", tostring(root))
    return output.getvalue()


def _xlsx(body: bytes, query: Query) -> bytes:
    from pyeconomics.data.transport.files import spreadsheet, workbook  # noqa: PLC0415

    name, _, vintage = query.series[0].partition(":")
    sheet = vintage or (
        "Forecasts By Quarter"
        if name == "nowcast"
        else "data"
        if name == "lw"
        else "HLW Estimates"
    )
    rows = spreadsheet(body, sheet, "nyfed")
    prefix = [row for row in rows if row and not isinstance(row[0], dt.datetime)]
    dated = [
        row
        for row in rows
        if row
        and isinstance(row[0], dt.datetime)
        and _keep(row[0].date().isoformat(), query)
    ]
    return workbook(
        {sheet: tuple(prefix[:6] + dated[-min(24, query.max_observations) :])}
    )


def _xls(body: bytes, query: Query) -> bytes:
    import xlrd  # noqa: PLC0415
    import xlwt  # noqa: PLC0415 - recorder-only development dependency

    source = xlrd.open_workbook(file_contents=body, on_demand=True)
    output = xlwt.Workbook()
    try:
        sheet = source.sheet_by_name("ACM Daily")
        target = output.add_sheet(sheet.name)
        rows = [sheet.row_values(0)] + [
            sheet.row_values(i)
            for i in range(
                max(1, sheet.nrows - min(24, query.max_observations)), sheet.nrows
            )
        ]
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                target.write(i, j, value)
        stream = BytesIO()
        output.save(stream)
        return stream.getvalue()
    finally:
        source.release_resources()


def _fed_board(body: bytes, query: Query) -> bytes:
    """Trim one of the Board's own formats: H.15, GSW, the target range or a SEP."""
    series = query.series[0]
    if series.startswith("h15:"):
        return _h15(body, query)
    if series == "gsw":
        lines = body.decode("utf-8-sig").splitlines()
        start = next(
            i for i, line in enumerate(lines) if line.startswith("Date,BETA0,")
        )
        every = [line for line in lines[start + 1 :] if line]
        rows = _or_last(
            [line for line in every if _keep(line.split(",", 1)[0], query)], every
        )
        return (
            "\n".join(lines[: start + 1] + rows[-min(24, query.max_observations) :])
            + "\n"
        ).encode()
    if series == "target_range":
        text = body.decode("utf-8")
        chunks = re.findall(r"(<h4>([0-9]{4})</h4>[\s\S]*?</table>)", text)
        return "".join(
            chunk
            for chunk, year in chunks
            if (query.start is None or int(year) >= query.start.year)
            and (query.end is None or int(year) <= query.end.year)
        ).encode()
    if series.startswith("sep:"):
        text = body.decode("utf-8")
        match = re.search(
            r'<table\b[^>]*(?:aria-labelledby="xt1\s|id="table1")[\s\S]+?</table>', text
        )
        if match:
            return match.group(0).encode()
        return body
    return (
        _json("fed_board", body, query)
        if body.lstrip().startswith((b"{", b"["))
        else body
    )


def trim_response(
    provider: str, request: Request, response: Response, query: Query
) -> Response:
    """Keep the real format and observations, bounded by the recording query."""
    del request  # the query selects the trimmed dataset, not the request path
    if not response.ok:
        return replace(response, body=response.body[:1024])
    body = response.body
    if provider == "fed_board":
        body = _fed_board(body, query)
    elif provider == "treasury" and body.lstrip().startswith(b"<?xml"):
        body = _atom(body, query)
    elif provider == "nyfed" and body.startswith(b"PK"):
        body = _xlsx(body, query)
    elif provider == "nyfed" and query.series[0] == "acm":
        body = _xls(body, query)
    elif body.lstrip().startswith((b"{", b"[")):
        body = _json(provider, body, query)
    return replace(response, body=body)
