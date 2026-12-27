# EODHD

[EODHD](https://eodhd.com) sells end-of-day prices for exchanges around the
world, corporate actions, and company financial statements. It has a small free
tier.

## At a glance

| Fact | EODHD |
|------|-------|
| Provider id | `eodhd` |
| Licence class | `byok` |
| Language-model use (`llm_use`) | `unclear` |
| Storage | only with `cache_licensed` on, under `free`, `subscription`, `enterprise` |
| Live data in a model | under `free`, `subscription`, `enterprise` |
| Key | `EODHD_API_KEY` |
| Extra | none |
| Concepts | none: ask for its series by id |
| Terms | [terms page](https://eodhd.com/financial-apis/terms-conditions), read on 2026-12-22 |
| Attribution | Source: EODHD (eodhd.com). |

## What it covers

A symbol is EODHD's own, `<CODE>.<EXCHANGE>`: `AAPL.US`, `BP.LSE`.

| Ask for | You get |
|---------|---------|
| `eodhd:AAPL.US` | Daily bars: open, high, low, close and volume, and `adj_close`, adjusted for splits and dividends |
| `eodhd:dividends:AAPL.US` | Dividends per share by ex-dividend date |
| `eodhd:splits:AAPL.US` | Splits by ex-split date |
| `eodhd:income_statement:AAPL.US` | Annual income statements by fiscal period end; `balance_sheet:` and `cash_flow:` give the others |
| `eodhd:income_statement:AAPL.US:quarterly` | The same, by quarter |

A statement keeps EODHD's own line-item names, with the reporting currency as
each amount's unit. EODHD does not say whether its figures are as first reported
or restated, and the table's notes say so.

No concept reads EODHD. Its documentation names no adjustment method for its
adjusted close, so that cannot stand in for Tiingo's;
[the fallback policy](../fallback.md) has the comparison.

Intraday bars, live quotes and the bulk endpoints are not read.

## Install and set the key

There is nothing to install for EODHD itself.
[Sign up at EODHD](https://eodhd.com/register) for a token, then store it in the
OS keyring, which asks for it without showing it:

```text
pip install "pyeconomics[keyring]"
pyeconomics keys set eodhd
```

The `EODHD_API_KEY` variable works too, as do the other places in the
[keys guide](../keys.md) and the {doc}`local app's </how-to/local-app>` settings
page. To use a key for one block of code and store it nowhere, read it from a
prompt:

```pycon
>>> from getpass import getpass
>>> from pyeconomics import data
>>> from pyeconomics.data import Secret, session_key
>>> with session_key("eodhd", Secret("eodhd", getpass("EODHD token: "))):
...     prices = data.get("eodhd:AAPL.US")
```

```{referral} eodhd
```

## Plans

| Plan | Limits | Storage (`cache_licensed`) | Model bindings |
|------|--------|----------------------------|----------------|
| `free` | 20/min, 20/day | yes | yes |
| `subscription` | 1,000/min, 100,000/day | yes | yes |
| `enterprise` | 1,000/min | yes | yes |

`free` is the default, and EODHD gives it the past year of data only.
`subscription` stands for every paid personal or commercial package. Name yours
in `pyeconomics.toml`:

```toml
[plans]
eodhd = "subscription"
```

## Usage and limits

The usage ledger on your machine counts each request. One that brings you to 80%
of the day's limit warns `quota_near`; one past it warns `quota_exceeded` and
still goes. `pyeconomics data usage eodhd` prints the counts.

**EODHD's own count runs ahead of the ledger's for statements.** A price,
dividend, split or search request costs one of EODHD's calls, and a statement
request costs ten. On the free tier that is two statements a day. When the day's
calls are spent, EODHD refuses until midnight GMT.

## The terms that bind you

> EODHD Terms & Conditions: "Non-Professional Users are permitted to store,
> manipulate, and analyze the data for private, non-commercial purposes. However,
> they are prohibited from: [...] Selling, reselling, retransmitting,
> redistributing, displaying, or granting access to the Information or Services,
> whether in its original or repackaged form." Use as part of a business activity
> needs one of EODHD's commercial plans.

- **Business use.** pyeconomics cannot tell a personal package from a commercial
  one: both are `subscription` here. If you use the data for work, check that you
  hold a commercial plan.
- **Display and sharing.** On a personal plan, do not show the data to others,
  raw or repackaged. A commercial internal-use plan keeps it inside one company.
- **Storage.** Allowed for your own use. pyeconomics still keeps nothing on disk
  until you turn `cache_licensed` on.
- **Language models.** The terms say nothing about them, so pyeconomics records
  `unclear`.

## What never leaves your machine

- Your token goes only to `eodhd.com`, over HTTPS. EODHD accepts it only in the
  request's address, so pyeconomics scrubs it from every message and log line it
  writes. A proxy that decrypts HTTPS, as some offices run, could still log it.
- pyeconomics sends the data, the usage counts and the cache nowhere. They stay on
  your machine unless you move them.
- EODHD sees what you ask it for: the symbols and the dates.

The provider's [reference page](../../reference/providers/eodhd.md) is generated
from its metadata.
