# Registry rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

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
