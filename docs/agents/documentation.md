# Documentation rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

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
  names and weights, one link to the program's own page and our own pages; a new
  issuer's marks join `NOTICES`. A topic no formula serves gives the plan's reason.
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
