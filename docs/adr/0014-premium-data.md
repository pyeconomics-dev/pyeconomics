# ADR-0014: Premium data

- Status: Accepted
- Date: 2026-12-01
- Deciders: Nathan Ramos, CFA (maintainer)
- Parent: ROADMAP §4 6.1–6.6; §5 "Data licensing policy", "Security &
  privacy strategy" and "Legal & brand guardrails" ("Affiliate disclosure",
  "No securities referrals"); §6 "Out of Scope"
- Extends, by addition only: ADR-0002 (the `bloomberg` extra and the
  provider extras), ADR-0011 decisions 7, 9, 12, 14 and 15 (terms, the
  provider contract, the key chain, the cache and the catalog's tiers)
- Amended 2026-12-03 (Phase 6 roadmap): a new Step 7 (Pyeconomics LLC) moved
  every later Phase 6 step up by one; the step numbers below follow it.

## Context and problem

Phase 6 opens premium data on the user's own machine. A user who pays for
data (a Bloomberg Terminal, a commercial API plan, OpenBB's configured
providers) binds pyeconomics' cited models to it on every local surface
(Python, the CLI, the local REST API and MCP server, the local app) under one
fallback policy, while the hosted service never sees a key or a licensed
value. It ships as the next minor release, expected `1.1.0`.

Seven earlier decisions constrain the answer:

- **ADR-0001** integrates OpenBB: an optional meta-provider and a pyeconomics
  extension, never a hard dependency and never an AGPL OpenBB extension.
- **ADR-0002** gives each provider's client an extra, keeps `[bloomberg]` to
  "the pure-Python side only; never `blpapi`", and keeps Bloomberg's index and
  every non-PyPI URL out of published metadata.
- **ADR-0004** holds every runtime dependency to its licence allowlist,
  excludes AGPL OpenBB extensions by name, and says `blpapi` is never a
  dependency.
- **ADR-0005** defines the five classes. `byok` and `premium-local` sources
  run on the user's machine only; the hosted service never serves them, except
  from Phase 8 a per-request pass-through a vendor allows.
- **ADR-0011** fixed the terms each provider declares, `llm_use`, the provider
  contract, the HTTP transport, the key chain, redaction, the cache, the
  catalog, bindings, recorded responses and live verification.
- **ADR-0012** decisions 13 and 14 gate MCP and the AI narrative on
  `llm_use`: a `forbidden` source is skipped, an `unclear` one runs only with
  the user's out-of-band opt-in.
- **ADR-0013** decisions 9 and 16 fix the one Content Security Policy and the
  local app the settings page joins; decision 19 fixes the dogfooding sample
  the release round extends.

Phase 3 already built much of what this phase needs: the `byok` and
`premium-local` classes; `Access.SESSION` for a source that is not HTTP;
`ProviderInfo.platforms`, which `fetch` enforces; `never_paid`;
`data.get(strict=True)`; the fallback chain in every `DataSource` record;
`Tier.PREMIUM`; a Bloomberg spike that runs a session provider over a fake
session (`tests/providers/test_bloomberg_spike.py`); and the registry's
`llm-use` rule, which refuses `allowed` for any `byok` or `premium-local`
source (`src/pyeconomics/data/providers/rules.py`).

The parent roadmap contradicts itself in four places this record settles: §4
6.2 asks for intraday bars and ticks, which §6 excludes in every phase; 6.2's
"registers only on Windows" would hide the provider from the documentation and
the site, which are generated from the registry; 6.2's YAML mapping registry
would be a second catalog format beside the Python modules ADR-0011 decision 15
ships; and 6.3's `${VAR}` placeholders would be a second way to name a secret.

Several of this phase's choices become public API at the next release and can
change only in 2.0.0 (ADR-0003): the credential parts and aliases, the
settings, the `quota-exceeded` problem, the `vendor` tier, `strict` on every
surface, the record types, and every provider and concept id. Sixteen build
steps would otherwise each choose their own key handling, quotas, storage,
testing and boundary.

The facts the decisions rest on, re-read on 2026-12-01 (a fact that could not
be read is marked TBD; the Phase 6 roadmap's reading of 2026-11-30 is named
where it still stands):

- **Tiingo.** Terms of Use "Last Updated Date: November 5th, 2026" [S1]. The
  site refused automated reads (HTTP 403), so the text was read from the
  Internet Archive's capture of 2026-11-11. A Starter (free) or trial plan may
  not keep Tiingo data or derived products "in any persistent or durable
  storage", only "transiently in volatile memory or in a temporary,
  non-persistent cache" (§1.6(a)). Section 1.7(b) permits "providing Tiingo
  Data ... to an AI model in a prompt, file, retrieval step, or tool call" on
  every plan, if the model runs at an "Approved Inference Provider" (zero data
  retention, or training turned off), nothing trains on the data, and no
  output given to third parties contains it. Section 1.7(c) lets only Power
  and Power Commercial plans "create, train, fine-tune, validate, backtest,
  operate" predictive models, a term that covers statistical, econometric and
  regression models; "Starter Plans and Trial Plans do not include this
  right." Section 1.7(d)(ii) asks an Enterprise licence of an "AI Developer"
  that makes Tiingo data available to its own users through tool calls or
  plug-ins. Its Developer Program admits software in which "each user must
  have their own API token", forbids tracking users' API usage metadata
  unless opt-in, and asks that "Tiingo must be clearly attributed as the data
  source" [S2]. Starter is free (50 requests an hour, 1,000 a day, 500 unique
  symbols a month); Power is $30 a month, billed monthly (10,000 an hour,
  100,000 a day); every self-serve plan is "Internal Use Only" [S2]. The key
  goes in `Authorization: Token <key>` or `?token=`; no rate-limit status or
  header is documented [S2].
- **Massive (formerly Polygon).** Individuals Terms of Service of
  2026-11-24 and Market Data Terms of Service of 2026-11-03 [S3]: "solely for
  your own personal, non-commercial, and non-business purposes"; "build and
  run your own personal applications"; credentials usable "in systems you
  control"; the licence does not let a user "develop or provide a service or
  application to other users"; data may be stored and is deleted within 30
  days after the licence ends; no training, and an AI tool "may process the
  Information only on your behalf". Paid plans read "Individual use only";
  business plans start at $2,499 a month [S4]. The free plan allows 5 calls a
  minute and answers 429 with no quota header; Starter at $29 a month is the
  roadmap's reading of 2026-11-30, because the official plan table did not
  render [S4]. The key goes in `Authorization: Bearer <key>` or `?apiKey=`.
- **Alpaca.** Its Terms and Conditions (a PDF dated 2021-08-31) allow use
  "solely for your own personal and non-commercial purposes" and ask "30 days
  advance written notice prior to making such User Application available to
  others"; the document names no notice address [S5]. Basic is free (IEX in
  real time, the consolidated feed older than 15 minutes, history from 2016,
  200 calls a minute); Algo Trader Plus is $99 a month (10,000 a minute). The
  key is two parts, `APCA-API-KEY-ID` and `APCA-API-SECRET-KEY`; historical
  crypto needs none; a 429 carries `X-RateLimit-Limit`, `-Remaining` and
  `-Reset` [S5]. Alpaca Securities is a registered broker-dealer [S5].
- **Financial Modeling Prep.** Its site refused automated reads on
  2026-12-01 (HTTP 403), so its terms of 2026-11-17 and prices stand as the
  roadmap read them on 2026-11-30 and are re-read by Step 11 in a browser
  before its provider is written: personal, non-business and non-commercial
  use; keys usable with "an Official FMP Integration"; an AI Use Policy that
  allows personal use with AI assistants and bars relaying a key to a
  third-party AI system; 250 calls a day free; Starter at $29 billed monthly
  ($19 billed yearly) [S6].
- **EODHD.** Terms undated [S7]: a non-professional user may "store,
  manipulate, and analyze the data for private, non-commercial purposes";
  no reselling, redistributing, displaying or sharing access; no clause on
  artificial intelligence or attribution. Free: 20 calls a day; EOD Historical
  All-World: $19.99 a month (100,000 calls a day, 1,000 a minute). The key is
  the `api_token` query parameter only. Each answer carries
  `X-RateLimit-Limit` and `X-RateLimit-Remaining`; 429 with `Retry-After` per
  minute; 402 when the day's calls run out; `/api/user` reports usage at no
  cost [S7].
- **Finnhub.** Terms undated [S8]: "All plan listed on Finnhub website is
  strictly for personal use unless explicitly stated otherwise"; personal
  plans exclude business use and named classes of user; data is deleted when a
  subscription ends; no redistribution of data or derived results without
  approval; no clause on artificial intelligence or attribution. The pricing
  page did not render; $49.99 billed quarterly is the roadmap's reading of
  2026-11-30. The key goes in `X-Finnhub-Token` or `?token=`; 429, and 30
  calls a second on every plan [S8].
- **Alpha Vantage.** Terms PDF, undated [S9]: personal, non-commercial use
  "unless you and Alpha Vantage have agreed otherwise in writing", with named
  affiliations counting as commercial; no clause on storage, artificial
  intelligence or attribution; the economic-indicator and commodity endpoints
  "use the FRED API" under FRED's terms. Free: 25 requests a day; $49.99 a
  month for 75 a minute. Its support page offers "unlimited API requests for
  verified open-source or educational projects" and publishes no way to apply
  [S9]. The key is the `apikey` query parameter only.
- **Nasdaq Data Link.** Its terms page answered 404 on 2026-12-01: TBD,
  re-read by Step 11. Nasdaq's own Python client sends the key in an
  `x-api-token` header and reads `NASDAQ_DATA_LINK_API_KEY` [S10]. Limits with
  a key: 300 calls per 10 seconds, 2,000 per 10 minutes and 50,000 a day, from
  a summary of its documentation [S10].
- **Twelve Data.** Terms "Last updated: November 28, 2026" [S11]: a licence to
  "process, and store Data solely for Internal Use" (§2.2(a)), and to "Use
  Data for Non-Display Use only as permitted by your subscription tier"
  (§2.2(d)), where non-display use is "any use of Data that does not involve
  displaying the Data to natural persons". Its pricing page grants "Internal
  non-display" use only on Basic (free, "not licensed for commercial use") and
  Ultra (from $329 a month, $274 billed yearly); Grow (from $29 a month) and
  Pro grant "Internal display data access" [S11]. Feeding a model is
  non-display use.
- **Batch 2.** Databento: a key of 32 characters starting `db-`, read from
  `DATABENTO_API_KEY` by its client; its terms page rendered no text, so its
  storage and AI clauses, prices and credits are TBD [S12]. Interactive
  Brokers: its API page refused automated reads (TBD); `ib_async` 2.1.0
  declares "Other/Proprietary License" in its classifiers and pins `tzdata`
  below 2026; `ibapi` on PyPI is a 2020 release under IB's non-commercial
  licence [S13]. Trading Economics: "a limited, personal, nontransferable,
  revocable license to analyse data", a non-refundable trial of 100 requests
  and 100,000 data points, and its own MCP server; prices TBD [S14]. FactSet:
  authentication and prices TBD; `fds.sdk.*` is Apache-2.0 [S15].
- **Deferred whatever the accounts.** `lseg-data` 2.1.1 requires
  `pandas<3.0`; `wrds` 3.5.0 requires `pandas<2.3` and `psycopg2-binary`,
  labelled LGPL; `morningstar-data` 1.13.0 requires `pandas<3` [S16].
  Macrobond's Master Subscription Licence Agreement (2026-02-03) bars using
  "the Data directly or in conjunction with any third party software to set up
  recurring, systematic or automated downloading", outside its Data Feed
  Service, and its use with an AI system unless its AI policy permits; its
  trial agreement (2026-10-13) defines an AI system to include an "agent, MCP
  client" [S17].
- **Bloomberg.** `blpapi` 3.26.10.1 is absent from PyPI and served by
  Bloomberg's index and by conda-forge (3.26.10.1, licence
  `LicenseRef-Bloomberg-BLPAPI`). Its wheels are `py3-none` for win_amd64,
  win32, macosx_11_0_arm64 and manylinux2014_x86_64, require Python 3.10 or
  later, bundle the C++ runtime and declare "Other/Proprietary License"; the
  licence permits "to use, publish, or distribute copies" and refuses
  "modifying, adapting, reverse engineering" [S18]. `blpapi.test` in 3.26.10.1
  holds `createEvent`, `appendMessage`, `deserializeService`,
  `serializeService`, `createTopic` and `getAdminMessageDefinition` [S18]. The
  Core Developer Guide gives 400 fields per reference request and 25 per
  historical request, and `ResponseError`s of category `LIMIT` with
  `DAILY_LIMIT_REACHED` and `MONTHLY_LIMIT_REACHED` [S19]. Bloomberg publishes
  no numeric limits; Columbia's library guide gives "500,000 hits/per day"
  and UBC's says "Bloomberg does not recommend more than 5000 to 7000 unique
  identifiers per month" [S20]. No official Bloomberg document describing BQL
  (`//blp/bqlsvc`) for the Desktop API was found [S19]. The trademark notice
  lists BLOOMBERG, BLOOMBERG ANYWHERE and BLOOMBERG TERMINAL [S21]. No public
  Bloomberg term on artificial intelligence was found; the Terminal agreement
  is not public (TBD).
- **xbbg.** 1.8.1 (2026-11-04), Apache-2.0, requires Python 3.11 or later,
  wheels for CPython 3.11 to 3.15 (and the free-threaded 3.14t and 3.15t) on
  win_amd64, manylinux_2_28_x86_64 and macOS universal2; its one dependency is
  narwhals (2.30.0, MIT, pure Python) [S22]. "blpapi is **not** required as a
  Python dependency": it needs only Bloomberg's runtime library, which a
  Terminal's Desktop API installs, and connects to `localhost:8194` by
  default. It provisions a runtime into its own cache only when a source is
  configured (`XBBG_SDK_SOURCE`, `provision_sdk`); it keeps a field cache
  whose snapshots it writes to disk; and it ships `xbbg.testing`
  (`create_mock_response`, `mock_engine`) [S22].
- **OpenFIGI.** API v3, `X-OPENFIGI-APIKEY`; `/v3/mapping` 25 requests a
  minute and 10 jobs a request without a key, 250 and 100 with one; search 5
  and 20 [S23]. Its terms (2018-11-27) dedicate "FIGI Identifiers to the
  public domain" [S23].
- **OpenBB.** `openbb` 5.0.0 and `openbb-core` 2.0.1 are Apache-2.0,
  `>=3.10,<4`, with no later release [S24]. The AGPL-3.0-only extensions
  (`openbb-fmp`, `-tiingo`, `-intrinio`, `-alpha-vantage`,
  `-tradingeconomics` 1.6.1, `-polygon` 1.5.1) pin `openbb-core` below 2.0;
  `openbb-yfinance` 2.1.0 is AGPL-3.0-only on `openbb-core` 2.0.1 [S24]. The
  full bundle needs `pywry`, which requires Python below 3.15 [S24].
  `openbb-core` loads the `openbb_core_extension` entry-point group and
  accepts a `Router`, a FastAPI app or an `APIRouter`; `OPENBB_AUTO_BUILD`
  (true by default) rebuilds its static package when extensions change, and
  `openbb-build` runs it [S24]. Its run-time requirements include `aiohttp`,
  `fastapi`, `pydantic`, `requests`, `ruff`, `uvicorn` and `websockets` [S24].
  Its stewardship passed in 2026 to the OpenBQ Foundation, which BrightQuery
  funds; `pro.openbb.co` now redirects to BrightQuery's Workspace, and the
  Workspace code is to be stewarded by FINOS [S25].
- **PyYAML** 6.0.4 (2026-11-20) ships CPython 3.15 wheels [S26].

## Decision drivers

- **Licensed data stays on the licensed machine.** Hosted mode, the hosted
  image and the snapshot set never hold a `byok` or `premium-local` source,
  its client or its key (ADR-0005).
- **No licensed value or key reaches an agent's session, the repository or
  anything pyeconomics hosts.** A coding agent's session sends what it reads to
  a language model's provider, a third party.
- **One contract for every vendor.** Keys, quotas, storage, notices and the
  boundary are written once, before the first vendor, and a provider appears
  on every surface through the registry alone.
- **Each vendor's own terms, read again and dated.** No vendor ships on
  another's reading, and the terms page decides the class, `llm_use`, storage
  and the plans.
- **Proven on real answers, read only as synthetic ones.** A provider ships
  with a real response behind its cassettes and an owner smoke behind its
  merge, while agents and CI see only synthetic data.
- **Nothing proprietary or off PyPI in published metadata,** and no vendor
  client in `[all]`.
- **Additive public API.** Nothing public breaks before 2.0.0 (ADR-0003).
- **One operator.** No vendor key in GitHub, no paid account the phase cannot
  do without, and decisions a later step follows without re-arguing them.

## Considered options

The overall choice:

1. **Premium data on the user's machine, on one contract.** Each vendor is a
   `DataProvider` over the existing HTTPS transport, or a session transport
   where no HTTPS API serves the data; a framework of credentials, plans,
   quotas, notices and opt-in storage comes first; the hosted service refuses
   every licensed class.
2. **Each vendor's own client library.** Rejected: twelve clients'
   dependency trees and licences in the extras, several pinning pandas below
   3, and as many ways of handling a key.
3. **OpenBB as the only route to paid data.** Rejected: its paid-vendor
   extensions are AGPL and pin `openbb-core` below 2.0 [S24], its full bundle
   does not resolve on Python 3.15, and its stewardship changed hands in 2026
   [S25].
4. **A hosted pass-through of users' keys now.** Rejected: ADR-0005 leaves it
   to Phase 8, behind Gate G3, and only Tiingo's terms allow it.

The alternatives behind each numbered decision:

| # | Chosen | Alternatives and why they lost |
|---|--------|--------------------------------|
| 1 | Eight batch-1 vendors over HTTPS, each gated on its terms and a test key; batch 2 by account; four deferred; Twelve Data deferred | Every vendor in the parent's table: four cannot install beside pandas 3 or bar the use, and a provider with no real response cannot be shaped or smoked |
| 2 | Class and `llm_use` from each vendor's terms; a vendor source never `allowed` | `allowed` where terms plainly allow AI use: the registry already refuses it, and every such permission is on the user's behalf only, which the user's own opt-in records |
| 3 | Named credential parts | A JSON blob in one secret: unreadable in the keyring, and every provider parses it |
| 4 | Session keys and vendor aliases in the chain | The parent's `${VAR}` placeholders in `pyeconomics.toml`: a second way to name a secret, which ADR-0011 decision 12 rules out |
| 5 | Session transports under `data/transport/`, HTTPS first | A client in each provider module: imports a vendor's library outside the one layer that may reveal a key |
| 6 | Declared plans, an owner-only ledger, warnings for `byok`, refusals for `premium-local` | Refusals for every class: a vendor's own 429 already protects a `byok` user. Warnings for every class: a Terminal's limit can suspend its user |
| 7 | One `terms_notice` per terms date | A notice on every fetch: noise. None: the user never learns which terms bind them |
| 8 | Cache only by opt-in, never where the plan forbids it | Cache by default: Tiingo's free plan forbids any persistent copy. Never cache: users with storage rights lose it |
| 9 | Owner tools that print shapes and outcomes; synthetic cassettes; no live paid run in CI | Recorded real values: a vendor's data in the repository and in an agent's session |
| 10 | Desktop API on a constant `localhost:8194`, Windows-only through `platforms` | Registering only on Windows: the generated documentation and site would lose the provider |
| 11 | Historical, reference, field search and info, lookup; BQL opt-in; intraday deferred | Intraday bars and ticks: §6 excludes them and the frame is date-indexed |
| 12 | A hit budget in the ledger, defaults a tenth of the guides' figures | No budget: a Terminal's daily limit is the only stop, and hitting it suspends the user |
| 13 | The spike's fake, xbbg's mock engine, `blpapi.test` in a separate job | `blpapi.test` in the main suite: an outage of Bloomberg's index would block every merge |
| 14 | Premium catalog candidates with a verification ledger | A YAML registry: a second format beside the Python catalog, read by a second parser |
| 15 | xbbg in `[bloomberg]`, `blpapi` preferred when installed | `blpapi` only with an empty extra: every user needs Bloomberg's index. xbbg only: no official SDK path for users who run it |
| 16 | `Tier.VENDOR`; `strict` on every surface and in `bind` | Vendors as `premium`: a paid key on a free plan and a Terminal are not the same fallback step |
| 17 | `/settings/` with loopback, same-origin routes into the keyring | A read-only page of `keys set` commands: works, but makes the local app's key setup a terminal task |
| 18 | `[openbb]` with `openbb-core`; the extension's entry point in pyeconomics | A separate `pyeconomics-openbb` distribution: a third PyPI project and trusted publisher |
| 19 | Labelled referral links in the guides only, from one file, shipped off | Links on site pages: every page becomes an endorsement surface. No links: the parent's affiliate line is lost |
| 20 | A default profile with no missing month since 2005 | Keep the profile and its card note (#158's option 3): the default would keep failing on BLS's October 2025 gap |
| 21 | The next free minor after a dogfooding round, the owner smokes and a rehearsal | A patch release per provider: the framework and the boundary are proven once, together |

## Decision outcome

Chosen option: **1, premium data on the user's machine, on one contract**,
because it keeps every licensed value and key on the machine licensed to hold
them, writes key handling, quotas and storage once for every vendor, keeps
vendor clients out of the default install and the hosted image, and proves the
boundary with tests rather than promises. The twenty-one decisions below are
rules a later step follows as written; a later step that needs a different
rule writes a superseding ADR.

### 1. The vendor set

- **Batch 1** (Steps 10 and 11): Tiingo, Massive, Alpaca, Financial Modeling
  Prep, EODHD, Finnhub, Alpha Vantage and Nasdaq Data Link, each read over
  HTTPS through the existing transport, with no vendor client.
- A vendor ships only when two conditions hold, each recorded in its step's
  pull request:
  - its terms let a user run their own key in software they run, for their
    own use, read again at the step and dated;
  - the maintainer holds a key whose plan permits testing an open-source
    integration (a developer or open-source programme, a plan that allows
    development, or the vendor's written permission, asked privately). This
    record and the pull requests record it only as held or not held.
  A vendor that fails either is deferred to its own issue, with its research,
  because a provider is never shipped without a real response to shape its
  cassettes and an owner smoke to prove it.
- **Alpaca** asks 30 days' written notice before an application makes its
  services available to others [S5]. The maintainer sends it from their own
  mail (its date recorded under "More information"), and Alpaca's provider
  merges only after the 30 days have passed.
- **Twelve Data** is deferred to an issue: its terms allow non-display use,
  which feeding a model is, only as each plan permits, and its pricing grants
  it only on the free Basic plan, which is not licensed for commercial use, and
  on Ultra, from $329 a month [S11].
- **Bloomberg** meets the same rule: its provider ships only after an owner
  smoke on a Terminal whose terms permit that use. That permission is not
  held, so the provider (Steps 12 and 13) is deferred to issue #444, and
  decisions 10 to 15 bind whichever later step builds it.
- **Batch 2** (Step 14) is the subset of Databento, Interactive Brokers,
  Trading Economics and FactSet for which the maintainer holds an account or a
  trial (recorded under "More information"). Each is read over its documented
  HTTPS API through the existing transport where one serves the data
  (Databento's historical API, Trading Economics', FactSet's), so only
  Interactive Brokers, reached through a socket to the user's own TWS or IB
  Gateway, needs a client (`ib_async`, under a reviewed licence exception).
- **Deferred whatever the accounts**, each to its own issue: LSEG Workspace,
  Morningstar Direct and WRDS, whose clients pin pandas below 3 (WRDS below
  2.3, with an LGPL dependency, for academic use only) [S16], and Macrobond,
  whose licence bars automated downloading through third-party software
  outside its data feed and use with an AI system its policy does not permit
  [S17].
- Rationale: free tiers and developer programmes let batch 1 be recorded and
  smoked without a contract; a vendor whose terms or client block the use, or
  whose answers the maintainer cannot see, cannot be proven.

### 2. Classes and `llm_use`

- Every batch-1 vendor is `byok`. Bloomberg's Desktop API is `premium-local`.
  A batch-2 vendor's class follows its licence: a seat or machine licence is
  `premium-local`, a key on a plan `byok`.
- `llm_use` is read from each vendor's terms:
  - `forbidden` where the terms bar giving the data to artificial
    intelligence, language models or the tool calls an assistant makes (WRDS),
    and for Bloomberg, whose agreement is not public, until it confirms
    otherwise in writing (ROADMAP §4 6.2);
  - `unclear` where the terms permit AI use only on conditions the user must
    meet, or say nothing about it: Tiingo, whose §1.7(b) permits tool calls to
    a model at an approved inference provider with no training [S1]; Massive,
    whose terms let an AI tool process data "only on your behalf" [S3]; FMP,
    which allows personal use with AI assistants [S6]; and the vendors whose
    terms have no AI clause;
  - never `allowed`: the registry's `llm-use` rule, which refuses `allowed`
    for a `byok` or `premium-local` source, stands. Every permission a
    vendor's terms give is the user's, on the user's behalf, so it is the
    user's opt-in (`allow_unclear_llm_use`, ADR-0012 decision 14) that
    records it, and the terms notice (decision 7) names the conditions.
- `never_paid` is set where the terms bar commercial use.
- Each provider's step reads the terms page again and records the date; a
  later change is a High defect (ADR-0005 rule 7).

### 3. Credentials in parts

- `Authentication` gains named parts. Each part has its slot (where the
  transport puts it), its variable and its keyring entry: the variable is
  `<PROVIDER>_<PART>` (`ALPACA_KEY_ID`, `ALPACA_SECRET_KEY`), and a one-part
  provider keeps `<PROVIDER>_API_KEY`; the keyring entry is
  `<provider>:<part>`, and a one-part provider keeps its provider id.
- A key id and a secret (Alpaca), or a username and a key (a batch-2
  vendor), are first-class. Every part is a `Secret`, scrubbed as a key.
- `keys set <provider>` prompts for each part, hidden, or reads them from
  standard input; `keys delete` removes every part.

### 4. The key chain

- The chain becomes, per part: an explicit argument; a session key; the
  `<PROVIDER>_...` variable; the provider's declared aliases; the `.env` file;
  the OS keyring.
- A session key is `pyeconomics.data.credentials.session_key(provider,
  secret)`, a context manager that holds a `Secret` for one block, in the
  current context only, and writes nothing.
- An alias is a vendor's own variable name, taken only from the vendor's own
  documentation or SDK and dated in the provider (`NASDAQ_DATA_LINK_API_KEY`
  [S10], `DATABENTO_API_KEY` [S12]). The `.env` step reads the same names in
  the same order, and a real environment variable always wins over the file.
- `pyeconomics.toml` still holds no key, and the parent's `${VAR}`
  placeholders are not adopted: aliases and the `.env` file meet the same
  need without a second way to name a secret (ADR-0011 decision 12 stands).
  When nothing is found, the resolver skips the candidate as it does today,
  and the free default answers.

### 5. Vendor clients through session transports

- A source that needs its own client (Bloomberg, Interactive Brokers,
  OpenBB) is reached through a module in `data/transport/<vendor>.py` that
  imports the client lazily inside its functions. Its provider declares
  `access=Access.SESSION`, no hosts and the extra that installs the client
  (never `blpapi`). The layering test lists each module, and only
  `data/transport/` reveals a key to a client.
- Each client's extra stays out of `[all]`, as `[bloomberg]` does
  (ADR-0002), so `pip install "pyeconomics[all]"` never pulls a vendor's
  client; each is in the banned list the hosted image is checked against.
- A vendor with a documented HTTPS API is read through the existing transport
  rather than its client, so a client joins only where no such API serves the
  data.

### 6. Plans, the usage ledger and quotas

- A provider declares its plans: limits per minute, hour, day and month, a
  monthly limit on unique symbols where the vendor sets one (Tiingo's Starter:
  500; Bloomberg's monthly securities), and the plan's own storage and
  processing rules where the terms differ by plan. Tiingo's Starter and trial
  plans keep nothing in persistent storage (§1.6(a)) and do not include the
  right to create or operate predictive models (§1.7(c)), so on them a
  Tiingo series answers `data.get` but is refused to a model's binding.
- The user names their plan in `pyeconomics.toml` (`[plans]`). Until they do,
  a provider is held to its most restrictive plan, and the limiter uses the
  named plan's limits.
- An owner-only SQLite ledger beside the cache counts calls per provider per
  UTC hour, day and month across processes, holding nothing but provider
  ids, plan names, dates, counts and, for a monthly symbol limit, salted
  digests of the symbols counted, never the symbols. Where a
  vendor's terms require it (Tiingo's Developer Program forbids tracking
  users' API usage metadata unless opt-in [S2]), it counts that provider only
  after the user opts in; the documentation discloses the ledger for every
  provider.
- A call that would pass a limit warns (`quota_near` at 80%,
  `quota_exceeded`) for a `byok` source, whose vendor answers 429 at worst,
  and is refused for a `premium-local` source with `quota-exceeded` (HTTP
  429, exit code 7) unless inside `pyeconomics.data.quota.override()`,
  because exceeding a Terminal's limits can suspend its user's access.
  `pyeconomics data usage` shows the ledger.

### 7. A first-use terms notice

- The first fetch from a `byok` or `premium-local` provider under a terms date
  issues one `DataWarning` (`terms_notice`) naming its terms page and the
  rules that bind the user (storage, artificial intelligence, the plan's
  processing rules).
- An owner-only state file records the notices given, so a notice returns
  only when the provider's terms date changes.

### 8. Licensed data is cached only by opt-in

- `may_store` refuses `byok` and `premium-local` frames unless
  `cache_licensed = true`, and refuses them whatever the setting when the
  user's plan forbids storage; when the named plan changes to one that
  forbids it, that provider's stored entries are deleted.
- The first frame stored under the opt-in carries the provider's licence
  notice. Storage-forbidden terms still win (ADR-0011 decision 14), and the
  cache stays per-user and owner-only.
- A vendor client's own persistent cache is turned off by its session
  transport (xbbg's field cache among them [S22]), so nothing licensed reaches
  disk except through `may_store`.

### 9. Licensed values never reach an agent's session, the repository or the hosted service

- A coding agent's session sends what it reads to a language model's
  provider, a third party. Bloomberg's terms forbid redistributing its data,
  the parent roadmap requires Bloomberg's written confirmation before its data
  reaches a language model, and vendors' terms on redistribution and
  artificial intelligence vary (decision 2). So no step lets an agent read a
  live paid response.
- The maintainer's tools (`scripts/byok_smoke.py`, the recorder, the
  Bloomberg smoke) print only case names, pass or fail, counts, column names,
  value types and problem slugs.
- Cassettes for these classes are synthetic, with no observed number or free
  text, and say `"synthetic": true` (ADR-0011 decision 17).
- Live checks of paid providers run on the maintainer's machine only, never
  in CI, so no vendor key is stored in GitHub; `providers-live.yml` skips both
  classes.

### 10. Bloomberg: install and session

Decisions 10 to 15 are the Bloomberg provider's design. The provider is
deferred (decision 1, issue #444); these rules bind whichever step builds it,
after it reads their facts again.

- No published metadata names `blpapi` or Bloomberg's index (ADR-0002;
  decision 15 sets what `[bloomberg]` carries). The documentation gives
  Bloomberg's own install commands (its index, or conda-forge's `blpapi`)
  [S18], and the maintainer's Terminal environment names the index only on the
  command line, never in a tracked file.
- The session is the Desktop API on `localhost:8194`, a constant no setting or
  variable changes.
- The provider runs only on Windows: `platforms=(Platform.WINDOWS,)`, so
  `fetch` refuses elsewhere while its metadata stays visible to the
  documentation and the site. That is how the parent's "registers only on
  Windows" is met, reworded to "runs only on Windows".
- It is `premium-local`, `forbidden` for language models, refused in hosted
  mode, and fails fast when no Terminal answers.

### 11. Bloomberg: requests

- Historical data answers `fetch` as date-indexed series, the path premium
  candidates use.
- Reference data (single and bulk fields, with overrides) answers `records`
  through new record types.
- Field search, field info and instrument lookup answer `search` and
  `describe`.
- BQL (`//blp/bqlsvc`) is an experimental opt-in (`bloomberg_bql = true`)
  outside the public-API promise, because no official Bloomberg document
  describes it [S19].
- Intraday bars and ticks are deferred, amending ROADMAP §4 6.2 and its
  acceptance criterion: §6 excludes tick and intraday data in every phase, the
  frame contract indexes observations by date, and no model reads them.
  Real-time subscriptions stay out (6.2).

### 12. Bloomberg: the hit budget

- Bloomberg counts a hit per security and field in a request, whatever the
  rows returned, and answers a request past a limit with a `LIMIT` error
  (`DAILY_LIMIT_REACHED`, `MONTHLY_LIMIT_REACHED`) [S19]. It publishes no
  figures; library guides cite 500,000 hits a day and advise at most 5,000 to
  7,000 unique securities a month [S20].
- Before each request the provider counts its hits and its securities not yet
  seen this month against the user's daily and monthly budgets in the usage
  ledger, de-duplicates, batches within the API's request sizes (400 fields
  for reference data, 25 for historical), and refuses an over-budget request
  unless inside `quota.override()`. A `LIMIT` error is never retried.
- The defaults are 50,000 hits a day and 3,000 unique securities a month, a
  tenth and under half of the guides' figures, as the maintainer accepted;
  the user's `[plans]` entry changes them, and the documentation points the
  user to the Terminal's own API data limits (`WAPI <GO>`) to set them.

### 13. Bloomberg: testing without a Terminal

- The spike's fake session drives the provider's logic in the main suite,
  behind the `BloombergTransport` protocol the parent names.
- Each backend's thin adapter has its own tests: xbbg's through its mock
  engine (`xbbg.testing`) [S22], in the main suite; `blpapi`'s through
  `blpapi.test` [S18], in a separate `bloomberg-sdk` CI job that installs
  `blpapi` from Bloomberg's index pinned by version and SHA-256, on Ubuntu and
  Windows. That job is not part of the `test` aggregate, so an outage of
  Bloomberg's index cannot block a merge; a weekly run alarms.
- No Bloomberg schema text is committed: `blpapi`'s licence allows copies but
  no modification [S18], and this repository is Apache-2.0, so the tests
  write minimal schemas of their own.
- The maintainer's recorder writes raw recordings to a git-ignored folder on
  the Terminal machine, and a scrubber turns each into a synthetic cassette
  (the shape kept, every value replaced), the only form an agent reads. Live
  tests run only when `PYECONOMICS_BBG_LIVE=1` is set and the port answers.

### 14. Bloomberg: mappings and identifiers

- Mappings are catalog candidates (`tier=premium`) in the topic modules,
  never a YAML file: the catalog ships as Python modules that
  `registry.validate()` checks (ADR-0011 decision 15), and a second format
  would need a second parser and a second validator.
- Each premium candidate is listed in a ledger in `data/catalog/premium.py`
  with the date and the Terminal function (FLDS, SECF) the maintainer verified
  it with, and a test refuses an unverified premium candidate.
- Raw securities and fields pass straight through as provider series.
- ISIN, CUSIP and FIGI identifiers map to a Bloomberg security through the
  existing `openfigi` provider before a request; FIGIs are in the public
  domain [S23].

### 15. Bloomberg: backends

- Two backends behind the one protocol, the provider choosing `blpapi` when
  it imports and xbbg otherwise.
- `blpapi` is Bloomberg's own SDK, absent from PyPI and installed only by the
  user [S18]. xbbg (Apache-2.0, on PyPI) needs no `blpapi`, only the runtime
  library a Terminal's Desktop API installs [S22].
- So `[bloomberg]` carries xbbg and never `blpapi`, and
  `pip install "pyeconomics[bloomberg]"` gives a working provider on a
  Terminal machine with no extra index. ADR-0002's row ("the pure-Python side
  only") reads "xbbg, never `blpapi`".
- pyeconomics never configures xbbg to provision a runtime (it sets no
  `XBBG_SDK_SOURCE` and calls no `provision_sdk`), and turns its persistent
  field cache off (decision 8).

### 16. The vendor tier and `strict`

- `Tier.VENDOR` (a commercial source on the user's own paid key) joins
  between `aggregator` and `premium`, and `registry.validate()` holds a
  concept's candidates to that order.
- A vendor or premium series joins a concept only where its definition is
  identical; one that differs is a vendor-only or premium-only concept of its
  own.
- `strict` joins the shared series options (`surfaces/series.py`), so every
  surface takes it, and `bind` takes it too; every manifest keeps the chain
  tried.

### 17. The local app's key settings

- A `/settings/` page exists only in the app wheel's build. Its routes
  (`/local/keys`) are mounted only in local mode, outside `/v1/` and the
  OpenAPI document.
- They refuse a request whose Host is not loopback, whose `Origin` is not the
  server's own, whose `Sec-Fetch-Site` is not `same-origin`, or which lacks the
  required custom header and JSON body; they never answer a CORS preflight.
- The keyring is the only store. The page never shows a stored key and clears
  its fields after each request. Plans and the cache opt-in are shown with the
  command that changes them, not edited from the page.

### 18. The OpenBB bridge

- An `openbb` extra carries `openbb-core` and nothing AGPL (ADR-0001,
  ADR-0004). OpenBB's AGPL provider extensions pin `openbb-core` below 2.0 and
  cannot install beside OpenBB 5; `openbb-yfinance` stays the user's own
  choice [S24].
- The meta-provider reaches the user's configured OpenBB providers through a
  session transport. Its series take the class and `llm_use` of the OpenBB
  provider behind them from a declared table; an unlisted one is `byok` with
  `llm_use` `unclear`. OpenBB candidates join no catalog concept.
- pyeconomics models reach OpenBB as a router extension: an
  `openbb_core_extension` entry point named `pyeconomics`, resolving to a
  constructed `Router` [S24], so its commands appear as `obb.pyeconomics.*`
  and under `/api/v1/pyeconomics/`. The entry point lives in pyeconomics
  itself (ADR-0002's one distribution) and its module is loaded only by
  OpenBB. If the installed `openbb-core` is a major version the module does
  not support, it registers an empty router and warns rather than break
  OpenBB's import, which rebuilds its static package whenever its extensions
  change [S24].
- A CI job tests it beside OpenBB 5.x on Python 3.12 to 3.14 (the full bundle
  does not resolve on 3.15 [S24]). OpenBB's hosted Workspace now belongs to
  another product [S25], so Workspace support is not a goal; `openbb-api`
  serves the router to any Workspace-style client unchanged.

### 19. Referral links

- Referral links appear only in the provider guides (never in a value type, a
  site page or the package), each labelled "referral link" beside it under
  the FTC's endorsement guides (ROADMAP §5 "Affiliate disclosure"), from one
  data file (`docs/data/referrals.toml`: provider, URL, category `data` or
  `software`) whose `enabled` switch ships `false`.
- A test refuses an entry for a provider that is a broker-dealer, an
  investment adviser or an issuer of securities (Alpaca and Interactive
  Brokers among them), and any category but data or software (ROADMAP §5 "No
  securities referrals").
- Turning the switch on is the maintainer's decision, in a pull request of
  their own.

### 20. `econometrics.time_series`' default profile (#158)

- "A transform never fills a gap" stands.
- The default profile moves to two monthly series with no missing month since
  2005, verified against each source's full history; the CPI and unemployment
  pair stays as a named profile with its card note.

### 21. The release

- Phase 6 ships as the next free minor when Step 18 runs (expected `1.1.0`;
  Phase 7's batch releases share the numbering in merge order).
- It follows one dogfooding round on staging and the local app, every paid
  provider's owner smoke and a `.devN` rehearsal on TestPyPI.
- Production is deployed by the tag, and its image is inspected for vendor
  clients.

### Consequences

Good:

- Every vendor is written against one contract: keys in parts, plans,
  quotas, the notice and storage are solved once.
- The boundary is proven three ways: the code refuses the licensed classes in
  hosted mode, the image carries none of their clients, and a network test
  shows nothing reaches a pyeconomics host.
- No vendor key lives in GitHub, and no agent reads a licensed value.
- When the Bloomberg provider is built, `pip install "pyeconomics[bloomberg]"`
  works on a Terminal machine without Bloomberg's index; `[all]` stays free of
  vendor clients.
- A provider appears on every surface with no surface code.

Bad:

- Each vendor waits on a test key whose plan permits the work, and Alpaca
  on a 30-day notice; a vendor that fails either is deferred, not shipped.
- Live checks of paid providers depend on the maintainer's machine and keys,
  so they run less often than CI's weekly live suite.
- Tiingo's free plan cannot feed a model, so its users bind it only on a
  Power plan.
- The ledger and the terms notice are two more owner-only files on the
  user's machine.
- Bloomberg, the parent roadmap's headline premium source, waits for a
  Terminal whose terms permit development use (issue #444); until then
  premium-only concepts have no source in this phase.
- `openbb-core` brings `requests`, `aiohttp`, `websockets` and `ruff` into
  `[openbb]`, and certifi's reviewed licence exception reaches one more
  extra.
- Every new id, setting and record type is public API at the next release.

### Confirmation

| Decision | Check | Built in |
|----------|-------|----------|
| 1 Vendor set | Each provider's terms date and the maintainer's held key recorded in its pull request; an issue for each deferred vendor | Steps 10, 11 and 14 |
| 2 Classes and `llm_use` | The registry's `llm-use` rule; `tests/providers/test_notices.py`; the terms-freshness test | Steps 10, 11 and 14 |
| 3 Credential parts | Contract tests for parts, variables and keyring entries; the redaction canary per part | Step 8 |
| 4 Key chain | Chain-order tests, aliases and session keys included; `has_key` and `key_source` | Step 8 |
| 5 Session transports | The layering test's module list; the `secret-reveal` rule; `[all]` excludes every client | Steps 8, 14 and 16 |
| 6 Plans and quotas | Ledger tests across processes; the `quota-exceeded` row and its walking test; Tiingo's plan rules | Steps 8 and 10 |
| 7 Terms notice | One warning per terms date, in a fresh state directory | Step 8 |
| 8 Opt-in caching | `may_store` tests by class, plan and setting; the deletion on a plan change | Step 8 |
| 9 Licensed data | Synthetic-cassette checks; `providers-live.yml` skips both classes; a network test | Steps 8 and 10 |
| 10 Bloomberg session | `platforms` refusal off Windows; the constant port; the metadata check for `blpapi` and URLs | Deferred with the provider (#444) |
| 11 Bloomberg requests | Fake-session tests per request kind; BQL refused without its opt-in | Deferred with the provider (#444) |
| 12 Hit budget | Over-budget refusal; `LIMIT` never retried; the defaults | Deferred with the provider (#444) |
| 13 Testing | The `bloomberg-sdk` job, outside the aggregate, with its weekly alarm | Deferred with the provider (#444) |
| 14 Mappings | The premium ledger test refuses an unverified candidate | Deferred with the provider (#444) |
| 15 Backends | Backend choice tests; xbbg's mock engine; no `XBBG_SDK_SOURCE`, no field cache on disk | Deferred with the provider (#444) |
| 16 Tier and `strict` | `registry.validate()`'s order rule; the series-options test; parity with and without `strict` | Step 15 |
| 17 Settings page | Guard, canary and network-log tests; absent from hosted mode and the OpenAPI document | Step 9 |
| 18 OpenBB | The bridge job beside OpenBB 5.x; the licence allowlist over `[openbb]` | Step 16 |
| 19 Referral links | The referrals test (category, eligibility, `enabled = false`) | Step 17 |
| 20 Default profile | The profile's no-gap test over each source's full history | Step 5 |
| 21 Release | The rehearsal, the owner smokes, the image inspection, production's `/version` | Step 18 |

## More information

- Related: ADR-0001 (OpenBB), ADR-0002 (extras; amended by decision 15),
  ADR-0003 (the public API), ADR-0004 (the allowlist), ADR-0005 (the classes),
  ADR-0011 (decisions 7, 9, 12, 14 and 15, extended by addition), ADR-0012
  (decisions 13 and 14, the `llm_use` gate), ADR-0013 (decisions 9, 16 and
  19); the Phase 6 roadmap's Premium data rules.
- The parent roadmap is amended in the same pull request, each edit naming
  this record: §4 6.2 (intraday deferred, "runs only on Windows", catalog
  candidates instead of the YAML registry, xbbg in `[bloomberg]`, and its
  acceptance criteria), 6.3 (the table as re-read, Twelve Data deferred, the
  credential lookup) and 6.4 and 6.5 as decided. The cost projection does not
  change: no decision adds a cost to the project.
- The maintainer accepted the twenty-one decisions on 2026-12-01 in Phase 6
  Step 2 (pull request #445), with the values in this record, and gave these
  kickoff answers,
  recorded only as held or not held:
  - batch-2 accounts: Databento held; Interactive Brokers, Trading Economics
    and FactSet not held, so Step 14 builds Databento's provider and defers
    the other three to their own issues;
  - batch-1 keys (each provider's step checks that the key's plan permits
    testing an open-source integration before it builds): held for EODHD,
    Financial Modeling Prep, Nasdaq Data Link and Alpaca; Tiingo's to be held
    before Step 10; not held for Massive, Finnhub and Alpha Vantage, which
    their steps defer to their own issues;
  - the Terminal's permission for the owner smoke and the recorder: not held,
    so the Bloomberg provider is deferred (decision 1, issue #444);
  - the default hit budget: 50,000 hits a day and 3,000 unique securities a
    month (decision 12);
  - Alpaca's 30-day notice: sent by email on 2026-12-02 (UTC), the dated
    record decision 1 asks for, so Alpaca's provider merges on or after
    2027-01-01;
  - merging once the checks pass: approved.
- No decision was amended in place while the record read Proposed: the
  re-read's changes below were in the draft the maintainer accepted.
- The re-read of 2026-12-01 changed these drafted defaults of the Phase 6
  roadmap:
  - decision 1: Twelve Data's deferral rests on its non-display licence by
    plan, not on wording its terms do not hold; FMP's and Nasdaq Data Link's
    terms could not be read and are re-read by Step 11;
  - decision 2: a vendor source is never `allowed` (the registry's existing
    rule), and Tiingo is `unclear`, not `forbidden`: its §1.7(b) permits tool
    calls to an approved inference provider, and §1.7(d)(ii)'s Enterprise
    licence is for AI developers serving their own users [S1];
  - decision 6: Tiingo's Starter and trial plans may not feed a model, and a
    provider is held to its most restrictive plan until the user names one;
  - decisions 8 and 15: xbbg's persistent field cache is turned off, and its
    runtime provisioning is never configured;
  - decision 14: the reason against a YAML registry is the catalog's one
    format; PyYAML now ships CPython 3.15 wheels [S26].
- Sources, all accessed 2026-12-01 unless a date is given:
  - [S1] Tiingo Terms of Use, "Last Updated Date: November 5th, 2026",
    https://app.tiingo.com/tos/ (HTTP 403 to automated reads; read in the
    Internet Archive's capture of 2026-11-11), sections 1.6 and 1.7.
  - [S2] Tiingo pricing, https://www.tiingo.com/pricing; Developer Program,
    https://www.tiingo.com/documentation/appendix/developers; connecting and
    limits, https://www.tiingo.com/documentation/general/connecting and
    https://www.tiingo.com/documentation/general/overview.
  - [S3] Massive Individuals Terms of Service (2026-11-24),
    https://massive.com/legal/individuals-terms-of-service; Market Data Terms
    of Service (2026-11-03),
    https://massive.com/legal/market-data-terms-of-service.
  - [S4] Massive pricing, https://massive.com/pricing and
    https://massive.com/business; REST quickstart,
    https://massive.com/docs/rest/quickstart.
  - [S5] Alpaca Terms and Conditions (PDF dated 2021-08-31), "Personal and
    Non-Commercial Usage",
    https://files.alpaca.markets/disclosures/library/TermsAndConditions.pdf;
    Market Data API, https://docs.alpaca.markets/docs/about-market-data-api;
    rate-limit headers, https://docs.alpaca.markets/reference/stockbars.
  - [S6] Financial Modeling Prep terms,
    https://site.financialmodelingprep.com/terms-of-service, and pricing,
    https://site.financialmodelingprep.com/pricing-plans: read 2026-11-30 for
    the Phase 6 roadmap; HTTP 403 on 2026-12-01.
  - [S7] EODHD terms, https://eodhd.com/financial-apis/terms-conditions;
    pricing, https://eodhd.com/pricing; limits,
    https://eodhd.com/financial-apis/api-limits.
  - [S8] Finnhub terms, https://finnhub.io/terms-of-service; pricing,
    https://finnhub.io/pricing (did not render).
  - [S9] Alpha Vantage terms, https://www.alphavantage.co/terms_of_service/;
    premium plans, https://www.alphavantage.co/premium/; support,
    https://www.alphavantage.co/support/.
  - [S10] Nasdaq's Data Link client, https://github.com/Nasdaq/data-link-python
    (`nasdaqdatalink/connection.py`, `api_config.py`); terms,
    https://data.nasdaq.com/terms (404); limits,
    https://docs.data.nasdaq.com/v1.0/docs (a summary only).
  - [S11] Twelve Data Terms of Use (2026-11-28), https://twelvedata.com/terms;
    individual pricing, https://twelvedata.com/pricing.md.
  - [S12] Databento authentication,
    https://databento.com/docs/api-reference-historical/basics/authentication;
    terms, https://databento.com/legal/terms (rendered no text).
  - [S13] `ib_async` 2.1.0, https://pypi.org/pypi/ib_async/json; `ibapi`,
    https://pypi.org/pypi/ibapi/json.
  - [S14] Trading Economics terms, https://tradingeconomics.com/terms.aspx;
    API pricing, https://tradingeconomics.com/api/pricing.aspx; documentation,
    https://docs.tradingeconomics.com/.
  - [S15] `fds.sdk.utils` 3.1.0, https://pypi.org/pypi/fds.sdk.utils/json.
  - [S16] https://pypi.org/pypi/lseg-data/json,
    https://pypi.org/pypi/wrds/json,
    https://pypi.org/pypi/morningstar-data/json.
  - [S17] Macrobond Master Subscription License Agreement (2026-02-03),
    https://help.macrobond.com/legal/agreements/master-subscription-license-agreement/;
    Trial Agreement (2026-10-13), https://help.macrobond.com/legal/trial-agreement/.
  - [S18] `blpapi` on Bloomberg's index,
    https://blpapi.bloomberg.com/repository/releases/python/simple/blpapi/
    (3.26.10.1; win_amd64 wheel SHA-256
    `0effd6ef06cfb76b2bf805983aa62b78a605b6d4abf0d9f9263c5c4e9a7481c7`,
    manylinux2014_x86_64
    `c748cf8c3451b8205f570425f73ab335f6e438d68eeb4f939cbf49ddd5b12392`), its
    `License.txt` and `blpapi/test/`; https://pypi.org/pypi/blpapi/json (404);
    conda-forge, https://anaconda.org/conda-forge/blpapi; the documentation,
    https://bloomberg.github.io/blpapi-docs/python/3.26.10/.
  - [S19] BLPAPI Core Developer Guide,
    https://data.bloomberglp.com/professional/sites/4/BLPAPI-Core-Developer-Guide.pdf
    (read 2026-11-30; a summary on 2026-12-01); no official BQL document found
    on either date.
  - [S20] Columbia University Libraries, Bloomberg download limits,
    https://guides.library.columbia.edu/bloomberg/downloadlimit; UBC Sauder,
    https://lam.library.ubc.ca/2017/05/17/bloomberg-terminals-and-data-limits-at-sauder/.
  - [S21] Bloomberg Trademark Notice,
    https://data.bloomberglp.com/professional/sites/10/Trademark-Notice.pdf;
    terms of service, https://www.bloomberg.com/notices/tos/.
  - [S22] xbbg 1.8.1, https://pypi.org/pypi/xbbg/json, and its README,
    https://github.com/underloam/xbbg; narwhals 2.30.0,
    https://pypi.org/pypi/narwhals/json.
  - [S23] OpenFIGI API documentation, https://www.openfigi.com/api/documentation;
    terms of service (2018-11-27), https://www.openfigi.com/docs/terms-of-service.
  - [S24] https://pypi.org/pypi/openbb/json,
    https://pypi.org/pypi/openbb-core/json and the `openbb-core` 2.0.1 wheel
    (`openbb_core/app/extension_loader.py`, `openbb_core/env.py`,
    `openbb-build`); the AGPL extensions and `openbb-yfinance` on PyPI;
    https://pypi.org/pypi/pywry/json.
  - [S25] OpenBB, "OpenBB belongs to everyone",
    https://openbb.co/blog/openbb-belongs-to-everyone/; https://openbq.org/;
    https://github.com/openbq-org/OpenBB; `https://pro.openbb.co` (302 to
    BrightQuery's Workspace).
  - [S26] PyYAML 6.0.4, https://pypi.org/pypi/pyyaml/json.
