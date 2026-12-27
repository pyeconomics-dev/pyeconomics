# OpenBB

[OpenBB](https://openbb.co) is an open-source platform that connects Python to
many data sources through one interface. pyeconomics works with it in both
directions:

- **From pyeconomics**, the `openbb` provider reads a command of your own OpenBB
  as a table by date, with the terms of the source behind it.
- **From OpenBB**, pyeconomics models are the commands `obb.pyeconomics.models`,
  `obb.pyeconomics.describe` and `obb.pyeconomics.run`.

The capability matrix in [Premium data](premium/index.md) sets the bridge beside
every other source.

Neither is needed to use pyeconomics, and nothing of OpenBB is loaded until you
use it.

## Install

```text
pip install "pyeconomics[openbb]" openbb
```

The `openbb` extra installs `openbb-core` alone, which is Apache-2.0. The
`openbb` package beside it is OpenBB's own bundle of commands and sources. This
release works with `openbb-core` 2.x, which is OpenBB 5; with any other major
version the provider says so and stops, and the extension adds no command. The
extra is not part of `pyeconomics[all]`.

```{admonition} Some OpenBB extensions are AGPL
:class: warning

OpenBB publishes many of its source extensions under AGPL-3.0-only, among them
(as PyPI declared on 2026-12-25) `openbb-yfinance`, `openbb-fmp`,
`openbb-tiingo`, `openbb-intrinio`, `openbb-polygon`, `openbb-alpha-vantage` and
`openbb-tradingeconomics`. pyeconomics depends on none of them and installs none
of them, and its tests hold the extra to that. Installing one is your own choice,
between you and that package's licence.
```

## Read an OpenBB command from pyeconomics

A series id names the OpenBB provider, then the command as OpenBB writes it
without `obb.`, then each parameter as `name=value`, with colons between:

```pycon
>>> import datetime as dt
>>> from pyeconomics import data
>>> found = data.get(
...     "openbb:federal_reserve:federal_reserve.ny.sofr", start=dt.date(2026, 11, 2)
... )
>>> found.source.licence.value
'byok'
>>> factors = data.get("openbb:famafrench:famafrench.factors:frequency=annual")
>>> factors.source.licence.value
'library-only'
```

- **Which commands exist depends on what you installed.** Plain `openbb` lists a
  source's commands under the source's own name, as above. `openbb[routers]`
  adds OpenBB's topic routers (`economy`, `equity`, `fixedincome` and others),
  and some commands then move to them: SOFR becomes
  `openbb:federal_reserve:fixedincome.rate.sofr`. OpenBB lists a moved command in
  one place only, and an id for the other place is a series not found.
- **The window** comes from `start` and `end`, never from the id.
- **The answer is a table by date**, under OpenBB's own field names, from the
  rows' `date` or `period_ending`. A field OpenBB declares in percent becomes a
  decimal. Fields that are not numbers are left out, and the table's notes name
  them.
- **Each date has one row.** A command that answers several symbols or
  maturities for a date is refused with advice to narrow it.
- **A parameter is never a credential.** An id that names one is refused.

OpenBB runs the command, opens the connection and sends its own credential. When
a command fails, pyeconomics says what kind of failure it was (no such command, a
missing credential, a rate limit, a source that did not answer) and quotes
nothing OpenBB said, because such a message can hold the request and its key. Run
the command in OpenBB itself to read the rest.

The provider's reference page is
[`openbb`](../reference/providers/openbb.md).

## Which terms a series carries

OpenBB hosts no data: the terms are the source's. Where every dated table an
OpenBB provider serves comes under terms pyeconomics has already read, its series
carry that source's class, language-model use, attribution and notice:

| OpenBB provider | Terms of | Class | Language-model use |
|-----------------|----------|-------|--------------------|
| `bls` | US Bureau of Labor Statistics | `hosted-safe` | `allowed` |
| `cboe` | Cboe VIX | `library-only` | `unclear` |
| `ecb` | European Central Bank | `library-only` | `unclear` |
| `famafrench` | Ken French Data Library | `library-only` | `unclear` |
| `fred` | FRED and ALFRED, Federal Reserve Bank of St. Louis | `library-only` | `forbidden` |
| `imf` | International Monetary Fund | `library-only` | `forbidden` |
| `oecd` | Organisation for Economic Co-operation and Development | `library-only` | `unclear` |
| `sec` | US Securities and Exchange Commission | `hosted-safe` | `allowed` |
| `tiingo` | Tiingo | `byok` | `unclear` |
| `yfinance` | Yahoo Finance via yfinance | `library-only` | `unclear` |

The ECB and the OECD mark some of their series as restricted, and OpenBB does not
pass the mark on, so every series from either is held to what a marked one is.

Any other OpenBB provider is `byok` with language-model use `unclear`: your own
agreement with the source decides. That includes some that OpenBB bundles, for
these reasons:

| OpenBB provider | Why it has no row |
|-----------------|-------------------|
| `cftc` | It also serves swap data, whose terms are another body's. |
| `federal_reserve` | It mixes the Board's data with several Reserve Banks', each with its own terms. |
| `deribit`, `eia`, `finra`, `government_us`, `jodi`, `nasdaq`, `tmx` | pyeconomics has not read the terms of every table it serves. |

Whatever its class, a series read through OpenBB:

- is **never written to disk**, not even with `cache_licensed` on;
- is **not a candidate of any concept**, so pyeconomics never reads OpenBB unless
  you name it;
- is **refused by the hosted service** and in hosted mode, before anything runs;
- **does not feed a model's data bindings**. Pass the values to a model yourself
  where your agreement allows it.

Yahoo's data keeps its opt-in here too: `yfinance` needs
`enable_yfinance = true`. To turn the bridge off, name `openbb` in
`disabled_providers`. Turning off another provider, `fred` say, does not turn off
that source inside your OpenBB.

## Credentials stay in OpenBB

Set an OpenBB credential in OpenBB (`obb.user.credentials`, or its own settings
file). pyeconomics never reads that file, asks for no OpenBB key and has no
`OPENBB_API_KEY` variable. Two things OpenBB does with the environment are worth
knowing:

- **OpenBB takes every variable that ends in `API_KEY` as a credential of its
  own.** A `FRED_API_KEY` you set for pyeconomics is therefore visible to OpenBB
  in the same process.
- **Importing OpenBB copies its own dotenv file into the environment.** When
  pyeconomics loads OpenBB, it takes the added names out again. When you import
  OpenBB yourself first, they stay, and pyeconomics' own key chain can then read
  a variable such as `FRED_API_KEY` from them.

## Run pyeconomics models from OpenBB

OpenBB finds pyeconomics by itself once both are installed. Its Python package is
generated: it rebuilds itself on the first import after an extension is added,
and `openbb-build` rebuilds it by hand. Then three commands are there:

```text
>>> from openbb import obb
>>> [model["id"] for model in obb.pyeconomics.models(domain="macro").results]
>>> obb.pyeconomics.describe(model_id="foundations.time_value").results
>>> obb.pyeconomics.run(
...     model_id="foundations.time_value",
...     inputs={
...         "calculation": "future_value",
...         "present_value": 100,
...         "rate": 0.05,
...         "periods": 2,
...     },
... ).results["outputs"]
```

`models` lists the registry, or one domain of it. `describe` gives a model's
inputs, outputs, units and sources, with the JSON Schema of its inputs. `run`
takes inputs by name, as that schema gives them, and returns the canonical result
every other surface returns: the outputs, the warnings and the manifest. Rates
and percentages are decimals, 0.05 and not 5. A run uses only the inputs you
pass: it fetches nothing, evaluates no code and opens no address. A refused input
is an `OpenBBError` that begins with the [problem's](../problems.md) name, such
as `invalid-input`.

`openbb-api` serves the same three commands under `/api/v1/pyeconomics/`. There,
`run` is a `POST` whose query names the model
(`?model_id=foundations.time_value`) and whose JSON body is its inputs. Its
`/widgets.json` lists `models` and `describe` only, because OpenBB makes no
widget of a `POST` command.
