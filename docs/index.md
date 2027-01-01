# pyeconomics

pyeconomics is an open library of economics and finance models with typed
inputs, cited formulas and reproducible results. Version 1.1 includes 50
model families across 13 domains: foundations, fixed income, derivatives,
international, equity, corporate, accounting, portfolio, performance, risk,
econometrics, macroeconomics and asset pricing. The data platform provides 36
sources, 173 catalog concepts and live bindings with real-time vintages.
OLS, GARCH and time-series models require the `econometrics` extra; result
charts use the `plot` extra.
Each has a generated card with units, bounds, assumptions, limitations and a
worked example. The Python API, the `pyeconomics` command line ({doc}`cli`),
tabular exports and reproducibility bundles ({doc}`exports`), the local and
hosted REST API ({doc}`api`), the web app ({doc}`how-to/local-app`), the MCP
server for AI assistants ({doc}`mcp`) and an optional AI narrative of a result
({doc}`ai`) all return the same results. The same pages and calculators are on
the web at [pyeconomics.dev](https://pyeconomics.dev), and `pip install pyeconomics`
installs the library (Python 3.12 or later).

**New here?** The {doc}`tutorials <tutorials/index>` take you from install to a
model, live data, the command line, the REST API, the local app and an AI
assistant. **Want to try it first?** The
{doc}`in-browser examples <wasm/index>` run in your browser, with nothing to
install. **Learning by example?** The {doc}`gallery <gallery/index>` has a short
script for every domain, and the
{doc}`Python-for-finance tutorials <tutorials/finance/index>` teach pandas, return
statistics, Monte Carlo simulation and portfolio mathematics. **Know what you
want?** The {doc}`how-to guides <how-to/index>` get results into pandas, R and
Excel. **Paying for data?** The {doc}`premium data guides <data/premium/index>`
cover each vendor's key, plans and terms. **Studying?** The {doc}`study paths <study-paths/index>` list our model
pages by syllabus topic. **Coming from 0.2.x?** Read the
{doc}`migration guide <migration>`. 0.2.x reached end of life with 1.0.0; its
documentation stays at [docs.pyeconomics.dev/en/v0.2.6](https://docs.pyeconomics.dev/en/v0.2.6/).

```{toctree}
:maxdepth: 2
:caption: Learn

installation
quickstart
tutorials/index
tutorials/finance/index
gallery/index
wasm/index
how-to/index
study-paths/index
migration
```

```{toctree}
:maxdepth: 2
:caption: Surfaces

cli
api
mcp
mcp-evaluations
ai
exports
```

```{toctree}
:maxdepth: 2
:caption: Data

data/index
data/bindings
data/fallback
data/keys
data/premium/index
data/cache
data/networks
data/openbb
data/international
data/research
data/research-finance
data/writing-a-provider
```

```{toctree}
:maxdepth: 2
:caption: Reference

conventions
results
reference/models/index
reference/providers/index
reference/concepts/index
reference/sources
problems
public-api
registry
autoapi/index
errata
notices
changelog
```

Educational and informational use only; not investment advice.
