# tests/docs/test_study_paths.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Exercise the study paths generator without importing Sphinx.

Each page lists our own model pages under the issuing body's topic names, with
the mark as an adjective and the notice, and no wording of a syllabus (ADR-0013
decision 12; ROADMAP section 5 "CFA Institute marks and content").
"""

from __future__ import annotations

import importlib
import re
import sys
import types
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

import pytest

from pyeconomics import registry

if TYPE_CHECKING:
    from collections.abc import Iterator
    from types import ModuleType

ROOT: Final = Path(__file__).resolve().parents[2]
EXTENSIONS: Final = ROOT / "docs" / "_ext"
#: Words that belong to curriculum content, which no page may hold.
CURRICULUM: Final = re.compile(
    r"learning (outcome|objective|module)|\bLOS\b|\breading\b|\bexam\b|curriculum",
    re.IGNORECASE,
)

MARK_WORDS: Final = ("cfa", "cipm", "gips", "garp", "frm", "caia", "cmt", "cqf")
#: A mark without its symbol, except as an issuing body's own name.
MARKS: Final = re.compile(
    r"\b(?:CFA(?!®| Institute)|CIPM(?!®)|CMT(?!®| Association)|CQF(?!®| Institute))\b"
)


@pytest.fixture
def generator(monkeypatch: pytest.MonkeyPatch) -> Iterator[ModuleType]:
    monkeypatch.syspath_prepend(str(EXTENSIONS))
    yield importlib.import_module("study_paths")
    sys.modules.pop("study_paths", None)
    sys.modules.pop("model_pages", None)


@pytest.fixture
def titles() -> dict[str, str]:
    return {model_id: registry.get(model_id).spec.title for model_id in registry.ids()}


def _load(generator: ModuleType) -> tuple[Any, ...]:
    syllabi: tuple[Any, ...] = sys.modules["model_pages"].syllabus_loader().load()
    assert generator.NOTICES
    return syllabi


def test_one_page_per_level_and_an_index(
    generator: ModuleType, titles: dict[str, str], tmp_path: Path
) -> None:
    syllabi = _load(generator)
    written = generator.write_pages(tmp_path, syllabi, titles)
    levels = sum(len(syllabus.levels) for syllabus in syllabi)
    assert len(written) == levels + 1
    assert (tmp_path / "index.md").is_file()
    for syllabus in syllabi:
        for level in syllabus.levels:
            page = tmp_path / syllabus.id / f"level-{level.level}.md"
            assert page.is_file()
            assert f"{level.title} <{syllabus.id}/level-{level.level}>" in (
                (tmp_path / "index.md").read_text("utf-8")
            )


def test_a_level_lists_every_topic_and_the_models_mapped_to_it(
    generator: ModuleType, titles: dict[str, str]
) -> None:
    for syllabus in _load(generator):
        for level in syllabus.levels:
            page = generator.render_level(syllabus, level, titles)
            topics = [t for t in syllabus.topics if t.level == level.level]
            assert [
                line[3:] for line in page.splitlines() if line.startswith("## ")
            ] == [t.title for t in topics]
            for topic in topics:
                section = page.split(f"## {topic.title}\n", 1)[1].split("\n## ", 1)[0]
                if topic.weight:
                    assert f"Weight: {topic.weight[0]}" in section
                else:
                    assert "Weight" not in section
                mapped = [
                    model_id
                    for model_id in syllabus.models
                    if topic in syllabus.topics_of(model_id)
                ]
                rows = re.findall(r"^\| .+ \| \{doc\}`([^ ]+) ", section, re.MULTILINE)
                assert rows == sorted(mapped)
                for model_id in mapped:
                    path = model_id.replace(".", "/")
                    assert f"</reference/models/{path}>" in section
                    domain, name = model_id.replace("_", "-").split(".")
                    url = f"https://pyeconomics.dev/models/{domain}/{name}/"
                    assert f"[Calculator]({url})" in section
                if not mapped:
                    assert "No model relates to this topic area yet" in section
                    assert "https://pyeconomics.dev/coverage/" in section


def test_a_topic_no_formula_serves_gives_the_plans_reason(
    generator: ModuleType, titles: dict[str, str], tmp_path: Path
) -> None:
    loader = sys.modules["model_pages"].syllabus_loader()
    unserved = {item.topic: item.reason for item in loader.load_plan().unserved}
    assert "analyst-program-2027:l1-ethics" in unserved
    generator.write_pages(tmp_path, _load(generator), titles, unserved)
    page = (tmp_path / "analyst-program-2027" / "level-1.md").read_text("utf-8")
    section = page.split("## Ethical and Professional Standards\n", 1)[1]
    section = section.split("\n## ", 1)[0]
    assert unserved["analyst-program-2027:l1-ethics"] in section
    assert "yet" not in section


def test_a_level_names_the_mark_as_an_adjective_with_the_notice(
    generator: ModuleType, titles: dict[str, str]
) -> None:
    for syllabus in _load(generator):
        for level in syllabus.levels:
            page = generator.render_level(syllabus, level, titles)
            assert page.startswith(f"# {syllabus.title}: {level.title}\n")
            assert MARKS.search(re.sub(r"\]\([^)]*\)", "]", page)) is None, page
            assert generator.NOTICES[syllabus.issuer] in page
            assert "not affiliated with" in page
            # One plain text link to the program's own page, and no other of theirs.
            assert re.findall(r"\]\((https://[^)]*)\)", page).count(syllabus.url) == 1
            assert page.count(syllabus.site) == 1
            assert "cover" not in page.replace("/coverage/", "")


def test_every_issuer_has_a_notice_on_the_notices_page(generator: ModuleType) -> None:
    text = (ROOT / "docs" / "notices.md").read_text("utf-8")
    assert {syllabus.issuer for syllabus in _load(generator)} == set(generator.NOTICES)
    for notice in generator.NOTICES.values():
        assert notice in text


def test_the_site_carries_the_notice_of_the_program_it_names(
    generator: ModuleType,
) -> None:
    links = (ROOT / "web" / "src" / "lib" / "links.ts").read_text("utf-8")
    joined = "".join(re.findall(r'^  "(.*?)"[ +;]*$', links, re.MULTILINE))
    text = generator.NOTICES["CFA Institute"].partition(". ")
    assert joined.startswith("CFA® and Chartered Financial Analyst® are registered")
    assert text[2] in joined


def test_the_index_gives_each_notice_once(
    generator: ModuleType,
) -> None:
    index = generator.render_index(_load(generator))
    for notice in generator.NOTICES.values():
        assert index.count(notice) == 1


def test_no_page_holds_curriculum_wording(
    generator: ModuleType, titles: dict[str, str], tmp_path: Path
) -> None:
    syllabi = _load(generator)
    for path in generator.write_pages(tmp_path, syllabi, titles):
        text = path.read_text("utf-8")
        for syllabus in syllabi:
            text = text.replace(syllabus.url, "")
        assert CURRICULUM.search(re.sub(r"\(https?://[^)]+\)", "", text)) is None, path


def test_no_page_path_carries_a_mark(
    generator: ModuleType, titles: dict[str, str], tmp_path: Path
) -> None:
    for path in generator.write_pages(tmp_path, _load(generator), titles):
        relative = path.relative_to(tmp_path).as_posix().lower()
        assert not any(mark in relative for mark in MARK_WORDS), relative


def test_another_issuer_gets_a_plain_notice(generator: ModuleType) -> None:
    other = types.SimpleNamespace(issuer="Another Body")
    assert generator.notice(other) == "pyeconomics is not affiliated with Another Body."


def test_a_rebuild_removes_only_stale_markdown(
    generator: ModuleType, titles: dict[str, str], tmp_path: Path
) -> None:
    (tmp_path / "old").mkdir()
    (tmp_path / "old" / "level-9.md").write_bytes(b"# Old\n")
    (tmp_path / "keep.txt").write_bytes(b"untouched")
    generator.write_pages(tmp_path, _load(generator), titles)
    assert not (tmp_path / "old" / "level-9.md").exists()
    assert (tmp_path / "keep.txt").read_bytes() == b"untouched"


def test_an_id_that_is_not_a_slug_cannot_write(
    generator: ModuleType, tmp_path: Path
) -> None:
    other = types.SimpleNamespace(id="../escape", levels=(), topics=(), models={})
    with pytest.raises(ValueError, match="neutral slug"):
        generator.write_pages(tmp_path / "root", (other,), {})
    assert not (tmp_path / "root").exists()


def test_setup_hook(generator: ModuleType, tmp_path: Path) -> None:
    fake = types.ModuleType("sphinx.errors")
    fake.ExtensionError = ValueError  # type: ignore[attr-defined]  # ty: ignore[missing-attribute]

    class App:
        srcdir = tmp_path
        callback: Any = None

        def connect(self, event: str, callback: Any) -> None:  # noqa: ANN401
            assert event == "builder-inited"
            self.callback = callback

    with pytest.MonkeyPatch.context() as patch:
        patch.setitem(sys.modules, "sphinx.errors", fake)
        app = App()
        assert generator.setup(app)["parallel_read_safe"]
        app.callback(app)
    assert (tmp_path / "study-paths" / "index.md").is_file()
    assert (tmp_path / "study-paths" / "analyst-program-2027" / "level-1.md").is_file()
