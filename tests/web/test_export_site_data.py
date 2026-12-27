# tests/web/test_export_site_data.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Tests for scripts/web/export_site_data.py, the data the web app builds from."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

from pyeconomics import registry
from pyeconomics.core.canonical import canonical_json
from pyeconomics.core.errors import MissingOptionalDependencyError, RegistryError
from pyeconomics.data import catalog
from pyeconomics.data import registry as provider_registry
from pyeconomics.mcp.headline import HEADLINE
from pyeconomics.surfaces.budgets import local_command
from pyeconomics.surfaces.problem_guide import EXIT_CODES, GUIDES
from pyeconomics.surfaces.problems import ROWS

if TYPE_CHECKING:
    from types import ModuleType

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "web" / "export_site_data.py"


def load_script() -> ModuleType:
    spec = importlib.util.spec_from_file_location("export_site_data", SCRIPT)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


export = load_script()


def read(path: Path) -> dict[str, Any]:
    document: dict[str, Any] = json.loads(path.read_bytes())
    return document


def test_the_default_output_is_the_web_apps_generated_directory() -> None:
    assert export.DEFAULT_OUT == export.ROOT / "web" / "src" / "data" / "generated"


def test_problems_hold_every_row_in_table_order() -> None:
    document = export.problems_document()
    assert document["format"] == export.SITE_DATA_FORMAT
    assert [p["slug"] for p in document["problems"]] == [row.slug for row in ROWS]
    first = document["problems"][0]
    assert first == {
        "slug": "invalid-input",
        "title": ROWS[0].title,
        "status": 422,
        "exit_code": 3,
        "type": "https://pyeconomics.dev/problems/invalid-input",
        "error": "InputError",
        "meaning": GUIDES["invalid-input"].meaning,
        "action": GUIDES["invalid-input"].action,
        "local_command": None,
    }
    budget = next(p for p in document["problems"] if p["slug"] == "budget-exceeded")
    assert budget["local_command"] == local_command("<model-id>")
    assert document["exit_codes"] == {str(k): v for k, v in EXIT_CODES.items()}


def test_sources_come_from_metadata_without_a_key_or_a_setting(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PYECONOMICS_DISABLED_PROVIDERS", "fred")
    document = export.sources_document()
    ids = [source["id"] for source in document["sources"]]
    infos = provider_registry.installed().infos()
    assert ids == sorted(info.id for info in infos)
    fred = next(s for s in document["sources"] if s["id"] == "fred")
    assert fred["licence"] == "library-only"
    assert fred["hosted"] is False
    assert fred["terms_url"].startswith("https://")
    assert fred["notice"]
    assert fred["key_variable"] == "FRED_API_KEY"
    for source in document["sources"]:
        assert set(source) == {
            "id",
            "name",
            "licence",
            "hosted",
            "snapshot_series",
            "terms_url",
            "terms_checked",
            "attribution",
            "notice",
            "llm_use",
            "storage",
            "key_variable",
            "key_required",
            "extra",
        }


def test_sources_count_their_series_in_the_snapshot_set() -> None:
    from pyeconomics.data.snapshots.set import snapshot_set  # noqa: PLC0415

    entries = snapshot_set().entries
    sources = {s["id"]: s for s in export.sources_document()["sources"]}
    assert sum(s["snapshot_series"] for s in sources.values()) == len(entries)
    for source in sources.values():
        expected = sum(1 for entry in entries if entry.provider == source["id"])
        assert source["snapshot_series"] == expected
        # Only a source hosted mode may serve is ever snapshotted.
        assert source["hosted"] or source["snapshot_series"] == 0
    assert sources["fred"]["snapshot_series"] == 0
    assert sources["treasury"]["snapshot_series"] > 0


def test_concepts_carry_candidates_and_hosted_availability() -> None:
    document = export.concepts_document()
    concepts = document["concepts"]
    assert [c["id"] for c in concepts] == sorted(c.id for c in catalog.concepts())
    treasury = next(c for c in concepts if c["id"] == "us.treasury.nominal_10y")
    assert [c["provider"] for c in treasury["candidates"]] == ["treasury", "fred"]
    assert treasury["hosted"] is True
    assert treasury["snapshot"] is True
    assert treasury["needs_window"] is True
    assert treasury["local_command"] == "pyeconomics data get us.treasury.nominal_10y"
    for concept in concepts:
        assert concept["hosted"] is any(c["hosted"] for c in concept["candidates"])
        # The snapshot keeps every hosted-safe originator series that may be
        # stored, so no concept is served that hosted mode may not use.
        assert not concept["snapshot"] or concept["hosted"]
    sep = next(c for c in concepts if c["id"] == "us.sep.unemployment")
    assert [p["name"] for p in sep["parameters"]] == ["meeting", "year"]
    assert all(p["example"] for p in sep["parameters"])
    french = next(c for c in concepts if c["id"] == "factors.ff3.us.monthly")
    assert (french["hosted"], french["snapshot"]) == (False, False)


def test_a_reference_rates_concept_carries_the_new_york_feds_disclaimer() -> None:
    """The Terms of Use ask for it wherever a rate's name is used (#406)."""
    from pyeconomics.data.providers import nyfed  # noqa: PLC0415

    concepts = {c["id"]: c for c in export.concepts_document()["concepts"]}
    assert concepts["us.policy_rate.effective"]["disclaimers"] == [
        nyfed.PRODUCT_DISCLAIMER
    ]
    others = [i for i, c in concepts.items() if c["disclaimers"]]
    assert others == ["us.policy_rate.effective"]
    # The New York Fed's research series (r*) are not reference rates.
    assert concepts["us.neutral_rate.laubach_williams"]["disclaimers"] == []
    assert nyfed.product_disclaimer("hlw") is None
    # The text the page prints ends each reference rate's own notice.
    for rate in ("sofr", "effr", "obfr", "tgcr", "bgcr"):
        assert nyfed.PRODUCT_DISCLAIMER in nyfed._reference_notice(rate)  # noqa: SLF001


def test_the_snapshot_concepts_are_the_sets_and_their_derived_concepts() -> None:
    from pyeconomics.data.catalog.definitions import Derived  # noqa: PLC0415
    from pyeconomics.data.snapshots.set import snapshot_set  # noqa: PLC0415

    served = export.snapshot_concepts()
    answered = {c for entry in snapshot_set().entries for c in entry.concepts}
    assert answered <= served
    for concept_id in served - answered:
        derived = [
            c for c in catalog.get(concept_id).candidates if isinstance(c, Derived)
        ]
        assert any(
            all(operand.concept in served for operand in candidate.operands)
            for candidate in derived
        )
    assert "us.fiscal.debt_to_gdp" in served - answered


def test_surfaces_name_each_models_route_tool_and_command() -> None:
    openapi: dict[str, Any] = {
        "paths": {
            f"/v1/models/{i}/run": {"get": {}, "post": {}} for i in registry.ids()
        }
    }
    document = export.surfaces_document(openapi)
    models = {entry["id"]: entry for entry in document["models"]}
    assert list(models) == sorted(registry.ids())
    assert models["fixed_income.duration"] == {
        "id": "fixed_income.duration",
        "rest": "/v1/models/fixed_income.duration/run",
        "methods": ["GET", "POST"],
        "mcp_tool": "fixed_income_duration",
        "cli": "pyeconomics models run fixed_income.duration",
        "profiles": [],
    }
    assert {i for i, m in models.items() if m["mcp_tool"]} == set(HEADLINE)


def test_surfaces_say_which_bound_fields_hosted_mode_can_serve() -> None:
    openapi: dict[str, Any] = {
        "paths": {f"/v1/models/{i}/run": {"post": {}} for i in registry.ids()}
    }
    models = {m["id"]: m for m in export.surfaces_document(openapi)["models"]}
    cape = models["equity.cape"]["profiles"]
    assert [p["profile"] for p in cape] == ["default", "nominal"]
    default = cape[0]
    assert default["hosted"] is False
    fields = {f["field"]: f["hosted"] for f in default["fields"]}
    assert fields["price"] is False  # Shiller's data is library-only
    assert fields["real_yield"] is True  # Treasury's is hosted-safe
    policy = next(
        p for p in models["macro.policy_rule"]["profiles"] if p["profile"] == "default"
    )
    assert policy["hosted"] is True
    for model in registry.models():
        profiles = models[model.id]["profiles"]
        bound = {(b.profile, b.field) for b in model.spec.bindings}
        listed = {(p["profile"], f["field"]) for p in profiles for f in p["fields"]}
        assert listed == bound
        for profile in profiles:
            assert profile["hosted"] is all(f["hosted"] for f in profile["fields"])


GOLDEN_TOML = """model = "fixed_income.duration"

[[cases]]
id = "dated"

[cases.inputs]
calculation = "macaulay_modified"
settlement = 2026-01-15
maturity = 2036-01-15
coupon_rate = 0.045
yield_to_maturity = 0.045

[[cases]]
id = "refused"
inputs = { calculation = "macaulay_modified", coupon_rate = 7.0 }
"""


def golden_dir(root: Path) -> Path:
    (root / "golden" / "fixed_income").mkdir(parents=True)
    (root / "golden" / "fixed_income" / "duration.toml").write_text(
        GOLDEN_TOML, encoding="utf-8"
    )
    return root / "golden"


def test_golden_holds_each_cases_json_inputs_and_the_python_apis_answer(
    tmp_path: Path,
) -> None:
    import pyeconomics  # noqa: PLC0415

    document = export.golden_document(golden_dir(tmp_path))
    assert document["format"] == export.SITE_DATA_FORMAT
    dated, refused = document["cases"]
    assert dated["model"] == "fixed_income.duration"
    assert dated["case"] == "dated"
    assert dated["inputs"]["settlement"] == "2026-01-15"
    assert dated["status"] == 200
    assert (
        dated["body"]
        == pyeconomics.run("fixed_income.duration", dated["inputs"]).to_json()
    )
    assert refused["status"] == 422
    problem = json.loads(refused["body"])
    assert problem["type"].endswith("/invalid-input")


def test_golden_reads_every_case_of_the_repository() -> None:
    import tomllib  # noqa: PLC0415

    files = sorted(export.GOLDEN.rglob("*.toml"))
    expected = sum(len(tomllib.loads(f.read_text("utf-8"))["cases"]) for f in files)
    assert expected >= 354
    # Counting is enough here: the web parity suite runs every case.
    assert len(files) == len(set(registry.ids()))


def test_surfaces_refuse_a_model_with_no_run_route() -> None:
    with pytest.raises(RegistryError, match="has no run route"):
        export.surfaces_document({"paths": {}})


def test_syllabi_come_from_the_one_loader() -> None:
    document = export.syllabi_document()
    assert document["format"] == export.SITE_DATA_FORMAT
    (syllabus,) = document["syllabi"]
    assert syllabus["id"] == "analyst-program-2027"
    assert sorted(syllabus["models"]) == sorted(registry.ids())
    assert export.syllabus_loader() is export.syllabus_loader()


def test_the_site_reads_a_named_part_of_the_cleared_files() -> None:
    # catalog.ts refuses a second syllabus until Phase 7 Step 12's filter.
    assert export.SITE_SYLLABI == ("analyst-program-2027",)
    assert set(export.SITE_SYLLABI) <= set(export.syllabus_loader().CLEARED)


def test_documents_are_deterministic() -> None:
    for build in (
        export.problems_document,
        export.sources_document,
        export.concepts_document,
        export.syllabi_document,
    ):
        assert canonical_json(build()) == canonical_json(build())


def test_write_site_data_writes_canonical_files_and_removes_stale_ones(
    tmp_path: Path,
) -> None:
    (tmp_path / "stale.json").write_text("{}")
    (tmp_path / "keep.txt").write_text("not ours")
    golden = golden_dir(tmp_path / "source")
    written = export.write_site_data(tmp_path, figures=False, golden=golden)
    assert [path.name for path in written] == list(export.FILES)
    assert not (tmp_path / "stale.json").exists()
    assert (tmp_path / "keep.txt").exists()
    for path in written:
        body = path.read_bytes()
        # A large whole-number double reads back as an int (core/canonical.py).
        assert body == canonical_json(json.loads(body, parse_int=float))
    document = read(tmp_path / "registry.json")
    assert [m["id"] for m in document["models"]] == [m.id for m in registry.models()]
    assert all(m["example_figure"] is None for m in document["models"])
    assert read(tmp_path / "openapi.json")["openapi"].startswith("3.1")
    syllabi = read(tmp_path / "syllabi.json")["syllabi"]
    assert [s["id"] for s in syllabi] == ["analyst-program-2027"]
    surfaces = read(tmp_path / "surfaces.json")["models"]
    assert [m["id"] for m in surfaces] == [m.id for m in registry.models()]
    assert [c["case"] for c in read(tmp_path / "golden.json")["cases"]] == [
        "dated",
        "refused",
    ]
    first = {path.name: path.read_bytes() for path in written}
    export.write_site_data(tmp_path, figures=False, golden=golden)
    assert {path.name: path.read_bytes() for path in written} == first


def test_main_names_the_missing_server_extra(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def missing(_out: Path) -> tuple[Path, ...]:
        package = "fastapi"
        raise MissingOptionalDependencyError(package, extra="server")

    monkeypatch.setattr(export, "write_site_data", missing)
    assert export.main(["--out", str(tmp_path)]) == 1
    assert "--all-extras" in capsys.readouterr().err


def test_main_prints_the_files_it_wrote(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr(
        export, "write_site_data", lambda out: tuple(out / n for n in export.FILES)
    )
    assert export.main(["--out", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines() == [
        str(tmp_path / name) for name in export.FILES
    ]
