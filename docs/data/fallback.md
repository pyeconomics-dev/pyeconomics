# The fallback policy

A concept lists the sources that can answer it, in order. This page says what
that order is, when the resolver moves from one source to the next, how to stop
it from moving at all, and what record it leaves. It ends with the table of
where each kind of data can come from, and the check each source passed, or
failed, before it was listed.

## The four tiers

Every candidate of a concept has a tier, and a concept lists its candidates in
tier order.

| Tier | What it is | Whose key | Hosted site |
|------|------------|-----------|-------------|
| `originator` | The body that produces the data: BLS, the Treasury, the Federal Reserve. | None, or a free one | Served, where the source's terms allow |
| `aggregator` | A free service that republishes it, such as FRED. | A free one | Never |
| `vendor` | A commercial source, read on your own paid key (a `byok` provider). | Yours | Never |
| `premium` | A source licensed to one machine or seat, such as a terminal (a `premium-local` provider). | Your licence | Never |

```python
>>> from pyeconomics import data
>>> from pyeconomics.data.catalog import Tier
>>> [tier.value for tier in Tier]
['originator', 'aggregator', 'vendor', 'premium']
>>> cpi = data.describe("us.prices.cpi")
>>> [(c.provider, c.tier.value, c.hosted_allowed) for c in cpi.candidates]
[('bls', 'originator', True), ('fred', 'aggregator', False)]
```

Two rules of `registry.validate()` hold the catalog to this. `tier-order`
refuses a concept whose candidates go back a tier: an aggregator listed after a
vendor, for example. `tier-class` refuses a candidate whose tier and provider
disagree: a `byok` provider's candidate is `vendor`, a `premium-local`
provider's is `premium`, and no other provider's is either.

No concept has a `premium` candidate yet. The tier keeps its place for the
Bloomberg provider, which is deferred
([issue #444](https://github.com/pyeconomics-dev/pyeconomics/issues/444)).

## When the resolver moves on

In library mode the resolver tries a concept's candidates in order and returns
the first answer. It passes over a candidate, and records why, when:

- its key is missing (`key_missing`) or the source refuses the key
  (`credential_refused`);
- its optional dependency is not installed (`extra_missing`);
- you asked for a vintage and the source keeps none, or none from that date
  (`vintage_unsupported`);
- your plan with a paid source does not allow the use (`licence_refused`);
- the `disabled_providers` setting turns the provider off (`disabled`);
- the source cannot be reached, holds a rate limit, has no such series, or
  sends an answer that is malformed or does not match the concept's definition.

`pyeconomics.data.resolver.REASONS` lists every reason with its meaning.

A missing key is the common case. With no key for FRED, a concept whose
originator answers is unaffected; with no key for a vendor, a concept that has
only that vendor says which variable to set, before any request is sent:

```python
>>> try:
...     data.get("us.equity.spy_adjusted_close")
... except data.CredentialError as error:
...     print("TIINGO_API_KEY" in str(error))
True
```

The resolver fails over only between sources of the same thing. Every candidate
of a concept delivers the concept's measure, unit, frequency and seasonal
adjustment, on the concept's timing, and the resolver checks each answer's
frequency, seasonal adjustment and unit before it accepts one. A series that
differs is never a fallback: it is another concept, or it is left out
([below](#where-each-need-can-come-from)).

## `strict`: no fallback

`strict` reads a concept's first candidate only. If that candidate cannot
answer, the request fails and names it; nothing else is tried. Use it when a
result must come from one named source or not at all.

| Surface | How |
|---------|-----|
| Python | `data.get("us.prices.cpi", strict=True)` |
| A bound model | `pyeconomics.bind(model, strict=True)`: every bound field reads its first candidate only |
| Command line | `pyeconomics data get us.prices.cpi --strict` |
| REST API | `GET /v1/series/us.prices.cpi?strict=true` (exactly `true` or `false`) |
| MCP | `get_series` with `"strict": true` |

```python
>>> import datetime as dt
>>> try:
...     data.get("us.unemployment.rate", as_of=dt.date(2020, 1, 31), strict=True)
... except data.DataError as error:
...     print(str(error).partition(":")[0])
us.unemployment.rate cannot be resolved strictly
```

That request asks for the data as published on a past date. The first
candidate, BLS, keeps no vintages, so without `strict` the resolver passes over
it for FRED's ALFRED archive; with `strict` it stops.

`provider=` narrows the candidates to one provider's before `strict` takes the
first, so the two together read one named source's candidate. `strict` changes
nothing for a provider series such as `fred:UNRATE`, which has no candidates to
fall back to.

A model bound with `strict` as of a past date judges vintages by each field's
first candidate alone. Where that candidate keeps none, the field reads the
latest data and its record says `revised_data`; a later candidate's archive is
not consulted.

## Hosted mode

Hosted mode resolves a concept's originator or refuses. It tries no `vendor` and
no `premium` candidate, whatever class the candidate's provider declares, and it
refuses each before any request is sent. `strict` therefore changes nothing on
the hosted site except the wording of a refusal. A series request that names a
paid provider there answers `licence-refused` (403) with the source's terms
page.

## The chain in the record

Every answer says what was tried. A `DataSource` record holds:

- `fallback_chain`: the provider ids tried, in order, ending with the one that
  answered. A chain of one means the first candidate answered.
- `warnings`: one code per candidate passed over, `skipped_<provider>_<reason>`,
  beside the data's own warnings such as `revised_data`.

`Resolved.skipped` gives the same candidates with a sentence each. A bound
model's manifest holds one record per bound field (`data_sources`), so a result
shows every tier tried for every input.

The chain holds provider ids and reasons, and nothing else: no key, no plan
name, no usage count, no host and no address. The one address a record carries
is the source's terms page.

Through MCP, the `llm_use` gate applies whatever tier answers. Data whose terms
forbid use with a language model never reaches a tool's answer, and data whose
terms are unclear needs the `allow_unclear_llm_use` setting.

## Vendor-only concepts

A vendor's series joins an existing concept only where its definition is
identical to the concept's. Where it differs, and is still worth a permanent
name, it becomes a concept of its own with that vendor as its one candidate. Two
exist:

| Concept | What it is |
|---------|------------|
| `us.equity.adjusted_close` | A US-listed security's daily close, adjusted for splits and dividends; takes a `symbol` parameter. |
| `us.equity.spy_adjusted_close` | The same for the SPDR S&P 500 ETF Trust: a proxy for the S&P 500's total return, not the index's own series. |

Both read Tiingo on your own key, are refused on the hosted site, and restate
their whole history when a later split or dividend re-scales it.

```python
>>> spy = data.describe("us.equity.spy_adjusted_close")
>>> [(c.provider, c.tier.value, c.hosted_allowed) for c in spy.candidates]
[('tiingo', 'vendor', False)]
```

## Where each need can come from

The table lists, for each kind of data, the free source read by default, what
your own key adds, what a terminal would add, and what the hosted site serves.
A source in code style is a concept or a `provider:series` you can ask for
today; "waits for" names the issue a source is deferred to.

| Need | Free default | Your own key | Premium-only (local) | Hosted site |
|------|--------------|--------------|----------------------|-------------|
| US CPI | `us.prices.cpi`, `us.inflation.cpi.yoy`: BLS | FRED, with ALFRED's vintages, as the same concepts' aggregator | Waits for #444 | BLS's snapshot, with BLS's notice |
| Treasury yield curve | `us.treasury.par_curve` and the per-tenor concepts: the Treasury; `us.treasury.gsw_curve`: the Federal Reserve | FRED's `DGS` series, as the per-tenor concepts' aggregator | Waits for #444 | The Treasury's and the Federal Reserve's snapshots |
| Corporate spreads | None: no provider serves a spread series yet | None | Waits for #444 | None |
| Company fundamentals | `sec_edgar:` company facts and frames | `eodhd:income_statement:<symbol>` and its other statements | Waits for #444 and #518 | None |
| Equity prices | `yfinance:prices:<symbol>` (your machine only, opt-in) | `us.equity.adjusted_close`: Tiingo; `eodhd:<symbol>`; `databento:<dataset>:<symbol>` | Waits for #444 | Your own data |
| S&P 500 total return | None licensable; `equity.shiller.us.monthly` as a monthly approximation | `us.equity.spy_adjusted_close`: Tiingo (a proxy) | Waits for #444 | Your own data |
| Options and implied volatility | `yfinance:options:<symbol>:calls` (your machine only, opt-in) | None | Waits for #444 | None |
| FX rates | `ecb:ECB/EXR/<key>`, the ECB's reference rates | `tiingo:fx:<pair>` | Waits for #444 | None |

The hosted site serves a series only from its daily snapshot, which holds the
catalog's concepts and nothing else. A need with no free concept (corporate
spreads, fundamentals, options, FX) is therefore not served there, even where a
free provider series exists for your own machine
([issue #535](https://github.com/pyeconomics-dev/pyeconomics/issues/535)).

The vendors the plan named and no provider serves are each deferred to an
issue: Massive (#495), Twelve Data (#496), Finnhub (#503), Alpha Vantage
(#504), Financial Modeling Prep (#509), FactSet (#516), LSEG Workspace (#517),
WRDS (#518), Interactive Brokers (#519), Trading Economics (#520), Macrobond
(#521) and Morningstar Direct (#522). Alpaca's review is carried to a later
step.

A command of your own OpenBB (`openbb:<provider>:<command>`) is a provider series
and never a candidate: what answers it depends on the OpenBB extensions you
installed, so it cannot promise a concept's definition. [OpenBB](openbb.md) says
how to read one.

Each vendor pyeconomics reads has a guide to its key, plans and terms: see
[Premium data](premium/index.md).

## The definition checklist

Each candidate below was compared with its concept on five points: the measure,
the unit, the frequency, the seasonal adjustment and the timing (which moment a
value is of, and when it is fixed). The page named is the source's own, read on
2026-12-23. A candidate joins a concept only when all five match.

### US CPI

`us.prices.cpi` is the consumer price index for all urban consumers, all items,
US city average: an index, monthly, seasonally adjusted. `us.inflation.cpi.yoy`
is the twelve-month change in the same index, not seasonally adjusted.

| Candidate | Defined by | Measure | Unit | Frequency | Seasonal adjustment | Timing | Outcome |
|-----------|-----------|---------|------|-----------|---------------------|--------|---------|
| `bls:CUSR0000SA0` | [BLS series id formats](https://www.bls.gov/help/hlpforma.htm) | match | match | match | match | match | Originator of `us.prices.cpi` |
| `fred:CPIAUCSL` | [FRED's series page](https://fred.stlouisfed.org/series/CPIAUCSL): "Index 1982-1984=100, Seasonally Adjusted", monthly, source BLS | match | match | match | match | match | Aggregator of `us.prices.cpi` |
| `bls:CUUR0000SA0` | [BLS series id formats](https://www.bls.gov/help/hlpforma.htm) | match | match | match | match | match | Originator of `us.inflation.cpi.yoy`, through `yoy` |
| `fred:CPIAUCNS` | [FRED's series page](https://fred.stlouisfed.org/series/CPIAUCNS): "Index 1982-1984=100, Not Seasonally Adjusted", monthly, source BLS | match | match | match | match | match | Aggregator of `us.inflation.cpi.yoy`, through `yoy` |

No shipped vendor sells this series, so neither concept has a `vendor`
candidate. Bloomberg's `CPURNSA Index` waits for #444.

### Treasury yield curve

`us.treasury.par_curve` is the Treasury's daily par yield curve, and
`us.treasury.nominal_10y`, `us.treasury.nominal_3m` and `us.treasury.real_10y`
are single tenors read from it: rates, each business day, not seasonally
adjusted.

| Candidate | Defined by | Measure | Unit | Frequency | Seasonal adjustment | Timing | Outcome |
|-----------|-----------|---------|------|-----------|---------------------|--------|---------|
| `treasury:par_nominal`, `treasury:par_real` | [The Treasury's yield curve methodology](https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology): a par curve from bid-side quotations "at or near 3:30 PM each trading day" | match | match | match | match | match | Originator of every concept in the row |
| `fred:DGS10`, `fred:DGS3MO`, `fred:DFII10` | [FRED's series page](https://fred.stlouisfed.org/series/DGS10) (release H.15) and [the H.15 release](https://www.federalreserve.gov/releases/h15/), whose constant-maturity yields are "interpolated by the U.S. Treasury from the daily yield curve" | match | match | match | match | match | Aggregator of its tenor's concept; ALFRED keeps no vintages of these daily series |

A table concept takes one table, so `us.treasury.par_curve` has the Treasury
alone. `us.treasury.gsw_curve` is the Federal Reserve's fitted zero curve, a
different measure and a concept of its own. Bloomberg's `USGG` yields wait for
#444.

### Corporate spreads

The catalog has no concept for a corporate spread, and no provider serves the
Gilchrist-Zakrajšek spread or the excess bond premium, so there is no candidate
to check. Bloomberg's option-adjusted spread indices wait for #444.

### Company fundamentals

The catalog has no concept for a company's statements. SEC EDGAR's company
facts and frames are read as provider series.

| Candidate | Defined by | Outcome |
|-----------|-----------|---------|
| `eodhd:income_statement:<symbol>` and EODHD's other statements | [EODHD's fundamentals API](https://eodhd.com/financial-apis/stock-etfs-fundamental-data-feeds) | Left out. Measure: mismatch. The page lists each statement's line items under EODHD's own field names, names no reporting taxonomy, and does not say whether a figure is as reported or restated, so no line item can be held equal to a filing's. Read the statements as provider series. |

Financial Modeling Prep waits for #509, WRDS Compustat for #518 and Bloomberg
for #444.

### Equity prices

The free source is yfinance's `Close`, the day's closing price adjusted for
splits and not for dividends, read on your own machine after an explicit
opt-in, under Yahoo's terms for personal use. No concept holds it, and no vendor
column below matches it.

| Candidate | Defined by | Measure | Unit | Frequency | Seasonal adjustment | Timing | Outcome |
|-----------|-----------|---------|------|-----------|---------------------|--------|---------|
| `tiingo:<symbol>`, column `adj_close` | [Tiingo's end-of-day documentation](https://www.tiingo.com/documentation/end-of-day): adjusted for splits and dividends by the method of the Center for Research in Security Prices | mismatch (yfinance's `Close` leaves dividends out) | match | match | match | match | Its own concept: `us.equity.adjusted_close`, vendor-only |
| `tiingo:<symbol>`, column `close` | The same page: "the closing price for the asset on the given date" | mismatch (no split adjustment) | match | match | match | match | Left out: a raw close breaks at every split. Read it as a provider series. |
| `eodhd:<symbol>`, column `adj_close` | [EODHD's end-of-day API](https://eodhd.com/financial-apis/api-for-historical-data-and-volumes) | mismatch | match | match | match | mismatch | Left out. The page says the close is adjusted "for both splits and dividends" and names no method, and that EODHD does not use the exchanges' own feeds, so it is no fallback for Tiingo's series. Read it as a provider series. |
| `databento:<dataset>:<symbol>` | [Databento's OHLCV schema](https://databento.com/docs/schemas-and-data-formats/ohlcv): daily bars are "based on UTC dates" and "may differ from official settlement prices and volumes published by the venue" | mismatch | match | match | match | mismatch | Left out. A bar is one dataset's trades over a UTC day, with no adjustment: not a session's close. Read it as a provider series. |

Massive waits for #495, Alpaca's review is carried to a later step and
Bloomberg's `PX_LAST` waits for #444.

### S&P 500 total return

No free source may license the index's total return series. Shiller's monthly
data approximates it from prices and dividends.

| Candidate | Defined by | Outcome |
|-----------|-----------|---------|
| `tiingo:SPY`, column `adj_close` | [Tiingo's end-of-day documentation](https://www.tiingo.com/documentation/end-of-day) | Its own concept: `us.equity.spy_adjusted_close`, vendor-only. Measure: mismatch with the index's total return. It is a fund's return, short of the index's by the fund's expenses and different by its tracking and by when it pays out dividends. Unit, frequency, seasonal adjustment and timing are the fund's own. |

Bloomberg's `SPXT Index` waits for #444.

### Options and implied volatility

The catalog has no options concept, and no shipped vendor serves option chains
or implied volatility: Databento's provider reads daily bars only, Massive waits
for #495 and Interactive Brokers for #519. Nothing was added. Bloomberg's option
fields wait for #444.

### FX rates

The catalog has no FX concept. The ECB's
[euro reference rates](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html)
are read as provider series: one rate a working day, from a procedure that
"normally takes place around 14:10 CET".

| Candidate | Defined by | Outcome |
|-----------|-----------|---------|
| `tiingo:fx:<pair>` | [Tiingo's FX documentation](https://www.tiingo.com/documentation/forex) | Left out. Timing: mismatch. The page states neither the hour a daily bar closes nor the side of the quote, and its history changes dataset on 2026-12-07, so it cannot be held equal to a rate fixed at a stated time. Read it as a provider series. |

Massive waits for #495 and Bloomberg's `EURUSD Curncy` for #444.

## The owner's check

Each new vendor candidate was read once on the maintainer's own machine, with
their own key, through the concept: `scripts/byok_smoke.py <provider> --concept
<id>`. The check prints counts, column names and warning codes and keeps no
value, and its outcome is recorded here as pass or fail.

| Concept | Candidate | Checked | Outcome |
|---------|-----------|---------|---------|
| `us.equity.adjusted_close` (`symbol=IBM`) | `tiingo` | 2026-12-23 | Pass |
| `us.equity.spy_adjusted_close` | `tiingo` | 2026-12-23 | Pass |
