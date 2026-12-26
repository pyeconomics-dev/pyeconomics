# tests/checks/test_hosted_banned.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""scripts/checks/hosted_banned.py derives the image's banned list (Phase 6 Step 8)."""

from __future__ import annotations

import importlib.metadata
import importlib.util
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any

from paid_toys import ToyByok, ToyPremium
from toys import ToyJson

from pyeconomics.core.provenance import LicenceClass

if TYPE_CHECKING:
    from types import ModuleType

    import pytest

    from pyeconomics.data import DataProvider, ProviderInfo

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "checks" / "hosted_banned.py"

REQUIREMENTS = (
    "numpy>=2.4",
    "pandas>=3.0",
    "sdmx1>=2.27 ; extra == 'sdmx'",
    "yfinance>=1.7 ; extra == 'yfinance'",
    "Toy_Vendor.Client>=3 ; extra == 'toyvendor'",
    "requests>=2.32 ; extra == 'toyvendor'",
    "requests>=2.32 ; extra == 'server'",
    "keyring>=25.7 ; extra == 'keyring'",
    "yfinance>=1.7 ; extra == 'all'",
    "toy-vendor-client>=3 ; python_version < '3.15' and extra == \"all\"",
)


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("hosted_banned_check", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


check = load_script()


def with_extra(
    provider: type[DataProvider], extra: str | None, licence: LicenceClass | None = None
) -> ProviderInfo:
    info = provider.info
    terms = info.terms if licence is None else replace(info.terms, licence=licence)
    return replace(info, extra=extra, terms=terms)


def test_requirements_are_grouped_by_their_extra() -> None:
    grouped = check.requirements_by_extra(REQUIREMENTS)
    assert grouped[None] == {"numpy", "pandas"}
    assert grouped["toyvendor"] == {"toy-vendor-client", "requests"}
    assert grouped["all"] == {"yfinance", "toy-vendor-client"}


def test_a_vendor_s_client_is_banned_by_declaring_its_extra() -> None:
    infos = [
        with_extra(ToyByok, "toyvendor"),
        with_extra(ToyPremium, None),
        with_extra(ToyJson, "sdmx"),
        with_extra(ToyJson, "sdmx", LicenceClass.LIBRARY_ONLY),
        with_extra(ToyJson, "yfinance", LicenceClass.LIBRARY_ONLY),
    ]
    grouped = check.requirements_by_extra(REQUIREMENTS)
    assert check.banned_extras(infos) == ("toyvendor", "yfinance")
    # requests is the server extra's too, and sdmx serves a hosted-safe source.
    assert check.derive(infos, grouped) == (
        "blpapi",
        "keyring",
        "toy-vendor-client",
        "yfinance",
    )


def test_the_installed_list_bans_the_library_only_clients() -> None:
    assert check.banned() == ("blpapi", "keyring", "openbb-core", "yfinance")


def dists(*names: str) -> Any:  # noqa: ANN401
    return lambda: [SimpleNamespace(metadata={"Name": name}) for name in names]


def test_installed_banned_names_compare_normalized() -> None:
    found = check.installed_banned(
        ("keyring", "yfinance"), dists("Keyring", "pandas", "yFinance", "")
    )
    assert found == ["keyring", "yfinance"]


def test_main_fails_on_an_installed_client(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(importlib.metadata, "distributions", dists("yfinance"))
    assert check.main() == 1
    assert "installs yfinance" in capsys.readouterr().err
    monkeypatch.setattr(importlib.metadata, "distributions", dists("pandas"))
    assert check.main() == 0
    assert "none of blpapi, keyring, openbb-core, yfinance" in capsys.readouterr().out
