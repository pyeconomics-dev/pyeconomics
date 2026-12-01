# tests/checks/test_gitleaks_rules.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""Planted findings for the project rules in .gitleaks.toml (issue #109).

gitleaks' rules are Go regular expressions; the project's use only syntax that
Python's `re` reads the same way, so these tests compile them here. security.yml's
gate-secrets job runs the gitleaks binary itself on a credential URL written at
run time. Every credential below is built at run time: a literal one would be a
finding of its own (the Credential rule).
"""

from __future__ import annotations

import re
import secrets
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CONFIG = tomllib.loads((REPO / ".gitleaks.toml").read_text(encoding="utf-8"))


def rule(rule_id: str) -> re.Pattern[str]:
    (found,) = [r for r in CONFIG["rules"] if r["id"] == rule_id]
    assert found["secretGroup"] == 1
    return re.compile(found["regex"])


def url(scheme: str, user: str, password: str, rest: str) -> str:
    return f"{scheme}://{user}:{password}@{rest}"


CREDENTIAL_URL = rule("credential-url")


@pytest.mark.parametrize(
    ("scheme", "rest"),
    [
        ("https", "api.example.invalid/v1?a=1"),
        ("postgres", "db.example.invalid:5432/x"),
        ("rediss", "cache.example.invalid:6379"),
        ("git+ssh", "[::1]/repo.git"),
    ],
)
def test_a_password_in_a_url_is_found(scheme: str, rest: str) -> None:
    password = secrets.token_hex(8)
    line = f'url = "{url(scheme, "someone", password, rest)}"'
    match = CREDENTIAL_URL.search(line)
    assert match is not None
    assert match.group(1) == password


def test_the_secret_is_the_password_not_the_user() -> None:
    user, password = secrets.token_hex(4), secrets.token_urlsafe(12)
    password = password.replace(":", "").replace("/", "")
    match = CREDENTIAL_URL.search(url("https", user, password, "example.invalid"))
    assert match is not None
    assert match.group(1) == password


@pytest.mark.parametrize(
    "text",
    [
        "https://api.example.invalid/v1?a=1",
        "https://someone@api.example.invalid/v1",
        "https://api.example.invalid:8443/x",
        "git@github.com:org/repo.git",
        # Shorter than trufflehog's three characters, as the redaction tests use.
        url("https", "u", "p", "api.example.org"),
        url("https", "someone", "pw", "api.example.org"),
        # Templates and the run-time canary's f-string are the remedy.
        url("https", "someone", "{secrets.token_hex(4)}", "api.example.org"),
        url("rediss", "default", "${TOKEN}", "cache.example.invalid"),
        url("https", "someone", "<password>", "example.invalid"),
    ],
)
def test_no_password_or_a_template_is_not_found(text: str) -> None:
    assert CREDENTIAL_URL.search(text) is None


def test_the_fred_rule_still_finds_a_fred_key() -> None:
    key = secrets.token_hex(16)
    match = rule("fred-api-key").search(f'FRED_API_KEY = "{key}"')
    assert match is not None
    assert match.group(1) == key


def test_no_allowlist_was_added() -> None:
    assert "allowlist" not in CONFIG
    assert all("allowlist" not in r and "allowlists" not in r for r in CONFIG["rules"])
