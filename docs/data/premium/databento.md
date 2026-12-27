# Databento

[Databento](https://databento.com) sells market data from the venues' own feeds.
pyeconomics reads its daily bars.

```{warning}
Databento bills your account for what each time-series request sends, so a fetch
costs money. A daily bar is small: a year of one symbol is a few kilobytes.
```

## At a glance

| Fact | Databento |
|------|-----------|
| Provider id | `databento` |
| Licence class | `byok` |
| Language-model use (`llm_use`) | `unclear` |
| Storage | only with `cache_licensed` on, under `usage_based`, `standard`, `plus`, `unlimited` |
| Live data in a model | under `usage_based`, `standard`, `plus`, `unlimited` |
| Key | `DATABENTO_API_KEY` |
| Extra | none |
| Concepts | none: ask for its series by id |
| Terms | [terms page](https://databento.com/legal/user-agreement), read on 2026-12-22 |
| Attribution | Data Provided by Databento (databento.com). |

## What it covers

An id is Databento's dataset code, then the venue's symbol:

| Ask for | You get |
|---------|---------|
| `databento:XNAS.ITCH:AAPL` | A share's daily bars from Nasdaq's feed |
| `databento:GLBX.MDP3:ESZ5` | One futures contract's daily bars from CME Globex |
| `databento:GLBX.MDP3:ES.c.0:continuous` | The front contract by calendar roll |

Know what a bar is before you use one:

- **It is a UTC day**, not an exchange's session. A US share's late trading can
  fall on the next date, so a Saturday can have a bar.
- **It is one dataset's trades.** The close is no official closing or settlement
  price.
- **Nothing is adjusted** for a split, a dividend or a futures roll.
- **A day with no trade has no bar.**

That is why no concept reads Databento: its bar is no substitute for an
exchange's close ([the fallback policy](../fallback.md)). Intraday bars, trades,
quotes, order books and live data are not read.

## Install and set the key

There is nothing to install for Databento itself: pyeconomics uses its HTTPS API,
not its client. Your key is on
[your API keys page](https://databento.com/portal/keys). Store it in the OS
keyring, which asks for it without showing it:

```text
pip install "pyeconomics[keyring]"
pyeconomics keys set databento
```

The `DATABENTO_API_KEY` variable, which Databento's own client reads, works too,
as do the other places in the [keys guide](../keys.md) and the
{doc}`local app's </how-to/local-app>` settings page. To use a key for one block
of code and store it nowhere, read it from a prompt:

```pycon
>>> import datetime as dt
>>> from getpass import getpass
>>> from pyeconomics import data
>>> from pyeconomics.data import Secret, session_key
>>> with session_key("databento", Secret("databento", getpass("Databento key: "))):
...     bars = data.get("databento:XNAS.ITCH:AAPL", start=dt.date(2026, 11, 2))
```

Give a `start`. Without one you ask, and pay, for all the history your key may
read.

```{referral} databento
```

## Plans

| Plan | Limits | Storage (`cache_licensed`) | Model bindings |
|------|--------|----------------------------|----------------|
| `usage_based` | none declared | yes | yes |
| `standard` | none declared | yes | yes |
| `plus` | none declared | yes | yes |
| `unlimited` | none declared | yes | yes |

`usage_based` is the default. One agreement and one set of rate limits cover all
four, so naming yours only labels your usage counts:

```toml
[plans]
databento = "standard"
```

## Usage and limits

The usage ledger on your machine counts requests, not money, and no plan has a
request quota, so **pyeconomics never warns you about cost**. Your Databento
account shows what you have spent. `pyeconomics data usage databento` prints the
counts.

Requests are paced to 20 a second. A fetch asks for the dataset's range, then the
bars, then checks the symbol if no bar came back. Only the bars are billed.

## The terms that bind you

> Databento User Agreement (§1.5(e)): "Customer agrees to limit all use of
> Third-Party Data by itself and its Authorized Users to internal Customer
> purposes and not to engage in any Redistribution of Third-Party Data". When the
> account ends (§9.3), "Customer may no longer download, access, or use any
> Third-Party Data": delete what was kept. Databento bills the account for what
> each time-series request sends.

- **Display and sharing.** Internal use only. Passing on the data, or something
  derived from it, needs the venue's agreement as well as Databento's.
- **Storage.** The agreement has no clause against it, so `cache_licensed` can
  keep the bars, which saves paying twice for the same request.
- **When you close the account, every use ends**, stored copies included. Run
  `pyeconomics cache clear --provider databento` and delete your exports.
- **Language models.** The agreement does not mention them, but sending data to a
  model another company runs may count as passing it on. pyeconomics records
  `unclear`.

## What never leaves your machine

- Your key goes only to `hist.databento.com`, in a header, over HTTPS. It is never
  in a result, a log, an export or the cache.
- pyeconomics sends the bars, the usage counts and the cache nowhere. They stay on
  your machine unless you move them.
- Databento sees what you ask it for: the datasets, the symbols and the dates.

The provider's [reference page](../../reference/providers/databento.md) is
generated from its metadata.
