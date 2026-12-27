# Premium data

Some data is sold, not published. If you pay a vendor for it, pyeconomics can
read it on your own key and use it like any other source: as a table or series
with its units, terms and attribution, and in some cases as a catalog concept.
Your agreement stays between you and the vendor.

These guides say, for each paid source, what it covers, how to set its key, what
your plan allows, what its terms bind you to, and what stays on your machine.

| Source | Guide | What it is good for |
|--------|-------|---------------------|
| Tiingo | [Tiingo](tiingo.md) | Daily US equity, ETF and fund prices adjusted for splits and dividends; daily FX and crypto closes |
| EODHD | [EODHD](eodhd.md) | Daily prices on many exchanges, dividends, splits and company statements |
| Nasdaq Data Link | [Nasdaq Data Link](nasdaq_data_link.md) | A publisher's tables, such as Sharadar's fundamentals, by filter |
| Databento | [Databento](databento.md) | Daily bars from one venue's own trades, futures included |
| OpenBB | [OpenBB](../openbb.md) | A bridge, not a vendor: a command of your own OpenBB, under the terms of the source behind it |

A Bloomberg provider is deferred
([issue #444](https://github.com/pyeconomics-dev/pyeconomics/issues/444)).
[The fallback policy](../fallback.md) lists the other vendors that wait and the
issue each waits on.

## What is the same for all of them

- **Your key, your machine.** pyeconomics reads a vendor's key from your keyring,
  your environment or your settings directory and sends it to that vendor's own
  host over HTTPS, and nowhere else. The [keys guide](../keys.md) covers the
  order and what to do if a key leaks. OpenBB holds its own credentials.
- **Never on the hosted site.** pyeconomics.dev, its API and its MCP server
  refuse a paid source before any request. Use the library, the command line or
  the {doc}`local app </how-to/local-app>`.
- **You name your plan.** Until you do, pyeconomics assumes the source's most
  restrictive one. A use your plan's terms forbid is refused before any request.
- **Nothing is kept on disk by default.** A paid source's data is cached only
  when you turn `cache_licensed` on, your plan's terms allow storage and the
  source's own terms do not forbid it.
- **Free sources come first.** A concept tries its originator, then a free
  aggregator, then your vendor. `strict` stops at the first
  ([the fallback policy](../fallback.md)).
- **Language models.** Every source here is `unclear` about use with a language
  model, so the MCP server and the AI narrative refuse its data unless you turn
  `allow_unclear_llm_use` on. Read the vendor's terms before you do.

pyeconomics holds you to the limits and terms it knows. It cannot see your
contract, your use outside pyeconomics, or a change a vendor made after the date
given beside its terms. The agreement you accepted decides.

The code knows the same facts:

```python
>>> from pyeconomics.data import registry
>>> tiingo = registry.get("tiingo").info
>>> tiingo.terms.licence.value, tiingo.key_variable
('byok', 'TIINGO_API_KEY')
>>> [(plan.name, plan.storage, plan.models) for plan in tiingo.plans]
[('starter', False, False), ('power', True, True), ('power_commercial', True, True)]
```

## Capability matrix

Every data provider in this version, the paid ones first. The tables are written
from each provider's metadata when this page is built, so they say what the code
does. A credential is listed by the environment variable that holds it. A plan's
limits apply under that plan; published limits apply whatever the plan. `pyodide`
says that the provider's code loads in a browser, where pyeconomics runs models
but [fetches nothing](../networks.md).

```{include} _matrix.md
```

## Referral links

A guide may one day carry a link that pays Pyeconomics LLC when you subscribe
through it. Such a link would have the words "(referral link)" beside it, would
only ever go to a data or software company, and would change nothing about how
the provider works or what its guide says.

```{toctree}
:hidden:
:maxdepth: 1

tiingo
eodhd
nasdaq_data_link
databento
```
