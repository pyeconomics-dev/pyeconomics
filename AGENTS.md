# AGENTS.md

The rules every coding-agent session in this repository follows: Claude Code,
Codex, Cursor, Antigravity or any other. `CLAUDE.md` imports this file. Humans
follow the same rules through [CONTRIBUTING.md](CONTRIBUTING.md).

The project roadmap is [docs/roadmap/ROADMAP.md](docs/roadmap/ROADMAP.md); each
phase has its own roadmap beside it (`docs/roadmap/phaseNN-roadmap.md`). When a
rule here or in a topic file and the roadmap disagree, the roadmap wins; fix the
rule in the same pull request.

## Never print secrets

- Never print, echo, log or paste environment variables, tokens, API keys or
  passwords in a session: no `env`, `printenv`, `set`, `Get-ChildItem Env:`,
  `echo $SOME_TOKEN`, `gh auth token` or `cat .env`. Check that a variable
  exists by name only (for example `test -n "${VAR+x}"`), never by value.
- Never write a real credential into a file, test, fixture, commit message,
  issue or pull request. The gate blocks even fake credentials in docs; refer
  to a test key by its location instead.
- Session transcripts can leak. Treat everything you print as public.

## Where the rules are

This file holds the rules every task follows. The rest are in topic files, which
bind exactly as this file does. Before you read code in or edit a path below, read
in full every file its row names; a task that touches several rows reads them all.
A subagent that edits is told which to read. A roadmap, comment or record that
cites this file's "Web rules", "Design rules" and so on means the file named under
that heading here.

In the table a bare name is a file in `docs/agents/`: `registry` is
`docs/agents/registry.md`. A path that starts with a package's name, such as
`data/` or `server/`, is under `src/pyeconomics/`.

| Path or work | Read first |
|---|---|
| `src/pyeconomics/core/`, `src/pyeconomics/models/`, `scripts/new_model.py`, `tests/golden/`, `tests/models/`, `tests/registry/` | `registry`; a catalog batch: `catalog`; a model with live data: `bindings` |
| `syllabi/` | `catalog`, `web/AGENTS.md` |
| Any text naming an exam program or its issuer | `catalog` |
| `src/pyeconomics/data/`, `tests/data/`, `tests/providers/`, `scripts/record_cassettes.py`, `providers-live.yml`, `docs/data/` | `data-layer`, and the rows below that apply |
| `data/transport/`, `scripts/browser_boundary.py` | `proxy-browser` |
| `data/usage/`, `data/credentials/`, a paid provider, `scripts/byok_smoke.py`, `src/pyeconomics/integrations/`, `scripts/openbb/`, `docs/data/` | `premium-data` |
| `data/snapshots/`, `data/history.py`, `server/snapshot_job.py` | `snapshots` |
| `data/catalog/`, `core/transforms.py` | `data-catalog`, `premium-data` (the fallback policy) |
| `core/binding.py`, `data/bindings.py`, `tests/data/bindings/` | `bindings` |
| `src/pyeconomics/surfaces/`, `cli/`, `exports/`, `server/`, `scripts/clients/` | `surfaces`, `parity` |
| `src/pyeconomics/mcp/`, `scripts/mcp/`, `server.json` | `mcp`, `surfaces`, `parity` |
| `tests/parity/`, `scripts/parity/` | `parity` |
| `src/pyeconomics/ai/`, `tests/ai/` | `ai-narrative` |
| `web/`, `scripts/web/`, `tests/web/`, `tools/node/`, `packages/pyeconomics-app/`, `server/site.py`, `server/local_keys.py`, the deploy workflows | `web/AGENTS.md` |
| `web/src/`, `web/tests/`, `docs/design/`: how a page looks, reads or behaves | also `design`, `website` |
| `server/observability.py`, `web/src/lib/error-reporting.ts`, `production-health.yml` | `observability` |
| `web/src/lib/events.ts`, `web/vendor/umami/`, sign-up forms, `/pro/`, `scripts/growth_metrics.py`, `growth-metrics.yml` | `growth-signals` |
| `web/src/content/legal/`, a legal page, a provider's terms or notice | "Legal and trust rules" below |
| `docs/` pages and notebooks, `docs/_ext/`, `scripts/docs/` | `documentation` |

A new rule goes in its topic file, and here only when every task needs it. This
file with what it imports stays under 40,000 characters, and nothing imports a
topic file into it, because an agent loads this file whole at startup
(`tests/repo/test_agent_rules.py`). A new topic file gets its heading here, its row
above and its `TOPICS` entry in that test.

## Repository layout

```
src/pyeconomics/   the package (src layout); py.typed
tests/             unit · golden · property · contract · parity · e2e
  checks/          tests for scripts/checks
  providers/       the provider contract suite, the toy providers and the
                   cassettes under cassettes/<provider>/
  fixtures/legacy/ 0.2.x characterization fixtures, byte-exact: never edit
  parity/          the cross-surface parity suite and its stand-in world
  ai/              the AI narrative's tests and synthetic cassettes
  integrations/    the OpenBB bridge's tests over a scripted OpenBB
  web/             tests for scripts/web (the site data export), and e2e_api.py,
                   the API the web app's Playwright tests run against
scripts/checks/    the gate's own checks (licences, lock index, dist contents …)
scripts/clients/   the clients job's helpers (retitle, smoke, compare)
scripts/mcp/       the mcp-inspector job's helper (the Inspector's checks)
scripts/parity/    the parity job's helper (the installed wheel's surfaces) and
                   check_deployed.py (a deployed API against the wheel)
scripts/openbb/    check_bridge.py, the openbb-bridge job's check of both
                   directions beside OpenBB's own package
scripts/docs/      export_wasm.py, which the documentation build runs, and
                   pin_wasm.py, which writes the in-browser lockfile by hand
scripts/web/       the site data export the web app builds from, the
                   calculators' validator compiler, their MCP snippet runner,
                   syllabi.py, the one loader of syllabi/, and
                   package_site.py, which copies a build into the app wheel
scripts/record_cassettes.py  records a provider's cassettes live: a local act
tools/node/        the one Node workspace: the TypeScript client's generator and
                   the MCP Inspector
scripts/legacy/    the 0.2.x fixture recorder, byte-exact: never edit
.semgrep/          project semgrep rules and their tests
docs/adr/          architecture decision records
docs/agents/       the topic files of these rules ("Where the rules are")
docs/roadmap/      the project and phase roadmaps: the ledger of what is done
docs/tutorials/    the ordered tutorial track; docs/how-to/ the recipes; both,
                   and docs/migration.md, run as sessions under Sybil;
                   docs/tutorials/finance/ the Python-for-finance notebooks
docs/examples/     the gallery's scripts, which the documentation build runs
docs/wasm/         the in-browser marimo notebooks and their pinned lockfile
web/               the Astro site (Phase 5, ADR-0013 decision 2): its own Node
                   project and lockfile beside tools/node/, its build data only
                   from scripts/web/export_site_data.py; csp.config.ts holds
                   the one policy, scripts/ the build's checks, tests/unit
                   Vitest and tests/e2e Playwright
syllabi/           syllabus crosswalks: a JSON Schema and one TOML file per
                   syllabus version; Phase 5 seeds the 2027 CFA Program
                   (decision 12), Phase 7 adds the rest and plan.toml, the
                   catalog plan, with its own schema
packages/pyeconomics-app/  the uv workspace member whose wheel carries only
                   the built site, behind the [app] extra (decision 16)
planning/          roadmodel's planning kit, re-exported by its updater: never edit
```

The target layout, as phases add it, is in ROADMAP §3: `core/`, `models/`,
`data/`, `cli/`, `server/` and `mcp/` under `src/pyeconomics/`, with
`surfaces/` (Phase 4 Step 2, ADR-0012) beneath the last three, and `ai/`
(Phase 4 Step 11), the optional narrative, beside them, and `integrations/`
(Phase 6 Step 16), which other programs load and pyeconomics never does.

## Registry rules

Read `docs/agents/registry.md` before work on a model, its metadata, formulas,
examples or golden cases, or `src/pyeconomics/core/`. Never copy CFA Program
curriculum text, questions or worked examples.

## Catalog rules

Read `docs/agents/catalog.md` before work on a Phase 7 catalog batch, `syllabi/`,
or any text that names an exam program or its issuer. **No agent opens garp.org,
cfainstitute.org or cmtassociation.org,** by any tool, a mirror or a search
limited to them included.

## Data layer rules

Read `docs/agents/data-layer.md` before work on anything in
`src/pyeconomics/data/`, a provider, a key, the cache or a cassette. The five
sections after this one add to it.

## Proxy and browser rules

Read `docs/agents/proxy-browser.md` before work on the transport, proxies, or what
runs under Pyodide.

## Premium data rules

Read `docs/agents/premium-data.md` before work on a paid (`byok` or
`premium-local`) source, plans, the usage ledger, the fallback policy, the OpenBB
bridge, the premium guides or a referral link. No licensed value reaches an agent
session, the repository or the hosted service.

## Snapshot rules

Read `docs/agents/snapshots.md` before work on the hosted data plane
(`data/snapshots/`: its set, writer and reader) or a series' long history.

## Data catalog rules

Read `docs/agents/data-catalog.md` before work on a data concept, its candidates,
the resolver or a transform.

## Bindings rules

Read `docs/agents/bindings.md` before work on binding a model to live data.

## Surface rules

Read `docs/agents/surfaces.md` before work on the command line, the REST API, the
exports, hosted mode, the error table or `surfaces/`.

## MCP rules

Read `docs/agents/mcp.md` before work on the MCP server, its tools and Registry
entry, or the agent evaluation. Never run the stand-in world
(`tests/data/catalog/catalog_world.py`) outside pytest.

## Parity rules

Read `docs/agents/parity.md` before work on anything that could change the bytes a
surface answers, or `tests/parity/`.

## AI narrative rules

Read `docs/agents/ai-narrative.md` before work on `src/pyeconomics/ai/`, its
prompt, prices or cassettes.

## Web rules

Read `web/AGENTS.md` before work on the site, its build data, the edge Worker,
`syllabi/`, the local app and its wheel, or a deploy.

## Observability rules

Read `docs/agents/observability.md` before work on errors, telemetry, the
browser's error reports or a production alarm.

## Growth signal rules

Read `docs/agents/growth-signals.md` before work on analytics events, the tracker,
a sign-up form, `/pro/` or the growth metrics.

## Legal and trust rules

From Phase 5 Step 16, which builds the legal and trust pages (ADR-0013 decision 20;
ROADMAP §4 5.7):

- The privacy policy is generated from `web/src/content/legal/data-flows.json`
  (validated in `web/src/lib/legal.ts`). A new processor, origin, host, log, region
  or retention period is a change to that file in the same pull request:
  `web/tests/unit/legal.test.ts` fails on a `connect-src` or `form-action` origin no
  flow names, and `tests/web/test_legal_pages.py` on a row of ADR-0013's "Personal
  data" table, a host the service sends to (Sentry, OTLP, the heartbeat, Upstash) or
  a log it keeps that no flow describes. Never state a vendor's fact the vendor's
  own page does not.
- `/sources/` is generated from `sources.json`, whose `snapshot_series` comes from
  `snapshot_set()`. FRED's notice appears on the built site only inside an element
  marked `data-local-only` (`web/tests/site/`): the hosted site never serves FRED.
- The hypothetical-results legend (FINRA Rule 2214(c)(4) as the template, CFTC Rule
  4.41(b)(1) for futures) follows the registry's tags (`legal.ts SIMULATED_TAGS`,
  `FUTURES_TAGS`), never a list of ids: a model that simulates declares a tag, and
  `legal.test.ts` fails on a model whose title or summary names Monte Carlo, a
  backtest or historical simulation without one. Adding a tag changes no output, so
  no model version.
- A quoted term (the New York Fed's, the OECD's, FINRA's, the CFTC's) is verbatim
  from the source as read on a date the page or the code records; reread it before
  changing it. Each New York Fed reference rate's notice is built in
  `providers/nyfed.py` (`_reference_notice`, with `DTCC_NOTICE` on SOFR and BGCR).
- An open legal question is shown on its page through `CounselNote.astro`, in words
  `docs/operations/counsel-review.md` repeats (the dist test holds them equal). It
  goes only when it is answered, the answer is recorded in that file's outcome table
  and the change it asks for is made. The maintainer waived counsel's review
  (2026-11-25), so Step 20's AI legal review gave those answers; it is recorded as an
  AI review, never as counsel's.
- `security.txt` is written by `web/scripts/indexing.ts` from
  `web/src/lib/security-txt.ts` into every build but the app wheel's; never put one
  in `public/`. Its `Expires` stays under a year ahead and the unit test fails 30 days
  before it passes: renew it as `docs/operations/production.md` section 13.1 says.
  Cloudflare's assets send a bare `text/plain`, so `web/scripts/headers.ts` gives it
  `text/plain; charset=utf-8` in `_headers` (RFC 9116 section 3); `wrangler dev`
  adds the charset itself, so only a deployed site shows the difference.
- `/legal/licence/` reads `LICENSE`, `NOTICE` and the production tree of
  `web/package-lock.json` at build time (`web/src/lib/licences.ts`); its
  `BUILD_OUTPUT` is held equal to `scripts/checks/web_licences.py`'s.
- A permission grant (`docs/operations/permissions.md`) becomes its own
  reclassification pull request with tests (ADR-0005 rule 7); nothing else changes a
  provider's licence class, and silence leaves a source library-only.

## Design rules

Read `docs/agents/design.md` before work on how any page looks, moves or reads, a
visual baseline or a dogfooding round.

## Website rules

Read `docs/agents/website.md` before work on a Phase 7 website step, or any change
to what a page does.

## Documentation rules

Read `docs/agents/documentation.md` before work on a tutorial, how-to guide, the
migration guide, the gallery, an in-browser notebook, a study path or any example
that runs.

## Units

Rates, returns, yields and percentages are decimals in every API (`0.05`, not
`5`), as ADR-0008 fixes. Every numeric input and output declares its unit.

## Testing

- Run tests with `uv run pytest`, never `python -m pytest`: that puts the
  working directory on `sys.path` and can import a stale copy of the package.
- Sockets are disabled in tests (`pytest-socket`); no test touches the
  network. Warnings are errors. `-m "not live"` is in `addopts`; the opt-in
  live suite is `uv run pytest -m live --force-enable-socket tests/providers`.
- Test basenames stay unique repo-wide (mypy maps them to top-level modules):
  the provider contract suite is `tests/providers/provider_contract.py`,
  because `tests/contract.py` is the model contract.
- Golden tests (cited values with tolerances) and property tests (hypothesis)
  are required for every model from Phase 2. Start a model with
  `uv run python scripts/new_model.py <id>`; the golden format is in
  `tests/golden/README.md`, and CONTRIBUTING's "How it is checked" lists the
  checks a model meets.
- Mark a property test `@pytest.mark.invariant("<model id>", "<invariant id>")`
  for each invariant a model declares, and an independent-library comparison
  `@pytest.mark.oracle("<model id>")`. An oracle test never skips: a missing
  library must fail the suite.
- Never cite the CFA Program curriculum in a golden source or a reference.
- Coverage must stay at or above 95% (branch coverage), and `core/` at 95% and
  `models/` at 90% on their own (`scripts/checks/coverage_floors.py`). ci.yml's
  `tests` job measures it on Python 3.14 and later, where coverage's
  `sys.monitoring` core handles branches; 3.12 and 3.13 run every test without
  measuring. A branch that only those versions take needs its own check.

## File headers

- Python files open with three lines; ruff's `CPY001` requires the copyright
  line:
  ```python
  # <repo-relative path>
  # Copyright <year> Pyeconomics LLC
  # SPDX-License-Identifier: Apache-2.0
  ```
- The copyright holder is Pyeconomics LLC, to which the maintainer assigned the
  project in writing (Phase 6 Step 7; ADR-0009). `tests/repo/test_file_headers.py`
  fails on a tracked file whose copyright line names anyone else, and
  `scripts/new_model.py` writes the line. `CITATION.cff` and `pyproject.toml`'s
  `authors` keep the maintainer: they record authorship, not ownership.
- YAML and TOML files start with `# <repo-relative path>`. Markdown and JSON
  follow their own conventions (JSON allows no comments).

## The security gate

The pre-commit hook (prek, `.pre-commit-config.yaml`) is the per-step security
gate: secret scan (gitleaks), SAST (bandit, semgrep with project rules),
dependency audits (`pip-audit`, and `npm audit` for `tools/node`) and the
runtime licence allowlist, beside the quality toolchain. CI re-runs the same
hooks as required checks.

- It is fail-closed. A finding blocks the commit: fix it in the same step.
- Never use `SKIP=` or `--no-verify` on your own judgement. A bypass is for a
  genuine emergency only, needs the maintainer's approval, and is recorded in
  the pull request body's "Security gate bypass" field with the hook, the
  commit and the justification.
- Before each commit, also review the diff for sensitive data: no key in a log,
  manifest, cache, exception or export; no licensed data in fixtures; least
  privilege for every token and workflow permission.
- The wheel's floors follow what Pyodide ships (`numpy`, `pandas`, `pydantic`
  and `platformdirs` above all; ci.yml's pyodide job installs the wheel there),
  so a floor moves only when the code needs it. `uv.lock` is what CI runs:
  Dependabot's uv updates use `versioning-strategy: increase-if-necessary`. They
  do not touch `pylock.toml`: regenerate it on the pull request.
- An advisory with a patched release is fixed, by an upgrade or an `overrides`
  pin. One with none, in build, test or docs tools alone, may get a dated entry
  in `scripts/checks/audit_exceptions.toml` (for Node, through
  `scripts/checks/npm_audit.py`, issue #360) or
  `scripts/checks/pip_audit_exceptions.toml` (for Python, through
  `scripts/checks/pip_audit.py`, issue #500): only with the maintainer's
  approval, in a pull request that records it, with a tracking issue. Each
  check refuses an entry for anything in the shipped/runtime closure (`npm
  audit --omit=dev`; `uv.lock`'s runtime closure of project dependencies,
  extras and `hosted`), one with a patched release, one more than 45 days long,
  one past its date and one that matches nothing, so remove the entry when the
  fix reaches the lockfile. An entry is not a bypass of the gate, and nothing
  else is a substitute for one.
- A new runtime dependency must pass the licence allowlist (ADR-0004). Run
  `uv add`, `uv lock` and `uv export` with `--no-config`, so a user-level
  private index never reaches `uv.lock`.

## The step lifecycle

Roadmap steps run one at a time unless the Execution Order explicitly permits
parallel steps. Each runs in its own conversation, following all six stages
(ROADMAP §5 "Step lifecycle"; the phase roadmap's Overview restates them):

1. **Create the branch first.** Before any other action, run
   `git checkout -b <the step's **Branch:** line>` from a clean, up-to-date
   `main`. `main` is protected with `enforce_admins`; a direct push fails.
2. **Work on the branch**, passing the security gate on every commit.
3. **Open the pull request, then mark the step.** `gh pr create --base main`
   with a Conventional Commits title and a body that references the step and
   its acceptance criteria. Then set the step's `**Status:**` line to
   `Complete — PR #<n> (<YYYY-MM-DD>)`, append ` ✅` to its heading, set its
   Summary Table cell, and commit (`docs: mark Phase N Step M complete`) and
   push on the same branch.
4. **Wait for every required check, then squash-merge**
   (`gh pr merge <n> --squash --delete-branch`). If the branch falls behind,
   `gh pr update-branch --rebase`; never merge `main` into it. A step that
   deploys or publishes is not done until its Deployed & verified check
   passes.
5. **Retire the branch**: `git switch main`, `git pull --ff-only`,
   `git fetch --prune`, and delete local branches whose upstream is gone.
6. **Dispose of every finding, then declare completion** with the exact line
   the roadmap gives, as the last line of the response.

**Status rule.** The phase roadmap on `main` is the ledger. A step is complete
exactly when its own pull request, carrying its `Complete` line, merges. Never
mark a step complete from your own reading of the git history. Start a step
only after its prerequisites read `Complete`, following any explicit parallelism
or prerequisite exception in the roadmap's Execution Order.

Phase 3's named external-approval exception permits Steps 10–20 and the
phase to complete with SEC EDGAR explicitly deferred, after Step 10 verifies
the four unblocked Step 7 providers. It does not mark Step 7 complete or waive
any shipped provider's checks. Use the roadmap's exact release provider set
and carry-over rules; neither SEC access nor GitHub Sponsors approval gates
independent development or Phase 4 entry.

**Triage rule.** Classify every finding that is not the step before acting on
it (ROADMAP §5 "Defect handling & triage"). Each class has one destination and
a label: `spec-rot` (edit the step's task now), `upstream-gap` (patch the
earlier step and the carry-over list), `bug` (fix in-step only if it blocks
the step, otherwise an issue), `model-error` (High: `fix/` branch, golden test,
errata), `architecture` (an issue for a future phase), `process` (write it
where the next session reads it; make it a check if it is a rule) and
`security` (jumps the queue by severity). A finding that is only described in
chat is not disposed of. A pull request holds its step plus blocking fixes
only, and lists the issues it opened.

## Commits and pull requests

- Commit with `git commit -s`. The `dco` check requires a `Signed-off-by:`
  trailer matching each commit's author name and email.
- Pull request titles are Conventional Commits:
  `<type>(<scope>)!: <description>`, with type one of `feat`, `fix`, `docs`,
  `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore`, `revert`. The
  title becomes the squash commit on `main`.
- Fill in every section of the pull request template.
- Branch prefixes: `feature/`, `fix/`, `hotfix/`, `chore/`, `docs/`, `perf/`,
  `release/`, `model/`.

## Worktrees

One working tree and one step in flight is the default. A second tree is made
only with `git worktree add`, never a second clone, and only for a `hotfix/`
interrupting a step, steps a roadmap's Execution Order draws in parallel, or
worktree-isolated subagents inside a step (ROADMAP §5 "Worktree strategy").

- Location: the git-ignored `.worktrees/<branch-slug>/` inside the repository.
- Bootstrap before use: run `uv sync --locked` inside the new worktree. Never
  borrow the primary tree's environment.
- One conversation touches one worktree. Merge from the primary tree.
- Remove the worktree (`git worktree remove`, then `git worktree prune`)
  before deleting its branch.

Phases 6 and 7 run in parallel from the same `main` (ROADMAP §5 "Sequencing &
dependencies"; each phase roadmap's "Parallel-phase rule"):

- Each phase's steps run in their own worktrees and conversations. While a
  step of the other phase is in flight, a step runs in its own worktree.
- Files both phases change are rebased, never merged from `main`, keeping both
  sides: `pyproject.toml` and the files that move with its version;
  `CHANGELOG.md`'s `[Unreleased]` section; `docs/public-api.md` and its
  fingerprint (recomputed after the rebase); `AGENTS.md` and its topic
  files (each phase adds its own rule sections); `docs/roadmap/ROADMAP.md` (each phase marks only its own
  section); `.github/workflows/phase-verify.yml` (each appends its own matrix
  entry) and `main`'s required checks; the OpenAPI, MCP and schema snapshots
  (regenerated with `--snapshot-update` and reviewed after the rebase);
  `docs/mcp-evaluations.md`; and the visual baselines (redrawn only by CI).
- The web suites bind fixed loopback ports: `wrangler dev` on 8788, the local
  app's API on 8798 and the e2e API on 8799 (or `E2E_API_PORT`). Check they are
  free before starting them, stop what you started, and never run them from
  two sessions at once.
- Every release tags `main`'s head with the next minor version no release has
  used (`1.Y.0`), whichever phase releases first, so every step leaves `main`
  releasable: its changelog entry under `[Unreleased]`, `docs/public-api.md`
  and its fingerprint current, nothing half-wired.

## Windows notes

- Use Git Bash for POSIX shell commands. Set `MSYS_NO_PATHCONV=1` before a
  command with a `rev:path` argument (such as `git show origin/main:file`), or
  Git Bash rewrites it into a Windows path.
- Text is LF everywhere (`.gitattributes`, `.editorconfig`). Python's
  `write_text` writes CRLF on Windows; write bytes, or let an editor tool make
  the change.
- Windows has no executable bit. Mark a script executable in the index with
  `git update-index --chmod=+x <path>`.
- Start `web/`'s Vitest from a directory whose drive letter is upper case: in
  Git Bash, `cd /e/.../web` in the same command. A shell an editor starts in
  `e:\...` hands Node that spelling, Vite then loads Vitest's runner under both
  spellings, and every file fails at its first `describe` with "Cannot read
  properties of undefined (reading 'config')" and "no tests" (seen 2026-12-22:
  the same build passed from `E:\...`). It is the shell, not the site.
