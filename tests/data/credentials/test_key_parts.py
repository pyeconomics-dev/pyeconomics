# tests/data/credentials/test_key_parts.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""A credential in parts, session keys and aliases (ADR-0014 decisions 3 and 4).

The two-part toy (``toy_byok``, tests/providers/paid_toys.py) asks for a key id
and a secret, each with the vendor's own variable as an alias. Every part is
planted, at random, in each source of the chain in turn: an argument, a session
key, ``<PROVIDER>_<PART>``, the alias, the ``.env`` file (under either name)
and the keyring user ``<provider>:<part>``. A found part is checked by comparing
Secrets, which print only a mask.
"""

from __future__ import annotations

import contextlib
import secrets
from typing import TYPE_CHECKING

import pytest
from fakes import FIXED_NOW, FakeClock, FakePool, FakeRaw
from leakcheck import LeakCheck, Many, canary
from paid_toys import KEY_ID, SECRET, ToyByok, ToyPremium, body

from pyeconomics.core.errors import InputError
from pyeconomics.data import (
    ConfigError,
    CredentialError,
    KeySource,
    Query,
    Secret,
    configure,
    has_key,
    key_variable,
    resolve_key,
    session_key,
)
from pyeconomics.data.credentials import (
    KEYRING_SERVICE,
    delete_key,
    key_source,
    keyring_user,
    store_key,
    withheld,
)
from pyeconomics.data.providers import has_credentials
from pyeconomics.data.transport.http import HttpTransport

if TYPE_CHECKING:
    from config_isolation import Home

PROVIDER = "toy_byok"
PARTS = {part.name: part for part in (KEY_ID, SECRET)}
SOURCES = (
    "argument",
    "session",
    "environment",
    "alias",
    "dotenv",
    "dotenv_alias",
    "keyring",
)


def plant(
    home: Home, monkeypatch: pytest.MonkeyPatch, source: str
) -> tuple[dict[str, str], dict[str, str] | None]:
    """Put a random value for each part in one source; return them, and an argument."""
    values = {name: secrets.token_hex(16) for name in PARTS}
    lines = []
    for name, value in values.items():
        variable = key_variable(PROVIDER, part=name)
        alias = PARTS[name].aliases[0]
        if source == "environment":
            monkeypatch.setenv(variable, value)
        elif source == "alias":
            monkeypatch.setenv(alias, value)
        elif source == "dotenv":
            lines.append(f"{variable}={value}")
        elif source == "dotenv_alias":
            lines.append(f"{alias}={value}")
        elif source == "keyring":
            home.keyring.set_password(KEYRING_SERVICE, f"{PROVIDER}:{name}", value)
    if lines:
        home.write_dotenv("\n".join(lines) + "\n")
    return values, (values if source == "argument" else None)


def test_a_part_has_its_own_variable_and_keyring_user() -> None:
    assert key_variable(PROVIDER, part="key_id") == "TOY_BYOK_KEY_ID"
    assert key_variable(PROVIDER, part="secret") == "TOY_BYOK_SECRET"
    assert key_variable(PROVIDER) == "TOY_BYOK_API_KEY"
    assert keyring_user(PROVIDER, "key_id") == "toy_byok:key_id"
    assert keyring_user(PROVIDER) == "toy_byok"
    assert ToyByok.info.key_variables == ("TOY_BYOK_KEY_ID", "TOY_BYOK_SECRET")
    assert ToyByok.info.key_variable == "TOY_BYOK_KEY_ID and TOY_BYOK_SECRET"
    with pytest.raises(InputError):
        key_variable(PROVIDER, part="Key-Id")


@pytest.mark.parametrize("source", SOURCES)
def test_each_part_resolves_from_every_source(
    home: Home, monkeypatch: pytest.MonkeyPatch, source: str
) -> None:
    values, argument = plant(home, monkeypatch, source)
    expected = {
        "argument": None,
        "session": KeySource.SESSION,
        "environment": KeySource.ENVIRONMENT,
        "alias": KeySource.ALIAS,
        "dotenv": KeySource.DOTENV,
        "dotenv_alias": KeySource.DOTENV,
        "keyring": KeySource.KEYRING,
    }[source]
    with (
        session_key(PROVIDER, values["key_id"], part="key_id")
        if source == "session"
        else contextlib.nullcontext(),
        session_key(PROVIDER, values["secret"], part="secret")
        if source == "session"
        else contextlib.nullcontext(),
    ):
        for name, value in values.items():
            aliases = PARTS[name].aliases
            found = resolve_key(PROVIDER, argument, part=name, aliases=aliases)
            assert found == Secret(PROVIDER, value), name
            assert key_source(PROVIDER, part=name, aliases=aliases) is expected
            assert has_key(PROVIDER, part=name, aliases=aliases) is (
                expected is not None
            )
        assert has_credentials(ToyByok.info) is (expected is not None)


def test_the_chain_order_holds_for_each_part(
    home: Home, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Every source holds a different value; each step down is found only once
    # the one above it is gone.
    planted = {
        source: plant(home, monkeypatch, source)[0]
        for source in ("environment", "alias", "keyring")
    }
    home.write_dotenv(
        "".join(
            f"{key_variable(PROVIDER, part=name)}={secrets.token_hex(16)}\n"
            for name in PARTS
        )
    )
    name, aliases = "secret", SECRET.aliases
    session = secrets.token_hex(16)
    with session_key(PROVIDER, session, part=name):
        assert resolve_key(PROVIDER, part=name, aliases=aliases) == Secret(
            PROVIDER, session
        )
    assert resolve_key(PROVIDER, part=name, aliases=aliases) == Secret(
        PROVIDER, planted["environment"][name]
    )
    monkeypatch.delenv(key_variable(PROVIDER, part=name))
    assert resolve_key(PROVIDER, part=name, aliases=aliases) == Secret(
        PROVIDER, planted["alias"][name]
    )
    monkeypatch.delenv(aliases[0])
    assert key_source(PROVIDER, part=name, aliases=aliases) is KeySource.DOTENV
    home.write_dotenv("")
    assert resolve_key(PROVIDER, part=name, aliases=aliases) == Secret(
        PROVIDER, planted["keyring"][name]
    )


def test_a_missing_part_names_its_variable_and_aliases(home: Home) -> None:
    home.keyring.set_password(KEYRING_SERVICE, f"{PROVIDER}:key_id", "x" * 32)
    assert not has_credentials(ToyByok.info)
    with pytest.raises(CredentialError) as caught:
        resolve_key(PROVIDER, part="secret", aliases=SECRET.aliases)
    assert "TOY_BYOK_SECRET" in str(caught.value)
    assert "TOYVENDOR_SECRET" in str(caught.value)


@pytest.mark.usefixtures("home")
def test_an_argument_for_a_credential_in_parts_is_a_mapping() -> None:
    value = secrets.token_hex(16)
    with pytest.raises(CredentialError, match="mapping of part names"):
        resolve_key(PROVIDER, value, part="key_id")
    with pytest.raises(CredentialError, match="takes one key"):
        resolve_key(PROVIDER, {"key_id": value})
    with pytest.raises(InputError, match="mapping of parts"):
        resolve_key(PROVIDER, 7, part="key_id")  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
    # A part the mapping lacks falls through to the chain.
    with pytest.raises(CredentialError):
        resolve_key(PROVIDER, {"key_id": value}, part="secret")


@pytest.mark.usefixtures("home")
def test_a_session_key_writes_nothing_and_ends_with_its_block() -> None:
    value = secrets.token_hex(16)
    with session_key("toy_premium", value):
        assert key_source("toy_premium") is KeySource.SESSION
        assert has_key("toy_premium")
        with session_key("toy_premium", secrets.token_hex(16)):
            inner = resolve_key("toy_premium")
        assert resolve_key("toy_premium") == Secret("toy_premium", value)
        assert inner != Secret("toy_premium", value)
    assert key_source("toy_premium") is None
    assert not has_key("toy_premium")
    held = Secret("toy_premium", value)
    with session_key("toy_premium", held):
        assert resolve_key("toy_premium") is held


@pytest.mark.usefixtures("home")
def test_a_session_key_refuses_another_provider_s_secret_and_a_bad_key() -> None:
    with (
        pytest.raises(CredentialError, match="not toy_premium"),
        session_key("toy_premium", Secret("fred", secrets.token_hex(16))),
    ):
        pass  # pragma: no cover - refused on entry
    with (
        pytest.raises(CredentialError),
        session_key("toy_premium", "short"),
    ):
        pass  # pragma: no cover - refused on entry
    with (
        pytest.raises(InputError),
        session_key("toy_premium", 7),  # type: ignore[arg-type]  # ty: ignore[invalid-argument-type]
    ):
        pass  # pragma: no cover - refused on entry


@pytest.mark.usefixtures("home")
def test_a_withheld_provider_ignores_its_session_key() -> None:
    with session_key("toy_premium", secrets.token_hex(16)), withheld("toy_premium"):
        assert not has_key("toy_premium")


@pytest.mark.parametrize(
    "aliases", [("lower_case",), ("PYECONOMICS_KEY",), ("BAD-NAME",), (7,)]
)
@pytest.mark.usefixtures("home")
def test_an_alias_is_a_vendor_variable_outside_the_settings_prefix(
    aliases: tuple[str, ...],
) -> None:
    with pytest.raises(InputError, match="alias"):
        has_key(PROVIDER, part="key_id", aliases=aliases)


def test_a_key_is_still_never_a_setting(home: Home) -> None:
    home.write_config('[keys]\ntoy_byok = "abc"\n')
    with pytest.raises(ConfigError):
        configure()


def test_each_part_is_stored_and_deleted_under_its_own_user(home: Home) -> None:
    first, second = canary(PROVIDER), canary(PROVIDER)
    store_key(PROVIDER, first.held, part="key_id")
    store_key(PROVIDER, second.held, part="secret")
    assert set(home.keyring.passwords) == {
        (KEYRING_SERVICE, "toy_byok:key_id"),
        (KEYRING_SERVICE, "toy_byok:secret"),
    }
    assert has_credentials(ToyByok.info)
    assert delete_key(PROVIDER, part="key_id")
    assert not delete_key(PROVIDER, part="key_id")
    assert set(home.keyring.passwords) == {(KEYRING_SERVICE, "toy_byok:secret")}


# --- the transport puts each part in its slot ------------------------------------


def _transport(pool: FakePool) -> HttpTransport:
    clock = FakeClock()
    return HttpTransport(
        pool=pool,
        clock=clock.monotonic,
        sleep=clock.sleep,
        now=lambda: FIXED_NOW,
        jitter=lambda ceiling: ceiling,
    )


def test_the_transport_sends_each_part_in_its_own_header(
    home: Home, monkeypatch: pytest.MonkeyPatch
) -> None:
    values, _ = plant(home, monkeypatch, "alias")
    pool = FakePool(FakeRaw(200, body()))
    provider = ToyByok()
    with pytest.warns(match="terms_notice"):
        series = provider.fetch(
            Query(series=("TOYA",), max_observations=24), transport=_transport(pool)
        )
    assert len(series) == 3
    (call,) = pool.calls
    sent = {name.lower(): value for name, value in call.headers.items()}
    assert secrets.compare_digest(sent["x-toy-key-id"], values["key_id"])
    assert secrets.compare_digest(sent["x-toy-secret"], values["secret"])
    assert values["key_id"] not in call.url
    assert values["secret"] not in call.url


def test_a_mapping_argument_reaches_the_slots(home: Home) -> None:
    values = {name: secrets.token_hex(16) for name in PARTS}
    pool = FakePool(FakeRaw(200, body()))
    with pytest.warns(match="terms_notice"):
        ToyByok().fetch(
            Query(series=("TOYA",), max_observations=24),
            key=values,
            transport=_transport(pool),
        )
    sent = {name.lower(): value for name, value in pool.calls[0].headers.items()}
    assert secrets.compare_digest(sent["x-toy-secret"], values["secret"])
    assert home.keyring.passwords == {}


def test_a_missing_part_stops_the_request_before_it_is_sent(
    home: Home, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("TOY_BYOK_KEY_ID", secrets.token_hex(16))
    pool = FakePool()
    with pytest.raises(CredentialError, match="TOY_BYOK_SECRET"):
        ToyByok().fetch(
            Query(series=("TOYA",), max_observations=24), transport=_transport(pool)
        )
    assert pool.calls == []
    assert home.keyring.passwords == {}


def test_no_part_reaches_any_sink(home: Home, monkeypatch: pytest.MonkeyPatch) -> None:
    parts = {name: canary(PROVIDER) for name in PARTS}
    for name, planted in parts.items():
        monkeypatch.setenv(PARTS[name].aliases[0], planted.value)
    premium = canary("toy_premium")
    check = LeakCheck(Many((*parts.values(), premium)))

    def failing(_call: object) -> FakeRaw:
        return FakeRaw(401, b'{"error":"bad key"}')

    pool = FakePool(FakeRaw(200, body()), failing)
    transport = _transport(pool)
    check.run(
        lambda: ToyByok().fetch(
            Query(series=("TOYA",), max_observations=24), transport=transport
        )
    )
    check.run(
        lambda: ToyByok().fetch(
            Query(series=("TOYB",), max_observations=24), transport=transport
        )
    )
    with session_key("toy_premium", premium.held):
        check.run(lambda: resolve_key("toy_premium"))
        check.run(lambda: repr(session_key))
    for call in pool.calls:
        check.add("url", call.url)
    cache_dir = home.isolation.cache_dir
    for path in cache_dir.rglob("*") if cache_dir.exists() else ():
        if path.is_file():
            check.add(f"file:{path.name}", path.read_bytes())
    check.assert_clean()
    assert len(pool.calls) == 2
    assert ToyPremium.info.key_variable == "TOY_PREMIUM_API_KEY"
