# Nasdaq Data Link

[Nasdaq Data Link](https://data.nasdaq.com) serves many publishers' tables under
one key. Some, such as Sharadar's fundamentals and prices, need a subscription to
that publisher.

## At a glance

| Fact | Nasdaq Data Link |
|------|------------------|
| Provider id | `nasdaq_data_link` |
| Licence class | `byok` |
| Language-model use (`llm_use`) | `unclear` |
| Storage | never written to disk, whatever `cache_licensed` says |
| Live data in a model | under `standard`, `premium` |
| Key | `NASDAQ_DATA_LINK_API_KEY` |
| Extra | none |
| Concepts | none: ask for its series by id |
| Terms | [terms page](https://data.nasdaq.com/terms), read on 2026-12-22 |
| Attribution | Source: Nasdaq Data Link (data.nasdaq.com). |

## What it covers

An id is the publisher and the table, then the filters that pick the rows:

| Ask for | You get |
|---------|---------|
| `nasdaq_data_link:SHARADAR/SF1:ticker=AAPL:dimension=MRY` | One company's annual fundamentals |
| `nasdaq_data_link:SHARADAR/SEP:ticker=AAPL:date.gte=2025-01-01` | One share's daily prices from a date on |

A filter is `<column>=<value>`, or `<column>.gt=`, `.gte=`, `.lt=` or `.lte=` for
a range. `describe` lists a table's columns and which of them take a filter.

The answer is a table by date holding the numeric columns under their own names;
its notes name the columns left out. The filters must leave **one row for each
date** and at most 10,000 rows. A wider question is refused, and the message says
what to narrow. No concept reads this source.

The time-series API, bulk exports and streaming are not read.

## Install and set the key

There is nothing to install for Nasdaq Data Link itself. Your key is on
[your account profile](https://data.nasdaq.com/account/profile). Store it in the
OS keyring, which asks for it without showing it:

```text
pip install "pyeconomics[keyring]"
pyeconomics keys set nasdaq_data_link
```

The `NASDAQ_DATA_LINK_API_KEY` variable, which Nasdaq's own client reads, works
too, as do the other places in the [keys guide](../keys.md) and the
{doc}`local app's </how-to/local-app>` settings page. To use a key for one block
of code and store it nowhere, read it from a prompt:

```pycon
>>> from getpass import getpass
>>> from pyeconomics import data
>>> from pyeconomics.data import Secret, session_key
>>> key = Secret("nasdaq_data_link", getpass("Nasdaq Data Link key: "))
>>> with session_key("nasdaq_data_link", key):
...     table = data.get("nasdaq_data_link:SHARADAR/SF1:ticker=AAPL:dimension=MRY")
```

## Plans

| Plan | Limits | Storage (`cache_licensed`) | Model bindings |
|------|--------|----------------------------|----------------|
| `standard` | 200/min, 50,000/day | no | yes |
| `premium` | 500/min, 720,000/day | no | yes |

`standard` is the default, for a key with no premium table. If you subscribe to
one, say so in `pyeconomics.toml`:

```toml
[plans]
nasdaq_data_link = "premium"
```

## Usage and limits

The usage ledger on your machine counts each request. One that brings you to 80%
of the day's limit warns `quota_near`; one past it warns `quota_exceeded` and
still goes. `pyeconomics data usage nasdaq_data_link` prints the counts. Because
nothing is cached, asking twice costs two rounds of requests.

Nasdaq answers a key it does not recognise as if it were over its speed limit,
and gives a disabled account the same answer. pyeconomics reports both as a
refused key, not as a limit to wait out.

## The terms that bind you

> This data stays on the subscriber's machine. Nasdaq Data License Terms and
> Conditions: use is "for internal business purposes only unless otherwise
> detailed in the applicable Service Order" (§1.1); no redistribution,
> "incorporation in a database" included (§1.4(b)); no use "in any
> software-as-a-service (SaaS), cloud-based, distributed, or other technology
> platform or service that is not under the Client's exclusive ownership and
> control" (§1.4(e)). Nasdaq Data Artificial Intelligence Policy: "Use of
> Information with AI may require additional licensing." Each publisher's own
> terms apply as well (§1.3).

- **Where you may run it.** On systems you alone own and control. A hosted
  notebook service is outside the terms.
- **Display and sharing.** Do not pass the data on. What you derive from it is
  for internal use too.
- **Storage.** pyeconomics keeps this source in memory only and offers no setting
  to change that. A file you export is your own copy, under the same terms, and
  must be deleted when the subscription ends.
- **Language models.** Nasdaq's policy allows some uses on conditions you must
  meet, and prohibits open-environment AI models. pyeconomics records `unclear`:
  read the policy before you turn `allow_unclear_llm_use` on.

## What never leaves your machine

- Your key goes only to `data.nasdaq.com`, in a header, over HTTPS. It is never
  in a result, a log or an export.
- pyeconomics sends the data and the usage counts nowhere. The data is held in
  your process's memory, unless you export it.
- Nasdaq sees what you ask it for: the table, the filters and the dates.

The provider's [reference page](../../reference/providers/nasdaq_data_link.md) is
generated from its metadata.
