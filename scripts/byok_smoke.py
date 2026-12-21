# scripts/byok_smoke.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Run a paid provider's live cases with your own keys, printing no value.

An owner tool (ADR-0014 decision 9). Usage, from the repository root, with your
keys in the key chain::

    uv run --no-config python scripts/byok_smoke.py <provider> [<case> ...]

For a ``byok`` or ``premium-local`` provider, each case it declares
(``DataProvider.cases``; all by default) runs live through the provider's own
transport, inside ``cache.bypass()`` so nothing is stored, and prints one line:

    <case>  pass|fail  rows=<n>  columns=<names>  types=<names>  warnings=<codes>

or, for a case that raised, ``problem=<slug>``. It never prints an observed
value, a series' name or description, a response body, a key or a URL: only the
row count, the column names, the kinds of value they hold, warning codes and
the problem slug. A case declaring ``invalid_key`` sends random made-up keys,
one per part; one declaring ``simulate`` is skipped, because a rate limit or an
outage is never provoked on purpose.

It is a script, never a test: it refuses to run under pytest, and its tests pass
a scripted transport. Exit status: 0 when every case passed, 1 when one failed,
2 when the script refuses to run.
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import secrets
import sys
import warnings
from typing import TYPE_CHECKING, Final

from pydantic import BaseModel

from pyeconomics.data import (
    DataError,
    LicenceClass,
    Records,
    Series,
    SeriesMeta,
    Table,
    cache,
    registry,
)
from pyeconomics.surfaces.problems import problem_for

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from pyeconomics.data import DataProvider
    from pyeconomics.data.credentials import KeyArgument
    from pyeconomics.data.providers.base import Case
    from pyeconomics.data.transport.base import Transport

__all__ = ["PAID", "Outcome", "main", "run_case", "shape"]

#: The licence classes this tool runs: the paid sources.
PAID: Final = frozenset({LicenceClass.BYOK, LicenceClass.PREMIUM_LOCAL})


@dataclasses.dataclass(frozen=True, kw_only=True)
class Outcome:
    """What one case printed: never a value."""

    name: str
    passed: bool
    rows: int | None = None
    columns: tuple[str, ...] = ()
    types: tuple[str, ...] = ()
    problem: str | None = None
    warnings: tuple[str, ...] = ()

    def line(self) -> str:
        """Return the case's line, tab-separated."""
        fields = [self.name, "pass" if self.passed else "fail"]
        if self.rows is not None:
            fields += [
                f"rows={self.rows}",
                f"columns={','.join(self.columns)}",
                f"types={','.join(self.types)}",
            ]
        if self.problem is not None:
            fields.append(f"problem={self.problem}")
        if self.warnings:
            fields.append(f"warnings={','.join(self.warnings)}")
        return "\t".join(fields)


def _kind(value: object) -> str:
    """Name the kind of a value: never the value itself."""
    if value is None:
        return "null"
    if isinstance(value, dt.datetime):
        return "datetime"
    if isinstance(value, dt.date):
        return "date"
    return type(value).__name__


def _kinds(values: Iterable[object]) -> tuple[str, ...]:
    return tuple(sorted({_kind(value) for value in values}))


def _fields(item: object) -> dict[str, object]:
    """Return a record's fields by name."""
    if isinstance(item, BaseModel):
        return dict(item)
    if dataclasses.is_dataclass(item) and not isinstance(item, type):
        return {
            field.name: getattr(item, field.name) for field in dataclasses.fields(item)
        }
    return {"value": item}


def shape(result: object) -> tuple[int, tuple[str, ...], tuple[str, ...]]:
    """Return a case's row count, column names and the kinds of value they hold."""
    if isinstance(result, Series):
        kinds = _kinds((*result.index[:1], *result.values))
        return len(result.index), ("date", "value"), kinds
    if isinstance(result, Table):
        names = ("date", *(column.name for column in result.columns))
        values = (value for column in result.data for value in column)
        return len(result.index), names, _kinds((*result.index[:1], *values))
    rows: Sequence[object]
    if isinstance(result, Records):
        rows = result.rows
    elif isinstance(result, SeriesMeta):
        rows = (result,)
    elif isinstance(result, tuple):
        rows = result
    else:
        rows = (result,)
    found = [_fields(row) for row in rows]
    names = tuple(sorted({name for fields in found for name in fields}))
    return len(rows), names, _kinds(v for fields in found for v in fields.values())


def _made_up_key(provider: DataProvider) -> KeyArgument:
    """Random keys no account holds: one per part of a credential in parts."""
    names = provider.info.auth.part_names
    if names == (None,):
        return secrets.token_hex(16)
    return {str(name): secrets.token_hex(16) for name in names}


def run_case(
    provider: DataProvider, case: Case, transport: Transport | None
) -> Outcome:
    """Run one case and return its outcome: counts, names and kinds only."""
    key = _made_up_key(provider) if case.invalid_key else None
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            with cache.bypass():  # a smoke reaches the source, never the cache
                result = provider.run_case(case, key=key, transport=transport)
        except Exception as error:  # noqa: BLE001 - every failure is reported
            expected = case.expect is not None and isinstance(error, case.expect)
            slug = problem_for(error).slug
            codes = _codes(caught)
            return Outcome(
                name=case.name, passed=expected, problem=slug, warnings=codes
            )
    codes = _codes(caught)
    rows, columns, types = shape(result)
    missed = None if case.expect is None else f"expected-{case.expect.__name__}"
    return Outcome(
        name=case.name,
        passed=missed is None,
        rows=rows,
        columns=columns,
        types=types,
        problem=missed,
        warnings=codes,
    )


def _codes(caught: Sequence[warnings.WarningMessage]) -> tuple[str, ...]:
    """Each warning's code, or its class's name: never its message."""
    return tuple(
        dict.fromkeys(
            str(getattr(item.message, "code", type(item.message).__name__))
            for item in caught
        )
    )


def _parse(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("provider", help="a registered byok or premium-local provider")
    parser.add_argument("cases", nargs="*", help="case names; all of them by default")
    return parser.parse_args(argv)


def main(
    argv: Sequence[str] | None = None, *, transport: Transport | None = None
) -> int:
    """Run the named cases (all by default); return the exit status.

    ``transport`` replaces the provider's own, for the script's tests.
    """
    args = _parse(argv)
    if "pytest" in sys.modules and transport is None:
        sys.stderr.write(
            "byok_smoke: a live smoke is the owner's act, never part of a test run\n"
        )
        return 2
    try:
        provider = registry.get(args.provider)
    except DataError as error:
        sys.stderr.write(f"byok_smoke: {problem_for(error).slug}: {args.provider}\n")
        return 2
    licence = provider.info.terms.licence
    if licence not in PAID:
        sys.stderr.write(
            f"byok_smoke: {provider.info.id} is {licence.value}, not byok or "
            "premium-local; the live contract suite checks it\n"
        )
        return 2
    cases = {case.name: case for case in provider.cases}
    unknown = sorted(set(args.cases) - set(cases))
    if unknown:
        sys.stderr.write(
            f"byok_smoke: {provider.info.id} has no case {', '.join(unknown)}\n"
        )
        return 2
    chosen = (
        [cases[name] for name in args.cases] if args.cases else list(cases.values())
    )
    failed = 0
    for case in chosen:
        if case.simulate is not None:
            sys.stdout.write(f"{case.name}\tskip\tsimulated {case.simulate}\n")
            continue
        outcome = run_case(provider, case, transport)
        failed += not outcome.passed
        sys.stdout.write(f"{outcome.line()}\n")
    return 1 if failed else 0


if __name__ == "__main__":  # pragma: no cover - exercised through main()
    raise SystemExit(main())
