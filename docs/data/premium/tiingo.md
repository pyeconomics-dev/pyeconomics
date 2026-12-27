# Tiingo

[Tiingo](https://www.tiingo.com) sells daily prices for US equities, ETFs and
mutual funds, with FX and crypto beside them. It has a free tier.

## At a glance

| Fact | Tiingo |
|------|--------|
| Provider id | `tiingo` |
| Licence class | `byok` |
| Language-model use (`llm_use`) | `unclear` |
| Storage | only with `cache_licensed` on, under `power`, `power_commercial` |
| Live data in a model | under `power`, `power_commercial` |
| Key | `TIINGO_API_KEY` |
| Extra | none |
| Concepts | `us.equity.adjusted_close`, `us.equity.spy_adjusted_close` |
| Terms | [terms page](https://app.tiingo.com/tos/), read on 2026-12-21 |
| Attribution | Data sourced by Tiingo (www.tiingo.com). |

## What it covers

| Ask for | You get |
|---------|---------|
| `tiingo:AAPL` | Daily bars: open, high, low, close, volume and `adj_close`, the close adjusted for splits and dividends |
| `tiingo:fx:eurusd` | A currency pair's daily close |
| `tiingo:crypto:btcusd` | A crypto pair's daily close |
| `tiingo:fundamentals:AAPL` | Daily valuation ratios. Needs Tiingo's Fundamental Data add-on |

Two concepts read `adj_close`: `us.equity.adjusted_close`, which takes a
`symbol`, and `us.equity.spy_adjusted_close`, a stand-in for the S&P 500's total
return. Both have Tiingo as their only source. A later split or dividend
re-scales the whole adjusted history, so the same dates can answer differently
next month.

Intraday bars and streaming are not read.

## Install and set the key

There is nothing to install for Tiingo itself. Your token is on
[Tiingo's token page](https://www.tiingo.com/account/api/token). Store it in the
OS keyring, which asks for it without showing it:

```text
pip install "pyeconomics[keyring]"
pyeconomics keys set tiingo
```

The `TIINGO_API_KEY` variable works too, as do the other places in the
[keys guide](../keys.md) and the {doc}`local app's </how-to/local-app>` settings
page. To use a key for one block of code and store it nowhere, read it from a
prompt:

```pycon
>>> from getpass import getpass
>>> from pyeconomics import data
>>> from pyeconomics.data import Secret, session_key
>>> with session_key("tiingo", Secret("tiingo", getpass("Tiingo token: "))):
...     prices = data.get("us.equity.spy_adjusted_close")
```

```{referral} tiingo
```

## Plans

| Plan | Limits | Storage (`cache_licensed`) | Model bindings |
|------|--------|----------------------------|----------------|
| `starter` | 50/hr, 1,000/day, 500 symbols/month | no | no |
| `power` | 10,000/hr, 100,000/day | yes | yes |
| `power_commercial` | 20,000/hr, 150,000/day | yes | yes |

`starter` is the free tier and the default. Name the plan you pay for in
`pyeconomics.toml`:

```toml
[plans]
tiingo = "power"
```

Under `starter`, a model's live data from Tiingo is refused, because Tiingo's
terms leave predictive, statistical and econometric model use out of that plan.

## Usage and limits

Tiingo's developer terms forbid counting your usage without your consent. So
pyeconomics keeps no count for Tiingo, and gives no quota warning, until you turn
`track_usage` on. With it on, the usage ledger on your machine counts calls and
unique symbols; a call that brings you to 80% of a limit warns `quota_near`, and
one past it warns `quota_exceeded` and still goes. `pyeconomics data usage
tiingo` prints the counts.

With or without counting, requests are paced to your plan's hourly limit.

## The terms that bind you

> Tiingo Terms of Use (§7.3): "All data via the API is for internal consumption
> only." Tiingo Developer Program (§5.1.4): "Tiingo does not endorse your
> software, library, or software created by you or your organization."

- **Display and sharing.** Internal consumption only: do not publish the data or
  pass it on. Keep the attribution with it.
- **Storage.** The free and trial plans allow no persistent storage. A paid plan
  allows it while it is active, and the data must be deleted when you cancel or
  downgrade: run `pyeconomics cache clear --provider tiingo`, and delete any file
  you exported.
- **Language models.** Tiingo allows its data in an AI tool call only to a
  provider it approves, under zero-retention or no-training terms. pyeconomics
  cannot check that for you, so it records `unclear`.

## What never leaves your machine

- Your token goes only to `api.tiingo.com`, in a header, over HTTPS. It is never
  in a result, a log, an export or the cache.
- pyeconomics sends the prices, the usage counts and the cache nowhere. They stay
  on your machine unless you move them.
- Tiingo sees what you ask it for: the symbols and the dates.

The provider's [reference page](../../reference/providers/tiingo.md) is generated
from its metadata.
