# tests/repo/test_agent_rules.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""The coding agents' rules stay small at startup and complete in their files.

An agent loads the root ``AGENTS.md`` whole before it does anything, so that
file holds what every task needs, and each area's rules are in a topic file the
root names under the area's heading. Comments, roadmaps and records cite the
rules by those headings.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Final

import pytest

REPO: Final = Path(__file__).resolve().parents[2]
#: The most characters an agent may load at startup, imports included.
LIMIT: Final = 40_000
#: Each topic's heading in the root file and the file that holds its rules.
TOPICS: Final = {
    "Registry rules": "docs/agents/registry.md",
    "Catalog rules": "docs/agents/catalog.md",
    "Data layer rules": "docs/agents/data-layer.md",
    "Proxy and browser rules": "docs/agents/proxy-browser.md",
    "Premium data rules": "docs/agents/premium-data.md",
    "Snapshot rules": "docs/agents/snapshots.md",
    "Data catalog rules": "docs/agents/data-catalog.md",
    "Bindings rules": "docs/agents/bindings.md",
    "Surface rules": "docs/agents/surfaces.md",
    "MCP rules": "docs/agents/mcp.md",
    "Parity rules": "docs/agents/parity.md",
    "AI narrative rules": "docs/agents/ai-narrative.md",
    "Web rules": "web/AGENTS.md",
    "Observability rules": "docs/agents/observability.md",
    "Growth signal rules": "docs/agents/growth-signals.md",
    "Design rules": "docs/agents/design.md",
    "Website rules": "docs/agents/website.md",
    "Documentation rules": "docs/agents/documentation.md",
}
#: An import of another file, as Claude Code reads one outside a code span.
_IMPORT: Final = re.compile(r"(?<![\w`])@([\w./-]+\.md)\b")


def _text(path: str) -> str:
    return (REPO / path).read_text(encoding="utf-8")


def _loaded(path: str) -> dict[str, str]:
    """Return the text of a file and of everything it imports, by path."""
    found: dict[str, str] = {}
    waiting = [path]
    while waiting:
        name = waiting.pop()
        if name not in found:
            found[name] = _text(name)
            folder = (REPO / name).parent
            waiting += [
                (folder / target).resolve().relative_to(REPO).as_posix()
                for target in _IMPORT.findall(found[name])
            ]
    return found


def test_startup_loads_the_root_rules_only_and_under_the_limit() -> None:
    loaded = _loaded("CLAUDE.md")
    assert set(loaded) == {"CLAUDE.md", "AGENTS.md"}
    size = sum(len(text) for text in loaded.values())
    assert size < LIMIT, f"{size} characters: move an area's rules to its topic file"


@pytest.mark.parametrize(("heading", "path"), TOPICS.items())
def test_a_heading_leads_to_its_topic_file(heading: str, path: str) -> None:
    root = _text("AGENTS.md")
    section = re.search(
        rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", root, re.MULTILINE | re.DOTALL
    )
    assert section, heading
    assert f"`{path}`" in section[1]
    rules = _text(path)
    assert rules.startswith(f"# {heading}\n")
    assert re.search(r"^- ", rules, re.MULTILINE), f"{path} holds no rule"
    # The table from paths to files names it too: a docs/agents file by its stem.
    table = "\n".join(line for line in root.splitlines() if line.startswith("| "))
    name = path if path.startswith("web/") else Path(path).stem
    assert f"`{name}`" in table


def test_every_topic_file_is_listed() -> None:
    files = {f"docs/agents/{path.name}" for path in (REPO / "docs/agents").iterdir()}
    assert files | {"web/AGENTS.md"} == set(TOPICS.values())


def test_claude_code_loads_the_web_rules_in_their_folder() -> None:
    assert _text("web/CLAUDE.md") == "@AGENTS.md\n"
