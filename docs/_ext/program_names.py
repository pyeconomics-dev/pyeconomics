# docs/_ext/program_names.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Fail a documentation build that names a program its issuer has not cleared.

ADR-0016 decision 7 names no program on a page of the documentation until its
issuer's terms allow it. ``scripts/web/syllabi.py`` holds the names
(``UNCLEARED_NAMES``) and the list of the syllabus files that are cleared, and every
HTML build is read back here: a card, a guide or a generated page that holds one of
those names fails it, however the name got there. The site has the same check
(``web/tests/site/``).
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING, Any

from model_pages import syllabus_loader

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence


def problems(root: Path, names: Sequence[str]) -> Iterator[str]:
    """Yield each built page under ``root`` that holds one of ``names`` as a word."""
    pattern = re.compile(rf"\b(?:{'|'.join(re.escape(name) for name in names)})\b")
    for page in sorted(root.rglob("*.html")):
        found = sorted(set(pattern.findall(page.read_text(encoding="utf-8"))))
        if found:
            yield f"{page.relative_to(root).as_posix()} names {', '.join(found)}"


def setup(app: Any) -> dict[str, object]:  # noqa: ANN401
    """Read every HTML build back; :func:`problems` needs no Sphinx."""
    from sphinx.errors import ExtensionError  # noqa: PLC0415

    def finish(application: Any, exception: Exception | None) -> None:  # noqa: ANN401
        if exception is not None or application.builder.format != "html":
            return
        found = list(
            problems(Path(application.outdir), syllabus_loader().UNCLEARED_NAMES)
        )
        if found:
            message = "a program its issuer has not cleared:\n" + "\n".join(found)
            raise ExtensionError(message)

    app.connect("build-finished", finish)
    return {"version": "1", "parallel_read_safe": True, "parallel_write_safe": True}
