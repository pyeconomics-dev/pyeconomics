# docs/_ext/study_paths.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Generate the study paths from ``syllabi/`` (ADR-0013 decision 12).

One page per level of every syllabus cleared for publication (``CLEARED`` in
``scripts/web/syllabi.py``) lists, topic by topic, the models the crosswalk maps
to that topic: each model's documentation page and its page on the site. The
pages hold what the crosswalk holds, the issuing body's topic names and weights,
and our own pages: no wording of a syllabus ever reaches them. A program is named
as ADR-0016 decision 7 allows: as an adjective with its symbol, the issuing body
beside it, one link to the program's own page and the body's notice. A page's path
carries the syllabus's neutral id, never a mark (ROADMAP section 5 "CFA Institute
marks and content").
"""

from __future__ import annotations

import re
from collections import defaultdict
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING, Any, Final

from model_pages import COVERAGE_URL, syllabus_loader, web_url

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

#: What an issuing body's marks require, in ADR-0016 decision 7's words
#: (docs/notices.md carries them too). A new issuer's marks join here.
NOTICES: Final[Mapping[str, str]] = {
    "CFA Institute": (
        "CFA®, Chartered Financial Analyst® and CIPM® are registered trademarks owned "
        "by CFA Institute. pyeconomics is not affiliated with, endorsed by, or a Prep "
        "Provider of CFA Institute."
    ),
    "CMT Association": (
        "CMT® and Chartered Market Technician® are registered trademarks owned by CMT "
        "Association. pyeconomics is not affiliated with, endorsed by, or reviewed by "
        "CMT Association."
    ),
    "CQF Institute": (
        "CQF® is a trademark owned by CQF Institute. pyeconomics is not affiliated "
        "with, endorsed by, or reviewed by CQF Institute or Fitch Learning."
    ),
}


def notice(syllabus: Any) -> str:  # noqa: ANN401 - a syllabi.Syllabus, loaded by path
    """Return the non-affiliation notice a syllabus's pages carry."""
    issuer = syllabus.issuer
    return NOTICES.get(issuer, f"pyeconomics is not affiliated with {issuer}.")


def notices(syllabi: Sequence[Any]) -> list[str]:
    """Return each issuing body's notice once, in the syllabi's order."""
    return list(dict.fromkeys(notice(syllabus) for syllabus in syllabi))


def weight_text(topic: Any) -> str:  # noqa: ANN401 - a syllabi.Topic, loaded by path
    """Say the weight its issuing body publishes for a topic, or nothing."""
    if topic.weight is None:
        return ""
    least, most = topic.weight
    return f"Weight: {least}%." if least == most else f"Weight: {least} to {most}%."


def level_path(level: Any) -> str:  # noqa: ANN401 - a syllabi.Level, loaded by path
    """Return a level's page name: its number, never its title."""
    return f"level-{level.level}"


def _rows(
    model_ids: Sequence[str], titles: Mapping[str, str]
) -> list[str]:  # one model per row: its title, its reference page, its web page
    return [
        f"| {titles[model_id]} "
        f"| {{doc}}`{model_id} </reference/models/{model_id.replace('.', '/')}>` "
        f"| [Calculator]({web_url(model_id)}) |"
        for model_id in sorted(model_ids)
    ]


def render_level(
    syllabus: Any,  # noqa: ANN401 - a syllabi.Syllabus, loaded by path
    level: Any,  # noqa: ANN401 - a syllabi.Level, loaded by path
    titles: Mapping[str, str],
    unserved: Mapping[str, str] = MappingProxyType({}),
) -> str:
    """Return one level's page: per topic, the models that relate to it.

    ``unserved`` holds the catalog plan's reason for each topic no formula serves,
    by ``<syllabus id>:<topic id>``, so a page never promises a model for one.
    """
    models: dict[str, list[str]] = defaultdict(list)
    for model_id in syllabus.models:
        for topic in syllabus.topics_of(model_id):
            models[topic.id].append(model_id)
    lines = [
        f"# {syllabus.title}: {level.title}",
        "",
        (
            f"Our own model pages that relate to each {level.title} topic area of the "
            f"[{syllabus.title}]({syllabus.url}), with each model's reference page and "
            f"its calculator. The topic names are {syllabus.issuer}'s; every other "
            "page here is ours, and teaches the formulas in our own words. This is a "
            "list of models, not a course, and it holds none of the syllabus's own "
            "text."
        ),
        "",
    ]
    for topic in syllabus.topics:
        if topic.level != level.level:
            continue
        lines += [
            f"## {topic.title}",
            "",
        ]
        if weight := weight_text(topic):
            lines += [weight, ""]
        if models[topic.id]:
            lines += [
                "| Model | Reference | Web |",
                "| --- | --- | --- |",
                *_rows(models[topic.id], titles),
            ]
        elif reason := unserved.get(f"{syllabus.id}:{topic.id}"):
            lines.append(reason)
        else:
            lines.append(
                f"No model relates to this topic area yet: see <{COVERAGE_URL}>."
            )
        lines.append("")
    lines += [
        "---",
        "",
        notice(syllabus),
        "See {doc}`/notices`.",
        "",
    ]
    return "\n".join(lines)


def render_index(syllabi: Sequence[Any]) -> str:
    """Return the index: each syllabus and its levels, in a table of contents."""
    lines = [
        "# Study paths",
        "",
        (
            "Which of our model pages relate to which topic area of a syllabus, level "
            "by level. Each page is generated from a crosswalk in the repository: the "
            "topic names are the issuing body's, and the pages listed under them are "
            f"ours. The coverage matrix is at <{COVERAGE_URL}>."
        ),
        "",
    ]
    for syllabus in syllabi:
        lines += [
            "```{toctree}",
            ":maxdepth: 1",
            f":caption: {syllabus.title}",
            "",
            *(
                f"{level.title} <{syllabus.id}/{level_path(level)}>"
                for level in syllabus.levels
            ),
            "```",
            "",
        ]
    for text in notices(syllabi):
        lines += [text, ""]
    return "\n".join(lines)


def write_pages(
    root: Path,
    syllabi: Sequence[Any],
    titles: Mapping[str, str],
    unserved: Mapping[str, str] = MappingProxyType({}),
) -> tuple[Path, ...]:
    """Write the index and every level's page; remove stale generated Markdown.

    ``root`` is the dedicated, ignored generation directory. A syllabus's id is
    checked before any filesystem change, so it can name no other directory.
    """
    if any(not re.fullmatch(r"[a-z0-9-]+", syllabus.id) for syllabus in syllabi):
        message = "A syllabus id must be a neutral slug"
        raise ValueError(message)
    pages = {Path("index.md"): render_index(syllabi)}
    for syllabus in syllabi:
        for level in syllabus.levels:
            pages[Path(syllabus.id, f"{level_path(level)}.md")] = render_level(
                syllabus, level, titles, unserved
            )
    root.mkdir(parents=True, exist_ok=True)
    for stale in root.rglob("*.md"):
        if stale.relative_to(root) not in pages:
            stale.unlink()
    for relative, markdown in pages.items():
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(markdown.encode("utf-8"))
    return tuple(root / path for path in pages)


def setup(app: Any) -> dict[str, object]:  # noqa: ANN401
    """Install the builder hook; pure functions do not require Sphinx."""
    from sphinx.errors import ExtensionError  # noqa: PLC0415

    from pyeconomics import registry  # noqa: PLC0415

    def generate(application: Any) -> None:  # noqa: ANN401
        titles = {
            model_id: registry.get(model_id).spec.title for model_id in registry.ids()
        }
        try:
            loader = syllabus_loader()
            syllabi = loader.load()
            plan = loader.load_plan(syllabi=syllabi)
            write_pages(
                Path(application.srcdir) / "study-paths",
                syllabi,
                titles,
                {item.topic: item.reason for item in plan.unserved},
            )
        except ValueError as error:
            raise ExtensionError(str(error)) from error

    app.connect("builder-inited", generate)
    return {"version": "1", "parallel_read_safe": True, "parallel_write_safe": True}
