# tests/providers/paid_planted.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""A transport for the paid toys whose answers carry planted values.

The owner tools (scripts/byok_smoke.py, scripts/record_cassettes.py) must print
and keep none of what a paid source sends: these answers carry a random name and
random numbers, and :meth:`Planted.needles` lists every text they could show up
as, for a :class:`~leakcheck.LeakCheck`.
"""

from __future__ import annotations

import datetime as dt
import secrets
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from paid_toys import body

from pyeconomics.data.transport.base import Response

if TYPE_CHECKING:
    from pyeconomics.data.credentials import KeyArgument
    from pyeconomics.data.providers.base import ProviderInfo
    from pyeconomics.data.transport.base import Request

__all__ = ["NOW", "Planted"]

NOW = dt.datetime(2026, 12, 20, 12, 0, tzinfo=dt.UTC)


def _number() -> float:
    """A random value with five decimals, unlikely to occur by chance."""
    return round(1000 + secrets.randbelow(10**9) / 10**5, 5)


@dataclass
class Planted:
    """Answers each request as the paid toys' source would, with planted values.

    A request for ``NOSUCH`` is a 404; one sent with an explicit key (the
    ``invalid_key`` cases' made-up keys) is a 401; ``status`` answers every
    other request with that status and the planted name in the body.
    """

    status: int = 200
    name: str = field(
        default_factory=lambda: f"Planted Holdings {secrets.token_hex(6)} plc"
    )
    values: tuple[float, ...] = field(
        default_factory=lambda: (_number(), _number(), _number())
    )
    sent: list[tuple[str, Request, KeyArgument]] = field(default_factory=list)

    def send(
        self, info: ProviderInfo, request: Request, *, key: KeyArgument = None
    ) -> Response:
        """Record the request and answer it."""
        self.sent.append((info.id, request, key))
        if request.series == "NOSUCH":
            return Response(404, b'{"error": "no such series"}', NOW)
        if key is not None:
            return Response(401, b'{"error": "invalid key"}', NOW)
        if self.status != 200:
            text = f'{{"error": "{self.name} is unavailable"}}'.encode()
            return Response(self.status, text, NOW)
        return Response(200, body(self.name, self.values), NOW)

    def needles(self) -> tuple[str, ...]:
        """Every text a planted value could appear as."""
        numbers = [repr(value) for value in self.values]
        numbers += [f"{value:.5f}" for value in self.values]
        words = [self.name, *self.name.split()[1:3]]
        return (*words, *numbers)
