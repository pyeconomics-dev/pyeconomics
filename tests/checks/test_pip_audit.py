# tests/checks/test_pip_audit.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Unit tests for scripts/checks/pip_audit.py, the Python audit and its exceptions.

No test runs pip-audit: each hands the check an answer in `pip-audit --format json`'s
shape.
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import sys
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from types import ModuleType

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "checks" / "pip_audit.py"
LICENCES_SCRIPT = REPO / "scripts" / "checks" / "licences.py"
PILLOW_CVE = "CVE-2026-137940"
OTHER_CVE = "CVE-2026-999999"
TODAY = dt.date(2026, 12, 22)


def load_script(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


pip_audit = load_script("pip_audit_check", SCRIPT)
licences = load_script("licences_check_for_pip_audit", LICENCES_SCRIPT)


def vuln(
    identifier: str,
    *,
    fix_versions: list[str] | None = None,
    aliases: list[str] | None = None,
) -> dict[str, Any]:
    return {
        "id": identifier,
        "fix_versions": [] if fix_versions is None else fix_versions,
        "aliases": [] if aliases is None else aliases,
        "description": f"details for {identifier}",
    }


def answer(
    *packages: tuple[str, str, list[dict[str, Any]]],
    skipped: list[tuple[str, str]] | None = None,
) -> dict[str, Any]:
    deps: list[dict[str, Any]] = [
        {"name": name, "version": version, "vulns": vulns}
        for name, version, vulns in packages
    ]
    for name, reason in skipped or []:
        deps.append({"name": name, "skip_reason": reason})
    return {"dependencies": deps, "fixes": []}


def entry(**changes: object) -> str:
    values: dict[str, object] = {
        "advisory": f'"{PILLOW_CVE}"',
        "package": '"pillow"',
        "added": "2026-12-22",
        "expires": "2027-01-21",
        "issue": "500",
        "reason": '"No patched release; docs group only."',
    }
    values.update(changes)
    lines = [f"{key} = {value}" for key, value in values.items() if value is not None]
    return "[[exception]]\n" + "\n".join(lines) + "\n"


def exceptions(text: str | None = None) -> list[Any]:
    return list(pip_audit.read_exceptions(entry() if text is None else text))


def found(
    document: dict[str, Any], *, skipped_ok: frozenset[str] = frozenset()
) -> dict[Any, Any]:
    return dict(pip_audit.advisories(document, skipped_ok=skipped_ok))


def test_an_answer_extracts_every_vulnerability_with_canonical_name() -> None:
    document = answer(
        ("Pillow", "13.0.0", [vuln(PILLOW_CVE, aliases=["GHSA-rr9w-vmjp-9cg9"])]),
        ("docutils", "0.22.4", [vuln(OTHER_CVE, fix_versions=["0.23.1"])]),
        ("numpy", "2.4.0", []),
        skipped=[("pyeconomics", "no version specified")],
    )
    findings = found(document, skipped_ok=frozenset({"pyeconomics"}))
    assert sorted(findings) == [(PILLOW_CVE, "pillow"), (OTHER_CVE, "docutils")]
    assert findings[(PILLOW_CVE, "pillow")].aliases == ("GHSA-rr9w-vmjp-9cg9",)
    assert findings[(OTHER_CVE, "docutils")].fix_versions == ("0.23.1",)


def test_a_clean_answer_names_nothing() -> None:
    assert found(answer(("numpy", "2.4.0", []))) == {}


@pytest.mark.parametrize(
    "document",
    [
        {},
        {"dependencies": "not-a-list"},
        {"dependencies": [{"version": "1.0", "vulns": []}]},
        {"dependencies": [{"name": "x", "version": "1.0", "vulns": "bad"}]},
        {"dependencies": [{"name": "x", "version": "1.0", "vulns": [{"id": ""}]}]},
        {
            "dependencies": [
                {
                    "name": "x",
                    "version": "1.0",
                    "vulns": [{"id": OTHER_CVE, "fix_versions": "1.0", "aliases": []}],
                }
            ]
        },
    ],
)
def test_an_answer_that_cannot_be_read_fails(document: dict[str, Any]) -> None:
    with pytest.raises(pip_audit.AuditError):
        pip_audit.advisories(document)


def test_an_unexpected_skipped_package_fails() -> None:
    doc = answer(skipped=[("mystery-pkg", "Dependency not found on PyPI")])
    with pytest.raises(pip_audit.AuditError, match="was skipped by pip-audit"):
        pip_audit.advisories(doc, skipped_ok=frozenset({"pyeconomics"}))


def test_workspace_member_with_wrong_skip_reason_fails() -> None:
    doc = answer(skipped=[("pyeconomics", "network error")])
    with pytest.raises(pip_audit.AuditError, match="was skipped by pip-audit"):
        pip_audit.advisories(doc, skipped_ok=frozenset({"pyeconomics"}))


def test_the_exceptions_file_in_the_repository_reads_and_is_non_runtime() -> None:
    text = pip_audit.EXCEPTIONS.read_text(encoding="utf-8")
    lock = tomllib.loads((REPO / "uv.lock").read_text(encoding="utf-8"))
    pyproject = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    runtime = pip_audit.runtime_packages(lock, pyproject["project"]["name"])
    for item in pip_audit.read_exceptions(text):
        assert item.package not in runtime
        assert len(item.reason) > 80, "a reason says why, and what it reaches"


def test_runtime_packages_matches_licences_runtime_closure() -> None:
    lock = tomllib.loads((REPO / "uv.lock").read_text(encoding="utf-8"))
    project = licences.project_name(REPO)
    from_licences = frozenset(
        name
        for name, _ in licences.runtime_closure(lock, project, follow_markers=False)
    )
    assert pip_audit.runtime_packages(lock, project) == from_licences
    assert "pillow" not in from_licences
    assert "docutils" not in from_licences
    assert "numpy" in from_licences
    assert "sentry-sdk" in from_licences


def test_an_entry_reads_as_written() -> None:
    (item,) = exceptions()
    assert (item.advisory, item.package, item.issue) == (PILLOW_CVE, "pillow", 500)
    assert item.expires == dt.date(2027, 1, 21)


@pytest.mark.parametrize(
    ("changes", "rule"),
    [
        ({"advisory": '"BAD-ID"'}, "advisory"),
        ({"advisory": "7"}, "advisory"),
        ({"package": '""'}, "package"),
        ({"added": '"2026-12-22"'}, "added"),
        ({"expires": "2027-01-21T00:00:00"}, "expires"),
        ({"issue": "0"}, "issue"),
        ({"issue": "true"}, "issue"),
        ({"reason": '"  "'}, "reason"),
        ({"reason": None}, "the keys are"),
        ({"note": '"extra"'}, "the keys are"),
        ({"expires": "2026-12-22"}, "1 to 45 days"),
        ({"expires": "2027-02-06"}, "1 to 45 days"),
        ({"expires": "2026-12-01"}, "1 to 45 days"),
    ],
)
def test_a_bad_entry_fails(changes: dict[str, object], rule: str) -> None:
    with pytest.raises(pip_audit.AuditError, match=rule):
        exceptions(entry(**changes))


@pytest.mark.parametrize(
    "identifier",
    ["CVE-2026-137940", "GHSA-rr9w-vmjp-9cg9", "PYSEC-2026-42"],
)
def test_accepted_advisory_id_formats(identifier: str) -> None:
    (item,) = exceptions(entry(advisory=f'"{identifier}"'))
    assert item.advisory == identifier


def test_an_exception_runs_45_days_at_most() -> None:
    (item,) = exceptions(entry(expires="2027-02-05"))
    assert (item.expires - item.added).days == pip_audit.MAX_DAYS


def test_a_duplicate_advisory_fails() -> None:
    with pytest.raises(pip_audit.AuditError, match="twice"):
        exceptions(entry() + entry())


def test_a_file_that_does_not_parse_fails() -> None:
    with pytest.raises(pip_audit.AuditError, match="does not parse"):
        exceptions("[[exception]\n")


def test_an_empty_file_excepts_nothing() -> None:
    assert exceptions("# nothing\n") == []


def run_check(
    document: dict[str, Any],
    *,
    runtime: frozenset[str] = frozenset({"numpy", "sentry-sdk"}),
    listed: list[Any] | None = None,
    today: dt.date = TODAY,
) -> tuple[list[str], list[str]]:
    problems, applied = pip_audit.check(
        found(document),
        runtime,
        exceptions() if listed is None else listed,
        today,
    )
    return list(problems), list(applied)


def test_an_excepted_unpatched_non_runtime_advisory_passes() -> None:
    problems, applied = run_check(answer(("pillow", "13.0.0", [vuln(PILLOW_CVE)])))
    assert problems == []
    assert applied == [f"{PILLOW_CVE} (pillow 13.0.0) until 2027-01-21, issue #500"]


def test_an_advisory_no_exception_names_fails() -> None:
    problems, applied = run_check(
        answer(
            ("pillow", "13.0.0", [vuln(PILLOW_CVE)]),
            ("other", "1.0.0", [vuln(OTHER_CVE, fix_versions=["1.0.1"])]),
        )
    )
    assert len(problems) == 1
    assert OTHER_CVE in problems[0]
    assert "fixed in 1.0.1" in problems[0]
    assert "No exception names it" in problems[0]
    assert len(applied) == 1


def test_an_exception_never_covers_a_runtime_package() -> None:
    problems, applied = run_check(
        answer(("pillow", "13.0.0", [vuln(PILLOW_CVE)])),
        runtime=frozenset({"pillow"}),
    )
    assert applied == []
    assert len(problems) == 1
    assert "runtime closure" in problems[0]


def test_an_exception_fails_once_a_patched_release_exists() -> None:
    problems, applied = run_check(
        answer(("pillow", "13.0.0", [vuln(PILLOW_CVE, fix_versions=["13.0.1"])]))
    )
    assert applied == []
    assert len(problems) == 1
    assert "patched release exists (13.0.1)" in problems[0]


def test_an_exception_fails_the_day_after_it_expires() -> None:
    document = answer(("pillow", "13.0.0", [vuln(PILLOW_CVE)]))
    last_day = dt.date(2027, 1, 21)
    assert run_check(document, today=last_day)[0] == []
    problems, applied = run_check(document, today=last_day + dt.timedelta(days=1))
    assert applied == []
    assert len(problems) == 1
    assert "expired on 2027-01-21" in problems[0]
    assert "#500" in problems[0]


def test_an_exception_that_matches_nothing_fails() -> None:
    problems, applied = run_check(answer())
    assert applied == []
    expected = (
        f"the exception for {PILLOW_CVE} matches nothing: remove it from "
        "scripts/checks/pip_audit_exceptions.toml"
    )
    assert problems == [expected]


def test_an_exception_for_another_package_does_not_apply() -> None:
    problems, applied = run_check(answer(("other-pkg", "1.0.0", [vuln(PILLOW_CVE)])))
    assert applied == []
    assert len(problems) == 1
    assert "names the package 'pillow'" in problems[0]


class Completed:
    def __init__(self, stdout: str, stderr: str = "", returncode: int = 1) -> None:
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode


def test_the_audit_command_is_fixed_and_reads_json(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    commands: list[list[str]] = []

    def fake_run(command: list[str], **options: object) -> Completed:
        commands.append(command)
        assert options["check"] is False
        assert "shell" not in options
        return Completed('{"dependencies": [], "fixes": []}', returncode=0)

    monkeypatch.setattr(pip_audit.subprocess, "run", fake_run)
    document, code = pip_audit.audit("/fake/python")
    assert document == {"dependencies": [], "fixes": []}
    assert code == 0
    assert commands == [
        [
            "/fake/python",
            "-m",
            "pip_audit",
            "--locked",
            "--progress-spinner",
            "off",
            "--timeout",
            "60",
            "--format",
            "json",
            ".",
        ]
    ]


@pytest.mark.parametrize(
    ("result", "message"),
    [
        (Completed("not json", "network error", returncode=1), "printed no JSON"),
        (Completed("[]", returncode=0), "non-object JSON"),
        (Completed("", "connection timed out", returncode=2), "failed \\(exit 2\\)"),
    ],
)
def test_an_audit_that_did_not_run_fails(
    monkeypatch: pytest.MonkeyPatch, result: Completed, message: str
) -> None:
    monkeypatch.setattr(pip_audit.subprocess, "run", lambda *_a, **_k: result)
    with pytest.raises(pip_audit.AuditError, match=message):
        pip_audit.audit("/fake/python")


def test_main_rejects_unexpected_arguments(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert pip_audit.main(["extra"]) == 2
    assert "usage" in capsys.readouterr().err


def test_main_fails_when_nonzero_exit_has_no_findings(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    listed = tmp_path / "pip_audit_exceptions.toml"
    listed.write_bytes(b"# none\n")
    monkeypatch.setattr(pip_audit, "EXCEPTIONS", listed)
    monkeypatch.setattr(
        pip_audit, "audit", lambda _py: ({"dependencies": [], "fixes": []}, 1)
    )
    assert pip_audit.main([]) == 1
    assert "exited 1 with no findings" in capsys.readouterr().err


def test_main_passes_on_clean_answer(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    listed = tmp_path / "pip_audit_exceptions.toml"
    listed.write_bytes(b"# none\n")
    monkeypatch.setattr(pip_audit, "EXCEPTIONS", listed)
    monkeypatch.setattr(
        pip_audit,
        "audit",
        lambda _py: (
            answer(skipped=[("pyeconomics", "no version specified")]),
            0,
        ),
    )
    assert pip_audit.main([]) == 0
    assert "no vulnerability outside the reviewed exceptions" in capsys.readouterr().out


def test_the_gate_audits_through_the_check() -> None:
    """The pip-audit hook runs through pip_audit.py, never bare pip-audit."""
    hooks = (REPO / ".pre-commit-config.yaml").read_text(encoding="utf-8")
    assert "id: pip-audit\n" in hooks
    assert "entry: python scripts/checks/pip_audit.py\n" in hooks
    assert "repo: https://github.com/pypa/pip-audit" not in hooks
