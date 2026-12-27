# AGENTS.md

The rules every coding-agent session in this repository follows: Claude Code,
Codex, Cursor, Antigravity or any other. `CLAUDE.md` imports this file. Humans
follow the same rules through [CONTRIBUTING.md](CONTRIBUTING.md).

The project roadmap is [docs/roadmap/ROADMAP.md](docs/roadmap/ROADMAP.md); each
phase has its own roadmap beside it (`docs/roadmap/phaseNN-roadmap.md`). When a
rule here and the roadmap disagree, the roadmap wins; fix this file in the same
pull request.

## Never print secrets

- Never print, echo, log or paste environment variables, tokens, API keys or
  passwords in a session: no `env`, `printenv`, `set`, `Get-ChildItem Env:`,
  `echo $SOME_TOKEN`, `gh auth token` or `cat .env`. Check that a variable
  exists by name only (for example `test -n "${VAR+x}"`), never by value.
- Never write a real credential into a file, test, fixture, commit message,
  issue or pull request. The gate blocks even fake credentials in docs; refer
  to a test key by its location instead.
- Session transcripts can leak. Treat everything you print as public.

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
                   (decision 12), Phase 7 adds the rest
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

From Phase 2, which builds the registry (ROADMAP §3; ADR-0001):

- A model is a pure function with typed inputs and outputs plus metadata. It
  never does I/O: no data fetching, printing, plotting, file access or LLM
  calls. Live data reaches it through a declared binding the data layer
  resolves.
- One registry feeds every surface. Never hand-write a CLI command, endpoint,
  MCP tool or page for a model; generate it from the registry.
- A model meets the definition of done in ROADMAP §5 "Model quality &
  governance" (CONTRIBUTING lists it): a model card, citations, at least three
  cited golden cases, property tests, units and bounds.
- Model ids are permanent (ADR-0003). Never copy CFA Program curriculum text,
  questions or worked examples.
- A model says what its formulas' symbols stand for (issue #343):
  `symbols=(Symbol(r"D_{\mathrm{Mac}}", "Macaulay duration, in years",
  "macaulay_duration"), ...)` on `@model`, each symbol written as a formula
  writes it, its meaning a phrase with no full stop, and its field named when
  it stands for one. `registry.validate()` reports a symbol no formula holds,
  one defined twice or a field the model lacks under `symbols`. The card lists
  them under its formulas as `- $<LaTeX>$: <meaning> (`<field>`)`, a line the
  web app reads back (`web/src/lib/models.ts symbolsOf`), so its shape changes
  only with `tests/registry/test_formula_symbols.py` and the web's tests. The
  description (`registry.describe`, the registry export, the REST and MCP
  schemas) has no key for them: the card carries them.
- A formula sets a word upright and fits a phone (issue #350). A subscript or
  superscript that is a word or an abbreviation is `\mathrm{...}`
  (`D_{\mathrm{Mac}}`, `R^{\mathrm{T93}}`); a variable or an index stays italic
  (`t_j`, `\sigma_{ij}`). `tests/registry/test_formula_typography.py` fails on
  a bare run of letters in a script unless its `PRODUCTS` lists the run as a
  product of variables or a pair of indices. A display formula is no wider than
  the plate a phone gives it (324 pixels at 390 wide): write a chain of
  definitions as separate formulas, and a long equation over two lines in
  `\begin{aligned}`, broken before an operator.
  `web/tests/e2e/pages.spec.ts` opens every model's page at that width and fails
  on a wider one; keep a formula a dozen pixels inside, because the runner's
  Chromium measures a few pixels wider than Windows'. A symbol must still appear
  in a formula exactly as written, so an alignment `&` goes after it, never
  inside it. A formula over two lines is a table, and Chromium's MathML has no
  `columnalign`: `web/src/styles/global.css` aligns the cells of `aligned`
  (`right left`), and the same test measures every row, so another environment
  (`cases`, an `array` with its own columns) needs its rule there first.
- A model's first example is the one its calculator opens on (issue #351): make
  it a case a reader recognises, round numbers on a regular schedule, with a
  note that gives the answer, and hold the note's numbers to the model in a
  test (`tests/models/fixed_income/test_bond_first_examples.py`). Say in a
  field's description what a number is per (a price per 100 of face value). An
  example is part of the input schema, so adding one to a headline model
  changes its MCP tool: rerun the agent evaluation (MCP rules).
- Declare a model with `@model` from `pyeconomics.core`, list the `Model` object
  in its module's `__all__`, and name the module in
  `[project.entry-points."pyeconomics.models"]`. `registry.validate()` must pass
  (`uv run python -c "from pyeconomics import registry; registry.validate()"`);
  it reports every problem as `<model>: [<rule>] <detail>`.
- Bound every array field's length on the field, with `Field(max_length=...)`.
  Its elements come from the `RateArray` family or `ARRAY_INPUT`; stacked
  constraints on one type do not narrow, so those aliases fix no length.
- Under `src/pyeconomics/models/`, imports are held to an allowlist
  (`tests/registry/test_model_imports.py`) and the `model-purity` semgrep rule
  bans I/O, the clock, the environment, the network and global randomness.
  Import an extra's library only inside `compute`.
- A model that wraps a library (statsmodels, arch) reports the library's
  warnings with `core.library_warnings`, because those libraries reset their
  own warning filters, and reads the library's lazily computed statistics
  (standard errors, covariances) inside that block.
- An extra may gate a library with an environment marker only under the Wheel
  rule (no wheel for a CI cell yet, the maintainer's approval, a tracking
  issue). The registry then lists it in `Provider.excluded`; the model raises
  `MissingOptionalDependencyError(..., note=...)` naming the gap; and its tests
  assert that gap on those cells, never a skip (`tests/extra_gaps.py` does it
  for the golden harness and the contract suite; a model's own tests wrap each
  test that needs the package, as `needs_arch` did for arch on CPython 3.15
  until #154 closed). No extra has such a gap now.
- `pyeconomics.core` exports the decorator as `model`, which hides the module
  of that name. Import by path (`from pyeconomics.core.model import Model`);
  `import pyeconomics.core.model as m` binds the decorator. Likewise
  `pyeconomics.core.provenance` is `core.random`'s function: import the data
  provenance record by path (`from pyeconomics.core.provenance import
  DataSource`) or from `pyeconomics.core`.

## Catalog rules

From Phase 7 Step 4, which decides how the catalog is completed (ADR-0016;
decision numbers are its own). Every batch step (20 to 26, 28 to 34 and 36 to 44)
follows them, and each names the check that holds it. A check marked with a step
does not exist until that step adds it. The rules for data concepts are under Data
catalog rules.

What a batch builds:

- **Plan (1, 4, 15).** `syllabi/plan.toml` lists every entry, and
  `scripts/web/syllabi.py` is its one loader. A batch builds exactly the entries
  the plan assigns to it, at most twenty, in the plan's order. In the same pull
  request it moves each finished entry from `planned` to `implemented`, and an
  entry it cannot finish to a later batch, with the reason. It adds no entry of its
  own. The plan and the registry agree (the agreement test, Step 6).
- **Ids and packages (3).** An entry is a family of related formulas, built as one
  model with calculations. Its id has exactly two parts, whatever package holds the
  module (`plan.schema.json`, Step 6). A subpackage is only a place for files, for
  three or more related modules, listed in the domain's own `__all__`. A released
  model's module never moves. `micro` and `alternatives` turn live with their first
  model: an entry point, `planned: null` in `paths.ts` and a gallery script. A new
  domain needs an amendment to ADR-0016.
- **Definition of done.** Every model meets the Registry rules and ROADMAP §5
  "Model quality & governance" in full before it merges: `registry.validate()`, the
  golden, property, contract and parity suites, a first example a reader
  recognises, an evidence status, a cost class, and `worked=` (below). A model
  that misses one does not merge; the rest of its batch can.
- **Verified (2).** An entry is `verified` when each of its golden cases is covered
  by a recorded check: an oracle (a library that did not compute the model's own
  answer agrees within the case's tolerance, in a test marked `oracle`), or an
  evaluator (a subagent on another model than yours, given the inputs, the citation
  and the card's formulas, never the implementation or the expected value). The
  plan records the kind, the library's version or the evaluator's model, the date,
  the model's version and the cases. The loader refuses `verified` when a case has
  no check or the model's version has moved (Step 6). Never record a check that
  did not run. A batch also completes the checks of its domain's older models.
- **Sources (7, 14).** A golden case cites a source a reader can obtain, checked
  against the publisher or Crossref, never memory. No card, example, golden case or
  worked example derives from any program's curriculum, questions or examples
  (`tests/golden/_citations.py`; the audit before each wave's release).

What a model declares:

- **Worked example (8).** `worked=Worked(...)` on `@model`: the question, the
  answer sentence, one input to vary with three to five values, and the steps, each
  a value `compute` hands to `note(name, value)`. `compute` notes values it already
  has and computes nothing for it; a loop notes its array once, at the end. No
  result, hash, description or schema changes (`registry.validate()`'s `worked`
  rule and the byte-identity test, Step 10). `pyeconomics.learn.FORBIDDEN` holds
  the phrases no generated text may contain.
- **Heavy models (11).** A model whose work grows with an input declares
  `hosted_limits=(HostedLimit("paths", 100_000),)`. Hosted mode refuses more before
  `compute`, with the problem `hosted-limit`; the package and the local app do not.
  A test runs it with every limit reached at once, within its hosted budget, and one
  step past each refused (Step 19). Never lower a field's own bound for the hosted
  site's sake.
- **Personal circumstances (12).** A model that takes a person's taxes, goals,
  income, insurance needs or lifespan declares the tag `personal circumstances`,
  which puts the disclaimer on its card and page. Every rate, horizon and goal is an input,
  and no jurisdiction's law or recommendation is in the model. Hosted mode refuses
  it (`model-not-hosted`) until `surfaces/hosted.py` lists it with the date of an
  AI legal review recorded in `docs/operations/counsel-review.md` (a test holds the
  two equal, Step 19). Never call that review counsel's.
- **Adapters and estimators (9, 10).** An adapter is a model like any other, whose
  oracle is not the library it wraps. QuantLib, vollib and scikit-learn stay in the
  `test` group. Portfolio optimisation is native on SciPy, and a solver that does
  not converge raises. An estimator lives in `pyeconomics.estimators`, runs the
  registered model and keeps its canonical bytes. One of a design matrix passes
  `check_estimator`. One of a single series passes our own check, because
  scikit-learn's skips it silently; never write that it passed theirs (Step 19). A
  new library passes `scripts/checks/licences.py` and pip-audit on its whole
  closure and has a wheel on every CI cell. Read the licence files inside its
  wheel: the check reads metadata only.

How a program is named (7):

- **Cleared, under conditions:** the CFA® Program, the CIPM® designation, the CMT®
  Program and the CQF®. **Not cleared:** GARP's and the CAIA Association's. An
  uncleared program appears on no page of the site or the documentation, in no
  card, tag, tool description, release note or changelog entry, and has no file in
  `syllabi/`: the plan counts its families under a neutral target id. An issuer's
  answer is recorded in `docs/operations/permissions.md`, and clearing a program is
  a change to the loader's list of cleared files (Step 6), never to a page alone.
- The conditions: the name as an adjective, its symbol at the first and most
  prominent use on each page, the issuer named, one plain text link, the notice
  `NOTICES` holds, no logo, and no mark in an id, a path, a query or a file name. A
  page says that a model relates to a topic area, never that it covers a program.
  A model's own text names no program.
- **No agent opens garp.org, cfainstitute.org or cmtassociation.org,** by any tool,
  a mirror or a search limited to them included: those sites refuse AI tools. A
  person reads the topic names and types or confirms them. A mapping changes only
  with the maintainer's review, recorded in the pull request.

How it ships:

- **Surfaces (13).** A batch writes no surface code. It regenerates the OpenAPI, MCP
  and registry snapshots with `--snapshot-update` and reviews them. The MCP tool
  list stays the headline and discovery tools; a batch model runs through
  `run_model` and adds nothing to the list but its domain's name (the list's size
  test, Step 8).
- **CI (4).** A full run at the plan's size stays within 30 minutes along its
  longest chain of jobs, and no job over 20 once Step 8 has split `web`. A batch
  adds its measured cost to `docs/operations/ci.md` (Step 8) and restructures the
  jobs first if it would break either.
- **Releases (5).** Batches merge on their own and ship in three waves (Steps 27, 35
  and 45), after the redesign has shipped. Each leaves `main` releasable, because a
  Phase 6 release may tag it first. Batches of one domain run one after another.

## Data layer rules

From Phase 3, which builds the data layer (ADR-0011):

- No module under `src/pyeconomics/core/` imports `pyeconomics.data`, and no
  model does; the vocabulary they need (`DataSource`, `RealtimePeriod`,
  `LicenceClass`, `LlmUse`, later `Binding` and `Bound`) lives in core
  (`tests/data/test_layering.py`).
- Only the data layer's transport, cache, configuration and credential
  modules touch the network, files, the environment or the clock. A new pure
  module joins `PURE_MODULES` in `tests/data/test_layering.py`.
- A frame indexes a period by its last day, marks a missing value `None`
  (never NaN) and holds rates as decimals, converted only in a provider's
  transform step with `percent_to_decimal`.
- A source whose terms forbid storage, FRED and ALFRED among them, is never
  written to disk: no cache path, no opt-in.
- No value type has a field for a URL, host, path or credential; the one URL
  is a source's terms page (`tests/data/test_value_security.py`).
- A key is read only through `pyeconomics.data.credentials` (`resolve_key`)
  and held as a `Secret`. Only `data/credentials/` and `data/transport/` call
  `.reveal()` (the `secret-reveal` semgrep rule). A failure that may hold a
  key or a URL is re-raised with `redaction.call_scrubbed`, never with
  `raise ... from`.
- Every test runs with its own configuration and cache directories, no
  `*_API_KEY` or `PYECONOMICS_*` variable and an in-memory keyring (the
  `isolated` fixture, `tests/config_isolation.py`). Plant keys with
  `tests/data/leakcheck.py`'s `canary()`, never a literal, and check sinks
  with `LeakCheck`: never assert on a key's value in a way pytest could print.
- A source is a `DataProvider` subclass with a `ProviderInfo`, named in the
  `pyeconomics.providers` entry-point group and found through
  `pyeconomics.data.registry` (imported by that path, so it never shadows
  `pyeconomics.registry`). Override only the `build_*` and `parse_*` hooks of
  the declared capabilities; the public `fetch`, `search`, `describe` and
  `vintages` are final (they hold the hosted-mode, platform and status checks).
  A source's explicit opt-in belongs in `check_configuration`, which runs
  before a cache read as well as before any request; a cache hit must never
  bypass disabled-source or missing-extra checks.
  `uv run python -c "from pyeconomics.data import registry; registry.validate()"`
  must pass; it reports `<id>: [<rule>] <detail>`. "Writing a provider"
  (`docs/data/writing-a-provider.md`) is the contract.
- Only `data/transport/` opens a socket, builds a request URL or reveals a key
  (`tests/data/test_layering.py`). A provider builds `Request` values from its
  declared hosts with `request_path`; a `Request` refuses a credential
  parameter, body field or header, because the transport attaches the key from
  the provider's `Authentication`. Parse bodies with `Response.json()`; never
  pickle, `eval` or `yaml.load` a response, and parse XML only with defusedxml.
- Every `Request` a provider builds names the kind of body it expects
  (`expects=`, one of `transport.base.BODY_KINDS`), on every request a case
  sends (`check_body_kinds` in the contract suite). The base class checks a
  successful answer's first bytes before any `parse_*` hook
  (`unexpected_body`: a maintenance page, a file of another type, a gzip stream
  looked inside) and raises `TransportError`; nothing quotes the body. A source
  that sends a special page at HTTP 200 (Google Drive's quota page, the World
  Bank's "No Results") maps it in `classify_error`, which sees such an answer
  first. Before a provider's first live use, record its cases live: a cassette
  is trimmed, so only the source's real body shows what it sends (Eurostat's
  structures are gzip with no header, 2026-12-02).
- A window before or after a series' observations is an empty frame, from every
  provider: the base class keeps only the window's rows (`within`), and
  `SeriesNotFoundError` means the source has no such series. A provider whose
  source answers an empty window as it answers a missing series returns, from
  `probe_window`, the request for the series' latest observation (SDMX, Census,
  BEA, yfinance); a recording trim keeps a row outside an empty window
  (`recording._or_last`). Every fetching provider declares an `empty_window`
  case and an `error_not_found` case for an id it lacks; one it refuses before
  asking records a cassette with no request.
- Storage follows the terms (`pyeconomics.data.cache`). `cache.policy.may_store`
  is the one gate: a provider's or a series' terms with `CachePolicy.FORBIDDEN`,
  and `user-supplied` data, reach no store code at all (no read, no write, no
  file, no opt-in); `cache.memo()` is the only in-process reuse for them. The
  cache is one SQLite file created on the first write, owner-only, never at
  import or inside the repository; payloads are canonical JSON validated back
  into frames (never a pickle); every SQL statement is parameterized; a bad
  entry is deleted and reported, a newer schema left untouched. An entry records
  the pyeconomics version that wrote it (schema 2) and is served only to that
  version: any other deletes and reports it (issue #136), so a parser fix needs
  no cache code. Test a version change with `cache.override(package_version=)`.
  A new
  data-layer module that reads the clock or files joins `IO_MODULES`, a pure one
  `PURE_MODULES` (`tests/data/test_layering.py`). A provider writes no cache
  code: it declares `ProviderInfo.ttl_seconds` and a series' own terms.
  Offline mode (`configure(offline=True)`) serves the cache only; a recorder
  of cassettes runs inside `cache.bypass()`.
- Hosted mode (`PYECONOMICS_MODE=hosted`) refuses a source not classed
  `hosted-safe` or `user-supplied` before any request. A provider declares the
  source's published rate limits; the transport holds it to them.
- Offline tests replay cassettes under `tests/providers/cassettes/<provider>/`,
  recorded only by `uv run --no-config python scripts/record_cassettes.py`,
  never inside a test. A source that is not hosted-safe, or forbids storage,
  records synthetic values through its `synthesize()` hook, and its cassette
  says `"synthetic": true`. Each provider adds its row to
  `tests/providers/test_notices.py` and its cases to `DataProvider.cases`.
  Never provoke a rate limit or an outage to record one: a 429 or 5xx case is
  `Case(simulate=429)`, and a contact source's 403 is `Case(simulate=403)`. A provider module's `__all__` lists its provider
  classes only (the registry refuses anything else), and it joins
  `PURE_MODULES`.
- `providers-live.yml`'s report job runs on a failed or a timed-out job (a
  timeout ends `cancelled`, which `failure()` misses). The failed tests run once
  more after a ten-minute pause (`--last-failed`, pytest's cache under
  `$RUNNER_TEMP`), the run fails only on a second failure, and the report names
  both attempts (`tests/providers/test_live_workflows.py`). The live tests pass
  no transport, so each provider sends through its own (yfinance's session). A
  daily US equity file is a `daily` frame held to `_finance.sessions`
  (Saturdays before 1952-06-01). A live check skips on a
  `RateLimitError` only for a source in `SHARED_QUOTA`
  (`tests/providers/test_provider_contract.py`), whose quota everyone fetching
  the file shares; a source joins it only with that evidence, because every
  other rate limit is an alarm.
- The `disabled_providers` setting (issue #162; `PYECONOMICS_DISABLED_PROVIDERS`)
  is enforced by `DataProvider._gate`, first, before `check_configuration` and
  any cache read, so no provider can override it; the resolver skips a
  disabled candidate as `disabled` before any request, and every candidate
  disabled is `SourceDisabledError` (503). Never re-implement it in a provider.
- `PYECONOMICS_EDGE_CREDENTIAL`, `PYECONOMICS_SNAPSHOT_HEARTBEAT`,
  `PYECONOMICS_SENTRY_DSN` and `PYECONOMICS_OTLP_HEADERS` are the
  `PYECONOMICS_*` secrets the settings skip, because they are the hosted
  service's own (`config._SERVER_SECRETS`); provider keys never take the prefix.

## Proxy and browser rules

From Phase 6 Step 6, which adds proxies and the Pyodide boundary (issues #113,
#114 and #116; `docs/data/networks.md`):

- `data/transport/proxy.py` is the one reader of `HTTPS_PROXY`, `ALL_PROXY`,
  `HTTP_PROXY` and `NO_PROXY` (`PROXY_VARIABLES`), through the standard
  library's `getproxies_environment` and `proxy_bypass_environment`, and of the
  `proxy` setting, used only where no variable names a proxy. The transport reads
  them at each request and parses again only when a salted hash of them changes:
  never keep their raw values.
- A proxy's user information is a credential: read only from a variable, held as
  a `Secret("proxy", <Basic token>)` at once, its password registered with
  redaction as written and decoded, and refused under 8 characters. Only
  `ProxyRoute.headers()`, in `data/transport/`, reveals it, and only on the
  `CONNECT` request (urllib3's `proxy_headers`). The `proxy` setting refuses user
  information, and no message about a proxy quotes any part of its URL.
- HTTPS goes through a proxy only by `CONNECT` (`ProxyManager`,
  `use_forwarding_for_https=False`); `check_host` runs on the target before the
  tunnel, every redirect hop chooses its proxy afresh, and no proxy host joins an
  allowlist. A 407 is `CredentialError` (`credential-unavailable`) naming the
  variable. The image and the deploys set no proxy variable
  (`tests/server/test_container.py`).
- Proxy tests run on loopback (`LOOPBACK_ONLY`) with `tests/providers/
  proxy_support.py`: a per-test certificate authority, a TLS source and a
  `CONNECT` proxy that records request lines only. Start each in a `with` block,
  so its threads are joined. `test_provider_proxy.py` puts every HTTPS provider's
  first success case through it; a new provider passes there or says why not.
  Plant a proxy password with `secrets`, never a literal, and write a URL with
  user information in a document only with placeholders in angle brackets: the
  gate's `credential-url` rule refuses any other.
- In a browser (`sys.platform == "emscripten"`, read once into `_BROWSER` in
  `transport/http.py` and `cache/store.py`), `HttpTransport.send` raises
  `BrowserFetchError` (`browser-cannot-fetch`, 501, exit 7) before anything else,
  and the store raises `BrowserStoreError` before `sqlite3` is imported or a file
  is made, which the cache turns off quietly. `Platform` and `ProviderInfo` keep
  their shapes. ci.yml's `pyodide` job proves both with
  `scripts/browser_boundary.py`, which exits 2 off Emscripten;
  `tests/data/test_browser_boundary.py` runs its checks on CPython with both
  constants patched. `errors.LOCAL_APP` is the command the site's `LOCAL_APP`
  gives (`tests/web/test_explorer_constants.py`).

## Premium data rules

From Phase 6 Step 8, which builds the bring-your-own-key framework (ADR-0014
decisions 3 to 9; `docs/data/keys.md`, and "A paid provider" in
`docs/data/writing-a-provider.md`):

- A credential in parts is `Authentication.in_parts(KeyPart(...), ...)`: each
  part is read as `<PROVIDER>_<PART>`, from the `.env` file and from the keyring
  (user `<provider>:<part>`), and the transport puts each in its own slot. A
  vendor's own variable names are `aliases`, taken only from its documentation
  or SDK. The chain, per part: the argument, `session_key` (process memory
  only, the current context), `<PROVIDER>_...`, the aliases, `.env`, the
  keyring. A key is never a setting: `[keys]` in a settings file is
  `ConfigError`. `keys set` prompts for each part (or reads one per line with
  `--stdin`), `keys list` has a row per part and `keys delete` removes every
  part.
- A `byok` or `premium-local` provider declares `plans` (`Plan`: limits per
  minute, hour, day and month, a monthly symbol limit, and `storage`,
  `processing` and `models`), the most restrictive first, which holds a user
  who names none; no other class may (`registry.validate()`'s `plans` rule).
  The user names a plan in `[plans]` or `PYECONOMICS_PLAN_<PROVIDER>`; an
  unknown provider or plan is `ConfigError`. In `DataProvider._gate`,
  `quota.check_use` refuses what the plan forbids before any request
  (`licence-refused`, naming the plan; a model's binding runs inside
  `quota.for_model()`), and `quota.reserve` counts each call in the usage
  ledger before it is sent: warning `quota_near` at 80% and `quota_exceeded`
  past a limit, and for `premium-local` raising `QuotaExceededError`
  (`quota-exceeded`, 429, exit 7) unless inside `quota.override()`. The
  limiter adds the plan's per-minute and per-hour limits.
- The ledger (`data/usage/ledger.py`) is one owner-only SQLite file beside the
  cache, made on the first count: provider ids, plan names, UTC periods,
  counts and salted digests of symbols, never a symbol, a series or a key. It
  fails open with one `usage_ledger_unavailable` warning, and keeps nothing in
  a browser. A vendor whose terms forbid tracking usage without consent sets
  `usage_opt_in` and is counted only under `track_usage`. `pyeconomics data
  usage` prints it.
- The first fetch under a terms date that passes its checks warns
  `terms_notice` once, recorded in the owner-only `notices.json` beside the
  cache (`data/usage/notices.py`); a new `Terms.checked` shows it again.
- A paid source's data is cached only with `cache_licensed`
  (`PYECONOMICS_CACHE_LICENSED`) on and a plan whose `storage` allows it
  (`cache._licensed`, through `may_store(terms, licensed=...)`). A plan that
  forbids storage deletes the source's entries at its first lookup in a
  process (`licensed_cache_purged`), the first stored frame warns
  `licence_notice` once per process, and `CachePolicy.FORBIDDEN` terms win over
  both.
- A vendor reached through its own client, not HTTPS (a terminal's desktop
  API), declares `access=Access.SESSION` and no hosts, overrides `exchange`,
  and keeps the client in `data/transport/<vendor>.py`, imported lazily; its
  extra stays out of `[all]`.
- No licensed value reaches an agent session, the repository or the hosted
  service. An agent never reads what a paid source sent live. The owner tools
  print and keep none: `scripts/byok_smoke.py` prints counts, column names,
  value kinds, warning codes and problem slugs; the recorder refuses a paid
  cassette whose `synthesize()` left an observed number or free text
  (`leftovers` names the path, never the value) and names a paid source's
  failure by its class only. A paid source's live checks run on the
  maintainer's machine only: `providers-live.yml` skips both classes
  (`test_provider_contract.py live_providers`), and `test_live_workflows.py`
  fails if its environment names a key that is not a free source's.
- The container's banned list is derived (`scripts/checks/hosted_banned.py`):
  the requirements of every extra that only providers which are not
  hosted-safe declare, less what anything else needs, plus `keyring` and
  `blpapi`. ci.yml's `container` job runs it inside the image and
  `tests/server/test_container.py` holds the Dockerfile to it, so a new
  vendor's client is banned by declaring its extra.
- Hosted mode refuses a paid source before any request: at the provider gate,
  in the resolver and in the snapshot set. `tests/providers/test_paid_boundary.py`
  proves it, and runs every registered paid provider over a fake pool with a
  socket guard and `LeakCheck`: its own hosts only, never a pyeconomics host.
  Test with the toys in `tests/providers/paid_toys.py`; a test that is not
  about the notice filters `terms_notice`.

From Phase 6 Step 11, which adds the fundamentals and dataset vendors (EODHD
and Nasdaq Data Link):

- A vendor that takes its key only in the query string (EODHD's `api_token`)
  has the parameter's name in `redaction.CREDENTIAL_PARAMETERS` and in both of
  the cassette scan's patterns (`credential-assignment` and
  `credential-parameter` in `transport/cassette.py`) before its provider is
  written: `registry.validate()` refuses a slot the redaction layer does not
  know, and `tests/providers/test_cassette.py` holds the scan to the name.
- The surfaces hand a provider a series id and a window, nothing else, so what
  chooses a paid series travels in its id: a statement's period
  (`income_statement:AAPL.US:quarterly`), a table's filters
  (`SHARADAR/SF1:ticker=AAPL:dimension=MRY`). A `Query` subclass may take the
  same choice as a field, for Python callers.
- A statement is a `Table` by fiscal period end, `IRREGULAR`, under the
  vendor's own line-item names, with `period:`, `basis:` and
  `reporting_currency:` notes and the currency as each money column's unit.
  Where the vendor does not say whether its figures are as reported or
  restated, the basis note says so, never a guess.
- A dataset vendor's table (Nasdaq Data Link) is read one request at a time,
  with no cursor paging: an answer with more rows than a request reads, or two
  rows for one date, is a `DataError` that says what to narrow. Its terms keep
  the data on the subscriber's machine, so its cache policy is `FORBIDDEN`, no
  plan allows storage, and its notice and the keys guide say so.
- An error is classed by what the source answers, asked with a made-up key
  before the provider's cases are fixed: Nasdaq Data Link answers a key it does
  not recognise HTTP 429 `QELx06` ("your account has temporarily been
  disabled"), which the provider reads as `CredentialError`, never as a limit
  to wait out. A vendor's published error table is a guide, not the record.
- A paid table's synthetic answer keeps a date, a boolean, a null and a text
  the request itself named (a filter's value); every other number and text is
  replaced, and a column keeps its name and type only.
- Every registered paid provider has its own check in `deploy-staging.yml` (a
  series of its own answers 403 `licence-refused` with its terms page);
  `tests/server/test_server_hosted.py` fails on one that has none, and asks
  each through the REST route in hosted mode.
- A paid cassette keeps no `ETag`: it is a fingerprint of the answer the source
  sent, never of the made-up body. The recorder drops it
  (`FINGERPRINT_HEADERS`), and `tests/providers/test_record_paid.py` fails on a
  committed paid cassette that holds one. Read a new vendor's first recordings
  for what its headers carry, not only its bodies.
- The first-use notice (`data/usage/notices.py`) says what a source's cache
  policy means: one whose terms forbid storage is never kept, whatever
  `cache_licensed` says, and the notice must not offer the setting.
- A case that reads the maintainer's own account is chosen from what that
  account answers: a filter the key holds no rows for records an empty table,
  which proves nothing. Count the rows of a first recording before fixing a
  case.

From Phase 6 Step 14, which adds Databento, the one batch-2 vendor admitted:

- A vendor that takes its key as HTTP Basic credentials declares
  `Authentication.key("Authorization", KeyPlacement.HEADER, scheme="Basic")`.
  The transport sends the key as the user name with no password, encodes the
  pair and registers the encoded token with redaction; a key that holds `:` is
  `CredentialError`. A provider never builds the header. A canary's needles
  (`tests/data/leakcheck.py`) hold the token's forms too, so `LeakCheck` finds
  the key in a sink as written or as encoded.
- A source that reads an HTML form gets `Request(form=True)`: a `POST` whose
  body is a flat mapping of plain names to text, sent as
  `application/x-www-form-urlencoded`. The recorder counts a form's values as
  what the request named (`_asked`), so a synthetic answer may keep a symbol
  the request itself sent.
- A vendor that bills for what a request sends is asked as little as the
  answer needs (`databento.exchange`): the dataset's range under the key
  first, the window kept inside it, and no time-series request at all for a
  window outside it. Its bars answer an unknown symbol and a window with no
  trade alike (HTTP 206 with the header row and nothing under it, as recorded
  on 2026-12-23, where its error table says 404), so the vendor's symbology
  decides: only a symbol it does not map is `SeriesNotFoundError`, and an
  `exchange` that asked symbology in the bars' place returns that answer in
  the bars' slot.
- What a vendor answers "given the user's entitlements" is the account's, a
  date included. Databento's dataset range ends at the instant the key could
  read up to when it asked, so `synthesize()` keeps each end's day and no time
  of day, which is all the provider reads. Read a first recording for what
  only that account could have answered, not only for numbers and free text,
  then record again: the recorder's leftover check passes a date.
- A test harness that rebuilds a request off the wire reads a form as well as
  JSON (`test_provider_proxy.py Replaying.request`): the first form-encoded
  provider stopped its source thread there, which showed as a read timeout.
- A daily bar built from one dataset's trades over a UTC day is not an
  exchange's session bar and holds no official close or settlement price: the
  frame says so in its notes (`bar_basis`, `price_basis`), and it is no exact
  candidate for a concept that means an exchange's close.
- A vendor's licence and pins move between a roadmap and its step: re-read
  each client on PyPI at kickoff (`ib_async` went from "Other/Proprietary" with
  a `tzdata` pin to `BSD-2-Clause` without one in three weeks), and record
  what a page said only with the date it was read. A deferred vendor's issue
  says which facts were re-read and which are an earlier reading.

From Phase 6 Step 15, which builds the fallback policy (ROADMAP §4 6.5;
ADR-0014 decision 16; `docs/data/fallback.md`):

- A concept's candidates run in four tiers (`catalog.definitions.Tier`):
  `originator`, `aggregator`, `vendor` (a `byok` provider) and `premium` (a
  `premium-local` provider). `registry.validate()` holds the catalog to them
  (`catalog/checks.py`): `tier-order` refuses candidates that go back a tier,
  and `tier-class` a candidate whose tier and provider's class disagree. A
  `Concept` no longer checks the order when it is built, so a test of a
  backwards concept asks `checks.problems(registry, concepts=...)`. No
  `premium` candidate exists while Bloomberg is deferred (#444).
- Hosted mode refuses a paid tier (`Tier.paid`) by the tier itself, before any
  request: in `resolver._refusal` and `_try_derived`, whatever class the
  provider declares, and `CandidateInfo.hosted_allowed` says so. The snapshot
  set takes originators only; a new concept leaves its pinned size alone unless
  it adds a hosted-safe originator.
- A vendor's series joins a concept only where its definition is identical on
  five points: measure, unit, frequency, seasonal adjustment and timing. Check
  each against the vendor's own documentation, and record the page and the day
  it was read in the candidate's `note` and in the checklist of
  `docs/data/fallback.md`, row by row of ROADMAP §4 6.5. A series that differs
  is a vendor-only concept of its own, with a permanent id and notes that say
  so, or stays a provider series with the reason in the checklist. Two
  vendors' adjusted closes are two series, never candidates of one concept.
- A new vendor candidate is read once through its concept by the owner smoke,
  on the maintainer's machine: `uv run --no-config python scripts/byok_smoke.py
  <provider> --concept <id> [--param name=value]`. Record pass or fail and the
  date in the fallback page's table, and nothing the source sent.
- `strict` is a flag among the series options (`surfaces/series.py
  FLAG_OPTIONS`): its text is exactly `true` or `false` (`flag_text`), MCP's
  `get_series` takes a JSON boolean only, and the command line's `--strict`
  has no negative form. It keeps the first candidate after `provider=` has
  narrowed them. `bind` and `bind_model` pass it to every field, and a strict
  bind as of a past date judges vintages by each field's first candidate alone
  (`_serves_vintages(strict=)`). A model's run takes no `strict` on any
  surface: only the series routes and Python's `bind` do.
- A source record's chain (`fallback_chain` and the `skipped_<provider>_<reason>`
  codes) holds provider ids and reasons only.
  `tests/data/catalog/test_fallback_tiers.py` runs every registered paid
  provider through a four-tier chain under `LeakCheck`, so a new paid provider
  is covered by being registered.
- A concept added after a release joins `data/_released.py` with the release
  that first ships it, not in its step: `UNRELEASED` in
  `tests/data/catalog/test_catalog_contents.py` lists such ids until then. A
  test that resolves a concept with a paid candidate filters `terms_notice`,
  and the stand-in world's `KEYED` (`test_world_resolution.py`) names the
  provider.
- `deploy-staging.yml`'s check 12 asks the deployed service for a strict
  concept and for `strict` in `get_series`' schema; `test_server_hosted.py`
  holds the workflow to it, and `test_server_snapshots.py` and
  `test_mcp_transports.py` send the same two requests locally.
- The agent evaluation keeps what Claude Code says each request cost
  (`total_cost_usd`, the request without the server included): it prints the
  total, and the page's `Cost` line gives it, so a rerun's cost goes in its
  pull request from the run itself. A run in which any request reported none
  gives no total (`tests/mcp/test_mcp_agent_eval.py`).

From Phase 6 Step 16, which builds the OpenBB bridge (ADR-0014 decision 18;
`docs/data/openbb.md`):

- The `openbb` extra carries `openbb-core` alone and stays out of `[all]`.
  `tests/data/test_openbb_closure.py` walks its closure in `uv.lock` and fails on
  an AGPL or GPL package and on any other `openbb-*` package: OpenBB's source
  extensions are the user's own choice, and no page tells a user to install an
  AGPL one without saying so.
- The meta-provider is `data/providers/openbb.py` (pure) over
  `data/transport/openbb.py`, the only module that imports OpenBB, and only inside
  a function. An id is `<openbb provider>:<command>` and then
  `:<name>=<value>` clauses; the window never travels in the id, and a parameter
  is never a credential. An example names a command plain `openbb` lists, under
  the source's own name (`federal_reserve.ny.sofr`): with `openbb[routers]` some
  commands move to a topic router (`fixedincome.rate.sofr`) and leave the first
  place. The scripted OpenBB cannot show that; the `openbb-bridge` job's first
  run did (2026-12-25).
- A series' class, `llm_use`, attribution and notice come from `SOURCES`. An
  OpenBB provider joins it only when the terms of one pyeconomics provider cover
  every dated table it serves (ours, read from its `ProviderInfo`, never copied);
  a source that marks some series as restricted is held to the marked class
  (`_marked`), because OpenBB drops the mark. Any other is `byok` and `unclear`.
  A row moves with the tables of `docs/data/openbb.md`, which
  `tests/providers/test_provider_openbb.py` holds equal.
- Nothing read through the bridge is stored, joins a concept, feeds a binding or
  runs in hosted mode, whatever its class: the provider's own terms are `byok`
  with storage forbidden, and its one plan allows no model.
- OpenBB's words never pass on. The transport reads an error by its type and
  answers a code and plain names; `_run` records OpenBB's warnings and passes on
  their count. OpenBB copies its dotenv file into the environment when it is
  imported, so the transport takes the added names out again.
- `integrations/openbb/router.py` is what the `openbb_core_extension` entry point
  names. OpenBB loads it with no guard, so it never raises: another major version
  of `openbb-core` gets an empty router and one warning. It has no postponed
  annotations, because OpenBB reads each command's real ones. What a command
  answers is `commands.py`, which imports nothing of OpenBB and runs a model only
  through `surfaces.invoke`; nothing in pyeconomics imports either
  (`tests/surfaces/test_surface_layering.py`).
- OpenBB is loaded once in a process and fixes its home directory then, so every
  test that needs it takes the session-wide `openbb` fixture (`tests/conftest.py`,
  `tests/integrations/openbb_support.py`): the real core, a home of its own,
  scripted extensions and two canaries. A module that imports OpenBB at its top is
  in a `collect_ignore`, because doctest collection would import it first. Its
  cassettes are written from that fixture by
  `tests/integrations/build_openbb_cassettes.py`, never from a live source.
- ci.yml's `openbb-bridge` job calls `openbb-bridge.yml` (OpenBB's own package at
  its newest 5.x, Python 3.12 to 3.14) and is no part of `test`: OpenBB's release
  must not stop a pull request. `openbb-weekly.yml` calls the same file on a
  schedule and opens an issue on a failure or a timeout. They are two files
  because a called workflow's job may ask for no permission its caller lacks.

From Phase 6 Step 17, which writes the premium guides (ADR-0014 decision 19;
`docs/data/premium/`):

- Every paid provider has a guide, `docs/data/premium/<provider>.md`, in one
  shape (`SECTIONS` in `tests/docs/test_premium_guides.py`), listed in that
  directory's index and in `docs/conftest.py`. The test holds its facts table,
  plans, quoted notice and hosts to the provider's metadata, so a terms date, a
  plan or a notice moves in the guide with the provider. OpenBB's is
  `docs/data/openbb.md`. Never write that a guide's reader may do something the
  terms do not say.
- The capability matrix is `provider_pages.matrix`, written at each build to the
  git-ignored `docs/data/premium/_matrix.md`, which the index includes. Never
  write a row by hand; a new field of `ProviderInfo` a user would compare gets
  its column there and its check in the test.
- A referral link is declared in `docs/data/referrals.toml` and nowhere else.
  `docs/_ext/referrals.py` refuses a broker-dealer, an investment adviser or an
  issuer of securities (`INELIGIBLE`: add a vendor that is one with its provider),
  any category but `data` or `software`, and, with links on, a `url` that is
  still the programme's page. It reads every HTML build back and fails on a
  declared link that is unlabelled, outside its guide or shown while `enabled` is
  false. Turning it on is the maintainer's, in a pull request of their own.
  ci.yml's docs job runs `tests/docs/test_referrals.py`, because its small builds
  need Sphinx, which the test cells lack.
- An example in a guide reads a key from a prompt into a `Secret` and shows no
  answer; it is a `pycon` block, which does not run.

## Snapshot rules

From Phase 5 Step 8, which builds the hosted data plane (ADR-0013 decision 6):

- Hosted mode with `PYECONOMICS_SNAPSHOT_DIR` reads every series from the
  snapshot (`data/snapshots/reader.py`), answered in
  `DataProvider.fetch_with_origin` after the licence gate and before the cache
  or any transport; the other operations are refused there, and the service
  never falls back to a live fetch. Without the directory, or inside
  `cache.bypass()`, hosted mode fetches per request as in Phase 4. The resolver
  does not skip a keyed candidate for a missing key while the snapshot answers.
- The set (`data/snapshots/set.py`, pure) is computed: every hosted-safe
  originator candidate of every catalog concept and bound-model profile whose
  terms allow storage. Never edit it by hand: change the catalog, or the
  declared `SEP_MEETINGS` and `HISTORY_STARTS` (a source that serves a series
  only by window). `tests/data/snapshots/test_snapshot_set.py` pins its size.
- A source that answers a read without dates with less than its history is
  read by window too: BLS answers its latest three years, so `bls` names the
  years of every request, from the series' first year in `bls.FIRST_YEARS`
  (checked against the source; `HISTORY_STARTS` reads the same table), and
  `HISTORY_SPANS` says how far one run reaches where one request serves more
  than the writer's year. A hosted-safe source joins the snapshot only after
  its whole-history read has been compared with the history its own site shows.
- The parts of a history read apart are joined by what their numbers are
  (`data/history.py`: `shape`, `alike`, `splice`, which the writer and `bls`'s
  windows share), never by their terms: a notice may carry the day of the read
  (BLS's does), and a history that restarts keeps only its last 45 days. A table
  part whose columns are some of the newest part's joins it with `None` where a
  column did not yet exist (a Treasury tenor before its first day, issue #447);
  one with a column the newest lacks is another shape. Before
  a source is first read by window, rehearse the writer against the source
  itself into a temporary directory: a run as the series is held now, then two
  by window, with the observation counts in the pull request. Unit tests with
  scripted providers did not show what the first staging run did.
- The writer (`python -m pyeconomics.data.snapshots write`) runs only in hosted
  mode, inside `cache.bypass()`, checks the provider's and each series' own
  terms before it keeps anything, never overwrites an object, and writes
  `current.json` last. A failure keeps the last good data, marked with the
  failure's problem slug (`writer.FAILURE_SLUGS`, held equal to the error
  table, since `data/` imports no surface).
- Objects are gzip canonical JSON of the cache's frame codec, read back through
  `snapshots.codec` only: a size and an expansion cap, the SHA-256 in
  `current.json`, and names only of the form `<run-id>/<provider>.json.gz`.
- The heartbeat URL is a secret: read only by `config.snapshot_heartbeat()`,
  registered with redaction, sent through the transport to `writer.HEARTBEAT`'s
  one host. A series outside the snapshot is `SnapshotMissingError`
  (`not-in-snapshot`, 404, exit 7) with `errors.local_data_command`, the same
  text as `budgets.local_data_command`.
- Test with `tests/data/snapshots/snapshot_support.py` (scripted providers, a
  fixed clock, `reader.override`); `isolated_configuration` resets the reader.

## Data catalog rules

From Phase 3 Step 11, which builds the semantic catalog and resolver (ADR-0011
decision 15):

- A concept is one `Concept` in a topic module under `src/pyeconomics/data/
  catalog/` (its shapes are in `definitions.py`). Its id is dotted snake_case
  of three or four parts and is permanent once released: the `released-concept`
  rule of `registry.validate()` fails on a released id the catalog lacks.
- A concept is exact. Every candidate must deliver the concept's unit kind,
  frequency and seasonal adjustment (with the declared transforms), and the
  resolver fails over only between candidates that do. List the originator
  first, then a library-only aggregator, then a vendor, then a premium source
  (the four tiers; "The fallback policy" under Premium data rules). A
  hosted-mode request resolves an originator or refuses with a `LicenceError`; it
  never falls back to an aggregator.
- Verify a new concept three ways: `uv run python -c "from pyeconomics.data
  import registry; registry.validate()"`, the offline suites under
  `tests/data/catalog/`, and its live resolution (`uv run pytest -m live
  --force-enable-socket tests/data/catalog/test_live_concepts.py`).
- A transform has its name and schema in `core/transforms.py` and its
  implementation in `data/catalog/transforms.py`; a test holds the two equal.
  A transform never fills a gap, invents a date or carries a value forward.
- A caller's transform (`data.get(..., transform=)`, Phase 5 Step 9) is one of
  `core.transforms.SERIES_TRANSFORMS`, read by `parse_series_transform`: the
  fetch starts at `resolver.widened_start`, the result is cut to the window and
  every source record lists the canonical text last. A table, or a transform
  that combines series or picks a binding's date, is `InputError`.
- A candidate a vintage-keeping provider serves without that series' vintages
  (FRED's daily rates, which ALFRED does not hold) is `vintages=False`: a
  vintage request skips it and a binding reads it as revised data. Probe a new
  FRED candidate as of a past date before you add it. A provider whose archive
  begins on a date declares it, `ProviderInfo.vintages_from` (CBO's first
  report, 2024-02-07; issue #195): a vintage before it is skipped as
  `vintage_unsupported` and a bind as of an earlier date reads revised data,
  labelled, through the same path, so a vintage never archived is never asked
  for and revised data is never passed off as real-time. The stand-in world
  (`catalog_world.py`) honours the declaration. A candidate's `column`
  takes `{parameter}` placeholders as its series key does.
- The resolver reads no clock and does no I/O; providers fetch. Concept pages
  and the sources summary are generated from metadata at documentation build
  time, offline, and read no key.

## Bindings rules

From Phase 3 Step 12, which binds models to data (ADR-0011 decision 16):

- A model reads data only through `bindings=(Binding(field, concept, ...),)` on
  `@model`: plain data from `pyeconomics.core`, never a fetch in `compute`. A
  model with bindings declares a `default` profile, binds a numeric field once
  per profile, gives an array field `AsOf.WINDOW` with a `window` within its
  `max_length` (or, for a curve's row of tenors, `tenors=` naming the array of
  years that pairs with it; a matrix field, a tuple of rows, reads a table
  concept's window of rows, with `columns=` to keep some columns in order), and
  names a catalog concept (permanent ids, decision 15).
  `registry.validate()` reports the structural problems under the `bindings`
  rule; `uv run python -c "from pyeconomics import data;
  data.validate_bindings()"` checks the concepts against the catalog.
- Resolution lives in `pyeconomics.data.bindings` (a pure module on
  `PURE_MODULES`); `pyeconomics.core.binding` imports nothing from the data
  layer. `pyeconomics.bind` is exported lazily, so `import pyeconomics` still
  loads no data module: keep any new package-root function that needs the data
  layer behind the same lazy import (`tests/data/test_layering.py`).
- Real time is the default. A bind with an `as_of` date reads the vintage
  published by then; where no source usable in the mode keeps vintages, or the
  policy is `LATEST`, it reads the latest data and records `revised_data` in the
  field's `DataSource` and in the result's warnings. Never pass revised data off
  as real-time, and never turn a missing key or an empty offline cache into
  revised data: those raise. A frame note that describes the whole series becomes
  a record's warning code only if `cache.policy.NOTE_WARNINGS` lists it.
- Manifest schema 2: `data_sources` holds one record per bound field, sorted by
  field. A record holds no URL but the terms page, no host, path or key, and a
  retrieval time that is a fact about the data; the manifest holds no clock of the
  run. `result_sha256` and `inputs_sha256` never cover the manifest. An override is
  recorded as user-supplied by field, never by value.
- Test a bind with `bind_model(model, registry=..., transport=...)` over scripted
  providers (`tests/data/bindings/bound_support.py`), offline, and prove a key
  reaches no sink with `LeakCheck.bound` and `LeakCheck.result`.
- A model with several calculations is bound with `calculation=...` and reads
  only that calculation's fields, so one profile serves the family. A value from
  periods back is bound with the `lag(periods=n)` transform; an `AsOf.PERIOD`
  binding reads up to the end of the period containing the date, no further.
- Window bindings of one frequency end on one date (the earliest last
  observation), so a model may pair array fields by position; a window read
  through `convert` is sized in the target frequency. A growth rate bound with
  `pct_change` is a `Return`; shared least squares is `core.least_squares`.

## Surface rules

From Phase 4 Step 2, which builds the surface core (ADR-0012):

- A surface (the CLI, the REST API, the MCP server, the exports) runs a model
  only through `pyeconomics.surfaces.invoke`, never `core.runner`,
  `pyeconomics.run` or `pyeconomics.bind`, and returns
  `envelope.canonical_bytes(result)` unchanged; a table or a summary goes beside
  those bytes, never in their place.
- No module under `core/` or `data/` imports a surface package, `surfaces/`
  imports no framework, and `import pyeconomics.surfaces` loads no data module
  (`tests/surfaces/test_surface_layering.py`).
- An error reaches a user only as `problems.problem_for(error)`, or through
  `problems.report`, which also logs one scrubbed record: the exit code, the
  HTTP status and the detail come from the table, never a raw message or a
  traceback. A new `PyeconomicsError` subclass in core, the data layer or the
  surfaces gets its own row in `problems.ROWS`, or the walking test fails; a new
  sink joins `tests/surfaces/test_problem_canary.py`.
- Decode a caller's inputs with `surfaces.codec`; hosted mode passes
  `budgets.HOSTED_BODY_LIMIT`. Validation stays the model's own.
- `pyeconomics.surfaces` exports the function `invoke`, which hides the module
  of that name: `import pyeconomics.surfaces.invoke as m` binds the function, so
  import from the module with `from pyeconomics.surfaces.invoke import ...`.
- The command line (`pyeconomics.cli`, Phase 4 Step 4) loads Cyclopts and rich
  only when it is built, and `--version` and `--help` discover no model
  (`tests/surfaces/test_surface_layering.py`). A command takes `context:
  ContextParameter`, writes UTF-8 bytes through `cli.output.Streams` (never
  `print`), imports the data layer inside its body, and raises: the exit code
  comes from the error table, and `cli.context.UsageError` (exit 2) is only for
  a command line written wrongly. A generated command sets both its
  `__signature__` and its `__annotations__`, because Cyclopts reads the latter.
- A key reaches the command line only in `keys set`, from a hidden prompt or
  `--stdin`, wrapped in a `Secret` at once and stored with
  `data.credentials.store_key`; never as an argument or an option.
- The exports (`pyeconomics.exports`, Phase 4 Step 5) read every value through
  `exports.layout.subject`, so each format carries the data's attributions,
  notices and manifest; a new format or exportable type adds its case there and
  to `tests/providers/test_export_notices.py`. A CSV or XLSX text cell goes
  through `escape_text`; a number never does. XLSX numbers are written as their
  shortest round-trip text (openpyxl's own `%.16g` drops a bit), and an XLSX
  file records the second it was written, so a test compares two by their
  sheets' values (`export_support.xlsx_sheet`), never their bytes. `check_bundle`
  reads the JSON members only and executes nothing; `reproduce.py`'s text is
  the `exports.reproduction.REPRODUCE_SCRIPT` constant (the wheel admits only
  `.py` files), standard library until it imports pyeconomics.
  `docs/cli.md`'s `console` examples run in the tests and exit 0, its `shell`
  examples read live data and must exit 7 offline, and `text` examples do not
  run (`tests/cli/test_cli_docs.py`).
- The REST API (`pyeconomics.server`, Phase 4 Step 6) builds every route from
  the registry in `create_app`. A run reads the raw body (or decodes
  `?inputs=`), runs `invoke` through the worker pool (`server.pool`) and answers
  its bytes unchanged; every error reaches the caller through the exception
  handlers or the guard middleware as `problem_response(problem)`. A serving
  error (a route, a method, a host, a full queue) is a class in
  `surfaces/service.py` with its own row. Messages to a worker are canonical
  JSON headers and raw bytes (`server.work`), never a pickle, and the modules a
  worker loads (`pool`, `work`, `formats`, `settings`, `logs`) import no web
  framework (`tests/server/test_server_layering.py`). The server logs route
  templates and problem records only (`server.logs`), never a path or a query.
- A server test uses `server_support.client()` (an inline pool, addressed to
  127.0.0.1, which a local server requires) and carries `pytestmark =
  LOOPBACK_ONLY`: asyncio's event loop needs a socket pair, which
  `--disable-socket` refuses, so loopback hosts are allowed and every other
  connection is still refused; a doctest cannot carry the mark, so no doctest
  starts an event loop. A toy a spawned worker runs lives in `server_support.py`
  (importable by name) and is installed through `ServerSettings.worker_setup`.
  The OpenAPI snapshot records each model's own schemas by digest; after an
  intended change, `uv run pytest tests/server --snapshot-update` and review.
- Hosted mode (Phase 4 Step 7): `_Guard` runs the edge check
  (`server.edge`) and the rate limits (`server.limits`) before any route.
  The edge credential and the Redis URL come only from the environment, are
  registered with redaction and never logged; the credential is held as its
  digest and compared in constant time, and only a matched request's
  `CF-Connecting-IP` is read (local mode never reads the credential). Limits
  key by `edge.client_key`, keep counts in Redis only from
  `PYECONOMICS_RATELIMIT_URL` (`rediss://` for a remote host), and fail closed
  for runs and series. A hosted-mode test that is not about limits passes
  `rate_limits=RateLimits.off()`, or the default limits answer its loop 429.
- A GET run answers through `server.run_cache` (`ETag: W/"<result_sha256>"`,
  `Cache-Control` from the worker's data records: a bound run is cacheable only
  when every record is hosted-safe under terms that allow storage); a POST run
  and every problem are `no-store` and never cached. A problem's text that
  points to local mode gives the command (`budgets.local_command`).
- The API fuzz (`tests/server/test_api_fuzz.py`, marker `fuzz`, the `fuzz`
  group) runs only in ci.yml's `api-fuzz` job, with keys present and every data
  request answered 404 by `server_support.install_fuzz_world`, so any 5xx it
  finds is a bug. The generated clients run only in the `clients` job; Node
  tooling lives in `tools/node` (`npm ci --ignore-scripts`, lockfile committed,
  `npm audit --audit-level=high` in the gate, a patched transitive version
  pinned through `overrides`).

## MCP rules

From Phase 4 Step 8, which builds the MCP server (ADR-0012 decisions 13 and 14):

- `pyeconomics.mcp` is built on the SDK's low-level `Server`, because every
  schema is generated (MCPServer derives schemas from Python signatures). Tools
  come from `mcp.tools.build_tools`, sorted by name; a model's own tool is named
  from its id (`^[a-z0-9_]{1,64}$`) and only `mcp/headline.py` names a model id
  (`tests/mcp/test_mcp_layering.py`). A tool's input schema is its model's own;
  every output schema is a self-contained 2020-12 document with an object root.
- A run answers `Result.to_json()` as text, its parsed object as structured
  content and `envelope.summary_of` as a second block; a failure answers its
  problem's JSON (`problems.report`); an unknown tool is a protocol error. No
  title, description or template addresses the assistant
  (`test_no_description_or_title_addresses_the_assistant` scans them).
- The `llm_use` gate: a tool that reads data passes the server's
  `LlmUsePolicy` (`llm_use=` on `invoke`, `bind`, `data.get`, `resolve`) and its
  answer goes through `surfaces.gate.check_document` before it is sent. The
  opt-in to unclear data is the `allow_unclear_llm_use` setting only, read when
  the server is built: never a tool argument, never `configure()`. Without a
  policy the data layer never reads `llm_use`, and `Skip.to_dict` keeps a skip's
  JSON as it was.
- `/mcp` in the REST server runs every run and series through
  `service.outcome(Task(..., llm_use=...))` (the pool and its budgets), never
  through the GET run cache; `route_kind` trusts `Mcp-Method` and `Mcp-Name`
  only on a 2026-07-28 request (the SDK checks them against the body there) and
  counts any other MCP request as a run. The endpoint takes POST only: a GET
  would hold an SSE stream open.
- Test through the SDK's `Client` in memory (`tests/mcp/mcp_support.py`, with
  `LOOPBACK_ONLY`); a protocol error needs `raise_exceptions=False` and a
  `try` inside the client's own work, or the task group wraps it. `stub_world`
  gives every real provider's metadata over canned frames from 2018. After an
  intended tool change, `uv run pytest tests/mcp --snapshot-update` and review.
  The Inspector checks run only in ci.yml's `mcp-inspector` job
  (`scripts/mcp/inspector_checks.py`).
- MCP Apps (Phase 4 Step 9, ADR-0012 decision 15): `mcp/apps.py` holds the
  chart page `ui://pyeconomics/chart` as a string constant. It loads one script,
  Plotly.js pinned by version and Subresource Integrity from the one origin its
  CSP metadata names, with no inline handler, no evaluation and no connection
  (`tests/mcp/test_mcp_apps.py`). `PLOTLY_JS_VERSION` and `PLOTLY_JS_INTEGRITY`
  follow the Plotly.js the `plot` extra's Plotly bundles: when a Plotly bump
  fails that test, check the CDN file is byte for byte the bundled one and move
  both. Every run tool carries `_meta.ui.resourceUri`; a run's figure travels
  only in the result's `_meta` (`pyeconomics/figure`), never in its structured
  content or text.
- The MCP Registry entry is `server.json` (Step 9, decision 16): its versions and
  its `--from "pyeconomics[mcp]==<version>"` follow pyproject.toml's version
  (`tests/mcp/test_mcp_registry_entry.py`), so a version bump edits it too.
  `.github/workflows/mcp-registry.yml` publishes it, through OIDC from the
  protected `mcp-registry` environment, on a published release or a dispatch on
  the release's tag; `mcp-publisher` moves only by version and SHA-256 together.
- The agent tasks are `scripts/mcp/agent_tasks.py`, one table for CI (their
  scripted calls, `tests/mcp/test_mcp_agent_tasks.py`) and the live evaluation
  (`scripts/mcp_agent_eval.py`, the maintainer's machine only), which writes
  `docs/mcp-evaluations.md`. After changing a tool's name, description or schema,
  rerun the evaluation and commit its page.
  Where the agent's requests pass a de-identifying gateway on loopback, a long
  number in a tool's answer reaches the agent as a placeholder, which it takes
  for missing data; the script then tells it `GATEWAY_NOTE`, one sentence that
  names no tool, and the page says so (`tests/mcp/test_mcp_agent_eval.py`).
- The stand-in world (`tests/data/catalog/catalog_world.py`) answers synthetic
  data and refuses to unless `PYECONOMICS_CACHE_DIR` is set: never run it outside
  pytest, where its answers would land in the user's cache and be served later
  as live data.

## Parity rules

From Phase 4 Step 10, which proves the surfaces generated (ADR-0012 decisions 2
and 3):

- `tests/parity/` asks every golden case of every model, and every bound
  model's default profile, of the Python API, the CLI (`--format json`, one
  newline removed), the REST API and MCP `run_model` (its text and the canonical
  JSON of its structured content), and requires the same bytes, or the same
  problem slug, status, exit code and detail. A parity failure is a bug in the
  surface that changed the bytes: fix the surface, never loosen a comparison.
- The harness (`tests/parity/parity_support.py`) keeps one CLI application
  (`cli.app.run_line` with a prebuilt app), one REST app and one MCP client per
  module; a new parity module reuses them rather than starting a surface per
  case.
- Bound runs use `parity_world.py`'s stand-ins at `AS_OF`, with canary keys and
  `LeakCheck`, and empty the cache before each surface (a cached series would
  record `cache_hit`). MCP binds under its `llm_use` policy, so its answers are
  compared with the Python API's under the same policy. A new bound model whose
  default profile needs inputs that are not data adds them to
  `parity_world.GIVEN`; one the stand-ins cannot serve gets a frame there.
- `test_generator_guard.py` fails on a string literal (docstrings aside) in
  `cli/`, `server/` or `mcp/` that names a model id; `mcp/headline.py` is the
  one declared list.
- ci.yml's `parity` job repeats the comparison out of process on the built
  wheel (`scripts/parity/check_installed.py`), for one golden case per domain.

## AI narrative rules

From Phase 4 Step 11, which builds the optional AI narrative (ADR-0012
decision 17):

- `pyeconomics.ai` imports the standard library and pyeconomics only: an AI
  provider is an `AiProvider` with a `ProviderInfo` (one host, a header key
  slot, library-only terms with storage forbidden) whose request goes through
  the data layer's transport, never a client library; the `ai` extra stays
  empty and nothing in `ai/` calls `.reveal()` (`tests/ai/test_ai_layering.py`).
- `narrate` refuses hosted mode, the default `ai_enabled = false`, offline
  mode, records `surfaces.gate.check_records` refuses, and a missing key, in
  that order and before any request. No MCP tool and no REST route imports
  `pyeconomics.ai`; the command line's `--narrate` binds under the user's
  `llm_use` policy and keeps standard output the canonical bytes.
- The prompt holds the result's own facts only (`ai/prompt.py`), never the
  manifest; every string goes through `scrub_text` and `problems.scrub`. A
  narrative is never written into a result, an export, a bundle or the cache.
- The default provider and model live in `ai/defaults.py` with the selector run
  that chose them; a new default is a new selector run, recorded there and in
  the pull request. The price table (`ai/prices.py`) is read again within 180
  days (`test_the_price_table_is_no_more_than_180_days_old`): reread every page
  in `SOURCES`, move the dates, and add a dated row for a scheduled change.
- Offline tests replay `tests/ai/cassettes/<provider>/narrate.json`, synthetic
  answers in each API's shape, written by `tests/ai/build_ai_cassettes.py`;
  after changing the prompt, a request or the narrated card, rebuild them. The
  live run (`uv run pytest -m live --force-enable-socket tests/ai -s`) is the
  maintainer's, with their own keys, and its cost goes in the pull request.

## Web rules

From Phase 5 Step 3, which builds the site (ADR-0013). Each step that builds
a part of the site adds its rules here.

- No page is written by hand for one model. Every model page, calculator,
  problem page and source entry is generated from the site data that
  `scripts/web/export_site_data.py` exports from the registry and the
  catalog, so a new model or provider appears with no web code. A
  calculator renders the canonical bytes the API returns and downloads them
  unchanged; a table, chart or summary goes beside them, never in their
  place.
- One Content Security Policy for every page (decision 9), built from
  Astro's hashes and sent from `_headers` and by the local server. No page,
  island or vendor adds `'unsafe-inline'` or `'unsafe-eval'` or loosens it;
  `'wasm-unsafe-eval'` is the one exception, for search.
- No third-party script: the only script not built from `web/` is the
  analytics tracker decision 13 chose, served from our own origin at a
  pinned version, in production builds only. A page talks only to the
  origins decision 9 names.
- No key, token, secret, internal hostname or `*.run.app` origin reaches
  the bundle, a page or the generated client. The API is called on the
  same origin.
- A user's file is parsed in the browser (decision 11), and only the values
  a run needs travel, in the run's body. The site keeps no input in
  storage, the URL or analytics.

From Phase 5 Step 3, which builds the web foundation:

- Build the site with `npm ci && npm run data && npm run build` in `web/`
  (Node from `web/.nvmrc`). `npm run data` runs
  `scripts/web/export_site_data.py` through `uv run --locked --all-extras`
  and generates the TypeScript client; both outputs are git-ignored and the
  build refuses to start without them. Pages read the data only through
  `web/src/lib/site-data.ts` and the `models` content collection (Step 5).
  Install with `npm ci --ignore-scripts`.
- `web/csp.config.ts` is the one place a policy source is added, and only a
  source decision 9 allows (its `ALLOWED` table); Steps 14 and 15 add their
  origins there. `scripts/headers.ts` runs after every build, writes the
  union of every page's hashes into `dist/_headers` and fails on an unsafe
  source, an unhashed inline script or style, a `style` or `on*` attribute,
  a `javascript:` URL, another origin's script or stylesheet, a line over
  2,000 characters or a server route. Never put a `_headers` file in
  `web/public/`, and never loosen the policy for a page. Astro's policy does
  not run in `astro dev`: test it on a build.
- KaTeX renders MathML only, at build time, through `src/lib/math.ts`
  (`throwOnError`, strict, and every trusted command refused), so a formula
  ships no script or inline style. In an Astro attribute, write LaTeX as
  ``String.raw`...` ``: a quoted attribute reads `\f` as a form feed.
- `dependencies` in `web/package.json` are exactly what reaches browsers;
  build and test tools are `devDependencies`. `scripts/checks/web_licences.py`
  holds the production tree to MIT, BSD, Apache-2.0, ISC and 0BSD, and in
  the web job also fails on any package in the client bundle
  (`.astro/shipped-packages.json`) that is a development dependency.
- shadcn/ui components are copied into `src/components/ui/`
  (`components.json`, style `new-york`); a link styled as a button uses
  `buttonVariants()` on the `<a>`, because `asChild` does not cross from an
  Astro page into a React component. Fonts and colours follow the Design rules
  below.
- Playwright (axe at WCAG 2.2 AA in light and dark, and a listener that fails
  on any CSP violation or console error) and `scripts/lighthouse.ts`
  (Lighthouse 13 directly: `@lhci/cli` fails `npm audit`) run against
  `wrangler dev` on 127.0.0.1:8788, so `_headers` applies as on Cloudflare.
  Stop any other server on that port first. Lighthouse's CPU slowdown follows
  each run's benchmark index (`cpuSlowdown`), because it is relative to the host
  and a runner's speed swings threefold, and a run that measured nothing is
  repeated, never counted as 0.
- TypeScript stays on 6.0 in both Node projects while `astro check` refuses
  7 (Dependabot ignores its major). ESLint uses `eslint-plugin-jsx-a11y-x`,
  the fork `eslint-plugin-astro` supports on ESLint 10, with no warning
  allowed; a suppression carries its reason.

From Phase 5 Step 4, which puts the site on staging:

- One edge Worker module, `tools/node/edge/worker.mjs`, serves both
  `staging-api.pyeconomics.dev` and the site. In `web/wrangler.jsonc` it runs
  first only on its `API_PATHS` (`run_worker_first`; `worker.test.mjs` holds
  the two equal), and with an `ASSETS` binding it sends no other path to the
  origin. It strips every cookie and `cf-access-*` header, adds the edge
  credential from a Worker secret and `nosniff` to what it returns. After a
  change to it merges, redeploy the API-only Worker from `main` by hand
  (`docs/operations/staging.md`).
- The env-less `web/wrangler.jsonc` is what `wrangler dev` serves: no origin,
  no secret. Env `staging` deploys only from `deploy-staging.yml`'s `site`
  job, with `wrangler versions upload` and `versions deploy` under
  `CLOUDFLARE_API_TOKEN`, which holds the *Individual Workers* role *Editor* on
  `pyeconomics-web-staging` alone (production's, on `pyeconomics-web` alone) and
  no zone, DNS, route or Access permission (per-Worker roles work through the API
  since 2026-11-10: issue #231); `wrangler deploy` (which rewrites the
  custom domain) is the maintainer's. Only the steps that call Wrangler get the
  token.
- `SITE_FLAVOUR` names the deployment a build is for, read by
  `scripts/headers.ts`: unset is local (always indexable, for Lighthouse's
  SEO audit), `staging` is never indexed, `production` is indexed only when
  the site data's version is a final release (`indexable()`), and any other
  value fails the build. A build that must not be indexed sends
  `X-Robots-Tag: noindex` on every path and `scripts/indexing.ts` writes
  `Disallow: /` into `robots.txt`. A new flavour joins `FLAVOURS` and
  `indexable()` there with its tests.

From Phase 5 Step 5, which generates the model and problem pages:

- Model pages come from the `models` content collection
  (`src/content.config.ts`), each `registry.json` entry validated by
  `ModelSchema` (`src/lib/registry-schema.ts`, REGISTRY_SCHEMA's keys); a
  registry change the pages cannot render fails the build. A page's derived
  values (URLs, variables tables, bound data, evidence words) live in
  `src/lib/models.ts` and `src/lib/paths.ts`; `tests/unit/models.test.ts`
  holds every variables table equal to the model's card. A model's page is
  `ModelPage.astro`, the one place its sections are laid out; Step 6 adds the
  calculator island there.
- Card text reaches HTML only through Astro's escaping: never `set:html` a
  registry string. The two exceptions are a formula (`Math.astro`, KaTeX's
  MathML) and JSON-LD, written with `jsonLdText` so no text can close its
  `<script type="application/ld+json">`. `tests/unit/model-page.test.ts`
  renders a hostile toy card through Astro's container API and finds no
  element or handler from it.
- A problem page's text comes from `pyeconomics.surfaces.problem_guide`
  (`GUIDES`, one per row of `problems.ROWS`, held equal by a test), exported
  in `problems.json`; a new error-table row needs its guide.
- Every page, the 404 page aside, gets a canonical link, Open Graph and
  Twitter tags and a 1200x630 image drawn at build time
  (`src/pages/og/[...slug].ts`, astro-og-canvas, the Noto Sans files of
  `@fontsource/noto-sans` and the repository's mark: nothing is fetched); a
  generated page joins `sitePages()` in `src/lib/pages.ts`.
- `scripts/indexing.ts` runs after `headers.ts`: it writes `robots.txt` and
  `_redirects` (every model alias's page, 301 to its model's) and fails on a
  page the sitemap misses or a path in `web/released-pages.json` that neither
  builds nor redirects. A shipped page never disappears: retire one with a
  redirect, never by deleting it from the ledger. Never put `robots.txt` or
  `_redirects` in `web/public/`.
- `npm run test:dist` (Vitest, `tests/site/`) runs over the built `dist/`:
  page counts, sections, MathML, JSON-LD, social images, internal links and
  markup. A link to a page a later step builds goes in its `PLANNED` table
  with that step, which removes the row when the page exists. Playwright
  checks every page's headers and layout, and axe and the keyboard only on
  its `SAMPLE` (the calculator's states in `calculator.spec.ts`).
- Git Bash heredocs collapse `\\` and the editor tools may write ` ` as
  the character itself: check escapes in TypeScript written either way.

From Phase 5 Step 6, which builds the calculators:

- A model's calculator is one island, `src/components/calculator/
  Calculator.tsx`, `client:visible` in `ModelPage.astro`, with small props
  (`calculatorProps`). It loads its model's module from
  `src/data/generated/validators/` (`src/lib/validators.ts`): the validators
  `scripts/web/compile_validators.mjs` precompiled with RJSF's
  compileSchemaValidators on Ajv's 2020-12 class, the schema they were
  compiled from, a family's member schemas and the examples. Never compile a
  validator in the browser or import Ajv's compiler there; `require-data.ts`
  fails the build on a missing or stale validator. The compiled schema drops
  only `$schema` (RJSF rewrites a 2020-12 schema's $refs, which breaks the
  precompiled root check), each option RJSF validates while choosing a
  oneOf's or anyOf's option is compiled too, and a family's form validates
  against its calculation's member. `tests/unit/forms.test.tsx` renders every
  model's form with each example: a schema RJSF asks about without a
  compiled validator fails it.
- No page carries the form's code or styles before it renders: the island
  `Calculator.tsx` is a shell that imports `CalculatorForm.tsx` dynamically,
  and the form adopts `src/styles/calculator.css` (its and the theme's
  utilities only, imported `?inline`) as a constructed stylesheet, because
  Astro links a dynamic import's CSS in the page head. `global.css` leaves
  the calculator's sources out (`@source not`); never `@source` the theme
  there. `scripts/lighthouse.ts` gives each run a Chrome of its own: a
  shared Chrome reuses one renderer for the origin, and V8 walking its heap
  at each load showed in CI as a long unattributed task.
- A run goes through `src/lib/run-request.ts` (the generated client, POST, the
  inputs' JSON) and its bytes are kept as received; "copy JSON" and the JSON
  download hand them over, and every other download is the same POST with
  `?format=`. Server text reaches the page as React text only, and an
  `https://` terms page is the only link a result supplies.
- A run or a series read reaches the API only through `run-request.ts
  exchange`, which sends it with `redirect: "manual"`: no API route redirects,
  so a redirect is something in front of the site (Access's sign-in, on staging
  and on production before its cutover), and the page says so (`REDIRECTED`)
  instead of following it into `connect-src`'s refusal. A failure keeps the
  browser's reason (`unreached`); never replace either with a message of your
  own, as "the run was not sent" did (2026-11-23).
- Charts are `src/lib/figure.ts` (held equal to every `example_figure`) on
  Plotly.js's basic bundle, imported only when a chart renders, with
  `plotly.css` as a same-origin link and the no-inline-styles marker in the
  island. `plotly.js` is a devDependency listed in `web_licences.py`'s
  `BUILD_OUTPUT`: only its prebuilt `dist/` files ship, and its source tree
  holds licences the allowlist refuses. Its version follows
  `PLOTLY_JS_VERSION` (`tests/unit/figure.test.ts`).
- Live data posts `?profile=` (and `?as_of=`) without the fields the profile
  binds, only where `surfaces.json`'s profiles say hosted mode serves every
  bound field of the chosen calculation; elsewhere the page names the fields.
- `golden.json` (the export) holds every golden case's inputs and the Python
  API's bytes; `npm run test:parity` sends each through `runModel` to a local
  `pyeconomics serve` and runs every snippet kind for one model per domain. A
  difference is a bug in the side that changed the bytes.
- Playwright's calculator tests forward `/v1/` to `tests/web/e2e_api.py`
  (hosted mode over the catalog world, port 8799, or `E2E_API_PORT` on a
  machine where another program holds it); never point it at a real
  cache. `scripts/parity/check_deployed.py` checks a deployed API from the
  same commit's wheel with the container's extras (`deploy-staging.yml`):
  the same bytes, or the same JSON in which only numbers differ, within a
  relative 1e-9, with the result hash following them, because NumPy and
  OpenBLAS choose kernels by CPU. Everything else stays exact, and the web
  parity suite, on one machine, stays byte for byte.

From Phase 5 Step 7, which builds navigation, search and the syllabus seed:

- The fifteen domain sections are `DOMAINS` in `web/src/lib/paths.ts`, in
  ROADMAP §4 7.2's order; a registry domain it lacks fails the build, and a
  planned section (`planned: "Phase 7"`) gets an empty-state page. A new
  domain or a new generated page joins `DOMAINS` or `sitePages()` and the
  dist tests.
- `syllabi/` holds `schema.json` and one TOML file per syllabus version:
  factual topic names, levels, links to the issuing body and model ids only.
  `scripts/web/syllabi.py` is its one loader, for the site data export
  (`syllabi.json`) and `docs/_ext/model_pages.py`; it refuses an unknown or
  non-canonical model id, an unknown topic, a link off the issuer's `site`,
  any text over 40 characters and any id holding `cfa`. Never store a
  learning outcome, reading title or exam text, and change a mapping only
  with the maintainer's review, recorded in the pull request.
- No URL path or query value the site writes carries `cfa` (ROADMAP §5,
  until CFA Institute answers: Step 16); filter values are neutral slugs and
  `tests/site/` scans every page, the sitemap and `_redirects`. A page that
  names the Program writes "CFA® Program" on first use, as an adjective.
  The `/models/` filters read one syllabus; adding a second needs a syllabus
  filter first (`catalog.ts` refuses it).
- Filter state lives in the query string and is read only through
  `parseFilters` (`src/lib/filters.ts`), which keeps a value only when a
  facet offers it; the island renders it as React text. Facets, related
  models and the coverage matrix are computed at build time in
  `src/lib/catalog.ts`; `/coverage/` is never edited by hand.
- Search is Pagefind, run after the build by `scripts/search-index.ts`
  (which removes Pagefind's UI bundles and fails on a count mismatch). A page
  is searched only when `Base.astro` gets `searchable`, which marks its main
  landmark `data-pagefind-body`; give it `data-pagefind-meta="kind:..."`,
  and keep islands and other non-content `data-pagefind-ignore`. The islands
  load `/pagefind/pagefind.js` from the site's own origin through
  `src/lib/search.ts`, and an excerpt reaches the page only as text runs
  (`excerptParts`), never as HTML.
- The header's search box hydrates with `client:interaction`
  (`src/directives/interaction.ts`, registered in `astro.config.ts`), so no
  page loads a script until a visitor reaches for it. Every page therefore
  carries Astro's hashed island runtime. A container test that renders the
  layout passes the directive in a partial manifest (`model-page.test.ts`).

From Phase 5 Step 9, which builds the data explorer and user data:

- Every surface's series options live in `surfaces/series.py`
  (`SERIES_OPTIONS`, `series_arguments`), which the REST route, MCP's
  `get_series` and its executor share; a new option joins there, and
  `tests/surfaces/test_series_options.py` holds the OpenAPI parameters, the
  tool's input schema and the command's signature to it.
  `tests/parity/test_parity_series.py` holds one concept's bytes equal on the
  four surfaces, with and without each kind of transform.
- `/data/` and one page per concept (`conceptPath`: each id part a segment,
  `_` a hyphen) are generated from `concepts.json`. Its `snapshot` field comes
  from `snapshot_set()` (the export's `snapshot_concepts()`), never by hand.
  What a page offers of a concept is `availability.ts`'s answer (Website
  rules, Availability): the explorer island (`SeriesExplorer.tsx`) fetches one
  served `here`, gives `local_command` for a `local` one and the Python call for
  a `python` one, and asks the server's mode from `GET /version` before it sends
  anything (local mode, Step 10, serves every concept without parameters).
- A chart draws its attribution and as-of date on itself
  (`explorer.ts seriesFigure`, the text escaped for Plotly's pseudo-HTML) and
  repeats them beneath it; every download is the same GET with `?format=`.
  `SERIES_TRANSFORMS`, `SERIES_FORMATS` and `CONVERT_METHODS` in `explorer.ts`
  are held equal to Python's by `tests/web/test_explorer_constants.py`.
- A user's file is read only in `src/workers/parse-file.ts` (Papa Parse,
  read-excel-file's `web-worker` build, fflate's declared-size check), one
  worker per file, stopped after 30 s, at most 5 MB and the calculation's
  largest `maxItems` in rows, as values only: no formula is evaluated and no
  link followed. Only the values mapped into the form travel, in the run's
  body; the file, its name and its other columns never leave the page. Never
  add the npm `xlsx` package. The worker's packages reach
  `.astro/shipped-packages.json` through `vite.worker.plugins`.
- The privacy proof is two tests: `user-data.spec.ts` (Playwright's `network`
  fixture logs every request: none to another origin, one same-origin POST,
  nothing of the file in it) and `tests/server/test_server_user_data.py` (only
  the run route's `_body` reads a body, no log call is handed one, POST runs
  are `no-store`). The server logs a run's problem on a caller's values
  without its detail (`problems.record(detail=False)`), which can quote one.
- A model whose bound data the hosted site may not serve says which sources
  and gives `LOCAL_APP` beside its calculator (`data-library-only`;
  `models.ts unservedSources`). A Playwright test that relies on `/v1/` or
  `/version` reaching the test API must ask for the `api` fixture, and an
  island the test drives must be hydrated first (`data-hydrated`).

From Phase 5 Step 10, which builds the local app and the pyeconomics-app
wheel (decision 16):

- The repository is a uv workspace. `packages/pyeconomics-app` builds a pure
  wheel with no dependency: `pyeconomics_app/__init__.py` (`site_path()` and
  nothing else), `py.typed`, and `site/`, which `scripts/web/package_site.py`
  copies from `web/dist/` (git-ignored; it refuses a build whose
  `version.json` is another version). `uv build` at the root builds
  pyeconomics alone, checked by `dist_contents.py`; `uv build --package
  pyeconomics-app --wheel --out-dir dist-app` builds the app, checked by
  `scripts/checks/app_contents.py` (static site files only: a new kind of
  site file needs an edit there). The member ships LICENSE and NOTICE as
  byte copies of the root's.
- One version for both: a bump moves `pyproject.toml`, the member's
  `pyproject.toml`, `[app]`'s pin, `CITATION.cff`, `server.json` and
  `uv.lock` (`uv lock --no-config`) together
  (`tests/unit/test_app_version.py`). `[app]` carries the `server` extra's
  requirements, which `serve` needs, and stays out of `[all]`.
- `pyeconomics serve` mounts the installed site through `ServerSettings.site`
  (`server/site.py`) after every route: only a GET or HEAD of a path no API
  route and nothing under `/v1/` claims reaches it. Its responses carry the
  packaged `_headers`, parsed (never a second copy of the policy), and
  `X-Robots-Tag: noindex`; `_headers` and `_redirects` are never served, and
  StaticFiles follows no link out of the site. A site whose `_headers` gives
  `/` no Content-Security-Policy is refused, and so is a site in hosted mode.
- The islands read the server's mode from `GET /version` through
  `series-request.ts serverMode()`: `"hosted" | "local"`, held to
  `server/settings.py MODES` by `tests/web/test_explorer_constants.py`. A
  local-only offer shows only when the mode is `local`, so it never runs
  against the hosted API.
- `SITE_FLAVOUR=app` is the app wheel's build (release.yml and ci.yml's
  package and web jobs): never indexed and, like a local build, carrying no
  analytics and no error tracking, which Steps 14 and 15 add to production
  builds only, and the only build that carries `/settings/` (Phase 6 Step 9;
  ADR-0014 decision 17). `web/src/pages/settings/_index.astro` is registered by
  `astro.config.ts` (`injectRoute`) only when `SITE_FLAVOUR=app`; `scripts/
  indexing.ts` and `web/tests/site/site.test.ts` fail if `/settings/` appears
  in a local, staging or production build or disappears from an `app` build.
- Local-only key routes (`src/pyeconomics/server/local_keys.py`, imported only
  in local mode, refused by `ServerSettings(local_keys=True)` in hosted mode,
  outside `/v1/` and `openapi.json`, and outside `docs/public-api.md`'s
  stability promise): `GET /local/keys`, `PUT /local/keys/{provider}` and
  `DELETE /local/keys/{provider}` write and delete only OS keyring entries via
  `store_key`/`delete_key`, enforce loopback `Host` (even under
  `--allow-remote`), no query parameters, `Sec-Fetch-Site: same-origin`,
  matching `Origin` (required on `PUT`/`DELETE`; checked if present beside
  `Referer` on `GET`), `X-Pyeconomics-Local: 1`, `Content-Type: application/
  json` and a 4 KiB body cap before reading any body byte, answer `OPTIONS`
  with `405` and zero `Access-Control-*` headers, set `Cache-Control: no-store`,
  and never quote request values in any problem or log.
- The local Playwright run: `SITE_FLAVOUR=app npm run build` in `web/`, then
  `uv run --no-project python scripts/web/package_site.py`, then
  `npm run e2e:local` in `web/`. It drives `tests/local/` (including
  `key-settings.spec.ts`) against `tests/web/e2e_api.py --local` (port 8798,
  in-memory keyring, `--log-file` for server-log canary scans): the app `serve`
  builds, with the packaged site, over the catalog world's stand-ins.

From Phase 5 Step 13, which builds production (ADR-0013 decisions 3 to 7):

- `deploy-production.yml` runs on a `v*` tag that is not `.devN` and on a dispatch
  from `main`, and every job runs in the protected `production` environment, so a
  deploy asks the maintainer four times. It never builds the API: `data` copies the
  digest staging tagged with the commit (`docker buildx imagetools create
  --prefer-index=false`: without the flag it wraps a single manifest in a new list,
  with a new digest) and fails if the copy's differs. A setting of the service or
  the job is pinned in full in both deploy workflows, so change both.
- Production shares no secret with staging. Its names stay short of Google's limit
  of 30 characters for a service account (`pyeconomics-prod-snapshots`).
- The edge keeps only what `mayKeep` in `tools/node/edge/worker.mjs` admits, a `200`
  the origin calls public with a lifetime, on a `GET` of the run route. The key holds
  the deployed Worker's version (`CF_VERSION_METADATA`), because a result holds the
  package's version and its URL does not; each Wrangler env declares
  `version_metadata` itself, because none inherits it. A failure of the cache is
  only ever a miss, and no check fails on a miss: Cloudflare's documentation says
  the Cache API is unavailable behind Access, though production behind Access
  answered `cf-cache-status: HIT` on 2026-11-10.
- Until the cutover, the deploy checks that Access refuses a request without the
  token. The `production` environment's `PRODUCTION_PUBLIC` variable, set at the
  cutover, ends that check and no other.

## Observability rules

From Phase 5 Step 14, which makes production observable (ADR-0013 decision 15):

- Errors and telemetry live in `server/observability.py`, imported only when
  `settings.telemetry_wanted` says so: hosted mode with `PYECONOMICS_SENTRY_DSN` or
  `PYECONOMICS_OTLP_ENDPOINT` set. A local server and a worker process never import
  it (`tests/server/test_server_telemetry.py` proves it in a fresh interpreter), and
  its libraries come from the `hosted` dependency group, which the image installs
  and no extra carries; `scripts/checks/licences.py` holds that group to the runtime
  allowlist (`RUNTIME_GROUPS`).
- Sentry runs through a client of the module's own, never `sentry_sdk.init`, with no
  integration, no Sentry tracing and `NO_COLLECTION` as its `data_collection`: every
  category off by name, because SDK 3 collects each one it is not told about. Check-ins,
  logs and metrics never reach `before_send`, so each has a hook that drops it; a new
  kind of item the SDK can send gets one too. The SDK's helpers read the current
  client's options (`event_from_exception`), so call one inside `use_scope` on a scope
  that holds the module's client. Only `Telemetry`'s methods send. `clean_event` rebuilds every event from an allowlist:
  an exception's message is withheld (as a problem withholds an unexpected error's),
  strings pass through `problems.scrub`, and a tag survives only as a plain
  identifier or route template (`scrub` would turn a template into `<path>`). A new
  field an event needs joins that allowlist and the canary.
- OpenTelemetry uses providers of the module's own; never call
  `set_tracer_provider` or `set_meter_provider`. FastAPI, Starlette and the MCP SDK
  import OpenTelemetry's API and make spans through the global provider, which must
  stay a no-op. Attributes are route templates (a model's run routes as one in
  metrics), methods, status classes, route kinds, model ids, cost classes and
  problem slugs: never a path, a query, an input, an address or a key.
- Each exporter's host is declared: a DSN on `o<n>.ingest.us.sentry.io`, an endpoint
  on `otlp-gateway-<region>.grafana.net`. Telemetry never breaks a request: every
  method swallows its own failure, and `close` flushes within Cloud Run's ten
  seconds of `SIGTERM`, from the app's lifespan.
- The snapshot job runs `python -m pyeconomics.server.snapshot_job write`, which
  calls `data.snapshots.__main__.main` with an `observe` callback: the data layer
  imports no server module.
- The browser reports only from the calculator and explorer islands, through
  `web/src/lib/error-reporting.ts`, which loads `@sentry/browser` on the first
  report. Only a production build carries the DSN (`csp.config.ts sentryBuild`
  refuses one in any other flavour and adds its exact ingest origin to
  `connect-src`); the SDK starts with no default integration, every
  `dataCollection` category off, and `cleanEvent` withholding messages and
  stripping every URL's query. Report what an island did not expect (a load or
  render failure, a chart that cannot draw, an answer that will not parse), never a
  failed request, a problem or the parse worker's messages.
- `production-health.yml` runs in the `production-health` environment, because
  `production` asks the maintainer to approve every job. Each alarm has its row and
  proof in `docs/operations/production.md` section 11 and names its runbook there.

## Growth signal rules

From Phase 5 Step 15, which instruments Gate G2 (ADR-0013 decisions 13, 14 and 19):

- `web/src/lib/events.ts` is the analytics allowlist and the only code that hands
  an event to the tracker: six events, whose properties are a model id, a download
  format, a Pro tier or a sign-up list, each from a closed set or a pattern. An
  island calls `track()`; a static element records a click through
  `eventAttributes()`, which throws at build time on anything the allowlist
  refuses. Never send a search query, an input, a value, a result or an address,
  and never add an event or property without its tests (`tests/unit/events.test.ts`,
  the dist test that checks every `data-umami-event`, and the analytics test in
  `tests/e2e/growth.spec.ts`), and `scripts/growth_metrics.py`'s `EVENTS`.
- The tracker is `web/vendor/umami/script.js`, Umami's file byte for byte, pinned by
  `TRACKER_SHA256` in `src/lib/analytics.ts` and copied into a production build
  only (`csp.config.ts analyticsBuild`, which refuses a website id in any other
  flavour). Its tag excludes the query and fragment and honours Do Not Track. Never
  edit the file; a new copy moves the hash and `vendor/umami/README.md` together.
- The sign-up forms (`src/components/SignupForm.astro`) are plain HTML forms that
  post by navigation to the email processor's endpoint (`src/lib/signup.ts`); no
  script reads or sends an address, and every form says what is collected, that
  confirmation is by email and links the privacy policy. The app wheel's build
  carries no form (`signupForms`) and links to the public site instead.
- `/pro/` sells nothing: it leads with `PRO_DISCLOSURE` (`src/lib/pro.ts`, held to
  the built page by `tests/site/`), and no page has an account, payment field or
  checkout. Its prices are the maintainer's; change them only with their decision,
  recorded in the pull request.
- `growth-metrics.yml` writes counts only. Its secret lives in the `growth`
  environment (`main` only), `report` alone has `issues: write`, and no key that can
  read a subscriber's address is ever stored in GitHub: the sign-up rows stay
  manual. The runbook is `docs/operations/production.md` section 12.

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

From Phase 5 Step 17, which gave the site its design (ADR-0013 decisions 2, 9 and
19, and its amendment of 2026-11-16; `docs/design/direction.md`):

- Tokens live in one place: the `:root` blocks of `web/src/styles/global.css`, light
  and dark (colour in OKLCH, type, radius, elevation, motion), named for Tailwind in
  `web/src/styles/tokens.css`. (From Phase 7 Step 7 a `[data-layout]` rule there may
  also set the three spacing names, and nothing else: Website rules.) Components and
  pages read tokens only; a new colour is
  a token in both themes and joins `TEXT` (4.5:1) or `BOUNDARIES` (3:1) in
  `web/tests/unit/tokens.test.ts`, which computes every pair from the stylesheet.
  shadcn/ui components are restyled through tokens, never one-off classes. The brand
  blue never carries text on a light surface (`--link` does).
- Fonts: Literata for text and STIX Two Math, set on `math`, for formulas; each
  from its Fontsource package in `dependencies`, declared in `global.css` for its
  latin subset with `font-display: swap`, and served from our own origin under a
  hashed name. Only the text face's upright file is preloaded (`src/lib/fonts.ts`
  `PRELOAD_FONTS`); the math font loads only where a formula renders. No font
  service and no Google Fonts. OFL-1.1 is admitted for these packages only, by the
  font rule in `scripts/checks/web_licences.py` (`FONTS`, held equal to `fonts.ts`
  `FONTS` and listed on `/legal/licence/`) and by name in `security.yml`'s
  dependency-review exceptions; a new font moves all three. Never serve a font whose file declares a
  Reserved Font Name: a package's subset is a Modified Version under the licence.
- A font that arrives after the first paint changes the letters, not the layout
  (issue #354): `global.css` declares fallback faces over the system serifs
  (Georgia; Times New Roman and Liberation Serif; Noto Serif) with Literata's
  metrics, for text, for headings and, in `--font-label`, for the header's words,
  each through `local()`, so no file is fetched. The numbers are Chromium's own
  measurements (`node scripts/fallback-metrics.ts`; refit when the font package
  or the header's words change), and `tests/e2e/late-fonts.spec.ts` holds every
  font file back and requires each page to stay put. A new text font, weight
  class or system fallback gets its face there, never a guess.
- Those faces fit where a letter's width is in proportion to its size. Chromium
  on a Linux desktop at ordinary density, CI's runner included, rounds each
  letter to whole pixels, and no one scale fits there; so `late-fonts.spec.ts`
  starts its browser with `--font-render-hinting=none` (a file of its own,
  because a browser's switches are set for a whole file), and never loosens its
  limit instead. What still moves on such a desktop, and what was not measured
  (macOS, iOS, Android), is in `docs/design/direction.md` under "Late fonts"
  and issue #359. To see what the runner sees, run a probe in
  `mcr.microsoft.com/playwright:v<version>-noble` over a static copy of `dist/`:
  it gave the runner's own figure to three places.
- Motion is CSS: transitions and keyframes in `global.css` (`.motion-rise`, the
  menu panel, a card's or a control's hover), smooth scrolling for jump links only under
  `prefers-reduced-motion: no-preference`, and the reduced-motion rule that ends
  every animation and transition, Plotly's and the calculator's included
  (`web/tests/e2e/motion.spec.ts`). No script animates anything. No transition on a
  link or on anything a closed `<details>` holds: the browser does not render that
  content, so the transition never finishes and `useColorScheme` waits forever. No
  cross-document view transition either.
- An island's own stylesheet is adopted through `src/lib/adopt-styles.ts`, which
  leaves out every rule the page already has: adopted after the page's sheets, a
  duplicated utility (`.hidden`) beat the page's responsive rules (`lg:block`) and
  hid the header on wide screens once a calculator loaded.
- No page scrolls sideways at 390 pixels: a single-column grid uses
  `minmax(0, 1fr)`, and wide content (a formula, a table, a code sample) scrolls in
  its own box. A box that scrolls vertically has a maximum height (#319's
  stray-scroll check in `pages.spec.ts`; the harness reports both).
- A select's open list is drawn by the browser from its options' colours, outside
  the page: no screenshot, axe pass or evaluator sees it (the harness chooses by
  key). Tailwind's preflight leaves options transparent, which Chrome on Windows
  drew as near-white on white in the dark theme (2026-11-23). `global.css` gives
  `option` and `optgroup` the background and foreground tokens, and
  `tests/e2e/select-lists.spec.ts` holds every select on its `PAGES` to opaque
  options at 4.5:1 in both themes; a new kind of select joins `PAGES`.
- Charts take their colours from the tokens through `src/lib/plotly.ts` `themed()`
  (Plotly reads rgb(), which `src/lib/contrast.ts` converts), on a transparent
  background in both themes.
- The dogfooding protocol is `docs/design/dogfooding.md` and runs unchanged in
  Steps 18 and 20: five personas, the eight-dimension rubric, the severity scale and
  the evaluator rules. Its harness is `web/tests/dogfood/` (its own Playwright
  configuration, Chromium without `--hide-scrollbars`, `npm run dogfood`), writing to
  the git-ignored `web/dogfood-out/`; the evaluators' browser is
  `node tests/dogfood/visit.ts` (from Git Bash with `MSYS_NO_PATHCONV=1`). Against a
  deployed site behind Access it reads the service token from the environment and
  sends it only as headers: never print it or let it reach a screenshot or record.
  `deploy-staging.yml`'s site job runs the captures on staging after each deploy and
  uploads them as the `dogfood-staging` artifact; a page that does not answer fails
  the deploy, which rolls the Worker back.
  A change to the personas, rubric, harness or page list is a change to the protocol,
  dated in its change log. Round 0's record is `docs/design/audit-round-0.md`.

From Phase 5 Step 18, which ran the dogfooding loop and locked its result in
(`docs/design/rounds/`: a record for each round, and `summary.md`):

- Visual baselines (`web/tests/visual/`, `npm run e2e:visual`): the first screen of
  decision 19's thirteen pages at 390 and 1440 wide, in light and dark, 52 PNG files
  in `tests/visual/baselines/`. They are the web job's Linux runner's pictures and
  are compared only there, with at most 300 differing pixels; every test skips on
  another platform. No picture holds personal data: a paragraph with a mail
  address in it (the privacy policy's first lines) is masked. Whoever commits a
  baseline says how it was checked: by eye, or, where a session cannot see an
  image, by the page's text and the mask's pixels (the first 52 were checked
  that way, and looked at on 2026-11-18), never "looked at" when it was
  not. To change one on purpose: push the change; the web job's
  comparison fails, draws all 52 again and uploads them as the `visual-baselines`
  artifact; run `gh run download <run-id> -n visual-baselines -D
  web/tests/visual/baselines`, look at each picture that changed, commit them, and
  say in the pull request why each changed. Never draw one on another machine, and
  never raise the limit to pass a change. A new sample page joins
  `tests/visual/sample.ts`, which a unit test holds to Lighthouse's sample.
- Each bug class the rounds found has a check, and a rule that keeps it out:
  - Astro drops a line break between a word and an inline element beside it
    (`the` then `<a>` on the next line built "the<a>"). End such a line with
    `{" "}`, or write the text as one string; `tests/site/` "prose" fails on a
    glued word in any built page.
  - What a visitor types or chooses before an island hydrates is read while it
    hydrates (a lazy `useState`, before React sets the fields) and kept; a control
    that cannot work before its island is `disabled` until then
    (`tests/e2e/hydration.spec.ts`, which holds the site's scripts back).
  - A page holds room for what arrives after it loads, so nothing moves: a
    calculator's card by an invisible `<svg>` of the height `formRoom`
    (`src/lib/calculator.ts`) estimates for its form, set by its `height`
    attribute, never a style; the explorer's chart by `.chart-room`; the search
    results by a minimum height. `tests/e2e/layout-shift.spec.ts` holds each sample
    page under 0.1 at three sizes; a form that outgrows `ROOM`'s fitted numbers
    fails there (`node scripts/form-room.ts` prints each model's measured card
    against its estimate). An island fills the room held for it, so it loads
    from whichever side a visitor reaches it.
  - One control copies (`CopyButton.tsx`), and says so when the browser refuses;
    nothing else under `src/` writes to the clipboard (a unit test), and
    `tests/e2e/copy.spec.ts` refuses the clipboard on every one in a page.
  - A result fits a phone: the outputs table has two columns of fixed width, the
    unit under its value (`calculator.spec.ts` measures three models at 390).
  - A notice never contradicts what the page does: a model the site serves in part
    names the profiles that run here first (`models.ts liveNotice`).
  - Nothing a closed `<details>` holds transitions: `global.css` turns it off, and
    `motion.spec.ts` looks.
- Names reach a visitor as words (`src/lib/calculator.ts`): a field, an output and
  an example through `fieldTitle`, an option through `optionLabel`, with its id
  beside a name that does not spell it. An abbreviation joins `ACRONYMS`, an
  option whose id is one joins `OPTION_NAMES` (a test fails on a name no schema
  offers); never write a label for one model. A form shows the fields a run needs
  first, in the model's own order (`fieldOrder`), two to a row on a wide card, and
  keeps a field that may be left out in a disclosure (`FieldsTemplate.tsx`); a
  field with a default is never hidden, because its value changes the result.
- A concept's page draws its chart when the explorer comes into view: the one
  request a page view sends unasked (`pages.spec.ts` allows only that one), and
  gives a line to cite the series by (`explorer.ts citation`), built only from
  the answer's source record and the page's own address.
- A table a visitor reads row by row fits a phone. A model's variables tables
  (`VariablesTable.astro`) are two columns below 640 pixels, the unit and bounds
  under the name, and four above; `pages.spec.ts` measures three models' at 390
  wide. A dense reference table (a profile's bindings) may scroll in its own
  box, with a minimum width on each column, so none is too narrow to read.
- JSON and Python a page shows go through `src/lib/json-text.ts`: a list of
  plain values stays on one line while short and otherwise fills lines a phone's
  code box shows whole. A unit test parses every golden case's inputs back. A
  block of code has one look everywhere, `.code-box` (the calculator's snippets
  and a worked example's JSON included), and a copy control sits above a block
  that can be taller than the screen, never under it.
- A data profile is named through `src/lib/profiles.ts` (`profileLabel`: its
  name, with its id beside a name that does not spell it); a profile whose id is
  a code joins `PROFILE_NAMES`, and a test fails on a name no model binds.
- `/about/` says who runs the site only in `legal.ts`'s words
  (`OPERATOR_SENTENCE`, which names Pyeconomics LLC and the maintainer as its
  founder, and `CONTACT_EMAIL`), the same sentence the legal index gives; the
  terms and the privacy policy name the company (`OPERATOR`, `OPERATOR_KIND`),
  never the person, as the party (Phase 6 Step 7). It counts every
  number it states from the site data; change what it says about a person only
  with the maintainer's word. `/assistants/` takes its tools, start command and
  client configuration from `src/lib/mcp.ts`, held to the server's
  `DISCOVERY_TOOLS` and to `docs/mcp.md` by `tests/web/test_mcp_tools_listed.py`.
- Search results put a page whose title begins with the query first
  (`search.ts titleFirst`); the footer's links are `links.ts FOOTER_GROUPS`,
  four groups under headings.
- A page whose first screen is followed by formulas passes `paintWith` to
  `Base.astro` (a model page its `formula` section, the home page `try`): a
  `<link rel="expect" blocking="render">` that holds the first paint until that
  element is parsed. MathML takes about a tenth of a second to lay out, and
  where the header was painted alone first, the main text became a later paint
  that Lighthouse's simulation timed at 3.5 seconds, in some runs and not
  others. Read a failing Lighthouse page's `.lighthouse/*.json` for its observed
  first and largest paints before changing anything: when they differ, this is
  why.
- No control's opacity transitions (`ui/button.tsx` transitions colours and
  shadow only): a button that is off until its island loads is either off or
  fully drawn, never mid-fade, where axe once read it at a contrast of 2.6. A
  unit test fails on `disabled:opacity-*` beside `transition-all`.
- Refit `formRoom` (`node scripts/form-room.ts` prints each model's error) when
  the form's or the code section's layout changes: a median error near 30
  pixels is what the layout-shift check was fitted to pass, and a drifted
  estimate fails it only now and then, on whichever page scrolls at the wrong
  moment. The home page's card is a phone's width beside its introduction, so
  it holds the phone's room there.
- A result of more than eight outputs lists them by name, id, value and unit,
  with a box to tick for what each is (`ResultPanel.tsx DESCRIBED_ROWS`); the
  line under the form and the result's summary count outputs with one function
  (`results.ts outputCount`: a family's calculation is not one). A list field's
  help is words (`calculator.ts listHelp`). A profile whose name says nothing of
  where its data is from says so from its series' ids (`profiles.ts
  profileRegion`). The code box's height limit is in two places that move
  together: `SnippetsPanel.tsx PRE` and `calculator.ts codeBox`, with
  `CODE_FRAME` measured, not fitted.
- What a press asks for takes its place with the press. A calculator shows its
  result's heading and skeleton (`ResultPanel.tsx PendingResult`: the outputs
  table with "…" for each value, the manifest's lines, the downloads off) the
  moment Run is pressed, and the answer changes values, not positions. A browser
  counts a move within half a second of a press as the visitor's own; the hosted
  API is a network away, so on staging a result arrived later than that and
  scored 0.5 to 0.7. The local API answers in milliseconds: a check for this
  class holds the request back (`layout-shift.spec.ts`, "a slow run").
- A select is as wide as its longest option. Keep options to a name; say what a
  group of them has in common in an `<optgroup>` (where a profile runs), and
  give a `<fieldset>` `min-w-0`, because it does not shrink below its content
  by default. `calculator.spec.ts` chooses live data on a phone, each profile
  in turn.
- The room held for a series (`.chart-room`) stays on the series that replaces
  the placeholder, and is what a long source record takes on the hosted site,
  measured there: the stand-in data's record is shorter (no line for the site's
  daily copy, a shorter notice), so a room fitted to it was 190 pixels short on
  staging. `explorer.spec.ts` holds space to spare locally. Measure a change to
  how a source record is shown on staging, not only here.
- A source record reads as words: a data warning's sentence with its code after
  it, a retrieval time to the minute (`results.ts retrievedText`); the JSON
  holds the code and the source's own timestamp.
- The harness chooses a select's option with `support.ts choose` (a key press
  first), so a visitor's own choice is not scored as a layout shift, and takes a
  picture only once the page has stopped scrolling (`support.ts settled`): a
  control given focus is scrolled into view smoothly, and a picture on the way
  showed the unpainted part of a phone's screen as a blank strip.
- An evaluator is an Agent subagent on another model than the implementer's, given
  the protocol's prompt word for word and, after it, working notes that change no
  rule (where to run `visit`, which run folder, to skip the session-start routine
  and read no memory, handoff or source file); `docs/design/rounds/round-1.md`
  records them. It is shown the previous round's list only after it has returned
  its scores, through `SendMessage`.
- A round on a deployed site runs the harness there first and reads its records
  before any evaluator starts: latency and a real record's length show only
  there (`docs/design/rounds/confirmation.md`). An evaluator that could not see
  its screenshots is not counted, whatever it returns, and nothing works around
  what kept it from seeing them: that is the maintainer's to lift. Since
  2026-11-18 the maintainer's machine lets an agent read the pictures under
  `web/dogfood-out/` and `web/tests/visual/baselines/`, and no others: read one,
  in a throwaway subagent too, before a round's evaluators start.
- A picture is looked at, not only measured (the confirmation round): #363's
  two-line formulas passed every measurement of width and stood misaligned in
  14 model pages' pictures until the first look. A change to how a page is drawn
  ends with its picture, by whoever made it.
- A series' page says the dates it drew (`explorer.ts readSummary`), and says so
  when the start asked for is earlier than anything held by more than a period;
  its status line holds room for three lines on a phone. A deployed copy's
  history is held by `tests/staging/explorer.spec.ts`: the local build's
  stand-in data cannot show a copy cut short.
- The loop stopped at round 3 (`docs/design/rounds/summary.md`: medians 5.75,
  7.00, 7.50 and 7.38; no High since round 2). Step 20's round is held to round
  3's. What returned each round and belongs to the models is issues #350 and
  #351; what was disputed each time is listed in the summary, with its reason.

From Phase 7 Step 2, which measured the released site before its redesign
(`docs/design/phase07-baseline.md`; the round is
`docs/design/rounds/phase07-baseline.md`: median 7.38 on the tasks every round
asks, which Step 17 is held to, and 6.63 on the Phase 7 tasks):

- `docs/design/phase07-findings.md` is the ledger of the website review's 36
  findings and the ten inherited issues, each with its issue, its owning step,
  the review's check and what was measured on 1.0.0. A website step fills the
  Status of the rows it owns (`Closed`, `No longer applies` or `Decided`, as
  the ledger's first section says), and a website finding a later step owns
  joins it as a `B` row with its own issue. A capture is named there, never
  committed.
- The harness captures five widths (320, 390, 412, 820 and 1440), and
  `web/tests/e2e/pages.spec.ts` checks sideways scrolling at 320, 390 and 412
  on the sample pages. `reflow.spec.ts` (Step 5) opens every page at 320 with its
  scrollbar drawn, and the sample at 400% zoom with its islands loaded.
- `node tests/dogfood/baseline.ts` (in `web/`, with `DOGFOOD_BASE_URL` for a
  deployed copy) repeats the review's measurements and writes them, with first
  screens, under the run's `baseline/` folder: use it to show that a row's
  figure has moved.
- No picture or text the harness writes holds a mail address: `support.ts`
  masks a paragraph that has one in every picture (`personal`) and replaces it
  in every text (`redact`), and `visit.ts` does the same.
- A picture reaches an agent only under about half a megabyte and 2,000 pixels
  a side (2026-12-23: 489 KB was read and 567 KB was not; 1,934 pixels and not
  2,247). The teardown draws a contact sheet over 450 KB once for each theme
  and lists any other picture too large in `index.md`; read a page's tiles,
  never its `.full.png`.
- An evaluator does its Phase 7 task after its first scores are in and scores
  the eight dimensions a second time; the round's median is still the first
  set's, and a record gives both. Its brief is a file under the run's
  `prompts/`: the protocol's prompt word for word, then the working notes.
  `visit.ts` takes `{"back": true}` for the browser's Back button and chooses
  a select's option by its words or by how they begin.

## Website rules

From Phase 7 Step 3, which decides the redesign (ADR-0015; decision numbers are
its own). Steps 5 to 18 build to these rules, and each names the test that holds
it. A test marked with a step does not exist until that step adds it; until then
the site is as Phase 5 built it, and the rule says what to build.

How a website step works:

- **Findings.** `docs/design/phase07-findings.md` is the ledger. A website step
  is complete only when each row it owns carries the check that passed, the
  evidence that the finding no longer applies, or a decision with its tracking
  issue. Cite a finding by its review number everywhere.
- **Generated pages.** Model, series, Field Guide and study path pages are
  generated from the registry, the catalog and the site data, never written for
  one model. Canonical outputs, every path in `web/released-pages.json`, privacy,
  source terms, the hosted/local boundary and the one policy stay as they are
  (`scripts/indexing.ts`, `scripts/headers.ts`, `user-data.spec.ts`,
  `npm run test:parity`). A change that needs a new origin, cookie, use of
  storage or analytics event is an amendment to ADR-0015 first.
- **Pictures.** A change to how a page is drawn ends with its picture looked at by
  whoever made it; a visual baseline is redrawn only by CI, committed from its
  artifact, with each change explained (Design rules).
- **Both builds.** Check every change in the app build too (`npm run e2e:local`).
  The app differs from the site only in `/settings/`, no analytics or error
  tracking, no sign-up form, never being indexed, and availability in local mode
  (decision 10; a page-for-page check in `tests/local/local-app.spec.ts`,
  Step 7). Phase 6 owns what `/settings/` does and Phase 7 how it looks:
  `key-settings.spec.ts` passes unedited (11).
- **Widths.** Every page reflows from 320 CSS px and is checked at 320, 390, 412
  and 1440 px in both themes; only a formula, a table, code or a chart scrolls,
  in its own box (9; `pages.spec.ts`, and `reflow.spec.ts` for every page at 320).
  Under 360 px the header drops the menu button's bars and tightens its gaps
  (`global.css`): a new header control has to fit there with the scrollbar drawn.
  CI's Linux letters are wider than Windows': before pushing, probe a page at 320
  with `* { letter-spacing: 0.04em }`, which found what only the runner had. A
  select is as wide as its longest option, so its field takes `max-w-full`.
- **Protocol.** `docs/design/dogfooding.md` changes only by a dated entry in its
  change log, and an evaluator runs on another model than the step's implementer
  (12). P1's task 6 never changes a median.

What the pages do:

- **Layouts (1).** Every route has one layout, Library, Workbench or Field Guide,
  in `web/src/lib/layouts.ts` (`LAYOUTS`), written as `data-layout` on the body;
  a new route joins the table (`tests/site/site.test.ts`, Step 7). A model's page
  runs calculator, calculation, method, evidence, code; a Field Guide page runs
  question, answer, givens, steps, formula, evidence, sources.
- **Navigation (2).** Models, Data and search are visible at every width, one
  action away; a menu is the platform's popover, so Escape closes it and returns
  focus with no script; the footer is at most 480 px tall at 390 × 844 with no
  notice folded (`navigation.spec.ts`, Step 9). The Field Guide lives at
  `/guide/`, `/guide/<domain>/<name>/` and `/guide/paths/<syllabus>/<level>/`;
  no domain may be called `paths` (Step 15). A section's id on a shipped page is
  an address: keep it when the section moves (`site.test.ts`, Step 13). A query
  holds ids from closed sets only, apart from `/search/`'s `q`.
- **Design system (3).** A `[data-layout]` rule sets `--space-block`,
  `--space-row` and `--space-inline` and nothing else, and a component never asks
  which layout it is in (`tokens.test.ts`, Step 7). A single rate, return or
  volatility is shown and typed as a percentage with the decimal that is sent
  beneath it, converted by moving the decimal point in the text, never by
  arithmetic (`calculator.test.ts`, Step 13); lists, files, code and JSON keep
  decimals. A currency appears only where the field states one.
- **Previews and runs (4).** A preview is a published worked example from
  `worked.json`, with one assumption at three to five published values: choosing
  one sends no request and needs no script, and a preview offers no copy or
  download. It opens the calculator at `?example=<id>`, an id the page lists,
  never a value (`handoff.spec.ts`, Step 11). A number of the visitor's own is a
  run through the API. No model is reimplemented in the browser.
- **A result's lifecycle (5).** A result is current only while the form would send
  the request it was sent with, compared as text and held in the island's memory.
  Otherwise it is stale: said in words, announced, copy and downloads off. A late
  answer to another request is dropped; a refused run replaces the result it would
  have updated. JSON is the displayed bytes; any other format repeats the
  displayed run's own request, never the form's, and the page says when that reads
  a source again (`calculator.spec.ts`; `explorer.spec.ts`, Step 14). In the
  calculator (Step 5) `run-request.ts requestText` is the one identity of a
  request, and `CalculatorForm.tsx` compares it at each render: never add a
  "changed" flag beside it. A new outcome, download or copy control takes `stale`
  and is off while it is set, and a request in flight is sent with the `signal`
  an edit aborts.
- **Availability (6).** `web/src/lib/availability.ts` alone decides what is served
  `here`, in the `local` app or in `python` only (a series that needs
  parameters), for a concept and for a bound model's live data. Nothing else reads
  the snapshot flag, a binding's hosted flag or a concept's parameters to decide
  what to offer (`availability.test.ts`, whose `READERS` names each file that reads
  one for another purpose, with its reason). A page's lists, labels and counts use
  the build's own mode (`build-info.ts buildMode`); an action that sends a request
  waits for the server's.
- **Search (7).** An exact title, id or tag is looked up and comes first, before
  Pagefind ranks anything. A model's other names, acronyms included, are its
  `tags` on `@model`: never a list in `web/`, and never its `aliases`, which are
  retired ids. A new model declares the names people know it by
  (`search.spec.ts`, Step 12).
- **Coverage (8).** `/coverage/` shows planned, implemented and verified as counts
  and links: no percentage, no date for a planned entry, and no claim about an
  exam (`catalog.test.ts` and `site.test.ts`, Step 12).
- **Targets (9).** A control a task depends on (header links, menus, fields,
  selects, buttons, copy and download, tabs, filters, paging) responds over at
  least 44 × 44 CSS px at every width; any other target over 24 × 24 or WCAG 2.2's
  spacing exception; a link inside a sentence is exempt (`targets.spec.ts`,
  Step 7).

## Documentation rules

From Phase 5 Step 11, which builds the tutorials, how-to guides, study paths and
migration guide (ADR-0007):

- A page under `docs/tutorials/` or `docs/how-to/` joins its index's toctree and
  the lists in `tests/docs/test_guides.py`. It and `docs/migration.md` run under
  `docs/conftest.py`'s `GUIDES` as one session (`guide_page`: settings, keys,
  cache, working directory and Treasury's recordings shared by the page), which
  is what a reader has. In such a page a `python` block runs; a `console` block
  runs each `$ pyeconomics` line in-process and each `$ curl` line against the
  real app, every line under a command must appear in what it printed (`...` for
  text left out) and `$ echo $?` gives its exit code; a `shell` block must stop at
  the data with exit 7 offline; a `text` block does not run. Any other program in
  a session fails, so an install line goes in `text`, as do R and Power Query. A
  block of Python never hides in `text`: 0.2.x's calls in `migration.md` are the
  one exception.
- No page shows a float to its last digit: `foundations.time_value`'s present
  value is `61.391325354075946` on Windows and `61.39132535407593` on Linux and
  in Pyodide, so an example that passes on one fails on another. Round it in a
  `python` block; in a `console` block, end the digits with `...`.
- Every `>>>` line is a Sybil example of its own. Elsewhere in `docs/` each
  example is isolated, so state does not carry between them; in `GUIDES` it does,
  and a series a page already fetched serves offline, so a `shell` block there
  must read something the page has not.
- An example that reads data says its output is recorded, and names the source's
  licence class and attribution (`tests/docs/test_guides.py`). No key appears in
  any example; one is set only with `keys set` and its hidden prompt, and a
  missing key is shown on a concept, whose resolver refuses before any request:
  a provider series reaches the check only in the real transport, which a replay
  skips. A recording answers only its own window, so of the series transforms
  only `log`, which needs no wider fetch, runs against one.
- Study paths are generated: `docs/_ext/study_paths.py` writes the git-ignored
  `docs/study-paths/` from `scripts/web/syllabi.py`, one page per level, each
  path carrying the syllabus's neutral id. Its pages hold only the crosswalk's
  names and links and our own pages; a new issuer's marks join `NOTICES`.
- Each model's documentation page links its web page (`model_pages.web_url`).
  `tests/docs/test_cross_links.py` reads the site's rules from the TypeScript and
  holds the two sets equal, and `web/tests/site/site.test.ts` proves each built
  page links back. `explorer.ts LOCAL_APP` is the command `docs/how-to/local-app.md`
  gives (`tests/web/test_explorer_constants.py`).
- `docs/migration.md`'s worked examples are held to `tests/fixtures/legacy/` by
  `tests/docs/test_migration_page.py`, which reads them and never edits them; use
  cases that match exactly, not a half-way value or a rate at the lower bound.
  Its table lists everything 0.2.x exported, and what it names in 1.0 must exist.
- Check a claim about another product (xlwings Lite, Power Query, R's arrow)
  against that product's documentation, or try it: micropip under Node with the
  `pyodide` npm package is what told `xlwings-lite.md` that a bare `pyeconomics`
  line fails, because it resolves to 0.2.6.

From Phase 5 Step 12, which builds the gallery, the in-browser examples and the
finance tutorials:

- A gallery script is `docs/examples/<domain>_<topic>.py`: the file header, a
  reStructuredText title and explanation in its docstring (sphinx-gallery's page),
  a link to a model's page, and `# %%` text blocks. Every registry domain needs one
  (`tests/docs/test_examples_gallery.py`, which also runs them under pytest's
  rules). A script reads no data, and one that runs a model with a chart draws it
  with `.plot()`. The build runs them in-process, under `conf.py`'s audit hook.
  sphinx-gallery skips a script whose text has not changed, so after changing
  `docs/_ext/gallery_figures.py` delete `docs/gallery/` to see the result.
- `gallery_figures.py` is what keeps a figure off every CDN and whole: Plotly's
  stock HTML renderer adds MathJax from one even when it embeds Plotly.js, and a
  figure drawn during page load is wider than the column, so the theme crops it
  unless it is resized on `load`. Look at a chart after changing this: every test
  and the strict build pass on a chart with no x-axis.
- An in-browser example is a marimo notebook in `docs/wasm/`, exported by
  `scripts/docs/export_wasm.py` into the build's `wasm/` directory at the end of the
  build, with `--mode run --no-show-code` (showing the code puts it, and the
  Markdown's source, before any result) and `--single-file`. That last one is not
  optional: without it a page is about 310 files, Read the Docs answers that burst
  429, and a reader sees an error. With it the files load from jsDelivr at marimo's
  exact version, and `MOST_FROM_OWN_HOST` in the browser check holds the page to a
  handful of requests to its host. Each pins `pyeconomics==<version>` in its PEP
  723 block, which must be a version on PyPI, says on its page that it runs
  entirely in the browser and needs no install, imports only `datetime`, `json`,
  `marimo` and `pyeconomics`, and runs only models that need no data: live data
  stays out until #114 and #116 close. A chart uses Vega-Lite through `_mime_`,
  which marimo's page already holds, so no chart library joins the download.
- marimo's export runs Pyodide 314.0.0, which bundles SciPy 1.17, below the wheel's
  floor, and asks `wasm.marimo.app` for its package list. So each page names
  `docs/wasm/pyodide-lock.json` through `<marimo-wasm data-pyodide-lockfile-url>`:
  the packages of the Pyodide `ci.yml`'s pyodide job proves (same
  `pyemscripten_2026_0` ABI), and what it lacks from PyPI, each with its SHA-256,
  which Pyodide checks, so `micropip` asks no index and a changed file is refused.
  After moving the notebooks' pin, marimo or that Pyodide, run `uv run --no-config
  --group docs python scripts/docs/pin_wasm.py` and commit the lockfile; it refuses
  a Pyodide below the pinned wheel's floors, which Pyodide would load unchecked. A
  marimo bump is made by hand (Dependabot ignores it): it also moves
  `__generated_with` in each notebook, and `RUNTIME` in
  `web/tests/wasm/in-browser.spec.ts` follows marimo's own Pyodide. The lockfile is
  never edited by hand or fetched during a build. `pyproject.toml`'s floors do not
  reach it: the pages run the published wheel, not this checkout.
- `npm run e2e:wasm` in `web/` drives each exported page in Chromium until a
  model's result shows, in ci.yml's docs job, and fails on any off-origin request
  that is not marimo's runtime or frontend or a URL in the lockfile, and on a typed
  value leaving the page. Build the documentation first. `WASM_BASE_URL` points it
  at a deployed copy, where it also allows the ad hosts of the script Read the Docs
  adds to every page it serves, which a local or CI run never sees: run it there,
  because that host's limits and additions show nowhere else. Read the Docs asks
  automated access to keep under 4 requests per second, so do not loop it.
- A finance tutorial is a MyST-NB notebook in `docs/tutorials/finance/`, a track of
  its own beside the six-part `TRACK`. It disables sockets first, uses numbers it
  says are invented, asserts what its prose claims, so a false claim fails the
  build, and ends with `## References` naming each method's originators, checked
  against the publisher or Crossref, not memory. It names no curriculum, reading
  or exam (`tests/docs/test_finance_tutorials.py`): teach the skill in our own
  words.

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
  fingerprint (recomputed after the rebase); `AGENTS.md` (each phase adds its
  own rule sections); `docs/roadmap/ROADMAP.md` (each phase marks only its own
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
