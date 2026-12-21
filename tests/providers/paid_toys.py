# tests/providers/paid_toys.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Two toy paid providers, for the tests of the bring-your-own-key framework.

They are tests only and never ship. Both talk to invented APIs on reserved
``example.org`` hosts; their numbers are made up.

- ``toy_byok``: a ``byok`` JSON source whose credential comes in two parts, a key
  id and a secret, each in its own header, each with the vendor's own variable
  as an alias (ADR-0014 decisions 3 and 4). It lists two plans, the free tier
  first: ``free`` (10 calls a day, 100 a month, 3 symbols a month, no storage,
  no models) and ``pro`` (storage and models allowed).
- ``toy_premium``: a ``premium-local`` source with one header key and one plan
  of 5 calls a day, whose overrun is refused (decision 6).

Both answer ``GET /v1/series/<id>`` with ``{"name": ..., "observations":
[{"date": "YYYY-MM-DD", "value": <number>}]}``; :func:`body` builds one, so a
test can plant values in it. An unknown series is HTTP 404, a refused key 401.
"""

from __future__ import annotations

import datetime as dt
import json
from typing import TYPE_CHECKING, Any, Final

from pyeconomics.core import UnitKind
from pyeconomics.data import (
    Authentication,
    CachePolicy,
    Capability,
    Case,
    DataProvider,
    DateConvention,
    KeyPart,
    KeyPlacement,
    KeySlot,
    LicenceClass,
    LlmUse,
    ObservationFrequency,
    Plan,
    ProviderInfo,
    Query,
    RateLimit,
    ResponseError,
    SeasonalAdjustment,
    Series,
    SeriesMeta,
    SeriesNotFoundError,
    Terms,
    UnitRecord,
)
from pyeconomics.data.errors import CredentialError
from pyeconomics.data.transport.base import Request, Response, request_path
from pyeconomics.data.transport.cassette import synthetic_value

if TYPE_CHECKING:
    from collections.abc import Sequence

    from pyeconomics.data import DataError

__all__ = [
    "BYOK_HOST",
    "PREMIUM_HOST",
    "ToyByok",
    "ToyPremium",
    "body",
]

BYOK_HOST: Final = "api.toybyok.example.org"
PREMIUM_HOST: Final = "api.toypremium.example.org"

TOY_BYOK_TERMS: Final = Terms(
    licence=LicenceClass.BYOK,
    terms_url="https://www.toybyok.example.org/terms",
    checked=dt.date(2026, 12, 1),
    attribution="Source: Toy Paid Data (a test fixture with invented numbers).",
    llm_use=LlmUse.FORBIDDEN,
    cache=CachePolicy.ALLOWED,
)
TOY_PREMIUM_TERMS: Final = Terms(
    licence=LicenceClass.PREMIUM_LOCAL,
    terms_url="https://www.toypremium.example.org/terms",
    checked=dt.date(2026, 12, 1),
    attribution="Source: Toy Terminal (a test fixture with invented numbers).",
    llm_use=LlmUse.FORBIDDEN,
    cache=CachePolicy.ALLOWED,
)
KEY_ID: Final = KeyPart(
    name="key_id",
    slot=KeySlot(KeyPlacement.HEADER, "X-Toy-Key-Id"),
    aliases=("TOYVENDOR_KEY_ID",),
)
SECRET: Final = KeyPart(
    name="secret",
    slot=KeySlot(KeyPlacement.HEADER, "X-Toy-Secret"),
    aliases=("TOYVENDOR_SECRET",),
)
FREE: Final = Plan(name="free", per_day=10, per_month=100, symbols_per_month=3)
PRO: Final = Plan(
    name="pro", per_minute=60, per_day=1000, storage=True, processing=True, models=True
)
TERMINAL: Final = Plan(name="terminal", per_day=5, per_month=50)

_CASES: Final = (
    Case(
        name="fetch_ok",
        operation=Capability.FETCH,
        argument=Query(series=("TOYA",), max_observations=24),
    ),
    Case(
        name="error_unauthorized",
        operation=Capability.FETCH,
        argument=Query(series=("TOYA",), max_observations=24),
        expect=CredentialError,
        invalid_key=True,
    ),
    Case(
        name="error_not_found",
        operation=Capability.FETCH,
        argument=Query(series=("NOSUCH",), max_observations=24),
        expect=SeriesNotFoundError,
    ),
)


def body(
    name: str = "A toy series",
    values: Sequence[float] = (1.5, 2.5, 3.5),
    *,
    start: dt.date = dt.date(2025, 1, 31),
) -> bytes:
    """Return a source's answer: monthly observations from ``start``."""
    days = []
    year, month = start.year, start.month
    for _ in values:
        following = dt.date(year + month // 12, month % 12 + 1, 1)
        days.append(following - dt.timedelta(days=1))
        year, month = following.year, following.month
    return json.dumps(
        {
            "name": name,
            "observations": [
                {"date": day.isoformat(), "value": value}
                for day, value in zip(days, values, strict=True)
            ],
        },
        separators=(",", ":"),
    ).encode()


class _Toy(DataProvider):
    """The shared hooks: one request per series, one monthly series back."""

    host: str = BYOK_HOST
    cases = _CASES

    def build_requests(self, query: Query) -> Sequence[Request]:
        return tuple(
            Request(
                host=self.host,
                expects="json",
                path=request_path("v1", "series", series),
                params=(("limit", str(query.max_observations)),),
                series=series,
            )
            for series in query.series
        )

    def parse(self, responses: Sequence[Response], query: Query) -> Series:
        provider = self.info.id
        payload: Any = responses[0].json(provider=provider)
        if not isinstance(payload, dict) or not isinstance(
            payload.get("observations"), list
        ):
            msg = f"{provider} sent no observations"
            raise ResponseError(msg, provider=provider)
        index = tuple(
            dt.date.fromisoformat(row["date"]) for row in payload["observations"]
        )
        values = tuple(float(row["value"]) for row in payload["observations"])
        meta = SeriesMeta(
            provider=provider,
            series_id=query.series[0],
            title=str(payload.get("name") or query.series[0]),
            unit=UnitRecord(text="Units", kind=UnitKind.COUNT),
            frequency=ObservationFrequency.MONTHLY,
            seasonal_adjustment=SeasonalAdjustment.NOT_SEASONALLY_ADJUSTED,
            source_dating=DateConvention.PERIOD_END,
            terms=self.info.terms,
        )
        return Series(index, values, meta)

    def classify_error(self, request: Request, response: Response) -> DataError | None:
        if response.status == 404:
            return SeriesNotFoundError(self.info.id, request.series or "unknown")
        return None

    def synthesize(
        self, request: Request, response: Response, *, seed: str
    ) -> Response:
        """Replace every observed number and the series' name."""
        payload = json.loads(response.body)
        payload["name"] = f"Synthetic series {seed}"
        for position, row in enumerate(payload.get("observations", ())):
            row["value"] = round(synthetic_value(seed, position), 4)
        return Response(
            response.status,
            json.dumps(payload, separators=(",", ":")).encode(),
            response.retrieved_at,
            response.headers,
        )


class ToyByok(_Toy):
    """A byok source with a credential in two parts (see the module docstring)."""

    info = ProviderInfo(
        id="toy_byok",
        name="Toy Paid Data",
        homepage="https://www.toybyok.example.org",
        terms=TOY_BYOK_TERMS,
        capabilities=(Capability.FETCH,),
        auth=Authentication.in_parts(KEY_ID, SECRET),
        hosts=(BYOK_HOST,),
        rate_limits=(RateLimit(requests=5, per="second"),),
        plans=(FREE, PRO),
        ttl_seconds=3600,
    )
    host = BYOK_HOST


class ToyPremium(_Toy):
    """A premium-local source with one key and one plan."""

    info = ProviderInfo(
        id="toy_premium",
        name="Toy Terminal",
        homepage="https://www.toypremium.example.org",
        terms=TOY_PREMIUM_TERMS,
        capabilities=(Capability.FETCH,),
        auth=Authentication.key(
            "X-Toy-Key", KeyPlacement.HEADER, aliases=("TOYTERMINAL_KEY",)
        ),
        hosts=(PREMIUM_HOST,),
        rate_limits=(RateLimit(requests=5, per="second"),),
        plans=(TERMINAL,),
        ttl_seconds=3600,
    )
    host = PREMIUM_HOST
