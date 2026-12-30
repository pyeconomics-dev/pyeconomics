# Web rules

Part of [AGENTS.md](../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there. How a page looks, reads or behaves
is also held to `docs/agents/design.md` and `docs/agents/website.md`: read both
before changing a page or a component.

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
  (`docs/agents/design.md`).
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
  (`src/pages/og/[...slug].ts`, `src/lib/og-image.ts`, astro-og-canvas, the Noto Sans files of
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
  factual topic names, levels, links to the issuing body, model ids and, in
  format 2, the weight range the issuer publishes on a public page.
  `scripts/web/syllabi.py` is its one loader, for the site data export
  (`syllabi.json`, which holds only the files `SITE_SYLLABI` names until Phase 7
  Step 12) and the documentation's model pages and study paths; it refuses an
  unknown or non-canonical model id, an unknown topic, a link off the issuer's
  `site`, any text over 40 characters, an issuer's mark in an id or a file name and
  a file ADR-0016 decision 7 has not cleared. Never store a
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
