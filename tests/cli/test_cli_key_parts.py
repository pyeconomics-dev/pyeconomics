# tests/cli/test_cli_key_parts.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""``pyeconomics keys`` for a credential in parts (Phase 6 Step 8, ADR-0014).

The installed providers are the two paid toys of tests/providers/paid_toys.py:
``toy_byok``, whose credential is a key id and a secret, and ``toy_premium``,
which takes one key. Keys are random canaries, compared as booleans; the last
test searches every output for them.
"""

from __future__ import annotations

import json
import secrets
from typing import TYPE_CHECKING

import pytest
from cli_support import cli
from leakcheck import LeakCheck, Many, canary
from paid_toys import ToyByok, ToyPremium

from pyeconomics.data import KeySource, registry
from pyeconomics.data.credentials import KEYRING_SERVICE, key_source

if TYPE_CHECKING:
    from config_isolation import Home, Isolation

PROMPTS = ["toy_byok key_id (input hidden): ", "toy_byok secret (input hidden): "]


@pytest.fixture(autouse=True)
def paid_world(monkeypatch: pytest.MonkeyPatch) -> None:
    """Install the two paid toys as the only data providers."""
    world = registry.ProviderRegistry.from_providers(ToyByok, ToyPremium)
    monkeypatch.setattr(registry._CACHE, "registry", world)  # noqa: SLF001


def stored(isolation: Isolation, user: str, value: str) -> bool:
    """Whether the keyring holds exactly ``value`` under ``user``."""
    held = isolation.keyring.passwords.get((KEYRING_SERVICE, user))
    return held is not None and secrets.compare_digest(held, value)


def test_keys_set_reads_one_part_per_line(isolated: Isolation) -> None:
    key_id, secret = canary("toy_byok"), canary("toy_byok")
    lines = f"{key_id.value}\n{secret.value}\n".encode()
    outcome = cli("keys", "set", "toy_byok", "--stdin", stdin=lines)
    assert (outcome.code, outcome.stderr) == (0, "")
    assert outcome.text == (
        "Stored the toy_byok key's parts key_id, secret in the OS keyring "
        "(service 'pyeconomics').\n"
    )
    assert stored(isolated, "toy_byok:key_id", key_id.value)
    assert stored(isolated, "toy_byok:secret", secret.value)
    assert key_source("toy_byok", part="secret") is KeySource.KEYRING


def test_keys_set_asks_for_each_part(isolated: Isolation) -> None:
    values = iter((canary("toy_byok").value, canary("toy_byok").value))
    prompts: list[str] = []

    def ask(prompt: str) -> str:
        prompts.append(prompt)
        return next(values)

    outcome = cli("keys", "set", "toy_byok", interactive=True, ask=ask)
    assert outcome.code == 0
    assert prompts == PROMPTS
    assert len(isolated.keyring.passwords) == 2


@pytest.mark.parametrize(
    ("data", "message"),
    [
        (b"only-one-part-of-two-here\n", "has 2 parts (key_id, secret)"),
        (b"a-good-enough-key-id-here\n\n", "empty"),
    ],
)
def test_a_missing_part_stores_no_part(
    isolated: Isolation, data: bytes, message: str
) -> None:
    outcome = cli("keys", "set", "toy_byok", "--stdin", stdin=data)
    assert outcome.code == 3
    assert outcome.stderr.startswith("invalid-input: ")
    assert message in outcome.stderr
    assert isolated.keyring.passwords == {}


def test_a_part_in_the_environment_still_takes_precedence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TOYVENDOR_SECRET", canary("toy_byok").value)
    lines = f"{canary('toy_byok').value}\n{canary('toy_byok').value}\n".encode()
    outcome = cli("keys", "set", "toy_byok", "--stdin", stdin=lines)
    assert outcome.code == 0
    assert outcome.text.endswith(
        " the vendor's variable TOYVENDOR_SECRET still takes precedence.\n"
    )


def test_keys_list_has_a_row_for_each_part(
    isolated: Isolation, monkeypatch: pytest.MonkeyPatch, home: Home
) -> None:
    monkeypatch.setenv("TOY_BYOK_KEY_ID", canary("toy_byok").value)
    home.write_dotenv(f"TOYVENDOR_SECRET={canary('toy_byok').value}\n")
    isolated.keyring.set_password(
        KEYRING_SERVICE, "toy_premium", canary("toy_premium").value
    )
    outcome = cli("keys", "list", "--format", "json")
    assert outcome.code == 0
    data = [e for e in json.loads(outcome.stdout) if e["provider"].startswith("toy")]
    assert data == [
        {
            "provider": "toy_byok",
            "part": "key_id",
            "variable": "TOY_BYOK_KEY_ID",
            "required": True,
            "source": "environment",
        },
        {
            "provider": "toy_byok",
            "part": "secret",
            "variable": "TOY_BYOK_SECRET",
            "required": True,
            "source": "dotenv",
        },
        {
            "provider": "toy_premium",
            "part": None,
            "variable": "TOY_PREMIUM_API_KEY",
            "required": True,
            "source": "keyring",
        },
    ]
    table = cli("keys", "list").text.splitlines()
    assert ["toy_byok", "TOY_BYOK_KEY_ID", "yes", "environment"] in [
        line.split() for line in table
    ]
    assert ["toy_byok", "TOY_BYOK_SECRET", "yes", "dotenv"] in [
        line.split() for line in table
    ]


def test_keys_delete_removes_every_part(isolated: Isolation) -> None:
    for part in ("key_id", "secret"):
        isolated.keyring.set_password(
            KEYRING_SERVICE, f"toy_byok:{part}", canary("toy_byok").value
        )
    first = cli("keys", "delete", "toy_byok")
    assert (first.code, first.text) == (
        0,
        "Deleted the toy_byok key's parts key_id, secret from the OS keyring.\n",
    )
    assert isolated.keyring.passwords == {}
    second = cli("keys", "delete", "toy_byok")
    assert second.text == "The OS keyring held no part of the toy_byok key.\n"


def test_no_part_reaches_any_output(monkeypatch: pytest.MonkeyPatch) -> None:
    planted = (canary("toy_byok"), canary("toy_byok"), canary("toy_byok"))
    monkeypatch.setenv("TOYVENDOR_KEY_ID", planted[0].value)
    check = LeakCheck(Many(planted))
    lines = f"{planted[1].value}\n{planted[2].value}\n".encode()
    for args, stdin in (
        (("keys", "set", "toy_byok", "--stdin"), lines),
        (("keys", "list"), b""),
        (("keys", "list", "--format", "json"), b""),
        (("keys", "delete", "toy_byok"), b""),
        (("data", "sources", "--check-keys"), b""),
    ):
        outcome = cli(*args, stdin=stdin)
        assert outcome.code == 0, args
        check.add(f"stdout:{args}", outcome.stdout)
        check.add(f"stderr:{args}", outcome.stderr)
    check.assert_clean()
