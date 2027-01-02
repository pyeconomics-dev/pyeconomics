# Changelog

All notable changes to pyeconomics 1.0 and later are documented in this file.

The format is based on [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/),
and versions follow [PEP 440](https://peps.python.org/pep-0440/) with
[Semantic Versioning](https://semver.org/spec/v2.0.0.html) meaning (ADR-0003).
Pre-releases of 1.0.0 carry no stability promise. Deprecations are listed under
"Deprecated" at least one minor release before their removal.

The 0.2.x history (0.1.0 to 0.2.6) is in the
[0.2.x changelog on `legacy/0.2.x`](https://github.com/pyeconomics-dev/pyeconomics/blob/legacy/0.2.x/markdown/CHANGELOG.md).

## [Unreleased]

### Changed

- The website and the local app are drawn from one design system (ROADMAP 7.6
  item 4; ADR-0015 decisions 1, 3, 9 and 11; website review findings 31 and
  33). Every field, select, choice and button answers over at least 44 by 44
  CSS pixels and every other target over 24, with one focus outline at 3:1 in
  both themes; a label, what a field means, a value and an id are each set in a
  type of their own, and a run's outputs stand on an answer's ground with their
  values in lining figures of one width. Each page takes one of three layouts
  (Library, Workbench, Field Guide), which sets its spacing. The phone menu is
  the browser's own popover: Escape or a press outside closes it and focus
  returns to its button. The local app's key settings page is drawn from the
  same parts; what it does is unchanged. No output, address or request changes.

### Fixed

- A page no longer moves when its text font arrives after its first paint in two
  cases that did (issues #359 and #409). The reading measure was 68 `ch`, the
  width of whichever font was drawn, and the fallback face's zero is 13% wider
  than Literata's: a paragraph the measure bound was set again when the font
  arrived, which moved a model's page by 0.22 to 0.32 of a screen in a window
  820 pixels wide. The measure is the same 68 characters, now fixed. And the
  trail from the home page is one line in any font: on a phone it had wrapped in
  the fallback face only, and moved the bond-pricing page up a line (0.25).
- Code is drawn as the characters written. A code box no longer joins `<<`, or
  any other pair, into one glyph where the system's code font has ligatures
  (issue #565).

## [1.1.0] - 2027-01-01

Premium data (Phase 6): paid sources read with your own key, on your own
machine, beside the free ones, with the data platform's fixes since 1.0.0.
Phase 7's work since 1.0.0 is under its own heading at the end. Upgrade notes
are in the release notes: `docs/releases/1.1.0.md`.

### Added

- The released-id ledger records the ids this release makes permanent: the
  providers `databento`, `eodhd`, `nasdaq_data_link`, `openbb` and `tiingo`, and
  the concepts `us.equity.adjusted_close` and `us.equity.spy_adjusted_close`.
  Public API inventory: `sha256:c9cd628ffddebf74`.
- The premium data guides (ROADMAP 6.6, ADR-0014 decision 19;
  `docs/data/premium/`): one for each paid vendor (Tiingo, EODHD, Nasdaq Data
  Link, Databento), covering what it answers, its key, its plans and limits, the
  terms that bind you and what never leaves your machine, with the OpenBB page
  beside them. Their capability matrix lists every provider's class,
  capabilities, credential, extra, platforms, plans, limits, `llm_use`, cache
  policy and terms, written from the providers' metadata at each build. Referral
  links have one file, `docs/data/referrals.toml`, which ships switched off: no
  page shows one, and the documentation build fails on one without its label.
- The OpenBB bridge (ROADMAP 6.4, ADR-0014 decision 18; `docs/data/openbb.md`),
  in both directions and never as a hard dependency. Public API inventory:
  `sha256:8348a3483a8d15e7`.
  - The `openbb` provider reads one command of the user's own OpenBB as a table
    by date (`openbb:federal_reserve:federal_reserve.ny.sofr`,
    `openbb:famafrench:famafrench.factors:frequency=annual`). Each series takes
    the licence class, `llm_use`, attribution and notice of the source behind it
    from a declared table; a source the table lacks is `byok` and `unclear`.
    Nothing read through it is written to disk, no concept has it as a
    candidate, and hosted mode refuses it before any command runs. OpenBB opens
    every connection and holds every credential: pyeconomics reads neither its
    credentials nor its settings file, quotes nothing its errors say, and takes
    out of the environment what importing OpenBB adds to it.
  - The `openbb` extra installs `openbb-core` 2.x (Apache-2.0) and nothing under
    a GNU licence, which a test holds from `uv.lock`; it stays out of `[all]`.
    Many of OpenBB's own source extensions are AGPL-3.0-only: installing one is
    the user's own choice, and pyeconomics depends on none.
  - pyeconomics registers itself with OpenBB (the `openbb_core_extension` entry
    point `pyeconomics`), so `obb.pyeconomics.models`, `describe` and `run` list,
    describe and run any registered model on the caller's own inputs and return
    its canonical result. Beside an `openbb-core` of another major version it
    adds no command and warns, so OpenBB still starts. Importing pyeconomics
    loads none of it.
  - `registry.validate()` lets a `byok` provider reached through a session
    declare no key, for a client that holds the user's credential itself.
- The fallback policy (ROADMAP 6.5, ADR-0014 decision 16;
  `docs/data/fallback.md`). A concept's candidates now run in four tiers:
  `originator`, `aggregator`, the new `vendor` (`Tier.VENDOR`: a commercial
  source on the user's own paid key) and `premium`. In library mode a
  candidate whose key is missing is passed over for the next tier, and every
  source record's `fallback_chain` and `skipped_<provider>_<reason>` codes say
  what was tried; they hold provider ids and reasons only. Hosted mode tries no
  `vendor` or `premium` candidate. `registry.validate()` gains two rules:
  `tier-order` (a concept's candidates never go back a tier) and `tier-class`
  (a `byok` provider's candidate is `vendor`, a `premium-local` provider's is
  `premium`, and no other provider's is either).
- `strict`, which reads a concept's first candidate only and never falls back,
  is a series option on every surface: `pyeconomics data get --strict`,
  `GET /v1/series/{target}?strict=true` (exactly `true` or `false`), a boolean
  in MCP's `get_series`, and `strict=` on `pyeconomics.bind` and `bind_model`,
  which pass it to every bound field. A strict bind as of a past date judges
  vintages by each field's first candidate alone and labels revised data.
  Public API inventory: `sha256:2181b07c76bd6322`.
- Two vendor-only concepts, each read from Tiingo on the user's own key and
  refused in hosted mode: `us.equity.adjusted_close` (a US-listed security's
  daily close adjusted for splits and dividends, with a `symbol` parameter)
  and `us.equity.spy_adjusted_close` (the same for the SPDR S&P 500 ETF Trust,
  a proxy for the S&P 500's total return). The fallback page records, for
  each row of the roadmap's table, each candidate's definition check and why
  EODHD's, Databento's and Tiingo's other series stay provider series. No
  `premium` candidate exists: Bloomberg is deferred (issue #444).
- `scripts/byok_smoke.py <provider> --concept <id> [--param name=value]` reads
  a concept through one paid provider and prints counts, column names and
  warning codes only.
- Databento BYOK provider (`databento`, ADR-0014 decisions 1 to 9 and its
  batch 2): daily bars (`ohlcv-1d`) for one symbol of one dataset as a `Table`
  of open, high, low, close and volume (`XNAS.ITCH:AAPL`, or a continuous
  contract as `GLBX.MDP3:ES.c.0:continuous`), and `describe`, over
  Databento's historical HTTPS API with no client library. A bar is one UTC
  day of the dataset's own trades, dated by that day: it is not an exchange
  session's bar and holds no official close or settlement price (the
  `bar_basis` and `price_basis` notes). A fetch asks the dataset's range under
  the key first, keeps the window inside it, and asks Databento's symbology
  whether a symbol with no bar exists, so a window with no trade is an empty
  table and only an unknown symbol is `SeriesNotFoundError`. The key
  (`DATABENTO_API_KEY`) travels as the user name of HTTP Basic authentication.
  Declares the `usage_based`, `standard`, `plus` and `unlimited` plans,
  `llm_use=unclear` (User Agreement section 1.5(e)) and storage only under
  `cache_licensed`; synthetic cassettes; refused in hosted mode. Databento
  bills its account for what a time-series request sends. Interactive
  Brokers, Trading Economics, FactSet, LSEG Workspace, WRDS, Macrobond and
  Morningstar Direct are deferred, each to its own issue. Public API
  inventory: `sha256:2fa5797d7c50e7e6`.
- `Authentication.key(..., scheme="Basic")` sends a key as the user name of
  RFC 7617 Basic authentication with no password; the transport registers the
  encoded token with redaction. `Request(form=True)` sends a `POST` body as an
  HTML form (`application/x-www-form-urlencoded`): a flat mapping of plain
  names to text.
- EODHD BYOK provider (`eodhd`, ADR-0014 decisions 1 to 9): end-of-day bars
  (`Table`, daily, weekly or monthly, with the adjustment note), dividends and
  splits as tables, and the income statement, balance sheet and cash flow as
  tables by fiscal period end under EODHD's own line-item names, with
  `period:`, `basis:` and `reporting_currency:` notes
  (`income_statement:AAPL.US:quarterly`); `describe` and symbol `search`. The
  key (`EODHD_API_KEY`) travels as the `api_token` query parameter, which the
  redaction layer and the cassette scan now scrub. Declares the `free`,
  `subscription` and `enterprise` plans and `llm_use=unclear`; HTTP 402 is
  `upstream-rate-limited`, naming the day's limit; synthetic cassettes;
  refused in hosted mode.
- Nasdaq Data Link BYOK provider (`nasdaq_data_link`): the Tables API's
  tables as a `Table` by date, with the table's filters in the series id
  (`SHARADAR/SF1:ticker=AAPL:dimension=MRY`) or in `NasdaqDataLinkQuery`
  (`filters`, `columns`, `date_column`), and `describe` from the table's
  metadata. The key (`NASDAQ_DATA_LINK_API_KEY`) travels in the `x-api-token`
  header. The data stays on the subscriber's machine: cache policy
  `forbidden`, no plan allows storage, `llm_use=unclear` (Nasdaq's AI
  policy); one request's rows (10,000) per fetch; synthetic cassettes;
  refused in hosted mode. Public API inventory: `sha256:a6ed62db50aa0b2b`.
- Tiingo BYOK market-data provider (`tiingo`, ADR-0014 decisions 1 to 9):
  end-of-day US equities and funds (`Table` with CRSP adjustment note and
  optional weekly/monthly/annual resampling), FX and crypto daily `Series`,
  daily fundamentals (`Table`), `describe` and symbol `search`, over HTTPS with
  `Authorization: Token <key>` (`TIINGO_API_KEY`). Declares Tiingo's `starter`
  (no persistent storage, no model bindings), `power` and `power_commercial`
  plans, `llm_use=unclear` (Tiingo Terms of Use §1.7(b)), opt-in usage counting
  (`usage_opt_in=True`, Developer Program §5.1.4), and synthetic cassettes;
  refused in hosted mode. Public API inventory: `sha256:886d6a294ad8b38d`.
- Local app key settings (ADR-0014 decision 17): local-mode-only
  `GET /local/keys`, `PUT /local/keys/{provider}`, and
  `DELETE /local/keys/{provider}` routes (`pyeconomics.server.local_keys`,
  outside `/v1/` and `openapi.json`, refused in hosted mode) and an
  app-wheel-only `/settings/` page (`SITE_FLAVOUR=app`, omitted from local,
  staging, and production builds). Keys entered in the local app travel only to
  loopback with same-origin, `Sec-Fetch-Site`, custom-header, JSON, and 4 KiB
  guards enforced before any body read, are stored in the OS keyring via
  `pyeconomics[keyring]`, and never reach `pyeconomics.toml`, browser storage,
  URLs, or server logs; active plans, UTC usage counts, and `cache_licensed` /
  `track_usage` are shown read-only.
- `Request.expects` names the kind of body a request expects (`json`, `csv`,
  `zip`, `xlsx`, `xls`, `xml`, `html` or `text`; `BODY_KINDS`), and every
  provider declares it. `DataProvider` checks a successful answer's first bytes
  and content type before any `parse_*` hook (`unexpected_body`), so a
  maintenance page or a file of another type sent at HTTP 200 is an outage,
  `TransportError` (`upstream-unavailable`), not a malformed answer; no byte of
  the body reaches the message. A provider's `classify_error` now also sees such
  an answer first (issues #163, #430). `pyeconomics.data.transport.base` gains
  `BODY_KINDS`, `SNIFF_BYTES`, `body_kind_name` and `unexpected_body`. Public API
  inventory: `sha256:cf34b33d0440ce8e`.
- `DataProvider.probe_window` lets a provider send one further request when a
  source answers a window that holds no observation as it answers a series it
  lacks (an SDMX 404 or 204, Eurostat's 400, the ECB's empty body, Census's 204,
  BEA's error 201, yfinance's empty history): the series' latest observation
  tells the two apart (issue #131).
- `cache info` and `cache ls` report the package version: `CacheInfo` and
  `CacheEntry` gain `package_version`.
- A provider may declare where its vintages begin, `ProviderInfo.vintages_from`
  (`ProviderInfo.covers_vintage` says whether a vintage can be among those it
  keeps). The resolver does not ask it for a vintage before then
  (`vintage_unsupported`), and a bind as of an earlier date with no other source
  that keeps vintages reads the latest data, labelled `revised_data`, never as
  real-time. `cbo` declares its first report, 2024-02-07, so a past-date
  `macro.policy_rule` bind under the MCP server's `llm_use` gate succeeds with
  CBO's record marked revised instead of failing (issue #195).
- `econometrics.time_series` gains the `us_cpi_unemployment` profile: CPI
  inflation and the unemployment rate, its default profile until now.
- Proxies (issue #113). The HTTPS transport reads `HTTPS_PROXY`, then
  `ALL_PROXY`, and `NO_PROXY`, in upper or lower case under the standard
  library's rules, at each request, and tunnels through the proxy with `CONNECT`
  only, so TLS still ends at the source and the proxy sees the host and the port
  alone. A provider still reaches only its declared hosts, checked before the
  tunnel opens. A user name and password in the variable's address are held as a
  secret, sent only on the `CONNECT` request and scrubbed from every log, warning
  and error; a password shorter than 8 characters is refused. A proxy that
  refuses them (407) is `CredentialError`, the `credential-unavailable` problem.
  The new `proxy` setting (`pyeconomics.toml`, `PYECONOMICS_PROXY`,
  `configure(proxy=...)`) names a proxy where no variable does and refuses user
  information. `docs/data/networks.md` describes both. Public API inventory:
  `sha256:b98aa483374be72f`.
- `BrowserFetchError`, a `TransportError` with its own problem,
  `browser-cannot-fetch` (HTTP 501, exit code 7), and `BrowserStoreError` in
  `pyeconomics.data.cache.store`.
- The bring-your-own-key framework for paid sources (ADR-0014 decisions 3 to 9),
  which Tiingo, EODHD, Nasdaq Data Link and Databento use.
  - Keys in parts: `KeyPart` and `Authentication.in_parts` give each part its
    own slot, its own variable `<PROVIDER>_<PART>` and its own keyring user
    `<provider>:<part>`, and `Authentication.aliases` (or a part's `aliases`)
    reads a vendor's own variables after pyeconomics' own. `keys set` asks for
    each part (or reads one per line with `--stdin`), `keys list` has a row and
    its JSON a `part` for each, and `keys delete` removes every part.
    `session_key` holds a key, or a part, in memory for one block. A key is
    never a setting.
  - Plans: `ProviderInfo.plans` (`Plan`: limits per minute, hour, day and
    month, a monthly symbol limit, and whether its terms allow storage,
    processing and feeding a model) and `ProviderInfo.usage_opt_in`. The new
    `plans` setting (`[plans]`, `PYECONOMICS_PLAN_<PROVIDER>`) names the plan
    the user holds, and until it does the most restrictive applies. A use the
    plan's terms forbid is refused before any request (`licence-refused`,
    naming the plan), and the rate limiter adds the plan's limits.
  - Quotas: a usage ledger, one owner-only SQLite file beside the cache holding
    counts and salted digests of symbols only, counts each call before it is
    sent; a fetch warns `quota_near` at 80% of a limit and `quota_exceeded`
    past it, and a `premium-local` source refuses with `QuotaExceededError`,
    the new `quota-exceeded` problem (HTTP 429, exit code 7), unless inside
    `quota.override()`. The `track_usage` setting is the consent a vendor's
    terms may ask for. `pyeconomics data usage [PROVIDER]` prints the counts.
  - A paid source's first fetch under a terms date warns `terms_notice` once,
    recorded in `notices.json` beside the cache.
  - The `cache_licensed` setting (`PYECONOMICS_CACHE_LICENSED`) lets the cache
    keep a paid source's data where the plan's terms allow storage, with a
    `licence_notice` once per process; a plan that forbids storage deletes the
    source's entries (`licensed_cache_purged`), and terms that forbid storage
    still win.
  - Owner tools: `scripts/byok_smoke.py` checks a paid provider against its
    cases with the maintainer's own key and prints counts, column names and
    value kinds only; the cassette recorder refuses a paid source's synthetic
    cassette that keeps an observed number or free text, naming where.
  - `pyeconomics.data` gains `KeyPart`, `Plan`, `QuotaExceededError`, `quota`,
    `session_key` and `usage`; `pyeconomics.data.usage` is new. Public API
    inventory: `sha256:25eb57246a28f09c`.

### Changed

- A `Concept` whose candidates are out of tier order is no longer refused when
  it is built; `registry.validate()` reports it under `tier-order`, with every
  other problem of the catalog.
- The hosted image's banned list (ci.yml's `container` job and
  `tests/server/test_container.py`) is derived from the providers' extras by
  `scripts/checks/hosted_banned.py`, matched by exact normalized name, so a
  paid vendor's client is banned by declaring its extra. The live provider
  workflow skips the paid classes and holds no key but a free source's.
- Pyeconomics LLC, a Florida limited liability company, now owns pyeconomics and
  operates pyeconomics.dev: the maintainer assigned the project to it in writing
  (ADR-0009). The terms of use, the privacy policy (its controller), the legal
  index and `/about/` name it; `NOTICE`, the documentation's footer and every
  file's copyright line read "Pyeconomics LLC"; `funding.json` names it as a
  for-profit company. Every release stays under its licence, and the governing
  law stays Florida's.
- Email to the contact address now reaches Pyeconomics LLC's own Google Workspace
  mailbox, of which it is an alias, instead of being forwarded by Cloudflare to
  the maintainer's personal mailbox; the privacy policy says so.
- In a browser, through Pyodide, the HTTPS transport refuses before it sends
  anything, with `BrowserFetchError`, whose message gives the browser's limits
  (the cross-origin rules, no proxy) and the local app's command, and the cache
  stays closed: nothing is read or written and no file or directory is made.
  Models run as before. ci.yml's `pyodide` job proves both in Pyodide itself
  (issues #114 and #116).
- A cache entry records the pyeconomics version that wrote it (cache schema 2),
  and an entry another version wrote is deleted when read and reported as
  `cache_entry_discarded`, whatever its age and in offline mode too: a parser fix
  reaches every user at once rather than when an entry expires, and a closed past
  vintage, which never expires, is no exception. A database an older
  pyeconomics wrote holds nothing that is served, and its tables are replaced on
  the first write; a newer one is still left untouched (issue #136).
- Every provider answers a window before or after a series' observations with an
  empty frame, never `SeriesNotFoundError` or `ResponseError` (issue #131): the
  base class keeps only the rows a query's window holds, and Penn World Table,
  the OECD, Damodaran Online, the ECB, Eurostat, the BIS, the IMF, the New York
  Fed, Census, BEA, SEC EDGAR, the World Bank, the Federal Reserve Board,
  Treasury, CoinMetrics and the research files no longer report an empty window
  as a missing series. A curve window that reaches into a year whose file
  Treasury has not yet published (its first days of January) answers the earlier
  years' rows, and one wholly inside it an empty frame. An unknown dataset of the
  file sources (Ken French, AQR, Hou-Xue-Zhang, yfinance) is now
  `SeriesNotFoundError`, and a JKP file the public bucket lacks (S3's 403) too.
- The New York Fed's reference rates read a whole history: past the Markets
  API's limit of 999 observations a read uses its search route, which answers a
  whole history, and an end-only read works (issue #135). EFFR's one
  observation dated Sunday 2003-07-20, a copy of Monday 2003-07-21, is dropped
  with the warning `off_calendar_dropped`, a code a record carries (issue #196).
  The hosted snapshot reads EFFR from its first observation, 2000-07-03.
- The AQR, JKP (US) and Hou-Xue-Zhang daily files are calendar-day frames held to
  the NYSE's sessions, like Ken French's: a Saturday before 1952-06-01 is a
  session, and one after it, or a Sunday, is refused. AQR's and JKP's whole daily
  histories, which hold Saturdays from 1930 and 1927, read again (issue #159).
- `bls` names the years of every request (issue #141). A read with no start, or
  a window longer than BLS takes in one request, is sent as consecutive windows
  of 20 years with a key and 10 without, within its rate limits, and joined by
  what the numbers are, as the snapshot writer joins its parts; a read with no
  start begins at the series' first year (`bls.FIRST_YEARS`, else 1913, BLS's
  earliest), so a read with no dates is a whole history, not BLS's latest three
  years. A window after the present holds nothing and is not sent. A history
  whose older windows are another kind of series keeps its newest run and says
  so (`bls_restarted`). Without a key a whole history costs a request a decade of
  the 25 a day BLS allows.
- `cbo`'s quarterly series reach back to 1949 (issue #142): each report's
  historical file serves the quarters before its projection file's first, and
  the projection file the quarters from then on; a quarter both give agrees to
  the projection file's rounding. A quarterly read sends four more requests.
- `econometrics.time_series`'s default profile binds US headline and core PCE
  inflation (`us.inflation.pce.yoy`, `us.inflation.pce_core.yoy`), two monthly
  series with no missing month, so its 240-month window may span October 2025,
  which BLS never published; CPI inflation and the unemployment rate are now
  the `us_cpi_unemployment` profile (ADR-0014 decision 20, issue #158). The
  model's version does not move: its outputs for given inputs are unchanged.
- The weekly live run (`providers-live.yml`) runs its failed tests once more after
  a ten-minute pause and raises the alarm only on a test that fails both times;
  its issue names both attempts (issue #430).
- The `econometrics` extra (and `all`) installs arch on every supported Python,
  3.15 included: it requires `arch>=9.0`, the first release with CPython 3.15
  wheels, in place of `arch>=8.0` behind a `python_full_version < '3.15'`
  marker (issue #154). `econometrics.garch` runs on Python 3.15 and no longer
  names a gap there; its outputs are unchanged within its golden tolerances.
- The hosted service reports errors through sentry-sdk 3 (`sentry-sdk>=3.1.0` in
  the `hosted` group). That SDK collects user details, bodies and local
  variables unless told not to, so every category is now off by name; an error
  event holds what it held before, and Sentry's own tracing is off.

### Fixed

- `macro.policy_rule` on live data with no `as_of` date read the natural rate of
  unemployment for 2036, the end of the Congressional Budget Office's projection,
  beside today's unemployment: an `AsOf.PERIOD` binding with no date now reads the
  period that contains the day the data was read. On the data of 2026-12-30 the
  balanced-approach rule moves from 5.54% to 5.99% (`docs/errata.md`).
- The website and the local app show the values a live run read, each with its
  source and date, and call a date later than the day the data was read a
  projection (#374). `/search/` says it is searching until the words asked for
  have their answer, where it said "Type to search" or repeated the last words'
  "No results" (#371).
- `eurostat` search works again. It asked for Eurostat's full list of dataflows,
  which has grown to about 39 MB, over the provider's 20 MB response limit, so
  every search raised `TransportError`. `eurostat`, `ecb`, `oecd` and `imf`
  searches now ask for each dataflow's id and names only (`detail=allstubs`,
  about 7 MB from Eurostat). The limit is unchanged (issue #480).
- The first-use notice of a paid source whose terms forbid storage (Nasdaq Data
  Link, the first such) says pyeconomics never keeps its data on disk, whatever
  `cache_licensed` says. It said the data was kept only with `cache_licensed`
  on, which is true of every other paid source and was never true of this one:
  no setting stores it.
- Hosted mode binds `macro.okun_law`, `macro.output_gap` and the BLS and CBO
  fields of `macro.phillips_curve` over their whole default windows (120 and 60
  quarters), from BLS and CBO; they raised for want of history there before
  (issues #141, #142).
- The hosted snapshot keeps a Treasury curve's history across a tenor's first
  day. A part of a windowed table whose columns are some of the newest part's
  joins it, holding null where a column did not yet exist, so each curve's
  history reaches its declared start instead of starting again at 2025-02-18,
  the 1.5-month tenor's first day (issue #447).
- `treasury:par_nominal` and `treasury:par_real` read again. Treasury retired
  the monthly XML feed the provider read on 2026-12-01 (every month answered
  404, so both curves raised `SeriesNotFoundError`); the provider now reads the
  same feed from Treasury's static archives, one file per decade to 2019, one
  for 2020 to 2023 and one a year from 2024, the current year's kept up to date.
  The values and columns are those the old feed gave (issue #446).
- Documentation: a model card shown in a tutorial's executed cell renders its
  formulas; they appeared as raw LaTeX in "Your first model".
- Damodaran Online's notice reads as a whole sentence: it quoted "The second is
  that you acknowledge the parentage ..." from his terms, which out of context
  reads as broken. It now says whose request it is, with the quote verbatim.
- The BIS, ECB, Federal Reserve Bank of Cleveland and yfinance notices read as
  whole sentences around their verbatim quotes. A Eurostat series carries its
  filled citation ("Source: doi:10.2908/<dataset>, <access date>") and an OECD
  series its own ("OECD (<year>), <dataset name>, OECD Data Explorer, <dataset
  id> (accessed on <date>).") in place of the citation templates their terms
  quote.

### Security

- Upgraded the `docs` dependency group to `sphinx>=9.2.0` (`requires-python =
  ">=3.13"` for the `docs` group only; the library remains `>=3.12`) and
  `docutils 0.23.2`, resolving `CVE-2026-144963` and `CVE-2026-144966` in
  `docutils 0.22.4`.
- The Python dependency audit takes reviewed, dated exceptions (issue #500),
  mirroring `scripts/checks/npm_audit.py`. `scripts/checks/pip_audit.py` runs
  `pip-audit --locked --timeout 60 --format json .` for the `pip-audit` hook
  and applies `scripts/checks/pip_audit_exceptions.toml`: an entry never covers
  a package in the cross-platform runtime closure (project dependencies, extras
  or `hosted`), fails as soon as a patched release exists, lasts 45 days at
  most, fails after its date and fails once it matches nothing. The one
  maintainer-approved entry covers unpatched `pillow 13.0.0` (`CVE-2026-137940`
  / `GHSA-rr9w-vmjp-9cg9`, `docs` group only via `sphinx-gallery`) until
  2027-01-21.

### Phase 7: website and catalog

#### Added

- Study paths for the CQF® program (ROADMAP 7.1; ADR-0016 decision 7) beside the
  2027 CFA® Program's, each level listing the models that relate to its topic
  areas. Study paths say which topic areas no formula serves and link the
  program's own page once; each model's documentation page lists its topic areas
  in every program. The 2027 CFA® Program mapping gains the topic areas nineteen
  models also relate to, among them Level III's derivatives, portfolio
  construction and three pathways.
- The catalog plan, `syllabi/plan.toml` (ADR-0016 decision 1): 434 formula
  families, 50 built and the rest scheduled to a release or deferred with the
  reason. It is repository data, checked against the registry; no installed
  package carries it.

#### Changed

- A rate read from a source's percentage is the double nearest its decimal.
  `percent_to_decimal` divides the percentage as written, in decimal
  arithmetic, so a published 4.57 is `0.0457`, not the double one unit in the
  last place away that binary division gave and JSON showed as a long run of
  digits (issue #256). Nothing is rounded to a number of places. About one
  published rate in four changes in its last digit, in every provider that
  converts a percentage and in results computed from such a rate, so output
  compared with an earlier release's (a stored result, a parity check against
  a deployed service, a snapshot) can differ there, by about one part in
  10^16. The hosted site's kept history of a series it reads by window
  (Treasury's curves, the federal funds rate, five BLS series) takes the new
  values only as that history is read again (issue #523).

#### Fixed

- The website and the local app no longer show an answer as current once its
  inputs have changed (website review findings 19 and 20). An edit marks the
  result as the earlier inputs', beside it, beside Run and to a screen reader;
  undoing the edit makes it current again; a run in flight is cancelled, and a
  late answer is never shown; a refused run replaces the result. Copy and every
  download act on the displayed run alone and are off while it is out of date,
  and the page says when a file reads live data again.
- One rule decides what the site offers of a data series: charted here, read on
  your own computer, or read from Python (findings 25 and 26). Six series that
  need a meeting's date no longer count as charted on this site, and a series
  page's heading says what the page gives. The local app's lists and counts
  describe the app, which serves every series that needs no parameter.
- Every page reflows in a window 320 pixels wide and at 400% zoom, with its
  scrollbar drawn (finding 32).
- `portfolio.mean_variance` refuses frontier targets far beyond nearly equal
  expected returns with its `DomainError` alone. The frontier's variances
  overflowed first, and NumPy's `RuntimeWarning` reached the caller ahead of
  the refusal (an error wherever warnings are errors). The refusal and every
  output are unchanged (issue #151).
- `fixed_income.curve_fitting` is version 2: a fit also starts from up to eight
  of the grid's basins (the points no worse than every neighbour), not from its
  eight best points alone. Version 1's starts could all lie in one valley of the
  sum of squares while a Svensson curve's own decays lay in another, so a fit to
  the noise-free yields of a Svensson curve could return yields up to 2.7 basis
  points from them, with no warning (issue #149; see `docs/errata.md`). A fit
  returns version 1's answer unless a new start reaches a lower sum of squares.
  `evaluations` counts the added starts, its upper bound is 10144 (it was
  8528), and a fit takes about half as long again: typically one or two tenths
  of a second.

#### Security

- The website's build tools use css-what 8.1.0 (GHSA-4x64-245j-54h4, issue
  #580) and semver 7.8.6, each the patched release of a moderate advisory.
  Neither reaches a browser.
- The website's and the Node tools' js-yaml is 4.3.3 (GHSA-2xrw-5p2q-h55j), and
  the website's build tools use ws 8.23.4 (GHSA-w7p6-25gg-jppr,
  GHSA-rx28-c24h-x234, GHSA-25qv-j4h4-x525, GHSA-8862-65x6-997w) and minimatch
  11.0.25. None reaches a browser.

## [1.0.0] - 2026-11-28

The first stable release of pyeconomics 1.0 (Phase 5 Step 21; ADR-0013
decision 18). It is 1.0.0rc2, which ran in production for three days and passed
the launch readiness gate (`docs/releases/1.0.0-readiness.md`), with its version
changed. From this release the public API (`docs/public-api.md`) follows
Semantic Versioning (ADR-0003): nothing in it changes incompatibly before 2.0.
The Python package's code is rc2's: no model, result, command, endpoint, MCP tool
or problem changed. Release notes: `docs/releases/1.0.0.md`.

### Changed

- The version is 1.0.0, with the classifier `Development Status :: 5 -
  Production/Stable`, for both distributions, so a plain `pip install
  pyeconomics` installs it.
- 0.2.x reached end of life with this release (ADR-0003): it receives no more
  fixes. Its releases stay on PyPI, so pins such as `pyeconomics<1` keep working,
  and its documentation stays at `https://docs.pyeconomics.dev/en/v0.2.6/`.
- The MCP Registry entry (`server.json`) lists the hosted server,
  `https://pyeconomics.dev/mcp`, beside the PyPI package.
- pyeconomics.dev opens to everyone and is indexed: the site, the REST API and
  the MCP endpoint, no longer behind Cloudflare Access. `www.pyeconomics.dev`,
  `pyeconomics.com`, `pyeconomics.org` and `pyeconomics.io` redirect to it.
- The documentation's default version is 1.0 (`stable`). It is titled
  "pyeconomics", with no preview banner, and its guides install without `--pre`
  or `--prerelease allow`.
- The web app's legal pages, from the launch gate's AI legal review: parts of the
  terms of use, the privacy policy, the disclaimers, the Pro disclosure, the
  sign-up forms' acceptance line and the CFA® notice (in README.md too, which PyPI
  shows) were rewritten. The site's text is the only difference from rc2's web
  app.
- The public contact address is `hello@pyeconomics.dev`, which forwards to the
  maintainer: the legal pages, the Code of Conduct, `CITATION.cff`, `funding.json`
  and the distributions' `Author-email` (#400).
- README.md, the PyPI description, describes the release: the install command,
  the site, the local app, the MCP server and the documentation.

## [1.0.0rc2] - 2026-11-24

The second release candidate for 1.0.0: 1.0.0rc1 with two fixes to the web
app, found in production during rc1's soak. The maintainer ended that soak on
2026-11-23 to take them into the release; rc2 soaks for three days before the
launch gate. The public API is unchanged, and the Python package's code is
1.0.0rc1's. It was rehearsed as `1.0.0rc2.dev1` on TestPyPI. Release notes:
`docs/releases/1.0.0rc2.md`.

### Fixed

- Every select's open list was near-white on white in the dark theme in Chrome
  on Windows: the options were transparent, and the browser draws a
  transparent list over white. Options now take the theme's background and
  text colours, and a browser test reads every select's options in both
  themes (#388).
- A calculator run or a data explorer read that something in front of the site
  redirected, such as an expired sign-in, said "the run was not sent". It now
  says it was redirected and to reload the page, and a request the network
  refuses keeps the browser's own reason (#387).

## [1.0.0rc1] - 2026-11-19

The release candidate for 1.0.0 (Phase 5 Step 19; ADR-0013 decisions 17 and 18):
the public API is frozen, both distributions are published together, and the
candidate runs in production behind Access for a seven-day soak before the
launch gate. It was rehearsed as `1.0.0rc1.dev1` on TestPyPI. Release notes:
`docs/releases/1.0.0rc1.md`.

### Added

- The public API inventory (ADR-0013 decision 17): `docs/public-api.md` lists
  everything 1.0.0 promises (the Python API's `__all__` lists, the command
  tree and its options, the REST operations, the MCP tools, the problem slugs
  and exit codes, the formats, the settings and environment variables, the
  distributions and extras, the web app's page addresses and the permanent
  ids), and `tests/repo/test_public_api.py` derives each list from the code
  and fails on a difference. The inventory's fingerprint must appear in this
  changelog, so a later change to the public surface is recorded here too.
  Public API inventory: `sha256:03888242a827b3a4`.
- The released-page ledger, `web/released-pages.json`, holds the candidate's
  285 pages: from now on a build fails when one of them neither builds nor
  redirects.
- The web app (Phase 5 Steps 3 to 7; ADR-0013): an Astro site under `web/`,
  generated from the registry and the catalog, with no page written by hand
  for one model. Every model has a page (its formulas as MathML, the symbols'
  meanings, variables, citations, examples, the bound data and a calculator
  that runs through the REST API and downloads the canonical bytes unchanged);
  every problem type has the page its `type` URI names (`/problems/<slug>/`);
  fifteen domain sections, Pagefind search, the coverage matrix (`/coverage/`)
  and a syllabus seed (`syllabi/`, the 2027 CFA® Program's topics mapped to
  model ids) filter the catalog. One Content Security Policy built from hashes
  covers every page, with no third-party script. The site and the API share
  one host and one Cloudflare Worker; staging (`staging.pyeconomics.dev`) runs
  behind Access. The web parity suite holds every golden case's bytes equal
  between the site and the Python API.
- The data explorer and user data (Phase 5 Step 9; ADR-0013 decision 11):
  `/data/` and a page per catalog concept chart a series with its attribution
  and as-of date, and `data.get(..., transform=)` takes a series transform,
  which the command line (`--transform`), the REST API (`?transform=`) and MCP's
  `get_series` take too. A calculator reads a user's CSV or XLSX file in the
  browser and sends only the values mapped into the form.
- Guides (Phase 5 Steps 11 and 12; ADR-0007): a six-part tutorial track, how-to
  guides (pandas, R, Excel and Power Query, xlwings Lite, series, the local
  app), study paths generated from the syllabus seed, a migration guide from
  0.2.x checked against the 0.2.x fixtures, a gallery with a script for every
  domain, three in-browser examples that run the published wheel in Pyodide,
  and four finance tutorials.
- What each formula's symbols stand for (Phase 5 Step 18; issue #343): a model
  declares them on `@model` (`symbols=(Symbol(r"D_{\mathrm{Mac}}", "Macaulay
  duration, in years", "macaulay_duration"), ...)`, exported as `pyeconomics.core.Symbol`), each
  written as its formulas write it, with its meaning and the field it stands for.
  All 50 models declare theirs (756 definitions); `registry.validate()` holds each
  to a formula and a field under the new `symbols` rule; a model card lists them
  as "Where" under its formulas, and the documentation and each model's web page
  show them. No description, schema, output or result hash changes.
- The site after its dogfooding loop (Phase 5 Step 18; `docs/design/rounds/`):
  three rounds of five independent AI evaluators, one per persona, used the site in
  real browsers, and each round's findings were fixed before the next; the loop
  stopped by its rule at round 3, with no High finding since round 2. A model page
  defines its formulas' symbols; a calculator asks first for what a run needs,
  names fields, options, examples and outputs in words, marks the fields an error
  names, and shows a result that fits a phone with its manifest's hashes in view;
  the run as Python, a command, curl or an MCP call is always in view, in one
  look, with its lists short enough to read and the command that installs the
  package; a long result lists its outputs by name until asked what each is; a series' chart draws when it comes
  into view, with a line to cite it by; `/data/` leads with its search and groups
  the series by topic; search puts the page named for the query first. Two new
  pages: `/about/` (what pyeconomics is, who runs the site, where the formulas come
  from and how each model is tested, its numbers counted from the registry) and
  `/assistants/` (the MCP server's client configuration, its hosted endpoint and
  its tools). Pages hold room for what loads after them, so nothing shifts.
- Visual baselines (Phase 5 Step 18): the first screen of decision 19's thirteen
  sample pages at 390 and 1440 pixels wide in light and dark, compared in the web
  job on Linux (`npm run e2e:visual`), and a check for each class of bug the rounds
  found: input typed before an island loads, a control that cannot work yet, a
  layout shift, a refused clipboard, a result or a variables table wider than a
  phone, a word glued to a link in any built page.

- Legal and trust pages (Phase 5 Step 16; ADR-0013 decision 20): the site's
  `/legal/terms/` (the service, acceptable use and the API's rate limits, the data's
  own terms with the New York Fed's and the OECD's conditions passed through, the
  FRED® API's terms for local use, no warranty, a limit of liability, Florida law),
  `/legal/privacy/` (generated from one data-flows file that tests hold to the
  Content Security Policy, ADR-0013's table and the hosts and logs the service
  keeps), `/legal/disclaimers/`, `/sources/` (every provider's licence class, terms,
  attribution, notices and whether the site serves it, from provider metadata),
  `/legal/licence/` (Apache-2.0, NOTICE and the licences of every package the site
  ships to browsers) and `/.well-known/security.txt` (RFC 9116). Models whose
  outputs are simulated or hypothetical carry a hypothetical-results legend beside
  their results, chosen by their registry tags; `risk.value_at_risk` gains the
  `monte carlo` and `historical simulation` tags (no output changes). The site data
  export's `sources.json` gains `snapshot_series`. `docs/operations/permissions.md`
  holds the permission letters and `docs/operations/counsel-review.md` the counsel
  packet.
- Feedback channels and Gate G2's instruments (Phase 5 Step 15; ADR-0013
  decisions 13, 14 and 19): the site's `/newsletter/` page, a newsletter form in
  every page's footer and the Pro waitlist post plain HTML forms straight to the
  email processor, which confirms each address by email; no script, API, log or
  analytics sees an address. `/pro/` previews a possible paid Pro tier with its
  planned features and indicative prices, and says plainly that nothing exists, is
  sold or is charged. Production builds load Umami's cookie-less tracker from the
  site's own origin, pinned by its SHA-256, with query strings and fragments
  excluded and six allowlisted events whose properties are a model id, a format, a
  tier or a list. `growth-metrics.yml` posts the week's counts (downloads, stars,
  Discussions, API and MCP requests by route kind, and manual analytics and sign-up
  rows) on the pinned "Gate G3 ledger" issue. The issue forms send questions to
  GitHub Discussions, which CONTRIBUTING and the footer link. The local app's build
  carries neither forms nor tracker.
- Observability for the hosted service (Phase 5 Step 14; ADR-0013 decision 15):
  `pyeconomics.server.observability` sends the hosted service's server errors to
  Sentry and its request and task metrics and sampled traces to Grafana Cloud over
  OTLP, from the `hosted` dependency group, which only the container image
  installs (no extra carries it, so no user's installation sends telemetry). It
  starts only in hosted mode with `PYECONOMICS_SENTRY_DSN` or
  `PYECONOMICS_OTLP_ENDPOINT` set, never imports in local mode, and carries no
  path, query, input, address or key: every event is rebuilt from an allowlist
  with exception messages withheld, and attributes are route templates, status
  classes, route kinds, model ids and cost classes. The snapshot job runs as
  `python -m pyeconomics.server.snapshot_job write`, which reports each run. The
  calculator and explorer islands report unexpected errors from production builds
  only, with every `dataCollection` category off. `production-health.yml` checks
  production hourly, the site's footer links the status page at
  `status.pyeconomics.dev`, and `docs/operations/production.md` holds the alarms,
  the incident procedure and the runbooks.
- Production (Phase 5 Step 13; ADR-0013 decisions 3 to 7): `pyeconomics.dev` on
  Cloudflare and Cloud Run, private behind Cloudflare Access until the launch. A
  release tag or a dispatch runs `deploy-production.yml`, which refuses a commit
  staging did not verify, promotes staging's image by digest, deploys data, API and
  site in that order, verifies each through the edge and rolls each back by itself.
  The edge Worker now keeps `GET` runs for as long as the origin allows, and the
  runbook is `docs/operations/production.md`.
- The local web app (Phase 5 Step 10; ADR-0002; ADR-0013 decision 16): a second
  distribution, `pyeconomics-app`, whose wheel holds only the built site, at the
  same version as `pyeconomics`, and the `app` extra, which pins it and brings
  the `server` extra's requirements (`[all]` excludes it).
  `pip install "pyeconomics[app]"` then `pyeconomics serve` serves the site at
  `/` behind every API route and the loopback guard, with the site's own
  security headers from its packaged `_headers` file and `X-Robots-Tag:
  noindex`; served locally, the calculators offer live data from library-only
  sources with the user's keys and the data explorer the whole catalog. Without
  the app, `serve` logs how to install it. `ServerSettings.site` and
  `pyeconomics.server.site` carry the mount; hosted mode refuses a site.
- The release workflow builds the site once and publishes both distributions
  through one Trusted Publishing exchange with attestations; the release smoke
  and CI's package job install `pyeconomics[app]` and smoke `serve`.
- The hosted data plane (Phase 5 Step 8; ADR-0013 decision 6):
  `pyeconomics.data.snapshots`. A daily job, `python -m
  pyeconomics.data.snapshots write`, fetches the snapshot set (every
  hosted-safe originator candidate of the catalog and of every bound model's
  profiles whose terms allow storage; never FRED, an aggregator, a library-only
  source or a storage-forbidden series) and writes one gzip canonical-JSON
  object per provider and run, then `current.json`; a failed series or provider
  keeps its last good data, marked with its problem slug. In hosted mode with
  `PYECONOMICS_SNAPSHOT_DIR` set, every series fetch reads the snapshot after
  the licence gate and before any request, records `served_from_snapshot` and
  the snapshot's retrieval time, and marks a series not refreshed for two days
  `stale_snapshot`.
- `SnapshotMissingError` and the `not-in-snapshot` problem (404, exit code 7):
  a series outside the hosted snapshot, with the command that reads it locally.
- The `snapshot_dir` setting (`PYECONOMICS_SNAPSHOT_DIR`) and the job's
  heartbeat URL (`PYECONOMICS_SNAPSHOT_HEARTBEAT`, a secret registered with
  redaction).

### Changed

- The bond models open on a bond a reader recognises (issue #351, from the
  dogfooding rounds). `fixed_income.bond_pricing`, `fixed_income.duration` and
  `fixed_income.convexity` each gain a first example, `five_year_annual`: a
  five-year bond with a 4% annual coupon at a 5% yield, settled on a coupon
  date, whose note gives the answer (a price of 95.6705 per 100 of face value).
  A calculator on the site starts from it. Their descriptions say what a price
  is per: `face_value` (at 100, a price is per 100 of face value), `maturity`
  (n years after settlement for a bond with n years left), and `price`,
  `full_price` and `flat_price` (per 100 by default). Changed schemas, in
  descriptions and examples only: the input and output schemas of the three
  models, and with them the OpenAPI document and the MCP tools
  `fixed_income_bond_pricing` and `fixed_income_duration`, whose agent
  evaluation was rerun (`docs/mcp-evaluations.md`). No output, id, field, unit,
  model version or result hash changes.
- The site's design (Phase 5 Step 17; `docs/design/direction.md`): five AI evaluators,
  one per visitor persona, audited every page type in round 0 of a dogfooding
  protocol (`docs/design/dogfooding.md`, `docs/design/audit-round-0.md`), and a panel
  of three chose the "Textbook" direction over two others. One set of tokens in both
  themes (warm paper and ink with an oxblood accent, real chroma in dark mode), the
  Literata text face and STIX Two Math for formulas, served from the site's own
  origin under the SIL Open Font License 1.1, and new layouts: a home page that
  says who the site is for and shows a live calculator, the same model from Python
  and the command line, the REST and MCP surfaces and how each model is checked; a
  one-row phone header with a menu; model pages with jump links, a formula plate,
  collapsible variable tables per calculation, a calculator card and an "On this
  page" list; the worked example as Python and command-line code; charts in the
  site's colours in both themes; plain-language form hints and errors; results shown
  to ten significant digits with a decimal's percent (the bytes and downloads stay
  exact); and CSS motion that stops under reduced motion. No URL, canonical bytes
  or API answer changes.

- The documentation moved to `https://docs.pyeconomics.dev`, still on Read the
  Docs (issue #259). Links in earlier releases keep working: `readthedocs.io`
  redirects there, and a problem's detail may name either host.
- The exports guide, the pandas how-to and the finance tutorial read a CSV export
  with pandas' default parser: from pandas 3.1 it reads every number back exactly,
  and `float_precision="round_trip"` is deprecated. On pandas 3.0, which the wheel
  still allows, that argument is still what keeps every digit.
- The staging deploy updates the snapshot job to each new image before the API,
  mounts the snapshot bucket read-only into the service, and checks a series
  through the edge from the newest snapshot.
- Reading one workbook's sheets for many series inside
  `pyeconomics.data.transport.files.reuse()` parses each sheet once, so the
  snapshot job reads the Penn World Table's 49 series in seconds.
- The version on `main` moves to `1.0.0rc1.dev1`, the first development build
  towards the 1.0.0 release candidate; `CITATION.cff` and the MCP Registry entry
  (`server.json`) follow it.
- The version is `1.0.0rc1` for both distributions, `pyeconomics` and
  `pyeconomics-app`; `[app]`'s pin, `CITATION.cff` and the MCP Registry entry
  (`server.json`, stdio only until production is public) follow it.
- GitHub Sponsors joins thanks.dev in `.github/FUNDING.yml` and `funding.json`,
  now that the `pyeconomics-dev` listing is live.

### Fixed

- The hosted site's copy of a Bureau of Labor Statistics series holds its
  history. BLS answers a request without dates with its latest three years, and
  the daily copy asked without dates, so the unemployment rate and the four CPI
  series each held 34 months: a page that asked for ten years drew under three
  and said only "Done: 34 observations" (the confirmation round's one High
  finding). Each series is now read from its first year (1913 to 1957), twenty
  years a run. The series page says the dates a series runs between, and says
  so when the start asked for is earlier than anything held. The writer joins
  the parts of such a history whatever their terms say: a BLS notice carries the
  day of its read, and the first run took each day's notice for another series
  and kept two observations of each (staging only, restored the same hour).
- A page holds its place when its text font arrives after the first paint (issue
  #354): the site declares fallback faces over the system serifs with the text
  font's own metrics, so on a slow connection the letters change shape and the
  lines stay where they are. With every font held back a second and a half, pages
  that shifted by 0.15 to 0.31 on Windows now shift by 0.004 at most. On a Linux
  desktop at ordinary density, where letters are rounded to whole pixels, pages
  that shifted by up to 0.38 now shift by up to 0.23, and by 0.005 at most at a
  phone's width (issue #359).
- Formulas set a word upright and fit a phone (issue #350, from the dogfooding
  rounds). A subscript or superscript that is a word or an abbreviation is now
  upright (`D_{\mathrm{Mac}}`, not `D_{Mac}`: 156 of them, with the symbols that
  name them), and a variable or an index stays italic. On a phone, 54 of the 194
  formulas were wider than the screen and were read by swiping; those, and ten
  within a few pixels of its edge, are written over two lines or as separate
  formulas, so 33 models now show 247 formulas, none wider than a phone's
  screen. A model's description (`registry.describe`, the registry export)
  carries the new text; no schema, output or result hash changes.
- A formula written over two lines is aligned at its relation. Chromium's MathML
  centres every cell of the table such a formula is, so on the 14 model pages
  that have one the left side stood apart from its "=" and the second line began
  to the left of the first. The stylesheet now aligns the cells as the formula
  asks, and a check measures every such row on every model's page.
- Three defects the dogfooding loop's confirmation round found on staging, where
  the API is a network away and the data is real (Phase 5 Step 18): choosing live
  data on a phone pushed the page past the screen's edge, because the profile
  picker's options had grown long (where a profile runs is now its group's name);
  a result that took more than half a second arrived as a jump of the whole page
  (its place and a skeleton of its outputs now appear with the press of Run); and
  a series page moved when its chart arrived, because the hosted site's source
  record is longer than the test data's (the room is held for the long one). A
  source record gives its data warnings in words and its retrieval time to the
  minute.
- On a model page, once a calculator loaded, the header's navigation and domain row
  vanished on wide screens: the calculator's stylesheet repeated utilities the page
  had and overrode its responsive rules. The island now adopts only the rules the
  page lacks (Phase 5 Step 17).
- The live-data notice of a model whose data the site may not serve (#320) names the
  source and why, uses the data's names, says "on your own computer only" before
  "Live data" is chosen, and gives the local app's two commands with copy buttons.
- No page scrolls sideways at a phone's width: long formulas, code, tables and links
  scroll or wrap in their own boxes (Phase 5 Step 17's round 0).

- In hosted mode, a request no longer fails with `503 limits-unavailable` when the
  rate limits' Redis connection was dropped while idle. Each attempt to reach the
  store is now repeated once on a new connection, and a real outage still refuses
  runs and series. The `server`, `app` and `all` extras now require redis 6.0 or
  later, the first whose connections take that setting (#333).
- Model pages on the site and in the documentation describe a model's syllabus
  tags as the topic areas the model relates to. The old wording, topic areas
  "whose formulas this model implements", could be read as saying the model
  implements a curriculum's formulas.
- The `shiller` provider reads each series by its column's label in the data file's
  header row (P, D, E, CPI, Rate GS10, CAPE), not by its position. A file whose
  header lacks a label, repeats one or is missing is refused with `ResponseError`, so
  a column the source inserts or moves can no longer shift a series into
  `equity.cape`'s data. The source has said the file's layout will change (#324).
- Display formulas on the site no longer show a vertical scrollbar beside them
  in browsers that always draw scrollbars (Chrome and Edge on Windows). A
  formula's box scrolls sideways only, with room for tall glyphs (#319).
- `nyfed`'s reference rates carry every notice the New York Fed's Terms of Use
  require: the disclaimer of a service that names a rate, the label of modified
  content (percentages shown as decimals) and, on SOFR and BGCR, DTCC Solutions'
  notice, which they had lacked.
- The data explorer's chart note keeps a source's required notice when a series
  document has no `attributions` list, as the server builds it.
- XLSX sources read a workbook whose document properties openpyxl cannot parse.
  `philadelphia_fed`'s `rtd:ROUTPUT`, `rtd:P` and `rtd:PCONX` had failed with
  `ResponseError` since the source's export of 2026-10-30, which writes a
  timestamp before 10:00 with a space in place of the hour's leading zero.
- `open_source_asset_pricing` raises `RateLimitError` when Google Drive answers
  with its quota page, and `ResponseError` for any other page, instead of
  reporting that the series does not exist.
- Every phase verifier (`scripts/verify-phaseNN.sh`) refuses to run under a
  bash older than 4 (exit 2 with a message) instead of stopping at its first
  check and exiting 0, and keeps a crash's exit status through its `EXIT`
  trap; `CONTRIBUTING.md` names the requirement (#217).
- Phase 1's verifier strips the carriage returns `gh` can print on Windows, so
  check 16 no longer reports an open pull request's branch as unexpected
  (#213).
- The staging deploy returns traffic to the latest revision before it
  verifies, so a new revision is never stranded at 0% after a rollback pinned
  the traffic, and the runbook says how to return to latest after a manual
  rollback (#210).
- The staging deploy identity holds `roles/run.developer` on the Cloud Run
  service alone, never a project-level Cloud Run role, and the deploy no longer
  rewrites the service's IAM policy (#211).
- A FRED series now cites its originating source, then FRED, as FRED's terms ask:
  for example "Source: Bureau of Labor Statistics, retrieved from FRED®, Federal
  Reserve Bank of St. Louis." (#346).
  - The names come from FRED's own metadata: a series' source tags, or a v2
    release's sources. A table cites every source its series name.
  - A series whose source FRED does not name keeps "Source: Federal Reserve Bank
    of St. Louis, FRED®.".
  - Every FRED-bound result, export and data-source record now carries the longer
    attribution.
  - `Terms.with_overrides` takes `attribution` (ADR-0011 decision 7, amended
    2026-11-16).

### Security

- The Node dependency audit takes reviewed, dated exceptions (issue #360). An
  advisory for `picomatch` (GHSA-fc5q-39xc-vjpf, High) has no patched release,
  and from 2026-11-17 it failed every commit and pull request; it sits only in
  build and test tools, and nothing the site or the package ships holds it.
  `scripts/checks/npm_audit.py` now runs `npm audit` for the gate and applies
  `scripts/checks/audit_exceptions.toml`: an entry never covers what ships,
  lasts 45 days at most, fails after its date and fails once it matches nothing.
  The one entry, approved by the maintainer, was removed on 2026-11-18, when
  the advisory was withdrawn and the audit stopped reporting it: the file
  holds no exception.
- actionlint, pinned by commit, checks every GitHub Actions workflow in the
  pre-commit gate and in CI's `zizmor` job, so a workflow GitHub would reject at
  load time fails before it merges (#212).

## [1.0.0b1] - 2026-10-28

### Added

- `pyeconomics.surfaces.problem_guide`: what each problem type means and what to
  do about it (`GUIDES`, one `Guide` per slug of the error table, held equal to
  it by a test) and what each command-line exit code means (`EXIT_CODES`). The
  documentation's problem types page and the site's pages at
  `https://pyeconomics.dev/problems/<slug>` are generated from it.
- `pyeconomics.surfaces`, the framework-free core the command line, REST API,
  MCP server and exports will share (ADR-0012): `invoke(model_id, inputs, *,
  bind=None, mode=None)`, the one way a surface runs a model, returning the same
  bytes as `pyeconomics.run` (with `BindRequest` to bind its data first); the
  error table, which maps every pyeconomics error to an RFC 9457 problem
  (`problem_for`), an HTTP status and a command-line exit code, with a detail
  that never holds a key, a file path, a host or an upstream URL; a bounded,
  strict input codec (JSON text or bytes, mappings, and `field=value` pairs
  typed by the model's schema); the canonical bytes, a weak entity tag and a
  text summary of a result; and the hosted time budgets and size limits. The
  problem types are listed on a new documentation page, `problems`. Importing
  `pyeconomics.surfaces` loads no framework and no data module.
- `registry.json`, the description of every model the surfaces and the web app
  are generated from (ADR-0012 decision 8):
  `pyeconomics.surfaces.registry_export.registry_document()` and
  `write_registry(path)` write each model's description, input and output
  schemas, card, the canonical result of its first example and a Plotly figure
  of that result, as canonical JSON with no clock, host, user or path in it.
  Its JSON Schema is `pyeconomics.surfaces.registry_schema.REGISTRY_SCHEMA`
  (`https://pyeconomics.dev/schemas/registry/1.json`), and the format is
  documented on a new page, `registry`. `pyeconomics.core.plotting.applicable`
  returns the charts that apply to a result.
- Snapshot tests of every model's input and output schema, the registry schema
  and the model index: from this release, a change to any of them is named
  here, since schemas are public API at 1.0.0 (ADR-0003).
- The `pyeconomics` command line, installed with the core package (ADR-0012
  decision 5; Cyclopts, which loads only when the command line runs): `models
  list|search|describe|run`, where `models run ID` takes one `--<field>`
  option per input field of the model, generated from its input schema, a JSON
  object of inputs from `--inputs FILE` or standard input, and `--as-of`,
  `--vintage`, `--profile`, `--concept FIELD=ID` and `--param NAME=VALUE` to
  bind the model's data first; `data search|get|describe|vintages|sources`;
  `keys set|list|delete`, which reads a key only from a hidden prompt or
  standard input and stores it in the OS keyring; `cache ls|info|clear|path`;
  `registry export --out DIR`; and shell completion. `--format json` prints the
  canonical bytes `Result.to_json()` gives plus one newline, `--format table`
  draws tables with every attribution and notice below them, `--out` writes to
  a file, output is UTF-8 on every operating system, and every failure exits
  with its code from the error table (0 to 8, 2 for a usage error), with
  `--debug` adding a scrubbed traceback. Documented on a new page, `cli`.
- `pyeconomics.data.credentials.store_key`, `delete_key` and `key_source`: the
  keyring step written for `pyeconomics keys`, and the kind of source the key
  chain would read a provider's key from, never its value. The message for a
  missing key now suggests `pyeconomics keys set <provider>`.
- `pyeconomics.surfaces.listing` (`list_models`, `search_models`) and
  `pyeconomics.surfaces.documents` (`data_document`, `jsonable`): the model
  entries and the data documents every surface returns, so the command line,
  and next the REST API and the MCP server, find and show them the same way.
- The REST API, in the new `server` extra (FastAPI and uvicorn; ADR-0012
  decisions 9 to 11): `pyeconomics.server.create_app(mode=..., settings=...)`
  builds a `/v1` API whose routes come from the registry. `GET /v1/models`
  (`?q=`, `?domain=`, `?limit=`), `GET /v1/models/{model_id}`, a
  `POST /v1/models/{model_id}/run` for each model with the model's own input and
  result schemas, and its `GET` form (`?inputs=`, the inputs' canonical JSON in
  base64url, at most 8,192 characters), both answering the bytes of
  `Result.to_json()`; `?as_of=`, `?vintage=`, `?profile=`, `?concept=` and
  `?param=` bind a run's data first; `GET /v1/series/{target}`,
  `GET /v1/sources`, `GET /healthz`, `GET /version` and `GET /openapi.json`.
  `?format=csv|xlsx|parquet|arrow|bundle` answers a download through the
  exports. Every error is an RFC 9457 `application/problem+json` problem from
  the error table, FastAPI's own validation and unknown routes included. Runs
  and series fetches execute in spawned worker processes
  (`PYECONOMICS_WORKERS`, default the CPU count) behind a bounded queue; hosted
  mode holds each run to its cost class's budget, stopping a run past it and
  replacing its worker. Documented on a new page, `api`.
- `pyeconomics serve [--host] [--port] [--workers] [--allow-remote]`, the local
  API on 127.0.0.1: a host that is not a loopback address is refused unless
  `--allow-remote` is passed, and a local server answers only requests
  addressed to a loopback name. `pyeconomics registry export` also writes
  `openapi.json`, the OpenAPI 3.1 document, when the `server` extra is
  installed; a snapshot test holds the document.
- Four rows in the error table for what a served surface refuses
  (`pyeconomics.surfaces.service`): `route-not-found` (404),
  `method-not-allowed` (405), `host-not-allowed` (400) and `server-busy` (503).
  `pyeconomics.surfaces.problems.record` logs a problem already made, and
  `InputTooLargeError` takes the advice its message ends with.
- Hosted mode for the REST API (ADR-0012 decisions 10 to 12 and 20). A series
  or a bound run on a source not classed hosted-safe or user-supplied answers
  `403 licence-refused` naming the class and the terms page, and the source is
  never asked; a concept's refusal now carries its first candidate's terms page.
  Per-client rate limits (`pyeconomics.server.limits`, with the `limits`
  library: runs 60, series 30 and other routes 120 a minute, by client address,
  an IPv6 address by its /64) answer `429 too-many-requests` with `Retry-After`;
  their counts live in Redis at `PYECONOMICS_RATELIMIT_URL` (TLS required for a
  remote host) or in memory, and an unreachable Redis refuses runs and series
  with `503 limits-unavailable`. With `PYECONOMICS_EDGE_CREDENTIAL` set, every
  route but `/healthz` and `/version` requires the `X-Pyeconomics-Edge` header
  to match it (`403 edge-required`), and only then is `CF-Connecting-IP` read
  (`pyeconomics.server.edge`). A body above 1 MiB (413) and a run past its
  budget (422) each name the command that runs it locally.
- `GET` runs are cached in memory and answered with `ETag: W/"<result_sha256>"`,
  `Cache-Control` (a day for a run that reads no data, five minutes for a bound
  run whose data may be stored, `no-store` otherwise) and `304 Not Modified` for
  a matching `If-None-Match` (`pyeconomics.server.run_cache`); `POST` runs and
  problems are `no-store` and never cached. `ServerSettings` gains
  `rate_limits`, `cache_entries` and `cache_bytes`.
- A `disabled_providers` setting (`PYECONOMICS_DISABLED_PROVIDERS`, a list in
  `pyeconomics.toml`, or `configure(disabled_providers=...)`) that turns a
  failing source off without a release (#162): the provider is refused before
  any cache read or request with the new `SourceDisabledError`
  (`source-disabled`, 503, exit code 7), the resolver passes over it as
  `disabled`, `sources()` reports it, and `pyeconomics data sources` marks it.
- Three more rows in the error table: `edge-required` (403),
  `too-many-requests` (429) and `limits-unavailable` (503).
- Generated API clients, as CI artifacts (ADR-0012 decision 18): the TypeScript
  client from `openapi.json` with `@hey-api/openapi-ts` in the new `tools/node`
  workspace, type-checked, and the Python client with `openapi-python-client`,
  each called against a local server in a new `clients` job; Schemathesis runs
  against `openapi.json` in local and hosted modes in a new `api-fuzz` job. The
  OpenAPI document declares the `If-None-Match` header, the `304` answer and the
  cache headers of a run, and `Source.disabled`.

- The MCP server, in the `mcp` extra (ADR-0012 decisions 13 and 14):
  `pyeconomics mcp` serves every model and every data source to an AI assistant
  over stdio (`uvx --from "pyeconomics[mcp]" pyeconomics mcp`), or, with
  `--transport http`, as stateless Streamable HTTP at `/mcp` on 127.0.0.1 under
  `pyeconomics serve`'s bind guard; the REST server mounts the same server at
  `/mcp`, behind its host check, edge check and rate limits, and runs its tool
  calls in its worker pool under the same budgets as `/v1`. It follows the MCP
  specification of 2026-07-28 (`server/discover`, no handshake) and serves
  clients of the earlier revisions (2024-11-05 to 2025-11-25). Five discovery
  tools (`search_models`, `describe_model`, `run_model`, `get_series`,
  `list_sources`) and sixteen headline tools, named `<domain>_<name>` from the
  model's id with the model's own input schema, all sorted by name and each
  with an output schema; a run answers `Result.to_json()`'s object as
  structured content and its text, with a one-line summary
  (`pyeconomics.surfaces.envelope.summary_of`). `pyeconomics.mcp.build_server`
  builds it. Documented on a new page, `mcp`.
- The `llm_use` gate (ADR-0012 decision 14): `LlmUsePolicy` (`allowed-only`,
  `allow-unclear`) in `pyeconomics.core`, accepted as `llm_use=` by
  `surfaces.invoke`, `pyeconomics.bind`, `data.get` and the resolver, which
  passes over a source (or a series whose own terms say so) that the policy does
  not permit, with the new skip reason `llm_use`, and fails over. With no source
  left, a new `LlmUseError` (a `LicenceError`; the `llm-use-forbidden` problem,
  403, exit code 6) names the concept. A source passed over does not count as
  one that keeps vintages, so a past-date bind reads revised data and labels it.
  `pyeconomics.surfaces.gate` withholds an answer that still carries a refused
  record. The MCP server reads the opt-in to unclear data from the new
  `allow_unclear_llm_use` setting (`PYECONOMICS_ALLOW_UNCLEAR_LLM_USE`), once,
  at start; no tool argument can set it. Without a policy nothing changes.
- `ServerSettings.mcp_result_limit` and `mcp_series_limit`: the largest result
  a hosted MCP run returns whole (256 KiB by default; a larger one answers a
  notice with the REST download of the same run) and the most observations
  `get_series` returns (1,000 by default).
- The optional AI narrative, `pyeconomics.ai` (ADR-0012 decision 17):
  `narrate(result, *, provider=None, model=None)` asks a language model, with
  the user's own key, to explain a result in plain words, and returns a
  `Narrative` with the text, the provider and model, the input and output
  tokens, the cost in US dollars from a dated price table, and a "not investment
  advice" notice. Four providers are declared like data providers and called
  through the data layer's HTTPS transport, so the `ai` extra installs nothing:
  `anthropic` (Messages API), `gemini` (Gemini API), `openai` (Responses API)
  and `openrouter`, each keyed by `<PROVIDER>_API_KEY` through the credential
  chain. The default, `openai` with `gpt-6.1-sol`, was chosen with the model
  selector on 2026-10-26. It is off until the new `ai_enabled` setting
  (`PYECONOMICS_AI_ENABLED`) is on; `ai_provider` and `ai_model` choose another
  provider and model. It refuses hosted mode, offline mode, data whose terms
  keep it from a language model and a missing key, before any request, and
  sends only the result's own facts through a fixed prompt. Two rows join the
  error table: `narrative-disabled` and `narrative-not-hosted` (403, exit code
  6). A new documentation page, `ai`, covers it.
- `pyeconomics models run ... --narrate` prints the narrative and its cost
  after a table, or on standard error with any other format, so standard output
  stays the canonical bytes; a narrated run binds its data under the user's
  `llm_use` policy. `pyeconomics keys set`, `keys list` and `keys delete` cover
  the AI providers' keys too.

### Fixed

- Models that wrap a library (`econometrics.garch`, `econometrics.time_series`)
  keep their own warnings when they run concurrently in one process's threads
  (#157). `core.library_warnings` changed the process-wide warning filters
  while it recorded, so two concurrent fits could swap or lose their library
  warnings and restore the filters in the wrong order. Its blocks now take
  turns under a re-entrant lock, so a wrapped fit waits only for another
  wrapped fit, and each block records only its own thread's warnings: a
  warning another thread issues meanwhile stays with that thread. The filters
  are left as they were found. No model's outputs change.

### Changed

- The version is `1.0.0b1`, the first beta.
- A new runtime dependency, Cyclopts (`cyclopts>=5.3`, Apache-2.0), with its
  closure: attrs, docstring-parser, rich, rich-rst, markdown-it-py, mdurl and
  Pygments, each pure Python under the licence allowlist (ADR-0004). `import
  pyeconomics` and `import pyeconomics.cli` load none of them.
- `data.configure` documents that its overrides are process-wide: a server
  configures once, at start, never per request.
- The `server` extra, empty until now, holds `fastapi>=0.162` and
  `uvicorn>=0.54` (without uvicorn's `standard` extra), with their closure:
  Starlette, anyio, idna, annotated-doc, typing-inspection, opentelemetry-api,
  click and h11, each pure Python under the licence allowlist (ADR-0004). `all`
  includes them. `import pyeconomics` loads none of them, and a worker process
  loads no web framework.
- The `server` extra (and `all`) adds `limits[redis]>=5.8`, with `deprecated`,
  `wrapt` and `redis` (below 8, as `limits` requires), each pure Python under
  the licence allowlist.
- `budget-exceeded`'s detail gives the local command
  (`pyeconomics models run <id> --inputs FILE`).
- The `mcp` extra, empty until now, holds `mcp>=2.3`, the official MCP SDK, with
  its closure (mcp-types, httpx2 and httpcore2 on truststore, pyjwt with
  cryptography and cffi, jsonschema, sse-starlette, python-multipart and, on
  Windows, pywin32); `all` includes it. pywin32 carries a reviewed licence
  exception (its bundled licences are permissive but for its unused adodbapi
  package's LGPL-2.1). `import pyeconomics` loads none of them.
- `pyeconomics.server.limits.route_kind` takes the request's headers and counts
  an MCP request as a run, a series or metadata by what it asks for.

## [1.0.0a2] - 2026-10-22

### Added

- `econometrics.garch`: GARCH, GJR-GARCH and EGARCH volatility models over
  arch, with normal or Student's t errors and a zero or constant mean, fitted on
  the returns in percent and reported back in decimals: each parameter with its
  robust (Bollerslev-Wooldridge) or classic standard error, the log-likelihood,
  AIC and BIC, persistence, the unconditional and last conditional volatility,
  and variance forecasts by horizon, annualized with an explicit number of
  periods a year (EGARCH beyond one period by seeded simulation). Fixed
  parameters can be evaluated instead of estimated. Golden cases are the
  forecast recursion at fixed parameters (the smallest sample, and persistence
  0.999), recomputed with mpmath, and seeded GARCH and EGARCH simulations; the
  oracles are a SciPy log-likelihood at the estimates and the forecast recursion
  written out. It binds 1,000 trading days of the Ken French daily market factor.
- `econometrics.time_series`: ARIMA and seasonal ARIMA fits and forecasts with
  intervals, VARs with lag selection by AIC, BIC or Hannan-Quinn, orthogonalized
  impulse responses (Cholesky, in the order of the inputs) and the forecast-error
  variance decomposition, and the Engle-Granger (MacKinnon p-values and critical
  values) and Johansen (trace and maximum-eigenvalue, with the ranks they select)
  cointegration tests, over statsmodels. Golden cases are closed forms, seeded
  simulations and MacKinnon's (2010) response surface; Lutkepohl's (2005) VAR(2)
  is recomputed on the data statsmodels ships. The oracles are equation-by-equation
  least squares, companion-matrix impulse responses, the Johansen eigenvalue
  problem, a NumPy ADF regression and the exact AR(1) likelihood. It binds 240
  months of US CPI inflation and the unemployment rate.
- arch (8.0 or later, NCSA) joins the `econometrics` extra, `all` and the test
  group behind the marker `python_full_version < '3.15'`: arch publishes no
  CPython 3.15 wheel yet, so there `econometrics.garch` raises
  `MissingOptionalDependencyError` saying so (#154).
- `core.library_warnings`, a context manager that reports a library's warnings
  (statsmodels and arch reset their own filters) as the model's own result
  warnings; `MissingOptionalDependencyError` takes a `note` for the message.
- Daily series concepts for each Ken French factor: `factors.ff3_market`,
  `factors.ff3_smb`, `factors.ff3_hml`, `factors.risk_free`,
  `factors.ff5_market`, `factors.ff5_smb`, `factors.ff5_rmw`, `factors.ff5_cma`
  and `factors.mom`, each `.us.daily`.

- The `asset_pricing` domain, registered through its own entry point in the
  `pyeconomics.models` group, with two models.
- `asset_pricing.factor_regression`: an asset's excess returns regressed on the
  market (CAPM, with the security market line's expected return at a stated
  premium), the Fama-French three and five factors, Carhart's four or the
  six-factor model, through `core.least_squares`: alpha per period and annualized,
  each beta with Newey-West (default), HC1 or classical errors, R-squared and the
  residual volatility. Golden cases reproduce NIST's certified Norris, Longley and
  Wampler1 regressions; the oracle is statsmodels' OLS. It binds 60 months of the
  Ken French factors (the three-factor file by default, the five-factor file with
  profile `ff5`); the asset's returns are the user's own.
- `asset_pricing.factor_model_tests`: the Gibbons-Ross-Shanken F test that every
  alpha is zero (both covariances at divisor T, the p-value through the
  incomplete beta function) and Fama-MacBeth two-pass regressions with
  Fama-MacBeth and Shanken-corrected standard errors. The oracles are SciPy's F
  distribution and a period-by-period statsmodels recomputation. It binds ten
  years of the 25 size and book-to-market portfolios and the three or five
  factors.
- `portfolio.black_litterman`: equilibrium returns from market weights, views
  blended in with He and Litterman's or Idzorek's view uncertainty, the posterior
  returns and covariance, and the optimal weights against the covariance (the
  market's with no views) and against the posterior covariance (He and
  Litterman's). Golden cases reproduce He and Litterman's Tables 4, 6 and 7 and
  Idzorek's Tables 6 and 7; the oracle is Theil's mixed estimation by matrix
  inverses. It binds ten years of the 12 industry portfolios for the covariance.
- `portfolio.risk_based_allocation`: inverse-volatility, equal-risk-contribution
  (Newton's method on the convex log-barrier problem, to a relative tolerance of
  1e-12 in at most 200 steps) and hierarchical-risk-parity weights, with each
  asset's risk contribution and the volatility. Golden cases reproduce Maillard,
  Roncalli and Teiletche's example and López de Prado's Exhibit 7; the oracles
  are SciPy's L-BFGS-B on the same objective and a transcription of the paper's
  code. It binds ten years of the 12 industry portfolios.
- Matrix bindings: a field that is a tuple of rows, bound to a table concept with
  `AsOf.WINDOW`, reads one row per period with one value per column, and
  `Binding(..., columns=(...))` keeps only the named columns, in order. New series
  concepts for each Ken French factor, monthly: `factors.ff3_market`,
  `factors.ff3_smb`, `factors.ff3_hml`, `factors.risk_free`, `factors.ff5_market`,
  `factors.ff5_smb`, `factors.ff5_rmw`, `factors.ff5_cma` and `factors.mom`, each
  `.us.monthly`.
- SEC EDGAR (`sec_edgar`): recent filings as typed `Filing` records, and XBRL
  company concepts, company facts and frames as series, one value per calendar
  period of the chosen span (instant, quarter or year) at the filer's own period
  end. Requests carry the configured SEC contact in the User-Agent and keep to
  SEC's ten requests a second. A source that needs a contact now sends
  `pyeconomics/<version> <contact>` without the project URL, which EDGAR refuses.
- `fixed_income.curve_fitting`: Nelson-Siegel and Svensson yield curves, with an
  `evaluate` calculation (continuously compounded zero yields, instantaneous
  forwards, par yields at a stated coupon frequency and discount factors from given
  parameters) and a `fit` calculation (bounded least squares to observed zero or par
  yields from a fixed grid of starting decays, with an evaluation cap, returning
  the parameters, fitted yields and RMSE). Golden cases reproduce the Board's
  Gurkaynak-Sack-Wright file and the ECB's euro-area AAA curve, including its
  negative 2020 curve; oracles are an independent evaluation and QuantLib's
  Svensson curve. It binds the Board's GSW parameters and Treasury's par curve.
- `fixed_income.interest_rate_tree`: Kalotay, Williams and Fabozzi's (1993)
  lognormal binomial tree calibrated to a par curve, with the values of
  option-free, callable and putable bonds and their options, the option-adjusted
  spread and effective duration and convexity (the curve shifted and the tree
  recalibrated). Golden cases reproduce the paper's tree and bond values; oracles
  are KWF's own backward-induction calibration and QuantLib's curve. It calibrates
  to Treasury's par curve.
- `equity.implied_risk_premium`: the expected return at which an index level
  equals the present value of its dividends and buybacks growing for a number of
  years and then at the risk-free rate, and its premium over that rate. Golden
  cases reproduce Damodaran's published implied premiums from the inputs his
  spreadsheets state. It binds Damodaran's year-end S&P 500 inputs and Treasury's
  10-year yield.
- `equity.cape`: Shiller's cyclically adjusted price-to-earnings ratio (the real
  price over the average real earnings of the window before it), its earnings
  yield and the excess CAPE yield over a TIPS yield or the nominal yield less
  trailing inflation. It binds Shiller's price, earnings and CPI (library-only,
  fetched at run time) and Treasury's 10-year yields; a live test reproduces
  Shiller's published CAPE from his file without storing any of it.
- Curve bindings: `Binding(..., tenors=...)` reads a table concept whose columns
  are tenors (`1m` to `30y`) at its last row on or before the date, filling an
  array of values and an array of their tenors in years and leaving out a tenor
  the row lacks. New series concepts: the Board's six GSW parameters
  (`us.treasury.gsw_beta0` to `us.treasury.gsw_tau2`), Shiller's
  `us.equity.sp_composite_price`, `us.equity.sp_composite_earnings` and
  `us.prices.cpi_long_run`, and Damodaran's `us.equity.sp500_year_end`,
  `us.equity.sp500_dividends_buybacks` and `us.equity.sp500_expected_growth`.
- `macro.output_gap`: the output gap from a published potential output (CBO's,
  for the United States) or by the Hodrick-Prescott (lambda by Ravn and Uhlig's
  rule), Hamilton (h and p by frequency), Baxter-King and Christiano-Fitzgerald
  filters, on the log of output; it returns the trend, the cycle and the latest
  gap as a ratio or a log difference. Golden cases reproduce CBO's published gap;
  oracles are statsmodels' filters and QuantEcon's Hamilton filter. Its card shows
  the gap chained into `macro.policy_rule` as a user-supplied override.
- `macro.phillips_curve`: the inflation surprise regressed on the unemployment gap
  with optional supply-shock controls and Newey-West errors; golden cases
  reproduce Stock and Watson's (2018) core PCE slopes from public-domain data.
- `macro.okun_law`: Okun's law in its gap form and its first-difference form (the
  change in unemployment on output growth, annualized if asked, with the growth
  that holds unemployment constant); golden cases reproduce Knotek (2007).
- `macro.solow_growth`: the Solow steady state with Cobb-Douglas technology, the
  golden rule and the speed of convergence, and growth accounting into capital,
  labour, human capital and the TFP residual (log or Solow's discrete method).
- `macro.debt_dynamics`: the debt-to-GDP path from an initial ratio and paths of
  the effective interest rate, nominal growth and the primary balance, with r - g
  and the debt-stabilizing primary balance; a golden case reproduces CBO's 2026
  extended-baseline debt path.
- `macro.recession_probability`: the New York Fed's yield-curve probit of a
  recession twelve months ahead, from the 10-year and 3-month Treasury yields
  (a discount-basis bill rate converted to bond-equivalent); golden cases
  reproduce the New York Fed's published probabilities.
- `pyeconomics.core.least_squares` (`core/regression.py`): ordinary least squares
  by QR with classical, HC1 and Newey-West covariances (the lag an input, Newey
  and West's 1994 rule by default), returning coefficients, standard errors,
  t statistics, R² and residuals; bounded inputs; agrees with statsmodels.
- The `us.fiscal.primary_balance_to_gdp` concept (BEA's federal primary balance
  over nominal GDP). Window bindings of one frequency now end on one date, so a
  model can pair them by position; a window read through `convert` is sized in its
  target frequency; and a window passes over a source with too short a history
  for the next candidate (`resolve(..., min_observations=)`).
- `macro.policy_rule`, the monetary-policy suite: the Taylor (1993) and (1999),
  balanced-approach, balanced-approach (shortfalls), adjusted Taylor (1993) and
  first-difference rules as the Board's Monetary Policy Report and the original
  papers define them, each with its published weights (overridable), smoothing
  from the previous rate and an optional effective lower bound that floors the
  smoothed rate; the resource gap as an output gap or an Okun-scaled unemployment
  gap; the neutral rate real or nominal; and a `path` calculation over forecast
  horizons with an optional low-high band, drawn as a fan chart. Profiles bind
  realized US data (`default`, `us_output_gap`), the SEP (`us_sep`), the SPF
  (`us_spf`) and the euro area, the United Kingdom and Canada; golden cases
  reproduce the Atlanta Fed's Taylor Rule Utility and the Cleveland Fed's simple
  rules, and a parity test holds every 0.2.x characterization fixture.
- `macro.neutral_rate`: r* from the New York Fed's published Laubach-Williams and
  Holston-Laubach-Williams estimates, the SEP's longer-run rate less the inflation
  objective, or a constant, as real and nominal rates with the real policy-rate gap.
- The `macro` entry point, and series concepts for the SEP medians a binding reads:
  `us.sep.core_pce_inflation`, `us.sep.pce_inflation` and `us.sep.unemployment`
  for a meeting and a projection year, and `us.sep.unemployment_longer_run`.
- The `lag(periods=n)` transform (each date's value `n` periods back), a
  candidate `column` that takes concept parameters as its series key does, a
  candidate's `vintages` flag, and the `band` chart kind (a fan chart).
- The semantic catalog and resolver (ADR-0011 decision 15): 140 concepts
  with permanent ids such as `us.inflation.pce_core.yoy` (US prices, labour,
  output and the output gap, policy rates, Treasury curves, r*, the SEP and SPF,
  fiscal series, the Penn World Table, the Ken French factor and portfolio
  sets, Shiller and Damodaran, and euro-area, UK and Canadian inputs), each a
  definition, a fixed unit, frequency and seasonal adjustment, and candidate
  sources in fallback order. `pyeconomics.data.resolve` tries them by mode, key,
  extra and vintage, passes over a source with a recorded reason, fails over only
  between identical definitions (`strict=True` never falls back), and records the
  chain tried in every `DataSource`. Hosted mode resolves an originator or
  refuses with a `LicenceError` that names the classes it found.
- Explicit transforms, one vocabulary in `pyeconomics.core.transforms` and their
  implementations in `pyeconomics.data.catalog.transforms`: percent change,
  year over year, difference, logarithm, change dates, the ratio and sum of two
  concepts, frequency conversion by mean, sum, first, last or period end, and
  as-of, period and window alignment. Nothing fills a gap, invents a date or
  carries a value forward silently.
- The public data API: `pyeconomics.data.get`, `search`, `describe`, `vintages`
  and `sources`, working on concepts and on `provider:series` addresses.
  `registry.validate()` gains the `released-concept` rule and the `concept-*`
  checks, and `data/_released.py` its concepts section.
- Documentation: the "Data sources and keys" guide, a generated sources summary
  and one generated page per concept, built offline from metadata.
- Research-finance providers: Ken French, Shiller, Damodaran aggregates, AQR,
  Hou–Xue–Zhang, JKP, Open Source Asset Pricing, Cboe VIX and Coin Metrics;
  personal-use yfinance behind its extra and explicit opt-in.
- Treasury, Federal Reserve Board, New York Fed and OpenFIGI, with typed
  identifier mappings, bounded legacy XLS and selected-sheet XLSX readers.

- Research data providers for Philadelphia Fed real-time matrices and SPF,
  Atlanta Fed GDPNow, Cleveland Fed inflation expectations, CBO projections
  and Penn World Table 11.0, with bounded in-memory spreadsheet parsing.

- International data providers: IMF, OECD, ECB, BIS and Eurostat via the optional
  `sdmx` extra; World Bank v2 and DBnomics REST clients. Structure-validated
  SDMX keys, confined sessions, and series-specific licence restrictions.

- ADR-0011, the data platform: eighteen accepted decisions on the data
  model, missing values, vintages, licence classes and `llm_use`, the
  provider contract, the HTTP stack, extras, credentials, redaction, the
  cache (FRED and ALFRED are never written to disk), the catalog, bindings
  and manifest schema 2, recorded responses and live verification.
- `pyeconomics.data`, the data layer's value types: `Series` and `Table`
  with their metadata, `ObservationFrequency`, `SeasonalAdjustment` and the
  unit record, a source's `Terms` and `CachePolicy`, the `Vintage` selector
  and the `DataError` taxonomy. Frames index periods by their last day, mark
  missing values `None`, carry ALFRED-style real-time periods, and
  round-trip losslessly through canonical JSON and pandas.
- `pyeconomics.core.provenance`: `DataSource`, the record a manifest will
  carry for each data source, with `RealtimePeriod`, `LicenceClass` and
  `LlmUse`, exported from `pyeconomics.core`.
- The key chain: `pyeconomics.data.resolve_key` reads a provider's key from
  an argument, the provider's `<PROVIDER>_API_KEY` variable, a strictly
  parsed `.env` file in the user configuration directory (never overriding
  the real environment), or the OS keyring, and returns it as a `Secret`,
  which prints only a mask and refuses pickling and JSON. `has_key` checks
  for a key without reading it. A missing key raises `CredentialError`
  naming the variable, the keyring command and the new "Keys and
  configuration" guide.
- Configuration: `pyeconomics.data.settings()` and `configure()` read a
  layered `pyeconomics.toml` (the user configuration directory, then the
  working directory, then `PYECONOMICS_*` variables) holding the mode, the
  offline switch, the cache directory, the SEC contact and per-provider
  time-to-live overrides. A setting named like a credential is refused, and
  errors never repeat a value or a path.
- Redaction: `pyeconomics.data.redaction` scrubs every key read, and its
  URL-encoded forms, from the log records of every logger, from URLs and
  headers, and from data-layer errors and the new `DataWarning`; failures
  can be re-raised without the original exception attached.
- The `[keyring]` extra (keyring 25.7 or later), which `[all]` includes, and
  `platformdirs` as a runtime dependency.
- The provider contract: a source is a `pyeconomics.data.DataProvider` with a
  `ProviderInfo` (id, terms, authentication, exact HTTPS hosts, published rate
  limits, capabilities, extra, platforms) and a typed pipeline from a bounded
  `Query` through `build_requests`, an exchange and `parse` to a `Series` or a
  `Table`, plus `search`, `describe` and `vintages`. The public operations are
  final: they refuse a source hosted mode may not serve before any request, and
  map each final status to the error taxonomy (401 and 403 to
  `CredentialError`, 404 to `SeriesNotFoundError`, 429 to `RateLimitError`, 5xx
  to `TransportError`, anything else to `ResponseError`).
- `pyeconomics.data.registry` (`ids()`, `get()`, `installed()`, `validate()`):
  providers register through the `pyeconomics.providers` entry-point group, and
  `validate()` reports each broken rule as `<id>: [<rule>] <detail>`. The
  released-provider ledger exists and is enforced; it is empty until the first
  providers ship.
- The transport: `HttpTransport` on urllib3 and the operating system's trust
  store, the only code that opens a socket, builds a URL or reveals a key. It
  refuses `http://` and every host outside a provider's allowlist, redirects
  included; caps response sizes, including decompressed ones; retries with
  exponential backoff and full jitter, honouring `Retry-After`; holds each
  provider to its declared limits with a sliding-window limiter; and raises
  scrubbed errors with no exception context. `ReplayTransport` serves recorded
  cassettes offline.
- Library and hosted mode (`pyeconomics.data.Mode`, `configure(mode="hosted")`):
  hosted mode refuses every source not classed hosted-safe or user-supplied at
  fetch, whatever called it.
- Cassettes and `scripts/record_cassettes.py`: recorded responses as canonical
  JSON, scrubbed of every key, credential parameter, header and cookie, kept to
  24 observations per series and 32 KiB, synthetic for a source that is not
  hosted-safe or forbids storage, and scanned for secrets. The shared provider
  contract suite replays them, and `pytest -m live` runs it against the real
  APIs.
- "Writing a provider" and a generated reference page per provider, built
  offline; a design spike shows a session-based source (Bloomberg's Desktop API)
  fits the contract unchanged.
- `urllib3` and `truststore` as runtime dependencies (`truststore` is skipped on
  Emscripten, where the browser handles TLS).
- The licence-aware cache and offline mode, `pyeconomics.data.cache`: a fetch from
  a source whose terms allow storage is kept in one SQLite file in the cache
  directory (created on the first write, owner-only, canonical JSON, never a
  pickle) and served within the provider's `ProviderInfo.ttl_seconds` or the
  user's `PYECONOMICS_TTL_<PROVIDER>`; a closed past vintage is kept until the
  1 GiB cap evicts the least recently used. A source or series whose terms forbid
  storage (FRED and ALFRED among them), and `user-supplied` data, has no cache
  path at all: no read, no write, no file. `configure(offline=True)` or
  `PYECONOMICS_OFFLINE=1` serves cached entries only, marks each record
  `served_offline` with its original retrieval time, and raises `OfflineError` on
  a miss; `search`, `describe` and `vintages` refuse to run offline. An entry that
  fails its SHA-256 or does not validate back into a frame is deleted and
  reported as `cache_entry_discarded`; a newer or foreign database is left
  untouched. `info()`, `entries()`, `clear()` and `path()` inspect it without
  returning a payload, `DataProvider.fetch_with_origin` returns the frame with a
  `DataSource` record, and `cache.memo()` serves repeats from memory within one call.
- The first four providers, registered in the `pyeconomics.providers` group:
  - `fred`: FRED and ALFRED. Series metadata, observations, search and vintage
    dates through API v1 (the key in the query string); `as_of`,
    `first_release` and `all` vintages through ALFRED's real-time periods; a
    whole release as a table through API v2 (`release:<id>`, the key in an
    `Authorization` header, paged by cursor). Each series' copyright tags set
    its notice: a pre-approval series, and every series sourced from Moody's,
    says its owner's permission is needed beyond personal use. `library-only`,
    never stored, and `llm_use` forbidden, as FRED's terms read.
  - `bls`: the Bureau of Labor Statistics. API v2 with the registration key in
    the request body, or keyless API v1 at its lower limits when no key is set;
    queries split into 50 series and 20 years (25 and 10 keyless); footnotes
    such as preliminary values kept as notes; the access date in the notice.
  - `bea`: the Bureau of Economic Analysis. NIPA, NIUnderlyingDetail, Regional
    and ITA tables and lines; thousands separators and BEA's `(NA)`-style
    markers parsed; every frame notes `revised_data`, because the API serves
    only current estimates.
  - `census`: the Census Bureau. ACS 1- and 5-year estimates for one place,
    the economic indicators time series and international trade, with the
    geography checked against an allowlist; a refused key is never followed to
    the page that echoes it.
- Frame metadata carries `notes`: what the source says about the data, each a
  snake_case code and a detail.
- Provider seams: per-request key placements (`KeySlot`,
  `Request.key_placement`), `DataProvider.sends_key` and
  `credentials.withheld()` for a source whose key is optional, rate limits that
  hold only without a key, paging (`DataProvider.next_page`),
  `ProviderInfo.follow_redirects`, and keyless and simulated recorder cases.
- `providers-live.yml`, the weekly live run of every provider against its real
  API in the locked-down `providers-live` environment, which opens one
  `provider-live` issue when it fails, and `providers-heartbeat.yml`, the daily
  check that the live run keeps succeeding.
- Live data bindings (ADR-0011 decision 16). A model declares
  `pyeconomics.core.Binding` values (an input field, a catalog concept, an optional
  transform, an as-of rule, a window and a vintage policy) in named profiles, and
  stays pure. `pyeconomics.bind(model_id, as_of=...)` resolves a profile through the
  catalog before the model runs, on real-time vintages by default, and returns a
  `Bound` of the values and one `DataSource` record per bound field, which
  `pyeconomics.run(model_id, bound)` puts in the result's manifest. Revised data
  (a policy that asks for the latest, or a source that keeps no vintages) is
  labelled `revised_data` on its record and in the result's warnings; an override
  replaces a bound value and is recorded as user-supplied; `concepts=` rebinds a
  field to a concept of the same unit kind and frequency. `registry.validate()`
  reports every structural binding problem under the `bindings` rule, and
  `pyeconomics.data.validate_bindings()` checks them against the catalog.
- The model card gains a "Data" section (each binding's concept, transform, as-of
  rule and vintage policy, and the licence classes and notices of the sources that
  can fill it), `registry.describe()` a `bindings` key, `Result.attributions()` the
  attribution and required notices of the data a result read, and
  `scripts/new_model.py --bound` a scaffold with an example binding.
- A frame note that describes the whole series (`revised_data`, `bls_keyless`) is
  repeated as a warning code on its `DataSource` record.

### Fixed

- The Ken French daily files are dated by calendar day, not by business day:
  they hold Saturday sessions before 1952, which a business-daily series refused,
  so no daily factor set or series could be read in full. The daily concepts are
  `daily` accordingly.
- The registry reads an extra's requirements with their environment markers: a
  package a marker leaves out of this Python is listed in `Provider.excluded`,
  the extra counts as installed without it, and validation and the smoke script
  accept the `MissingOptionalDependencyError` a model raises for it.
- `core.least_squares` no longer overflows when the response and the regressors
  are both tiny (subnormal): coefficients and errors scale back through the ratio
  of the scales, and a coefficient beyond the floating-point range raises
  DomainError. Ordinary inputs give the same results.
- `performance.brinson_attribution` no longer raises a math domain error when a
  period's portfolio return is within rounding of -100% beside a higher benchmark
  return: Carino's log ratio then comes from the two logarithms (#145). Inputs
  that ran before give the same results.
- Numeric unit markers reject Python and NumPy booleans; date fields reject
  numeric epoch timestamps, including array elements (#75).
- Registry validation requires units and bounds on numeric Literal fields (#81).
- Shared IRR recognizes roots at inclusive bracket endpoints without changing
  the smallest-root policy (#85); see the public erratum.
- A real-time bind of the funds rate, the target range or a Treasury yield no
  longer raises: ALFRED keeps no vintages of FRED's daily `EFFR`, `DFEDTARU`,
  `DFEDTARL`, `DGS10`, `DGS3MO` and `DFII10`, so those candidates are marked,
  skipped by a vintage request, and read by a binding as revised data, labelled.
- A binding read for the period containing a date now passes over a source that
  holds no observation up to that period's end, instead of picking it and failing.
- The Federal Reserve Board's SEP columns no longer carry a row label's footnote
  number (`core_pce_inflation_median_2026`, not `core_pce_inflation_4_...`).
- A concept search ranks a concept whose topic is a query word above one that
  only mentions it.

### Changed

- `scripts/smoke.py --extras` runs every model that names an extra, not only the
  first of each domain; release-smoke installs an extra's requirements with their
  environment markers.
- The `fed_board` provider labels the GSW betas as dimensionless decimals (they
  are coefficients in decimal rate units, some of several hundred percentage
  points), and the `damodaran` provider's implied premium file now also carries
  the S&P 500's year-end level, its dividends plus buybacks and the analysts'
  expected growth.
- A bind of a model with several calculations needs `calculation=...` and reads
  only the bindings that calculation's fields take.
- **Breaking for anything that parses manifests:** the manifest moves to schema 2.
  `schema_version` is 2 and `data_sources` is a list of `DataSource` records
  (always empty before) in canonical form, sorted by field. The manifest still holds
  no clock of the run, host, user, path or environment value; a record's retrieval
  time is a fact about the data. `result_sha256` and `inputs_sha256` keep their
  definitions, so a model that reads no data has the same hashes as before.
- `registry.describe()` and `describe()` gain a `bindings` key before `extra`; the
  model-pages generator and `registry.describe` list the sources of a bound model's
  concepts, importing the data layer only for such a model.
- When the resolver can read nothing, a candidate skipped because it keeps no
  vintage no longer hides why the one that could not answer: a missing key still
  raises `CredentialError` and an empty cache offline still raises `OfflineError`,
  where a request for a vintage raised a generic `DataError`.
- Begin the Phase 3 baseline at `1.0.0a2.dev1`.
- `foundations.time_value`, `corporate.capital_budgeting` and
  `performance.return_measurement` advance from model version 1 to 2 for the
  IRR endpoint correction. Permanent model ids remain unchanged.

### Security

- certifi, which the `sdmx` and `yfinance` extras install, moves to 2026.10.19
  for PYSEC-2026-4320; its MPL-2.0 licence is unchanged.

## [1.0.0a1] - 2026-10-13

### Fixed

- US 30/360 long first-period accrual and discount times in bond pricing,
  duration and convexity (#89). The three models advance to version 2 and the
  development package to `1.0.0a1.dev2`; see the public erratum for affected
  results and a reproducible example.

### Added

- Release preparation for the first PyPI alpha, with a deterministic released-id
  ledger and read-only completeness check guarding all 32 permanent model ids.

- A fresh `1.0.0a1.dev3` TestPyPI rehearsal and readiness audit after the
  US 30/360 correction and Python 3.15 support; the rejected dev1 gate is
  preserved separately for traceability.
- The `1.0.0a1` readiness-gate evidence and draft release notes, plus an
  offline-tested `scripts/checks/python_floor.py` to re-check the newest
  NumPy and SciPy Python floors against ADR-0010 before a release.
- The documentation preview introduction now names all 32 models' domains.

- Three models through the `risk` and `econometrics` entry points, which
  complete the 32-entry data-free launch catalog:
  - `risk.value_at_risk`: VaR and expected shortfall as positive losses, as
    decimals and in money, by the parametric normal, Cornish-Fisher (modified
    VaR and the matching modified ES), historical (with a stated quantile
    rule), seeded Monte Carlo (normal or Student-t, with standard errors) and
    RiskMetrics EWMA methods, over a horizon by the square-root-of-time rule.
  - `risk.var_backtest`: Kupiec's proportion-of-failures test,
    Christoffersen's independence and conditional coverage tests, and the
    Basel Committee's traffic light with Table 2's plus factors, from a series
    of exceptions or from P&L against VaR.
  - `econometrics.ols`: ordinary least squares over statsmodels with
    classical, HC0-HC3 and Newey-West HAC standard errors, and the 0.2.x
    diagnostics (Durbin-Watson, Breusch-Pagan, Jarque-Bera, the omnibus test,
    Ramsey RESET and a VIF per regressor), with a residuals-against-fitted
    chart. Its golden cases reproduce NIST's certified results for Norris,
    Pontius, Longley, Wampler1 and Wampler2.
- The `econometrics` extra installs statsmodels (`pip install
  'pyeconomics[econometrics]'`), and `all` includes it. Without it,
  `econometrics.ols` raises `MissingOptionalDependencyError` naming the extra;
  importing pyeconomics never imports statsmodels.
- Five models through the `portfolio` and `performance` entry points:
  - `portfolio.mean_variance`: portfolio expected return and risk from weights
    and a covariance matrix (or volatilities and correlations), Merton's
    closed-form minimum-variance frontier with short sales, and the
    minimum-variance and tangency portfolios with the capital market line's
    slope. Covariance matrices are checked symmetric and positive definite.
  - `portfolio.utility`: mean-variance utility, the utility-maximizing risky
    share, the certainty equivalent of a gamble under constant relative risk
    aversion, and the Kelly fraction of a discrete bet or a continuous asset,
    with a fractional multiplier.
  - `performance.return_measurement`: time-weighted, money-weighted (periodic
    or dated flows) and Modified Dietz returns, optionally annualized.
  - `performance.risk_adjusted`: Sharpe, Sortino, Treynor, Jensen's alpha,
    beta, information ratio and tracking error, M², Calmar and up- and
    down-capture ratios, each convention stated on the model card.
  - `performance.brinson_attribution`: Brinson-Hood-Beebower and
    Brinson-Fachler allocation, selection and interaction effects, single
    period and linked over periods with Carino's method.

  Every output is a formula result for the inputs the user supplies, not
  investment advice. `pyeconomics.core` adds `compound_return`,
  `annualized_return` and `has_spread`.

- Seven models through the `equity`, `corporate` and `accounting` entry points:
  `equity.dividend_discount`, `equity.free_cash_flow`,
  `corporate.cost_of_capital`, `corporate.capital_budgeting`, `corporate.leverage`,
  `accounting.financial_ratios` and `accounting.scoring_models`, with cited
  golden cases, invariant tests and generated model cards.

- A Sphinx documentation preview with generated model cards, an executed
  tutorial, Sybil-tested examples and a warnings-as-errors CI build. Read the
  Docs version `main` previews 1.0 while `stable` and `latest` keep serving 0.2.x.

- The first catalog models, registered through the `foundations` entry point
  in the `pyeconomics.models` group:
  - `foundations.time_value`: present and future values of sums, level and
    growing annuities and perpetuities; the five-key solve for periods, rate,
    present value, payment or future value; NPV and IRR; XNPV and XIRR of
    dated cash flows (ACT/365 Fixed); and level-payment amortization
    schedules.
  - `foundations.returns`: holding-period returns; arithmetic, geometric and
    harmonic means; annualized, log and real (exact Fisher) returns.
  - `foundations.risk_statistics`: sample volatility and its annualization,
    semideviation below the mean and below a target, adjusted skewness (G1)
    and excess kurtosis (G2), and maximum drawdown with its peak and trough.
  - `foundations.hypothesis_tests`: one-sample, two-sample (pooled and Welch)
    and paired t tests, the z test, and chi-square and F tests of variances,
    from summary statistics, with p-values, critical values and confidence
    intervals.
  - `foundations.simulation`: seeded Monte Carlo of geometric Brownian motion,
    with antithetic variates, and the nonparametric bootstrap.
- The fixed-income catalog models, registered through the `fixed_income` entry
  point in the `pyeconomics.models` group, on the Step 2 date layer:
  - `fixed_income.bond_pricing`: full and flat price and accrued interest from
    a yield (street convention, or the Treasury's simple interest over the
    first fraction of a period), with regular, short-first and long-first
    coupon periods under ACT/ACT (ICMA), US 30/360 and 30E/360; the yield to
    maturity from a flat or full price; the yield to a call; and the yield to
    worst over a schedule of calls. It reproduces every price example in
    31 CFR Part 356, Appendix B, section II.
  - `fixed_income.money_market`: bank discount rate to and from price
    (ACT/360), the money-market (CD-equivalent) yield, the Treasury investment
    rate with its formula for bills of more than half a year, and the
    effective annual and holding-period yields.
  - `fixed_income.curve_bootstrap`: spot rates, discount factors and one-period
    forwards bootstrapped from par yields, par yields and forwards from spot
    rates, and the forward rate between two maturities.
  - `fixed_income.duration`: Macaulay and modified duration, effective and
    key-rate duration off a spot curve, and DV01.
  - `fixed_income.convexity`: analytical and effective convexity and the
    duration-and-convexity price-change estimate beside full repricing.
  - `fixed_income.credit_spread`: expected loss, the credit triangle between
    spread and hazard rate, survival probabilities and the approximate excess
    return from a spread.
- The derivatives catalog models, registered through the `derivatives` entry
  point in the `pyeconomics.models` group. Their outputs are formula values
  for the inputs given, not trading advice:
  - `derivatives.forwards`: forward prices by cost of carry (income and
    convenience yields, storage costs, and known income or storage as present
    values), the value of an existing long or short forward, and forward
    exchange rates by covered interest parity with money-market interest on
    each currency's day count, with the forward points.
  - `derivatives.interest_rate_swap`: the value to the fixed payer and
    receiver, par swap rate and annuity factor of a single-curve swap, from
    accrual fractions and discount factors, accrual fractions and a zero
    curve, or payment dates on a day count and a zero curve.
  - `derivatives.black_scholes_merton`: European calls and puts with a
    continuous dividend yield, with delta, gamma, vega, theta, rho, dividend
    rho and the put-call parity residual, and the implied volatility by a
    bracketed solver over [0.001, 5] that returns null with a warning outside
    the no-arbitrage bounds.
  - `derivatives.binomial_tree`: Cox-Ross-Rubinstein trees of up to 5,000
    steps for European and American calls and puts with a dividend yield, with
    delta and gamma from the tree.
  - `derivatives.futures_fx_options`: Black-76 options on futures and
    Garman-Kohlhagen currency options, each with Greeks (a rho for each
    currency's rate) and implied volatility.
- The international catalog model, registered through the `international`
  entry point: `international.parity_conditions`, with covered and uncovered
  interest parity, relative and absolute purchasing power parity, the
  international Fisher effect and the real exchange rate and its change.
- Golden files for the six models, citing Hull (2018), Haug (2007), Black and
  Scholes (1973), Black (1976), Garman and Kohlhagen (1983), Cox, Ross and
  Rubinstein (1979) and identities; property tests for every invariant,
  cross-entry tests against `derivatives.black_scholes_merton` and
  `derivatives.forwards`, and oracle tests against QuantLib and vollib, which
  joins the test dependency group.
- `pyeconomics.core.curves`: zero-rate interpolation (linear, flat beyond the
  nodes, one time or many), discount factors off a zero curve, forward rates and par rates, for
  the fixed-income models and Step 9's swap valuation.
- `pyeconomics.core.cashflows` (growth, annuity and perpetuity factors,
  present values summed without overflow, and the IRR) and
  `pyeconomics.core.descriptive` (corrected two-pass mean and variance,
  semideviations, G1 and G2, maximum drawdown), the numerics later domains
  share.
- Golden files for the five models, citing Microsoft's Excel function
  examples, NIST's StRD and e-Handbook, Glasserman (2003) and Efron and
  Tibshirani (1993); property tests for every invariant; SciPy oracle tests.

- Date arithmetic with end-of-month rules, six day-count conventions including
  irregular ICMA coupon periods, backward coupon schedules with short or long
  front stubs, and five holiday calendars with business-day adjustments.
- `holidays>=0.106` as an audited runtime dependency; QuantLib as a test-only
  oracle for day counts, schedules and calendars. The installed-wheel and
  Pyodide smoke checks exercise the date layer.
- Governance and community files: README with status banner and notices,
  CONTRIBUTING, Contributor Covenant 3.0 Code of Conduct, SECURITY policy,
  CITATION.cff, CODEOWNERS, issue forms, defect-class labels, `AGENTS.md` and
  `CLAUDE.md` for coding agents, and funding hooks (`.github/FUNDING.yml`,
  `funding.json`).
- ADR-0008, numerical conventions: decimal rates, the unit vocabulary and
  default bounds, compounding, day counts and calendars, tolerances, seeded
  randomness, arrays and tabular data, pandas 3 semantics, non-finite and
  undefined results, root finding, canonical JSON numbers, the error and
  warning taxonomy, and the runtime floors.
- `pyeconomics.core`, the date-free conventions: unit kinds with `Annotated`
  markers (`Rate`, `Money`, `Years` and the rest) that export `x-unit` and
  reject NaN and infinity; percent and basis-point converters and
  formatting; `Frequency`, `Compounding` and rate and discount-factor
  conversions; `Tolerance`; seeded `PCG64` generators; a bracketed Brent
  root finder; and the exceptions (`PyeconomicsError` and its subclasses)
  and warnings (`ModelWarning`, `PyeconomicsDeprecationWarning`, a
  `FutureWarning`).
- Runtime dependencies: pydantic 2.12, NumPy 2.4, SciPy 1.18 and pandas 3.0
  or later (floors Pyodide 314.0.7 can satisfy), with reviewed licence
  exceptions for numpy, scipy, pandas and python-dateutil.
- `scripts/smoke.py` and a `pyodide` CI job that installs the wheel in
  Pyodide 314.0.7 and runs it, beside the clean-venv run in the package job.
- The model specification: `ModelSpec` with `Reference`, `Evidence`,
  `CostClass`, `Invariant`, `Example`, `ChartSpec`, `ChangelogEntry` and
  `Alias`; the `@model` decorator; and `Model` objects that validate their
  inputs, run a pure `compute` and validate their outputs. `ModelInputs` and
  `ModelOutputs` are frozen, closed to unknown fields and reject NaN and
  infinity. Array fields (`RateArray`, `MoneyArray`, `DateArray` and the rest)
  accept lists, tuples, NumPy arrays, pandas and Polars columns and Arrow
  streams. A family of formulas is a discriminated union on `calculation`.
- `pyeconomics.registry` with `ids`, `get`, `models`, `domains`, `resolve` and
  `validate`. Models register through the `pyeconomics.models` entry-point
  group; discovery is lazy, ordered, and fails closed on a duplicate id or
  alias, a malformed entry point or a module that fails to import. An alias
  resolves to its canonical model and warns with
  `PyeconomicsDeprecationWarning`. `validate()` rejects an incomplete
  specification with one line per problem, each naming the model and the rule,
  and checks the released-id ledger (ADR-0003).
- `pyeconomics.core.collect_warnings`, which the runner installs so `warn()`
  records into the result; outside a run `warn()` still issues the warning.
- Purity guards for `src/pyeconomics/models/`: the `model-purity` semgrep rule
  (no I/O, clock, environment, network, print, logging or global randomness)
  and an import allowlist test.
- Results: `pyeconomics.run(model_id, inputs=None, /, **fields)` and
  `pyeconomics.run_batch(model_id, rows)` return an immutable `Result` (or
  `BatchResult`) holding the inputs, the outputs, the warnings the model
  recorded and a manifest. A batch takes a pandas or Polars DataFrame, an
  Arrow PyCapsule stream or an iterable of mappings, at most 100,000 rows.
  `Result` converts to a dict, canonical JSON, pandas, Polars, Arrow and
  Parquet; Polars and pyarrow stay optional and are named in the error when
  missing. A table has `inputs.<field>`, `outputs.<field>` and `result_sha256`
  columns, and a single result's Arrow and Parquet output carries its manifest
  in the schema metadata (`pyeconomics.manifest`).
- The manifest: schema version, model id and version, the versions of
  pyeconomics, NumPy, SciPy, pandas and pydantic, the seed and bit generator
  of a stochastic model, an empty `data_sources` list for Phase 3, and the
  SHA-256 of the canonical JSON of the inputs and of the result body. It holds
  no clock time, host, user, path or environment value, so two runs of the same
  inputs give the same bytes.
- `pyeconomics.core.canonical_json`: RFC 8785 canonical JSON, implemented with
  the standard library and checked against the RFC's number samples, its
  key-sorting example and the `rfc8785` package.
- `pyeconomics.core.input_schema` and `output_schema`: JSON Schema 2020-12 for
  every model, with a stable `urn:pyeconomics:model:<id>:<version>:input|output`
  `$id`, `x-unit` on every numeric field, bounds, descriptions, examples, and a
  `oneOf` with a `discriminator` mapping for families of calculations.
- `pyeconomics.registry.describe(id)`: one JSON-ready description of a model
  (specification, both schemas, the card's Markdown) for Phase 4's registry
  export.
- Model cards (`ModelCard`, `Result.card()`): title, formula, variables tables,
  assumptions, limitations, evidence status, a worked example, references, a
  curriculum-mapping placeholder, the changelog and a notice, rendered as MyST
  Markdown.
- `Result.plot()` builds Plotly figures from a model's chart specifications.
  Plotly is the new `plot` extra (also in `all`) and is imported on demand;
  without it the error names `pyeconomics[plot]`.
- `scripts/smoke.py` validates the registry and runs one model per registered
  domain twice, requiring identical results (`--all`, `--min-domains N`,
  `--extras`); `release-smoke.yml` runs it, from the release's own tag and
  outside the checkout, with `--min-domains 11`.
- Test-only dependencies: `rfc8785` and `jsonschema` (oracle and validator),
  `plotly`, and `polars` and `pyarrow` (so the conversions are tested against
  the real libraries).
- The verification harness every catalog model must pass (test-only, not part of
  the wheel). Golden files (`tests/golden/<domain>/<name>.toml`, format in
  `tests/golden/README.md`) hold cited cases with edge cases and per-output
  tolerances, are read with `tomllib` only and reject unknown keys; the harness
  requires a file for every registered model, three cases with an edge case or a
  recorded reason, a source and locator for each case, and outputs within
  ADR-0008's tolerance through `pyeconomics.run`. A citation guard rejects the
  CFA Program curriculum and allows the Financial Analysts Journal. The
  `invariant` and `oracle` pytest markers, and a meta-test that holds every
  declared invariant to a marked property test. `tests/strategies.py` generates
  valid inputs from a model's fields, and a contract suite fuzzes every
  registered model for bounds, documented errors, determinism and round trips.
  `scripts/checks/coverage_floors.py` holds branch coverage to 95% on `core/` and
  90% on `models/` in CI, and `scripts/new_model.py <id>` scaffolds a model, its
  golden file and its property test. CONTRIBUTING and the pull request template
  carry the mechanics and a model checklist.

### Changed

- CI now tests Python 3.15 final on Ubuntu, Windows and macOS alongside
  Python 3.12-3.14, with its matching package classifier (ADR-0010, #65).
  CI pins uv 0.13.0 to obtain the final interpreter builds. The minimum
  Python floor remains 3.12; the development package advances to
  `1.0.0a1.dev3` for a fresh alpha readiness candidate.

- The version on `main` is `1.0.0a1.dev1`, the milestone it builds towards
  (Phase 2's version rule); `CITATION.cff` names the same version.
- `import pyeconomics` exposes `pyeconomics.registry`, so it now imports
  `pyeconomics.core` (pydantic, NumPy, SciPy and pandas). It still discovers no
  model.
- `pyeconomics.core.warn` moved to `pyeconomics.core.context`; the import from
  `pyeconomics.core` is unchanged. `ModelNotFoundError` lists close matches, and
  `RegistryError` carries its `problems`.

## [1.0.0.dev1] - 2026-10-07

The 1.0 skeleton and its publishing pipeline, released to TestPyPI only.

### Added

- `src/pyeconomics/` package skeleton with a typed marker, version
  `1.0.0.dev1` read through `importlib.metadata`, and the ADR-0002 extras as
  empty placeholders.
- A PEP 621 `pyproject.toml` on the `uv_build` backend, requiring Python 3.12
  or later, with `uv.lock` and an exported `pylock.toml`.
- Architecture decision records ADR-0001 to ADR-0007, ADR-0009 and ADR-0010.
- Per-step security gate run by prek: gitleaks, bandit, semgrep with project
  rules, `pip-audit` and a runtime licence allowlist, mirrored in CI with
  trufflehog, CodeQL, zizmor, dependency review and OpenSSF Scorecard.
- Quality toolchain: ruff with every rule family, mypy strict, pytest with
  hypothesis, syrupy, pytest-benchmark, branch coverage, pytest-socket and
  doctests.
- CI on Ubuntu, Windows and macOS for Python 3.12 to 3.14, with package,
  lockfile, pull-request-title and DCO checks.
- Release workflow publishing through PyPI Trusted Publishing with
  attestations, and a post-publish install smoke test.

### Changed

- Licence: Apache-2.0 from 1.0. Releases up to and including 0.2.x remain MIT.
- The repository moved to `pyeconomics-dev/pyeconomics`.

### Removed

- The 0.2.x code from `main`; it continues on `legacy/0.2.x`.

[Unreleased]: https://github.com/pyeconomics-dev/pyeconomics/compare/v1.1.0...HEAD
[1.1.0]: https://github.com/pyeconomics-dev/pyeconomics/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/pyeconomics-dev/pyeconomics/compare/v1.0.0rc2...v1.0.0
[1.0.0rc2]: https://github.com/pyeconomics-dev/pyeconomics/compare/v1.0.0rc1...v1.0.0rc2
[1.0.0rc1]: https://github.com/pyeconomics-dev/pyeconomics/compare/v1.0.0b1...v1.0.0rc1
[1.0.0b1]: https://github.com/pyeconomics-dev/pyeconomics/compare/v1.0.0a2...v1.0.0b1
[1.0.0a2]: https://github.com/pyeconomics-dev/pyeconomics/compare/v1.0.0a1...v1.0.0a2
[1.0.0a1]: https://github.com/pyeconomics-dev/pyeconomics/compare/v1.0.0.dev1...v1.0.0a1
[1.0.0.dev1]: https://github.com/pyeconomics-dev/pyeconomics/tree/v1.0.0.dev1
