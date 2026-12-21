# tests/cli/test_cli_usage.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""``pyeconomics data usage``: the usage ledger of paid sources (Phase 6 Step 8).

The installed providers are the two paid toys of tests/providers/paid_toys.py;
the ledger is filled through :func:`pyeconomics.data.usage.record`, as a fetch
would fill it.
"""

from __future__ import annotations

import datetime as dt
import json
import secrets

import pytest
from cli_support import cli
from paid_toys import ToyByok, ToyPremium

from pyeconomics.data import configure, registry
from pyeconomics.data.usage import ledger

NOON = dt.datetime(2026, 12, 15, 12, 0, tzinfo=dt.UTC)


@pytest.fixture(autouse=True)
def paid_world(monkeypatch: pytest.MonkeyPatch) -> None:
    """Install the two paid toys as the only data providers."""
    world = registry.ProviderRegistry.from_providers(ToyByok, ToyPremium)
    monkeypatch.setattr(registry._CACHE, "registry", world)  # noqa: SLF001


def test_an_empty_ledger_says_so_and_creates_nothing() -> None:
    outcome = cli("data", "usage")
    assert (outcome.code, outcome.text) == (
        0,
        "The usage ledger holds no call this month.\n",
    )
    named = cli("data", "usage", "toy_byok")
    assert named.text == "The usage ledger holds no call of toy_byok this month.\n"
    assert json.loads(cli("data", "usage", "--format", "json").stdout) == []
    assert not ledger.path().exists()


def test_the_ledger_lists_counts_and_the_plan_s_limits() -> None:
    symbol = f"SYM{secrets.token_hex(6).upper()}"
    with ledger.override(now=NOON):
        ledger.record("toy_byok", "free", calls=3, symbols=[symbol])
        ledger.record("toy_premium", "terminal", calls=2)
    with ledger.override(now=NOON + dt.timedelta(hours=1)):
        ledger.record("toy_byok", "free", calls=1)
        outcome = cli("data", "usage", "--format", "json")
        table = cli("data", "usage")
        one = cli("data", "usage", "toy_premium", "--format", "json")
    assert outcome.code == 0
    assert json.loads(outcome.stdout) == [
        {
            "provider": "toy_byok",
            "plan": "free",
            "hour": 1,
            "day": 4,
            "month": 4,
            "symbols": 1,
            "limits": {"per_day": 10, "per_month": 100, "symbols_per_month": 3},
        },
        {
            "provider": "toy_premium",
            "plan": "terminal",
            "hour": 0,
            "day": 2,
            "month": 2,
            "symbols": 0,
            "limits": {"per_day": 5, "per_month": 50},
        },
    ]
    assert [entry["provider"] for entry in json.loads(one.stdout)] == ["toy_premium"]
    rows = [line.split() for line in table.text.splitlines()]
    assert [
        "toy_byok",
        "free",
        "1",
        "4",
        "4",
        "1",
        "10",
        "a",
        "day,",
        "100",
        "a",
        "month,",
        "3",
        "symbols",
        "a",
        "month",
    ] in rows
    assert symbol not in outcome.text + table.text


def test_the_limits_follow_the_plan_chosen_now() -> None:
    ledger.record("toy_byok", "free", calls=1)
    configure(plans={"toy_byok": "pro"})
    (entry,) = json.loads(cli("data", "usage", "--format", "json").stdout)
    assert (entry["plan"], entry["limits"]) == (
        "free",
        {"per_minute": 60, "per_day": 1000},
    )


def test_a_provider_no_longer_installed_is_listed_without_limits() -> None:
    ledger.record("toy_gone", "free", calls=1)
    (entry,) = json.loads(cli("data", "usage", "--format", "json").stdout)
    assert (entry["provider"], entry["limits"]) == ("toy_gone", None)


def test_a_provider_id_is_snake_case() -> None:
    outcome = cli("data", "usage", "Toy-Byok")
    assert outcome.code == 3
    assert outcome.stderr.startswith("invalid-input: ")
