# tests/docs/test_docs_conf.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""The documentation build's settings that a page's rendering depends on.

The first-model tutorial shows a model card through IPython's ``Markdown``;
MyST-NB parses such a cell output as CommonMark unless told otherwise, and the
card's ``$...$`` formulas then reached readers as raw LaTeX (found by the
maintainer on the published page, 2026-11-30).
"""

from __future__ import annotations

import ast
from pathlib import Path

CONF = Path(__file__).resolve().parents[2] / "docs" / "conf.py"


def _settings() -> dict[str, object]:
    found: dict[str, object] = {}
    for node in ast.parse(CONF.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1:
            target = node.targets[0]
            if isinstance(target, ast.Name):
                try:
                    found[target.id] = ast.literal_eval(node.value)
                except ValueError:
                    continue
    return found


def test_notebook_markdown_outputs_are_parsed_as_myst_with_math() -> None:
    settings = _settings()
    assert settings["nb_render_markdown_format"] == "myst"
    extensions = settings["myst_enable_extensions"]
    assert isinstance(extensions, list)
    assert {"dollarmath", "amsmath"} <= set(extensions)
