# tests/integrations/test_openbb_cassettes.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The openbb provider's cassettes are what the scripted OpenBB answers today.

The provider contract suite replays the files under
``tests/providers/cassettes/openbb/`` with no OpenBB in the process. This test
builds them again, through the real core and the recorder, so they cannot fall
behind the provider or its transport.
"""

from __future__ import annotations

import json

import pytest
from openbb_support import CASSETTES, RECORDED, build_cassettes
from server_support import LOOPBACK_ONLY

pytestmark = [
    LOOPBACK_ONLY,
    pytest.mark.usefixtures("openbb"),
    pytest.mark.filterwarnings("ignore:.*terms_notice"),
]


def test_the_committed_cassettes_are_the_scripted_openbb_s_answers() -> None:
    built = build_cassettes()
    kept = {path.stem: path.read_bytes() for path in CASSETTES.glob("*.json")}
    assert kept == built, (
        "write them again with: uv run --no-config python "
        "tests/integrations/build_openbb_cassettes.py"
    )


def test_every_cassette_says_it_is_synthetic() -> None:
    found = [json.loads(path.read_bytes()) for path in CASSETTES.glob("*.json")]
    assert found
    assert all(document["synthetic"] is True for document in found)
    assert RECORDED.date().isoformat() in json.dumps(found[0])
