#!/usr/bin/env bash
# scripts/verify-phase05.sh
#
# Phase 5 verification: 87 independent static checks and the V1-V22 matrix.
# --fast (default): static checks; --python: suite, docs, in-browser examples,
# both distributions; --node: the web app and tools/node; --container: image
# build, scan and smoke; --security: whole-tree gate, audits, licences, headers;
# --live: GitHub, staging, production, vendors and registries; --all: fast +
# python + node + container + security; --post: all + live + published installs,
# alarm evidence, Phase 4 --post and PR checks.
# Run from the repository. No credential or environment value is printed.

set -uo pipefail
# Associative arrays need bash 4; under macOS's /bin/bash 3.2 the script would
# stop at its first check and exit 0 (#217), so refuse to run instead.
[ "${BASH_VERSINFO[0]:-0}" -ge 4 ] || {
  echo "verify needs bash >= 4 (brew install bash)" >&2
  exit 2
}
REPO="${VERIFY_REPO:-pyeconomics-dev/pyeconomics}"
ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 2
cd "$ROOT" || exit 2
export MSYS_NO_PATHCONV=1
ROADMAP=docs/roadmap/phase05-roadmap.md
QA=docs/phase05-qa-findings.md
# The release Phase 5 shipped; --live and --post check it on every registry.
TAG=v1.0.0
usage() {
  sed -n '4,11p' "$0" | sed 's/^# \{0,1\}//'
}

MODE="${1:---fast}"
case "$MODE" in
  --fast | --python | --node | --container | --security | --live | --all | --post) ;;
  -h | --help)
    usage
    exit 0
    ;;
  *)
    echo "unknown mode: $MODE" >&2
    usage >&2
    exit 2
    ;;
esac

# A Python 3.11+ for tomllib/json/ast; the Windows Store stub fails -c.
PY=""
for candidate in python3 python; do
  if command -v "$candidate" > /dev/null 2>&1 \
    && "$candidate" -c 'import sys, tomllib; sys.exit(0)' > /dev/null 2>&1; then
    PY="$candidate"
    break
  fi
done
if [ -z "$PY" ]; then
  echo "verify-phase05.sh: needs python3 (3.11 or later) on PATH" >&2
  exit 2
fi

TMP="$(mktemp -d)"
# Git Bash: a mixed path (E:/...) means the same directory to bash and to
# native tools, which see paths unconverted under MSYS_NO_PATHCONV.
if command -v cygpath > /dev/null 2>&1; then TMP="$(cygpath -m "$TMP")"; fi
# Keep a crash's exit status: the trap's own status must not become the
# script's (#217).
trap 'rc=$?; rm -rf "$TMP"; exit $rc' EXIT

# --------------------------------------------------------------------------
# Reporting
# --------------------------------------------------------------------------

declare -A RESULT     # static check number -> PASS/FAIL
declare -A MODE_PASS  # mode -> passed count
declare -A MODE_FAIL  # mode -> failed count
CURRENT_MODE=fast
FAILED=0

record() { # record <PASS|FAIL> <id> <description> [detail]
  local status=$1 id=$2 desc=$3 detail=${4:-}
  if [ "$status" = PASS ]; then
    MODE_PASS[$CURRENT_MODE]=$((${MODE_PASS[$CURRENT_MODE]:-0} + 1))
  else
    MODE_FAIL[$CURRENT_MODE]=$((${MODE_FAIL[$CURRENT_MODE]:-0} + 1))
    FAILED=1
  fi
  if [ -n "$detail" ]; then
    printf '%s  %-6s %s (%s)\n' "$status" "$id" "$desc" "$detail"
  else
    printf '%s  %-6s %s\n' "$status" "$id" "$desc"
  fi
}

# check <n> <description> <function>: runs a static check in a subshell so
# each one is independent; its stdout becomes the FAIL detail.
check() {
  local n=$1 desc=$2 fn=$3 out
  shift 3
  if out="$("$fn" "$@" 2>&1)"; then
    RESULT[$n]=PASS
    record PASS "$n" "$desc"
  else
    RESULT[$n]=FAIL
    record FAIL "$n" "$desc" "$(printf '%s' "$out" | tr '\n' ' ' | cut -c1-240)"
  fi
}

# vcheck <id> <description> <function>: a V-check that runs commands.
vcheck() {
  local id=$1 desc=$2 fn=$3 out
  if out="$($fn 2>&1)"; then
    record PASS "$id" "$desc"
  else
    # The failing lines (a prek hook's "Failed", an error), else the tail.
    local why
    why=$(printf '%s\n' "$out" | grep -E 'Failed$|[Ee]rror|FAIL' | head -n 5)
    [ -n "$why" ] || why=$(printf '%s\n' "$out" | tail -n 5)
    record FAIL "$id" "$desc" "$(printf '%s' "$why" | tr '\n' ' ' | cut -c1-240)"
  fi
}

# vstatic <id> <description> <first> <last>: a V-check over static checks.
vstatic() {
  local id=$1 desc=$2 first=$3 last=$4 n bad=""
  for n in $(seq "$first" "$last"); do
    [ "${RESULT[$n]:-FAIL}" = PASS ] || bad="$bad $n"
  done
  if [ -z "$bad" ]; then
    record PASS "$id" "$desc"
  else
    record FAIL "$id" "$desc" "failed:$bad"
  fi
}

# vlog <status> <log> <id> <description>: one verdict of a shared command.
vlog() { record "$1" "$3" "$4" "$( [ "$1" = PASS ] || log_detail "$2")"; }

section() { printf '\n== %s ==\n' "$1"; }

fail() { # print a reason and end the check (each runs in a subshell)
  echo "$*"
  exit 1
}

log_detail() { tail -n 4 "$1" | tr '\n' ' ' | cut -c1-400; }

# Stdlib only: --fast never installs or imports the package/development tools.
# Checks run in independent subprocesses, so one failure cannot hide another.
static_check() {
  "$PY" - "$1" << 'PY'
import ast
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

n = int(sys.argv[1])

def text(path):
    return Path(path).read_text(encoding="utf-8")

def files(*paths):
    missing = [p for p in paths if not Path(p).is_file()]
    assert not missing, missing

def contains(path, *tokens):
    body = text(path)
    missing = [token for token in tokens if token not in body]
    assert not missing, (path, missing)

def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()

def dependency(items, name):
    return any(isinstance(x, str) and re.match(re.escape(name) + r"(?:[>=<;\[ ]|$)", x, re.I) for x in items)

project = tomllib.loads(text("pyproject.toml"))
version = project["project"]["version"]
extras = project["project"]["optional-dependencies"]
groups = project["dependency-groups"]
pkg = "src/pyeconomics/"
web = json.loads(text("web/package.json"))

def workflow(name):
    # Comment lines may name a permission they explain; only YAML counts.
    lines = text(".github/workflows/" + name + ".yml").splitlines()
    return "\n".join(line for line in lines if not line.lstrip().startswith("#")) + "\n"

def triggers(body):
    block = body.split("\non:\n", 1)[1].split("\npermissions:", 1)[0]
    return set(re.findall(r"^  ([a-z_]+):", block, re.M))

def jobs(body):
    block = body.split("\njobs:\n", 1)[1]
    parts = re.split(r"(?=^  [a-z][a-z0-9_-]*:\s*$)", block, flags=re.M)
    return {re.match(r"  ([a-z][a-z0-9_-]*):", p)[1]: p for p in parts if re.match(r"  [a-z]", p)}

def steps(job):
    return re.split(r"(?=^      - name:)", job, flags=re.M)[1:]

def aggregate(*names):
    ci = jobs(workflow("ci"))
    for name in names:
        assert name in ci, name
    needs = re.search(r"needs:\s*\[([^]]+)\]", ci["test"])[1]
    assert set(names) <= {x.strip() for x in needs.split(",")}, needs

def toctree():
    body = text("docs/index.md")
    entries = set()
    for block in re.findall(r"```\{toctree\}\n(.*?)```", body, re.S):
        entries |= {line.strip() for line in block.splitlines() if line.strip() and not line.startswith(":")}
    return entries

def in_toctree(*pages):
    files(*(f"docs/{page}.md" for page in pages))
    assert set(pages) <= toctree(), set(pages) - toctree()

def ecosystems():
    return set(re.findall(r"package-ecosystem:\s*\"?([a-z_-]+)", text(".github/dependabot.yml")))

def hooks():
    return set(re.findall(r"^\s+- id:\s*(\S+)\s*$", text(".pre-commit-config.yaml"), re.M))

def only_holder(body, permission, job):
    holders = [name for name, part in jobs(body).items() if permission in part]
    assert holders == [job], (permission, holders)

def ledger(source):
    tree = ast.parse(source)
    found = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "MappingProxyType" and node.args and isinstance(node.args[0], ast.Dict):
            target = found.setdefault(len(found), {})
            for key, value in zip(node.args[0].keys, node.args[0].values):
                target[ast.literal_eval(key)] = ast.dump(value)
    return found

def readme_install():
    # A final version is installed by a plain `pip install pyeconomics`; a
    # pre-release by name, behind --pre; a .devN rehearsal keeps either.
    readme = text("README.md")
    plain = re.search(r"pip install pyeconomics\b(?![\[=<>~!])", readme)
    if re.fullmatch(r"\d+(?:\.\d+)*", version):
        assert plain and "--pre" not in readme, version
    elif ".dev" in version:
        assert plain or re.search(r"pip install --pre pyeconomics==\S", readme), version
    else:
        assert re.search(rf"pip install --pre pyeconomics=={re.escape(version)}\b", readme), version

# Step 1: launch baseline.
if n == 1:
    assert git("ls-files", "--", "docs/roadmap/phase05-roadmap.md")
    assert git("ls-files", "--", "planning/")
elif n == 2:
    # The guard's variable is spelt in two parts: the portability test requires
    # each verifier to name it once, in its own guard.
    guard = "BASH_" + 'VERSINFO[0]:-0}" -ge 4'
    for phase in ("01", "02", "03", "04"):
        contains(f"scripts/verify-phase{phase}.sh", guard, "trap 'rc=$?;")
elif n == 3:
    assert "actionlint" in hooks()
    assert re.search(r"repo: https://github.com/rhysd/actionlint\n\s+rev: [0-9a-f]{40}\b", text(".pre-commit-config.yaml"))
elif n == 4:
    for name in ("deploy-staging", "deploy-production"):
        assert "--to-latest" in workflow(name), name
# Step 2: ADR-0013.
elif n == 5:
    adr = text("docs/adr/0013-web-app-and-launch.md")
    assert re.search(r"^- Status: Accepted\s*$", adr, re.M)
    assert set(range(1, 21)) <= {int(x) for x in re.findall(r"^### (\d+)\.", adr, re.M)}
    assert re.search(r"^\| \[0013\]\(0013-web-app-and-launch\.md\) \|[^|]+\| Accepted \|", text("docs/adr/README.md"), re.M)
elif n == 6:
    assert text("docs/roadmap/ROADMAP.md").count("ADR-0013") >= 3
elif n == 7:
    agents = text("AGENTS.md")
    for entry in ("web/ ", "syllabi/ ", "packages/pyeconomics-app/ "):
        assert re.search(r"^" + re.escape(entry), agents, re.M), entry
    # The rules moved to topic files: the root keeps each heading and names the
    # file under it, and the file holds the rules under the same heading.
    for heading, path in {
        "Web rules": "web/AGENTS.md",
        "Snapshot rules": "docs/agents/snapshots.md",
        "Observability rules": "docs/agents/observability.md",
        "Growth signal rules": "docs/agents/growth-signals.md",
        "Legal and trust rules": "AGENTS.md",
        "Design rules": "docs/agents/design.md",
    }.items():
        section = re.search(r"^## " + heading + r"\s*\n(.*?)(?=^## |\Z)", agents, re.M | re.S)
        assert section, heading
        rules = section[1]
        if path != "AGENTS.md":
            assert f"`{path}`" in rules, f"{heading} does not name {path}"
            assert re.match(r"# " + heading + r"\s*\n", text(path)), path
            rules = text(path)
        assert re.search(r"^- ", rules, re.M), f"{heading} holds no rule"
# Step 3: web foundation.
elif n == 8:
    assert git("ls-files", "--", "web/package.json") and git("ls-files", "--", "web/package-lock.json")
    assert re.fullmatch(r"\d+\s*", text("web/.nvmrc")), "web/.nvmrc names a major version"
    assert web["engines"]["node"].startswith(">="), web["engines"]
elif n == 9:
    config = text("web/astro.config.ts")
    for token in ('output: "static"', 'inlineStylesheets: "never"', "assetsInlineLimit: 0", "csp:"):
        assert token in config, token
    contains("web/csp.config.ts", "ALLOWED")
elif n == 10:
    contains("web/scripts/headers.ts", "unsafe-inline", "unsafe-eval")
    assert "node scripts/headers.ts" in web["scripts"]["build"], web["scripts"]["build"]
    assert not Path("web/public/_headers").exists()
elif n == 11:
    contains("web/eslint.config.js", 'from "eslint-plugin-security"', "security.configs.recommended")
    assert "eslint-web" in hooks()
    assert "--max-warnings 0" in web["scripts"]["lint"]
elif n == 12: aggregate("web")
elif n == 13:
    assert "npm-audit-web" in hooks() and "npm" in ecosystems()
    assert re.search(r'directory:\s*"/web"', text(".github/dependabot.yml"))
elif n == 14:
    files("scripts/checks/web_licences.py")
    assert "web-licences" in hooks()
    assert "web_licences.py --shipped" in jobs(workflow("ci"))["web"]
# Step 4: staging site.
elif n == 15:
    wrangler = text("web/wrangler.jsonc")
    assert re.search(r'"workers_dev":\s*false', wrangler)
    first = re.search(r'"run_worker_first":\s*\[([^]]+)\]', wrangler)
    assert first and {'"/v1/*"', '"/mcp"', '"/version"'} <= {x.strip() for x in first[1].split(",")}, first
elif n == 16:
    files("tools/node/edge/worker.mjs", "tools/node/edge/worker.test.mjs")
    contains("tools/node/edge/worker.mjs", "API_PATHS", "cf-access-", "nosniff")
elif n == 17:
    for name in ("deploy-staging", "deploy-production"):
        body = workflow(name)
        assert "site" in jobs(body), name
        assert "wrangler versions upload" in body and "wrangler versions deploy" in body and "wrangler rollback" in body, name
        assert not re.search(r"wrangler deploy\b", body), name
        for job in jobs(body).values():
            for step in steps(job):
                if "CLOUDFLARE_API_TOKEN" in step:
                    assert "wrangler" in step, (name, step.splitlines()[0])
elif n == 18:
    body = workflow("staging-health")
    assert "staging.pyeconomics.dev" in text(".github/workflows/staging-health.yml")
    assert "/version.json" in body
# Step 5: generated pages.
elif n == 19:
    files("web/src/pages/models/[domain]/[name].astro", "web/src/pages/problems/[slug].astro",
          pkg + "surfaces/problem_guide.py", "tests/surfaces/test_problem_guide.py", "web/src/content.config.ts")
elif n == 20:
    contains("web/scripts/headers.ts", "export function indexable", 'export const FLAVOURS = ["local", "staging", "production", "app"]')
    contains("web/scripts/indexing.ts", "robots.txt", '"Disallow"', "_redirects")
    assert not Path("web/public/robots.txt").exists() and not Path("web/public/_redirects").exists()
elif n == 21:
    released = json.loads(text("web/released-pages.json"))
    pages = released if isinstance(released, list) else released.get("pages", [])
    assert len(pages) >= 50, len(pages)
    files("web/tests/unit/indexing.test.ts")
# Step 6: calculators and web parity.
elif n == 22:
    files("scripts/web/compile_validators.mjs", "web/src/lib/validators.ts", "web/scripts/require-data.ts",
          "web/tests/unit/forms.test.tsx", "web/src/components/calculator/Calculator.tsx")
    assert "compile_validators.mjs" in web["scripts"]["data"]
elif n == 23:
    files("web/src/lib/figure.ts")
    contains("web/tests/unit/figure.test.ts", "PLOTLY_JS_VERSION")
elif n == 24:
    files("web/tests/parity/golden.test.ts", "web/tests/parity/snippets.test.ts", "web/vitest.parity.config.ts", "scripts/parity/check_deployed.py")
    assert "scripts/parity/check_deployed.py" in workflow("deploy-staging") and "scripts/parity/check_deployed.py" in workflow("deploy-production")
# Step 7: navigation, search, syllabus seed and coverage.
elif n == 25:
    json.loads(text("syllabi/schema.json"))
    seeds = sorted(Path("syllabi").glob("*.toml"))
    assert seeds, "no syllabus seed"
    for seed in seeds:
        tomllib.loads(seed.read_text(encoding="utf-8"))
        assert "cfa" not in seed.name.lower(), seed
    files("scripts/web/syllabi.py")
elif n == 26:
    assert "search-index.ts" in web["scripts"]["build"] and "pagefind" in web["dependencies"]
elif n == 27: files("web/src/pages/coverage/index.astro", "web/src/lib/catalog.ts", "web/src/lib/paths.ts")
elif n == 28:
    assert "cfa" in text("web/tests/site/site.test.ts").lower()
    files("web/src/lib/filters.ts")
# Step 8: snapshot data plane.
elif n == 29:
    layering = text("tests/data/test_layering.py")
    block = layering.split("IO_MODULES = (", 1)[1].split("\n)", 1)[0]
    for name in ("reader.py", "writer.py", "__main__.py"):
        assert f'"snapshots" / "{name}"' in block, name
elif n == 30:
    contains(pkg + "surfaces/problems.py", '"not-in-snapshot"')
    policy = text(pkg + "data/cache/policy.py")
    block = policy.split("NOTE_WARNINGS: Final = frozenset(", 1)[1].split(")", 1)[0]
    assert "STALE_SNAPSHOT_WARNING" in block or "stale_snapshot" in block, block
elif n == 31:
    body = workflow("deploy-staging")
    assert "gcloud run jobs update" in body and "readonly=true" in body and "PYECONOMICS_SNAPSHOT_DIR" in body
# Step 9: data explorer and user data.
elif n == 32:
    contains(pkg + "surfaces/series.py", "SERIES_OPTIONS", "def series_arguments")
    contains(pkg + "core/transforms.py", "SERIES_TRANSFORMS")
    files("tests/surfaces/test_series_options.py", "tests/parity/test_parity_series.py")
elif n == 33: files("web/src/pages/data/index.astro", "web/src/pages/data/[...concept].astro", "web/src/components/SeriesExplorer.tsx" if Path("web/src/components/SeriesExplorer.tsx").exists() else "web/src/lib/explorer.ts")
elif n == 34:
    files("web/src/workers/parse-file.ts")
    deps = {**web["dependencies"], **web.get("devDependencies", {})}
    assert "xlsx" not in deps and "read-excel-file" in web["dependencies"], "the npm xlsx package"
elif n == 35: files("web/tests/e2e/user-data.spec.ts", "tests/server/test_server_user_data.py")
# Step 10: local app.
elif n == 36:
    member = tomllib.loads(text("packages/pyeconomics-app/pyproject.toml"))
    assert member["project"]["name"] == "pyeconomics-app" and member["project"]["version"] == version, member["project"]["version"]
    assert project["tool"]["uv"]["workspace"]["members"] == ["packages/pyeconomics-app"]
    files("scripts/checks/app_contents.py", "scripts/web/package_site.py")
    for name in ("LICENSE", "NOTICE"):
        assert Path(name).read_bytes() == Path("packages/pyeconomics-app", name).read_bytes(), name
elif n == 37:
    assert f"pyeconomics-app=={version}" in [x.replace(" ", "") for x in extras["app"]], extras["app"]
    assert not dependency(extras["all"], "pyeconomics-app") and not any("[app" in x or ",app" in x for x in extras["all"]), extras["all"]
elif n == 38:
    files(pkg + "server/site.py")
    contains(pkg + "server/settings.py", "site")
elif n == 39:
    body = workflow("release")
    assert "--package pyeconomics-app" in body and "package_site.py" in body and "app_contents.py" in body
# Steps 11 and 12: documentation.
elif n == 40:
    in_toctree("tutorials/index", "how-to/index")
    files("tests/docs/test_guides.py")
elif n == 41:
    in_toctree("migration")
    files("tests/docs/test_migration_page.py")
elif n == 42:
    files("docs/_ext/study_paths.py")
    assert '"study_paths"' in text("docs/conf.py")
elif n == 43:
    scripts = [p for p in Path("docs/examples").glob("*.py")]
    assert len(scripts) >= 13, len(scripts)
    files("tests/docs/test_examples_gallery.py")
    assert "sphinx_gallery.gen_gallery" in text("docs/conf.py")
elif n == 44:
    notebooks = [p for p in Path("docs/wasm").glob("*.py")]
    assert len(notebooks) >= 3, notebooks
    json.loads(text("docs/wasm/pyodide-lock.json"))
    files("scripts/docs/export_wasm.py", "scripts/docs/pin_wasm.py", "web/tests/wasm/in-browser.spec.ts")
elif n == 45:
    tutorials = [p for p in Path("docs/tutorials/finance").iterdir() if p.suffix in {".md", ".ipynb"} and p.stem != "index"]
    assert tutorials, "no finance tutorial"
    files("tests/docs/test_finance_tutorials.py")
# Step 13: production platform.
elif n == 46:
    body = workflow("deploy-production")
    assert triggers(body) == {"push", "workflow_dispatch"}
    assert re.search(r'^  push:\s*\n    tags:\s*\["v\*"\]', body, re.M)
    assert re.search(r"^permissions: \{\}\s*$", body, re.M)
    found = jobs(body)
    assert list(found) == ["check", "data", "api", "site"], list(found)
    for job, need in (("data", "check"), ("api", "data"), ("site", "api")):
        assert re.search(r"^    needs: " + need + r"\s*$", found[job], re.M), job
    assert all(re.search(r"^    environment:\n      name: production$", part, re.M) for part in found.values())
    assert "imagetools create --prefer-index=false" in body
elif n == 47:
    runbook = text("docs/operations/production.md")
    for heading in ("Deploying", "Rolling Back", "The Cutover", "Rotating Secrets and Tokens", "Observability, Alarms and Incidents"):
        assert re.search(r"^## \d+\. " + heading, runbook, re.M), heading
elif n == 48:
    body = workflow("deploy-production")
    names = set(re.findall(r"\bsecrets\.([A-Za-z_][A-Za-z_0-9]*)", body))
    assert names <= {"GITHUB_TOKEN", "CF_ACCESS_CLIENT_ID", "CF_ACCESS_CLIENT_SECRET", "CLOUDFLARE_API_TOKEN"}, names
    assert not re.search(r"^\s+(?:environment|name):\s*staging\s*$", body, re.M)
    # Production reads none of staging's resources: no service, host or project.
    for name in ("pyeconomics-api-staging", "staging-api.pyeconomics.dev", "pyeconomics-staging/"):
        assert name not in body, name
# Step 14: observability and operations.
elif n == 49:
    files(pkg + "server/observability.py", pkg + "server/snapshot_job.py")
    assert dependency(groups["hosted"], "sentry-sdk") and dependency(groups["hosted"], "opentelemetry-api")
    for name, items in extras.items():
        assert not dependency(items, "sentry-sdk") and not any("opentelemetry" in x for x in items), name
    contains("scripts/checks/licences.py", 'RUNTIME_GROUPS = ("hosted",)')
elif n == 50: files("tests/server/test_server_telemetry.py", "web/tests/unit/error-reporting.test.ts", "web/src/lib/error-reporting.ts")
elif n == 51:
    body = workflow("production-health")
    assert triggers(body) == {"schedule", "workflow_dispatch"}
    assert re.search(r"^permissions: \{\}\s*$", body, re.M)
    only_holder(body, "issues: write", "report")
    assert re.search(r"^    environment: production-health\s*$", body, re.M)
    assert "simulate_failure" in body
elif n == 52:
    runbook = text("docs/operations/production.md")
    table = runbook.split("### 11.2 The alarms and their proofs", 1)[1].split("\n### ", 1)[0]
    rows = [r for r in table.splitlines() if r.startswith("| ") and not r.startswith("| Alarm") and not r.startswith("| ---")]
    assert len(rows) >= 10, len(rows)
    assert any(r.startswith("| `production-health` issue") and re.search(r"\d{4}-\d{2}-\d{2}", r) for r in rows)
    assert sum(bool(re.search(r"\b2026-\d{2}-\d{2}\b", r)) for r in rows) >= 6
# Step 15: growth signals.
elif n == 53:
    files("web/src/lib/signup.ts", "web/src/components/SignupForm.astro", "web/tests/e2e/growth.spec.ts")
    form = text("web/src/components/SignupForm.astro")
    assert re.search(r'method="post"', form, re.I) and "action=" in form
elif n == 54:
    contains("web/src/lib/pro.ts", "PRO_DISCLOSURE")
    contains("web/src/pages/pro/index.astro", "PRO_DISCLOSURE")
elif n == 55:
    files("web/src/lib/events.ts", "web/tests/unit/events.test.ts")
    assert re.search(r"^EVENTS\b", text("scripts/growth_metrics.py"), re.M)
elif n == 56:
    body = workflow("growth-metrics")
    assert triggers(body) == {"schedule", "workflow_dispatch"}
    only_holder(body, "issues: write", "report")
    assert re.search(r"^    environment: growth\s*$", body, re.M)
# Step 16: legal, trust and brand.
elif n == 57:
    files(*(f"web/src/pages/legal/{page}.astro" for page in ("index", "privacy/index", "terms/index", "disclaimers/index", "licence/index")),
          "web/src/pages/sources/index.astro")
elif n == 58:
    json.loads(text("web/src/content/legal/data-flows.json"))
    files("web/src/lib/legal.ts", "web/tests/unit/legal.test.ts", "tests/web/test_legal_pages.py")
elif n == 59:
    files("web/src/lib/security-txt.ts")
    contains("web/scripts/indexing.ts", "security-txt")
    assert not Path("web/public/.well-known/security.txt").exists()
elif n == 60:
    files("docs/operations/permissions.md")
    assert re.search(r"\*\*waived\*\*", text("docs/operations/counsel-review.md"))
elif n == 61:
    adr = text("docs/adr/0009-name-domains-and-trademark.md")
    assert re.search(r"^- 2026-11-12, Phase 5 Step 16:", adr, re.M) and re.search(r"^- 2026-11-27, Phase 5 Step 20:", adr, re.M)
# Step 17: design direction and system.
elif n == 62:
    css = text("web/src/styles/global.css")
    assert css.count(":root") >= 1 and "oklch(" in css and re.search(r"\.dark|prefers-color-scheme: dark", css)
    files("web/src/styles/tokens.css", "web/tests/unit/tokens.test.ts")
elif n == 63:
    contains("scripts/checks/web_licences.py", "FONTS: Final")
    contains("web/src/lib/fonts.ts", "FONTS", "PRELOAD_FONTS")
    assert any(name.startswith(("@fontsource/", "@fontsource-variable/")) for name in web["dependencies"])
    hits = subprocess.run(["git", "grep", "-lI", "fonts.googleapis", "--", "web/src", "web/public"], capture_output=True, text=True).stdout
    assert not hits.strip(), hits
elif n == 64: files("docs/design/direction.md", "docs/design/audit-round-0.md")
elif n == 65:
    files("web/tests/e2e/motion.spec.ts", "web/tests/unit/tokens.test.ts", "web/tests/e2e/pages.spec.ts", "web/tests/e2e/late-fonts.spec.ts")
    assert "prefers-reduced-motion" in text("web/src/styles/global.css")
# Step 18: the dogfooding loop.
elif n == 66:
    files("docs/design/dogfooding.md", *(f"docs/design/rounds/{name}.md" for name in ("round-1", "round-2", "round-3", "confirmation", "production", "summary")))
    rows = re.findall(r"^\| \[(\d+)\]\([^)]+\)[^|]*\| [^|]+ \| ([0-9.]+) \| ([^|]*) \| (\d+) \| (\d+) \|", text("docs/design/rounds/summary.md"), re.M)
    rounds = [(int(r), float(m), (c.strip().replace("\u2212", "-") or "0"), int(b), int(h)) for r, m, c, b, h in rows]
    assert len(rounds) >= 3, rounds
    last = rounds[-1]
    assert last[0] >= 2 and last[3] == 0 and last[4] == 0 and float(last[2]) < 0.5, last
elif n == 67:
    files(*(f"web/tests/dogfood/{name}" for name in ("visit.ts", "capture.spec.ts", "tasks.spec.ts", "pages.ts", "playwright.config.ts")))
    protocol = text("docs/design/dogfooding.md").lower()
    assert "persona" in protocol and "rubric" in protocol and "severity" in protocol
elif n == 68:
    assert len(list(Path("web/tests/visual/baselines").glob("*.png"))) == 52
    files("web/tests/visual/sample.ts", "web/playwright.visual.config.ts")
    assert "npm run e2e:visual" in jobs(workflow("ci"))["web"]
elif n == 69:
    files(*(f"web/tests/e2e/{name}.spec.ts" for name in ("hydration", "layout-shift", "copy", "late-fonts", "select-lists", "motion", "calculator")))
    assert "npm run e2e\n" in jobs(workflow("ci"))["web"]
# Step 19: the release candidate.
elif n == 70:
    in_toctree("public-api")
    files("tests/repo/test_public_api.py")
elif n == 71: subprocess.check_call(["git", "merge-base", "--is-ancestor", "v1.0.0rc1", "origin/main"])
elif n == 72:
    contains("docs/releases/1.0.0rc1.md", "# pyeconomics 1.0.0rc1")
    contains("docs/releases/1.0.0rc2.md", "# pyeconomics 1.0.0rc2")
# Step 20: the launch readiness gate.
elif n == 73:
    body = text("docs/releases/1.0.0-readiness.md")
    assert set(range(1, 18)) <= {int(x) for x in re.findall(r"^## (\d+)\.", body, re.M)}
    assert re.search(r"^\*{0,2}Decision: GO\*{0,2}", body, re.M)
    assert not re.search(r"\|\s*FAIL\s*\||^FAIL\b", body, re.M)
elif n == 74:
    body = workflow("zap-baseline")
    assert re.search(r"^permissions: \{\}\s*$", body, re.M)
    files(".zap/rules.tsv", "scripts/zap/no_high.py")
elif n == 75:
    files("scripts/load/locustfile.py")
    assert dependency(groups["load"], "locust")
# Step 21: cutover and 1.0.0.
elif n == 76: subprocess.check_call(["git", "merge-base", "--is-ancestor", "v1.0.0", "origin/main"])
elif n == 77: assert re.search(r"^## \[1\.0\.0\] - \d{4}-\d{2}-\d{2}", text("CHANGELOG.md"), re.M)
elif n == 78:
    entry = json.loads(text("server.json"))
    assert entry["version"] == version and all(p["version"] == version for p in entry["packages"]), entry["version"]
    assert {"type": "streamable-http", "url": "https://pyeconomics.dev/mcp"} in entry.get("remotes", []), entry.get("remotes")
elif n == 79:
    readme_install()
    contains("README.md", "pyeconomics serve", "pyeconomics mcp", 'pip install "pyeconomics[app]"', "https://pyeconomics.dev")
    contains("docs/index.md", "end of life with 1.0.0")
elif n == 80: assert re.search(r"^\| 0\.2\.x [^|]*\| No\. End of life since \d{4}-\d{2}-\d{2}", text("SECURITY.md"), re.M)
elif n == 81:
    for phase in ("01", "02", "03", "04"):
        roadmap = text(f"docs/roadmap/phase{phase}-roadmap.md")
        assert re.search(rf"^## Post-merge addendum \(\d{{4}}-\d{{2}}-\d{{2}}\) — Phase 5 changes to verify-phase{phase}\.sh", roadmap, re.M), phase
        assert "(Phase 5 Step 21" in roadmap, phase
elif n == 82:
    # Every id the 1.0.0 release shipped is still in the ledger, recorded
    # exactly as it was (ADR-0003: ids are permanent).
    for path in ("src/pyeconomics/core/_released.py", "src/pyeconomics/data/_released.py"):
        before = ledger(git("show", "v1.0.0:" + path))
        now = ledger(text(path))
        assert before and len(before) == len(now), path
        for index, entries in before.items():
            changed = [key for key, value in entries.items() if now[index].get(key) != value]
            assert not changed, (path, changed[:5])
# Step 22: self-checks.
elif n == 83:
    files("scripts/verify-phase05.sh", "scripts/verify_phase05_live.py", "tests/repo/test_phase05.py")
    assert git("ls-files", "--stage", "--", "scripts/verify-phase05.sh").startswith("100755 ")
elif n == 84:
    qa = text("docs/phase05-qa-findings.md")
    for step in range(1, 23):
        assert re.search(rf"^## Step {step} - ", qa, re.M), step
    for heading in ("Alarm evidence", "Phase 5 acceptance audit", "Pre-ship items and owners", "Final verification evidence"):
        assert re.search(r"^## " + heading, qa, re.M), heading
elif n == 85:
    roadmap = text("docs/roadmap/phase05-roadmap.md")
    assert re.search(r"^## Step 22 — QA and Verification Script", roadmap, re.M)
elif n == 86:
    matrices = re.findall(r"^\s+phase:\s*\[([^]]+)\]\s*$", workflow("phase-verify"), re.M)
    assert len(matrices) >= 2 and all(all(f'"0{p}"' in m for p in range(1, 6)) for m in matrices), matrices
else: raise ValueError(n)

PY
}

c87() {
  # Patterns are assembled at run time so this file never matches itself.
  local dashes pem aws ghp pypi cf hits
  dashes=$(printf -- '-%.0s' 1 2 3 4 5)
  pem="${dashes}BEGIN ([A-Z0-9]+ )*PRIVATE KEY${dashes}"
  aws='(AKIA|ASIA)[0-9A-Z]{16}'
  ghp='(gh[pousr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{82})'
  pypi='pypi-AgE[A-Za-z0-9_-]{50,}'
  # A Sentry DSN carries its key before the host; a browser DSN is public by
  # design but is a build input, never a committed value (Phase 5 Step 14).
  cf='https://[0-9a-f]{32}@o[0-9]+\.ingest\.'
  hits=$(git grep -lIE "$pem|$aws|$ghp|$pypi|$cf" -- . 2> /dev/null || true)
  [ -z "$hits" ] || fail "credential pattern in: $hits"
  local hook
  for hook in gitleaks bandit semgrep pip-audit npm-audit npm-audit-web licences web-licences eslint-web zizmor actionlint; do
    grep -qE "^[[:space:]]+- id: $hook$" .pre-commit-config.yaml || fail "missing $hook hook"
  done
  [ -f .github/workflows/security.yml ] || fail "security workflow missing"
  "$PY" - << 'PY'
import re
from pathlib import Path
access = {"GITHUB_TOKEN", "CF_ACCESS_CLIENT_ID", "CF_ACCESS_CLIENT_SECRET"}
# Each workflow that reads a secret reads named secrets only, from its own
# environment alone (Phase 5 Steps 4, 13, 14, 15 and 20); every other
# workflow reads none but the built-in token.
ENVIRONMENTS = {
    "deploy-staging.yml": (access | {"CLOUDFLARE_API_TOKEN"}, {"staging"}),
    "staging-health.yml": (access, {"staging"}),
    "deploy-production.yml": (access | {"CLOUDFLARE_API_TOKEN"}, {"production"}),
    "production-health.yml": (access, {"production-health"}),
    "growth-metrics.yml": ({"GITHUB_TOKEN", "GRAFANA_READ_TOKEN"}, {"growth"}),
    "zap-baseline.yml": (access, {"staging", "production"}),
}
for path in sorted(Path(".github/workflows").glob("*.yml")):
    if path.name == "providers-live.yml":
        continue  # its five keys come from the providers-live environment (Phase 1 V10.5)
    # github.token and secrets.GITHUB_TOKEN are ephemeral built-in tokens.
    body = "\n".join(line for line in path.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#"))
    assert not re.search(r"\bsecrets\s*\[|toJSON\(secrets\)", body), path.name
    names = set(re.findall(r"\bsecrets\.([A-Za-z_][A-Za-z_0-9]*)", body))
    used = set(re.findall(r"^\s+environment:\s*(\S+)\s*$", body, re.M)) | set(re.findall(r"^\s+environment:\s*\n\s+name:\s*(\S+)\s*$", body, re.M))
    used.discard("${{")
    if path.name in ENVIRONMENTS:
        allowed, environments = ENVIRONMENTS[path.name]
        assert names <= allowed, (path.name, names - allowed)
        assert used and used <= environments, (path.name, used)
    else:
        assert names <= {"GITHUB_TOKEN"}, (path.name, names)
PY
}
run_static() {
  CURRENT_MODE=fast
  section "Static checks 1-87"
  check 1 "Phase 5 roadmap and planning kit tracked" static_check 1
  check 2 "Bash >= 4 guard and status-keeping trap in all four earlier verifiers" static_check 2
  check 3 "actionlint pinned by commit in the gate" static_check 3
  check 4 "Both deploy workflows restore latest traffic after a rollback" static_check 4
  check 5 "ADR-0013 accepted with twenty decisions and indexed" static_check 5
  check 6 "Parent roadmap names ADR-0013 where it amended" static_check 6
  check 7 "AGENTS.md layout and the web, snapshot, observability, growth, legal and design rules" static_check 7
  check 8 "web/ lockfile tracked; .nvmrc and engines" static_check 8
  check 9 "Static output, Astro's CSP, nothing inlined" static_check 9
  check 10 "Post-build headers script refuses unsafe sources; no public _headers" static_check 10
  check 11 "ESLint with the security plugin, no warnings; eslint-web hook" static_check 11
  check 12 "web job in the test aggregate" static_check 12
  check 13 "npm-audit-web hook and Dependabot for /web" static_check 13
  check 14 "Bundle licence check: hook and the web job's shipped check" static_check 14
  check 15 "wrangler.jsonc: run_worker_first list, workers.dev off" static_check 15
  check 16 "Edge Worker source and tests" static_check 16
  check 17 "Site jobs: versions upload/deploy, rollback, Cloudflare token only where Wrangler runs" static_check 17
  check 18 "staging-health probes the site's /version.json" static_check 18
  check 19 "Model route, problem pages and the problem-guide test" static_check 19
  check 20 "robots.txt and sitemap by flavour and version; no public copies" static_check 20
  check 21 "Released-page ledger and its test" static_check 21
  check 22 "Precompiled validators and the forms test" static_check 22
  check 23 "Figure port and the Plotly version test" static_check 23
  check 24 "Web parity suite; check_deployed.py in both deploys" static_check 24
  check 25 "syllabi/ schema, seed and loader; no mark in a file name" static_check 25
  check 26 "Pagefind in the build" static_check 26
  check 27 "/coverage/ page and its build-time catalog" static_check 27
  check 28 "No-mark-in-URL test; filters parsed in one place" static_check 28
  check 29 "data/snapshots reader, writer and job on IO_MODULES" static_check 29
  check 30 "not-in-snapshot row; stale_snapshot in NOTE_WARNINGS" static_check 30
  check 31 "Snapshot job updated and the bucket read-only in deploy-staging" static_check 31
  check 32 "One series option list for four surfaces, with its tests" static_check 32
  check 33 "/data/ index and concept pages" static_check 33
  check 34 "File reader worker; no npm xlsx package" static_check 34
  check 35 "Network-log and no-body tests" static_check 35
  check 36 "Workspace member at the version, its allowlist, byte-copied LICENSE and NOTICE" static_check 36
  check 37 "[app] pins pyeconomics-app at the version, outside [all]" static_check 37
  check 38 "serve's site mount" static_check 38
  check 39 "release.yml builds, packages and checks both distributions" static_check 39
  check 40 "Tutorials and how-to guides in the toctree; guide tests" static_check 40
  check 41 "Migration guide and its fixture test" static_check 41
  check 42 "Study paths generated" static_check 42
  check 43 "Gallery scripts for every domain and their test" static_check 43
  check 44 "In-browser notebooks, pinned lockfile, export and browser test" static_check 44
  check 45 "Finance tutorials and their test" static_check 45
  check 46 "deploy-production: tags/dispatch, check-data-api-site in production, digest copy" static_check 46
  check 47 "Production runbook sections" static_check 47
  check 48 "Production's narrowed secret set; no staging environment" static_check 48
  check 49 "Hosted-only observability in the hosted group, in no extra" static_check 49
  check 50 "Telemetry canary and browser error-reporting tests" static_check 50
  check 51 "production-health: schedule/dispatch, its environment, issues only in report" static_check 51
  check 52 "The alarm table and its dated proofs" static_check 52
  check 53 "Sign-up forms post to the processor" static_check 53
  check 54 "/pro/ leads with its disclosure" static_check 54
  check 55 "Event allowlist, its test and the ledger's events" static_check 55
  check 56 "growth-metrics: schedule/dispatch, growth environment, issues only in report" static_check 56
  check 57 "Legal and sources pages" static_check 57
  check 58 "Data-flows file and its tests" static_check 58
  check 59 "security.txt written by the build, not public/" static_check 59
  check 60 "Permissions programme; counsel's review recorded waived" static_check 60
  check 61 "ADR-0009's dated record" static_check 61
  check 62 "Design tokens in one place, light and dark, with their test" static_check 62
  check 63 "Self-hosted fonts under the licence check; no font service" static_check 63
  check 64 "Design direction and round-0 audit" static_check 64
  check 65 "Reduced-motion, contrast, stray-scroll and late-font tests" static_check 65
  check 66 "Dogfooding protocol; round records meet the stopping rule" static_check 66
  check 67 "Harness, personas, rubric and severity scale" static_check 67
  check 68 "52 visual baselines, the sample and the web job's comparison" static_check 68
  check 69 "Bug-class checks run in the web job" static_check 69
  check 70 "Public-API inventory page and its test" static_check 70
  check 71 "v1.0.0rc1 merged into main" static_check 71
  check 72 "Release candidates' notes" static_check 72
  check 73 "Readiness record: seventeen sections, GO, no unresolved FAIL" static_check 73
  check 74 "ZAP baseline workflow, rules file and its reader" static_check 74
  check 75 "Locustfile and the load group" static_check 75
  check 76 "v1.0.0 merged into main" static_check 76
  check 77 "Dated 1.0.0 changelog" static_check 77
  check 78 "server.json at the version with the hosted remote" static_check 78
  check 79 "README and index for 1.0.0" static_check 79
  check 80 "SECURITY.md: 0.2.x end of life" static_check 80
  check 81 "Earlier phases' Phase 5 addenda with Step 21's lines" static_check 81
  check 82 "1.0.0's ledger entries unchanged" static_check 82
  check 83 "Executable Phase 5 verifier, its live helper and twin" static_check 83
  check 84 "QA findings document with every section" static_check 84
  check 85 "Phase roadmap exists" static_check 85
  check 86 "Both CI matrices include 01 to 05" static_check 86
  check 87 "Credential backstop, hooks and workflow secret boundary" c87
  vstatic V1.1 "Step 1 deliverables" 1 4
  vstatic V2.1 "ADR-0013 accepted and indexed; parent amended" 5 6
  vstatic V2.2 "AGENTS.md's layout and web rules present" 7 7
  vstatic V3.1 "Step 3 deliverables" 8 14
  vstatic V4.1 "Step 4 deliverables" 15 18
  vstatic V5.1 "Step 5 deliverables" 19 21
  vstatic V6.1 "Step 6 deliverables" 22 24
  vstatic V7.1 "Step 7 deliverables" 25 28
  vstatic V8.1 "Step 8 deliverables" 29 31
  vstatic V9.1 "Step 9 deliverables" 32 35
  vstatic V10.1 "Step 10 deliverables" 36 39
  vstatic V11.1 "Step 11 deliverables" 40 42
  vstatic V12.1 "Step 12 deliverables" 43 45
  vstatic V13.1 "Step 13 deliverables" 46 48
  vstatic V14.1 "Step 14 deliverables" 49 52
  vstatic V15.1 "Step 15 deliverables" 53 56
  vstatic V16.1 "Step 16 deliverables" 57 61
  vstatic V17.1 "Step 17 deliverables" 62 65
  vstatic V18.1 "The round records meet the stopping rule" 66 69
  vstatic V19.1 "Step 19 deliverables" 70 72
  vstatic V20.1 "The record: seventeen sections and a GO" 73 75
  vstatic V21.1 "Step 21 deliverables" 76 82
  vstatic V22.1 "Fast verifier succeeds" 1 87
  vstatic V22.2 "Both phase matrices include 05" 86 86
  vstatic V22.3 "Every static check passes" 1 87
}

# Commands are grouped by the evidence they actually produce. A suite verdict
# is reused only for V-checks whose tests were included in that suite.
venv_python() {
  if [ -x "$1/bin/python" ]; then echo "$1/bin/python"; else echo "$1/Scripts/python.exe"; fi
}
venv_bin() { # venv_bin <venv> <console script>
  if [ -d "$1/bin" ]; then echo "$1/bin/$2"; else echo "$1/Scripts/$2.exe"; fi
}
interpreter() { uv python find --no-config; }

# serving <url> <server command...> -- <client command...>: start a server,
# wait until <url> answers at all, run the client, then stop the server with
# Ctrl+C (Ctrl+Break on Windows) so its workers stop with it, and return the
# client's status. Standard library only.
serving() {
  "$PY" - "$@" << 'PY'
import os
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request

url, rest = sys.argv[1], sys.argv[2:]
split = rest.index("--")
server, client = rest[:split], rest[split + 1:]
windows = os.name == "nt"
flags = subprocess.CREATE_NEW_PROCESS_GROUP if windows else 0
proc = subprocess.Popen(server, creationflags=flags, start_new_session=not windows)
status = 1
try:
    for _ in range(240):
        try:
            urllib.request.urlopen(url, timeout=2).close()
            break
        except urllib.error.HTTPError:
            break
        except OSError:
            if proc.poll() is not None:
                sys.exit("the server exited before it answered")
            time.sleep(0.5)
    else:
        sys.exit("the server never answered")
    status = subprocess.call(client)
finally:
    if proc.poll() is None:
        proc.send_signal(signal.CTRL_BREAK_EVENT if windows else signal.SIGINT)
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
sys.exit(status)
PY
}

lint_types() {
  uv sync --locked --all-extras --group docs && uv run --locked ruff format --check \
    && uv run --locked ruff check && uv run --locked mypy
}
suite() {
  HYPOTHESIS_PROFILE=ci uv run --locked pytest --cov --cov-report="json:$TMP/coverage.json" -q \
    && uv run --locked python scripts/checks/coverage_floors.py "$TMP/coverage.json" \
    && (cd "$TMP" && uv run --project "$ROOT" --locked python -c 'from pyeconomics import registry; registry.validate(); from pyeconomics import data; data.registry.validate(); data.validate_bindings()')
}
# ci.yml's docs job: the build runs the gallery and the finance tutorials and
# exports the in-browser examples into docs/_build/html, which Playwright then
# drives until each renders a result (V12.2).
docs_build() {
  uv run --locked --group docs --all-extras sphinx-build -E -W --keep-going -b html docs docs/_build/html || return 1
  local page
  for page in migration public-api tutorials/index how-to/index gallery/index; do
    [ -f "docs/_build/html/$page.html" ] || fail "docs build lacks $page.html"
  done
  ls docs/_build/html/wasm/*.html > /dev/null 2>&1 || fail "docs build exported no in-browser example"
}
web_tools() { (cd web && npm ci --ignore-scripts --no-fund --no-audit); }
wasm_examples() {
  web_tools || return 1
  (cd web && npx --no-install playwright install chromium && npm run e2e:wasm)
}
artifact_build() {
  uv build --out-dir "$TMP/dist" \
    && uvx --no-config twine==7.0.0 check --strict "$TMP"/dist/* \
    && uv run --no-project python scripts/checks/dist_contents.py "$TMP/dist"
}
# The app wheel carries the site built for the app flavour (ci.yml's package job).
app_build() {
  web_tools || return 1
  (cd web && SITE_FLAVOUR=app ASTRO_TELEMETRY_DISABLED=1 npm run data && SITE_FLAVOUR=app ASTRO_TELEMETRY_DISABLED=1 npm run build) || return 1
  uv run --no-project python scripts/web/package_site.py || return 1
  uv build --package pyeconomics-app --wheel --out-dir "$TMP/dist-app" \
    && uvx --no-config twine==7.0.0 check --strict "$TMP"/dist-app/*.whl \
    && uv run --no-project python scripts/checks/app_contents.py "$TMP/dist-app"
}
wheel_file() {
  local wheel
  wheel=$(printf '%s\n' "$TMP"/dist/pyeconomics-*.whl)
  [ -f "$wheel" ] || fail "build did not produce a wheel"
  echo "$wheel"
}
# ci.yml's package job: [app] from the two built wheels serves the packaged
# site at / with its policy and noindex, and the API beside it (V10.3).
app_serves() (
  local wheel app py cli port site
  wheel=$(wheel_file) || return 1
  app=$(printf '%s\n' "$TMP"/dist-app/pyeconomics_app-*.whl)
  [ -f "$app" ] || fail "no app wheel"
  site="$ROOT/packages/pyeconomics-app/src/pyeconomics_app/site"
  uv venv --no-config --python "$(interpreter)" -q "$TMP/app" || return 1
  py=$(venv_python "$TMP/app")
  cli=$(venv_bin "$TMP/app" pyeconomics)
  uv pip install --no-config --python "$py" "${wheel}[app]" "$app" || return 1
  mkdir -p "$TMP/app-run" && cd "$TMP/app-run" || return 1
  port=$(free_port) || return 1
  serving "http://127.0.0.1:$port/healthz" "$cli" serve --port "$port" --workers 1 -- \
    "$py" -I -c '
import sys, urllib.request
base, site = sys.argv[1], sys.argv[2]
with urllib.request.urlopen(base + "/", timeout=30) as r:
    home, headers = r.read(), {k.lower(): v for k, v in r.headers.items()}
assert home == open(site + "/index.html", "rb").read(), "the home page differs from the packaged one"
assert headers.get("x-robots-tag") == "noindex", "no noindex"
policy = [l.split(": ", 1)[1] for l in open(site + "/_headers", encoding="utf-8").read().splitlines() if l.startswith("  Content-Security-Policy: ")][0]
assert headers.get("content-security-policy") == policy, "another policy"
with urllib.request.urlopen(base + "/models/foundations/time-value/", timeout=30) as r:
    assert r.read() == open(site + "/models/foundations/time-value/index.html", "rb").read()
' "http://127.0.0.1:$port" "$site"
)
# ci.yml's package job: the console script and a bundle from the clean wheel.
wheel_package() (
  local wheel py cli
  wheel=$(wheel_file) || return 1
  uv venv --no-config --python "$(interpreter)" -q "$TMP/clean" || return 1
  py=$(venv_python "$TMP/clean")
  cli=$(venv_bin "$TMP/clean" pyeconomics)
  uv pip install --no-config --python "$py" "$wheel" || return 1
  mkdir -p "$TMP/package" && cd "$TMP/package" || return 1
  [ "$("$cli" --version | tr -d '\r')" = "pyeconomics $(cd "$ROOT" && uv version --short)" ] || fail "console script version"
  "$cli" models run foundations.time_value --calculation irr --cash-flows "[-100, 30, 40, 50]" \
    --bundle irr.zip > /dev/null && "$cli" bundle check irr.zip > /dev/null || return 1
  mkdir irr && "$py" -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' irr.zip irr || return 1
  (cd irr && "$py" reproduce.py --out rerun.json && cmp rerun.json result.json) || return 1
  cp "$ROOT/scripts/smoke.py" . && "$py" smoke.py --all --min-domains 13
)
# ci.yml's parity job: every surface of the installed wheel, out of process.
wheel_parity() {
  local wheel py
  wheel=$(wheel_file) || return 1
  uv venv --no-config --python "$(interpreter)" -q "$TMP/parity" || return 1
  py=$(venv_python "$TMP/parity")
  uv pip install --no-config --python "$py" "${wheel}[server,mcp]" || return 1
  (cd "$TMP" && "$py" -I "$ROOT/scripts/parity/check_installed.py" "$ROOT/tests/golden" "$(venv_bin "$TMP/parity" pyeconomics)")
}
run_python() {
  CURRENT_MODE=python
  cd "$ROOT" || exit 2
  section "--python"
  vcheck TYPES "Locked extras/docs; format, lint and strict types" lint_types
  local suite_status=PASS id
  suite > "$TMP/suite.log" 2>&1 || suite_status=FAIL
  vlog "$suite_status" "$TMP/suite.log" V1.2 "The portability test and check 16's twin pass (full suite)"
  vlog "$suite_status" "$TMP/suite.log" V8.2 "Snapshot suites and the not-in-snapshot row pass"
  vlog "$suite_status" "$TMP/suite.log" V9.2 "Transforms equal on four surfaces (parity series)"
  vlog "$suite_status" "$TMP/suite.log" V10.2 "Site-mount tests pass"
  vlog "$suite_status" "$TMP/suite.log" V14.2 "The telemetry canary passes"
  vlog "$suite_status" "$TMP/suite.log" V19.2 "The public-API inventory test passes"
  local docs=PASS wasm=PASS
  docs_build > "$TMP/docs.log" 2>&1 || docs=FAIL
  vlog "$docs" "$TMP/docs.log" V11.2 "Docs build -W; guides, migration and Sybil sessions"
  local combined=PASS
  [ "$suite_status" = PASS ] && [ "$docs" = PASS ] || combined=FAIL
  record "$combined" V7.3 "No mark in a URL; docs cards show the seed's tags" "$( [ "$combined" = PASS ] || log_detail "$TMP/docs.log")"
  if [ "$docs" = PASS ]; then
    wasm_examples > "$TMP/wasm.log" 2>&1 || wasm=FAIL
  else
    wasm=FAIL
    echo "no documentation build" > "$TMP/wasm.log"
  fi
  vlog "$wasm" "$TMP/wasm.log" V12.2 "Gallery runs; every in-browser example renders a result"
  vcheck BUILD "Wheel/sdist, strict Twine and artifact allowlist" artifact_build
  vcheck PACKAGE "Clean wheel: console script, bundle rerun and smoke" wheel_package
  local app=PASS
  app_build > "$TMP/app.log" 2>&1 || app=FAIL
  vlog "$app" "$TMP/app.log" APP "App-flavour site packaged; the app wheel and its allowlist"
  if [ "$app" = PASS ]; then
    vcheck V10.3 "[app] from the built wheels serves the site with its policy" app_serves
  else
    record FAIL V10.3 "[app] from the built wheels serves the site with its policy" "no app wheel"
  fi
  vcheck PARITY "Out-of-process parity on the installed wheel" wheel_parity
}

# A free loopback port: a fixed one may belong to another program.
free_port() {
  "$PY" -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])'
}
node_tools() {
  (cd tools/node && npm ci --ignore-scripts --no-fund --no-audit) \
    && uv run --locked python scripts/checks/npm_audit.py tools/node
}
edge_tests() { (cd tools/node && node --test edge/worker.test.mjs); }
clients() {
  local cli port
  uv run --locked --all-extras --group clients pyeconomics registry export --out tools/node/generated || return 1
  (cd tools/node && npx --no-install openapi-ts && npx --no-install tsc --noEmit && npx --no-install tsc) || return 1
  uv run --locked --all-extras --group clients python scripts/clients/retitle_openapi.py \
    tools/node/generated/openapi.json "$TMP/openapi-titled.json" || return 1
  uv run --locked --all-extras --group clients openapi-python-client generate \
    --path "$TMP/openapi-titled.json" --output-path "$TMP/python-client/pyeconomics_client" \
    --meta none --fail-on-warning || return 1
  cli=$(venv_bin "$ROOT/.venv" pyeconomics)
  port=$(free_port) || return 1
  serving "http://127.0.0.1:$port/healthz" "$cli" serve --port "$port" --workers 1 -- \
    bash -c "cd tools/node && node smoke.mjs http://127.0.0.1:$port '$TMP/ts-run.json'" || return 1
  port=$(free_port) || return 1
  serving "http://127.0.0.1:$port/healthz" "$cli" serve --port "$port" --workers 1 -- \
    uv run --locked --all-extras --group clients python scripts/clients/python_smoke.py \
    "$TMP/python-client" "http://127.0.0.1:$port" "$TMP/py-run.json" || return 1
  uv run --locked --all-extras --group clients python scripts/clients/compare_runs.py "$TMP/ts-run.json" "$TMP/py-run.json"
}
inspector() {
  local cli py port
  export MCP_CATALOG_PATH="$TMP/inspector-catalog.json"
  cli=$(venv_bin "$ROOT/.venv" pyeconomics)
  py=$(venv_python "$ROOT/.venv")
  "$py" scripts/mcp/inspector_checks.py tools/node "$cli" mcp || return 1
  port=$(free_port) || return 1
  serving "http://127.0.0.1:$port/healthz" "$cli" serve --port "$port" --workers 1 -- \
    "$py" scripts/mcp/inspector_checks.py tools/node "http://127.0.0.1:$port/mcp"
}
# ci.yml's web job, step for step, under the local flavour. Playwright and
# Lighthouse need ports 8788 (wrangler dev), 8798 and 8799 (the test APIs):
# stop any other server on them first (AGENTS.md "Web rules").
export ASTRO_TELEMETRY_DISABLED=1 WRANGLER_SEND_METRICS=false
web_data() {
  uv sync --locked --all-extras && web_tools || return 1
  (cd web && npm run data && sha256sum src/data/generated/*.json src/data/generated/validators/*.js > "$TMP/site-data.sha256" \
    && npm run data && sha256sum --check --strict --quiet "$TMP/site-data.sha256")
}
web_static() {
  (cd web && npx --no-install astro check) && uv run --locked prek run eslint-web --all-files
}
web_unit() { (cd web && npm test); }
web_build() { (cd web && SITE_FLAVOUR= npm run build); }
web_dist() { (cd web && npm run test:dist); }
web_parity() { (cd web && npm run test:parity); }
web_e2e() { (cd web && npx --no-install playwright install chromium && npm run e2e); }
web_visual() { (cd web && npm run e2e:visual); }
web_local() { uv run --no-project python scripts/web/package_site.py && (cd web && npm run e2e:local); }
web_lighthouse() { (cd web && npm run lighthouse); }
run_node() {
  CURRENT_MODE=node
  cd "$ROOT" || exit 2
  section "--node"
  vcheck NPM "npm ci and npm audit --audit-level=high in tools/node" node_tools
  vcheck V4.2 "The edge Worker's tests pass" edge_tests
  vcheck CLIENT "TypeScript client generated and type-checked; both clients equal" clients
  vcheck INSPECT "MCP Inspector over stdio and the REST server's /mcp" inspector
  local data=PASS static=PASS unit=PASS build=PASS dist=PASS parity=PASS e2e=PASS visual=PASS local_app=PASS lh=PASS
  web_data > "$TMP/web-data.log" 2>&1 || data=FAIL
  vlog "$data" "$TMP/web-data.log" DATA "Site data exported twice, unchanged; the client generated"
  web_static > "$TMP/web-static.log" 2>&1 || static=FAIL
  web_unit > "$TMP/web-unit.log" 2>&1 || unit=FAIL
  web_build > "$TMP/web-build.log" 2>&1 || build=FAIL
  vlog "$build" "$TMP/web-build.log" V5.3 "The build's headers, indexing and the released-page ledger hold"
  if [ "$build" = PASS ]; then
    web_dist > "$TMP/web-dist.log" 2>&1 || dist=FAIL
    web_parity > "$TMP/web-parity.log" 2>&1 || parity=FAIL
    web_e2e > "$TMP/web-e2e.log" 2>&1 || e2e=FAIL
    web_visual > "$TMP/web-visual.log" 2>&1 || visual=FAIL
    web_local > "$TMP/web-local.log" 2>&1 || local_app=FAIL
    web_lighthouse > "$TMP/web-lighthouse.log" 2>&1 || lh=FAIL
  else
    dist=FAIL parity=FAIL e2e=FAIL visual=FAIL local_app=FAIL lh=FAIL
    for part in dist parity e2e visual local lighthouse; do echo "no build" > "$TMP/web-$part.log"; done
  fi
  vlog "$dist" "$TMP/web-dist.log" V5.2 "Pages, problems, links and JSON-LD tests over dist/"
  vlog "$unit" "$TMP/web-unit.log" V6.2 "Forms, figure equality and snippets (Vitest)"
  vlog "$parity" "$TMP/web-parity.log" V6.3 "Every golden case returns the API's bytes through the calculators"
  local both=PASS
  [ "$unit" = PASS ] && [ "$e2e" = PASS ] || both=FAIL
  vlog "$both" "$TMP/web-e2e.log" V7.2 "Search, filters, seed and coverage tests"
  vlog "$e2e" "$TMP/web-e2e.log" V9.3 "The network-log and no-body tests"
  vlog "$both" "$TMP/web-e2e.log" V15.2 "The event allowlist and form tests"
  vlog "$unit" "$TMP/web-unit.log" V16.2 "Data-flows, security.txt and attribution tests"
  vlog "$both" "$TMP/web-e2e.log" V17.2 "Contrast, reduced-motion and stray-scroll tests"
  [ "$e2e" = PASS ] && [ "$visual" = PASS ] || both=FAIL
  vlog "$both" "$TMP/web-visual.log" V18.2 "Visual baselines (compared on Linux only) and bug-class checks"
  vlog "$local_app" "$TMP/web-local.log" LOCAL "Playwright against serve with the packaged site"
  local all=PASS why=""
  for part in data static unit build dist e2e lh; do
    [ "${!part}" = PASS ] || { all=FAIL; why="$why $part"; }
  done
  record "$all" V3.2 "Build, headers, lint, tests, axe, Lighthouse pass" "${why:+failed:$why}"
}

IMAGE=pyeconomics:verify-phase05
CONTAINER=pyeconomics-verify-$$
image_scan() {
  local trivy="ghcr.io/aquasecurity/trivy:0.69.3@sha256:bcc376de8d77cfe086a917230e818dc9f8528e3c852f7b1aff648949b6258d1c"
  docker build --build-arg "GIT_SHA=$(git rev-parse HEAD)" -t "$IMAGE" . || return 1
  docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v "$TMP:/out" "$trivy" \
    image --skip-version-check --format cyclonedx --output /out/container-sbom.cdx.json "$IMAGE" || return 1
  [ -s "$TMP/container-sbom.cdx.json" ] || fail "no SBOM"
  docker run --rm -v /var/run/docker.sock:/var/run/docker.sock "$trivy" \
    image --skip-version-check --severity CRITICAL,HIGH --ignore-unfixed --exit-code 1 "$IMAGE"
}
image_smoke() {
  local port uid status=0
  port=$(free_port) || return 1
  docker run -d --name "$CONTAINER" --read-only --tmpfs /tmp -p "127.0.0.1:$port:8080" \
    -e PYECONOMICS_WORKERS=2 "$IMAGE" > /dev/null || return 1
  uid=$(docker exec "$CONTAINER" id -u | tr -d '\r')
  [ "$uid" = 10001 ] || { docker rm -f "$CONTAINER" > /dev/null; fail "uid $uid, expected 10001"; }
  # The hosted group is in the image; no excluded library is.
  docker exec "$CONTAINER" python -c "
import importlib.metadata as md
names = {d.metadata['Name'].lower() for d in md.distributions() if d.metadata['Name']}
for banned in ('yfinance', 'keyring', 'blpapi'):
    assert not any(banned in n for n in names), banned
assert {'pyarrow', 'sentry-sdk', 'opentelemetry-api'} <= names, 'pyarrow or the hosted group'
" || status=1
  docker exec "$CONTAINER" python -c "
import sys, pyeconomics
res = pyeconomics.run('foundations.time_value', calculation='future_value', present_value=1000.0, rate=0.05, periods=10)
sys.stdout.buffer.write(res.to_json().encode('utf-8'))
" > "$TMP/expected-run.json" || status=1
  [ "$status" = 0 ] && "$PY" - "$port" "$(git rev-parse HEAD)" "$TMP/expected-run.json" << 'PY' || status=1
import json
import sys
import time
import urllib.error
import urllib.request
port, sha, expected = sys.argv[1:]
base = f"http://127.0.0.1:{port}"
def call(path, body=None):
    request = urllib.request.Request(base + path, data=body, headers={"Content-Type": "application/json"} if body else {})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()
for _ in range(60):
    try:
        status, payload = call("/healthz")
        break
    except OSError:
        time.sleep(0.5)
assert status == 200 and json.loads(payload) == {"status": "ok"}, status
status, payload = call("/version")
version = json.loads(payload)
assert version["git_sha"] == sha and version["mode"] == "hosted", version
run = b'{"calculation":"future_value","present_value":1000.0,"rate":0.05,"periods":10}'
status, payload = call("/v1/models/foundations.time_value/run", run)
assert status == 200 and payload == open(expected, "rb").read(), "the image answered other bytes"
for fmt in ("xlsx", "parquet", "arrow"):
    status, payload = call("/v1/models/foundations.time_value/run?format=" + fmt, run)
    assert status == 200 and payload, fmt
status, payload = call("/v1/series/fred:UNRATE")
problem = json.loads(payload)
assert status == 403 and problem["type"].endswith("/problems/licence-refused") and problem["terms"], status
PY
  docker rm -f "$CONTAINER" > /dev/null 2>&1
  return "$status"
}
run_container() {
  CURRENT_MODE=container
  cd "$ROOT" || exit 2
  section "--container"
  local scan=PASS
  image_scan > "$TMP/image.log" 2>&1 || scan=FAIL
  record "$scan" IMAGE "Image builds; no fixable Critical/High; SBOM kept" "$( [ "$scan" = PASS ] || log_detail "$TMP/image.log")"
  if [ "$scan" = PASS ]; then
    vcheck SMOKE "Running image: wheel bytes, 403 library-only, non-root, hosted group, no excluded library" image_smoke
  else
    record FAIL SMOKE "Running image: wheel bytes, 403 library-only, non-root, hosted group, no excluded library" "no image"
  fi
}

layering() {
  uv run --locked pytest -q tests/surfaces/test_surface_layering.py tests/server/test_server_layering.py \
    tests/mcp/test_mcp_layering.py tests/ai/test_ai_layering.py tests/data/test_layering.py \
    tests/registry/test_model_imports.py tests/parity/test_generator_guard.py \
    tests/server/test_server_telemetry.py tests/server/test_server_user_data.py tests/web/test_legal_pages.py
}
security_gate() {
  uv run --locked prek run semgrep-test --all-files || return 1
  local skip=""
  [ "$(git rev-parse --abbrev-ref HEAD)" != main ] || skip=no-commit-to-branch
  # The sole authorized skip is the branch-name guard when verifying main.
  SKIP="$skip" uv run --locked prek run --all-files
}
secret_scan() {
  git clone -q --no-hardlinks "$ROOT" "$TMP/scan" || return 1
  (cd "$TMP/scan" && git checkout -q --orphan gate-secrets-scan \
    && uv run --project "$ROOT" --locked prek run gitleaks --all-files)
}
cassette_scan() { uv run --locked pytest -q tests/providers/test_cassette_files.py tests/ai/test_ai_cassettes.py; }
# The gate's own audit for both Node projects: `npm audit` with its reviewed,
# dated exceptions (issue #360).
npm_audits() {
  [ -d web/node_modules ] || web_tools || return 1
  uv run --locked python scripts/checks/npm_audit.py tools/node && uv run --locked python scripts/checks/npm_audit.py web
}
# A fresh build: its headers check refuses an unsafe source or an inline
# script, and the licence check reads what the client bundle ships.
headers_licences() {
  uv sync --locked --all-extras && web_tools || return 1
  (cd web && npm run data && SITE_FLAVOUR= npm run build) || return 1
  uv run --locked python scripts/checks/web_licences.py --shipped web/.astro/shipped-packages.json
}
run_security() {
  CURRENT_MODE=security
  cd "$ROOT" || exit 2
  section "--security"
  local layers=PASS gate=PASS secrets=PASS cassettes=PASS npm=PASS web=PASS status=PASS
  layering > "$TMP/layering.log" 2>&1 || layers=FAIL
  vlog "$layers" "$TMP/layering.log" LAYERS "Layering, model-import, generator-guard, telemetry, user-data and legal tests"
  npm_audits > "$TMP/npm.log" 2>&1 || npm=FAIL
  headers_licences > "$TMP/web.log" 2>&1 || web=FAIL
  local both=PASS
  [ "$npm" = PASS ] && [ "$web" = PASS ] || both=FAIL
  record "$both" V3.3 "npm audit and the bundle licence check clean" "$( [ "$npm" = PASS ] || log_detail "$TMP/npm.log")$( [ "$web" = PASS ] || log_detail "$TMP/web.log")"
  security_gate > "$TMP/gate.log" 2>&1 || gate=FAIL
  cassette_scan > "$TMP/cassettes.log" 2>&1 || cassettes=FAIL
  secret_scan > "$TMP/secrets.log" 2>&1 || secrets=FAIL
  local why=""
  for part in layers gate cassettes secrets npm web; do
    [ "${!part}" = PASS ] || { status=FAIL; why="$why $part"; }
  done
  record "$status" V22.4 "Whole-tree secrets, SAST, audits, licences, cassettes, npm audit and headers" "${why:+failed:$why }$( [ "$gate" = PASS ] || log_detail "$TMP/gate.log")"
}

api() { gh api "repos/$REPO$1" "${@:2}"; }
# gcloud's Git Bash wrapper passes its own /c/... path to Python, which only
# works with the path conversion MSYS_NO_PATHCONV turns off.
gcloud() { env -u MSYS_NO_PATHCONV gcloud "$@"; }
newest_run() { # newest_run <workflow file> [event]: "<conclusion> <head sha>" of the newest run on main
  local query="branch=main&per_page=1"
  [ -z "${2:-}" ] || query="$query&event=$2"
  api "/actions/workflows/$1/runs?$query" --jq '.workflow_runs[0] | "\(.conclusion) \(.head_sha)"'
}
live_helper() { uv run --locked --all-extras python scripts/verify_phase05_live.py "$@"; }
launch() { live_helper launch "$TAG" "$1"; }
# A check that compares production's answers with the Python API's runs in the
# release's own locked environment: a result's manifest records its
# dependencies' versions, and main's lock moves after the tag (Phase 5 Step 21's
# verify_launch.py docstring). The tag's tree comes from git archive; the
# scripts and the Inspector are this checkout's.
at_tag() {
  if [ ! -d "$TMP/at-tag" ]; then
    git archive --format=zip -o "$TMP/at-tag.zip" "$TAG" || return 1
    "$PY" -c 'import sys, zipfile; zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])' "$TMP/at-tag.zip" "$TMP/at-tag" || return 1
  fi
  [ -d tools/node/node_modules ] || (cd tools/node && npm ci --ignore-scripts --no-fund --no-audit) || return 1
  # The container's Python and extras (Dockerfile; check_deployed.py's docstring).
  UV_PROJECT_ENVIRONMENT="$TMP/at-tag-venv" uv run --no-config --project "$TMP/at-tag" --locked --python 3.14 \
    --extra server --extra mcp --extra econometrics --extra plot --extra sdmx \
    python -I scripts/verify_phase05_live.py launch "$TAG" "$1"
}
production_runs() {
  launch version,headers,observatory,indexing,redirects,models,edge-cache,origin && at_tag mcp-hosted
}
baseline_fixed() {
  local issue
  for issue in 210 211 212 213 217; do
    gh issue view "$issue" -R "$REPO" --json state --jq .state | grep -qx CLOSED || fail "#$issue is open"
  done
  # A rollback pins traffic; the deploy restores latest (#210).
  gcloud run services describe pyeconomics-api-staging --project=pyeconomics-staging --region=us-central1 \
    --format=json 2> /dev/null > "$TMP/staging-service.json" || fail "gcloud cannot read the staging service"
  "$PY" -c 'import json, sys; t = json.load(open(sys.argv[1]))["status"]["traffic"]; assert len(t) == 1 and t[0].get("latestRevision") and t[0]["percent"] == 100, "staging is not on latest"' "$TMP/staging-service.json"
}
staging_site() {
  local run
  run=$(newest_run deploy-staging.yml) || return 1
  [ "${run%% *}" = success ] || fail "newest deploy-staging run: ${run%% *}"
  live_helper staging "${run#* }"
}
production_deploy() {
  local run
  run=$(api "/actions/workflows/deploy-production.yml/runs?per_page=1" --jq '.workflow_runs[0].id') || return 1
  gh run view "$run" -R "$REPO" --json conclusion,jobs --jq \
    '.conclusion == "success" and ([.jobs[].conclusion] | length == 4 and all(. == "success"))' | grep -qx true \
    || fail "newest deploy-production run $run is not green in every job"
}
production_snapshots() { live_helper production && launch snapshot; }
# Every deploy, probe and ledger workflow's newest run on main is green; the
# hourly probes are read from their scheduled runs, because a dispatched alarm
# proof fails on purpose. Then both snapshot jobs' newest executions.
monitors() {
  local workflow event run
  for workflow in deploy-staging.yml:push staging-health.yml:schedule production-health.yml:schedule \
    providers-heartbeat.yml: providers-live.yml: growth-metrics.yml: zap-baseline.yml:; do
    event=${workflow#*:}
    run=$(newest_run "${workflow%%:*}" "$event") || return 1
    [ "${run%% *}" = success ] || fail "newest ${workflow%%:*} run: ${run%% *}"
  done
  # The release and the registry publish run on a tag and a release, not on main.
  for workflow in release.yml mcp-registry.yml; do
    run=$(api "/actions/workflows/$workflow/runs?per_page=1" --jq '.workflow_runs[0].conclusion') || return 1
    [ "$run" = success ] || fail "newest $workflow run: $run"
  done
  # Each job's newest finished execution succeeded within the last 26 hours
  # (it runs nightly at 23:30 UTC); one still running is not judged.
  local job project
  for job in pyeconomics-snapshots:pyeconomics-production pyeconomics-snapshots-staging:pyeconomics-staging; do
    project=${job#*:}
    gcloud run jobs executions list --job="${job%%:*}" --project="$project" --region=us-central1 \
      --limit=5 --format=json 2> /dev/null > "$TMP/executions.json" || fail "gcloud cannot list ${job%%:*}'s executions"
    "$PY" - "$TMP/executions.json" << 'PY' || fail "${job%%:*}'s newest finished execution"
import datetime as dt
import json
import sys
done = [e["status"] for e in json.load(open(sys.argv[1])) if e.get("status", {}).get("completionTime")]
newest = max(done, key=lambda s: s["completionTime"])
finished = dt.datetime.fromisoformat(newest["completionTime"].replace("Z", "+00:00"))
assert newest.get("succeededCount") == 1, "it did not succeed"
assert dt.datetime.now(dt.UTC) - finished < dt.timedelta(hours=26), "it is older than a night"
PY
  done
  # The status page shows every monitor up.
  "$PY" -c '
import urllib.request
request = urllib.request.Request("https://status.pyeconomics.dev/", headers={"User-Agent": "pyeconomics-verify/1.0"})
with urllib.request.urlopen(request, timeout=30) as response:
    page = response.read().decode("utf-8", "replace")
assert "All services are online" in page, "the status page reports an incident"
' || fail "status page"
  budgets
}
# Read-only; the billing account and budgets are never printed. Each project's
# alerting budget is found by its scope and its topic rather than its name.
budgets() {
  local billing
  billing=$(gcloud billing projects describe pyeconomics-production --format='value(billingAccountName)' 2> /dev/null) || fail "gcloud cannot read the project's billing"
  gcloud billing budgets list --billing-project=pyeconomics-production --billing-account="${billing#billingAccounts/}" --format=json 2> /dev/null > "$TMP/budgets.json" || fail "gcloud cannot list budgets"
  gcloud projects describe pyeconomics-production --format='value(projectNumber)' 2> /dev/null > "$TMP/production-number" || fail "production project number"
  "$PY" - "$TMP/budgets.json" "$(tr -d '\r\n' < "$TMP/production-number")" << 'PY'
import json
import sys
budgets = json.load(open(sys.argv[1]))
# A project may hold more than one budget (production's spend cap has no
# topic); its alerting budget is the one that publishes to <env>-budget-alerts.
def scoped(number, env):
    found = [b for b in budgets if b.get("budgetFilter", {}).get("projects") == [f"projects/{number}"]
             and b.get("notificationsRule", {}).get("pubsubTopic", "").endswith(f"/topics/{env}-budget-alerts")]
    assert len(found) == 1, f"no single {env} budget publishing its alerts"
    return found[0]
for number, env, units in (("129496897969", "staging", None), (sys.argv[2], "production", 10)):
    budget = scoped(number, env)
    amount = budget["amount"]["specifiedAmount"]
    assert amount.get("currencyCode") == "USD" and int(amount.get("units", 0)) >= 1, "budget amount"
    assert units is None or int(amount["units"]) == units, "production's budget is not $10"
    assert {0.5, 0.9, 1.0} <= {t["thresholdPercent"] for t in budget["thresholdRules"]}, "thresholds"
PY
}
ledger() {
  local run
  run=$(newest_run growth-metrics.yml) || return 1
  [ "${run%% *}" = success ] || fail "newest growth-metrics run: ${run%% *}"
  gh issue view 298 -R "$REPO" --json comments > "$TMP/ledger.json" || return 1
  "$PY" - "$TMP/ledger.json" << 'PY'
import ast
import json
import re
import sys
from pathlib import Path
comments = json.load(open(sys.argv[1]))["comments"]
assert comments, "the ledger has no comment"
newest = comments[-1]["body"]
assert re.search(r"day \d+ of 90", newest), "no Gate G3 day"
tree = ast.parse(Path("scripts/growth_metrics.py").read_text(encoding="utf-8"))
events = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "EVENTS")
names = [e if isinstance(e, str) else e[0] for e in events]
missing = [name for name in names if name not in newest]
assert not missing, f"the newest ledger comment lacks {missing}"
PY
}
legal_pages() { live_helper production; }
attested() {
  "$PY" - "$1" "$2" "$3" << 'PY'
import json
import sys
import urllib.parse
import urllib.request
host, project, version = sys.argv[1:]
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "pyeconomics-verify/1.0"}), timeout=30) as response:
        return json.load(response)
data = fetch(f"https://{host}.org/pypi/{project}/{version}/json")
assert data["urls"], (project, version)
for item in data["urls"]:
    name = urllib.parse.quote(item["filename"], safe="")
    provenance = fetch(f"https://{host}.org/integrity/{project}/{version}/{name}/provenance")
    assert provenance["attestation_bundles"], item["filename"]
PY
}
candidates() {
  attested test.pypi pyeconomics 1.0.0rc1.dev1 && attested test.pypi pyeconomics-app 1.0.0rc1.dev1 \
    && attested pypi pyeconomics 1.0.0rc1 && attested pypi pyeconomics-app 1.0.0rc1
}
required_checks() {
  api /branches/main/protection/required_status_checks --jq \
    '.strict == true and (.contexts | length == 26 and index("phase-verify-fast (05)") != null and index("phase-verify-security (05)") != null)' | grep -qx true
}
# Each environment deploys from its declared refs and holds its named secrets;
# the repository holds none.
environment_policy() {
  local name
  for name in staging production growth production-health; do
    api "/environments/$name" --jq '.deployment_branch_policy.custom_branch_policies == true' | grep -qx true || fail "$name lacks a custom branch policy"
    api "/environments/$name/deployment-branch-policies" --jq '[.branch_policies[] | "\(.type):\(.name)"] | sort | join(",")' > "$TMP/refs-$name" || return 1
    gh secret list -R "$REPO" --env "$name" --json name --jq '[.[].name] | sort | join(",")' > "$TMP/secrets-$name" || return 1
  done
  "$PY" - "$TMP" << 'PY' || return 1
import sys
from pathlib import Path
tmp = Path(sys.argv[1])
def read(kind, name):
    return set(filter(None, (tmp / f"{kind}-{name}").read_text().strip().split(",")))
assert read("refs", "staging") == {"branch:main"}, read("refs", "staging")
assert read("refs", "growth") == {"branch:main"}, read("refs", "growth")
assert read("refs", "production-health") == {"branch:main"}, read("refs", "production-health")
production = read("refs", "production")
assert "branch:main" in production and any(ref.startswith("tag:v") for ref in production), production
assert {"CF_ACCESS_CLIENT_ID", "CF_ACCESS_CLIENT_SECRET", "CLOUDFLARE_API_TOKEN"} <= read("secrets", "staging")
assert {"CLOUDFLARE_API_TOKEN"} <= read("secrets", "production")
assert read("secrets", "growth") == {"GRAFANA_READ_TOKEN"}, read("secrets", "growth")
PY
  [ "$(gh secret list -R "$REPO" --json name --jq length)" = 0 ] || fail "a repository secret exists"
}
run_live() {
  CURRENT_MODE=live
  cd "$ROOT" || exit 2
  section "--live"
  vcheck V1.3 "#210-#213 and #217 closed; staging on latest traffic" baseline_fixed
  # One staging run covers the site, its design and its snapshot series.
  local staging=PASS snapshots=PASS
  staging_site > "$TMP/staging.log" 2>&1 || staging=FAIL
  vlog "$staging" "$TMP/staging.log" V4.3 "Staging site: SHA, headers, API; Access refuses; edge 429"
  vcheck V6.4 "check_deployed.py passes on production, against the release's lock" "at_tag parity"
  production_snapshots > "$TMP/snapshots.log" 2>&1 || snapshots=FAIL
  [ "$staging" = PASS ] || snapshots=FAIL
  vlog "$snapshots" "$TMP/snapshots.log" V8.3 "Staging and production series from the snapshot"
  vcheck V13.2 "Newest production deploy green in every job" production_deploy
  vcheck V13.3 "Production: SHA, headers, runs, edge cache, origin refusal, MCP" production_runs
  vcheck V14.3 "Probes, deploys and ledgers green; snapshot jobs; status page; budgets" monitors
  vcheck V15.3 "The newest ledger comment holds every count" ledger
  vcheck V16.3 "The legal pages answer on production" legal_pages
  vlog "$staging" "$TMP/staging.log" V17.3 "Staging serves the design's fonts and tokens"
  vcheck V19.3 "rc1.dev1 and rc1 published with provenances, both distributions" candidates
  vcheck V20.2 "The newest ZAP baseline found no High issue" "launch zap"
  vcheck V21.2 "1.0.0 on PyPI; registry remote; RTD stable 1.0; release; repository" "launch pypi,registry,docs,release,repository"
  vcheck V22.7 "main requires 26 strict checks, both 05 jobs among them" required_checks
  vcheck V22.8 "Environments' refs and secret names; no repository secret" environment_policy
}

# Run the isolated helper with every ambient credential removed; the tested
# credential chain may read the maintainer's OS keyring. No value is logged.
isolated_helper() { # isolated_helper <python> <args...>
  "$PY" - "$ROOT/scripts/verify_phase05_live.py" "$TMP" "$@" << 'PY'
import os
import subprocess
import sys
from pathlib import Path
script, temp, py, *args = sys.argv[1:]
env = {k: v for k, v in os.environ.items() if not k.endswith("_API_KEY") and not k.startswith("PYECONOMICS_")}
env.update(PYECONOMICS_CONFIG_DIR=str(Path(temp) / "recipe-config"), PYECONOMICS_CACHE_DIR=str(Path(temp) / "recipe-cache"))
subprocess.run([py, "-I", script, *args], cwd=temp, env=env, check=True)
PY
}
published_install() {
  local py
  uv venv --no-config --seed --python "$(interpreter)" "$TMP/published" || return 1
  py=$(venv_python "$TMP/published")
  "$py" -m pip --isolated install --timeout 30 --retries 2 --index-url https://pypi.org/simple/ "pyeconomics==${TAG#v}" || return 1
  (cd "$TMP" && "$py" -m pip check) || return 1
  isolated_helper "$py" published "${TAG#v}" "$(venv_bin "$TMP/published" pyeconomics)" || return 1
  # verify_launch's clean installs on 3.12 and 3.15, the app and the MCP server by uvx.
  [ -d tools/node/node_modules ] || (cd tools/node && npm ci --ignore-scripts --no-fund --no-audit) || return 1
  launch install,app,mcp-local
}
# The alarm evidence: Step 14's proofs in the runbook, and this step's public
# re-fire of production-health, its issue and the maintainer's confirmation.
alarms() {
  "$PY" - "$QA" "$REPO" << 'PY'
import json
import re
import subprocess
import sys
from pathlib import Path
body = Path(sys.argv[1]).read_text(encoding="utf-8")
repo = sys.argv[2]
def gh(*args):
    return json.loads(subprocess.check_output(["gh", *args]))
# The failed run's notification, read back from the maintainer's GitHub
# notification inbox (the maintainer asked for this proof, not a typed one).
thread = re.search(r"^Notification received: GitHub notification thread ([0-9]+)\b", body, re.M)
assert thread, "no notification thread"
note = gh("api", f"notifications/threads/{thread[1]}")
assert (note["reason"], note["subject"]["title"]) == ("ci_activity", "production-health workflow run failed for main branch"), note["subject"]["title"]
assert note["repository"]["full_name"] == repo, note["repository"]["full_name"]
match = re.search(r"^Public production-health alarm run: https://github.com/[^/]+/[^/]+/actions/runs/([0-9]+)", body, re.M)
assert match, "no alarm run"
run = gh("run", "view", match[1], "-R", repo, "--json", "workflowName,conclusion,event,headBranch,jobs")
assert (run["workflowName"], run["conclusion"], run["event"], run["headBranch"]) == ("production-health", "failure", "workflow_dispatch", "main"), run
jobs = {job["name"]: job["conclusion"] for job in run["jobs"]}
assert jobs.get("report the check's failure") == "success", jobs
issue = re.search(r"^Public production-health issue: https://github.com/[^/]+/[^/]+/issues/([0-9]+)", body, re.M)
assert issue, "no alarm issue"
evidence = gh("issue", "view", issue[1], "-R", repo, "--json", "body,state,comments,labels")
assert evidence["state"] == "CLOSED" and match[1] in evidence["body"], "issue state or run link"
assert any(label["name"] == "production-health" for label in evidence["labels"]), "label"
assert any("phase05-qa-findings.md" in comment["body"] for comment in evidence["comments"]), "QA comment"
runbook = Path("docs/operations/production.md").read_text(encoding="utf-8")
assert runbook.count("The maintainer confirmed") >= 4, "Step 14's confirmed proofs"
newest = gh("api", f"repos/{repo}/actions/workflows/production-health.yml/runs?branch=main&event=schedule&per_page=1")
assert newest["workflow_runs"][0]["conclusion"] == "success", "newest scheduled production-health run is not green"
PY
}
earlier_phases() {
  # Phase 4 executes Phase 3 --post (which executes Phase 2's, then Phase
  # 1's) as V16.6. Require its fresh nested verdict, so each command runs once.
  HYPOTHESIS_PROFILE=ci bash scripts/verify-phase04.sh --post > "$TMP/phase04.log" 2>&1
  local fourth=$?
  log_detail "$TMP/phase04.log"
  [ "$fourth" -eq 0 ] && grep -qE '^PASS  V16\.6[[:space:]]' "$TMP/phase04.log"
}
main_ci() {
  local sha run
  sha=$(api /commits/main --jq .sha) || return 1
  run=$(gh run list -R "$REPO" --workflow ci.yml --branch main --event push --commit "$sha" --limit 1 --json databaseId --jq '.[0].databaseId') || return 1
  [ -n "$run" ] || fail "no CI run for main HEAD"
  gh run view -R "$REPO" "$run" --json conclusion --jq '.conclusion == "success"' | grep -qx true
}
pr_checks() {
  local branch
  gh auth status > /dev/null 2>&1 || return 1
  branch=$(git rev-parse --abbrev-ref HEAD)
  if [ "$branch" != main ]; then
    gh pr checks "$branch" -R "$REPO"
  else
    main_ci
  fi
}
run_post() {
  CURRENT_MODE=post
  cd "$ROOT" || exit 2
  section "--post"
  vcheck V21.3 "Clean installs from PyPI, serve with the app, MCP by uvx, keyless data" published_install
  vcheck V22.5 "Alarm proofs and the public re-fire recorded, confirmed and closed" alarms
  vcheck V22.6 "Phase 4 full --post (with Phases 3, 2 and 1) remains green" earlier_phases
  vcheck PR "Current pull request checks or main HEAD CI" pr_checks
}

START=$SECONDS
run_static
case "$MODE" in
  --python) run_python ;;
  --node) run_node ;;
  --container) run_container ;;
  --security) run_security ;;
  --live) run_live ;;
  --all) run_python; run_node; run_container; run_security ;;
  --post) run_python; run_node; run_container; run_security; run_live; run_post ;;
esac
section "Summary ($MODE, $((SECONDS - START))s)"
printf '%-10s %6s %6s\n' mode passed failed
for m in fast python node container security live post; do
  if [ -n "${MODE_PASS[$m]:-}${MODE_FAIL[$m]:-}" ]; then
    printf '%-10s %6s %6s\n' "$m" "${MODE_PASS[$m]:-0}" "${MODE_FAIL[$m]:-0}"
  fi
done
if [ "$FAILED" = 0 ]; then echo "RESULT: PASS"; exit 0; fi
echo "RESULT: FAIL"
exit 1
