# tests/repo/test_phase05.py
# Copyright 2026 Nathan Ramos, CFA
# SPDX-License-Identifier: Apache-2.0
"""Phase 5's verification deliverables exist in the repository.

The pytest twin of ``scripts/verify-phase05.sh``'s Step 22 self-checks (static
checks 83-86), so the CI test matrix catches a missing deliverable on every
operating system. ``phase-verify.yml`` runs the script's own ``--fast`` mode,
whose other checks read tags and ``origin/main`` that a test checkout may lack.
"""

from __future__ import annotations

import re
import shutil
import subprocess  # nosec B404: runs git, a fixed executable, with fixed arguments
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = "scripts/verify-phase05.sh"
MODES = (
    "--fast",
    "--python",
    "--node",
    "--container",
    "--security",
    "--live",
    "--all",
    "--post",
)


def _script() -> str:
    return (REPO / SCRIPT).read_text(encoding="utf-8")


def test_roadmap_doc_exists() -> None:
    assert (REPO / "docs" / "roadmap" / "phase05-roadmap.md").is_file()


def test_qa_findings_doc_has_every_section() -> None:
    qa = (REPO / "docs" / "phase05-qa-findings.md").read_text(encoding="utf-8")
    for step in range(1, 23):
        assert re.search(rf"^## Step {step} - ", qa, re.MULTILINE), step
    for heading in (
        "Alarm evidence",
        "Phase 5 acceptance audit",
        "Pre-ship items and owners",
        "Final verification evidence",
    ):
        assert re.search(rf"^## {heading}", qa, re.MULTILINE), heading


def test_verify_script_exists_and_executable() -> None:
    assert (REPO / SCRIPT).is_file()
    assert (REPO / "scripts" / "verify_phase05_live.py").is_file()
    git = shutil.which("git")
    if git is None:
        pytest.skip("git is not on PATH")
    # Windows has no executable bit, so the git index mode is the proof.
    staged = subprocess.run(  # noqa: S603  # nosec B603: git, fixed arguments, no shell
        [git, "ls-files", "--stage", "--", SCRIPT],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert staged.split(" ", 1)[0] == "100755"


def test_verify_script_lists_every_mode() -> None:
    script = _script()
    accepted = re.search(r"^  (--fast \|[^)]*)\) ;;$", script, re.MULTILINE)
    assert accepted is not None
    assert {mode.strip() for mode in accepted[1].split("|")} == set(MODES)
    for mode in MODES[1:]:
        assert re.search(rf"^  {mode}\) ", script, re.MULTILINE), mode


def test_verify_script_numbers_its_checks_and_v_matrix() -> None:
    script = _script()
    numbers = [int(n) for n in re.findall(r"^  check (\d+) ", script, re.MULTILINE)]
    assert numbers == list(range(1, len(numbers) + 1))
    assert len(numbers) == 87  # Steps 1-21's checks and five self-checks
    reported = set(re.findall(r'\b(V\d+\.\d+) "', script))
    for group in range(1, 23):
        assert any(v.startswith(f"V{group}.") for v in reported), group


def test_phase_verify_matrix_includes_05() -> None:
    workflow = (REPO / ".github" / "workflows" / "phase-verify.yml").read_text(
        encoding="utf-8"
    )
    matrices = re.findall(r"^\s+phase:\s*\[(.*)\]\s*$", workflow, re.MULTILINE)
    assert len(matrices) >= 2  # the fast and security jobs
    assert all(
        all(f'"0{phase}"' in matrix for phase in range(1, 6)) for matrix in matrices
    )
