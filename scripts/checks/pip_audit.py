# scripts/checks/pip_audit.py
# Copyright 2026 Pyeconomics LLC
# SPDX-License-Identifier: Apache-2.0
"""Audit pylock.toml with pip-audit, applying reviewed and dated exceptions.

`pip-audit --locked .` fails on any known vulnerability in `pylock.toml`, and
has no built-in way to accept one with an expiry date or a runtime-closure
guard. An advisory with no patched release in a build, test or docs tool then
fails every commit and every pull request until its maintainers publish a fix
(issue #500, mirroring `scripts/checks/npm_audit.py` for Node).

This check runs `pip-audit --locked --format json .` and applies
`scripts/checks/pip_audit_exceptions.toml`, the Python audit's only escape
hatch:

- any vulnerability that no exception names fails, as before;
- an exception covers non-runtime tools only. This check computes the full
  cross-platform runtime closure from `uv.lock` (project dependencies, every
  optional extra and `RUNTIME_GROUPS`, matching `scripts/checks/licences.py`),
  and any finding in a runtime package fails whatever the file says;
- an exception refuses any advisory that has a patched release (`fix_versions`
  non-empty): upgrade the dependency and remove the entry instead;
- an exception fails after its `expires` date, which is at most 45 days after
  the day it was added, so it is read again or removed;
- an exception that matches nothing fails: remove it once the fix is in the
  lockfile.

A failure to run `pip-audit`, a skipped non-workspace package, or an answer
this check cannot read fails closed.

Usage, from the repository root (the `pip-audit` prek hook runs it):

    python scripts/checks/pip_audit.py
"""

from __future__ import annotations

import datetime as dt
import json
import re
import subprocess  # nosec B404 # runs pip-audit with a fixed argument list
import sys
import tomllib
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from packaging.utils import canonicalize_name

REPO = Path(__file__).resolve().parents[2]
EXCEPTIONS = REPO / "scripts" / "checks" / "pip_audit_exceptions.toml"
UV_LOCK = REPO / "uv.lock"
PYPROJECT = REPO / "pyproject.toml"

#: The longest an exception may run before it is read again.
MAX_DAYS = 45
#: Seconds `pip-audit` waits for PyPI / OSV (issue #364).
TIMEOUT_SECONDS = 60
#: Advisory identifiers accepted in pip_audit_exceptions.toml.
ADVISORY_ID = re.compile(
    r"^(?:CVE-\d{4}-\d{4,}|GHSA(-[23456789cfghjmpqrvwx]{4}){3}|PYSEC-\d{4}-\d+)$"
)
KEYS = frozenset({"advisory", "package", "added", "expires", "issue", "reason"})
PROJECT_CHECKOUT = ({"editable": "."}, {"virtual": "."})
#: Dependency groups a deployed service runs (held equal to licences.py).
RUNTIME_GROUPS = ("hosted",)
#: Expected skip reason for editable/workspace packages in `pylock.toml`.
WORKSPACE_SKIP_REASON = "no version specified"


class AuditError(Exception):
    """The audit could not be run or read: the check fails closed."""


@dataclass(frozen=True, slots=True)
class Advisory:
    """One vulnerability `pip-audit --format json` reports against a package."""

    id: str
    package: str
    version: str
    fix_versions: tuple[str, ...]
    aliases: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class AuditException:
    """One reviewed entry of pip_audit_exceptions.toml."""

    advisory: str
    package: str
    added: dt.date
    expires: dt.date
    issue: int
    reason: str


def workspace_members(root: Path) -> frozenset[str]:
    """Return canonicalized names of the root project and its workspace members."""
    pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    names = {canonicalize_name(pyproject["project"]["name"])}
    for member in (
        pyproject.get("tool", {}).get("uv", {}).get("workspace", {}).get("members", [])
    ):
        member_toml = root / member / "pyproject.toml"
        data = tomllib.loads(member_toml.read_text(encoding="utf-8"))
        names.add(canonicalize_name(data["project"]["name"]))
    return frozenset(names)


def _resolve(
    by_name: dict[str, list[dict[str, Any]]], edge: dict[str, Any]
) -> dict[str, Any]:
    candidates = [
        pkg
        for pkg in by_name.get(canonicalize_name(edge["name"]), [])
        if edge.get("version", pkg.get("version")) == pkg.get("version")
        and edge.get("source", pkg.get("source")) == pkg.get("source")
    ]
    if len(candidates) != 1:
        msg = f"uv.lock: cannot resolve the dependency on {edge['name']!r}"
        raise AuditError(msg)
    return candidates[0]


def runtime_packages(lock: dict[str, Any], project: str) -> frozenset[str]:
    """Return canonicalized names in the cross-platform runtime closure of uv.lock.

    Follows the root project's dependencies, all optional extras and
    `RUNTIME_GROUPS` across every platform marker, matching
    `scripts/checks/licences.py`'s `runtime_closure(..., follow_markers=False)`.
    """
    project_key = canonicalize_name(project)
    by_name: dict[str, list[dict[str, Any]]] = {}
    for package in lock.get("package", []):
        by_name.setdefault(canonicalize_name(package["name"]), []).append(package)

    roots = [
        pkg
        for pkg in by_name.get(project_key, [])
        if pkg.get("source") in PROJECT_CHECKOUT
    ]
    if len(roots) != 1:
        msg = f"uv.lock holds no editable or virtual {project_key!r} package"
        raise AuditError(msg)
    root = roots[0]
    root_id = (project_key, root.get("version"))

    edges = list(root.get("dependencies", []))
    extras = root.get("optional-dependencies", {})
    for extra in extras.values():
        edges.extend(extra)
    groups = root.get("dev-dependencies", {})
    for group in RUNTIME_GROUPS:
        edges.extend(groups.get(group, []))

    queue: deque[dict[str, Any]] = deque(edges)
    expanded = {(root_id, None)} | {(root_id, extra) for extra in extras}
    names: set[str] = set()

    while queue:
        edge = queue.popleft()
        package = _resolve(by_name, edge)
        name = canonicalize_name(edge["name"])
        key = (name, package.get("version"))
        if key != root_id:
            names.add(name)
        for part in (None, *edge.get("extra", [])):
            if (key, part) in expanded:
                continue
            expanded.add((key, part))
            if part is None:
                queue.extend(package.get("dependencies", []))
            else:
                queue.extend(package.get("optional-dependencies", {}).get(part, []))
    return frozenset(names)


def _parse_vuln(package: str, version: str, vuln: object) -> Advisory:
    if not isinstance(vuln, dict) or not isinstance(vuln.get("id"), str):
        msg = f"a vulnerability entry for {package!r} is malformed"
        raise AuditError(msg)
    identifier = vuln["id"].strip()
    if not identifier:
        msg = f"a vulnerability entry for {package!r} has an empty id"
        raise AuditError(msg)
    fix_raw = vuln.get("fix_versions", [])
    aliases_raw = vuln.get("aliases", [])
    if not isinstance(fix_raw, list) or not isinstance(aliases_raw, list):
        msg = f"{identifier} ({package}) holds invalid fix_versions or aliases"
        raise AuditError(msg)
    return Advisory(
        id=identifier,
        package=package,
        version=version,
        fix_versions=tuple(str(v) for v in fix_raw),
        aliases=tuple(str(a) for a in aliases_raw),
    )


def advisories(
    document: dict[str, Any], *, skipped_ok: frozenset[str] = frozenset()
) -> dict[tuple[str, str], Advisory]:
    """Return every finding in a `pip-audit --format json` answer.

    Keyed by `(advisory_id, canonical_package)`. Rejects unreadable JSON shapes
    and any unexpected skipped dependency.
    """
    dependencies = document.get("dependencies")
    if not isinstance(dependencies, list):
        msg = "the answer holds no `dependencies` list to read"
        raise AuditError(msg)
    found: dict[tuple[str, str], Advisory] = {}
    for entry in dependencies:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            msg = "a dependency entry in the pip-audit answer is malformed"
            raise AuditError(msg)
        package = canonicalize_name(entry["name"])
        skip_reason = entry.get("skip_reason")
        if skip_reason is not None:
            if package not in skipped_ok or skip_reason != WORKSPACE_SKIP_REASON:
                msg = (
                    f"{package} was skipped by pip-audit ({skip_reason!r}) and "
                    "could not be audited"
                )
                raise AuditError(msg)
            continue
        version = str(entry.get("version", ""))
        vulns = entry.get("vulns")
        if not isinstance(vulns, list):
            msg = f"dependency {package!r} holds no `vulns` list"
            raise AuditError(msg)
        for vuln in vulns:
            parsed = _parse_vuln(package, version, vuln)
            found[(parsed.id, package)] = parsed
    return found


def read_exceptions(text: str) -> list[AuditException]:
    """Parse and check pip_audit_exceptions.toml; raise AuditError on a bad entry."""
    try:
        entries = tomllib.loads(text).get("exception", [])
    except tomllib.TOMLDecodeError as error:
        msg = f"pip_audit_exceptions.toml does not parse: {error}"
        raise AuditError(msg) from error
    if not isinstance(entries, list):
        msg = "pip_audit_exceptions.toml: `exception` must be an array of tables"
        raise AuditError(msg)
    result: list[AuditException] = []
    seen: set[str] = set()
    for number, entry in enumerate(entries, start=1):
        where = f"pip_audit_exceptions.toml, exception {number}"
        if not isinstance(entry, dict) or set(entry) != KEYS:
            msg = f"{where}: the keys are {', '.join(sorted(KEYS))}, all of them"
            raise AuditError(msg)
        advisory = entry["advisory"]
        added, expires = entry["added"], entry["expires"]
        problems = [
            (
                not isinstance(advisory, str) or not ADVISORY_ID.fullmatch(advisory),
                "`advisory` is a CVE, GHSA or PYSEC identifier",
            ),
            (
                not isinstance(entry["package"], str) or not entry["package"].strip(),
                "`package` names the package the advisory is filed against",
            ),
            (
                type(added) is not dt.date or type(expires) is not dt.date,
                "`added` and `expires` are dates (2026-12-22, unquoted)",
            ),
            (
                type(entry["issue"]) is not int or entry["issue"] < 1,
                "`issue` is the number of the issue that tracks the advisory",
            ),
            (
                not isinstance(entry["reason"], str) or not entry["reason"].strip(),
                "`reason` says why the advisory cannot be fixed yet",
            ),
        ]
        for failed, rule in problems:
            if failed:
                msg = f"{where}: {rule}"
                raise AuditError(msg)
        if not 0 < (expires - added).days <= MAX_DAYS:
            msg = f"{where}: `expires` is 1 to {MAX_DAYS} days after `added`"
            raise AuditError(msg)
        if advisory in seen:
            msg = f"pip_audit_exceptions.toml names {advisory} twice"
            raise AuditError(msg)
        seen.add(advisory)
        result.append(
            AuditException(
                advisory=advisory,
                package=canonicalize_name(entry["package"]),
                added=added,
                expires=expires,
                issue=entry["issue"],
                reason=entry["reason"],
            )
        )
    return result


def check(
    findings: dict[tuple[str, str], Advisory],
    runtime: frozenset[str],
    exceptions: list[AuditException],
    today: dt.date,
) -> tuple[list[str], list[str]]:
    """Return the problems that fail the audit, and the exceptions it applied."""
    problems: list[str] = []
    applied: list[str] = []
    by_id = {item.advisory: item for item in exceptions}
    matched: set[str] = set()

    for (_, _), advisory in sorted(findings.items()):
        alias_note = f" ({', '.join(advisory.aliases)})" if advisory.aliases else ""
        described = (
            f"{advisory.id}{alias_note} in {advisory.package} {advisory.version}"
        )
        excepted = by_id.get(advisory.id)
        if excepted is None:
            fix_note = (
                f"; fixed in {', '.join(advisory.fix_versions)}"
                if advisory.fix_versions
                else "; no patched release yet"
            )
            problems.append(f"{described}{fix_note}. No exception names it")
            continue
        matched.add(advisory.id)
        if excepted.package != advisory.package:
            problems.append(
                f"{described}. Its exception names the package {excepted.package!r}"
            )
        elif advisory.package in runtime:
            problems.append(
                f"{described}. It is in the runtime closure (project, extras or "
                "hosted group), which no exception covers"
            )
        elif advisory.fix_versions:
            fixes = ", ".join(advisory.fix_versions)
            problems.append(
                f"{described}. A patched release exists ({fixes}): upgrade "
                f"{advisory.package} and remove its exception from "
                "scripts/checks/pip_audit_exceptions.toml"
            )
        elif today > excepted.expires:
            problems.append(
                f"{described}. Its exception expired on {excepted.expires}: read "
                f"issue #{excepted.issue}, then renew it in a reviewed pull request "
                "or remove what holds the package"
            )
        else:
            applied.append(
                f"{advisory.id} ({advisory.package} {advisory.version}) until "
                f"{excepted.expires}, issue #{excepted.issue}"
            )

    problems += [
        f"the exception for {identifier} matches nothing: remove it from "
        "scripts/checks/pip_audit_exceptions.toml"
        for identifier in sorted(set(by_id) - matched)
    ]
    return problems, applied


def audit(python: str) -> tuple[dict[str, Any], int]:
    """Run `pip-audit --locked --format json .` and return `(document, returncode)`."""
    command = [
        python,
        "-m",
        "pip_audit",
        "--locked",
        "--progress-spinner",
        "off",
        "--timeout",
        str(TIMEOUT_SECONDS),
        "--format",
        "json",
        ".",
    ]
    # bandit B603 / ruff S603: the arguments are fixed, `python` is the running
    # interpreter (`sys.executable`) inside the prek hook environment, and no
    # shell is involved. pip-audit exits 1 when it finds vulnerabilities.
    result = subprocess.run(  # nosec B603  # noqa: S603
        command, capture_output=True, text=True, encoding="utf-8", check=False, cwd=REPO
    )
    if result.returncode not in {0, 1}:
        detail = (result.stderr or result.stdout).strip().splitlines()
        summary = detail[-1] if detail else f"exit {result.returncode}"
        msg = f"`pip-audit` failed (exit {result.returncode}): {summary}"
        raise AuditError(msg)
    try:
        document = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        detail = result.stderr.strip().splitlines()
        hint = f": {detail[-1]}" if detail else ""
        msg = f"`pip-audit` printed no JSON (exit {result.returncode}){hint}"
        raise AuditError(msg) from error
    if not isinstance(document, dict):
        msg = (
            f"`pip-audit` answered a non-object JSON payload (exit {result.returncode})"
        )
        raise AuditError(msg)
    return document, result.returncode


def _load_findings() -> tuple[
    dict[tuple[str, str], Advisory], frozenset[str], list[AuditException]
]:
    exceptions = read_exceptions(EXCEPTIONS.read_text(encoding="utf-8"))
    lock = tomllib.loads(UV_LOCK.read_text(encoding="utf-8"))
    pyproject = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    project = pyproject["project"]["name"]
    runtime = runtime_packages(lock, project)
    members = workspace_members(REPO)
    document, returncode = audit(sys.executable)
    findings = advisories(document, skipped_ok=members)
    if returncode != 0 and not findings:
        msg = f"`pip-audit` exited {returncode} with no findings in JSON"
        raise AuditError(msg)
    return findings, runtime, exceptions


def main(arguments: list[str] | None = None) -> int:
    """Audit pylock.toml against pip_audit_exceptions.toml; return exit status."""
    args = sys.argv[1:] if arguments is None else arguments
    if args:
        print("usage: pip_audit.py", file=sys.stderr)
        return 2
    label = "pip-audit"
    try:
        findings, runtime, exceptions = _load_findings()
    except (AuditError, OSError, KeyError, tomllib.TOMLDecodeError) as error:
        print(f"{label}: {error}", file=sys.stderr)
        return 1
    today = dt.datetime.now(tz=dt.UTC).date()
    problems, applied = check(findings, runtime, exceptions, today)
    for line in applied:
        print(f"{label}: excepted: {line}")
    if problems:
        for line in problems:
            print(f"{label}: {line}", file=sys.stderr)
        return 1
    print(f"{label}: no vulnerability outside the reviewed exceptions.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
