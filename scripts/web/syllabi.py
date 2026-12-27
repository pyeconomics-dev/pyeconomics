# scripts/web/syllabi.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Load the syllabus crosswalks and the catalog plan in ``syllabi/``.

``syllabi/`` holds a JSON Schema (``schema.json``) and one TOML file per
syllabus version (ADR-0013 decision 12): its levels, one entry per level and
topic area (a neutral id, the displayed title, the level, a link to the issuing
body's page and, in format 2, the range of the exam it weighs where the issuer
publishes one), and per model id the topic ids the model relates to. The
crosswalk is repository data, never package structure (ROADMAP section 4 7.1),
so the wheel does not carry it: this one loader feeds both the site data export
(``export_site_data.py``) and the documentation's model pages and study paths
(``docs/_ext/model_pages.py``, ``study_paths.py``).

:func:`load` validates every file against the schema and then checks what a
schema cannot: the file is named for its id; levels and topic ids are unique;
each topic names a declared level; every link starts with the issuing body's
site; every model id is a registered model's canonical id; and every topic a
model names exists. Whatever the schema says, no string that is not a link may
be longer than a topic name (:data:`MAX_TEXT`), so no learning-outcome wording,
reading title or exam content can be stored, and no id or file name may carry an
issuer's mark (:data:`MARKS`; ROADMAP section 5 "CFA Institute marks and
content"). It refuses a file whose program ADR-0016 decision 7 has not cleared
(:data:`CLEARED`), so neither the site nor the documentation can name one. Any
problem raises :class:`SyllabusError`, which lists them all.

:func:`load_plan` reads the catalog plan, ``plan.toml`` (ADR-0016 decision 1),
which the syllabus loader skips by name: every formula family with its topics,
its targets and its status. ``plan.schema.json`` fixes its shape; the loader then
holds it to the registry, the syllabus files, the golden cases and the batches
(:func:`check_plan`), so a count read from it means what it says.
"""

from __future__ import annotations

import json
import re
import tomllib
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

if TYPE_CHECKING:
    from collections.abc import Collection, Iterable, Iterator, Mapping, Sequence

ROOT: Final = Path(__file__).resolve().parents[2]
SYLLABI: Final = ROOT / "syllabi"
SCHEMA: Final = SYLLABI / "schema.json"
PLAN: Final = SYLLABI / "plan.toml"
PLAN_SCHEMA: Final = SYLLABI / "plan.schema.json"
GOLDEN: Final = ROOT / "tests" / "golden"

#: The longest text a syllabus file may hold outside a link: a topic name.
MAX_TEXT: Final = 40

#: The syllabus files ADR-0016 decision 7 has cleared for publication, by id. The
#: site export and the documentation read no other: :func:`load` refuses one.
CLEARED: Final = (
    "analyst-program-2026",
    "analyst-program-2027",
    "performance-program-2027",
    "quant-program-2026",
    "technical-program-2026",
)

#: Every issuer's marks (ADR-0016 decision 7), which no id, file name or text of
#: the plan may hold, whatever its case.
MARKS: Final = ("cfa", "cipm", "gips", "garp", "frm", "caia", "cmt", "cqf")
_MARK: Final = re.compile("|".join(MARKS), re.IGNORECASE)

#: How a program decision 7 has not cleared is named. No built page of the site or
#: the documentation may hold one (web/tests/site/, docs/_ext/program_names.py).
UNCLEARED_NAMES: Final = (
    "CAIA",
    "Chartered Alternative Investment Analyst",
    "FRM",
    "Financial Risk Manager",
    "GARP",
    "Global Association of Risk Professionals",
)

#: Each batch step of the Phase 7 roadmap and the domains it builds.
BATCHES: Final[Mapping[int, tuple[str, ...]]] = {
    20: ("foundations", "econometrics"),
    21: ("fixed_income",),
    22: ("equity",),
    23: ("accounting",),
    24: ("corporate",),
    25: ("micro", "macro", "international"),
    26: ("derivatives",),
    28: ("alternatives",),
    29: ("fixed_income",),
    30: ("portfolio", "asset_pricing"),
    31: ("derivatives",),
    32: ("performance",),
    33: ("risk",),
    34: ("portfolio",),
    36: ("risk",),
    37: ("fixed_income",),
    38: ("derivatives",),
    39: ("econometrics",),
    40: ("econometrics",),
    41: ("macro",),
    42: ("international", "micro"),
    43: ("foundations", "asset_pricing"),
    44: ("alternatives",),
}
#: The step that releases each wave: a wave's batches come before it.
RELEASES: Final = (27, 35, 45)
#: The most entries one batch may build (ADR-0016 decision 4).
MAX_BATCH: Final = 20


class SyllabusError(ValueError):
    """A syllabus file breaks the format; ``problems`` lists every reason."""

    def __init__(self, problems: Sequence[str]) -> None:
        """Hold the problems and say how many there are."""
        self.problems = tuple(problems)
        super().__init__(
            f"{len(self.problems)} problem(s) in syllabi/:\n"
            + "\n".join(f"  {problem}" for problem in self.problems)
        )


@dataclass(frozen=True)
class Level:
    """One level of a syllabus."""

    level: int
    title: str
    url: str


@dataclass(frozen=True)
class Topic:
    """One topic area of one level."""

    id: str
    level: int
    title: str
    url: str
    weight: tuple[int, int] | None = None
    """The least and most of the exam it weighs, in percent, where published."""


@dataclass(frozen=True)
class Syllabus:
    """One syllabus version and the models that relate to each of its topics."""

    id: str
    title: str
    issuer: str
    site: str
    url: str
    checked: str
    levels: tuple[Level, ...]
    topics: tuple[Topic, ...]
    models: Mapping[str, tuple[str, ...]]

    def level(self, number: int) -> Level:
        """Return the level numbered ``number``."""
        return next(level for level in self.levels if level.level == number)

    def topics_of(self, model_id: str) -> tuple[Topic, ...]:
        """Return the topics ``model_id`` relates to, in the file's topic order."""
        named = set(self.models.get(model_id, ()))
        return tuple(topic for topic in self.topics if topic.id in named)

    def to_json(self) -> dict[str, Any]:
        """Describe the syllabus as the site data export writes it."""
        return {
            "id": self.id,
            "title": self.title,
            "issuer": self.issuer,
            "site": self.site,
            "url": self.url,
            "checked": self.checked,
            "levels": [vars(level) for level in self.levels],
            "topics": [
                {**vars(topic), "weight": topic.weight and list(topic.weight)}
                for topic in self.topics
            ],
            "models": {key: list(value) for key, value in sorted(self.models.items())},
        }


def _strings(value: object, path: str = "") -> Iterator[tuple[str, str]]:
    """Yield every string in a parsed document, keys included, with where it is."""
    if isinstance(value, str):
        yield path, value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield f"{path}/{key}", str(key)
            yield from _strings(item, f"{path}/{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from _strings(item, f"{path}/{index}")


def _schema_problems(document: Mapping[str, Any], schema: Path = SCHEMA) -> list[str]:
    from jsonschema import Draft202012Validator  # noqa: PLC0415

    validator = Draft202012Validator(json.loads(schema.read_bytes()))
    return [
        f"{'/'.join(str(part) for part in error.absolute_path) or '(root)'}: "
        f"{error.message}"
        for error in sorted(validator.iter_errors(document), key=str)
    ]


def _text_problems(document: Mapping[str, Any]) -> list[str]:
    """Return every string that is not a link but is longer than a topic name."""
    return [
        f"{where or '(root)'}: {len(text)} characters, longer than a topic name "
        f"({MAX_TEXT}): syllabi/ stores names, never curriculum wording"
        for where, text in _strings(document)
        if not text.startswith("https://") and len(text) > MAX_TEXT
    ]


def _structure_problems(document: Mapping[str, Any], name: str) -> list[str]:
    """Check the file's name and its ids, levels, topics and links."""
    problems: list[str] = []
    if document["id"] != name:
        problems.append(f"id {document['id']!r} is not the file's name {name!r}")
    if _MARK.search(name):
        problems.append(f"file name {name!r} carries a mark; file names stay neutral")
    ids = [document["id"], *(topic["id"] for topic in document["topics"])]
    problems += [
        f"id {i!r} carries a mark; ids stay neutral" for i in ids if _MARK.search(i)
    ]
    numbers = [level["level"] for level in document["levels"]]
    if len(set(numbers)) != len(numbers):
        problems.append("a level is declared twice")
    seen: set[str] = set()
    for topic in document["topics"]:
        if topic["id"] in seen:
            problems.append(f"topic {topic['id']!r} is declared twice")
        seen.add(topic["id"])
        if topic["level"] not in numbers:
            problems.append(
                f"topic {topic['id']!r} names level {topic['level']}, not declared"
            )
        least, most = topic.get("weight", (0, 0))
        if least > most:
            problems.append(f"topic {topic['id']!r} weighs from {least} to {most}")
    site = document["site"]
    problems += [
        f"{where}: {text} is not on the issuing body's site {site}"
        for where, text in _strings(document)
        if text.startswith("https://") and not text.startswith(site)
    ]
    return problems


def _model_problems(document: Mapping[str, Any], known: Collection[str]) -> list[str]:
    """Check each model id is registered and each topic it names declared."""
    topics = {topic["id"] for topic in document["topics"]}
    problems: list[str] = []
    for model_id, named in document["models"].items():
        if model_id not in known:
            problems.append(f"{model_id} is not a registered model's canonical id")
        problems += [
            f"{model_id} names topic {t!r}, not declared"
            for t in named
            if t not in topics
        ]
    return problems


def check(
    document: Mapping[str, Any], *, name: str, model_ids: Collection[str]
) -> list[str]:
    """Return every problem with one parsed syllabus file named ``name``."""
    problems = _schema_problems(document) + _text_problems(document)
    if problems:
        return problems
    return _structure_problems(document, name) + _model_problems(
        document, set(model_ids)
    )


def _registered() -> tuple[str, ...]:
    from pyeconomics import registry  # noqa: PLC0415

    return registry.ids()


def _topic(entry: Mapping[str, Any]) -> Topic:
    weight = entry.get("weight")
    return Topic(**{**entry, "weight": weight and (weight[0], weight[1])})


def load(
    directory: Path = SYLLABI, *, model_ids: Collection[str] | None = None
) -> tuple[Syllabus, ...]:
    """Load and check every syllabus file in ``directory``, sorted by id.

    The catalog plan is beside them and is no syllabus: it is skipped by name.

    Raises
    ------
    SyllabusError
        If any file breaks the format or is not cleared for publication, listing
        every problem of every file.
    """
    known = _registered() if model_ids is None else model_ids
    problems: list[str] = []
    found: list[Syllabus] = []
    for path in sorted(directory.glob("*.toml")):
        if path.name == PLAN.name:
            continue
        try:
            document = tomllib.loads(path.read_text(encoding="utf-8"))
        except tomllib.TOMLDecodeError as error:
            problems.append(f"{path.name}: not TOML: {error}")
            continue
        file_problems = check(document, name=path.stem, model_ids=known)
        if path.stem not in CLEARED:
            file_problems.append(
                "its program is not cleared for publication (ADR-0016 decision 7)"
            )
        problems += [f"{path.name}: {problem}" for problem in file_problems]
        if file_problems:
            continue
        found.append(
            Syllabus(
                id=document["id"],
                title=document["title"],
                issuer=document["issuer"],
                site=document["site"],
                url=document["url"],
                checked=document["checked"],
                levels=tuple(Level(**level) for level in document["levels"]),
                topics=tuple(_topic(topic) for topic in document["topics"]),
                models={key: tuple(value) for key, value in document["models"].items()},
            )
        )
    if problems:
        raise SyllabusError(problems)
    return tuple(found)


# --- the catalog plan (ADR-0016 decisions 1 to 4, 6 and 15) -------------------------


@dataclass(frozen=True)
class Target:
    """A set of formula families one release completes."""

    id: str
    release: int
    syllabus: str | None = None
    """The syllabus file whose topics it completes; none while its program has none."""


@dataclass(frozen=True)
class Check:
    """One recorded check of a model against something that is not the model."""

    kind: str
    date: str
    model_version: int
    cases: tuple[str, ...]
    library: str | None = None
    library_version: str | None = None
    evaluator: str | None = None


@dataclass(frozen=True)
class PlanEntry:
    """One formula family: what it serves and where it stands."""

    id: str
    title: str
    evidence: str
    status: str
    topics: tuple[str, ...] = ()
    targets: tuple[str, ...] = ()
    batch: int | None = None
    deferred: str | None = None
    checks: tuple[Check, ...] = ()

    @property
    def domain(self) -> str:
        """The domain: the id's first part."""
        return self.id.partition(".")[0]


@dataclass(frozen=True)
class Unserved:
    """A topic no formula serves, and why."""

    topic: str
    reason: str


@dataclass(frozen=True)
class Plan:
    """The catalog plan, its entries in the order the batches build them."""

    targets: tuple[Target, ...]
    entries: tuple[PlanEntry, ...]
    unserved: tuple[Unserved, ...]

    def batch(self, step: int) -> tuple[PlanEntry, ...]:
        """Return what one batch step builds, in the plan's order."""
        return tuple(entry for entry in self.entries if entry.batch == step)

    def of(self, target: str) -> tuple[PlanEntry, ...]:
        """Return the entries that count towards one target."""
        return tuple(entry for entry in self.entries if target in entry.targets)


@dataclass(frozen=True)
class Registered:
    """What the plan is held to of a registered model."""

    title: str
    version: int
    evidence: str | None
    cases: tuple[str, ...]
    """The names of its golden cases."""


def registered_models(golden: Path = GOLDEN) -> dict[str, Registered]:
    """Describe every registered model, with its golden cases' names."""
    from pyeconomics import registry  # noqa: PLC0415

    found = {}
    for model in registry.models():
        path = golden.joinpath(*model.id.split(".", 1)).with_suffix(".toml")
        cases = tomllib.loads(path.read_text(encoding="utf-8"))["cases"]
        found[model.id] = Registered(
            title=model.spec.title,
            version=model.spec.version,
            evidence=model.spec.evidence and str(model.spec.evidence),
            cases=tuple(str(case["id"]) for case in cases),
        )
    return found


def _twice(what: str, values: Iterable[str]) -> list[str]:
    return [
        f"{what} {value!r} is listed twice"
        for value, count in Counter(values).items()
        if count > 1
    ]


def _place_problems(document: Mapping[str, Any]) -> list[str]:
    """Check each planned entry's batch: it exists, builds the domain and has room."""
    release = {target["id"]: target["release"] for target in document["targets"]}
    problems = []
    for entry in document["entries"]:
        batch = entry.get("batch")
        late = [
            t for t in entry.get("targets", ()) if release.get(t, 0) <= (batch or 0)
        ]
        if "deferred" in entry:
            late = list(entry.get("targets", ()))
        problems += [
            f"{entry['id']}: target {t!r} needs it by Step {release.get(t)}"
            for t in late
        ]
        if batch is None:
            continue
        domain = entry["id"].partition(".")[0]
        if domain not in BATCHES.get(batch, ()):
            problems.append(f"{entry['id']}: Step {batch} is no batch of {domain}")
    sizes = Counter(e["batch"] for e in document["entries"] if "batch" in e)
    problems += [
        f"Step {step} builds {size} entries, over the {MAX_BATCH} a batch may hold"
        for step, size in sorted(sizes.items())
        if size > MAX_BATCH
    ]
    return problems


def _topic_problems(
    document: Mapping[str, Any], syllabi: Mapping[str, Syllabus]
) -> list[str]:
    """Hold every topic and target to the syllabus files."""
    known = {f"{s.id}:{topic.id}" for s in syllabi.values() for topic in s.topics}
    targets = {target["id"]: target.get("syllabus") for target in document["targets"]}
    problems = [
        f"target {name!r} names syllabus {syllabus!r}, which has no file"
        for name, syllabus in targets.items()
        if syllabus is not None and syllabus not in syllabi
    ]
    problems += [
        f"target {target['id']!r}: Step {target['release']} releases no wave"
        for target in document["targets"]
        if target["release"] not in RELEASES
    ]
    served: set[str] = set()
    for entry in document["entries"]:
        named = entry.get("topics", ())
        served.update(named)
        problems += [
            f"{entry['id']} names topic {t!r}, not declared"
            for t in named
            if t not in known
        ]
        problems += [
            f"{entry['id']} counts towards {t!r}, not declared"
            for t in entry.get("targets", ())
            if t not in targets
        ]
        # An entry relates to a target's topic exactly when it counts towards it.
        related = {t.partition(":")[0] for t in named}
        problems += [
            f"{entry['id']}: its topics and target {name!r} disagree"
            for name, syllabus in targets.items()
            if syllabus is not None
            and (syllabus in related) != (name in entry.get("targets", ()))
        ]
    reasons = [item["topic"] for item in document["unserved"]]
    problems += _twice("unserved topic", reasons)
    problems += [
        f"unserved topic {t!r} is not declared" for t in reasons if t not in known
    ]
    problems += [
        f"topic {t!r} is both served and unserved" for t in reasons if t in served
    ]
    needed = {
        f"{syllabus}:{topic.id}"
        for syllabus in targets.values()
        if syllabus in syllabi
        for topic in syllabi[syllabus].topics
    }
    problems += [
        f"topic {topic!r} has no entry and no reason"
        for topic in sorted(needed - served - set(reasons))
    ]
    return problems


def _check_problems(entry: Mapping[str, Any], model: Registered) -> list[str]:
    """Hold an entry's recorded checks to the model's version and golden cases."""
    name, checks = entry["id"], entry.get("checks", ())
    problems = [
        f"{name}: a check of version {check['model_version']}, but the model is at "
        f"version {model.version}: check it again"
        for check in checks
        if check["model_version"] != model.version
    ]
    checked = {case for check in checks for case in check["cases"]}
    problems += [
        f"{name}: checked case {case!r} is not one of its golden cases"
        for case in sorted(checked - set(model.cases))
    ]
    missing = [case for case in model.cases if case not in checked]
    if entry["status"] == "verified" and missing:
        problems.append(f"{name}: verified, but no check covers {', '.join(missing)}")
    if entry["status"] == "implemented" and not missing:
        problems.append(f"{name}: every golden case is checked, so it is verified")
    return problems


def _registry_problems(
    document: Mapping[str, Any],
    models: Mapping[str, Registered],
    syllabi: Mapping[str, Syllabus],
) -> list[str]:
    """Hold the plan to the registry: the two list the same built models."""
    problems = [
        f"{name} is registered but not in the plan"
        for name in sorted(set(models) - {entry["id"] for entry in document["entries"]})
    ]
    for entry in document["entries"]:
        name, model = entry["id"], models.get(entry["id"])
        built = entry["status"] != "planned"
        if model is None:
            if built:
                problems.append(f"{name} is {entry['status']} but not registered")
            continue
        if not built:
            problems.append(f"{name} is registered, so it is not planned")
            continue
        if entry["title"] != model.title:
            problems.append(f"{name}: its model's title is {model.title!r}")
        if entry["evidence"] != model.evidence:
            problems.append(f"{name}: its model's evidence is {model.evidence!r}")
        mapped = [
            f"{syllabus.id}:{topic.id}"
            for syllabus in syllabi.values()
            for topic in syllabus.topics_of(name)
        ]
        if sorted(entry.get("topics", ())) != sorted(mapped):
            problems.append(f"{name}: its topics are not those the syllabus files map")
        problems += _check_problems(entry, model)
    return problems


def check_plan(
    document: Mapping[str, Any],
    *,
    models: Mapping[str, Registered],
    syllabi: Sequence[Syllabus],
) -> list[str]:
    """Return every problem with a parsed plan."""
    problems = _schema_problems(document, PLAN_SCHEMA)
    problems += [
        f"{where or '(root)'}: {text!r} carries a mark; the plan names no program"
        for where, text in _strings(document)
        if _MARK.search(text)
    ]
    if problems:
        return problems
    files = {syllabus.id: syllabus for syllabus in syllabi}
    return [
        *_twice("target", (target["id"] for target in document["targets"])),
        *_twice("entry", (entry["id"] for entry in document["entries"])),
        *_place_problems(document),
        *_topic_problems(document, files),
        *_registry_problems(document, models, files),
    ]


def _entry(entry: Mapping[str, Any]) -> PlanEntry:
    return PlanEntry(
        **{
            **entry,
            "topics": tuple(entry.get("topics", ())),
            "targets": tuple(entry.get("targets", ())),
            "checks": tuple(
                Check(**{**check, "cases": tuple(check["cases"])})
                for check in entry.get("checks", ())
            ),
        }
    )


def load_plan(
    path: Path = PLAN,
    *,
    models: Mapping[str, Registered] | None = None,
    syllabi: Sequence[Syllabus] | None = None,
) -> Plan:
    """Load and check the catalog plan.

    Raises
    ------
    SyllabusError
        If the plan breaks its format or disagrees with the registry, the syllabus
        files, the golden cases or the batches, listing every problem.
    """
    document = tomllib.loads(path.read_text(encoding="utf-8"))
    problems = check_plan(
        document,
        models=registered_models() if models is None else models,
        syllabi=load() if syllabi is None else syllabi,
    )
    if problems:
        raise SyllabusError([f"{path.name}: {problem}" for problem in problems])
    return Plan(
        targets=tuple(Target(**target) for target in document["targets"]),
        entries=tuple(_entry(entry) for entry in document["entries"]),
        unserved=tuple(Unserved(**item) for item in document["unserved"]),
    )
