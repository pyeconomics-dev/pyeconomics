# Phase 6 Roadmap — Premium Data: Bloomberg & BYOK Providers

**Status:** In progress

## Overview

Phase 6 opens premium data on the user's own machine. A user who pays for data —
a Bloomberg Terminal, a commercial API plan, OpenBB's configured providers —
binds pyeconomics' cited models to it on every local surface (Python, the CLI,
the local REST API and MCP server, the local app) under one fallback policy,
while the hosted service never sees a key or a licensed value; the phase ships
as the next minor release, expected `1.1.0`. It also absorbs the data, delivery
and operations items Phase 5 handed it (`docs/phase05-qa-findings.md` "Pre-ship
items and owners"), because the new providers stand on the transport, cache,
deploy path and live checks those items fix. It adds no model (Phase 7 owns the
catalog; this phase adds one binding profile and changes one default), hosts or
relays no licensed data and no user's key (a per-request pass-through stays
Phase 8's, behind Gate G3), streams no real-time, tick or intraday data (ROADMAP
§6), and takes no money: referral links ship switched off. It is one phase
because the framework, the providers, the fallback policy and the release share
one contract (ADR-0014) and one boundary — licensed data stays on the licensed
machine — which is proven once across all of them. Phase 7 runs beside it in
parallel worktrees from the same `main`.

The phase lands in 19 layers:

1. **Baseline and carried process fixes** — lands this roadmap and the refreshed
   planning kit, moves `main` to `1.1.0.dev1` (unless Phase 7 has), and closes
   the CI, gate and toolchain items Phase 5 handed on: one `setup-uv` version
   (#431), pip-audit's timeout (#364), a gitleaks rule for credential URLs
   (#109), the yanked soupsieve pins (#110, #184), the changelog's dashes
   (#148), ty 0.0.109 (#417), the Windows cache test (#229), the advisory's CVE
   id (#52), the Scorecard dispositions (#62) and the cp315 markers (#154,
   #182).
2. **ADR-0014** — `docs/adr/0014-premium-data.md`, twenty-one decisions the
   maintainer accepts or amends in the pull request: the vendor set, credentials
   in parts and the key chain, session transports for vendor clients, plans and
   quotas, the terms notice, opt-in caching of licensed data, the rule that
   keeps licensed values out of agent sessions, Bloomberg's install, session,
   requests, budget, testing, mappings and backends, the vendor tier and
   `strict`, the local key settings, the OpenBB bridge, referral links, the
   time-series default profile and the release — with the parent roadmap amended
   where a decision changes it.
3. **Operations and legal follow-ups** — rollbacks that fire on a cancelled
   deploy (#294), a per-provider deadline in the snapshot writer (#403), a
   Better Stack keyword monitor outside GitHub's scheduler (#404), Access
   headers only to the site's origin (#407), the AI legal review's code changes
   and runbook tasks (#406, #306), and the permission letters' follow-ups (#311,
   #313, #314, #315).
4. **Provider and cache hardening** — a package version in every cache entry
   (#136), maintenance pages and wrong-type bodies read as outages (#163, #430),
   one rerun in the weekly live suite (#430), the 2026-11-30 live failures
   (#437), empty windows answered alike (#131), the New York Fed's EFFR history
   (#135, #196), pre-1952 Saturdays (#159) and the local yfinance harness
   (#164).
5. **Long histories and gated binds** — BLS read by window in every mode (#141),
   CBO's history from 1949 (#142), declared vintage starts so a past-date bind
   reads labelled revised data (#195), and a time-series default profile without
   BLS's October 2025 gap (#158).
6. **Proxies and the Pyodide boundary** — HTTPS through a standard proxy by
   CONNECT, with its credential held and scrubbed as a key (#113); a fetch and
   the cache refused under Pyodide, proven in CI (#114, #116).
7. **Pyeconomics LLC** — by the maintainer's amendment of 2026-12-03: the
   project's copyright, name and domains assigned in writing to Pyeconomics LLC
   (filed in Florida 2026-11-30), the payouts and paid accounts moved to it, the
   site's operator, `funding.json`, `NOTICE` and every file's copyright line
   naming it, and its USPTO application for PYECONOMICS in Classes 9 and 42.
8. **BYOK framework** — credentials in parts, session keys and vendor aliases;
   provider plans, a cross-process usage ledger, warnings and `premium-local`
   refusals (`quota-exceeded`); a first-use terms notice; opt-in caching of
   licensed data; owner tools that print no value; and the guards that keep keys
   and licensed data off every pyeconomics host (the derived container ban list,
   providers-live's class skip, a network test).
9. **Local app key settings** — `/settings/` in the app wheel's build over
   loopback, same-origin routes that store keys in the OS keyring, absent from
   hosted mode and the OpenAPI document, proven by guard, canary and network-log
   tests.
10. **Market-data vendors** — Tiingo, Massive and Alpaca as `byok` providers
    over HTTPS, each classified from its terms (several rewritten in November
    2026), with plan-level storage rules, synthetic cassettes, owner smoke runs
    and docs; Twelve Data deferred by ADR-0014.
11. **Fundamentals and dataset vendors** — Financial Modeling Prep, EODHD,
    Finnhub, Alpha Vantage and Nasdaq Data Link, the same way.
12. **Bloomberg: session, requests and budget** — deferred by ADR-0014
    decision 1 (issue #444), because the Terminal permission its owner smoke
    needs is not held; as designed: the Desktop API on
    `localhost:8194` through a session transport that loads `blpapi` lazily;
    historical data, reference data, field search and field info; the hit
    budget; Windows-only, `premium-local`, `forbidden` for language models;
    tested with the spike's fake session and `blpapi.test` in a separate CI job;
    the owner smoke on a Terminal.
13. **Bloomberg: mappings, lookup and consensus** — deferred with Step 12
    (issue #444); as designed: premium catalog candidates
    each verified on a Terminal, ISIN, CUSIP and FIGI lookup through OpenFIGI,
    instrument lookup, BQL as an experimental opt-in, the consensus-forecast
    profile of `macro.policy_rule` from the 0.2.x tickers, and the trademark and
    non-affiliation notice.
14. **Institutional and SDK vendors** — the batch-2 vendors ADR-0014 admits
    among Databento, Trading Economics and FactSet (over their HTTPS APIs) and
    Interactive Brokers (through `ib_async` to the user's own TWS or IB
    Gateway); LSEG, WRDS, Macrobond and Morningstar Direct deferred by issue,
    their clients unable to install beside pandas 3 or their terms barring the
    use.
15. **Fallback policy and premium-only datasets** — the `vendor` tier, the
    parent's table under the identical-definition rule, premium-only concepts
    where definitions differ, `strict` on every surface and in `bind`, and the
    chain in every manifest.
16. **OpenBB bridge** — OpenBB's platform as an optional meta-provider, classed
    per underlying source, and pyeconomics models as an OpenBB extension, tested
    beside OpenBB 5.x.
17. **Premium-data guides and referral links** — a guide per provider (setup,
    plans and limits, terms, what never leaves the machine), the capability
    matrix generated from metadata, the fallback guide, and labelled referral
    links to data and software companies, switched off.
18. **Release** — one dogfooding round with the settings page's task, every paid
    provider's owner smoke, a TestPyPI rehearsal, `1.Y.0` (the next free minor,
    expected `1.1.0`) of both distributions, production deployed with no vendor
    SDK in its image, the MCP Registry and Read the Docs `stable`.
19. **QA + `verify-phase06.sh`** — `scripts/verify-phase06.sh` (`--fast`,
    `--python`, `--node`, `--container`, `--security`, `--live`, `--all`,
    `--post`), `docs/phase06-qa-findings.md`, and matrix entry `06` in
    `.github/workflows/phase-verify.yml`, required.

The ship test for Phase 6 is straightforward: the carried issues are closed with
their guards or carry a dated owner; ADR-0014 is Accepted; every new provider
passes the shared contract suite against synthetic cassettes that are scrubbed
and secret-scanned, and its owner smoke run with a test key passes, recorded as
pass or fail only; the Bloomberg provider is deferred to issue #444 (ADR-0014
decision 1: the Terminal permission its owner smoke needs is not held), and no
published metadata names `blpapi` or Bloomberg's index; hosted mode refuses every `byok` and `premium-local`
source before any request, and the hosted image holds no vendor SDK, by image
inspection; a network test proves no key or licensed value reaches a pyeconomics
host; licensed data is cached only by opt-in, with its notice; the OpenBB
extension installs beside OpenBB 5.x and runs a pyeconomics model from OpenBB's
Python API; resolution runs free, then the user's key, then premium, with
`strict` on every surface and the chain in every manifest; the local app stores
a key from its settings page into the OS keyring without the key reaching any
log, URL, storage, problem or other origin; the next minor installs from PyPI
with each provider extra and production's `/version` reports it; and
`scripts/verify-phase06.sh --fast` exits 0 on Ubuntu CI with the
`phase-verify.yml` matrix entry `06` green.

**Pre-requisite:** Phase 5 is closed — V1–V22 green (PR #432, 2026-11-30),
`1.0.0` of both distributions on PyPI with attestations and in the MCP Registry,
pyeconomics.dev public since 2026-11-28 with its alarms proven, and `main`
protected with 26 strict required checks. Its data layer is the contract every
provider here joins (Phase 3's `Access.SESSION` path and the Bloomberg spike
were built for this phase), its surfaces are where the providers appear with no
surface code, its site and local app are where the settings page lands, its
release and deploy workflows ship the minor, and `verify-phase05.sh` is the
template for `verify-phase06.sh`. The operator holds admin on the GitHub
repository and the `pyeconomics-dev` organization, owner rights on both PyPI
projects, the protected environments' reviews, the Google Cloud and Cloudflare
accounts, Better Stack, and the personal-mail helper on their machine. For Steps
10 and 11 they hold, for each batch-1 vendor ADR-0014 admits, a key whose plan
permits testing an open-source integration, stored with `pyeconomics keys set`
and never in GitHub (held at Step 2's kickoff for EODHD, FMP, Nasdaq Data Link
and Alpaca, and Tiingo's before Step 10), and they approved Alpaca's 30-day
notice at Step 2; Steps 12 and 13 are deferred to issue #444, because the
Terminal permission their owner smoke needs is not held (Step 2's kickoff); for
Step 14 they hold a Databento account (Step 2's kickoff).

**Dependency:** Phase 7 runs beside this phase in parallel worktrees (ROADMAP §5
"Sequencing & dependencies"); neither waits for the other, and they share
`main`, the release workflow and the files the parallel-phase rule below lists.
Phase 8 starts only if Gate G3 passes (its window closes 2027-02-25) and may
then overlap Phases 6 and 7; it inherits the framework this phase builds — the
per-request pass-through Tiingo's terms allow would carry a user's key the way
Step 8's chain and Step 9's routes already do, and its metering can follow the
usage ledger's pattern — and the proof that the hosted service holds no key or
licensed value.

**Design rationale (fix the ground, then build on one contract).** The order
inside the phase is the design. The carried work comes first because every
provider this phase adds would inherit its faults: a deploy that cannot roll
back after a timeout, a snapshot job one dead host can stop, a cache that hides
parser fixes, a base class that reads a maintenance page as malformed data,
originators that cannot fill long windows, and a transport that cannot cross the
corporate proxy most paid-data users sit behind (Steps 3 to 6). ADR-0014 then
fixes every decision a later step encodes (Step 2), because several become
public API at the next release: the credential parts, the settings, the problem
row, the tier, the concept ids. The framework precedes the providers (Step 8) so
that nine to sixteen of them are written once against a fixed contract rather
than each inventing its own quota or key handling, and the HTTPS vendors
exercise it first (Steps 10 and 11) because free tiers let them be recorded and
smoked without a contract. Bloomberg follows with its own session and budget
(Steps 12 and 13), and the SDK vendors reuse the session transport it proves
(Step 14). The fallback policy wires them into the catalog only once all exist
(Step 15), so each candidate's definition is checked against the others it falls
back to. The boundary is enforced three ways, each with its own test: the code
refuses the two licensed classes in hosted mode, the image carries none of their
clients, and a network test shows nothing reaches a pyeconomics host. And
because an agent's session sends what it reads to a language model's provider, a
third party — which Bloomberg's terms (no redistribution, no moving its data to
any person) and the parent roadmap (Bloomberg's written confirmation before its
data reaches a language model) both keep its data from — no step lets a licensed
value into one: the maintainer's owner tools print only shapes and outcomes.

**ADR-0014's decisions (accepted 2026-12-01).** Step 2 wrote these as the ADR's
decisions, each with its alternatives and sources, and the maintainer accepted
all twenty-one as written below. None was amended; the changes Step 2's re-read
of the facts made to the drafted defaults are marked "re-read 2026-12-01", and
`docs/adr/0014-premium-data.md` is the record. The kickoff's answers deferred
the Bloomberg provider (decision 1: the Terminal permission is not held, issue
#444), so decisions 10 to 15 bind whichever later phase builds it, and Steps 12
and 13 read Deferred. A decision this roadmap's steps encode is never reopened
in a later step except by a superseding ADR.

1. **The vendor set.** Batch 1 (Steps 10 and 11) is Tiingo, Massive (formerly
   Polygon), Alpaca, Financial Modeling Prep, EODHD, Finnhub, Alpha Vantage and
   Nasdaq Data Link, each read over HTTPS through the existing transport with no
   vendor client. Twelve Data, in the parent's batch 1, is deferred to an issue:
   its terms of 2026-11-28 allow non-display use, which feeding a model is, only
   as each plan permits, and its pricing grants it only on the free Basic plan,
   which is not licensed for commercial use, and on Ultra (from $329 a month), so
   almost no user could feed it to a model lawfully (re-read 2026-12-01). A vendor
   ships only when two conditions hold, each recorded in the
   ADR: its terms let a user run their own key in software they run, for their
   own use; and the maintainer holds a key whose plan permits testing an
   open-source integration (a developer or open-source programme, a plan that
   allows development, or the vendor's written permission, asked privately).
   Alpaca's terms also ask 30 days' written notice before an application makes
   its services available, so the maintainer sends it at Step 2 and Alpaca
   merges only after the period. Of batch 2's eight, four are deferred whatever
   accounts the maintainer holds: `lseg-data`, `wrds` and `morningstar-data`
   cannot install beside this package's pandas 3 floor (each pins pandas below
   3, read 2026-11-30), LSEG and Morningstar require a developer or distribution
   licence of anyone who passes on an application built on their library, WRDS
   is for academic research only and needs an LGPL dependency, and Macrobond's
   licence bars automated downloading through third-party software and any agent
   or MCP client unless the user buys its data feed. Batch 2 (Step 14) is the
   subset of Databento, Interactive Brokers, Trading Economics and FactSet for
   which the maintainer holds an account or a trial at Step 2's kickoff
   (Databento alone, recorded 2026-12-01),
   each read over its documented HTTPS API through the existing transport where
   one serves the data (Databento's historical API, Trading Economics',
   FactSet's), so that only Interactive Brokers, reached through a socket to the
   user's own TWS or IB Gateway, needs a client (`ib_async`); each other batch-2
   vendor, and any batch-1 vendor that fails a condition, is deferred to its own
   issue with its research recorded, because a provider is never shipped without
   a real response to shape its cassettes and an owner smoke to prove it.
2. **Classes and `llm_use` from each vendor's terms.** Every batch-1 vendor is
   `byok`; Bloomberg's Desktop API and LSEG Workspace are `premium-local`; a
   batch-2 vendor's class follows its licence (a seat or machine licence is
   `premium-local`, a key on a plan `byok`). `llm_use` is `forbidden` where the
   terms bar artificial intelligence, language models, machine learning or the
   tool calls an assistant makes (WRDS; Bloomberg until it confirms otherwise in
   writing), never `allowed` (the registry's `llm-use` rule already refuses it
   for these classes, and every permission a vendor gives is the user's,
   recorded by the user's own opt-in), and `unclear` otherwise (Tiingo, whose
   terms of 2026-11-05 permit tool calls to a model at an approved inference
   provider with no training, section 1.7(b), the Enterprise licence of
   1.7(d)(ii) being for AI developers serving their own users; FMP, which allows
   personal use with AI assistants but bars relaying a key to an AI system;
   Massive, whose terms let AI tools process data only on the user's behalf;
   re-read 2026-12-01);
   `never_paid` is set where the terms bar commercial use. The provider's step
   reads the terms page again and records the date; a later change is a High
   defect (ROADMAP §5 rule 7).
3. **Credentials in parts.** `Authentication` gains named parts, each with its
   slot, its variable (`<PROVIDER>_<PART>`, a one-part provider keeping
   `<PROVIDER>_API_KEY`) and its keyring entry (`<provider>:<part>`), so a key
   id and a secret (Alpaca) or a username and a key (a batch-2 vendor) are
   first-class; `keys set` prompts for each part.
4. **The key chain.** The chain becomes: an explicit argument; a session key
   (`pyeconomics.data.credentials.session_key`, a context manager holding a
   `Secret` for one block and writing nothing); `<PROVIDER>_...`; the provider's
   declared aliases (the vendor's own variable names); the `.env` file; the OS
   keyring. `pyeconomics.toml` still holds no key, and the parent's `${VAR}`
   placeholders are not adopted: aliases and the `.env` file meet the same need
   without a second way to name a secret (ADR-0011 decision 12 stands).
5. **Vendor clients through session transports.** A source that needs its own
   client (Bloomberg's `blpapi`, a batch-2 SDK, OpenBB) is reached through a
   module in `data/transport/<vendor>.py` that imports the client lazily inside
   its functions; its provider declares `access=Access.SESSION`, no hosts and
   the extra that installs the client (never `blpapi`); the layering test lists
   each module, and only `data/transport/` reveals a key to a client. Each
   client's extra stays out of `[all]`, as `[bloomberg]` does (ADR-0002), so
   `pip install "pyeconomics[all]"` never pulls a vendor's client. A vendor with
   a documented HTTPS API is read through the existing transport rather than its
   client, so a client joins only where no such API serves the data.
6. **Plans, the usage ledger and quotas.** A provider declares its plans: limits
   per minute, hour, day and month, a monthly limit on unique symbols where the
   vendor sets one (Tiingo's free plan: 500; Bloomberg's monthly securities),
   and the plan's own storage and processing rules where its terms differ by
   plan (Tiingo's free plan forbids any persistent copy, section 1.6(a), and
   does not include the right to create or operate predictive models, section
   1.7(c), so on it a Tiingo series answers `data.get` but is refused to a
   model's binding). The user names theirs in `pyeconomics.toml` (`[plans]`);
   until they do, a provider is held to its first, free plan; and the limiter
   uses the named plan. An owner-only
   SQLite ledger beside the cache counts calls per provider per UTC day and
   month across processes, holding nothing but ids, dates and counts; where a
   vendor's terms require it (Tiingo's developer rules forbid logging users'
   API-usage metadata unless disclosed and opt-in), it counts that provider only
   after the user opts in, and the docs disclose it for every provider. A call
   that would pass a limit warns (`quota_near` at 80%, `quota_exceeded`) for a
   `byok` source, whose vendor answers 429 at worst, and is refused for a
   `premium-local` source with `quota-exceeded` (HTTP 429, exit code 7) unless
   inside `pyeconomics.data.quota.override()`, because exceeding a Terminal's
   limits can suspend its user's access. `pyeconomics data usage` shows the
   ledger.
7. **A first-use terms notice.** The first fetch from a `byok` or
   `premium-local` provider under a terms date issues one `DataWarning`
   (`terms_notice`) naming its terms page and the rules that bind the user,
   recorded in an owner-only state file so it returns only when the terms date
   changes.
8. **Licensed data is cached only by opt-in.** `may_store` refuses `byok` and
   `premium-local` frames unless `cache_licensed = true`, and refuses them
   whatever the setting when the user's plan forbids storage, deleting that
   provider's stored entries when the named plan changes to one that does; the
   first frame stored under it carries the provider's licence notice;
   storage-forbidden terms still win; the cache stays per-user and owner-only.
9. **Licensed values never reach an agent session, the repository or the hosted
   service.** A coding agent's session sends what it reads to a language model's
   provider, a third party: Bloomberg's terms forbid redistributing or moving
   its data to any person, the parent roadmap requires Bloomberg's written
   confirmation before its data reaches a language model, and vendors' terms on
   redistribution and artificial intelligence vary (decision 2). So no step lets
   an agent read a live paid response: the maintainer's tools
   (`scripts/byok_smoke.py`, the recorder, the Bloomberg smoke) print only case
   names, pass or fail, counts, column names, value types and problem slugs;
   cassettes for these classes are synthetic, with no observed number or free
   text; live checks of paid providers run on the maintainer's machine only,
   never in CI, so no vendor key is stored in GitHub; and `providers-live.yml`
   skips both classes.
10. **Bloomberg: install and session.** No published metadata names `blpapi` or
    Bloomberg's index (ADR-0002; decision 15 sets what `[bloomberg]` carries);
    the docs give Bloomberg's own install commands (its index, or conda-forge's
    `blpapi`), and the maintainer's Terminal environment names the index only on
    the command line, never in a tracked file. The session is the Desktop API on
    `localhost:8194`, a constant no setting or variable changes; the provider
    runs only on Windows (`platforms=(Platform.WINDOWS,)`, so `fetch` refuses
    elsewhere while its metadata stays visible to the docs and the site, which
    is how the parent's "registers only on Windows" is met), is `premium-local`
    and `forbidden` for language models, and fails fast when no Terminal
    answers.
11. **Bloomberg: requests.** Historical data answers `fetch` as date-indexed
    series (the path premium candidates use); reference data, single and bulk
    fields with overrides, answers `records` through new record types; field
    search, field info and instrument lookup answer `search` and `describe`; BQL
    (`//blp/bqlsvc`) is an experimental opt-in (`bloomberg_bql = true`) outside
    the public-API promise, because no official Bloomberg document describes it
    (only third-party code does, read 2026-11-30). Intraday bars and ticks are
    deferred, amending ROADMAP §4 6.2 and its acceptance criterion: §6 excludes
    tick and intraday data in every phase, the frame contract indexes
    observations by date, and no model reads them. Real-time subscriptions stay
    out (6.2).
12. **Bloomberg: the hit budget.** Bloomberg meters reference-data hits as
    securities times fields per request, whatever the rows returned, and answers
    a request past a limit with a `LIMIT` error (`DAILY_LIMIT_REACHED`,
    `MONTHLY_LIMIT_REACHED`); it publishes no figures, and university guides
    cite 500,000 hits a day and advise at most 5,000 to 7,000 unique securities
    a month (read 2026-11-30). Before each request the provider counts its hits
    and its new unique securities against the user's daily and monthly budgets
    in the usage ledger, de-duplicates and batches within the API's request
    sizes (400 fields for reference data, 25 for historical), and refuses an
    over-budget request unless inside `quota.override()`; a `LIMIT` error is
    never retried. The drafted defaults are 50,000 hits a day and 3,000 unique
    securities a month, a tenth and under half of the guides' figures; the
    maintainer confirmed them at Step 2.
13. **Bloomberg: testing without a Terminal.** The spike's fake session drives
    the provider's logic in the main suite, behind the `BloombergTransport`
    protocol the parent names. Each backend's thin adapter has its own tests:
    xbbg's through its own mock engine (`xbbg.testing`), in the main suite;
    `blpapi`'s through `blpapi.test` (in 3.26.10.1: `createEvent`,
    `appendMessage`, `deserializeService`), in a separate `bloomberg-sdk` CI job
    that installs `blpapi` from Bloomberg's index pinned by version and SHA-256,
    on Ubuntu and Windows, and is not part of the `test` aggregate, so an outage
    of Bloomberg's index cannot block a merge; a weekly run alarms. No Bloomberg
    schema text is committed (`blpapi`'s licence allows copies but no
    modification, and this repository is Apache-2.0): the tests write minimal
    schemas of their own. The maintainer's recorder writes raw recordings to a
    git-ignored folder on the Terminal machine, and a scrubber turns each into a
    synthetic cassette (shape kept, every value replaced), the only form an
    agent reads. Live tests run only when `PYECONOMICS_BBG_LIVE=1` is set and
    the port answers.
14. **Bloomberg: mappings and identifiers.** Mappings are catalog candidates
    (`tier=premium`) in the topic modules, never a YAML file (the catalog ships
    as Python modules that `registry.validate()` checks, and a second format
    would need a second parser; PyYAML's missing CPython 3.15 wheel, the
    drafted reason, ended with 6.0.4); each is listed
    in a ledger in `data/catalog/premium.py` with the date and the Terminal
    function (FLDS, SECF) the maintainer verified it with, and a test refuses an
    unverified premium candidate. Raw securities and fields pass straight
    through as provider series. ISIN, CUSIP and FIGI identifiers map to a
    Bloomberg security through the existing `openfigi` provider before a
    request.
15. **Bloomberg: backends.** Two backends behind the one protocol, the provider
    choosing `blpapi` when it imports and xbbg otherwise. `blpapi` (3.26.10.1,
    read 2026-11-30) is Bloomberg's own SDK: absent from PyPI, served by
    Bloomberg's index and conda-forge, with `py3-none` wheels bundling the C++
    runtime for Windows, Linux x86-64 and macOS arm64, under a proprietary
    licence that allows copies and forbids modification. xbbg (1.8.1,
    Apache-2.0, on PyPI, a Rust core since 1.0.0) needs no `blpapi`, only the
    Bloomberg runtime library a Terminal's Desktop API installs; it provisions
    a runtime of its own only when a source is configured, which pyeconomics
    never does, and its persistent field cache is turned off (re-read
    2026-12-01). So `[bloomberg]` carries xbbg and never `blpapi`, and
    `pip install "pyeconomics[bloomberg]"` gives a working provider on a
    Terminal machine with no extra index; ADR-0002's row ("the pure-Python side
    only") is amended to "xbbg, never `blpapi`". Alternatives: `blpapi` only,
    with `[bloomberg]` empty (the parent's plan without the second backend), or
    xbbg only.
16. **The vendor tier and `strict`.** `Tier.VENDOR` (a commercial source on the
    user's own paid key) joins between `aggregator` and `premium`, and
    `registry.validate()` holds a concept's candidates to that order. A vendor
    or premium series joins a concept only where its definition is identical;
    one that differs is a premium-only or vendor-only concept of its own.
    `strict` joins the shared series options, so every surface takes it, and
    `bind` takes it too; every manifest keeps the chain tried.
17. **The local app's key settings.** A `/settings/` page exists only in the app
    wheel's build; its routes (`/local/keys`) are mounted only in local mode,
    outside `/v1/` and the OpenAPI document, and refuse a request whose Host is
    not loopback, whose `Origin` is not the server's own, whose `Sec-Fetch-Site`
    is not `same-origin`, or which lacks the required custom header and JSON
    body; they never answer a CORS preflight. The keyring is the only store; the
    page never shows a stored key and clears its fields after each request;
    plans and the cache opt-in are shown with the command that changes them, not
    edited from the page (alternative: a read-only page that only prints
    `keys set` commands).
18. **The OpenBB bridge.** An `openbb` extra carries `openbb-core` (2.0.1,
    Apache-2.0, which resolves on every CI cell, Python 3.15 included) and
    nothing AGPL (ADR-0001, ADR-0004); OpenBB's AGPL provider extensions pin
    `openbb-core` below 2.0 and cannot install beside OpenBB 5 in any case,
    except `openbb-yfinance` 2.1.0, which stays the user's own choice. The
    meta-provider reaches the user's configured OpenBB providers through a
    session transport; its series take the class and `llm_use` of the OpenBB
    provider behind them from a declared table, an unlisted one being `byok`
    with `llm_use` `unclear`; OpenBB candidates join no catalog concept.
    pyeconomics models reach OpenBB as a router extension: an
    `openbb_core_extension` entry point named `pyeconomics`, resolving to a
    constructed `Router`, so its commands appear as `obb.pyeconomics.*` and
    under `/api/v1/pyeconomics/`. The entry point lives in pyeconomics itself
    (ADR-0002's one distribution) and its module is loaded only by OpenBB; if
    the installed `openbb-core` is a major version the module does not support,
    it registers an empty router and warns rather than break OpenBB's import,
    which rebuilds its static package whenever its extensions change. A CI job
    tests it beside OpenBB 5.x on Python 3.12 to 3.14 (the full `openbb` bundle
    does not resolve on 3.15, read 2026-11-30). OpenBB's stewardship passed to
    the OpenBQ Foundation in 2026 and its hosted Workspace now redirects to
    BrightQuery's product, so Workspace support is not a goal; `openbb-api`
    serves the router to any Workspace-style client unchanged. Alternative: a
    separate `pyeconomics-openbb` distribution that makes the extension opt-in,
    at the cost of a third PyPI project.
19. **Referral links.** Referral links appear only in the provider guides (never
    in a value type, a site page or the package), each labelled "referral link"
    beside it under the FTC's endorsement guides, from one data file
    (`docs/data/referrals.toml`: provider, URL, category `data` or `software`)
    whose `enabled` switch ships `false`. A test refuses an entry for a provider
    that is a broker-dealer, an investment adviser or an issuer of securities
    (Alpaca and Interactive Brokers among them) and any category but data or
    software. Turning the switch on is the maintainer's decision, in a pull
    request of their own.
20. **`econometrics.time_series`' default profile (#158).** "A transform never
    fills a gap" stands. The default profile moves to two monthly series with no
    missing month since 2005, verified against each source's full history; the
    CPI and unemployment pair stays as a named profile with its card note.
    Alternative: keep the profile and the note (#158's option 3).
21. **The release.** Phase 6 ships as the next free minor when Step 18 runs
    (expected `1.1.0`; Phase 7's batch releases share the numbering in merge
    order), after one dogfooding round on staging and the local app, every paid
    provider's owner smoke and a `.devN` rehearsal on TestPyPI; production is
    deployed by the tag, and its image is inspected for vendor clients.

**Premium data rules.** Five rules hold for every step from Step 8 on, and Step
8 writes them into `AGENTS.md`:

- **Licence rule.** Every paid provider is classed from its own terms page, read
  again at its step and dated (ADR-0005; ADR-0014 decision 2): `byok` for a key
  on a plan, `premium-local` for a machine or seat licence. Hosted mode refuses
  both before any request, in the resolver, the provider gate and the snapshot
  set; the hosted image carries none of their clients; and their data is cached
  only by the user's opt-in. A terms change is a High defect.
- **Licensed-data rule.** No value from a `byok` or `premium-local` source
  reaches an AI agent's session, the repository, a fixture, a published
  notebook, the documentation or anything pyeconomics hosts. Agents read only
  synthetic cassettes; live checks run through the maintainer's tools, which
  print shapes and outcomes and never a value; a test that fails on a live
  answer names the case and the problem slug, never the data. The same holds for
  keys (AGENTS.md "Never print secrets").
- **Credential rule.** A key, in every part, is read only through the chain as a
  `Secret`, revealed only in `data/credentials/` and `data/transport/`, stored
  only by `keys set`, the local app's loopback routes and `store_key` into the
  OS keyring, and never written to `pyeconomics.toml`, a log, a manifest, a
  cache entry, the usage ledger, an export, a problem, an issue, a pull request
  or a chat. No vendor key is stored in GitHub, so no workflow runs a paid
  provider live. A proxy's credential is a key. The maintainer sets a key with
  the command a step prints; a value never transits chat.
- **Session-transport rule.** A vendor's own client is imported only inside its
  module under `data/transport/`, lazily, behind the extra its provider
  declares, and never by a model, a surface or `core/`; `blpapi` is named in no
  published metadata and installed only by the user, from Bloomberg's own index
  or conda-forge.
- **No-surface-code rule.** A provider appears on every surface through the
  registry alone: its reference page, the site's `/sources/`, the CLI's
  `data sources`, the MCP server's descriptions and the capability matrix are
  generated from its `ProviderInfo`; no step writes surface code for one
  provider.

**Parallel-phase rule.** Phase 7 runs beside this phase from the same `main`,
each phase's steps in their own worktrees and conversations (the Worktree rule).
The phases share files, and a rebase — never a merge of `main` — keeps both
sides of each: `pyproject.toml` and the files that move with its version;
`CHANGELOG.md`'s `[Unreleased]` section; `docs/public-api.md` and its
fingerprint in the changelog (recomputed after the rebase); `AGENTS.md` (each
phase adds its own rule sections); `docs/roadmap/ROADMAP.md` (each phase marks
only its own section and the header line names both);
`.github/workflows/phase-verify.yml` (each appends its own matrix entry) and
`main`'s required checks; the OpenAPI, MCP and schema snapshots (regenerated
with `--snapshot-update` and reviewed after the rebase);
`docs/mcp-evaluations.md`; and the visual baselines (redrawn only by CI, per the
Design rules). The web suites bind fixed loopback ports (`wrangler dev` on 8788,
the local API on 8798, the e2e API on 8799 or `E2E_API_PORT`): a session checks
they are free before it starts them and stops what it started (the machine's
"stop what you start" rule), and two sessions never run them at once.

**Releasable-main rule.** Phase 7 releases a minor version per catalog batch,
and any release tags `main`'s head, so every Phase 6 step leaves `main`
releasable: its changelog entry under `[Unreleased]`, `docs/public-api.md` and
its fingerprint current, its docs built, and nothing half-wired (a provider
merges with its tests, cassettes, notices row and docs, or not at all). A Phase
7 release that ships Phase 6 work early ships it complete; Step 18 then releases
whatever Phase 6 work remains, and verifies on production the carried changes
that release did not already verify.

**Public-API rule.** ADR-0003 governs every change from 1.0.0
(`docs/public-api.md`): this phase's additions — provider ids, credential parts
and aliases, settings (`plans`, `cache_licensed`, `proxy`, `bloomberg_bql`), the
`quota-exceeded` problem, `strict` on the series options and `bind`, the
`vendor` tier, new concept ids, new record types, the `data usage` command and
the extras — are minor changes, each listed in `docs/public-api.md` with the
fingerprint moved in `CHANGELOG.md` in the step that adds it. Nothing public
breaks before 2.0.0. A provider id or concept id is permanent once a release
ships it; `scripts/release_ledger.py` records it at Step 18. The local app's
`/local/keys` routes and BQL's opt-in are declared outside the promise, in
`docs/public-api.md`'s "What is not".

**Version rule.** Step 1 moves `main` from `1.0.0` to `1.1.0.dev1` unless Phase
7 has already moved it. Step 18 rehearses `1.Y.0.devN` on TestPyPI and releases
`1.Y.0`, the next minor no release has used (`1.1.0` if Phase 7 has not released
first). `pyeconomics-app` always carries the same version as `pyeconomics`, and
`CITATION.cff` and `server.json` follow `pyproject.toml` at every commit
(`tests/unit/test_app_version.py`). No model's outputs change in this phase, so
no model version moves; Step 5's default profile and Step 13's new profile
change bindings, not outputs, and are recorded in the changelog and the release
notes.

**Dependency rule.** Every Python dependency Phase 6 adds — to a provider's
extra or a dependency group — is added with `uv add --no-config` (and
`uv lock --no-config`, `uv export --no-config`, so the user-level index never
reaches `uv.lock`) and passes pip-audit and the ADR-0004 licence allowlist on
its whole closure; an exception needs the maintainer's approval and a dated
entry in `scripts/checks/licence_exceptions.toml`. No batch-1 vendor needs a
client: each is read over HTTPS through the existing transport, and so is every
batch-2 vendor that documents an HTTPS API (ADR-0014 decision 5). Every vendor
client sits behind its own extra, outside `[all]`, and in the derived banned
list the hosted image is checked against. Facts read from PyPI and Bloomberg's
index on 2026-11-30; the hooks and the lockfile at step time are the authority:

| Package | Latest | Licence | Use (step) |
| --- | --- | --- | --- |
| xbbg | 1.8.1 | Apache-2.0 | `[bloomberg]` backend (11, deferred: #444) |
| narwhals | 2.30.0 | MIT | xbbg's one dependency (11, deferred: #444) |
| blpapi | 3.26.10.1 | proprietary | never a dependency (11, deferred: #444) |
| openbb-core | 2.0.1 | Apache-2.0 | `[openbb]` (15) |
| ib_async | 2.1.0 | BSD-2-Clause | `[ibkr]`, if admitted (13) |
| lseg-data | 2.1.1 | Apache-2.0 | none: pins pandas below 3 |
| wrds | 3.5.0 | BSD-3-Clause | none: pandas below 2.3, LGPL dep |
| morningstar-data | 1.13.0 | Apache-2.0 | none: pins pandas below 3 |

`blpapi`'s licence allows copies and forbids modification; the user installs it
from Bloomberg's index or conda-forge, and only the `bloomberg-sdk` CI job
installs it here, pinned by version and SHA-256. `openbb-core`'s closure brings
`requests` (and so certifi, under its reviewed MPL-2.0 exception), `aiohttp`,
`websockets` and `ruff`, which it lists as a runtime dependency. `ib_async`'s
wheel declares "Other/Proprietary License" in its classifiers while its
repository's licence is BSD-2-Clause, so it joins only with a reviewed
exception, and it pins `tzdata` below 2026, which Step 14 checks against the
core's resolution. Databento's, Trading Economics' and FactSet's clients
(`databento` 0.91.0, Apache-2.0; `tradingeconomics` 4.5.11, MIT; `fds.sdk.*`,
Apache-2.0) are not needed while their HTTPS APIs serve the data.

**Wheel rule.** Unchanged from Phase 5: CI runs Python 3.12–3.15 on Ubuntu,
Windows and macOS, so a dependency installs from a wheel or is pure Python on
every cell. A vendor client without a wheel for a cell joins its extra only
under the Wheel rule — an environment marker, the maintainer's approval, an
issue, `Provider.excluded`, and the gap asserted in tests
(`tests/extra_gaps.py`), never a skip. `blpapi` is never a dependency of any
kind; the `bloomberg-sdk` job installs it only on the Python versions and
platforms Bloomberg's index serves.

**Cross-phase verification rule.** `phase-verify.yml` runs `verify-phase01.sh`
to `verify-phase05.sh` (`--fast` and `--security`) on every Phase 6 pull
request, and those checks were written against earlier trees. When a Phase 6
change legitimately invalidates one, the same pull request narrows the check to
the invariant it was protecting, never deletes it, and appends a line to a `##
Post-merge addendum (<YYYY-MM-DD>) — Phase 6 changes to verify-phase0N.sh`
section at the end of that phase's roadmap. The ones this roadmap foresees:

| Check | What it pins today | Step |
| --- | --- | --- |
| Phase 3 check 30 | entry points and ledger equal the 31 ids | 9 |
| Phase 3 check 19 | no `import blpapi` anywhere under `src/` | 11 (deferred: #444, so it stands unchanged) |
| Phase 4 and 5 container checks | three banned distributions | none |
| Phase 5 check 82 | 1.0.0's ledger entries unchanged | none |

Phase 3 check 30 narrows to: the 31-id source plan is a subset of the released
ledger, and every released id is still an entry point. Phase 3 check 19 narrows
to: `blpapi` is imported only inside a function in
`src/pyeconomics/data/transport/bloomberg.py`, never at module level, and never
by name in published metadata. The container checks keep passing because the
derived list still holds their three names, and check 82 admits new ledger
entries.

**Contract-change rule.** Steps 3–18 build on contracts Phases 3 to 5 fixed. A
step that cannot be completed without a contract change makes it in-step (Triage
rule: an upstream gap that blocks the step): the smallest change that works,
every surface, golden case and snapshot kept green, the owning step's `<task>`
block patched and the change added to the carry-over checklist in this file's
last section. This roadmap foresees these additive changes: a package version in
each cache entry (Step 4); a body kind on `Request` (Step 4); a declared vintage
start (Step 5); the `proxy` setting (Step 6); credentials in parts, aliases,
session keys, plans, the ledger, the `quota-exceeded` row, the terms notice and
`cache_licensed` (Step 8); the local routes (Step 9); Bloomberg's record types
(Step 12); the `vendor` tier and `strict` (Step 15). A change to a decision an
Accepted ADR records is a superseding ADR in the same pull request
(`docs/adr/README.md`). ADR-0014 extends ADR-0011's decisions on the key chain,
the cache and the provider contract by addition only, and each extended ADR gets
a dated amendment line pointing to it, as ADR-0011's and ADR-0013's amendments
of 2026-11-16 do.

**Branch strategy.** Every step in this phase lands on its own short-lived
feature branch (`feature/phase06-step<M>-<slug>`), opens a pull request against
`main`, waits for the project's CI workflow to go green, and squash-merges with
a Conventional Commits subject line. Direct pushes to `main` are blocked by
branch protection. See the parent project's ROADMAP "Branch management strategy"
section for the canonical naming convention, PR rules, and release tagging —
this paragraph confirms those rules apply unchanged within this phase. Per-step
branches are listed on each step header below as `**Branch:**` so reviewers can
map commits 1:1 to the step they implement.

**Branch-first execution rule.** The very first action of every step — before
reading any files, before running any tool, before drafting any change — is to
check out the branch named in that step's `**Branch:**` line:

```sh
git checkout -b feature/phase06-step<M>-<slug>
```

This is non-negotiable. `main` is protected with `enforce_admins: true`, so a
commit on `main` cannot be pushed and must be rewound or rebased onto the
feature branch before the PR can open — an avoidable round-trip. If you discover
mid-step that you started on `main`, recover by running the same
`git checkout -b` command immediately (uncommitted changes carry over to the new
branch), then continue. AI coding agents executing a step from this roadmap must
treat the branch checkout as Step 0 of every step.

**Worktree rule.** One working tree, one step in flight — the lifecycle below
assumes the primary checkout. A second working tree is created only with
`git worktree add`, and only for the three cases the parent ROADMAP "Worktree
strategy" sanctions: a `hotfix/` branch interrupting this step (cut from
`origin/main` in its own worktree so this step's tree is untouched); steps the
Execution Order below explicitly draws in parallel (each in its own worktree AND
its own conversation); and worktree-isolated subagents inside a step (throwaway
trees that merge back into the step branch locally and are removed before the PR
opens). Phase 7 runs beside this whole phase, which the parent's "Worktree
strategy" names as its chief declared-independent case, so a Phase 6 step runs
in its own worktree whenever a Phase 7 step is in flight
(`/roadmap-step 6 <M> --worktree`) and uses the primary tree only when none is.
In those cases Stage 1 becomes `git fetch origin && git worktree add -b
feature/phase06-step<M>-<slug> <worktree-path> origin/main`, the worktree is
bootstrapped before any test or build (fresh dependency install and env files —
a worktree has none of the primary tree's untracked state, and it must never
borrow the primary tree's editable install); Stage 3/4 rebase onto `origin/main`
preserving every other step's `Complete` mark if a sibling PR merged first;
Stage 4 merges from inside the worktree with `gh pr merge <PR_NUMBER> --squash`
(omitting `--delete-branch`, which fails trying to check out `main`); and Stage
5 removes ONLY this worktree from outside it BEFORE deleting its branch, leaving
active sibling worktrees untouched, then brings the primary tree up to
`origin/main` when it has no uncommitted edits and sits on `main` or detached at
a commit `origin/main` contains; in any other state it leaves the tree alone and
the final response says so, because the roadmap the operator reads there does
not show the mark yet. (`/roadmap-step <P> <M> --worktree` executes this flow.)
Undeclared parallelism is a lifecycle violation, not a shortcut. Worktree
location for this project: git-ignored `.worktrees/<branch-slug>/` inside the
repository, matching the parent ROADMAP; bootstrap with `uv sync --locked`
inside it, `npm ci --ignore-scripts` in `tools/node/` and `npm ci` in `web/` for
a step that runs the web suites.

**Security-first execution rule.** Security is not a phase — it is a gate on
every commit of every step. Before each `git commit`, the step's work must pass
the local, fail-closed security gate: secret/PII scan clean, SAST clean,
dependency audit clean, and a diff review confirming no sensitive data (PII,
credentials, tokens) and no new insecure pattern (injection, weak crypto,
over-broad scope, secret in a client bundle or log line). This gate is wired
into the pre-commit hook and re-run in CI, so a security issue introduced while
implementing a step is caught during development — before it reaches the branch,
the PR, or `main`. See the parent project's ROADMAP "Security & privacy
strategy" → "Per-step security gate" for the canonical checks and tooling; each
step's XML `<task>` carries a `<security>` block restating them for the agent,
and each step's Acceptance Criteria ends with a security check. AI coding agents
executing a step MUST treat the security gate as part of the step's definition
of done, exactly like its tests. This matters most on projects handling client
PII or secrets: the operator running a step's prompt must not be able to
introduce a data-exposure risk that only surfaces after merge. In this phase
that means users' paid keys and licensed market data above all (the
Licensed-data rule).

**Deploy-and-verify rule.** Merged is not deployed, and deployed is not
released. Every step header carries a `**Deploys:**` line naming the surface and
environment the step's merge reaches — or `nothing beyond merge` — and when
going live needs a release, a version-floor bump, a migration, or a redeploy,
the line says so and this step (or a named follow-on step) owns that event. For
a step whose Deploys line names a surface, Stage 4 of the lifecycle does not end
at the squash-merge: the step's acceptance criteria carry a **Deployed &
verified** bullet (the surface's version/health endpoint reports this build, and
the changed behaviour is exercised in the target environment with real
authentication via the hands-off recipe the step names), and that bullet must be
green before the step is declared complete. A step that introduces a required
environment variable or shared secret verifies at kickoff that it exists in
every target environment and proves shared values by an authenticated round-trip
— never by listing env names. In this phase most steps reach staging through
`deploy-staging.yml` and production only through Step 18's release (or a Phase 7
batch release that tags first), and Step 18 verifies the carried changes on
production. See the parent ROADMAP "Release & deployment strategy" for the
surfaces table, promotion path, staged-rollout rule, migrations, and rollback.

**Triage rule.** Findings surfaced while executing a step are classified before
they are acted on, per the parent ROADMAP "Defect handling & triage": spec rot →
edit this roadmap's affected `<task>` block now; upstream gap → patch the
earlier step's prompt and add it to the carry-over checklist; implementation bug
→ fix in-step only if it blocks this step's acceptance criteria, otherwise an
issue and its own branch in a fresh conversation; architectural question → an
issue for a future phase; process improvement → recorded where the next
conversation will read it; security finding → jumps the queue by severity. A
step's PR contains the step plus blocking fixes only, and lists the issues it
opened. When a merged PR auto-closes an issue, the environment check is what
earns the close — reopen or follow up if a gap remains.
`docs/phase06-qa-findings.md` is the rollup: every finding, its class, and the
guard added so the class cannot recur.

**Status rule.** Every step carries a `**Status:**` line directly under its
`## Step N — …` heading, before the Goal, and this file on `main` is the ledger
of what is done — never a chat transcript, never a later conversation
reconstructing history from `git log`. The line reads `Not started` when this
roadmap is written and is flipped by the step's OWN pull request: at Stage 3,
right after `gh pr create` returns the PR number, the agent sets it to
`Complete — PR #<n> (<YYYY-MM-DD>)`, appends ` ✅` to the step's heading
(`## Step 3 — Operations and Legal Follow-ups ✅`) so the completion shows in the
rendered preview, the outline, and the table of contents, sets the step's
Summary Table Status cell to `Complete — PR #<n>`, commits that edit on the step
branch, and pushes. The PR therefore carries its own completion mark, and the
roadmap on `main` says a step is complete exactly when that step's PR merges —
never before. This file's phase-level `**Status:**` line (under the title) and
the parent project roadmap are marked the same way, in the same commit: Step 1's
PR flips both from `Not started` to `In progress` (the parent's `### Phase 6`
line reads `In progress — phase06-roadmap.md`, and its "Phase Complexity
Summary" row reads `In progress`), and the final step's PR flips both to
`Complete — …` (the parent's with its row in the "Phase Complexity Summary"
table and the header `> **Status:**` line) and appends ` ✅` to this file's `# `
title and to the parent's `### Phase 6` heading, so the project roadmap shows a
finished phase the way this file shows a finished step. Phase 7's steps mark
their own phase in the same parent file; a rebase keeps both phases' lines.
There is no separate "update the roadmaps" chore: a step whose PR merged without
its Status line is a lifecycle violation, and the next step's Stage 1 (and
`/roadmap-step`) refuses to start until the previous step reads `Complete`. If a
post-merge check fails — a Deployed & verified bullet, an alarm that never fired
— the step is NOT complete despite the merged line; say so, and the `hotfix/` PR
that completes it appends its own number to the line.
`grep -n '^\*\*Status:\*\*'` on this file is the phase's progress report, and
the ✅ headings are the same report at a glance.
A step a later decision defers reads `Deferred — <the decision>, issue #<n>
(<YYYY-MM-DD>)` instead (Steps 12 and 13, by ADR-0014 decision 1): it is no
prerequisite of any later step, so Step 14 follows Step 11, and it counts as
closed when the final step checks that every other step reads `Complete`.

**Step lifecycle.** Every step in this phase follows the exact same six-stage
lifecycle, in order, with no exceptions. Each stage is a hard checkpoint — if a
stage is skipped, branch protection or the next step's Stage 1 will fail loudly,
and that is the safety net. AI coding agents MUST execute all six stages before
declaring a step complete.

1. **Create the branch.** Before any Read / Edit / Bash, run
   `git checkout -b feature/phase06-step<M>-<slug>` from a clean, up-to-date
   `main`. The exact branch name comes from this step's `**Branch:**` line. When
   the Worktree rule applies, the equivalent is `git fetch origin && git
   worktree add -b <branch> <worktree-path> origin/main`, followed by the
   worktree's bootstrap.

2. **Work on the branch, passing the security gate before every commit.** All
   commits land here, each signed off (`git commit -s`). Never push to `main`
   directly — branch protection (`enforce_admins: true`) rejects it. Before each
   `git commit`, run the local security gate (secret/PII scan, SAST, dependency
   audit, sensitive-data diff review — see the step's `<security>` block and the
   parent ROADMAP "Per-step security gate"). It is fail-closed: a finding blocks
   the commit, so a security issue in this step's work is caught here, before
   the PR and before `main`.

3. **Open the PR, then mark the step.**
   `gh pr create --base main --head <branch>` with a Conventional Commits title
   and a body that references this roadmap step and its acceptance criteria. One
   PR per step; never bundle two steps into one PR. Then, with the PR number in
   hand, set this step's `**Status:**` line (directly under its heading) to
   `Complete — PR #<n> (<YYYY-MM-DD>)`, append ` ✅` to the step's `## Step`
   heading, set its Summary Table Status cell to `Complete — PR #<n>`, commit
   that edit on the step branch (`docs: mark Phase 6 Step <M> complete`), and
   push — the PR now carries its own completion mark, so the roadmap on `main`
   will say the step is complete exactly when the PR merges (Status rule). If a
   sibling parallel step merged first, rebase onto `origin/main` preserving
   every other step's `Complete` mark before pushing. On the phase's first step
   (or while phase status is still `Not started`), the same commit sets this
   roadmap's phase-level `**Status:**` (under its title) and the parent project
   roadmap's Phase 6 `**Status:**` to `In progress`; on the final step (once
   every other step already reads `Complete` on `origin/main`), both flip to
   `Complete`, with ` ✅` appended to this roadmap's `# ` title and to the
   parent's `### Phase 6` heading.

4. **Wait for green checks, then squash-merge.** Every required status check
   (the gate's jobs, lint, types, the aggregate `test` gate, package, lockfile,
   pr-title, dco, and the `phase-verify.yml` matrix entries for every phase,
   `06` among them once Step 19 adds it) must report success. If the PR goes
   BEHIND main while waiting, refresh with `gh pr update-branch --rebase` —
   never merge `main` into the branch; `required_linear_history: true` enforces
   rebase. Once every check is green:

   ```sh
   gh pr merge <PR_NUMBER> --squash --delete-branch
   ```

   In a linked worktree, omit `--delete-branch`
   (`gh pr merge <PR_NUMBER> --squash`) so `gh` does not try to check out `main`
   locally while `main` is checked out elsewhere; `delete_branch_on_merge` (or
   `git push origin --delete <branch>`) retires the remote branch. If this
   step's `**Deploys:**` line names a surface, the merge is not the finish line:
   run the Deployed & verified check from the acceptance criteria against the
   target environment now (see the Deploy-and-verify rule) before declaring the
   step complete.

5. **Retire the branch (remote + local).** The `--delete-branch` flag plus the
   repo's `delete_branch_on_merge: true` setting retire the remote
   automatically. Sync local state and prune the merged branch plus any other
   `[gone]` labels left over from prior PRs:

   ```sh
   git switch main
   git pull --ff-only origin main
   git fetch --prune origin
   git branch -vv | grep ': gone]' | awk '{print $1}' \
     | xargs -r git branch -D
   ```

   If this step ran in its own worktree, remove ONLY this worktree from outside
   it FIRST — `git worktree remove <worktree-path>`, then `git worktree prune` —
   before deleting `<branch>`, because `git branch -D` refuses a branch still
   checked out in a worktree. Leave any active sibling parallel worktree
   untouched. Then bring the primary tree up to `origin/main`, since its roadmap
   is the one the operator reads, when it has no uncommitted edits to tracked
   files (`git -C <primary-tree> status --porcelain --untracked-files=no` prints
   nothing): on `main`, `git -C <primary-tree> pull --ff-only origin main`;
   detached at a commit `origin/main` contains (`git -C <primary-tree>
   merge-base --is-ancestor HEAD origin/main`), `git -C <primary-tree> checkout
   --quiet --detach origin/main`. In any other state leave it untouched, and say
   so in the final response, before the completion line. Confirm with
   `git branch -vv` that only `main` and intentional active/long-lived branches
   remain locally, and once no parallel steps are in flight, `git worktree list`
   shows only the primary tree.

6. **Dispose of every finding, declare completion, then new conversation.**
   Before you declare anything, walk the findings this step surfaced and send
   each to its destination per the Triage rule — a note that a later step needs
   is edited into that step's `<task>` block now; a wrong claim in this step's
   spec is fixed in this roadmap now; an implementation bug is fixed in-step or
   exists as an issue with a number; a judgement call you made in the diff is
   explained in the PR body; a process lesson is written where the next
   conversation reads it. A finding you can only *describe* has not been
   disposed of, and an undisposed finding is an unmet acceptance criterion. Only
   once the PR is merged — and `main` therefore carries this step's `Complete`
   Status line — every acceptance criterion is affirmatively met, and every
   finding has a destination, say so plainly: end your final response with an
   explicit, unhedged completion line — verbatim shape "Step M is complete. You
   can now move on to Step M+1." — so the operator has a clean stopping point at
   which to close this conversation. That line is the LAST line of the response.
   Nothing follows it: no "Follow-ups (non-blocking)", no "Notes", no "Next", no
   "worth a glance", no suggested improvements. If you want to show your work, a
   short ledger may PRECEDE the line, one entry per finding naming its
   destination (an issue number, a file you edited, the PR body) — never an open
   item. If any acceptance criterion is NOT met, or any finding has no
   destination yet, do the opposite — state plainly that the step is NOT
   complete, name what is outstanding, and do not emit the completion line.
   "Done" means done, not "done, but here is what you still have to do". Then,
   for phase-boundary hygiene, the operator closes this Claude Code / Cursor /
   Codex session and opens a fresh one before starting Step M+1; the new
   conversation begins again at Stage 1 of this lifecycle, with the next step's
   `**Branch:**` line driving the `git checkout -b` command. No work straddles
   two steps.

---

## Current State (as of Phase 5)

### Data layer and provider contract surface

- `src/pyeconomics/data/` holds the data layer ADR-0011 fixed in Phase 3: 31
  providers registered through the `pyeconomics.providers` entry-point group (16
  `hosted-safe`, 15 `library-only`), each a `DataProvider` subclass with a
  `ProviderInfo` (`data/providers/base.py`): id, terms (licence class, terms
  page and date, attribution, notice, `llm_use`, cache policy), authentication,
  hosts, rate limits, capabilities (`fetch`, `search`, `describe`, `vintages`,
  `records`, `bulk`), the extra it needs, its platforms, `automated_collection`
  and `never_paid`. The public operations are final and hold the gates (`_gate`:
  disabled providers, then `check_configuration`, the licence gate in hosted
  mode, the platform and the extra) before any cache read or request; a provider
  overrides only `build_*` and `parse_*` hooks.
- The contract already holds a non-HTTP source. `Access.SESSION` with no hosts
  and an `exchange()` override is the path for a desktop API, and
  `tests/providers/test_bloomberg_spike.py` runs a premium-local, Windows-only
  provider with a hit budget over a fake session, with no Bloomberg library;
  `docs/data/writing-a-provider.md` "Sources that are not HTTP" records what it
  found. Library-backed sessions already live under `data/transport/` (`sdmx.py`
  for sdmx1, `yahoo.py` for yfinance's opt-in session), which is the only
  package that opens a socket, builds a request URL or reveals a key
  (`tests/data/test_layering.py`).
- `LicenceClass` (`core/provenance.py`) already carries ADR-0005's five classes,
  `byok` and `premium-local` among them, with `hosted_allowed` true only for
  `hosted-safe` and `user-supplied`; no provider is classed `byok` or
  `premium-local` yet. `catalog.definitions.Tier` already has `premium` ("Phase
  6 adds the first") beside `originator` and `aggregator`.
- The cache (`data/cache/`) is one owner-only SQLite file whose key is provider,
  dataset, series, the credential-free query and the vintage;
  `cache.policy.may_store` stores anything whose terms allow storage and is not
  `user-supplied`. It records no parser version (#136), and it would store a
  `byok` or `premium-local` frame by default, where the parent roadmap asks for
  opt-in caching of licensed data.
- `HttpTransport` (urllib3 with truststore) reads no proxy variables (#113) and
  has not run under Pyodide, nor has the cache (#114, #116). A maintenance page
  answered with HTTP 200 reads as a malformed answer rather than an outage
  (#163), and a host that sends GitHub's runners something other than its file
  fails the parse (#430).

### Credentials and configuration surface

- `data/credentials/chain.py` resolves one key per provider: an explicit
  argument, `<PROVIDER>_API_KEY`, the same variable in the strict `.env` file in
  the configuration directory, then the OS keyring (service `pyeconomics`, user
  the provider id) under the `keyring` extra. A key is a `Secret` from the
  moment it is read; `has_key` and `key_source` answer without creating one;
  `store_key` and `delete_key` write the keyring only, and only
  `pyeconomics keys set` and `keys delete` call them, from a hidden prompt or
  `--stdin`.
- `Authentication` places one key in a query parameter, body field or header
  (with `KeySlot` alternates for a source whose API versions differ). Nothing
  models a credential in two parts (a key id and a secret) or a source's own
  environment variable name.
- `pyeconomics.toml` and `PYECONOMICS_*` hold settings only and refuse anything
  named like a secret (ADR-0011 decision 12). The transport holds each provider
  to its published rate limits within one process; nothing counts calls across
  processes or knows a user's plan.

### Catalog, resolver and bindings surface

- 171 concepts in `data/catalog/` map to provider series in fallback order. The
  resolver (`data/resolver.py`) already skips a candidate with its reason
  (`disabled`, `licence_refused`, `llm_use`, `key_missing`, `extra_missing`,
  `vintage_unsupported`, a failed request, `definition_mismatch`), fails over
  only between identical definitions, honours `strict=True` (first candidate
  only) and records the providers tried in each `DataSource.fallback_chain`.
  `strict` reaches only the Python API: `surfaces/series.py SERIES_OPTIONS`
  (`start`, `end`, `as_of`, `vintage`, `provider`, `transform`) does not carry
  it, and `bind` takes none.
- `macro.policy_rule` binds realized data, the output gap, the FOMC's
  projections (`us_sep`) and the Survey of Professional Forecasters (`us_spf`),
  among other profiles. The 0.2.x consensus forecasts it read from Bloomberg
  (`ECCCUS Qnyy Index` for core PCE, `ECUPUS Qnyy Index` for unemployment, on
  the archived `archive/0.2-dev-wip` branch's `pyeconomics/utils/utils.py`) have
  no 1.0 equivalent.

### Programmatic surfaces

- Every surface runs a model through `surfaces.invoke` and a series through the
  options `surfaces/series.py` shares; an error reaches a user only through
  `problems.ROWS` (33 rows, exit codes 0 to 8). The CLI has `keys set`,
  `keys list` and `keys delete`, and `data sources`, `search`, `get`, `describe`
  and `vintages`. The MCP server gates data on `llm_use` (`surfaces.gate`),
  withholding `forbidden` data and asking an opt-in for `unclear`; a change to a
  tool's schema means rerunning `scripts/mcp_agent_eval.py` on the maintainer's
  machine.
- `docs/public-api.md` is frozen at 1.0.0 with a fingerprint
  `tests/repo/test_public_api.py` holds equal to the code and requires in
  `CHANGELOG.md`; from 1.0.0 an addition is a minor change and a break needs
  2.0.0 (ADR-0003).

### Web and local app surface

- The Astro site in `web/` renders every page from
  `scripts/web/export_site_data.py`; `/sources/` lists every installed provider
  from its metadata (`sources.json`), so a new provider appears with no web
  code. One Content Security Policy for every page (`web/csp.config.ts`,
  `connect-src 'self'` plus the production build's two vendors).
- `pyeconomics serve` mounts the `pyeconomics-app` wheel's site after every API
  route (`server/site.py`), answers only loopback hosts unless told otherwise,
  and reports `local` from `GET /version`, which the islands read through
  `series-request.ts serverMode()`. The app wheel's build (`SITE_FLAVOUR=app`)
  carries no analytics, error tracking or sign-up form. There is no page or
  route for keys: a local user sets them only from the command line.

### Hosted service and image surface

- Production (Cloud Run behind the Cloudflare edge Worker on `pyeconomics.dev`,
  public since 2026-11-28) and staging read hosted series only from the daily
  snapshot (92 entries, `data/snapshots/set.py`), refuse every class but
  `hosted-safe` and `user-supplied` before any request, and hold no user's key.
  The image (`Dockerfile`) installs the wheel with the `server`, `mcp`,
  `econometrics`, `plot` and `sdmx` extras, pyarrow and the `hosted` group;
  ci.yml's `container` job asserts that `yfinance`, `keyring` and `blpapi` are
  absent, from a fixed list.
- `deploy-staging.yml` deploys every merge (snapshot job, then API, then site);
  `deploy-production.yml` deploys a `v*` tag that is not `.devN`, promoting
  staging's image digest. Their rollback steps run on `failure()` alone, so a
  timed-out job skips them (#294). The snapshot writer gives one dead host its
  full transport timeout for every series, which ran both jobs past 30 minutes
  on 2026-11-21 (#403).

### Documentation surface

- `docs/data/keys.md` lists where to get each key and the chain's order;
  `docs/_ext/provider_pages.py` generates one reference page per provider from
  its metadata (class, terms, notice, `llm_use`, cache policy, key,
  capabilities, rate limits, extra, hosts). There is no page comparing providers
  side by side, no premium-data guide, and no referral link anywhere.
- ADR-0001 (OpenBB: integrate, never a hard or AGPL dependency), ADR-0002
  (`[bloomberg]` carries the pure-Python side only and never names `blpapi` or
  Bloomberg's index), ADR-0004 (OpenBB's move to Apache-2.0 at 5.0.0; several
  provider extensions still AGPL), ADR-0005 (the classes) and ADR-0011
  (decisions 9 to 18) already constrain this phase. OpenBB's stewardship passed
  to the OpenBQ Foundation, funded by BrightQuery, in 2026; no `openbb` or
  `openbb-core` release has followed 5.0.0 (2026-09-29). The next ADR number is
  0014.

### Release and CI surface

- `main` is at 1.0.0 with fixes under `[Unreleased]`; `release.yml` publishes
  `pyeconomics` and `pyeconomics-app` in lockstep with attestations on a `v*`
  tag (`.devN` to TestPyPI), `mcp-registry.yml` publishes `server.json` on a
  published release, and Read the Docs builds `stable` from the tag. `main`
  requires 26 strict checks, including `phase-verify-fast` and
  `phase-verify-security` for phases 01 to 05.
- `providers-live.yml` runs the live contract suite weekly in the
  `providers-live` environment with FRED, BLS, BEA and Census keys and the SEC
  contact; it has had no green run since 2026-11-16 (#430, #437). `setup-uv`'s
  version pins disagree across workflows (#431), pip-audit fails the gate when
  PyPI is slow (#364), and the local gate misses credential-bearing URLs that
  trufflehog catches (#109).

### Security and sensitive-data surface

- The phase handles two data classes ROADMAP §5 assigns to it: users'
  paid-provider keys and licensed market data. Today's controls: keys only
  through the chain as `Secret`s, the redacting log-record factory,
  `call_scrubbed` for any failure that may hold a key or URL, the
  `secret-reveal` semgrep rule (only `data/credentials/` and `data/transport/`
  reveal), `LeakCheck` and `canary()` in tests, cassettes scrubbed and synthetic
  for every source that is not hosted-safe, and the hosted refusal of every
  non-hosted class in the resolver, the provider gate and the snapshot set.
- Missing for this phase: a rule that keeps licensed values out of an AI agent's
  session (a coding session sends what it reads to a language model's provider,
  and Bloomberg's terms forbid moving its data to any person); multi-part
  credentials; opt-in caching of licensed data; a proxy credential's handling; a
  loopback route that accepts a key from a browser; and an image check that
  covers every vendor SDK rather than three names.

### Operations and observability surface

- Production and staging are watched by Better Stack's monitors and the snapshot
  jobs' heartbeats, `production-health.yml` and `staging-health.yml` (one golden
  case per domain and a CSV's attribution), Sentry and Grafana Cloud, with the
  runbooks in `docs/operations/production.md` and `staging.md`. GitHub starts
  the hourly health workflows about three times a day (#404). This phase adds no
  runtime surface: every provider it adds runs only on a user's machine, and
  hosted mode refuses them. Its operations work is the carried fixes to the
  deploy and snapshot paths, verified on staging at merge and on production at
  the next release.

### Legal and permissions surface

- The legal pages (`/legal/`) are generated from
  `web/src/content/legal/data-flows.json`; the AI legal review of Phase 5 Step
  20 left code changes and operator tasks in #406 (the EFFR product-name
  disclaimer, an analytics switch, a postal address before the first email, a
  Florida view before any paid tier, monthly erasure until #306). The permission
  letters to the IMF and the Atlanta and Cleveland Feds and CFA Institute (#311,
  #313, #314, #315) await answers, with follow-ups due 2026-12-12; a grant is
  its own reclassification pull request (ADR-0005 rule 7).
- The vendors' terms moved after the parent's table (read 2026-10-03): Tiingo
  (2026-11-05), Massive (2026-11-03 and 2026-11-24), Financial Modeling Prep
  (2026-11-17) and Twelve Data (2026-11-28) rewrote theirs, three with new
  clauses on artificial intelligence. Several personal plans exclude business or
  professional use, Tiingo's free plan forbids any persistent copy, and Twelve
  Data's plans below Ultra forbid programmatic processing. The table's prices
  also moved: FMP's Starter is $29 billed monthly, Twelve Data's cheapest paid
  plan $29, Finnhub's $49.99 billed quarterly.
- ROADMAP §5 "Affiliate disclosure" and "No securities referrals" govern
  referral links: each labelled as one, none to a broker-dealer, an investment
  adviser or an issuer of securities. Interactive Brokers and Alpaca are
  documented without one.

### Verification surfaces

- `scripts/verify-phase01.sh` to `verify-phase05.sh` exist; `verify-phase05.sh`
  (87 static checks, V1–V22, modes `--fast`, `--python`, `--node`,
  `--container`, `--security`, `--live`, `--all`, `--post`) is the template,
  with `scripts/verify_phase05_live.py` and `tests/repo/test_phase05.py`.
- `.github/workflows/phase-verify.yml`'s matrix holds `01` to `05`; Phase 6 adds
  `06` and Phase 7 adds `07`, each preserving the other. Earlier checks this
  phase must narrow: Phase 3 check 19 (no `import blpapi` anywhere under `src/`)
  and Phase 3 check 30 (the provider entry points and the released-id ledger
  both equal the 31-id source plan). Phase 5 check 82 holds 1.0.0's ledger
  entries unchanged and admits new ones, so new providers keep it green.

---

## Execution Order

```
Step 1   (baseline + process fixes)       roadmap and kit tracked; 1.1.0.dev1;
                                          #431 #364 #109 #110 #184 #148 #417
                                          #229 #52 #62 #154 #182
                                          → implement
  ↓
Step 2   (ADR-0014)                        docs/adr/0014-premium-data.md:
                                          21 decisions, parent amended
                                          → implement
  ↓
Step 3   (operations + legal)              rollbacks on cancel, writer deadline,
                                          keyword monitor, legal follow-ups
                                          → implement
  ↓
Step 4   (provider + cache hardening)      parser-aware cache, body kinds,
                                          live rerun, empty windows, EFFR
                                          → implement
  ↓
Step 5   (long histories + binds)          BLS by window, CBO history,
                                          vintage starts, time-series profile
                                          → implement
  ↓
Step 6   (proxies + Pyodide)               CONNECT proxies with scrubbed
                                          credentials; browser refusal proven
                                          → implement
  ↓
Step 7   (Pyeconomics LLC)                 IP assigned to the LLC; operator and
                                          copyright line switched; trademark
                                          filed → implement
  ↓
Step 8   (BYOK framework)                  parts, aliases, plans, ledger,
                                          quotas, notice, opt-in cache, guards
                                          → implement
  ↓
Step 9   (local key settings)              /settings/ in the app wheel,
                                          loopback same-origin key routes
                                          → implement
  ↓
Step 10  (market-data vendors)             Tiingo, Massive, Alpaca (byok);
                                          Twelve Data deferred
                                          → implement
  ↓
Step 11  (fundamentals vendors)            FMP, EODHD, Finnhub, Alpha Vantage,
                                          Nasdaq Data Link (byok)
                                          → implement
  ↓
Step 12  (Bloomberg session)               Desktop API session, reference and
                                          historical data, field search,
                                          hit budget, SDK job, owner smoke
                                          → deferred (ADR-0014, issue #444)
  ↓
Step 13  (Bloomberg mappings)              verified catalog candidates,
                                          OpenFIGI lookup, BQL experimental,
                                          consensus profile, notice
                                          → deferred (ADR-0014, issue #444)
  ↓
Step 14  (institutional + SDK vendors)     batch 2 per ADR-0014 decision 1
                                          (Databento); follows Step 11,
                                          Steps 12 and 13 being deferred
                                          → implement
  ↓
Step 15  (fallback + premium datasets)     vendor tier, the 6.5 table,
                                          strict on every surface
                                          → implement
  ↓
Step 16  (OpenBB bridge)                   meta-provider; pyeconomics as an
                                          OpenBB extension
                                          → implement
  ↓
Step 17  (guides + referral links)         a guide per provider, capability
                                          matrix, referral links switched off
                                          → implement
  ↓
Step 18  (release)                         dogfooding round, owner smokes,
                                          TestPyPI rehearsal, 1.Y.0, production
                                          → operate
  ↓
Step 19  (QA + verify-phase06.sh)          scripts/verify-phase06.sh
                                          + docs/phase06-qa-findings.md
                                          + phase-verify.yml matrix entry 06
                                          → create

--- alongside the whole phase ---

Phase 7 (catalog batches)                 its own roadmap, worktrees and
                                          conversations; shares main, the
                                          release workflow and the files the
                                          parallel-phase rule lists

--- post-implementation ---

V1   Baseline: kit, version, pins, gate rules, lockfile, issues closed.
V2   ADR-0014 Accepted; the parent roadmap amended where it changed.
V3   Rollbacks on cancel; writer deadline; monitor fired; legal fixes.
V4   Parser-aware cache; outages read as outages; green live run.
V5   Long BLS and CBO histories; labelled revised data; profile fixed.
V6   Proxies with scrubbed credentials; Pyodide refusal proven.
V7   The LLC owns the IP and runs the site; trademark on file.
V8   Credentials in parts; plans, ledger, quotas; notice; guards.
V9   Settings page stores keys; no other origin or hosted route.
V10  Market-data providers under the contract and owner smoke.
V11  Five fundamentals providers under the contract and owner smoke.
V12  Deferred with Step 12 (issue #444).
V13  Deferred with Step 13 (issue #444).
V14  Batch-2 providers shipped or deferred by issue.
V15  Vendor tier, the table's checklist, strict on every surface.
V16  OpenBB meta-provider and extension, beside OpenBB 5.x.
V17  Guides per provider, capability matrix, referrals off.
V18  1.Y.0 on PyPI and production; no vendor SDK in the image.
V19  verify-phase06.sh, matrix 06 required, Phases 1–5 green.
```

The steps are sequential by dependency. The baseline lands this roadmap and the
version every later step builds on (Step 1), and ADR-0014 fixes the decisions
the later steps encode (Step 2). The carried work comes next because new
providers would inherit its faults: the deploy and snapshot paths that every
merge exercises (Step 3), a cache that hides parser fixes and a base class that
misreads outages (Step 4), originators that cannot fill long windows (Step 5),
and a transport that cannot reach a proxy, which most paid-data users sit behind
(Step 6). Pyeconomics LLC then takes ownership of the project and its site
before any paid provider is built on it (Step 7, by the maintainer's amendment
of 2026-12-03). The framework comes before any paid provider, so each is written
once against a fixed contract (Step 8), and the settings page needs that
contract's credentials in parts, plans and ledger (Step 9). The HTTPS vendors
exercise the framework first (Steps 10 and 11), because they can be recorded and
smoked from free tiers; Bloomberg follows with its own session and budget (Steps
12 and 13), then the SDK vendors through the session transports Bloomberg proves
(Step 14). The fallback policy wires every paid provider into the catalog once
all exist (Step 15), the OpenBB bridge binds through that same catalog and
contract (Step 16), and the guides describe what exists (Step 17). The release
runs its dogfooding round, owner smokes and rehearsal on the finished set (Step
18), and the QA step verifies everything, Phases 1 to 5 included (Step 19). No
Phase 6 steps run in parallel with each other: ROADMAP §5 "Sequencing &
dependencies" permits concurrency only between Phases 6 and 7 and among Phase
7's batches, so the one concurrency here is Phase 7 beside this whole phase,
each in its own worktrees and conversations.

## Step 1 — Baseline and Carried Process Fixes ✅

**Status:** Complete — PR #439 (2026-12-01)

> **Goal:** Land this roadmap and the refreshed planning kit, mark Phase 6 in
> progress here and in `docs/roadmap/ROADMAP.md`, move `main` from `1.0.0` to
> `1.1.0.dev1` (unless Phase 7 has already moved it), and close the CI, gate and
> toolchain items Phase 5 handed this phase (`docs/phase05-qa-findings.md`
> "Pre-ship items and owners"): one `setup-uv` version in every workflow, held
> by a test that reads them all (#431); a pip-audit run that survives a slow
> PyPI (#364); a project gitleaks rule that catches a credential-bearing URL
> before trufflehog does, with a planted-finding test (#109); the yanked
> soupsieve 3.0 out of `uv.lock` (#110, #184); the changelog's en dashes (#148);
> ty 0.0.109's renamed rules and union-attribute findings (#417); the cache
> concurrency test's SQLite busy timeout on Windows runners (#229); the
> advisory's CVE id where GitHub has assigned one (#52); the Scorecard alerts'
> dispositions recorded and the two structural ones dismissed with their reason
> (#62); and the arch and PyYAML `python_full_version < '3.15'` markers dropped
> where cp315 wheels now exist, or rechecked and dated where they do not (#154,
> #182). Add the parallel-phase rule to `AGENTS.md` "Worktrees" if Phase 7 has
> not already. Parent: ROADMAP §5 "Branch management strategy", "Per-step
> security gate", "Defect handling & triage"; `docs/phase05-qa-findings.md`.

**Branch:** `feature/phase06-step1-baseline`

**Deploys:** staging — the merge's own `deploy-staging.yml` run exercises the
re-pinned workflows and deploys `1.1.0.dev1`; production changes only at the
next release (Step 18, or a Phase 7 batch release that tags first).

|               |          | Cost                 | Balanced            | Quality            |
| ------------- | -------- | -------------------- | ------------------- | ------------------ |
| **Pick**      | Model    | **Gemini 3.8 Flash** | **Gemini 4 Carbon** | **Gemini 4 Argon** |
|               | Platform | Antigravity          | Antigravity         | Antigravity        |
|               | Level    | Medium               | Low                 | High               |
|               | AA       | 39.8                 | ≈46.2               | 52.6               |
|               | Price    | $1.99/1M             | $2.34/1M            | $6.13/1M           |
| **Runner‑up** | Model    | **GPT-6.2 Sol**      | **Opus 5.5**        | **Opus 5.5**       |
|               | Platform | Codex                | Claude Code         | Claude Code        |
|               | Level    | Low                  | Medium              | High               |
|               | AA       | ≈44.1                | 51.2                | 53.6               |
|               | Price    | $2.20/1M             | $6.39/1M            | $6.76/1M           |
| **Backup**    | Model    | **Sonnet 5.5**       | **GPT-6.2 Sol**     | **GPT-6.2 Sol**    |
|               | Platform | Claude Code          | Codex               | Codex              |
|               | Level    | Medium               | Medium              | High               |
|               | AA       | 40.8                 | ≈49.8               | ≈52.2              |
|               | Price    | $3.18/1M             | $2.36/1M            | $2.69/1M           |

Ranked for coding, medium complexity. Price: list $ per 1M tokens (3 in : 1
out), the output part scaled by the tokens the model writes at that level. ≈
estimated from the model's measured levels or its previous version's.

> Ran 2026-12-01: Balanced Runner-up or Quality Runner-up — Opus 5.5 · Medium
> or High.

**Conversation:** New

**Model rationale:** Coding is PRIMARY and agentic SECONDARY: eleven small,
known fixes across workflows, the gate's configuration, the lockfile, a type
checker's migration and one flaky test, plus the version move. Complexity is
Medium — each fix is local and has a written diagnosis in its issue, and the
breadth is in the number of files rather than the depth of any one — and nothing
here is novel. On the step alone, the Balanced Pick fits best: Gemini 4 Carbon
on Antigravity at Low, enough for mechanical, well-specified edits whose checks
(prek, CI) catch any slip. The Cost Pick trades a weaker model for a lower price
on the same work, and the Quality Pick (Gemini 4 Argon at High) buys depth this
step does not need. New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step1-baseline`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 1 is
       complete. You can now move
       on to Step 2." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 2.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - The gitleaks rule for credential-bearing URLs (#109) is a
      project rule in `.gitleaks.toml` with a planted finding the
      hook test proves it catches, written at run time
      (`f"someone:{secrets.token_hex(8)}"`), never as a literal;
      no allowlist entry for a mixed-content file.
    - A workflow edit is a security-relevant diff (ROADMAP §5 rule
      5): actions stay pinned to a commit SHA, `permissions:` stay
      minimal, and zizmor and actionlint pass on every changed
      workflow.
    - A Scorecard alert is dismissed only with the maintainer's
      word and the recorded reason (#62); no code-scanning alert
      is dismissed silently.
  </security>

  <context>
    pyeconomics. Phase 6. Step 1: baseline and carried process
    fixes.

    Current state (as of Phase 5, before Phase 6 Step 1):

    - Phase 5 is complete (PR #432, 2026-11-30): 1.0.0 on PyPI
      with `pyeconomics-app`, pyeconomics.dev public, `main`
      requiring 26 strict checks. `pyproject.toml`,
      `packages/pyeconomics-app/pyproject.toml`, the `[app]` pin,
      `CITATION.cff`, `server.json` and `uv.lock` read `1.0.0` and
      move together (`tests/unit/test_app_version.py`);
      `CHANGELOG.md` has fixes under `[Unreleased]`.
    - The working tree on `main` holds roadmodel's refreshed
      `planning/` files (uncommitted) and this roadmap,
      `docs/roadmap/phase06-roadmap.md` (uncommitted until this
      step).
    - Phase 7 (`docs/roadmap/phase07-roadmap.md`, written
      separately) runs beside this phase in its own worktrees and
      may already have moved the version, committed `planning/` or
      added the parallel-phase rule; this step keeps whatever is
      already on `origin/main`.
    - The issues: #431 (`setup-uv` 0.13.9 in ci and the deploys,
      0.12.15 in release, security, phase-verify and
      providers-live; `tests/server/test_container.py` reads
      ci.yml's pins only), #364 (pip-audit's default timeout),
      #109 (trufflehog's URI detector, exit 183, versus gitleaks),
      #110 and #184 (soupsieve 3.0, yanked, pinned transitively in
      the docs group and `uv.lock`), #148, #417, #229, #52
      (GHSA-j6rp-vwwv-jrr8), #62 (alerts #1 to #7, with the
      decision #5 and #1 need), #154 and #182 (arch and PyYAML
      have no cp315 wheel as of 2026-11-30; re-check at kickoff).

    Files to read (every file before drafting):
    - `AGENTS.md` (the security gate, Worktrees, Windows notes)
      and `CLAUDE.md`.
    - `docs/phase05-qa-findings.md` ("Pre-ship items and owners")
      and each issue above (`gh issue view <n>`).
    - `.pre-commit-config.yaml`, `.gitleaks.toml` and the hook
      tests under `tests/checks/`.
    - Every workflow under `.github/workflows/` that names
      `setup-uv`, and `tests/server/test_container.py`.
    - `pyproject.toml` (the version, the `[app]` pin, the `fuzz`
      group and the `econometrics` extra's markers),
      `packages/pyeconomics-app/pyproject.toml`, `CITATION.cff`,
      `server.json`, `tests/unit/test_app_version.py`,
      `tests/extra_gaps.py`.
    - `tests/data/cache/` (the concurrency test #229 names).
  </context>

  <goal>
    `main` carries this roadmap, the refreshed planning kit and
    `1.1.0.dev1`; every workflow uses one `setup-uv` version that
    a test holds; the gate catches credential URLs and survives a
    slow PyPI; the lockfile pins no yanked package; ty runs clean
    on 0.0.109; the Windows cache test is deterministic; and #52,
    #62, #148, #154 and #182 each reach their destination.
  </goal>

  <requirements>
    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: approve this
      step's merge; decide #62's two structural alerts (#5
      Code-Review and #1 Branch-Protection: dismiss as "won't fix"
      with the one-maintainer reason, which is the recommendation,
      or keep them open); and say whether to apply for the OpenSSF
      Best Practices badge (#62 alert #6) now or record it for a
      later phase. Record the answers in the PR body.
    </requirement>

    <requirement>
      First commits, each on its own:
      `chore(planning): refresh the roadmodel planning kit` (the
      `planning/` files, if `origin/main` does not already carry
      them) and `docs: add the Phase 6 roadmap` (this file). Then
      mark Phase 6 in progress per the Status rule in the Stage-3
      commit.
    </requirement>

    <requirement>
      Version: if `origin/main` still reads `1.0.0`, move every
      file `tests/unit/test_app_version.py` names to `1.1.0.dev1`
      (`uv lock --no-config` for `uv.lock`); if Phase 7 has moved
      it, leave it. Run the release-notes fingerprint test
      (`tests/repo/test_public_api.py`) after the move.
    </requirement>

    <requirement>
      #431: choose the newest `setup-uv` `version:` every workflow
      can use (the deploy workflows' 0.13.9 or newer, read from
      astral-sh/uv's releases at kickoff), set it in every
      workflow, and extend `tests/server/test_container.py` (or a
      new `tests/repo/test_workflow_pins.py`) to read every
      workflow under `.github/workflows/` and fail on two
      different values. Dependabot's github-actions group keeps
      the action SHA; the `version:` input moves only with this
      test.
    </requirement>

    <requirement>
      #364: give pip-audit a timeout long enough for a slow PyPI
      (its `--timeout` option or the environment the hook sets),
      in `.pre-commit-config.yaml` and the CI gate alike; a hung
      index still fails closed after the longer wait.
    </requirement>

    <requirement>
      #109: a project rule in `.gitleaks.toml` for URLs whose user
      information carries a password, with a planted-finding test
      beside the existing hook tests; `prek run --all-files` stays
      green on the tree.
    </requirement>

    <requirement>
      #110 and #184: lift soupsieve to its newest non-yanked
      release in `uv.lock` (an `override-dependencies` pin only if
      a direct requirement cannot move it), regenerate
      `pylock.toml`, and add a check that `uv.lock` pins no yanked
      version (for example, through the existing lockfile job
      against PyPI's JSON, or a dated note in the issue if no
      offline check is possible).
    </requirement>

    <requirement>
      #148: restore the en dashes in Hou-Xue-Zhang wherever the
      changelog lost them. #417: move ty to 0.0.109, rename the
      rules it renamed in `pyproject.toml` and the code's
      `# ty: ignore[...]` comments, and fix the union-attribute
      findings in tests without blanket ignores. #229: make the
      cache concurrency test deterministic on Windows runners (a
      longer busy timeout for the test's connections, or a barrier
      that removes the race), without changing the cache's own
      timeout unless the test proves the product needs it.
    </requirement>

    <requirement>
      #52: if GitHub has assigned a CVE id to GHSA-j6rp-vwwv-jrr8,
      record it where the issue says and close it; if not, comment
      the date checked and leave it open with Phase 7's QA rollup
      as its next owner. #62: dismiss or keep #5 and #1 as the
      maintainer decided, with the reason in the dismissal; record
      #3, #4, #6 and #7's current state in the issue; close it
      when every alert has a disposition.
    </requirement>

    <requirement>
      #154 and #182: read PyPI for arch's and PyYAML's cp315
      wheels. Where one exists, drop the marker (`pyproject.toml`,
      `Provider.excluded`, `tests/extra_gaps.py`, `needs_arch`),
      run the cp315 CI cells, and close the issue; where none
      exists, comment the date checked.
    </requirement>

    <requirement>
      `AGENTS.md` "Worktrees": unless `origin/main` already has
      it, add the parallel-phase rule this roadmap's Overview
      states (Phases 6 and 7 in their own worktrees and
      conversations; shared files rebased, never merged; the web
      suites' ports; the next free minor for each release).
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001); YAML and TOML start with
      `# <repo-relative path>`.
    </requirement>
  </requirements>
</task>
```

### Step 1 acceptance criteria

- `main` carries this roadmap and the refreshed `planning/` kit, Phase 6 reads
  In progress here and in `docs/roadmap/ROADMAP.md`, and the version files read
  `1.1.0.dev1` (or Phase 7's move, unchanged) with
  `tests/unit/test_app_version.py` green.
- Every workflow names one `setup-uv` version, and a test fails on a second
  (#431 closed).
- The gate's pip-audit waits long enough for a slow PyPI and still fails closed
  (#364 closed); the gitleaks rule catches a planted credential URL (#109
  closed); `uv.lock` and `pylock.toml` pin no yanked soupsieve (#110 and #184
  closed).
- The changelog's dashes are restored (#148), ty 0.0.109 runs clean (#417), and
  the Windows cache test passes on every Windows cell of this step's CI runs and
  in twenty local repetitions (#229), each issue closed.
- #52, #62, #154 and #182 are each closed or carry a dated comment naming their
  next owner.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded with the re-pinned `setup-uv`, and
  `https://staging.pyeconomics.dev/version` (with the Access service token)
  reports `1.1.0.dev1` (or Phase 7's version) and the merge commit's SHA.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — every changed workflow passes zizmor and actionlint
  with SHA-pinned actions and minimal permissions, and the new gitleaks rule is
  proven by its planted finding.

## Step 2 — ADR-0014: Premium Data ✅

**Status:** Complete — PR #445 (2026-12-01)

> **Goal:** Write `docs/adr/0014-premium-data.md` from `docs/adr/template.md`:
> the twenty-one decisions this roadmap's Overview drafts, each with its
> context, its considered options, the drafted default, its consequences and its
> sources with access dates, for the maintainer to accept or amend in the pull
> request. Re-read every fact the decisions rest on before writing them (each
> vendor's terms, prices, limits and authentication; Bloomberg's index,
> `blpapi`'s wheels and `blpapi.test`; xbbg; OpenFIGI's limits and terms;
> OpenBB's versions, licences and extension mechanism; the Python versions each
> client supports), and ask the maintainer the questions only they can answer:
> which batch-2 accounts or trials they hold; for each batch-1 vendor, whether
> the plan behind their test key permits testing an open-source integration
> (several personal plans exclude business or professional use); whether their
> Bloomberg subscription's terms permit the owner smoke and recording on their
> Terminal; the hit budgets to default to; whether to send Alpaca's 30-day
> notice; and each decision's acceptance. Amend the parent roadmap where a
> decision changes it (ROADMAP §4 6.2's intraday requests and its "registers
> only on Windows" criterion, its YAML mapping registry, 6.3's credential
> lookup, 6.4's extension form, 6.5's table under the identical-definition
> rule), each edit naming ADR-0014; index the ADR; and patch every later step of
> this roadmap that encodes a decision the maintainer amends. Parent: ROADMAP §4
> 6.1–6.6; §5 "Data licensing policy", "Security & privacy strategy", "Legal &
> brand guardrails" ("Affiliate disclosure", "No securities referrals");
> ADR-0001, 0002, 0004, 0005, 0011.

**Branch:** `feature/phase06-step2-adr-0014`

**Deploys:** nothing beyond merge — documentation only (`docs/conf.py` leaves
`adr/**` and `roadmap/**` out of the Sphinx build, so Read the Docs renders
nothing new).

|               |          | Cost                | Balanced           | Quality           |
| ------------- | -------- | ------------------- | ------------------ | ----------------- |
| **Pick**      | Model    | **Gemini 4 Carbon** | **Opus 5.5**       | **Opus 5.5**      |
|               | Platform | Antigravity         | Claude Code        | Claude Code       |
|               | Level    | Low                 | High               | XHigh             |
|               | AA       | ≈46.2               | 53.6               | 56                |
|               | Price    | $2.34/1M            | $6.76/1M           | $8.29/1M          |
| **Runner‑up** | Model    | **GPT-6.2 Sol**     | **Gemini 4 Argon** | **Gemini 4 Neon** |
|               | Platform | Codex               | Antigravity        | Antigravity       |
|               | Level    | Medium              | High               | XHigh             |
|               | AA       | ≈49.8               | 52.6               | ≈56.9             |
|               | Price    | $2.36/1M            | $6.13/1M           | $20.33/1M         |
| **Backup**    | Model    | **Sonnet 5.5**      | **GPT-6.2 Sol**    | **GPT-6.2 Sol**   |
|               | Platform | Claude Code         | Codex              | Codex             |
|               | Level    | High                | High               | XHigh             |
|               | AA       | 46.8                | ≈52.2              | ≈53               |
|               | Price    | $3.40/1M            | $2.69/1M           | $3.23/1M          |

Ranked for planning, high complexity. Price: list $ per 1M tokens (3 in : 1
out), the output part scaled by the tokens the model writes at that level. ≈
estimated from the model's measured levels or its previous version's.

> Ran 2026-12-01: Balanced Pick or Quality Pick — Opus 5.5 · High or XHigh.

**Conversation:** New

**Model rationale:** Planning is PRIMARY and knowledge SECONDARY: twenty-one
decisions that interact (credentials with the settings page, quotas with
Bloomberg's budget, classes with the MCP gate, the tier with the catalog's
identical-definition rule), each resting on a vendor's terms or a library's
facts that must be re-read and cited. Complexity is High — several decisions
become public API at the next release, and two amend the parent roadmap's
acceptance criteria — though the work is not novel, because ADR-0011 to ADR-0013
set the pattern. On the step alone, the Quality Pick fits best: Opus 5.5 on
Claude Code at XHigh, because no later step may reopen these decisions and a
weak one is paid for in every provider. The Balanced Pick (the same model at
High) trades some depth for price, and the Cost Pick is too shallow for
licensing judgements. New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step2-adr-0014`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 2 is
       complete. You can now move
       on to Step 3." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 3.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - The ADR quotes vendor terms verbatim only where a decision
      depends on the wording, with the page and the date read; it
      names no person's account, plan, address or key, and it
      records the maintainer's answers about accounts and their
      Terminal only as "held" or "not held".
    - No fact about the maintainer's employment, registrations or
      compliance arrangements enters the ADR or the roadmap; the
      referral decision states the rule, not its reason.
  </security>

  <context>
    pyeconomics. Phase 6. Step 2: ADR-0014, premium data.

    Current state (post-Phase-6 Step 1):

    - The ADRs already fix much of this phase: ADR-0001 (OpenBB:
      integrate, never a hard or AGPL dependency), ADR-0002
      (`[bloomberg]` carries the pure-Python side only and never
      names `blpapi` or Bloomberg's index), ADR-0004 (OpenBB at
      Apache-2.0 from 5.0.0; several provider extensions still
      AGPL), ADR-0005 (the five classes; Tiingo's pass-through
      possible from Phase 8), ADR-0011 (decisions 7 to 18: terms,
      `llm_use`, the provider contract, the transport, the chain,
      redaction, the cache, the catalog, bindings, cassettes and
      live verification).
      `tests/providers/test_bloomberg_spike.py` proves a session
      provider fits the contract.
    - ROADMAP §4 Phase 6 (6.1 to 6.6) is the scope; its 6.3 table
      records vendor terms and prices as read on 2026-10-03; its
      §6 excludes tick and intraday data in every phase, which
      6.2's "intraday bars and ticks" contradicts.
    - Facts read 2026-11-30 for this roadmap (re-check every one):
      the research notes in this roadmap's Dependency rule table
      and in Steps 10 to 16's context blocks.
    - The next ADR number is 0014; `docs/adr/README.md` holds the
      index and the lifecycle (Proposed, amended in place,
      Accepted).

    Files to read (every file before drafting):
    - `docs/adr/README.md`, `docs/adr/template.md`, ADR-0001,
      0002, 0004, 0005, 0011, 0012 (decisions 13 and 14: the MCP
      gate) and 0013 (decisions 9, 16 and 19).
    - `docs/roadmap/ROADMAP.md` §4 Phase 6, §5 "Data licensing
      policy", "Security & privacy strategy", "Legal & brand
      guardrails", "Monetization strategy & validation gates", §6.
    - This roadmap's Overview (the drafted decisions and the
      rules).
    - `src/pyeconomics/data/providers/base.py`,
      `src/pyeconomics/data/credentials/chain.py`,
      `src/pyeconomics/data/cache/policy.py`,
      `src/pyeconomics/data/catalog/definitions.py`,
      `tests/providers/test_bloomberg_spike.py`,
      `docs/data/writing-a-provider.md`.
  </context>

  <goal>
    ADR-0014 is Accepted with every decision either as drafted or
    as the maintainer amended it; the parent roadmap carries the
    amendments; this roadmap's later steps encode exactly the
    accepted decisions.
  </goal>

  <requirements>
    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: which
      batch-2 accounts or trials they hold or will open during the
      phase among the four candidates (Databento, Interactive
      Brokers, Trading Economics, FactSet; LSEG Workspace, WRDS,
      Macrobond and Morningstar Direct are deferred whatever the
      accounts, per drafted decision 1); for each batch-1 vendor,
      the plan behind their test key and whether its terms permit
      testing an open-source integration (answered by them; the
      step lists each vendor's clause, and Alpha Vantage offers
      verified open-source projects unlimited access); whether to
      send Alpaca the 30 days' written notice its terms ask before
      an application makes its services available (a draft through
      the personal-mail helper, sent on their word, its date
      recorded); whether their Bloomberg subscription's terms
      permit them to run the owner smoke and the recorder on their
      Terminal (answered by them from their own agreement, never
      read by the agent); the daily hit budget to default to (the
      step proposes one from published guidance); and approval to
      merge once they accept the decisions. Record the answers as
      decisions in the ADR.
    </requirement>

    <requirement>
      Re-read the facts and cite them with access dates: each
      batch-1 and admitted batch-2 vendor's terms page (personal
      and commercial use, storage, third-party software, display,
      artificial intelligence and machine learning, attribution),
      pricing page, rate limits and authentication; Bloomberg's
      index (the newest `blpapi`, its wheels by Python version and
      platform), `blpapi.test`'s functions, Bloomberg's published
      API documentation and trademark guidance; xbbg's state;
      OpenFIGI's limits and terms; `openbb` and `openbb-core`'s
      versions, licences, Python support and extension entry
      points. A fact that cannot be read is TBD, never guessed.
    </requirement>

    <requirement>
      Write the ADR: each decision numbered as the Overview
      numbers it, with options and consequences; a Confirmation
      table naming the check and the step that builds each; "More
      information" with the sources. Index it in
      `docs/adr/README.md` as Proposed, then Accepted with the
      date once the maintainer accepts each decision in the pull
      request. Where a decision extends an earlier ADR (ADR-0011's
      chain, cache and contract; ADR-0002's extras), add the dated
      amendment line to that ADR, as its 2026-11-16 amendments do.
    </requirement>

    <requirement>
      Amend `docs/roadmap/ROADMAP.md`, each edit naming ADR-0014:
      6.3's table with the prices and terms as re-read (FMP's
      Starter at $29 billed monthly, Twelve Data's cheapest paid
      plan at $29, Finnhub's $49.99 billed quarterly, the November
      2026 rewrites) and Twelve Data deferred; 6.2's intraday bars
      and ticks deferred and its acceptance criterion's
      "reference, historical and intraday data" reading "reference
      and historical data"; "registers only on Windows" reading
      "runs only on Windows"; the YAML registry replaced by
      verified catalog candidates; xbbg as decided; 6.3's
      credential lookup as decided; 6.4 and 6.5 as decided; the
      cost projection unchanged unless a decision adds a cost.
    </requirement>

    <requirement>
      Patch this roadmap: every step whose `<task>` encodes a
      decision the maintainer amended, and the Overview's drafted
      decisions marked as accepted or amended; record each patch
      in the pull request body.
    </requirement>

    <requirement>
      Filepath comment: Markdown files follow their siblings (ADRs
      start with their `# ADR-NNNN:` title).
    </requirement>
  </requirements>
</task>
```

### Step 2 acceptance criteria

- `docs/adr/0014-premium-data.md` exists with twenty-one numbered decisions,
  options, consequences, a Confirmation table and dated sources, reads
  `Status: Accepted` with its date, and is indexed in `docs/adr/README.md`.
- The maintainer's four kickoff answers are recorded as decisions (batch-2
  accounts held, the Terminal's permission, the default hit budget, each
  decision's acceptance).
- The parent roadmap carries every amendment, each naming ADR-0014, and earlier
  ADRs that ADR-0014 extends carry a dated amendment line.
- Every later step of this roadmap encodes the accepted decisions, with each
  patch listed in the pull request body.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — and the ADR and roadmap hold no person's account,
  plan, address, key or compliance fact.

## Step 3 — Operations and Legal Follow-ups ✅

**Status:** Complete — PR #449 (2026-12-02)

> **Goal:** Close the deploy, snapshot, monitoring and legal items Phase 5
> handed this phase. The deploy workflows' rollback steps run when a job fails
> or is cancelled, and the Playwright install that hung production's deploy gets
> its own timeout, with a static test over both workflows (#294). The snapshot
> writer gives each provider a deadline inside the run and stops asking a
> provider after its first transport outage, keeping the last good frames marked
> with the slug, so one dead host can no longer push the job past its 30 minutes
> (#403). `production-health`'s real cadence is documented, and a Better Stack
> keyword monitor on one golden case's cacheable GET run adds a synthetic check
> GitHub's scheduler cannot delay, seen to fire once (#404). The deployed-site
> suite sends the Access headers only to the site's own origin (#407). The AI
> legal review's code changes land: the New York Fed reference rates'
> product-name disclaimer as static text beside a concept page's sources, and
> the production build's "Count my visits" switch on the privacy page, with
> `data-flows.json` reworded (#406). Its operator tasks reach the runbooks
> (erasure until #306 lands, the postal address before a first email),
> Buttondown's hard deletion is switched on if Buttondown offers it (#306), and
> the permission letters' follow-ups are sent on or after 2026-12-12, or handed
> to the step running then (#311, #313, #314, #315). Parent: ROADMAP §5 "Release
> & deployment strategy" (rollback), "Operations & observability strategy",
> "Legal & brand guardrails"; ADR-0013 decisions 6 and 15.

**Branch:** `feature/phase06-step3-operations`

**Deploys:** staging — the merge's `deploy-staging.yml` run deploys the snapshot
job's image, the API and the site; production gets the writer's deadline, the
disclaimer and the switch at the next release (Step 18, or a Phase 7 batch
release that tags first), and Step 18 verifies them there. The Better Stack
monitor is live on production from this step.

|               |          | Cost                | Balanced           | Quality            |
| ------------- | -------- | ------------------- | ------------------ | ------------------ |
| **Pick**      | Model    | **Gemini 4 Carbon** | **Sonnet 5.5**     | **Opus 5.5**       |
|               | Platform | Antigravity         | Claude Code        | Claude Code        |
|               | Level    | Low                 | XHigh              | XHigh              |
|               | AA       | ≈46.2               | 51.9               | 56                 |
|               | Price    | $2.34/1M            | $3.72/1M           | $8.29/1M           |
| **Runner‑up** | Model    | **GPT-6.2 Sol**     | **Gemini 4 Argon** | **GPT-6.2 Astra**  |
|               | Platform | Codex               | Antigravity        | Codex              |
|               | Level    | Medium              | High               | XHigh              |
|               | AA       | ≈49.8               | 52.6               | ≈54.7              |
|               | Price    | $2.36/1M            | $6.13/1M           | $11.45/1M          |
| **Backup**    | Model    | **Sonnet 5.5**      | **GPT-6.2 Sol**    | **Gemini 4 Argon** |
|               | Platform | Claude Code         | Codex              | Antigravity        |
|               | Level    | High                | XHigh              | High               |
|               | AA       | 46.8                | ≈53                | 52.6               |
|               | Price    | $3.40/1M            | $3.23/1M           | $6.13/1M           |

Ranked for agentic, high complexity. Price: list $ per 1M tokens (3 in : 1 out),
the output part scaled by the tokens the model writes at that level. ≈ estimated
from the model's measured levels or its previous version's.

> Ran 2026-12-02: Quality Pick — Opus 5.5 · XHigh.

**Conversation:** New

**Model rationale:** Agentic is PRIMARY and coding SECONDARY: workflow and
writer changes proven on staging, a vendor monitor configured and fired, mail
read and drafted through the maintainer's helper, and two small site changes.
Complexity is High because the scope crosses the deploy path, the data plane,
the edge and the legal pages, and a rollback that misfires or a writer that
stops early touches production; nothing is novel, since every fix is written
down in its issue. On the step alone, the Balanced Pick fits best: Sonnet 5.5 on
Claude Code at XHigh, strong at long tool-driven runs with careful verification.
The Cost Pick trades depth on the deploy path for price, and the Quality Pick
(Opus 5.5 at XHigh) adds reasoning the fixes' written diagnoses already supply.
New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step3-operations`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 3 is
       complete. You can now move
       on to Step 4." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 4.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - Workflows: actions stay SHA-pinned, permissions minimal, and
      the rollback conditions change only to
      `(failure() || cancelled()) && ...`; zizmor and actionlint
      pass on both deploy workflows.
    - The Access service token reaches only the site's own origin
      in the deployed-site suite (#407): a test drives a page that
      requests another origin and proves the header is absent
      there.
    - The Better Stack monitor's URL carries only a public model's
      inputs; no secret, header or token goes into it, and the
      monitor is recorded in `docs/operations/production.md`
      section 11 with its runbook.
    - Mail: the maintainer's personal Gmail is read and sent only
      through
      `python -I C:\Users\Admin\.pyeconomics-mail\mail.py`, drafts
      shown in chat and sent only on the maintainer's "send"; no
      message body, address or link query reaches the repository.
    - The analytics switch writes `localStorage["umami.disabled"]`
      only, in production builds only, and sends nothing
      (`web/src/lib/events.ts` stays the one path to the tracker).
  </security>

  <context>
    pyeconomics. Phase 6. Step 3: operations and legal follow-ups.

    Current state (post-Phase-6 Step 2):

    - `deploy-production.yml` and `deploy-staging.yml` roll back
      on `failure()` only; a job that times out ends cancelled and
      skips its rollback (#294 names every step's line).
      `providers-live.yml`'s report job already uses the
      `failure() || cancelled()` form (PR #266).
    - The snapshot writer
      (`src/pyeconomics/data/snapshots/writer.py`) fetches each
      series through `data.get` inside `cache.bypass()`; a failing
      series keeps its last good frame marked with its slug
      (`writer.FAILURE_SLUGS`). On 2026-11-21 Penn World Table's
      series each waited about 155 s to fail, and both jobs hit
      their 1,800 s task timeout without writing `current.json`
      (#403).
    - `production-health.yml` (hourly cron) runs about three times
      a day (#404). Better Stack watches production with five
      monitors and both jobs' heartbeats; its free plan's limits
      and keyword monitors are re-checked at kickoff.
    - `web/playwright.staging.config.ts` sets the Access headers
      through `extraHTTPHeaders` (#407);
      `web/tests/dogfood/support.ts prepare` already adds them per
      request on the site's origin only.
    - #406 lists the code changes (the EFFR disclaimer in
      `web/src/pages/data/[...concept].astro`; the analytics
      switch and `data-flows.json`'s basis) and the operator
      tasks; `docs/operations/counsel-review.md` holds the outcome
      table each change updates.
    - The permission letters (#311 IMF, #313 Atlanta Fed, #314
      Cleveland Fed, #315 CFA Institute) were sent 2026-11-12;
      follow-ups are due 2026-12-12;
      `docs/operations/permissions.md` records each exchange.
    - Facts read 2026-11-30 (re-check at kickoff): GitHub
      documents that scheduled runs can be delayed or dropped
      under load.

    Files to read (every file before drafting):
    - `.github/workflows/deploy-production.yml`,
      `deploy-staging.yml`, `production-health.yml`,
      `staging-health.yml`.
    - `src/pyeconomics/data/snapshots/` (writer, set, codec),
      `src/pyeconomics/server/snapshot_job.py`,
      `tests/data/snapshots/` and `snapshot_support.py`.
    - `web/playwright.staging.config.ts`, `web/tests/staging/`,
      `web/tests/dogfood/support.ts`.
    - `web/src/pages/data/[...concept].astro`,
      `web/src/pages/legal/`,
      `web/src/content/legal/data-flows.json`,
      `web/src/lib/legal.ts`, `web/src/lib/analytics.ts`,
      `web/csp.config.ts`.
    - `src/pyeconomics/data/providers/nyfed.py`
      (`_reference_notice`).
    - `docs/operations/production.md` (sections 11 and 12),
      `staging.md`, `counsel-review.md`, `permissions.md`.
    - Issues #294, #403, #404, #406, #407, #306, #311, #313, #314,
      #315.
  </context>

  <goal>
    A failed or cancelled deploy job rolls back; one dead source
    can no longer fail a snapshot run; production has a synthetic
    check outside GitHub's scheduler, proven to fire; the Access
    token stays on its origin; the New York Fed disclaimer and the
    analytics switch ship; and every operator task and permission
    follow-up has its destination.
  </goal>

  <requirements>
    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: approve the
      merge; turn on Buttondown's hard deletion if its settings
      offer it (#306), or confirm it does not; approve adding one
      Better Stack monitor (#404) and a deliberate false alarm to
      prove it; and, if today is 2026-12-12 or later, approve
      sending each permission follow-up after seeing its draft.
      Record what was done, never a value, in the PR body.
    </requirement>

    <requirement>
      #294: every rollback step in both deploy workflows runs on
      `(failure() || cancelled()) && ...`; "Install Playwright's
      Chromium" (and any other step that can hang on a mirror)
      gets its own `timeout-minutes` short enough to leave the job
      time to roll back; a static test
      (`tests/repo/test_deploy_rollbacks.py`) reads both workflows
      and fails on a rollback step whose condition lacks
      `cancelled()` or a hang-prone step without its own timeout.
      Prove it on staging once: cancel the merge commit's own
      `deploy-staging.yml` run after its new API revision takes
      traffic and before its verification ends (`gh run cancel`),
      confirm that the rollback steps ran and staging serves the
      previous merge's revision, then re-run the deploy to
      completion; record both runs.
    </requirement>

    <requirement>
      #403: the writer stops asking a provider for the rest of a
      run after its first transport outage
      (`upstream-unavailable`), keeping each remaining series'
      last good frame marked with the slug, and gives each
      provider a deadline inside the run (a share of the task
      timeout set in the writer, not a new setting unless the test
      shows one is needed). Tests with a scripted provider whose
      every request times out: the run finishes within the
      deadline, writes `current.json` last, keeps the last good
      object and sends the heartbeat; a provider that recovers on
      the next run is read again.
    </requirement>

    <requirement>
      #404: document in `docs/operations/production.md` section 11
      that GitHub starts the hourly health workflows about three
      times a day. Add a Better Stack keyword monitor on one
      golden case's GET run on production
      (`/v1/models/<id>/run?inputs=<base64url>`, cacheable at the
      edge, so its load is negligible), checking a stable token of
      the canonical answer; fire it once by pointing it at a wrong
      token, confirm the alert from the maintainer's mail through
      the helper (never ask whether it arrived), restore it, and
      record the proof and its runbook row. If the free plan
      cannot hold another monitor, record that and close #404 as
      documented.
    </requirement>

    <requirement>
      #407: the deployed-site suite adds the Access headers per
      request on the site's own origin only (`page.route` in
      `web/tests/staging/support.ts`'s fixture, as
      `web/tests/dogfood/support.ts prepare` does), refusing any
      other origin's request outright, and `extraHTTPHeaders` goes
      from the config.
    </requirement>

    <requirement>
      #406, in code: a concept page whose candidate is a New York
      Fed reference rate prints the Terms of Use's product-name
      disclaimer as static text beside its Sources table, from
      `nyfed.py`'s wording through the site data, with a dist
      test; the privacy page gains, in production builds only, an
      island "Count my visits: On / Off" that sets or clears
      `localStorage["umami.disabled"]`, hydrated under the one
      policy, with unit, dist and Playwright tests;
      `data-flows.json`'s analytics basis states the right to
      object and its open-question note goes;
      `counsel-review.md`'s outcome table records both. In the
      runbooks: the monthly erasure of unsubscribed addresses
      until #306 holds (section 12), and the postal address
      required before a first newsletter or waitlist email. The
      Florida question before any paid tier stays in #406 for
      Phase 8.
    </requirement>

    <requirement>
      Permissions: read the maintainer's mail through the helper
      for replies to #311, #313, #314 and #315 and record each in
      `docs/operations/permissions.md` and its issue. A grant
      becomes its own reclassification pull request with tests
      (ADR-0005 rule 7), never part of this one. If today is
      before 2026-12-12, edit the `<task>` block of the first
      later Phase 6 step expected to run on or after that date
      (Step 5 by default) with the follow-ups as a kickoff item;
      otherwise draft one follow-up per unanswered letter, show
      each, and send it on the maintainer's word.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001); YAML starts with `# <path>`; TypeScript
      files follow their siblings.
    </requirement>
  </requirements>
</task>
```

### Step 3 acceptance criteria

- Both deploy workflows roll back on a failed or cancelled job and bound their
  hang-prone steps; the static test holds every rollback step to `cancelled()`,
  and one cancelled staging deploy rolled back, recorded (#294 closed).
- A scripted dead provider no longer stops a snapshot run: the run finishes,
  writes `current.json`, keeps the last good object and beats the heartbeat
  (#403 closed).
- `docs/operations/production.md` records the health workflows' real cadence,
  and the Better Stack keyword monitor fired once on a forced mismatch, read
  from the maintainer's mail, with its runbook row (#404 closed, or closed as
  documented if the plan has no room).
- The deployed-site suite sends Access headers to the site's origin only, under
  a test (#407 closed).
- The New York Fed disclaimer and the analytics switch ship with their tests and
  records, the runbooks carry the erasure and postal-address tasks, and #406
  keeps only the Florida item, owned by Phase 8; #306 is closed or records why
  not.
- Each permission letter's state is recorded, with its follow-up sent or
  assigned by an edited `<task>` block.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded; an executed staging snapshot job run succeeded within its
  usual time and its `current.json` lists every provider; with the Access
  service token, staging's concept page for the effective federal funds rate
  shows the disclaimer as static HTML; production's Better Stack keyword monitor
  is up and green after its proof.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — the workflows pass zizmor and actionlint with
  SHA-pinned actions and minimal permissions, the Access token reaches no other
  origin under test, and no mail content reaches the repository.

## Step 4 — Provider and Cache Hardening ✅

**Status:** Complete — PR #451 (2026-12-02)

> **Goal:** Make the existing providers and the cache trustworthy before new
> providers join them. A cache entry records the package version that parsed it,
> and an entry from another version is a miss that is deleted on read, so a
> parser fix reaches users at once (#136). A provider declares the kind of body
> each request expects (JSON, CSV, a zip, XLSX, XML), and the base class reads
> an HTML maintenance page or a body of the wrong kind as an outage
> (`upstream-unavailable`) rather than a malformed answer, before any parse
> (#163, #430). `providers-live.yml` reruns its failed tests once after a pause,
> so a single glitch does not raise the alarm while a source that fails twice
> still does (#430). The 2026-11-30 live failures are diagnosed and fixed or
> re-owned (Ken French's daily files and DBnomics, #437). A series with no
> observation in the requested window answers the same way from every provider,
> an empty frame the resolver reports as `no_observations` (#131). The New York
> Fed's EFFR history reads whole and across weekends, with its one Sunday
> observation handled by a recorded rule (#135, #196); US daily equity files
> keep their pre-1952 Saturday sessions (#159); and the local yfinance live
> tests reach Yahoo through its session (#164). A providers-live run on `main`
> passes after the merge (the last green one was 2026-11-29's, run
> 46210935932), which restores Phase 3's V6.3.
> Parent: ROADMAP §5 "Data licensing policy" (caching), "Operations &
> observability strategy" (the weekly live run); ADR-0011 decisions 9, 14, 17
> and 18.

**Branch:** `feature/phase06-step4-provider-hardening`

**Deploys:** staging — the merge's `deploy-staging.yml` run puts the fixed
providers into the snapshot job's image and the API; production at the next
release. The live suite's rerun takes effect on `providers-live.yml`'s next run,
which this step dispatches.

|               |          | Cost                | Balanced           | Quality            |
| ------------- | -------- | ------------------- | ------------------ | ------------------ |
| **Pick**      | Model    | **Gemini 4 Carbon** | **Gemini 4 Argon** | **Opus 5.5**       |
|               | Platform | Antigravity         | Antigravity        | Claude Code        |
|               | Level    | Low                 | High               | XHigh              |
|               | AA       | ≈46.2               | 52.6               | 56                 |
|               | Price    | $2.34/1M            | $6.13/1M           | $8.29/1M           |
| **Runner‑up** | Model    | **GPT-6.2 Sol**     | **Opus 5.5**       | **Gemini 4 Argon** |
|               | Platform | Codex               | Claude Code        | Antigravity        |
|               | Level    | High                | High               | High               |
|               | AA       | ≈52.2               | 53.6               | 52.6               |
|               | Price    | $2.69/1M            | $6.76/1M           | $6.13/1M           |
| **Backup**    | Model    | **Sonnet 5.5**      | **GPT-6.2 Sol**    | **GPT-6.2 Sol**    |
|               | Platform | Claude Code         | Codex              | Codex              |
|               | Level    | XHigh               | High               | XHigh              |
|               | AA       | 51.9                | ≈52.2              | ≈53                |
|               | Price    | $3.72/1M            | $2.69/1M           | $3.23/1M           |

Ranked for coding, high complexity. Price: list $ per 1M tokens (3 in : 1 out),
the output part scaled by the tokens the model writes at that level. ≈ estimated
from the model's measured levels or its previous version's.

> Ran 2026-12-02: Quality Pick or Balanced Runner-up — Opus 5.5 · XHigh or High.

**Conversation:** New

**Model rationale:** Coding is PRIMARY: a cache-contract change, a check in the
provider base class, a workflow rerun and fixes in five providers, each under
the layering and storage rules. Complexity is High because the cache key and the
base class sit under every provider and every surface, and a mistake there shows
up everywhere; it is not novel, because each issue states its fix. On the step
alone, the Balanced Pick fits best: Gemini 4 Argon on Antigravity at High,
enough reasoning for a cross-cutting contract change with a strong test suite to
lean on. The Cost Pick saves money at the risk of a subtle cache regression, and
the Quality Pick (Opus 5.5 at XHigh) adds depth that the issues' written
diagnoses make unnecessary. New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step4-provider-hardening`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 4 is
       complete. You can now move
       on to Step 5." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 5.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - The cache keeps its rules: an entry is canonical JSON
      validated back into frames, every SQL statement is
      parameterized, a bad or stale entry is deleted and reported,
      and `may_store` stays the one gate; the new version field
      holds no path, host or key.
    - The body-kind check reads only the first bytes it needs and
      never echoes a body into an error, a log or a problem (a
      maintenance page can carry anything).
    - The live rerun keeps `providers-live.yml`'s environment,
      permissions and egress block unchanged; no new secret.
  </security>

  <context>
    pyeconomics. Phase 6. Step 4: provider and cache hardening.

    Current state (post-Phase-6 Step 3):

    - `data/cache/policy.py` `CacheKey` is provider, dataset,
      series, the credential-free query and the vintage; nothing
      records which parser wrote an entry, so a parse fix is
      hidden until the entry's TTL expires, and a closed past
      vintage never expires (#136; Phase 3 Step 13 hit it with the
      SEP parser).
    - The provider base class maps HTTP statuses through
      `classify_error`; a body that is not what the provider
      parses fails in `parse_*` as `ResponseError`
      (`upstream-invalid-response`). An HTML maintenance page with
      status 200 reads that way (#163), and so did Penn World
      Table's non-zip answers to GitHub's runners and
      Hou-Xue-Zhang's dateless CSV (#430).
    - `providers-live.yml` runs the live suite once; its report
      job opens one `provider-live` issue per failing run and
      closes older ones as superseded; Phase 3's V6.3 needs a
      green run within eight days of a `--post`, and every later
      phase's `--post` nests it.
    - #437 (2026-11-30): every Ken French daily concept and every
      DBnomics live case failed.
    - #131: Penn World Table, the OECD and Damodaran raise
      `SeriesNotFoundError` for a window after a series' last
      observation, the ECB raises `ResponseError`, and Eurostat
      returns history the trim empties.
    - #135 and #196: the New York Fed's EFFR answers a
      whole-history request with HTTP 400, fails an end-only
      request on a weekend observation, and holds an observation
      dated Sunday 2003-07-20.
    - #159: the NYSE traded on Saturdays until 1952; AQR, JKP and
      Hou-Xue-Zhang daily files may hold those sessions, which a
      business-daily frame refuses. #164: the local yfinance live
      tests send through the HTTP transport and never reach
      Yahoo's session.

    Files to read (every file before drafting):
    - `AGENTS.md` (Data layer rules) and
      `docs/data/writing-a-provider.md`.
    - `src/pyeconomics/data/cache/` (policy, store, schema version
      handling), `src/pyeconomics/data/providers/base.py`
      (`exchange`, `_check_status`, `classify_error`),
      `src/pyeconomics/data/transport/base.py` (`Request`,
      `Response`).
    - The providers each issue names: `nyfed.py`,
      `penn_world_table.py`, `oecd.py`, `damodaran.py`, `ecb.py`,
      `eurostat.py`, `ken_french.py`, `dbnomics.py`, `aqr.py`,
      `jkp.py`, `hou_xue_zhang.py`, `yfinance.py` and
      `data/transport/yahoo.py`.
    - `.github/workflows/providers-live.yml`,
      `tests/providers/test_provider_contract.py`
      (`SHARED_QUOTA`), `tests/providers/test_live_workflows.py`,
      `tests/data/catalog/test_live_concepts.py`.
    - Issues #136, #163, #430, #437, #131, #135, #196, #159, #164.
  </context>

  <goal>
    A parser change reaches every user at once; outages read as
    outages; one glitch no longer reddens the weekly live run;
    every provider answers an empty window alike; and the named
    providers' history and calendar edge cases parse, with a green
    providers-live run on `main` to show for it.
  </goal>

  <requirements>
    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      #136: every cache entry records the package version
      (`pyeconomics.__version__`) that wrote it; a read of an
      entry from another version is a miss, and the entry is
      deleted and reported as a bad entry is. The cache's schema
      version moves; an older database's entries count as misses,
      and a newer schema is still left untouched. Tests: an entry
      written under one version is not served under another; a
      closed past vintage obeys the same rule; `cache info` and
      `cache ls` report the version.
    </requirement>

    <requirement>
      #163 and #430: a `Request` may name the kind of body it
      expects (`json`, `csv`, `zip`, `xlsx`, `xml`, `text`); the
      base class checks a successful answer's leading bytes and
      content type before `parse_*` (a zip's or XLSX's
      `PK\x03\x04`, JSON's `{` or `[`, XML's `<?xml` or root, and
      HTML's `<!doctype html` or `<html` anywhere a non-HTML kind
      is expected) and raises `TransportError`
      (`upstream-unavailable`) on a mismatch, quoting no byte of
      the body. Every provider declares the kinds its requests
      expect; the contract suite gains a case per kind with a
      maintenance page and a wrong-type body
      (`Case(simulate=...)`-style, synthetic).
    </requirement>

    <requirement>
      #430: `providers-live.yml` reruns only the failed tests once
      after a pause (`pytest --last-failed` after a sleep; no new
      dependency), and alarms only when a test fails both times;
      its report names both attempts. A test in
      `tests/providers/test_live_workflows.py` holds the workflow
      to that shape. Writing to Penn World Table's host is the
      maintainer's choice, never the agent's; record the evidence
      in #430 and close it when a dispatched run is green.
    </requirement>

    <requirement>
      #437: read the run's log, diagnose the Ken French daily
      files and DBnomics, and fix each in its provider with a
      test; a source that changed its format is an upstream gap
      fixed here, and a source that is down is recorded in a new
      issue with its evidence.
    </requirement>

    <requirement>
      #131: every provider answers a window after (or before) a
      series' observations with an empty frame, never
      `SeriesNotFoundError` or `ResponseError`; the contract suite
      gains an empty-window case each provider must pass. Treasury
      too (added by Step 3): since #446 its par curves are read
      from yearly archive files, and a year whose file Treasury
      has not yet published (the first days of January) answers
      404, so a window that reaches into it fails whole; it must
      answer the earlier years' rows, and a window wholly inside
      it an empty frame.
    </requirement>

    <requirement>
      #135 and #196: the `nyfed` provider reads a whole history in
      the windows the source accepts, reads an end-only request
      across a weekend, and handles the Sunday 2003-07-20
      observation by a rule recorded in the provider's docstring
      and the concept's note (the observation dropped with a
      warning code in `cache.policy.NOTE_WARNINGS`, or the series
      reclassified as daily, whichever the source's own
      documentation supports). #159: the US equity research files
      admit Saturday sessions before 1952-06-01 and refuse them
      after. #164: the local yfinance live tests use the opt-in
      session in `data/transport/yahoo.py`.
    </requirement>

    <requirement>
      After merge, dispatch `providers-live.yml` on `main` and
      read its result; a green run closes #430 and #437 and
      restores Phase 3's V6.3.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001); YAML starts with `# <path>`.
    </requirement>
  </requirements>
</task>
```

### Step 4 acceptance criteria

- A cache entry from another package version is never served and is deleted on
  read, under tests, with the schema moved (#136 closed).
- A maintenance page or a wrong-type body raises `upstream-unavailable` before
  any parse, for every provider, under the contract suite (#163 closed).
- `providers-live.yml` reruns failed tests once and alarms on a second failure,
  under a workflow test; #437's failures are fixed or re-owned by a new issue
  with evidence.
- Every provider answers an empty window with an empty frame (#131 closed);
  EFFR's history, weekends and Sunday observation (#135, #196), the pre-1952
  Saturdays (#159) and the local yfinance harness (#164) each pass their tests,
  each issue closed.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded; the next staging snapshot run succeeded and its
  `current.json` lists every provider; and a `providers-live.yml` run dispatched
  on `main` after the merge passed, which closes #430 and restores Phase 3's
  V6.3.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — the cache's SQL stays parameterized, and no error,
  log record or problem quotes a response body.

## Step 5 — Long Histories and Gated Binds ✅

**Status:** Complete — PR #453 (2026-12-02)

> **Goal:** Let the originators fill the long windows that today only FRED can,
> so hosted mode and the language-model gate bind them too. The `bls` provider
> reads a request with no start, or one longer than its limit, as consecutive
> windows of up to 20 years with a key and 10 without, joined by what their
> numbers are, as the snapshot writer already does (#141). The `cbo` provider
> reads CBO's historical economic file for quarters before its projection file
> starts, from 1949, and keeps the projections for the quarters ahead (#142). A
> provider may declare the date its vintages begin, and the resolver treats a
> candidate as not serving a vintage before that date (the `vintages=False`
> path), so an as-of bind before CBO's 2024-02 archive reads revised data,
> labelled `revised_data`, instead of failing; the stand-in world honours the
> declaration (#195). `econometrics.time_series`'s default profile moves to two
> monthly series with no missing month since 2005, verified against each
> source's full history, as ADR-0014 decides (#158). Parent: ROADMAP §4 3.6 and
> 3.7 (bindings); ADR-0011 decisions 6, 15 and 16; ADR-0014 (#158's decision).

**Branch:** `feature/phase06-step5-long-histories`

**Deploys:** staging — the merge's `deploy-staging.yml` run puts the providers'
longer reads into the snapshot job's image and the API, so staging's bound
models read the longer histories; production at the next release.

|               |          | Cost                | Balanced           | Quality            |
| ------------- | -------- | ------------------- | ------------------ | ------------------ |
| **Pick**      | Model    | **Gemini 4 Carbon** | **Gemini 4 Argon** | **Opus 5.5**       |
|               | Platform | Antigravity         | Antigravity        | Claude Code        |
|               | Level    | Low                 | High               | XHigh              |
|               | AA       | ≈46.2               | 52.6               | 56                 |
|               | Price    | $2.34/1M            | $6.13/1M           | $8.29/1M           |
| **Runner‑up** | Model    | **GPT-6.2 Sol**     | **Opus 5.5**       | **Gemini 4 Argon** |
|               | Platform | Codex               | Claude Code        | Antigravity        |
|               | Level    | High                | High               | High               |
|               | AA       | ≈52.2               | 53.6               | 52.6               |
|               | Price    | $2.69/1M            | $6.76/1M           | $6.13/1M           |
| **Backup**    | Model    | **Sonnet 5.5**      | **GPT-6.2 Sol**    | **GPT-6.2 Sol**    |
|               | Platform | Claude Code         | Codex              | Codex              |
|               | Level    | XHigh               | High               | XHigh              |
|               | AA       | 51.9                | ≈52.2              | ≈53                |
|               | Price    | $3.72/1M            | $2.69/1M           | $3.23/1M           |

Ranked for coding, high complexity. Price: list $ per 1M tokens (3 in : 1 out),
the output part scaled by the tokens the model writes at that level. ≈ estimated
from the model's measured levels or its previous version's.

> Ran 2026-12-02: Quality Pick or Balanced Runner-up — Opus 5.5 · XHigh or High.

**Conversation:** New

**Model rationale:** Coding is PRIMARY and knowledge SECONDARY: two providers'
reads, a resolver rule for where vintages begin, a model profile, and facts
about BLS's and CBO's files that must be checked against the sources. Complexity
is High because the resolver's real-time rule is subtle (a bind must never pass
revised data off as real-time, nor fail where labelled revised data is right)
and the windows reach hosted mode's bound runs; it is not novel, since the
snapshot writer already reads BLS by window and each issue names its fix. On the
step alone, the Balanced Pick fits best: Gemini 4 Argon on Antigravity at High.
The Cost Pick risks the real-time rule's edge cases, and the Quality Pick (Opus
5.5 at XHigh) adds depth the precedent in the writer already supplies. New
conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step5-long-histories`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 5 is
       complete. You can now move
       on to Step 6." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 6.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - BLS's key is read only through the chain as a `Secret`; a
      windowed read sends it with every request the transport
      builds, and LeakCheck proves no window's failure carries it
      into an error, a warning or a manifest.
    - A record of revised data is labelled as such
      (`revised_data`); a test proves no bind before a provider's
      vintage start is recorded as real-time.
  </security>

  <context>
    pyeconomics. Phase 6. Step 5: long histories and gated binds.

    Current state (post-Phase-6 Step 4):

    - `bls` asks BLS's API v2 without `startyear`/`endyear` for a
      whole history and gets about three years (#141). The
      snapshot writer reads BLS by window (`HISTORY_STARTS`,
      `HISTORY_SPANS` in `data/snapshots/set.py`; `writer._shape`
      joins windows by their numbers, never their terms), which is
      the pattern a library-mode read follows.
    - `cbo` reads
      `data/economic/economic_projections/quarterly_<YYYY-MM>.csv`
      from the `US-CBO/cbo-data` repository (2021Q1 onward); the
      historical file
      `data/economic/historical_economic/quarterly_<YYYY-MM>.csv`
      covers 1949Q1 onward (#142). Its vintages begin 2024-02, so
      an as-of bind of `us.unemployment.noncyclical_rate` before
      then fails under the MCP server's `llm_use` gate, where FRED
      is refused (#195).
    - `econometrics.time_series`'s default profile binds 240
      months of `us.inflation.cpi.yoy` and `us.unemployment.rate`;
      BLS published neither for October 2025, and a binding never
      fills a gap, so the profile cannot bind a current date until
      about 2045 (#158).
    - Phase 3's `resolve(min_observations=)` passes over a source
      with too short a history in library mode; hosted mode has no
      fallback to FRED.

    Files to read (every file before drafting):
    - `AGENTS.md` (Data layer, Snapshot and Bindings rules).
    - `docs/adr/0014-premium-data.md` (the decision on #158).
    - `src/pyeconomics/data/providers/bls.py`, `cbo.py`;
      `src/pyeconomics/data/snapshots/set.py` and `writer.py`;
      `src/pyeconomics/data/resolver.py`, `bindings.py`,
      `catalog/labour.py`, `catalog/output.py`,
      `catalog/prices.py`.
    - `src/pyeconomics/models/econometrics/time_series.py` and its
      tests; `tests/data/catalog/catalog_world.py`;
      `tests/data/bindings/bound_support.py`;
      `tests/parity/parity_world.py`.
    - Issues #141, #142, #158, #195.
  </context>

  <goal>
    BLS and CBO serve their full histories in every mode, an as-of
    bind before a provider's archive reads labelled revised data
    rather than failing, and `econometrics.time_series` binds a
    current date by default.
  </goal>

  <requirements>
    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: approve the
      merge, together with any kickoff item an earlier step added
      to this block (Step 3 adds the permission follow-ups due
      2026-12-12 when it merges before that date).
    </requirement>

    <requirement>
      Permission follow-ups (added by Step 3, which merged before
      2026-12-12): the letters of 2026-11-12 to the IMF (#311),
      the Atlanta Fed (#313), the Cleveland Fed (#314) and CFA
      Institute (#315) had no answer on 2026-12-02 (the IMF's only
      an automatic reply pointing to the Copyright Clearance
      Center; CFA Institute's last was its question of 2026-11-13,
      answered 2026-11-14). If today is before 2026-12-12, do
      nothing here but copy this requirement, unchanged apart from
      its "added by" line, into the next Phase 6 step's task block
      in this step's pull request. On or after 2026-12-12: read the
      maintainer's mail first (`python -I
      C:\Users\Admin\.pyeconomics-mail\mail.py read <file>
      --full-after 2026-12-02`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is its
      own reclassification pull request, ADR-0005 rule 7). For each
      letter still unanswered, draft one short, polite follow-up in
      the same thread (by email, `in_reply_to` and `references` set
      from the sent message; the Atlanta Fed's by its GDPNow inquiry
      form, at most 512 characters, plain words, no punctuation the
      form refuses and no domain name), show every draft in the
      kickoff request, send each only on the maintainer's "send",
      and record the date in `permissions.md` and the issue. Silence
      30 days after the follow-up closes the issue as "no answer"
      (each issue's own rule); the source stays library-only.
    </requirement>

    <requirement>
      #447 (found by Step 3): the snapshot writer restarts
      Treasury's par curve histories every few days, because a
      backfill that crosses the day Treasury added a tenor (the
      1.5-month on 2025-02-18, the 4-month on 2022-10-19, the
      2-month on 2018-10-16, the 1-month on 2001-07-31; the real
      curve's 20- and 30-year on 2004-07-27 and 2010-02-22) brings
      a part without that column, which `writer._shape` reads as
      another series. Fix it as the issue weighs (the writer
      splices a `Table` part whose columns are a subset of the
      newest's, `None` where a column did not yet exist, or the
      provider declares each curve's full tenor list), with a test
      over scripted parts across a tenor's first day and a writer
      rehearsal against Treasury itself (three runs, observation
      counts in the pull request).
    </requirement>

    <requirement>
      #141: `bls` splits a request with no start, or a window
      longer than its limit, into consecutive windows (20 years
      with a key, 10 keyless, per BLS's published limits, re-read
      at kickoff), sends each within the declared rate limits, and
      joins them by their numbers as `writer._shape` does; a
      series' first year comes from `HISTORY_STARTS` where the
      snapshot set declares it, else from the source's catalogue.
      (Spec rot, 2026-12-02: BLS's catalog gives no first year, so
      the first years live in `bls.FIRST_YEARS`, which
      `HISTORY_STARTS` reads, and an undeclared series starts at
      1913, the earliest year BLS holds; `writer._shape` moved to
      `data/history.py`, which the writer and `bls` share.)
      Tests over a scripted BLS: a 240-month window, a keyless
      read, a window that crosses a year with no data, and a
      restarted history.
    </requirement>

    <requirement>
      #142: `cbo` reads the historical file for quarters before
      the projection file's first, and the projection file after
      it, with the two joined at their boundary and a test that a
      quarter present in both agrees. The concept notes say which
      file serves which quarters.
    </requirement>

    <requirement>
      #195: a provider (or a candidate) may declare the first date
      its vintages cover; the resolver treats a vintage request
      before it as the `vintages=False` path, so a bind reads the
      latest data and records `revised_data` in the field's
      `DataSource` and the result's warnings. `cbo` declares
      2024-02-01 (spec rot, 2026-12-02: it declares 2024-02-07,
      its first report's release day, since the provider never
      reads a month label as its first day); `catalog_world.py`
      honours declared starts, so
      `tests/mcp/test_mcp_agent_tasks.py`'s past-date Taylor task
      now records revised data instead of a vintage that does not
      exist.
    </requirement>

    <requirement>
      #158: implement ADR-0014's decision. Under the drafted
      default, choose two monthly series for the default profile
      whose full histories have no missing month since 2005,
      checked live (BLS and BEA series are hosted-safe and public,
      so the check may print values), document the choice and the
      check on the card, keep `us.inflation.cpi.yoy` and
      `us.unemployment.rate` as a named profile, and record the
      change in the changelog and the next release notes. The
      model's version does not move (its outputs for given inputs
      do not change); its MCP tool's schema does if profiles
      appear in it, which reruns the agent evaluation.
    </requirement>

    <requirement>
      Live checks (the agent may run them; these are hosted-safe
      public sources): a bind of `macro.phillips_curve` and
      `macro.okun_law` in hosted mode over their full windows
      resolves to BLS and CBO; a past-date `macro.policy_rule`
      bind under the MCP gate succeeds with `revised_data`
      recorded.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001).
    </requirement>
  </requirements>
</task>
```

### Step 5 acceptance criteria

- `bls` serves a 240-month window with and without a key, joined by window,
  under tests and a live check (#141 closed).
- `cbo` serves potential GDP and the noncyclical rate from 1949 with its
  projections ahead (#142 closed).
- An as-of bind before a provider's declared vintage start reads revised data
  labelled `revised_data`, under tests, and the stand-in world honours the
  declaration (#195 closed).
- `econometrics.time_series` binds a current date with its default profile as
  ADR-0014 decided, with the card, changelog and any MCP evaluation updated
  (#158 closed).
- Treasury's par curve histories keep growing across a tenor's first day, under a
  test and a writer rehearsal against Treasury (#447 closed).
- The permission follow-ups are sent and recorded, or carried unchanged into the
  next step's task block because this step ran before 2026-12-12.
- Hosted-mode binds of `macro.phillips_curve` and `macro.okun_law` over their
  full windows resolve to originators, live.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded; the next staging snapshot run succeeded; and through the
  edge with the Access service token, a staging run of `macro.okun_law` with its
  default profile answers 200 with BLS and CBO records whose observation windows
  span the model's whole window.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — and LeakCheck proves BLS's key reaches no error,
  warning or manifest across a windowed read.

## Step 6 — Proxies and the Pyodide Boundary ✅

**Status:** Complete — PR #455 (2026-12-03)

> **Goal:** Let users behind a corporate proxy reach every HTTPS provider, and
> stop promising browser support no test has proven. `HttpTransport` honours
> `HTTPS_PROXY`, `HTTP_PROXY`, `ALL_PROXY` and `NO_PROXY` (upper and lower case,
> the standard library's precedence) through urllib3's `ProxyManager`,
> tunnelling with CONNECT only, so TLS still ends at the provider and the
> allowlist, HTTPS-only and redirect rules still apply to the target host; a
> proxy URL's user information is a credential, read only from the environment,
> held as a `Secret`, registered with redaction in plain and URL-encoded forms,
> and never logged, recorded or echoed; and `pyeconomics.toml` gains a `proxy`
> setting that refuses user information (#113). Under Pyodide, a fetch through
> `HttpTransport` is refused before any request with a clear error naming the
> browser's limits (cross-origin reads, no proxy), and the cache stays off under
> Emscripten, each proven in the `pyodide` CI job; `Platform` and `ProviderInfo`
> keep their shapes, and the xlwings Lite and in-browser guides say what runs in
> a browser (#114, #116). Parent: ROADMAP §5 "Security controls by layer"
> (network); ADR-0011 decisions 10, 12 and 13; ADR-0002 (the browser core).

**Branch:** `feature/phase06-step6-proxies-pyodide`

**Deploys:** nothing beyond merge — proxy support and the browser refusal reach
users with the next release; the hosted service sets no proxy variable, which a
test asserts for the image's environment.

|               |          | Cost                | Balanced           | Quality            |
| ------------- | -------- | ------------------- | ------------------ | ------------------ |
| **Pick**      | Model    | **Gemini 4 Carbon** | **Gemini 4 Argon** | **Opus 5.5**       |
|               | Platform | Antigravity         | Antigravity        | Claude Code        |
|               | Level    | Low                 | High               | XHigh              |
|               | AA       | ≈46.2               | 52.6               | 56                 |
|               | Price    | $2.34/1M            | $6.13/1M           | $8.29/1M           |
| **Runner‑up** | Model    | **GPT-6.2 Sol**     | **Opus 5.5**       | **Gemini 4 Argon** |
|               | Platform | Codex               | Claude Code        | Antigravity        |
|               | Level    | High                | High               | High               |
|               | AA       | ≈52.2               | 53.6               | 52.6               |
|               | Price    | $2.69/1M            | $6.76/1M           | $6.13/1M           |
| **Backup**    | Model    | **Sonnet 5.5**      | **GPT-6.2 Sol**    | **GPT-6.2 Sol**    |
|               | Platform | Claude Code         | Codex              | Codex              |
|               | Level    | XHigh               | High               | XHigh              |
|               | AA       | 51.9                | ≈52.2              | ≈53                |
|               | Price    | $3.72/1M            | $2.69/1M           | $3.23/1M           |

Ranked for coding, high complexity. Price: list $ per 1M tokens (3 in : 1 out),
the output part scaled by the tokens the model writes at that level. ≈ estimated
from the model's measured levels or its previous version's.

> Ran 2026-12-03: Quality Pick or Balanced Runner-up — Opus 5.5 · XHigh or High.

**Conversation:** New

**Model rationale:** Coding is PRIMARY: a transport change that must keep every
network rule through a tunnel, a credential type for proxy user information with
its redaction, a setting, and a refusal proven in Pyodide. Complexity is High
because the transport and the redaction factory sit under every provider and a
proxy credential is a new secret path; it is not novel, since urllib3's proxy
manager and the existing `Secret` and redaction machinery do the heavy lifting.
On the step alone, the Balanced Pick fits best: Gemini 4 Argon on Antigravity at
High. The Cost Pick trades scrutiny of the credential path for price, and the
Quality Pick (Opus 5.5 at XHigh) buys extra care that the redaction canaries
already enforce. New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step6-proxies-pyodide`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 6 is
       complete. You can now move
       on to Step 7." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 7.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - A proxy's user information is a credential: read only from
      the environment variable, wrapped in a `Secret` at once,
      registered with `redaction` (plain and percent-encoded),
      revealed only inside `data/transport/`, and checked by
      `LeakCheck` across logs, exceptions, tracebacks, warnings,
      manifests, cache files and exports with a `canary()` value.
    - The transport tunnels HTTPS only (CONNECT); a plain-HTTP
      proxy never sees a request line, a header or a key; the
      target host still passes the provider's allowlist, and a
      proxy cannot redirect a request to another host.
    - `pyeconomics.toml`'s `proxy` setting refuses any value with
      user information, and its error quotes no part of the value.
  </security>

  <context>
    pyeconomics. Phase 6. Step 6: proxies and the Pyodide
    boundary.

    Current state (post-Phase-6 Step 5):

    - `src/pyeconomics/data/transport/http.py` builds one urllib3
      `PoolManager` with truststore's context, a host allowlist
      per provider, HTTPS only, timeouts, a response-size cap and
      retries within each provider's limits; it reads no proxy
      variable (#113).
    - `src/pyeconomics/data/redaction.py` registers secrets with
      the log-record factory; `call_scrubbed` re-raises a failure
      that may hold a key or URL; `config.py` refuses
      credential-like settings and `PYECONOMICS_*` names outside
      `config._SERVER_SECRETS`.
    - `Platform.PYODIDE` is in `ProviderInfo.platforms`' default;
      the transport skips truststore on Emscripten; nothing has
      sent a request or opened a cache database under Pyodide
      (#114, #116). ci.yml's `pyodide` job installs the wheel in
      Pyodide under Node, imports the data layer and runs the
      smoke script, which sends nothing and opens no database.
    - Phase 5's in-browser examples and the xlwings Lite guide use
      data-free models only, and say so.

    Files to read (every file before drafting):
    - `AGENTS.md` (Data layer rules: transport, credentials,
      redaction).
    - `src/pyeconomics/data/transport/http.py`, `base.py`,
      `ratelimit.py`; `src/pyeconomics/data/redaction.py`,
      `config.py`, `credentials/secret.py`;
      `src/pyeconomics/data/cache/store.py`;
      `src/pyeconomics/data/providers/base.py`
      (`current_platform`, the platform gate).
    - `tests/data/leakcheck.py`,
      `tests/providers/test_http_transport.py`,
      `tests/providers/test_canary_transport.py`,
      `tests/config_isolation.py`.
    - ci.yml's `pyodide` job and its smoke script;
      `docs/how-to/xlwings-lite.md`, `docs/wasm/`.
    - Issues #113, #114, #116.
  </context>

  <goal>
    Every HTTPS provider works through a standard proxy with the
    transport's rules intact and the proxy's credential treated as
    a key; in a browser, a fetch is refused clearly and the cache
    never opens, with both proven in Pyodide and documented.
  </goal>

  <requirements>
    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: approve the
      merge, together with any kickoff item an earlier step added
      to this block (Step 5 carried the permission follow-ups due
      2026-12-12).
    </requirement>

    <requirement>
      Permission follow-ups (added by Step 3, which merged before
      2026-12-12; carried unchanged by Step 5, which ran on
      2026-12-02): the letters of 2026-11-12 to the IMF (#311),
      the Atlanta Fed (#313), the Cleveland Fed (#314) and CFA
      Institute (#315) had no answer on 2026-12-02 (the IMF's only
      an automatic reply pointing to the Copyright Clearance
      Center; CFA Institute's last was its question of 2026-11-13,
      answered 2026-11-14). If today is before 2026-12-12, do
      nothing here but copy this requirement, unchanged apart from
      its "added by" line, into the next Phase 6 step's task block
      in this step's pull request. On or after 2026-12-12: read the
      maintainer's mail first (`python -I
      C:\Users\Admin\.pyeconomics-mail\mail.py read <file>
      --full-after 2026-12-02`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is its
      own reclassification pull request, ADR-0005 rule 7). For each
      letter still unanswered, draft one short, polite follow-up in
      the same thread (by email, `in_reply_to` and `references` set
      from the sent message; the Atlanta Fed's by its GDPNow inquiry
      form, at most 512 characters, plain words, no punctuation the
      form refuses and no domain name), show every draft in the
      kickoff request, send each only on the maintainer's "send",
      and record the date in `permissions.md` and the issue. Silence
      30 days after the follow-up closes the issue as "no answer"
      (each issue's own rule); the source stays library-only.
    </requirement>

    <requirement>
      Proxies (#113): `HttpTransport` chooses a proxy per request
      from the environment with the standard library's rules
      (`urllib.request.getproxies_environment` and
      `proxy_bypass_environment` semantics for `NO_PROXY`, read
      at each request and parsed again only when they change), or
      from the `proxy` setting when no variable is set (spec-rot
      corrected by this step on 2026-12-03: the process shares one
      transport, so "read once per transport" ignored a
      `configure(proxy=...)` or a variable set after the first
      fetch, and `getproxies` also reads the operating system's
      settings, which are not the environment); it sends through
      `urllib3.ProxyManager` with CONNECT tunnelling only (an
      `http://` proxy URL is allowed because CONNECT carries TLS
      end to end; an HTTPS-to-proxy URL is allowed too), with the
      proxy's user information as a `Proxy-Authorization` header
      built inside the transport from the `Secret`. The proxy's
      host is never added to a provider's allowlist; the allowlist
      check runs on the target before the tunnel opens.
    </requirement>

    <requirement>
      Tests for proxies, `LOOPBACK_ONLY`: a CONNECT proxy fixture
      on loopback that records only request lines and tunnels to a
      loopback TLS fixture; a request reaches the target through
      it; `NO_PROXY` bypasses it; a proxy that answers 407 maps to
      `credential-unavailable` with no credential in the problem;
      LeakCheck over a planted proxy password; the `proxy`
      setting's refusal of user information; and an assertion that
      the image's environment sets no proxy variable
      (`tests/server/test_container.py`).
    </requirement>

    <requirement>
      Pyodide (#114, #116): under Emscripten, `HttpTransport.send`
      refuses before any request with a `TransportError` whose
      problem says a browser cannot reach the sources
      (cross-origin rules, no proxy) and points to the local app,
      and the cache's store stays closed (`SqliteMissingError`
      path or an explicit Emscripten check). Prove both in
      ci.yml's `pyodide` job with a script that attempts one fetch
      and one cache write and asserts each refusal. `Platform` and
      `ProviderInfo` keep their shapes; the default `platforms`
      still lists Pyodide for providers whose data a user passes
      in, and the provider guide says an HTTPS provider fetches
      only off the browser.
    </requirement>

    <requirement>
      Docs: `docs/data/keys.md` (or a new `docs/data/networks.md`
      joined to the index) on proxies (the variables, `NO_PROXY`,
      the setting, why credentials come only from the
      environment); `docs/how-to/xlwings-lite.md` and the
      in-browser pages on what runs in a browser. A changelog
      entry under `[Unreleased]`; `docs/public-api.md` lists the
      new setting and its environment variable, with the
      fingerprint moved in `CHANGELOG.md`.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001).
    </requirement>
  </requirements>
</task>
```

### Step 6 acceptance criteria

- Every HTTPS provider reaches its source through a loopback CONNECT proxy in
  tests, `NO_PROXY` bypasses it, the allowlist still refuses another host, and a
  407 maps to `credential-unavailable` (#113 closed).
- LeakCheck proves a proxy password reaches no log, exception, traceback,
  warning, manifest, cache file or export; the `proxy` setting refuses user
  information without quoting it.
- Under Pyodide, a fetch is refused before any request and the cache never
  opens, proven in the `pyodide` CI job (#114 and #116 closed), and the browser
  guides say so.
- `docs/public-api.md`, its fingerprint in `CHANGELOG.md` and the docs list the
  setting and the variables.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — the proxy credential is revealed only inside
  `data/transport/` (the `secret-reveal` rule), and the tunnel carries TLS to
  the provider with the target's allowlist enforced.

## Step 7 — Pyeconomics LLC: IP Assignment, Operator Switch and Trademark ✅

**Status:** Complete — PR #486 (2026-12-20)

> **Goal:** Make Pyeconomics LLC, which Florida filed on 2026-11-30, the owner
> and operator of pyeconomics before any paid provider is built on it (the
> maintainer's amendment of 2026-12-03, which brought this work inside the
> roadmap). At kickoff the maintainer signs the LLC's operating agreement and a
> written assignment that moves to it the copyright in the code, documentation,
> site and logo, the PYECONOMICS name with its goodwill, and the four domains;
> the LLC gets its tax number and bank account; and the sponsorship payouts and
> the project's paid accounts move to it. The site's operator, its terms, the
> privacy policy's controller, `/about/`, `funding.json`, `NOTICE`, the
> documentation's footer and every file's copyright line then name the LLC. The
> LLC, never the maintainer personally, files PYECONOMICS at the USPTO, based on
> use, in Classes 9 and 42, after the assignment is signed and never before, and
> ADR-0009 records the assignment and the filing. Parent: ROADMAP §4 6.7; §5
> "Legal & brand guardrails" (the name; the checklist's entity); ADR-0009;
> ADR-0013 decision 20.

**Branch:** `feature/phase06-step7-llc`

**Deploys:** staging — the merge's `deploy-staging.yml` run deploys the site
with the LLC as its operator; production gets it at the next release (Step 18,
or a Phase 7 batch release that tags first), and Step 18 verifies it there.

|               |          | Cost                | Balanced            | Quality            |
| ------------- | -------- | ------------------- | ------------------- | ------------------ |
| **Pick**      | Model    | **Haiku 5.5**       | **Gemini 4 Carbon** | **Opus 5.5**       |
|               | Platform | Claude Code         | Antigravity         | Claude Code        |
|               | Level    | High                | Low                 | High               |
|               | AA       | 37.8                | ≈46.2               | 53.6               |
|               | Price    | $0.26/1M            | $2.34/1M            | $6.76/1M           |
| **Runner‑up** | Model    | **GPT-6.2 Sol**     | **Opus 5.5**        | **Gemini 4 Argon** |
|               | Platform | Codex               | Claude Code         | Antigravity        |
|               | Level    | Low                 | Medium              | High               |
|               | AA       | ≈44.1               | 51.2                | 52.6               |
|               | Price    | $2.20/1M            | $6.39/1M            | $6.13/1M           |
| **Backup**    | Model    | **Gemini 4 Carbon** | **GPT-6.2 Sol**     | **GPT-6.2 Astra**  |
|               | Platform | Antigravity         | Codex               | Codex              |
|               | Level    | Low                 | Medium              | High               |
|               | AA       | ≈46.2               | ≈49.8               | ≈53.2              |
|               | Price    | $2.34/1M            | $2.36/1M            | $9.39/1M           |

Ranked for agentic, medium complexity. Price: list $ per 1M tokens (3 in : 1
out), the output part scaled by the tokens the model writes at that level. ≈
estimated from the model's measured levels or its previous version's.

> Ran 2026-12-03: Quality Pick — Opus 5.5 · High.

**Conversation:** New

**Model rationale:** Agentic is PRIMARY and knowledge SECONDARY: a kickoff that
takes the maintainer through signing, tax, bank and payout changes; a site and
repository change that names the LLC everywhere, with one mechanical commit
across every file's header; and a trademark application prepared from the
USPTO's own rules, read on the day. Complexity is Medium: every part is known
and ADR-0009 holds the research, but two parts cannot be redone cheaply, since
an application filed under the wrong owner is void and its fee lost, and the
step works beside the maintainer's private papers, none of which may reach the
repository. On the step alone, the Quality Pick fits best: Opus 5.5 on Claude
Code at High, careful with legal text and with what stays out of a public
repository. The Balanced Pick saves cost on the mechanical part and brings less
care to the filing; its runner-up, Opus 5.5 at Medium, keeps the same model for
less. New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step7-llc`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 7 is
       complete. You can now move
       on to Step 8." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 8.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - Private papers: the operating agreement, the assignment,
      the tax number, any bank or payout detail, the USPTO account
      and its identity check, and every address but the
      registered agent's stay out of the repository, the pull
      request, issues and logs. The step records only that each
      exists and its date. The private kickoff item is recorded
      only as done, never what it is.
    - The trademark application's domicile address goes only in
      the USPTO form's masked domicile field, never in a tracked
      file. Read the form's own wording on the day; if it says the
      field is public, stop and ask the maintainer before entering
      anything there.
    - Mail, if a kickoff item needs it, goes through the
      maintainer's helper only, drafts shown in chat and sent only
      on the maintainer's "send".
    - The header commit changes copyright lines only: the pull
      request records that its diff, less those lines, is empty.
  </security>

  <context>
    pyeconomics. Phase 6. Step 7: Pyeconomics LLC — IP
    assignment, operator switch and trademark.

    Current state (read 2026-12-03; re-check at kickoff):

    - Pyeconomics LLC is a Florida limited liability company
      filed 2026-11-30, manager-managed, the maintainer its sole
      member and its Manager; every address on its Articles is
      its registered agent's. Its formation papers (an operating
      agreement with Exhibits 1 to 3, initial resolutions and a
      bank-account resolution) arrived unsigned, and it has no
      tax number yet. Its first Florida annual report falls due
      between 2027-01-01 and 2027-05-01. As a US-formed company
      it owes no beneficial-ownership report (FinCEN's final
      rule, effective 2026-08-14).
    - The maintainer chose on 2026-12-03 to move the project's
      intellectual property to the LLC by a written assignment
      (a copyright transfer needs a signed writing, 17 U.S.C.
      204(a)). The agreement is drafted outside the repository,
      the maintainer's private copy. It takes effect on its
      signing date, assigns later work as it is created, keeps
      every licence already granted (Apache-2.0), and excludes
      third-party material and roadmodel, whose planning kit is
      copied into `planning/`.
    - The maintainer is the only human author in the history;
      the other commits are Dependabot's version bumps.
    - `web/src/lib/legal.ts` names the maintainer as `OPERATOR`,
      an individual, until the LLC exists; the terms, the privacy
      policy's controller, `/about/` and the legal index read it.
      `NOTICE` (with its byte copy in `packages/pyeconomics-app/`),
      `docs/conf.py`'s `copyright`, every tracked file header (704
      on 2026-12-03) and `scripts/new_model.py`'s templates name
      the maintainer; ruff's CPY001 requires a notice and no
      author. `funding.json`'s entity is the maintainer, an
      individual. The GitHub Sponsors payout account is not yet
      the LLC's.
    - ADR-0009 records the AI knockout search of 2026-11-27: no
      conflicting mark; registrability the larger risk (Lanham Act
      §2(e)(1), merely descriptive); the University of Chicago's
      THE PIE marks the nearest, in Classes 9 and 41. It records
      that the LLC may file at the USPTO without an attorney, and
      the fee read that day, $350 a class to file.
    - Facts read 2026-12-03 (re-read on the day): an application
      filed by anyone but the mark's owner on its filing date is
      void, and neither amendment nor assignment cures it (TMEP
      1201.02(b)); an applicant may claim the dates of use of a
      predecessor in title (37 CFR 2.38(a)); a registered agent's
      address is not an acceptable domicile (TMEP 601.01(c)(i)),
      and the form masks the domicile field from public view,
      though some recent office actions say otherwise;
      distributing free software is use in commerce in the
      Eleventh Circuit (Planetary Motion v. Techsplosion, 261 F.3d
      1188 (11th Cir. 2001)).
    - First uses: `pyeconomics` 0.1.0 reached PyPI on 2024-05-06;
      pyeconomics.dev went public on 2026-11-28.
    - The maintainer engages no counsel (2026-11-25): this step's
      legal work is the recorded AI review under that waiver,
      never counsel's.

    Files to read (every file before drafting):
    - `web/src/lib/legal.ts`, `web/src/pages/legal/`,
      `web/src/pages/about/index.astro`,
      `web/src/content/legal/data-flows.json`,
      `web/tests/unit/legal.test.ts`, `web/tests/site/site.test.ts`,
      `tests/web/test_legal_pages.py`.
    - `NOTICE`, `LICENSE`, `packages/pyeconomics-app/` (its
      `LICENSE` and `NOTICE`), `scripts/checks/app_contents.py`,
      `docs/conf.py`, `scripts/new_model.py`, `funding.json`,
      `CITATION.cff`, `README.md`, `pyproject.toml` (`[tool.ruff]`).
    - `AGENTS.md` ("File headers", "Legal and trust rules").
    - `docs/adr/0009-name-domains-and-trademark.md`,
      `docs/releases/1.0.0-readiness.md` section 9,
      `docs/operations/counsel-review.md`,
      `docs/operations/production.md` section 12.
    - Issues #311, #313, #314 and #315 (the permission
      follow-ups below).
  </context>

  <goal>
    Pyeconomics LLC owns pyeconomics and runs its site: the
    intellectual property is assigned in writing, the money and
    the accounts are the LLC's, every page and file names it, and
    its trademark application is on file at the USPTO, recorded.
  </goal>

  <requirements>
    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer, each item
      written out in full in the message: (a) approve the merge;
      (b) sign the operating agreement (the member certification
      and Exhibit 2 with the maintainer at 100%, Exhibit 1, and
      Exhibit 3 with its first line "Intellectual property: all
      of the Member's rights in the pyeconomics software project,
      including its copyrights, the PYECONOMICS name and logo with
      their goodwill, and the domain names pyeconomics.com,
      pyeconomics.org, pyeconomics.io and pyeconomics.dev, as set
      out in the Intellectual Property Assignment and Contribution
      Agreement dated <the signing date>", at a value the
      maintainer chooses) and, the same day, the assignment, as
      Assignor and as the LLC's Manager; (c) obtain the LLC's
      employer identification number from the IRS with the
      registered agent's address in every address field, and open
      the LLC's bank account; (d) move the GitHub Sponsors and
      thanks.dev payouts to the LLC and the project's paid
      services to the LLC's card, or say which stay and why; (e)
      set each domain's registrant organization to the LLC at the
      registrar; (f) edit the GitHub Sponsors profile with the
      text this step drafts (the funding requirement below); (g)
      one private item the maintainer holds outside the
      repository, recorded only as done; (h) approve the trademark
      fees ($350 a class, re-read on the day) and, once this step
      has prepared it, submit the LLC's application from the
      maintainer's USPTO.gov account; and any kickoff item an
      earlier step added to this block (the permission follow-ups
      below). Record what was done and its date, never a value,
      in the PR body.
    </requirement>

    <requirement>
      Permission follow-ups (added by Step 3, which merged before
      2026-12-12; carried unchanged by Step 5, which ran on
      2026-12-02, and by Step 6, which ran on 2026-12-03;
      moved here from Step 8 by the amendment of 2026-12-03
      that inserted this step): the
      letters of 2026-11-12 to the IMF (#311),
      the Atlanta Fed (#313), the Cleveland Fed (#314) and CFA
      Institute (#315) had no answer on 2026-12-02 (the IMF's only
      an automatic reply pointing to the Copyright Clearance
      Center; CFA Institute's last was its question of 2026-11-13,
      answered 2026-11-14). If today is before 2026-12-12, do
      nothing here but copy this requirement, unchanged apart from
      its "added by" line, into the next Phase 6 step's task block
      in this step's pull request. On or after 2026-12-12: read the
      maintainer's mail first (`python -I
      C:\Users\Admin\.pyeconomics-mail\mail.py read <file>
      --full-after 2026-12-02`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is its
      own reclassification pull request, ADR-0005 rule 7). For each
      letter still unanswered, draft one short, polite follow-up in
      the same thread (by email, `in_reply_to` and `references` set
      from the sent message; the Atlanta Fed's by its GDPNow inquiry
      form, at most 512 characters, plain words, no punctuation the
      form refuses and no domain name), show every draft in the
      kickoff request, send each only on the maintainer's "send",
      and record the date in `permissions.md` and the issue. Silence
      30 days after the follow-up closes the issue as "no answer"
      (each issue's own rule); the source stays library-only.
    </requirement>

    <requirement>
      Operator: `OPERATOR` in `web/src/lib/legal.ts` becomes
      "Pyeconomics LLC", a Florida limited liability company,
      naming the maintainer only where a person must be named
      (`CONTACT_EMAIL` unchanged). The terms (the contracting
      party), the privacy policy (the controller), `/about/` (what
      it says about a person only in words the maintainer approves
      at kickoff) and the legal index follow from it; the
      governing law stays Florida's. `data-flows.json` and
      `counsel-review.md` record the change, as the AI review
      under the waiver. The unit, dist and Python legal-page tests
      hold the new text.
    </requirement>

    <requirement>
      Copyright holder: `NOTICE` and its byte copy read "Copyright
      2024-2026 Pyeconomics LLC"; `docs/conf.py`'s `copyright`
      names the LLC; every tracked file's copyright line becomes
      `Copyright <its year> Pyeconomics LLC` in one mechanical
      commit whose diff holds only those lines; and
      `scripts/new_model.py` writes the new line. AGENTS.md's
      "File headers" section shows it, and
      `tests/repo/test_file_headers.py` fails on a tracked file
      whose copyright line names anyone else. `CITATION.cff` and
      `pyproject.toml`'s `authors` keep the maintainer: they record
      authorship, not ownership.
    </requirement>

    <requirement>
      Funding: `funding.json`'s entity becomes the LLC (an
      organisation), and its description says "Pyeconomics LLC is
      a for-profit company, not a charity; sponsorships are not
      tax-deductible." No funding text asks for a donation or names
      a cause (Florida's ch. 496, as the 2026-11-25 AI review read
      it). Draft the GitHub Sponsors profile's text for kickoff
      item (f): the same sentence, "Maintained by Pyeconomics
      LLC", and the current release line in place of its outdated
      one.
    </requirement>

    <requirement>
      Runbook: `docs/operations/production.md` section 12.2 names
      the LLC's registered-agent mailbox as the postal address a
      first newsletter or waitlist email carries; the address
      itself never enters the repository.
    </requirement>

    <requirement>
      Trademark, only after the assignment's signing date is
      recorded: re-read the USPTO's fee page, its ID Manual and the
      application form on the day, then prepare the LLC's
      application in `docs/operations/trademark.md` and the PR
      body. Applicant: Pyeconomics LLC, a Florida limited liability
      company. Mark: PYECONOMICS in standard characters. Basis: use
      in commerce (Section 1(a)), claiming the maintainer's earlier
      use as a predecessor in title's (37 CFR 2.38(a)). Class 9,
      downloadable software for economic and financial calculations
      and data: first use 2024-05-06; specimen, the PyPI project
      page showing the mark beside its install command. Class 42,
      online non-downloadable software for the same: first use
      2026-11-28; specimen, the site's home page. Both identify the
      goods and services from the ID Manual's own entries, filling
      only the blanks it offers, so no free-text surcharge applies.
      The public mailing address is the registered agent's; the
      correspondence address is one at pyeconomics.dev that receives
      mail; no disclaimer is offered before the examiner asks. The
      maintainer submits it (kickoff item (h)). Record the serial
      number, the filing date, the classes and the fee in ADR-0009
      ("Executed") and `docs/operations/trademark.md`, which also
      holds the deadlines a filing brings (each office action's
      response window, as the action states it; the declaration of
      use between the fifth and sixth years after registration;
      renewal by the tenth). Open a tracking issue for the
      application with those dates. A later refusal as merely
      descriptive (an argument, a disclaimer or the Supplemental
      Register) is that issue's to decide with the maintainer.
    </requirement>

    <requirement>
      Records: ADR-0009's "Executed" list gains the assignment (its
      date and what moved, never a value), the operator switch and
      the filing; `CHANGELOG.md`'s `[Unreleased]` section says
      Pyeconomics LLC now owns the project and operates the site.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001) with the new copyright line; Markdown and
      TypeScript files follow their siblings.
    </requirement>
  </requirements>
</task>
```

### Step 7 acceptance criteria

- The PR body records each kickoff item as done, with its date and never a
  value: the operating agreement and the assignment signed, the tax number and
  the bank account obtained, the payouts and paid services moved (or each one
  left named with its reason), the domains' registrant changed, the Sponsors
  profile edited and the private item done.
- Every page that names the site's operator names Pyeconomics LLC under the
  unit, dist and legal-page tests, and `/about/` says what the maintainer
  approved.
- `NOTICE` (both copies), the documentation's footer and every tracked file's
  copyright line name Pyeconomics LLC; the header test holds the rule, and
  `scripts/new_model.py` writes it.
- `funding.json` names the LLC with the for-profit sentence, and the runbook
  names the postal address a first email carries.
- The LLC's application for PYECONOMICS is on file in Classes 9 and 42, based
  on use and claiming the predecessor's first uses; its serial number and date
  are in ADR-0009 and `docs/operations/trademark.md`, and a tracking issue holds
  its deadlines.
- The permission follow-ups are sent and recorded, or carried unchanged into the
  next step's task block.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded; with the Access service token, staging's `/legal/terms/`,
  `/legal/privacy/` and `/about/` name Pyeconomics LLC as the operator;
  production shows it after Step 18's release, which verifies it there.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — no tax number, account detail, domicile or home
  address, signed paper or private item reached a tracked file, the pull
  request, an issue or a log, and the header commit changed copyright lines
  only.

## Step 8 — Bring-Your-Own-Key Framework ✅

**Status:** Complete — PR #488 (2026-12-20)

> **Goal:** Build the contract every paid provider in this phase uses (ADR-0014
> decisions 3 to 9), before any of them exists. `Authentication` gains named
> parts, so a provider can ask for a key id and a secret, each resolved through
> the chain under its own variable and keyring entry and placed by the transport
> in its own slot; the chain gains a session key
> (`pyeconomics.data.credentials.session_key`, a context manager that holds a
> `Secret` for one block and writes nothing) and a provider's declared aliases
> (the vendor's own environment variable names), and `pyeconomics keys set`
> prompts for every part. A provider declares its plans and their limits; the
> user names theirs in `pyeconomics.toml`; the limiter uses that plan; an
> owner-only usage ledger counts calls per provider per day and month across
> processes; a call that would pass a plan's limit warns for a `byok` source and
> is refused for a `premium-local` one with a new `quota-exceeded` problem,
> unless inside `pyeconomics.data.quota.override()`; and
> `pyeconomics data usage` lists the counts. The first fetch from a `byok` or
> `premium-local` provider under a terms date shows its terms notice once.
> Licensed frames are cached only when the user sets `cache_licensed = true`,
> with a licence notice on the first stored frame. Owner tools print no value:
> `scripts/byok_smoke.py` runs a provider's live cases and prints only pass or
> fail, counts, column names and types, and the recorder's synthetic cassettes
> keep no observed number or free text. The container check derives its banned
> list from every non-hosted provider's extra, `providers-live.yml` never runs a
> `byok` or `premium-local` provider and holds no vendor key, and a network test
> proves no key or licensed value reaches a pyeconomics host. `AGENTS.md` gains
> its Premium data rules. Parent: ROADMAP §4 6.1 and 6.3 (the credential
> lookup); §5 "Data licensing policy", "Security & privacy strategy"; ADR-0005;
> ADR-0011 decisions 7, 9, 12, 13, 14, 17 and 18; ADR-0014 decisions 3 to 9.

**Branch:** `feature/phase06-step8-byok-framework`

**Deploys:** nothing beyond merge — the framework reaches users with the next
release, and ci.yml's `container` job enforces the derived banned list from this
pull request on.

|               |          | Cost                | Balanced           | Quality            |
| ------------- | -------- | ------------------- | ------------------ | ------------------ |
| **Pick**      | Model    | **Gemini 4 Carbon** | **Gemini 4 Argon** | **Opus 5.5**       |
|               | Platform | Antigravity         | Antigravity        | Claude Code        |
|               | Level    | Low                 | High               | XHigh              |
|               | AA       | ≈46.2               | 52.6               | 56                 |
|               | Price    | $2.34/1M            | $6.13/1M           | $8.29/1M           |
| **Runner‑up** | Model    | **GPT-6.2 Sol**     | **Opus 5.5**       | **Gemini 4 Argon** |
|               | Platform | Codex               | Claude Code        | Antigravity        |
|               | Level    | High                | High               | High               |
|               | AA       | ≈52.2               | 53.6               | 52.6               |
|               | Price    | $2.69/1M            | $6.76/1M           | $6.13/1M           |
| **Backup**    | Model    | **Sonnet 5.5**      | **GPT-6.2 Sol**    | **GPT-6.2 Sol**    |
|               | Platform | Claude Code         | Codex              | Codex              |
|               | Level    | XHigh               | High               | XHigh              |
|               | AA       | 51.9                | ≈52.2              | ≈53                |
|               | Price    | $3.72/1M            | $2.69/1M           | $3.23/1M           |

Ranked for coding, high complexity. Price: list $ per 1M tokens (3 in : 1 out),
the output part scaled by the tokens the model writes at that level. ≈ estimated
from the model's measured levels or its previous version's.

> Ran 2026-12-20: Quality Pick or Balanced Runner-up — Opus 5.5 · XHigh or High.

**Conversation:** New

**Model rationale:** Coding is PRIMARY and planning SECONDARY: a credential
model in parts, a cross-process usage ledger with a new problem row, a notice
with persisted state, a cache rule for two licence classes, owner tools whose
output is held to a no-value rule, and the guards that keep licensed data local.
Complexity is High because each piece is public API under ADR-0003 and every
provider after this step depends on it, and a mistake leaks a key or a licensed
value; it is not novel, since each piece follows a pattern the data layer
already has (the chain, the cache store, `withheld`, the canaries). On the step
alone, the Quality Pick fits best: Opus 5.5 on Claude Code at XHigh, because
this step fixes the shapes nine to sixteen later providers inherit and a design
flaw here is paid for in every one of them. The Balanced Pick (Gemini 4 Argon at
High) trades that depth for price on a step whose rules are already written, and
the Cost Pick suits only the mechanical parts. New conversation per
phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step8-byok-framework`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 8 is
       complete. You can now move
       on to Step 9." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 9.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - Keys: every part of a credential is a `Secret` from the
      moment it is read; `has_key` and `key_source` answer per
      part without creating one; only `data/credentials/` and
      `data/transport/` reveal (the `secret-reveal` rule);
      `keys set` prompts for each part without echo or reads
      `--stdin`, never takes one as an argument; LeakCheck with
      `canary()` values covers every part across logs, exceptions,
      warnings, manifests, cache files, exports, the usage ledger
      and the terms-notice state.
    - The usage ledger and the terms-notice state are owner-only
      files in the user's directories, created on first write,
      holding provider ids, plan names, dates, counts and terms
      dates only — never a key, URL, query, series id or value —
      under a test.
    - Licensed data: `may_store` refuses `byok` and
      `premium-local` frames unless `cache_licensed` is set, under
      a test per class; `byok_smoke.py` and the recorder print no
      observed value, under a test that runs them over a scripted
      provider and scans their output for its planted values.
    - Hosted mode: a test per class proves hosted mode refuses
      `byok` and `premium-local` sources before any request; the
      container check's banned list covers every extra a
      non-hosted provider declares.
  </security>

  <context>
    pyeconomics. Phase 6. Step 8: the bring-your-own-key
    framework.

    Current state (post-Phase-6 Step 6):

    - `data/credentials/chain.py`: argument, `<PROVIDER>_API_KEY`,
      the strict `.env` file, the keyring (service `pyeconomics`,
      user the provider id); `store_key` and `delete_key` write
      the keyring; `withheld()` hides a provider's key for a block
      (a `ContextVar`). `Authentication` places one key (`KeySlot`
      alternates for another API version).
    - `data/transport/ratelimit.py` holds each provider to its
      declared `RateLimit`s in one process; nothing persists
      counts or knows a plan.
    - `cache.policy.may_store` stores what its terms allow and is
      not `user-supplied`; no `byok` or `premium-local` provider
      exists yet.
    - `problems.ROWS` has 33 rows (`upstream-rate-limited` is a
      source's own 429; `budget-exceeded` is hosted mode's run
      budget); a new error class needs a row, its guide in
      `surfaces/problem_guide.py`, and its sinks in
      `tests/surfaces/test_problem_canary.py`.
    - ci.yml's `container` job bans `yfinance`, `keyring` and
      `blpapi` by name; `providers-live.yml` holds FRED, BLS, BEA
      and Census keys and the SEC contact in the `providers-live`
      environment; `scripts/record_cassettes.py` writes synthetic
      cassettes for every source not classed `hosted-safe` through
      `synthesize()`.
    - `docs/adr/0014-premium-data.md` (Step 2) fixes the decisions
      this step implements.

    Files to read (every file before drafting):
    - `AGENTS.md` (Data layer rules, Surface rules, Never print
      secrets) and `docs/adr/0014-premium-data.md` (decisions 3 to
      9), ADR-0005 and ADR-0011.
    - `src/pyeconomics/data/credentials/` (all),
      `src/pyeconomics/data/providers/base.py` (`Authentication`,
      `KeySlot`, `RateLimit`, `ProviderInfo`, `Case`,
      `synthesize`), `src/pyeconomics/data/transport/http.py`,
      `ratelimit.py`, `cassette.py`, `recording.py`.
    - `src/pyeconomics/data/cache/policy.py`, `store.py`;
      `src/pyeconomics/data/config.py`;
      `src/pyeconomics/data/errors.py`;
      `src/pyeconomics/surfaces/problems.py`, `problem_guide.py`.
    - `src/pyeconomics/cli/key_commands.py`, `data_commands.py`,
      `app.py`; `docs/cli.md`; `docs/data/keys.md`;
      `docs/public-api.md`.
    - `scripts/record_cassettes.py`; `tests/data/leakcheck.py`;
      `tests/providers/` (`provider_contract.py`, `test_modes.py`,
      `stubs.py`, `fakes.py`, `test_bloomberg_spike.py`);
      `tests/data/test_layering.py`; ci.yml's `container` job and
      `tests/server/test_container.py`;
      `.github/workflows/providers-live.yml` and
      `tests/providers/test_live_workflows.py`.
  </context>

  <goal>
    A provider can declare a credential in parts, its plans and
    its aliases; users set every part from the command line, name
    their plan, see their usage, and get a terms notice once;
    licensed data is cached only by choice; `premium-local`
    sources refuse over-quota calls; owner tools never print a
    value; and code, image, workflow and network tests keep
    licensed data and keys off every pyeconomics host.
  </goal>

  <requirements>
    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Permission follow-ups (added by Step 3, which merged before
      2026-12-12; carried unchanged by Step 5, which ran on
      2026-12-02, by Step 6, which ran on 2026-12-03, and by
      Step 7, which ran on 2026-12-03, after the amendment of
      2026-12-03 had moved it there from this step): the
      letters of 2026-11-12 to the IMF (#311),
      the Atlanta Fed (#313), the Cleveland Fed (#314) and CFA
      Institute (#315) had no answer on 2026-12-02 (the IMF's only
      an automatic reply pointing to the Copyright Clearance
      Center; CFA Institute's last was its question of 2026-11-13,
      answered 2026-11-14). If today is before 2026-12-12, do
      nothing here but copy this requirement, unchanged apart from
      its "added by" line, into the next Phase 6 step's task block
      in this step's pull request. On or after 2026-12-12: read the
      maintainer's mail first (`python -I
      C:\Users\Admin\.pyeconomics-mail\mail.py read <file>
      --full-after 2026-12-02`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is its
      own reclassification pull request, ADR-0005 rule 7). For each
      letter still unanswered, draft one short, polite follow-up in
      the same thread (by email, `in_reply_to` and `references` set
      from the sent message; the Atlanta Fed's by its GDPNow inquiry
      form, at most 512 characters, plain words, no punctuation the
      form refuses and no domain name), show every draft in the
      kickoff request, send each only on the maintainer's "send",
      and record the date in `permissions.md` and the issue. Silence
      30 days after the follow-up closes the issue as "no answer"
      (each issue's own rule); the source stays library-only.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: approve the
      merge, together with any kickoff item an earlier step added
      to this block.
    </requirement>

    <requirement>
      Credentials in parts (decision 3): `Authentication` gains
      `parts`, a tuple of named `KeyPart`s, each with its slot
      (placement, name, scheme), its variable suffix and whether
      it is required; a one-part provider keeps today's fields and
      behaviour. The chain resolves a part under
      `<PROVIDER>_<PART>` (a one-part provider keeps
      `<PROVIDER>_API_KEY`), the `.env` file and the keyring user
      `<provider>:<part>`; the transport attaches each part to its
      slot. `keys set <provider>` prompts for each part in turn
      (or reads one per line from `--stdin`), `keys list` shows
      each part's source, `keys delete` removes every part. Tests
      with a two-part toy provider across every chain source.
    </requirement>

    <requirement>
      The chain's additions (decision 4):
      `pyeconomics.data.credentials.session_key(provider, secret,
      part=None)`, a context manager on a `ContextVar` that
      answers before the environment for that block and writes
      nothing; and `Authentication.aliases`, the vendor's own
      variable names, read after `<PROVIDER>_...` and before the
      `.env` file. A key is still never a setting:
      `pyeconomics.toml` refuses one as before. Docs in
      `docs/data/keys.md`; `key_source` names the new sources
      (`session`, `alias`).
    </requirement>

    <requirement>
      Plans, usage and quotas (decision 6): `ProviderInfo.plans`,
      each a `Plan` (name; limits per minute, hour, day and month,
      any of them absent; a monthly limit on unique symbols;
      whether its terms allow storage, programmatic processing and
      feeding a model, which Tiingo's Starter plan does not,
      ADR-0014 decision 6) whose first entry is the free tier, the
      plan a provider is held to until the user names one, and
      `ProviderInfo.usage_opt_in` for a vendor whose terms forbid
      logging usage without the user's opt-in (the ledger then
      counts that provider only under `track_usage = true`); a
      `plans` table in `pyeconomics.toml`
      (`[plans] <provider> = "<plan>"`, refused for an unknown
      provider or plan); the limiter uses the chosen plan's
      per-minute limit. `data/usage/` (an IO module on
      `IO_MODULES`) keeps an owner-only SQLite ledger beside the
      cache, created on first write, counting calls per provider
      per UTC hour, day and month, and the month's unique symbols
      as salted digests rather than the symbols themselves, with
      parameterized SQL only. A fetch under a plan whose terms
      forbid programmatic processing, and a binding under a plan
      whose terms forbid feeding a model, are refused with
      `licence-refused` naming the plan. Before a request, a call
      that would pass the plan's day or month limit adds
      `quota_near` (at 80%) or `quota_exceeded` warnings for a
      `byok` source, and raises `QuotaExceededError` (a
      `DataError`; row `quota-exceeded`, HTTP 429, exit code 7,
      with its guide) for a `premium-local` one, unless inside
      `pyeconomics.data.quota.override()`.
      `pyeconomics data usage [<provider>]` prints the ledger.
      Tests: the ledger across two processes, the warnings, the
      refusal and its override, a plan change, and the row's
      walking test.
    </requirement>

    <requirement>
      First-use terms notice (decision 7): the first fetch from a
      `byok` or `premium-local` provider under a given terms date
      issues one `DataWarning` (code `terms_notice`, added to
      `cache.policy.NOTE_WARNINGS` if records carry it) naming the
      provider, its terms page and the rules that bind the user;
      an owner-only state file records the provider id and terms
      date, so the notice returns only when the date changes.
      Tests for once-per-date and for a changed date.
    </requirement>

    <requirement>
      Opt-in caching (decision 8): `may_store` refuses a `byok` or
      `premium-local` frame unless the `cache_licensed` setting is
      true (`PYECONOMICS_CACHE_LICENSED`), and whatever the
      setting when the user's named plan forbids storage, whose
      entries a read then deletes; the first frame stored under it
      issues the provider's licence notice once per process;
      storage-forbidden terms still win. Tests per class, with and
      without the setting, and a check that offline mode serves
      only what was stored.
    </requirement>

    <requirement>
      The licensed-data guards (decision 9):
      `scripts/byok_smoke.py <provider> [<case> ...]` runs the
      provider's live cases with the user's keys and prints, per
      case, its name, pass or fail, the row count, column names
      and value types, and a failure's problem slug — never an
      observed value or a response body; the recorder's
      `synthesize()` contract is extended so a `byok` or
      `premium-local` cassette holds no observed number and no
      free text from the source (names, descriptions, headlines
      replaced). Tests run both over a scripted provider whose
      planted values must not appear in their output or files.
    </requirement>

    <requirement>
      The boundary's tests: (1) a toy `byok` and a toy
      `premium-local` provider in `tests/providers/` exercise
      hosted mode's refusal before any request, through the
      resolver, the provider gate and the snapshot set; (2) a
      network test runs every registered `byok` and
      `premium-local` provider over scripted transports with a
      socket guard and LeakCheck, and fails on any connection to a
      host outside the provider's allowlist or session, and on any
      pyeconomics host (`pyeconomics.dev`, `*.run.app`); (3)
      ci.yml's `container` job and
      `tests/server/test_container.py` derive the banned list from
      every provider whose class is not `hosted-safe` (its extra's
      requirements, plus `blpapi`), so a new vendor's client is
      banned by declaring it; (4) `providers-live.yml` skips
      `byok` and `premium-local` providers by class, and a
      workflow test fails if its environment names a key outside
      the free sources'. (Clarified 2026-12-20, in this step's pull
      request: the banned list is the requirements of every extra
      that only providers which are not `hosted-safe` declare, less
      what the base or any other extra but `all` needs, plus
      `blpapi` and `keyring` by name; names match exactly after
      normalization, where the old loop matched substrings. Today
      it equals the old list: `blpapi`, `keyring`, `yfinance`.)
    </requirement>

    <requirement>
      `AGENTS.md` gains a "Premium data rules" section (From Phase
      6 Step 8): credentials in parts and aliases, plans and the
      ledger, the terms notice, opt-in caching, session
      transports, the no-value rule for agent sessions and owner
      tools, owner-run live checks, the derived banned list and
      the hosted refusal. `docs/data/writing-a-provider.md` gains
      "A paid provider" with the same contract and a forty-line
      example.
    </requirement>

    <requirement>
      Public API: `docs/public-api.md` lists the new names
      (`session_key`, `quota.override`, `KeyPart`, `Plan`),
      settings (`plans`, `cache_licensed`), the command
      `data usage`, the problem `quota-exceeded` and the
      environment variables, with the fingerprint moved in
      `CHANGELOG.md`; a changelog entry under `[Unreleased]`; the
      OpenAPI and MCP snapshots move only where the new problem
      row appears, reviewed.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001); YAML starts with `# <path>`.
    </requirement>
  </requirements>
</task>
```

### Step 8 acceptance criteria

- A two-part toy provider resolves each part from every chain source, including
  a session key and an alias, and `keys set`, `keys list` and `keys delete`
  handle every part, under tests.
- Plans, the usage ledger, the 80% and 100% warnings, the `premium-local`
  refusal (`quota-exceeded`, 429, exit 7) and its override work across
  processes, under tests; `pyeconomics data usage` lists the ledger.
- The terms notice appears once per provider and terms date; licensed frames are
  stored only with `cache_licensed`, with the licence notice.
- `byok_smoke.py` and the recorder print and keep no observed value, proven over
  planted values.
- Hosted mode refuses both classes before any request; the network test finds no
  connection to a pyeconomics host or outside an allowlist; the container check
  bans every non-hosted provider's client by derivation; `providers-live.yml`
  runs no paid provider and holds no vendor key.
- `AGENTS.md`, the provider guide, the keys guide, `docs/public-api.md`
  (fingerprint in `CHANGELOG.md`) and the changelog describe the contract.
- The permission follow-ups are sent and recorded, or carried unchanged into the
  next step's task block.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — every credential part is a `Secret` revealed only in
  `data/credentials/` and `data/transport/`, LeakCheck covers every new sink
  (the ledger and the notice state included), and ci.yml's `container` job
  passed the derived banned list on this pull request.

## Step 9 — Local App Key Settings ✅

**Status:** Complete — PR #493 (2026-12-21)

> **Goal:** Give the local app a settings page for keys (ROADMAP §4 6.1;
> ADR-0014 decision 17). The app wheel's build (`SITE_FLAVOUR=app`) gains
> `/settings/`: one island that lists every provider with a key, its parts,
> whether each part is set and from which chain source, its plan, its usage this
> day and month, its terms page and the cache opt-in, and that lets the user
> store or delete a key's parts in the OS keyring. Behind it,
> `pyeconomics serve` mounts loopback-only routes outside `/v1/` and outside the
> OpenAPI document — `GET /local/keys`, `PUT /local/keys/{provider}` and
> `DELETE /local/keys/{provider}` — only in local mode; they refuse a request
> whose Host is not loopback, whose `Origin` is not the server's own, whose
> `Sec-Fetch-Site` is not `same-origin`, or which lacks the required custom
> header and JSON body, so a page on any other origin can neither read nor
> write, and they never answer a CORS preflight. A key travels once, in a
> `PUT`'s body, into `data.credentials.store_key`; no route, log, problem, page
> state, storage or URL ever holds it afterwards. The production and staging
> builds carry no settings page, and hosted mode mounts no route, which this
> step verifies on staging. The dogfooding protocol gains a task for the page.
> Parent: ROADMAP §4 6.1; §5 "Security controls by layer" (local mode binds to
> 127.0.0.1); ADR-0013 decisions 9 and 16; ADR-0014 decision 17.

**Branch:** `feature/phase06-step9-key-settings`

**Deploys:** staging — the merge's `deploy-staging.yml` run deploys an API and a
site that must carry neither the routes nor the page; the app wheel's page
reaches users with the next release.

|               |          | Cost              | Balanced          | Quality           |
| ------------- | -------- | ----------------- | ----------------- | ----------------- |
| **Pick**      | Model    | **Opus 5.5**      | **Opus 5.5**      | **Opus 5.5**      |
|               | Platform | Claude Code       | Claude Code       | Claude Code       |
|               | Level    | Medium            | High              | XHigh             |
|               | AA       | 51.2              | 53.6              | 56                |
|               | Price    | $6.39/1M          | $6.76/1M          | $8.29/1M          |
| **Runner‑up** | Model    | **Gemini Neon**   | **Gemini Neon**   | **Gemini Neon**   |
|               | Platform | Antigravity       | Antigravity       | Antigravity       |
|               | Level    | Medium            | High              | XHigh             |
|               | AA       | ≈52.1             | ≈54.9             | ≈56.9             |
|               | Price    | $9.08/1M          | $10.29/1M         | $20.33/1M         |
| **Backup**    | Model    | **GPT-6.3 Astra** | **GPT-6.3 Astra** | **GPT-6.3 Astra** |
|               | Platform | Codex             | Codex             | Codex             |
|               | Level    | Medium            | High              | XHigh             |
|               | AA       | ≈53.2             | ≈54.5             | ≈56               |
|               | Price    | ≈$8.89/1M         | ≈$9.39/1M         | ≈$11.45/1M        |

Ranked for coding, high complexity, novel. Price: list $ per 1M tokens (3 in : 1
out), the output part scaled by the tokens the model writes at that level. ≈
estimated from the model's measured levels or its previous version's.

> Ran 2026-12-21: Quality Runner-up — Gemini Neon · XHigh.

**Conversation:** New

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.135): Cost Pick was Gemini
> 4 Argon · High; Cost Runner-up was Opus 5.5; Balanced Runner-up was Gemini 4
> Argon; Quality Runner-up was Gemini 4 Argon; Cost Backup was GPT-6.2 Sol;
> Balanced Backup was GPT-6.2 Sol; Quality Backup was GPT-6.2 Sol.

**Model rationale:** Coding is PRIMARY and multimodal SECONDARY: a server route
family, an island under one Content Security Policy, and a page judged in the
browser. Complexity is High and the work is novel for this codebase: nothing yet
lets a browser hand a secret to the local server, and the defence against
cross-site requests and DNS rebinding has to be designed, not copied. On the
step alone, the Balanced Pick fits best: Opus 5.5 on Claude Code at High, strong
on a security design with interacting browser and server rules. The Cost Pick
(Opus 5.5 at Medium) trades some of that care for price, and the Quality Pick
(Opus 5.5 at XHigh) adds depth the explicit checks below already demand. New
conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step9-key-settings`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 9 is
       complete. You can now move
       on to Step 10." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 10.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - Origin: the routes accept a request only when its Host is
      loopback (the app's existing guard), its `Origin` equals the
      server's own origin, `Sec-Fetch-Site` is `same-origin`
      (absent counts as refused), it carries the required custom
      header (`X-Pyeconomics-Local: 1`) and, for `PUT`, a JSON
      body; they send no `Access-Control-*` header and answer
      `OPTIONS` with 405. A test drives each refusal.
    - The key: read from the body into a `Secret` at once and
      handed to `store_key`; never echoed, logged (the server logs
      route templates and problem records only), recorded in a
      problem, kept in the island's state after the request,
      written to storage or put in a URL; a Playwright test plants
      a `canary()` value and scans the DOM after submit,
      `localStorage`, `sessionStorage`, every request URL, the
      server's log and the problem bodies for it.
    - Hosted mode: the routes are not mounted (`ServerSettings`
      refuses them in hosted mode), staging's API answers them
      404, and the staging and production builds hold no
      `/settings/` page, under tests and the Deployed & verified
      check.
    - The page talks only to its own origin
      (`connect-src 'self'`); the network-log test proves no other
      request, as `user-data.spec.ts` does for files.
  </security>

  <context>
    pyeconomics. Phase 6. Step 9: the local app's key settings.

    Current state (post-Phase-6 Step 8):

    - `src/pyeconomics/server/site.py` mounts the
      `pyeconomics-app` site after every API route in local mode
      only; the app answers only loopback hosts unless
      `ServerSettings` says otherwise; `GET /version` reports the
      mode, which `web/src/lib/series-request.ts serverMode()`
      reads. Server logs carry route templates and problem records
      only (`server.logs`).
    - Step 8 added credentials in parts, `keys set`'s prompts for
      each, `key_source` per part, plans, the usage ledger and
      `cache_licensed`; `store_key` and `delete_key` write the
      keyring only, under the `keyring` extra.
    - `SITE_FLAVOUR=app` builds carry no analytics, error tracking
      or sign-up form (`web/csp.config.ts`, `scripts/headers.ts`);
      `web/released-pages.json` ledgers production's pages;
      `npm run e2e:local` drives `web/tests/local/` against
      `tests/web/e2e_api.py --local` (port 8798).
    - `docs/design/dogfooding.md` holds the personas and tasks; a
      phase that adds a page type adds its task first (ROADMAP §5
      "Design & UX quality").

    Files to read (every file before drafting):
    - `AGENTS.md` (Surface rules, Web rules from Steps 3 to 19,
      Design rules, Premium data rules) and
      `docs/adr/0014-premium-data.md` (decision 17).
    - `src/pyeconomics/server/app.py`, `site.py`, `settings.py`,
      `logs.py`; `src/pyeconomics/surfaces/problems.py`;
      `src/pyeconomics/data/credentials/`;
      `src/pyeconomics/data/usage/`.
    - `web/csp.config.ts`, `web/scripts/headers.ts`,
      `web/scripts/indexing.ts`, `web/src/lib/pages.ts`,
      `web/src/lib/series-request.ts`,
      `web/src/layouts/Base.astro`, an existing island
      (`web/src/components/explorer/SeriesExplorer.tsx`),
      `web/tests/local/`, `web/tests/e2e/user-data.spec.ts`,
      `tests/web/e2e_api.py`.
    - `tests/server/server_support.py`,
      `tests/server/test_server_user_data.py`;
      `docs/design/dogfooding.md`; `docs/how-to/local-app.md`.
  </context>

  <goal>
    A local user stores and deletes their keys from the app's
    settings page and sees each provider's key status, plan, usage
    and terms, while no other origin, log, URL, storage or hosted
    surface ever sees a key or reaches the routes.
  </goal>

  <requirements>
    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Permission close-out (added by Step 8, which ran on
      2026-12-20): the follow-ups of 2026-12-13 to the IMF (#311),
      the Cleveland Fed (#314) and CFA Institute (#315) had no
      answer on 2026-12-20; the Atlanta Fed (#313) granted its
      uses on 2026-12-14, and `gdpnow` stays library-only until
      its own reclassification pull request merges. If today is
      before 2027-01-12, do nothing here but copy this requirement,
      unchanged apart from its "added by" line, into the next
      Phase 6 step's task block in this step's pull request. On or
      after 2027-01-12: read the maintainer's mail first
      (`python -I C:\Users\Admin\.pyeconomics-mail\mail.py read
      <file> --full-after 2026-12-14`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is
      its own reclassification pull request, ADR-0005 rule 7);
      close each issue still unanswered as "no answer" (each
      issue's own rule), with a dated line in `permissions.md`.
      The source stays library-only.
    </requirement>

    <requirement>
      Routes (`src/pyeconomics/server/local_keys.py`, imported
      only by a local-mode app): `GET /local/keys` answers, per
      provider with a key, its id, name, class, parts (name, set
      or not, source), plan, the day's and month's counts and
      limits, terms page and whether `cache_licensed` is on —
      never a value; `PUT /local/keys/{provider}` takes a JSON
      object whose `parts` member maps each part's name to its
      value, validates the provider and part names, stores each
      part through `store_key` and answers 204;
      `DELETE /local/keys/{provider}` removes every part and
      answers 204. A missing `keyring` extra answers a
      `missing-extra` problem naming the extra.
      `include_in_schema=False`, outside `/v1/`, not in
      `openapi.json`, not in `docs/public-api.md` beyond one line
      saying the local app's routes are not public API.
    </requirement>

    <requirement>
      Guards, before any body is read: loopback Host, `Origin`
      equal to the server's origin (required on `PUT` and
      `DELETE`; browsers omit `Origin` on same-origin `GET`,
      where any present `Origin` or `Referer` must still match),
      `Sec-Fetch-Site: same-origin`, `X-Pyeconomics-Local: 1`,
      `Content-Type: application/json` for `PUT`, a body cap of
      4 KiB; any failure answers a problem through the guard,
      with no detail that quotes the request. Tests in
      `tests/server/test_local_keys.py` (`LOOPBACK_ONLY`) for
      each refusal, a hosted-mode app with no such route, the
      OpenAPI document without them, and LeakCheck over the log
      and every problem.
    </requirement>

    <requirement>
      The page: `web/src/pages/settings/_index.astro` (registered
      at `/settings/` via `astro.config.ts` `injectRoute` only in
      `SITE_FLAVOUR=app`, because Astro 7 skips only `_`-prefixed
      files under `src/pages/`) exists only in the `app` flavour
      (the indexing and released-pages checks know it; production
      and staging builds omit it, under a dist test per flavour),
      renders a static shell, and hydrates
      `web/src/components/settings/KeySettings.tsx`, which reads
      `GET /local/keys` with the custom header, shows each
      provider's parts as `type="password"` fields with
      `autocomplete="off"`, sends one `PUT` per provider, clears
      the fields on any answer, and says plainly where the key
      went (the OS keyring) and what was refused. Plans and
      `cache_licensed` show read-only with the command or setting
      that changes them. Under the one policy; the reduced-motion
      and contrast rules hold; the island is
      `data-pagefind-ignore`.
    </requirement>

    <requirement>
      Playwright, in `web/tests/local/` against
      `tests/web/e2e_api.py --local`: storing and deleting a key
      through the page; the network log (only same-origin
      requests, the key only in one `PUT` body); the canary scan
      of the DOM, storage, URLs, the server log and problems; axe
      in light and dark; and a cross-origin page on another
      loopback port whose `fetch` to the routes fails.
    </requirement>

    <requirement>
      `docs/design/dogfooding.md`: a dated protocol change adding
      the local app's settings task to the persona whose tasks
      include the local app (and the harness's local run for it),
      for Step 18's round. `docs/how-to/local-app.md` and
      `docs/data/keys.md` describe the page.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001); TypeScript and Astro files follow their
      siblings.
    </requirement>
  </requirements>
</task>
```

### Step 9 acceptance criteria

- The app's `/settings/` page lists every keyed provider's status, plan, usage
  and terms, and stores and deletes keys in the OS keyring, under unit, server
  and Playwright tests.
- Every guard refuses its case before reading a body; a page on another origin
  cannot read or write the routes; the routes are absent from hosted mode and
  the OpenAPI document.
- A planted key appears in no DOM after submit, storage, URL, server log or
  problem; the page's only requests go to its own origin; axe passes in both
  themes.
- The production and staging builds have no `/settings/` page, under a dist test
  per flavour; the dogfooding protocol carries the page's task, dated.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded, and through the edge with the Access service token,
  `https://staging.pyeconomics.dev/settings/` answers the site's 404 and
  `GET /local/keys` answers 404, while `/version` reports the merge commit's
  SHA.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean, `npm audit` clean in `web/` — the routes refuse every
  cross-origin and non-loopback request under test, and no key reaches a log, a
  problem, the page's state, storage or a URL.

## Step 10 — Market-Data Vendors ✅

**Status:** Complete — PR #497 (2026-12-21)

> **Goal:** Add the first paid providers, the market-data vendors of batch 1
> that ADR-0014 admits (ROADMAP §4 6.3; ADR-0014 decisions 1 and 2), each a
> `byok` `DataProvider` over HTTPS through the existing transport and Step 8's
> framework, with no vendor client: `tiingo` (end-of-day equities and funds, FX
> and crypto), `massive` (Massive, formerly Polygon: US stocks, indices, FX and
> crypto aggregates) and `alpaca` (Alpaca's market data: US stock and crypto
> bars, with its key in two parts), Alpaca only once 30 days have passed since
> the notice its terms ask (sent at Step 2); Twelve Data stays deferred. Each
> declares its terms as read at this step (class, terms page and date,
> attribution, notice, `llm_use`, cache policy), its credential parts and the
> vendor's own variable names as aliases, its hosts, its plans with their limits
> and their storage rules (Tiingo's free plan keeps no persistent copy), whether
> usage counting needs the user's opt-in (Tiingo's), and its capabilities;
> answers daily bars as a table indexed by date (open, high, low, close, volume
> and, where the vendor gives one, an adjusted close and its basis), FX and
> crypto as series, and symbol search where the vendor offers it; maps the
> vendor's errors to the taxonomy; and carries synthetic cassettes recorded with
> the maintainer's permitted key, a row in the notices tests and a generated
> reference page. The maintainer's owner smoke (`scripts/byok_smoke.py`) passes
> for each, recorded as pass or fail only. Intraday bars and streaming stay out
> (ADR-0014 decision 11; ROADMAP §6). Parent: ROADMAP §4 6.3; §5 "Data licensing
> policy"; ADR-0005; ADR-0011 decisions 7 to 10 and 17; ADR-0014 decisions 1 to
> 9.

**Branch:** `feature/phase06-step10-vendors-market`

**Deploys:** staging — the merge's `deploy-staging.yml` run deploys an API that
registers the step's providers and refuses them; users get them with the next
release.

|               |          | Cost            | Balanced          | Quality           |
| ------------- | -------- | --------------- | ----------------- | ----------------- |
| **Pick**      | Model    | **GPT-6.2 Sol** | **Opus 5.5**      | **Opus 5.5**      |
|               | Platform | Codex           | Claude Code       | Claude Code       |
|               | Level    | High            | High              | XHigh             |
|               | AA       | ≈52.2           | 53.6              | 56                |
|               | Price    | $2.69/1M        | $6.76/1M          | $8.29/1M          |
| **Runner‑up** | Model    | **Sonnet 5.5**  | **GPT-6.3 Astra** | **Gemini Neon**   |
|               | Platform | Claude Code     | Codex             | Antigravity       |
|               | Level    | XHigh           | XHigh             | XHigh             |
|               | AA       | 51.9            | ≈56               | ≈56.9             |
|               | Price    | $3.72/1M        | ≈$11.45/1M        | $20.33/1M         |
| **Backup**    | Model    | **Gemini Neon** | **Gemini Neon**   | **GPT-6.3 Astra** |
|               | Platform | Antigravity     | Antigravity       | Codex             |
|               | Level    | Medium          | High              | XHigh             |
|               | AA       | ≈52.1           | ≈54.9             | ≈56               |
|               | Price    | $9.08/1M        | $10.29/1M         | ≈$11.45/1M        |

Ranked for coding, high complexity. Price: list $ per 1M tokens (3 in : 1 out),
the output part scaled by the tokens the model writes at that level. ≈ estimated
from the model's measured levels or its previous version's.

> Ran 2026-12-21: Quality Runner-up — Gemini Neon · XHigh.

**Conversation:** New

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.135): Cost Pick was Gemini
> 4 Carbon · Low; Balanced Pick was Gemini 4 Argon · High; Cost Runner-up was
> GPT-6.2 Sol; Balanced Runner-up was Opus 5.5; Quality Runner-up was Gemini 4
> Argon; Cost Backup was Sonnet 5.5; Balanced Backup was GPT-6.2 Sol; Quality
> Backup was GPT-6.2 Sol.

**Model rationale:** Coding is PRIMARY and knowledge SECONDARY: three providers
on a fixed framework, each with its own authentication, limits, response shapes
and errors, and each classified from its terms. Complexity is High because a
provider's licence class, `llm_use` and plan-level storage rule decide where its
data may flow and how long it may stay, and a wrong one is a High defect under
ROADMAP §5 rule 7, while the scope runs from the provider to the notices, docs,
cassettes and contract suite; it is not novel, since Phase 3 built thirty-one
providers this way and Step 8 fixed the paid ones' contract. On the step alone,
the Balanced Pick fits best: Opus 5.5 on Claude Code at High. The Cost Pick
(GPT-6.2 Sol at High) saves money at the risk of a misread term, and the
Quality Pick (Opus 5.5 at XHigh) adds depth that a per-provider terms checklist
makes unnecessary. New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step10-vendors-market`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 10 is
       complete. You can now move
       on to Step 11." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 11.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - Keys: each provider's credential parts are read only through
      the chain; the transport places them in the vendor's header
      where the vendor accepts one, and in a query parameter only
      where it accepts nothing else, scrubbed from every URL a
      log, error or cassette could hold; LeakCheck with `canary()`
      keys covers every provider, and the contract suite's
      cassette scan finds no credential.
    - Licensed data (the Licensed-data rule): the agent reads no
      live answer; cassettes are recorded by
      `scripts/record_cassettes.py` through each provider's
      `synthesize()` (no observed number, no free text) and marked
      synthetic; the owner smoke prints only pass or fail, counts
      and types.
    - Hosted mode refuses each provider before any request; the
      snapshot set is unchanged; no vendor key enters GitHub.
  </security>

  <context>
    pyeconomics. Phase 6. Step 10: the market-data vendors.

    Current state (post-Phase-6 Step 9):

    - Step 8's framework is on `main`: credentials in parts,
      aliases, session keys, plans, the usage ledger,
      `quota-exceeded`, the terms notice, `cache_licensed`,
      `scripts/byok_smoke.py`, the synthetic-recording contract
      and the derived banned list; Step 9's settings page lists
      keyed providers.
    - No provider is classed `byok` yet. Phase 3 check 30 pins the
      provider entry points to the 31-id source plan; this step's
      first new entry point breaks it, so this step narrows it
      (the Cross-phase verification rule).
    - Vendor facts read 2026-11-30 (re-check each at kickoff, and
      cite the date in the provider):
      - Tiingo: `https://api.tiingo.com`, header
        `Authorization: Token <key>` (or `?token=`). Starter,
        free: 50 requests an hour, 1,000 a day, 500 unique symbols
        a month, 30+ years of prices; Power, $30 a month: 10,000
        an hour, 100,000 a day; internal commercial use $50; every
        plan "Internal Use Only". Terms of 2026-11-05
        (`https://app.tiingo.com/tos/`): free and trial plans may
        keep data only in a temporary, non-persistent cache
        deleted before the process or session ends (no disk,
        database, file system or log), paid plans store while
        active and delete on ending or downgrading; the Developer
        Program admits software in which each user supplies their
        own token, without permission, and forbids collecting or
        logging users' API-usage metadata unless disclosed and
        opt-in; no training; section 1.7(b) permits giving Tiingo
        data to a model "in a prompt, file, retrieval step, or tool
        call" on every plan when the model runs at an approved
        inference provider (zero retention or training off) and no
        output to third parties holds the data; section 1.7(c) lets
        only Power plans create or operate predictive (statistical,
        econometric) models; section 1.7(d)(ii)'s Enterprise licence
        is for an AI developer serving its own users (re-read
        2026-12-01 through the Internet Archive's capture of
        2026-11-11, because the site answers 403 to automated
        reads; ADR-0014 decisions 2 and 6); "Tiingo must be clearly
        attributed as the data source." No documented rate-limit
        status or headers.
      - Massive: `https://api.massive.com` (`api.polygon.io` still
        answers), header `Authorization: Bearer <key>` (or
        `?apiKey=`). Stocks Basic, free: 5 calls a minute, 2
        years, end of day; Starter, $29: unlimited calls, 5 years,
        15-minute delay; paid plans "Individual use only";
        business plans from $2,499. Terms of 2026-11-24 and
        2026-11-03: personal, non-commercial and non-business use,
        "build and run your own personal applications",
        credentials usable "in systems you control"; storage
        allowed, deleted within 30 days after the licence ends; no
        training, and AI tools "may process the Information only
        on your behalf"; the individual licence does not cover
        developing or providing an application to other users; no
        attribution clause. HTTP 429 with a JSON error, no quota
        headers. Massive states it is not a broker-dealer or
        adviser.
      - Alpaca: `https://data.alpaca.markets` (`/v2` stocks,
        `/v1beta3` crypto), headers `APCA-API-KEY-ID` and
        `APCA-API-SECRET-KEY` (or HTTP Basic); historical crypto
        needs no key. Basic, free: IEX in real time, SIP older
        than 15 minutes, history from 2016, 200 calls a minute;
        Algo Trader Plus, $99: 10,000 a minute. Terms (the 2021
        PDF its market-data spec links): personal, non-commercial
        use; 30 days' advance written notice before making its
        services available through "your own application"; no
        republication or public display without consent. HTTP 429
        with `X-RateLimit-Limit`, `-Remaining` and `-Reset`.
        Alpaca Securities LLC is a FINRA broker-dealer (CRD
        288202), so it gets no referral link.
      - Twelve Data (deferred): its terms of 2026-11-28 allow
        non-display use (feeding a model) "only as permitted by your
        subscription tier", and its pricing grants it only on the
        free Basic plan, which is not licensed for commercial use,
        and on Ultra, from $329 a month; Grow (from $29) and Pro
        grant internal display only (re-read 2026-12-01, ADR-0014
        decision 1).

    Files to read (every file before drafting):
    - `AGENTS.md` (Data layer and Premium data rules);
      `docs/adr/0014-premium-data.md` (decisions 1 to 9);
      `docs/data/writing-a-provider.md` ("A paid provider").
    - `src/pyeconomics/data/providers/base.py`, a recent HTTPS
      provider of similar shape (`openfigi.py` for header keys,
      `bls.py` for limits),
      `src/pyeconomics/data/transport/http.py`, `cassette.py`.
    - `tests/providers/provider_contract.py`,
      `test_provider_contract.py`, `test_notices.py`,
      `test_export_notices.py`; `scripts/record_cassettes.py`;
      `scripts/byok_smoke.py`.
    - `scripts/verify-phase03.sh` (check 30) and the end of
      `docs/roadmap/phase03-roadmap.md`.
  </context>

  <goal>
    Tiingo, Massive and Alpaca work on a user's own keys on every
    local surface, within their plans and terms, refused by hosted
    mode, proven by the contract suite and the maintainer's owner
    smoke.
  </goal>

  <requirements>
    <requirement>
      Keys at Step 2's kickoff (ADR-0014, "More information"): held for
      Alpaca, whose 30-day notice went by email on 2026-12-02 (UTC), so
      its provider merges on or after 2027-01-01 (Alpaca Support's
      answer the same day: a library each user runs with their own
      credentials for their own analysis fits personal, non-commercial
      use; a multi-user or public app needs its written approval), and
      to be held
      for Tiingo before this step starts; not held for Massive, so
      Massive is deferred to its own issue with its research, as Twelve
      Data is. Before building a held vendor, read the terms of the plan
      behind the maintainer's key and confirm with the maintainer that
      it permits testing an open-source integration; stop for them if it
      does not.
    </requirement>

    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Permission close-out (added by Step 10, which ran on
      2026-12-21): the follow-ups of 2026-12-13 to the IMF (#311),
      the Cleveland Fed (#314) and CFA Institute (#315) had no
      answer on 2026-12-20; the Atlanta Fed (#313) granted its
      uses on 2026-12-14, and `gdpnow` stays library-only until
      its own reclassification pull request merges. If today is
      before 2027-01-12, do nothing here but copy this requirement,
      unchanged apart from its "added by" line, into the next
      Phase 6 step's task block in this step's pull request. On or
      after 2027-01-12: read the maintainer's mail first
      (`python -I C:\Users\Admin\.pyeconomics-mail\mail.py read
      <file> --full-after 2026-12-14`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is
      its own reclassification pull request, ADR-0005 rule 7);
      close each issue still unanswered as "no answer" (each
      issue's own rule), with a dated line in `permissions.md`.
      The source stays library-only.
    </requirement>

    <requirement>
      Carried Alpaca provider (added by Step 10, which ran on
      2026-12-21): Alpaca's 30-day advance written notice went by
      email on 2026-12-02 (UTC), so 30 days elapse on 2027-01-01
      (Alpaca Support replied 2026-12-02 that a library each user
      runs with their own credentials for personal analysis fits
      personal, non-commercial use; a multi-user or public app
      needs written approval). If this step runs on or after
      2027-01-01, include `alpaca` here (`https://data.alpaca.markets`,
      `/v2` US stock bars and `/v1beta3` crypto bars; two-part
      header credentials `APCA-API-KEY-ID` and `APCA-API-SECRET-KEY`
      via `Authentication.in_parts`; Basic 200/min, Algo Trader Plus
      10,000/min; `X-RateLimit-Limit`, `-Remaining` and `-Reset`;
      no referral link because Alpaca Securities LLC is FINRA CRD
      288202; synthetic cassettes, notices, docs and owner smoke);
      otherwise carry this requirement into Step 14's task block.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: confirm for
      each vendor the plan ADR-0014 recorded as permitting their
      testing, and store each key with
      `pyeconomics keys set <provider>` (every part), never in
      chat; confirm the date Alpaca's notice was sent (Alpaca
      merges in this step only if 30 days have passed, otherwise
      it moves to Step 11's kickoff, or Step 14's); approve the
      merge. Record which plans were used, never a value, in the
      PR.
    </requirement>

    <requirement>
      For each vendor, re-read its terms, pricing, rate-limit and
      authentication pages and record them in the provider: class
      (`byok` unless the terms say otherwise, which stops the step
      for the maintainer), `llm_use` by ADR-0014 decision 2
      (never `allowed`; Tiingo's is `unclear`, because its section
      1.7(b) permits tool calls to a model at an approved inference
      provider), cache policy from the storage clause and each
      plan's own storage and model rules (Tiingo's Starter plan
      forbids storage and feeding a model, sections 1.6(a) and
      1.7(c)), `usage_opt_in` for Tiingo, attribution and
      notice where the terms require one, `never_paid` where
      commercial use is barred, `automated_collection` from the
      terms, plans (the free tier first, then the cheapest paid
      plan, with their limits), aliases, hosts and the
      authentication slot. A term that cannot be read is recorded
      as TBD in the provider's docstring and the PR, and the
      provider ships only if its class is certain.
    </requirement>

    <requirement>
      Each provider: a `Query` subclass where tickers or pairs
      need it; `build_requests` and `parse` (the `DataProvider`
      hooks; this spec earlier wrote `build_fetch`/`parse_fetch`)
      for daily bars as a table (open, high, low, close, volume,
      an adjusted close with the vendor's adjustment basis in the
      frame's notes) and for FX and crypto daily series, with
      units declared (currency per share, count);
      `build_search`/`parse_search` where the vendor has symbol
      search; error classification (bad key, unknown symbol,
      plan-gated endpoint as `CredentialError`, problem slug
      `credential-unavailable` — this spec earlier wrote
      `credential-refused` — with a message naming the plan, 429
      with `Retry-After`); the body kinds Step 4 added; `cases`
      covering success, not found, invalid key, a plan-gated call,
      `simulate=429`, `simulate=503`, an empty window and each
      body-kind mismatch.
    </requirement>

    <requirement>
      Cassettes: the agent runs `uv run --no-config python
      scripts/record_cassettes.py <provider>` with the
      maintainer's keys in the keyring (it writes synthetic values
      and prints none), checks each file is marked synthetic and
      holds no observed number or free text, and commits them;
      `scripts/byok_smoke.py <provider>` passes for each, its
      summary lines in the PR.
    </requirement>

    <requirement>
      Registration and records: entry points in `pyproject.toml`;
      `PURE_MODULES` in the layering test; rows in
      `tests/providers/test_notices.py` and
      `test_export_notices.py`; `docs/data/keys.md`'s table (every
      part and alias); the generated reference pages;
      `docs/public-api.md` (the new ids, their variables) with the
      fingerprint in `CHANGELOG.md`; a changelog entry. Narrow
      Phase 3 check 30 as the Cross-phase verification rule says,
      with its addendum line.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001).
    </requirement>
  </requirements>
</task>
```

### Step 10 acceptance criteria

- `tiingo`, `massive` and `alpaca` (or the subset ADR-0014 admits, Alpaca after
  its notice period) register, pass `pyeconomics.data.registry.validate()` and
  the shared contract suite over synthetic cassettes, and appear in
  `data sources`, the keys guide and their generated pages; Twelve Data's
  deferral issue is open.
- Each records its terms, class, `llm_use`, cache policy, plans (with their
  storage rules) and aliases as read at this step, with dates; Tiingo's free
  plan stores nothing even under `cache_licensed`, and its usage is counted only
  after the user opts in; plan-gated calls and rate limits map to the taxonomy.
- Each passed the maintainer's owner smoke, recorded as pass or fail only; no
  cassette holds an observed number, free text or credential.
- Phase 3 check 30 is narrowed with its addendum line, and every earlier phase's
  `--fast` stays green.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded, and through the edge with the Access service token, a series
  request naming each provider this step shipped answers 403 `licence-refused`
  before any request, while `/version` reports the merge commit's SHA.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — LeakCheck covers every provider's keys, the cassette
  scan finds no credential, and no live answer reached the agent's session.

## Step 11 — Fundamentals and Dataset Vendors ✅

**Status:** Complete — PR #511 (2026-12-22)

> **Goal:** Add the rest of batch 1 (ROADMAP §4 6.3; ADR-0014 decisions 1 and
> 2), each a `byok` `DataProvider` over HTTPS on Step 8's framework with no
> vendor client: `fmp` (Financial Modeling Prep: company statements and prices),
> `eodhd` (EODHD: global end-of-day prices, fundamentals, dividends and splits),
> `finnhub` (prices, reported financials and estimates), `alpha_vantage`
> (equities, FX, crypto and fundamentals) and `nasdaq_data_link` (Nasdaq Data
> Link's tables, Sharadar and other datasets on the user's subscriptions).
> Statements answer as tables indexed by fiscal period end, one column per line
> item under the vendor's own names, with the period basis (annual or quarterly,
> as reported or restated) in the frame's notes; prices answer as Step 10's
> daily tables do; a dataset table answers as the vendor's columns. Each records
> its terms as read here, its credential parts and aliases, its plans, its hosts
> and its errors, and carries synthetic cassettes, notices rows, docs and the
> maintainer's owner smoke. Normalizing line items across vendors, and joining
> any of them to a catalog concept, is Step 15's decision under the
> identical-definition rule, not this step's. Parent: ROADMAP §4 6.3; §5 "Data
> licensing policy"; ADR-0011 decisions 7 to 10 and 17; ADR-0014 decisions 1 to
> 9.

**Branch:** `feature/phase06-step11-vendors-fundamentals`

**Deploys:** staging — the merge's `deploy-staging.yml` run deploys an API that
registers the providers this step ships (`eodhd` and `nasdaq_data_link`) and
refuses them; users get them with the next release.

|               |          | Cost              | Balanced          | Quality           |
| ------------- | -------- | ----------------- | ----------------- | ----------------- |
| **Pick**      | Model    | **GPT-6.3 Astra** | **GPT-6.3 Astra** | **GPT-6.3 Astra** |
|               | Platform | Codex             | Codex             | Codex             |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈169.9            | ≈172.3            | ≈173.5            |
|               | Price    | $8.57/1M          | $9.29/1M          | $10.44/1M         |
| **Runner‑up** | Model    | **Sonnet 5.5**    | **Opus 5.5**      | **Fable 5.2**     |
|               | Platform | Claude Code       | Claude Code       | Claude Code       |
|               | Level    | XHigh             | XHigh             | XHigh             |
|               | ECI      | ≈164.8            | ≈167              | ≈171.3            |
|               | Price    | $3.72/1M          | $8.29/1M          | $17.81/1M         |
| **Backup**    | Model    | **Gemini Carbon** | **Gemini Neon**   | **Gemini Neon**   |
|               | Platform | Antigravity       | Antigravity       | Antigravity       |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈166.7            | ≈169.3            | 170.5             |
|               | Price    | $4.67/1M          | $10.29/1M         | $20.14/1M         |

Ranked for coding, high complexity. Price: list $ per 1M tokens (3 in : 1 out),
the output part scaled by the tokens the model writes at that level. ≈ estimated
from the model's measured levels or its previous version's.

> Ran 2026-12-22: Quality Runner-up — Fable 5.2 · XHigh.

**Conversation:** New

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.136): Cost Pick was GPT-6.2
> Sol · High; Balanced Pick was Opus 5.5 · High; Quality Pick was Opus 5.5 ·
> XHigh; Balanced Runner-up was GPT-6.3 Astra; Quality Runner-up was Gemini
> Neon; Cost Backup was Gemini Neon; Quality Backup was GPT-6.3 Astra.

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.135): Cost Pick was Gemini
> 4 Carbon · Low; Balanced Pick was Gemini 4 Argon · High; Cost Runner-up was
> GPT-6.2 Sol; Balanced Runner-up was Opus 5.5; Quality Runner-up was Gemini 4
> Argon; Cost Backup was Sonnet 5.5; Balanced Backup was GPT-6.2 Sol; Quality
> Backup was GPT-6.2 Sol.

**Model rationale:** Coding is PRIMARY and knowledge SECONDARY: five providers
on the framework Step 10 exercised, with statement tables whose shapes differ by
vendor and terms that each need reading. Complexity is High for the same reason
as Step 10 — a licence class decides where data may flow — and because
statements carry period bases that must be recorded rather than guessed; it is
not novel. On the step alone, the Balanced Pick fits best: GPT-6.3 Astra on
Codex at Intelligence High. The Cost Pick (GPT-6.3 Astra at Low) risks a misread
term or a mislabelled period, and the Quality Pick (GPT-6.3 Astra at XHigh) adds
depth that Step 10's pattern and the per-provider checklist already supply. New
conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step11-vendors-fundamentals`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 11 is
       complete. You can now move
       on to Step 12." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 12.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - Keys as in Step 10: header placement where the vendor accepts
      it, query placement scrubbed everywhere else, LeakCheck with
      `canary()` keys for all five, no credential in any cassette.
    - Licensed data as in Step 10: synthetic cassettes with no
      observed number or free text (company names and descriptions
      replaced), the owner smoke printing only outcomes and
      shapes, nothing live in the agent's session.
    - Nasdaq Data Link's terms bar software-as-a-service use and
      incorporation in a database: its cache policy is
      `forbidden`, its notice and guide say the data stays on the
      subscriber's machine, and hosted mode refuses it like every
      `byok` source.
    - Alpha Vantage answers a limit with HTTP 200 and an
      `Information` or `Note` member that may repeat the request's
      key: the provider maps it to `upstream-rate-limited` without
      quoting the body, and the recorder's scrub of registered
      secrets covers response bodies, under a test with a planted
      key echoed in a body.
  </security>

  <context>
    pyeconomics. Phase 6. Step 11: the fundamentals and dataset
    vendors.

    Current state (post-Phase-6 Step 10):

    - `tiingo` is on `main` as a `byok` provider, with synthetic
      cassettes, notices rows, docs and owner-smoke records; Phase 3
      check 30 is narrowed. `massive` (#495) and `twelve_data` (#496)
      are deferred under ADR-0014 decision 1. `alpaca` is carried from
      Step 10 because its 30-day advance written notice (sent
      2026-12-02 UTC) elapses on 2027-01-01.
    - SEC EDGAR (`sec_edgar`) is the hosted-safe originator of US
      company facts (`records` and frames); the catalog has no
      company-fundamentals concept that a vendor could join yet.
    - Vendor facts read 2026-11-30 (re-check each at kickoff, and
      cite the date in the provider). ADR-0014's re-read of
      2026-12-01 confirmed EODHD's, Finnhub's and Alpha Vantage's
      (Alpha Vantage publishes no way to apply for its open-source
      offer) but could not read two: FMP's site answers 403 to
      automated reads (its newest archived terms are of
      2023-08-01), and Nasdaq Data Link's terms page answers 404.
      Read both before writing their providers: if the agent cannot,
      ask the maintainer to save each page as a PDF and fetch it
      with paperlock's `route.ps1 -Fetch` (a vendor's terms hold no
      client data); never guess a term. Nasdaq's own client sends
      the key in an `x-api-token` header and reads
      `NASDAQ_DATA_LINK_API_KEY`, the alias to declare.
      - Financial Modeling Prep:
        `https://financialmodelingprep.com/stable/`, header
        `apikey: <key>` (or `?apikey=`). Basic, free: 250 calls a
        day, 5 years, end of day, 500 MB a month, many endpoints
        limited to about 87 symbols; Starter: $29 billed monthly
        ($19 billed yearly), 300 calls a minute. Terms of
        2026-11-17: personal, non-business and non-commercial use;
        no caching "with the effect of creating" a standalone copy
        that substitutes for access, and copies deleted at
        termination; keys usable with "an Official FMP
        Integration" (FMP's own list); its AI Use Policy allows
        personal use with AI assistants, bars training, bars
        giving data to an AI provider that may train on it unless
        that is turned off, and bars relaying a key to any
        third-party AI platform or system. HTTP 429, no quota
        headers. It runs an affiliate programme (recurring
        commissions).
      - EODHD: `https://eodhd.com/api/`, `?api_token=` only. Free:
        20 calls a day, 1 year; EOD Historical, $19.99: 100,000
        calls a day, 1,000 a minute; commercial internal use $399.
        Terms (undated): non-professional users may store and
        analyze data for private, non-commercial purposes; no
        sharing access, redistribution or display; no AI or
        attribution clause. Every answer carries
        `X-RateLimit-Limit` and `X-RateLimit-Remaining`; HTTP 429
        with `Retry-After` per minute; HTTP 402 when the day's
        calls run out; `/api/user` reports usage at no cost. It
        runs an affiliate programme (15%).
      - Finnhub: `https://finnhub.io/api/v1`, header
        `X-Finnhub-Token` (or `?token=`). Free: 60 calls a minute
        (US); market data from $49.99 billed quarterly (150 a
        minute); every plan "Personal Use". Terms (undated):
        personal plans are not for any business without written
        approval, nor for registered securities professionals;
        data deleted when a subscription ends; no redistribution
        of data or derived results without approval; no AI or
        attribution clause. HTTP 429, and 30 calls a second on
        every plan.
      - Alpha Vantage: `https://www.alphavantage.co/query`,
        `?apikey=` only (no header). Free: 25 requests a day;
        $49.99 for 75 a minute; its support page offers "unlimited
        API requests for verified open-source or educational
        projects". Terms (2026-08-27): personal, non-commercial
        use, with an affiliation to an adviser or broker-dealer
        counting as commercial; no storage, AI or attribution
        clause; open-source wrappers allowed if they preserve
        response content; the economic-indicator and commodity
        endpoints "use the FRED® API" under FRED's terms. Limits
        are undocumented; users report HTTP 200 with an
        `Information` or `Note` member, which newer notices fill
        with the request's key.
      - Nasdaq Data Link: `https://data.nasdaq.com/api/v3/`,
        `?api_key=` (Nasdaq's own client sends an `x-api-token`
        header). Terms (undated): internal business use; may
        receive, use, process and store; no use in
        "software-as-a-service, cloud or other technology
        service"; no redistribution, including incorporation in a
        database; deletion on termination; no AI clause. Limits
        unverified (old docs: 300 per 10 seconds, 2,000 per 10
        minutes, 50,000 a day with a key); the free datasets and
        Sharadar's price on Data Link were not readable
        (Sharadar's own store: $19 to $69 a month).

    Files to read (every file before drafting):
    - `AGENTS.md` (Data layer and Premium data rules);
      `docs/adr/0014-premium-data.md` (decisions 1 to 9).
    - Step 10's providers and tests (the pattern to follow),
      `src/pyeconomics/data/providers/sec_edgar.py` (statements
      and periods), `src/pyeconomics/data/types.py` (tables,
      notes, units).
    - `tests/providers/provider_contract.py`, `test_notices.py`,
      `test_export_notices.py`; `scripts/record_cassettes.py`;
      `scripts/byok_smoke.py`.
  </context>

  <goal>
    Financial Modeling Prep, EODHD, Finnhub, Alpha Vantage and
    Nasdaq Data Link work on a user's own keys on every local
    surface, with statements labelled by period and basis, refused
    by hosted mode, proven by the contract suite and the owner
    smoke.
  </goal>

  <requirements>
    <requirement>
      Keys at Step 2's kickoff (ADR-0014, "More information"): held for
      EODHD, Financial Modeling Prep and Nasdaq Data Link; not held for
      Finnhub and Alpha Vantage, so each is deferred to its own issue
      with its research. Before building a held vendor, read the terms
      of the plan behind the maintainer's key and confirm with the
      maintainer that it permits testing an open-source integration;
      stop for them if it does not.
    </requirement>

    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Permission close-out (added by Step 10, which ran on
      2026-12-21): the follow-ups of 2026-12-13 to the IMF (#311),
      the Cleveland Fed (#314) and CFA Institute (#315) had no
      answer on 2026-12-20; the Atlanta Fed (#313) granted its
      uses on 2026-12-14, and `gdpnow` stays library-only until
      its own reclassification pull request merges. If today is
      before 2027-01-12, do nothing here but copy this requirement,
      unchanged apart from its "added by" line, into the next
      Phase 6 step's task block in this step's pull request. On or
      after 2027-01-12: read the maintainer's mail first
      (`python -I C:\Users\Admin\.pyeconomics-mail\mail.py read
      <file> --full-after 2026-12-14`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is
      its own reclassification pull request, ADR-0005 rule 7);
      close each issue still unanswered as "no answer" (each
      issue's own rule), with a dated line in `permissions.md`.
      The source stays library-only.
    </requirement>

    <requirement>
      Carried Alpaca provider (added by Step 10, which ran on
      2026-12-21): Alpaca's 30-day advance written notice went by
      email on 2026-12-02 (UTC), so 30 days elapse on 2027-01-01
      (Alpaca Support replied 2026-12-02 that a library each user
      runs with their own credentials for personal analysis fits
      personal, non-commercial use; a multi-user or public app
      needs written approval). If this step runs on or after
      2027-01-01, include `alpaca` here (`https://data.alpaca.markets`,
      `/v2` US stock bars and `/v1beta3` crypto bars; two-part
      header credentials `APCA-API-KEY-ID` and `APCA-API-SECRET-KEY`
      via `Authentication.in_parts`; Basic 200/min, Algo Trader Plus
      10,000/min; `X-RateLimit-Limit`, `-Remaining` and `-Reset`;
      no referral link because Alpaca Securities LLC is FINRA CRD
      288202; synthetic cassettes, notices, docs and owner smoke);
      otherwise carry this requirement into Step 14's task block.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: confirm for
      each vendor the plan ADR-0014 recorded as permitting their
      testing (Alpha Vantage's open-source access among the
      options), store each key with
      `pyeconomics keys set <provider>`, take Alpaca from Step 10
      if its notice period ended after Step 10 ran, and approve the
      merge.
    </requirement>

    <requirement>
      For each vendor, re-read its terms, pricing, rate-limit and
      authentication pages and record them in the provider exactly
      as Step 10 does (class, `llm_use`, cache policy, attribution,
      notice, `never_paid`, `automated_collection`, plans,
      aliases, hosts, the authentication slot); a provider whose
      class is not certain does not ship.
    </requirement>

    <requirement>
      Vendor specifics: FMP caches only under `cache_licensed`
      with a time to live of at most a day, so no copy substitutes
      for continued access; EODHD's HTTP 402 maps to
      `upstream-rate-limited` naming the day's limit; Alpha
      Vantage's economic-indicator and commodity endpoints are
      left out (they carry FRED's terms, and pyeconomics reaches
      FRED directly), recorded in its docstring; Nasdaq Data
      Link's cache policy is `forbidden`. Each provider:
      statements as tables indexed by fiscal period end with the
      vendor's line-item names, the period (annual or quarterly)
      and basis (as reported or restated) in the frame's notes,
      and the reporting currency as the unit; prices as Step 10's
      tables; dividends and splits where the vendor gives them, as
      tables; estimates (Finnhub) as a table by period with the
      estimate's date; Nasdaq Data Link's tables API answering the
      requested table's columns with its filters as query options;
      search where offered; error classification including
      plan-gated endpoints; `cases` as Step 10's, plus a statement
      and a dataset table.
    </requirement>

    <requirement>
      Cassettes and smoke: recorded synthetic by the agent with
      the maintainer's keys, checked and committed;
      `scripts/byok_smoke.py` passes for each, its summary lines
      in the PR.
    </requirement>

    <requirement>
      Registration and records as in Step 10: entry points,
      `PURE_MODULES`, notices rows, `docs/data/keys.md`, generated
      pages, `docs/public-api.md` with the fingerprint in
      `CHANGELOG.md`, a changelog entry.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001).
    </requirement>
  </requirements>
</task>
```

### Step 11 acceptance criteria

- `eodhd` and `nasdaq_data_link`, the vendors this step ships, register, pass
  the registry's validation and the shared contract suite over synthetic
  cassettes, and appear in `data sources`, the keys guide and their generated
  pages. Each other vendor is deferred to its own issue under this task's own
  rules (edited 2026-12-22, when the step ran): `fmp` to #509, because its
  terms effective 2026-11-17 class developing or testing a product made
  available to others as Commercial Use; `finnhub` to #503 and `alpha_vantage`
  to #504, because no key is held.
- Statements carry their period, basis and currency; each provider records its
  terms, class, `llm_use`, cache policy, plans and aliases with dates.
- Each passed the maintainer's owner smoke, recorded as pass or fail only; no
  cassette holds an observed number, free text or credential.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded, and through the edge with the Access service token, a series
  request naming each provider this step shipped answers 403 `licence-refused`
  before any request, while `/version` reports the merge commit's SHA.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — LeakCheck covers every provider's keys, the cassette
  scan finds no credential, and no live answer reached the agent's session.

## Step 12 — Bloomberg Provider: Session, Requests and Budget

**Status:** Deferred — ADR-0014 decision 1, issue #444 (2026-12-01)

> **Goal:** Add the `bloomberg` provider over the Desktop API (ROADMAP §4 6.2;
> ADR-0014 decisions 10 to 13 and 15), turning the Phase 3 spike into the real
> thing. `src/pyeconomics/data/transport/bloomberg.py` defines the
> `BloombergTransport` protocol and its two backends, each importing its client
> only inside a function: `blpapi` when it imports, else xbbg, else a
> `missing-extra` problem naming both install paths. The session is
> `localhost:8194`, a constant; a refused connection fails fast with a problem
> saying no Terminal answers on this machine. The provider is `premium-local`,
> `forbidden` for language models, Windows-only
> (`platforms=(Platform.WINDOWS,)`), never paid, cached only under
> `cache_licensed`, and carries Bloomberg's trademark and non-affiliation notice
> on every frame. It answers historical data through `fetch` as date-indexed
> series; reference data — single and bulk fields, with overrides — through
> `records`, with new record types; and field search and field info through
> `search` and `describe`. Before every request it counts hits (securities times
> fields) and new unique securities against the daily and monthly budgets in the
> usage ledger, de-duplicates and batches within the API's request sizes,
> refuses an over-budget request with `quota-exceeded` unless inside
> `quota.override()`, and never retries a `LIMIT` error. `[bloomberg]` carries
> xbbg and never `blpapi`. The spike's fake session drives the provider's tests,
> xbbg's mock engine tests its adapter, and a separate `bloomberg-sdk` CI job
> tests the `blpapi` adapter with `blpapi.test`. The maintainer runs
> `scripts/bloomberg_smoke.py` on a Terminal machine, which reports reference
> and historical requests as pass or fail with counts and types only. Parent:
> ROADMAP §4 6.2; §5 "Data licensing policy" (`premium-local`); ADR-0002;
> ADR-0005; ADR-0011 decisions 9 and 17; ADR-0014 decisions 10 to 13 and 15.

**Branch:** `feature/phase06-step12-bloomberg-session`

**Deploys:** staging — the merge's `deploy-staging.yml` run deploys an API that
registers the provider and refuses it; the provider reaches users with the next
release.

|               |          | Cost              | Balanced          | Quality           |
| ------------- | -------- | ----------------- | ----------------- | ----------------- |
| **Pick**      | Model    | **GPT-6.3 Astra** | **GPT-6.3 Astra** | **GPT-6.3 Astra** |
|               | Platform | Codex             | Codex             | Codex             |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈169.9            | ≈172.3            | ≈173.5            |
|               | Price    | $8.57/1M          | $9.29/1M          | $10.44/1M         |
| **Runner‑up** | Model    | **Fable 5.2**     | **Fable 5.2**     | **Fable 5.2**     |
|               | Platform | Claude Code       | Claude Code       | Claude Code       |
|               | Level    | Medium            | High              | XHigh             |
|               | ECI      | ≈168.9            | ≈170.1            | ≈171.3            |
|               | Price    | $13.24/1M         | $14.20/1M         | $17.81/1M         |
| **Backup**    | Model    | **Gemini Neon**   | **Gemini Neon**   | **Gemini Neon**   |
|               | Platform | Antigravity       | Antigravity       | Antigravity       |
|               | Level    | Medium            | High              | XHigh             |
|               | ECI      | ≈168.1            | ≈169.3            | 170.5             |
|               | Price    | $9.08/1M          | $10.29/1M         | $20.14/1M         |

Ranked for coding, high complexity, novel. Price: list $ per 1M tokens (3 in : 1
out), the output part scaled by the tokens the model writes at that level. ≈
estimated from the model's measured levels or its previous version's.

**Conversation:** New

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.136): Cost Pick was Opus
> 5.5 · Medium; Balanced Pick was Opus 5.5 · High; Quality Pick was Opus 5.5 ·
> XHigh; Cost Runner-up was Gemini Neon; Balanced Runner-up was Gemini Neon;
> Quality Runner-up was Gemini Neon; Cost Backup was GPT-6.3 Astra; Balanced
> Backup was GPT-6.3 Astra; Quality Backup was GPT-6.3 Astra.

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.135): Cost Pick was Gemini
> 4 Argon · High; Cost Runner-up was Opus 5.5; Balanced Runner-up was Gemini 4
> Argon; Quality Runner-up was Gemini 4 Argon; Cost Backup was GPT-6.2 Sol;
> Balanced Backup was GPT-6.2 Sol; Quality Backup was GPT-6.2 Sol.

**Model rationale:** Coding is PRIMARY and knowledge SECONDARY: a session
provider with two backends behind one protocol, record types, a hit budget on
the usage ledger, three test harnesses (a fake session, xbbg's mock engine,
`blpapi.test` in its own job) and an owner smoke that must print no value.
Complexity is High and the work is novel: no Terminal is available to CI or to
the agent, so every behaviour is built against a documented protocol and proven
by harnesses that stand in for it, and Bloomberg's limits are a hard external
constraint with real consequences for the user. On the step alone, the Balanced
Pick fits best: GPT-6.3 Astra on Codex at Intelligence High, strong at designing
against a protocol it cannot run. The Cost Pick (GPT-6.3 Astra at Low) trades
some of that care for price, and the Quality Pick (GPT-6.3 Astra at XHigh) adds
depth the spike and the official examples already supply. New conversation per
phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step12-bloomberg-session`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 12 is
       complete. You can now move
       on to Step 13." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 13.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - Bloomberg data reaches no agent session (the Licensed-data
      rule): the agent never runs a live request; the maintainer
      runs the smoke and the recorder on the Terminal machine, and
      both print only case names, pass or fail, counts, field
      names, value types and problem slugs, under a test over the
      fake session with planted values.
    - The session's host and port are constants: no setting,
      variable or argument changes them, a test proves a
      configured value is refused, and nothing opens 8194 to
      another host.
    - `blpapi` is imported only inside a function in
      `data/transport/bloomberg.py`, never at module level, and
      named in no published metadata, `pyproject.toml`, `uv.lock`
      or tracked file beyond the docs' install commands and the
      `bloomberg-sdk` job's pinned constraints; the job installs
      it pinned by version and SHA-256 from Bloomberg's index,
      with harden-runner allowing only that index's hosts.
    - Hosted mode refuses the provider before any session opens;
      the derived banned list holds `blpapi` and xbbg; the cache
      stores its frames only under `cache_licensed`.
  </security>

  <context>
    pyeconomics. Phase 6. Step 12: the Bloomberg provider's
    session, requests and budget.

    Current state (post-Phase-6 Step 11):

    - `tests/providers/test_bloomberg_spike.py` runs a
      premium-local, Windows-only provider with a hit budget over
      a fake session (`access=Access.SESSION`, no hosts, an
      `exchange()` override, a `*.localhost` request host, a
      `Query` subclass that admits tickers with spaces, session
      failures reported as the statuses the taxonomy maps);
      `docs/data/writing-a-provider.md` "Sources that are not
      HTTP" records it. Step 8 added the usage ledger,
      `quota-exceeded`, `quota.override()`, `cache_licensed`, the
      terms notice and the derived banned list.
    - Facts read 2026-11-30 (re-check at kickoff): `blpapi`
      3.26.10.1 (2026-11-10) is absent from PyPI and served by
      `https://blpapi.bloomberg.com/repository/releases/python/simple/`
      (now through Cloudsmith) and by conda-forge (with
      `libblpapi`); its wheels are `py3-none` for win_amd64,
      win32, macosx_11_0_arm64 and manylinux2014_x86_64, bundle
      the C++ runtime, declare
      `License :: Other/Proprietary License` (copies allowed,
      modification forbidden), and carry a small helper built for
      one CPython. `blpapi.test` (present in 3.26.10.1; the
      version that added it is TBD) offers
      `createEvent`, `appendMessage` (a `MessageFormatter`),
      `deserializeService`, `serializeService`, `createTopic` and
      `getAdminMessageDefinition`; the sdist's
      `examples/unittests/` shows their use. ADR-0014's re-read of
      2026-12-01 gives the SHA-256 of the win_amd64 and
      manylinux2014_x86_64 wheels for the `bloomberg-sdk` job's pin
      (ADR-0014 [S18]). xbbg 1.8.1
      (2026-11-04, Apache-2.0, `github.com/underloam/xbbg`) has
      wheels for cp311 to cp315 (and free-threaded 3.14t and
      3.15t) on Windows x86-64, Linux x86-64 and macOS universal2,
      needs only Bloomberg's runtime library (not `blpapi`),
      connects to `localhost:8194` by default and ships
      `xbbg.testing` (`create_mock_response`, `mock_engine`). It
      provisions a runtime into its own cache only when a source is
      configured (`XBBG_SDK_SOURCE`, `provision_sdk`), which
      pyeconomics never does, and writes field-cache snapshots to
      disk, which the provider turns off (ADR-0014 decisions 8 and
      15).
    - The Desktop API (Bloomberg's Core Developer Guide):
      `//blp/refdata` (ReferenceDataRequest,
      HistoricalDataRequest, IntradayBarRequest,
      IntradayTickRequest), `//blp/apiflds` (FieldInfoRequest,
      FieldSearchRequest, CategorizedFieldSearchRequest,
      FieldListRequest), `//blp/instruments` (Step 13); at most
      400 fields per reference request and 25 per historical
      request; hits are securities times fields per request; a
      limit answers a `ResponseError` of category `LIMIT`
      (`DAILY_LIMIT_REACHED`, `MONTHLY_LIMIT_REACHED`). Intraday
      requests are deferred (ADR-0014 decision 11).
    - Bloomberg's trial terms (the full Terminal agreement is not
      public): internal business purposes only, no storing for
      access by another computer, no use in a non-user,
      non-display application, no redistribution. Bloomberg's
      Trademark Notice lists BLOOMBERG, BLOOMBERG ANYWHERE and
      BLOOMBERG TERMINAL among its marks.

    Files to read (every file before drafting):
    - `AGENTS.md` (Data layer and Premium data rules);
      `docs/adr/0014-premium-data.md` (decisions 10 to 13 and 15);
      ADR-0002; ADR-0005.
    - `tests/providers/test_bloomberg_spike.py`,
      `docs/data/writing-a-provider.md`,
      `src/pyeconomics/data/providers/base.py`,
      `src/pyeconomics/data/records.py`,
      `src/pyeconomics/data/usage/`,
      `src/pyeconomics/data/transport/` (the session modules
      `sdmx.py` and `yahoo.py` as precedents),
      `tests/data/test_layering.py`.
    - `scripts/verify-phase03.sh` (check 19) and the end of
      `docs/roadmap/phase03-roadmap.md`.
    - ci.yml (the jobs, the aggregate, harden-runner's egress
      lists), `tests/server/test_container.py`.
  </context>

  <goal>
    On a Terminal machine, `pip install "pyeconomics[bloomberg]"`
    (or `blpapi` from Bloomberg) gives a provider that reads
    historical and reference data and Bloomberg's field catalogue
    within the user's budget; everywhere else it refuses clearly;
    and nothing it reads can reach an agent session, the
    repository or a pyeconomics host.
  </goal>

  <requirements>
    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: approve the
      merge and the new `bloomberg-sdk` job; on the Terminal
      machine, install the environment the step prints
      (pyeconomics from this branch with `[bloomberg]`, and
      `blpapi` from Bloomberg's index named on the command line
      only) and run `scripts/bloomberg_smoke.py` when the step
      asks, reporting its summary lines; confirm the default
      budgets ADR-0014 recorded. Record what was run, never a
      value, in the PR.
    </requirement>

    <requirement>
      The transport (`data/transport/bloomberg.py`, on
      `IO_MODULES`): `BloombergTransport` (open, send a request to
      a service, iterate its events within a timeout, close);
      `BlpapiSession` and `XbbgSession`, each importing its client
      inside its functions; `XbbgSession` configures xbbg with no
      persistent field cache, sets no `XBBG_SDK_SOURCE` and calls
      no `provision_sdk`, and a test proves both (ADR-0014
      decisions 8 and 15); host `localhost` and port 8194 as
      module constants; a refused or timed-out connection raises
      `TransportError` whose problem says no Terminal answers on
      this machine; a `LIMIT` response maps to
      `QuotaExceededError` without a retry; an unknown security
      maps to `SeriesNotFoundError`. Narrow Phase 3 check 19 as
      the Cross-phase verification rule says, with the addendum
      line in `docs/roadmap/phase03-roadmap.md`.
    </requirement>

    <requirement>
      The provider (`data/providers/bloomberg.py`, on
      `PURE_MODULES`): `ProviderInfo` with id `bloomberg`,
      `access=Access.SESSION`, no hosts,
      `platforms=(Platform.WINDOWS,)`, `extra="bloomberg"`, terms
      (class `premium-local`, Bloomberg's terms page as the URL
      the step can read and cite, the date read, an attribution, a
      notice carrying Bloomberg's trademark line and "pyeconomics
      is not affiliated with, endorsed by or sponsored by
      Bloomberg Finance L.P.", `llm_use` `forbidden`, cache
      `allowed` so `cache_licensed` governs), `never_paid=True`,
      capabilities `fetch`, `records`, `search`, `describe`; a
      `Query` subclass admitting securities with spaces and
      Bloomberg's yellow keys; historical requests with fields,
      periodicity, overrides and the date window; reference
      requests (single and bulk fields, overrides) answering new
      record types in `data/records.py`; field search and field
      info. Its plans are the budgets of decision 12.
    </requirement>

    <requirement>
      The budget: before each request, count its hits and its
      securities not yet seen this month, check both against the
      ledger's daily and monthly budgets (the `[plans] bloomberg`
      entry or its defaults), de-duplicate securities and fields,
      split into requests within 400 reference fields or 25
      historical fields, and refuse an over-budget request unless
      inside `quota.override()`; record the counts after each
      answered request. Tests over the fake session: an exact
      count, a refusal, an override, a `LIMIT` answer not retried,
      two processes sharing the ledger.
    </requirement>

    <requirement>
      Tests and CI: the provider's suite over the spike's fake
      session (moved into `tests/providers/bloomberg/`); xbbg's
      adapter over `xbbg.testing` in the main suite (xbbg joins
      the `test` group; the licence check covers its closure); the
      `blpapi` adapter over `blpapi.test` under a `blpapi` marker,
      run only by a new `bloomberg-sdk` job in ci.yml (Ubuntu and
      Windows, Python versions the wheels serve, `blpapi` pinned
      by version and SHA-256 in
      `scripts/bloomberg/constraints.txt`, harden-runner allowing
      Bloomberg's index hosts), outside the `test` aggregate, with
      a weekly schedule that opens an issue on failure; tests
      write their own minimal service schemas and commit no
      Bloomberg schema text. Synthetic cassettes for the contract
      suite come from the fake session, marked synthetic.
    </requirement>

    <requirement>
      Owner tools: `scripts/bloomberg_smoke.py` (needs
      `PYECONOMICS_BBG_LIVE=1` and a Terminal; runs one historical
      and one reference request on public index securities and one
      field search, each within a tiny budget, and prints pass or
      fail, counts, field names and value types only);
      `scripts/bloomberg_record.py` writing raw recordings only to
      a git-ignored folder on the Terminal machine, and
      `scripts/bloomberg_scrub.py` turning a recording into a
      synthetic cassette with every value replaced; a test runs
      all three over the fake session with planted values and
      finds none in their output or cassettes.
    </requirement>

    <requirement>
      Packaging and docs: `[bloomberg] = ["xbbg>=1.8"]` (outside
      `[all]`, per ADR-0002), published metadata naming no index
      (a test reads the built wheel's and sdist's metadata and
      `pyproject.toml`); the generated reference page;
      `docs/data/writing-a-provider.md` pointing to the real
      provider; `docs/public-api.md` (the provider id, the extra,
      the record types, the setting names) with the fingerprint in
      `CHANGELOG.md`; a changelog entry.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001); YAML starts with `# <path>`.
    </requirement>
  </requirements>
</task>
```

### Step 12 acceptance criteria

- The `bloomberg` provider answers historical data, reference data (single and
  bulk fields, with overrides), field search and field info over the fake
  session, under the contract suite with synthetic cassettes.
- It runs only on Windows, only in local mode, refuses an over-budget request
  with `quota-exceeded` unless overridden, never retries a `LIMIT` error, and
  fails fast with no Terminal, under tests.
- Its host and port cannot be configured; `blpapi` is imported only inside the
  transport's functions (Phase 3 check 19 narrowed, with its addendum); no
  published metadata names `blpapi` or Bloomberg's index; `[bloomberg]` installs
  xbbg.
- The xbbg adapter passes in the main suite and the `blpapi` adapter in the
  `bloomberg-sdk` job, whose weekly run opens an issue on failure.
- The maintainer's smoke on a Terminal machine passed for a historical request,
  a reference request and a field search, recorded in the PR as pass or fail
  with counts only; the smoke, recorder and scrubber print and keep no value
  under the planted-value test.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded; through the edge with the Access service token,
  `GET /v1/series/bloomberg:<security>` answers 403 `licence-refused` before any
  session opens, and ci.yml's `container` job shows neither `blpapi` nor xbbg in
  the image.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean, xbbg's closure within the licence allowlist — no
  Bloomberg value reached the agent's session, the repository or a pyeconomics
  host, and the `bloomberg-sdk` job installs `blpapi` only by pinned hash from
  Bloomberg's index.

## Step 13 — Bloomberg Provider: Mappings, Lookup and Consensus

**Status:** Deferred — ADR-0014 decision 1, issue #444 (2026-12-01)

> **Goal:** Make the Bloomberg provider useful to the models (ROADMAP §4 6.2
> "Mapping" and "0.2.x work"; ADR-0014 decisions 11 and 14). Premium catalog
> candidates (`tier=premium`) join the concepts where a Bloomberg security and
> field carry the concept's exact definition — the parent's table names CPI
> (`CPURNSA Index`), the Treasury curve (`USGG*`), corporate spreads and FX
> among them, each checked on its definition — and each is listed in a ledger in
> `src/pyeconomics/data/catalog/premium.py` with the date and the Terminal
> function (FLDS for the field, SECF for the security) the maintainer verified
> it with; a test refuses an unverified premium candidate. Instrument lookup
> (`//blp/instruments`: security, curve and government lookups) answers
> `search`; an ISIN, CUSIP or FIGI resolves through the existing `openfigi`
> provider to the security a request names, without spending a hit; raw
> securities and fields still pass straight through. BQL (`//blp/bqlsvc`)
> answers as an experimental opt-in behind `bloomberg_bql = true`, outside the
> public-API promise. The 0.2.x consensus forecasts return: concepts for the
> consensus forecast of core PCE inflation and of the unemployment rate for a
> target quarter, whose candidates are the Bloomberg economic-forecast
> securities the archived code read (`ECCCUS Qnyy Index`, `ECUPUS Qnyy Index`,
> verified on a Terminal before they ship), and a `us_consensus` profile of
> `macro.policy_rule` that binds them beside the realized neutral rate and
> policy rate. Parent: ROADMAP §4 6.2; §4 3.6 (the monetary-policy suite);
> ADR-0011 decisions 15 and 16; ADR-0014 decisions 11 and 14.

**Branch:** `feature/phase06-step13-bloomberg-mappings`

**Deploys:** staging — the merge's `deploy-staging.yml` run deploys an API whose
catalog holds the premium candidates and the new profile, which hosted mode
never resolves; users get them with the next release.

|               |          | Cost              | Balanced          | Quality           |
| ------------- | -------- | ----------------- | ----------------- | ----------------- |
| **Pick**      | Model    | **GPT-6.3 Astra** | **GPT-6.3 Astra** | **GPT-6.3 Astra** |
|               | Platform | Codex             | Codex             | Codex             |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈169.9            | ≈172.3            | ≈173.5            |
|               | Price    | $8.57/1M          | $9.29/1M          | $10.44/1M         |
| **Runner‑up** | Model    | **Sonnet 5.5**    | **Opus 5.5**      | **Fable 5.2**     |
|               | Platform | Claude Code       | Claude Code       | Claude Code       |
|               | Level    | XHigh             | XHigh             | XHigh             |
|               | ECI      | ≈164.8            | ≈167              | ≈171.3            |
|               | Price    | $3.72/1M          | $8.29/1M          | $17.81/1M         |
| **Backup**    | Model    | **Gemini Carbon** | **Gemini Neon**   | **Gemini Neon**   |
|               | Platform | Antigravity       | Antigravity       | Antigravity       |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈166.7            | ≈169.3            | 170.5             |
|               | Price    | $4.67/1M          | $10.29/1M         | $20.14/1M         |

Ranked for coding, high complexity. Price: list $ per 1M tokens (3 in : 1 out),
the output part scaled by the tokens the model writes at that level. ≈ estimated
from the model's measured levels or its previous version's.

**Conversation:** New

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.136): Cost Pick was GPT-6.2
> Sol · High; Balanced Pick was Opus 5.5 · High; Quality Pick was Opus 5.5 ·
> XHigh; Balanced Runner-up was GPT-6.3 Astra; Quality Runner-up was Gemini
> Neon; Cost Backup was Gemini Neon; Quality Backup was GPT-6.3 Astra.

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.135): Cost Pick was Gemini
> 4 Carbon · Low; Balanced Pick was Gemini 4 Argon · High; Cost Runner-up was
> GPT-6.2 Sol; Balanced Runner-up was Opus 5.5; Quality Runner-up was Gemini 4
> Argon; Cost Backup was Sonnet 5.5; Balanced Backup was GPT-6.2 Sol; Quality
> Backup was GPT-6.2 Sol.

**Model rationale:** Coding is PRIMARY and knowledge SECONDARY: catalog
candidates whose definitions must match exactly, a verification ledger the
maintainer fills from a Terminal, an identifier path through an existing
provider, an experimental query path, and a new binding profile on a published
model. Complexity is High because a premium candidate that merely resembles its
concept silently changes a model's input, and the profile touches a headline
model's MCP tool; it is not novel, since Step 12 built the provider and the
catalog's rules are fixed. On the step alone, the Balanced Pick fits best:
GPT-6.3 Astra on Codex at Intelligence High. The Cost Pick (GPT-6.3 Astra at
Low) risks a loose definition check, and the Quality Pick (GPT-6.3 Astra at
XHigh) adds depth that the ledger's per-candidate verification already enforces.
New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step13-bloomberg-mappings`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 13 is
       complete. You can now move
       on to Step 14." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 14.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - The verification ledger records a security, a field, a date
      and a Terminal function — never a value read on the Terminal
      — and the maintainer reports each check as verified or not;
      no screen, value or screenshot from the Terminal reaches the
      agent (the Licensed-data rule).
    - The consensus concepts and the new profile resolve only on
      the user's machine: hosted mode refuses them before any
      request, the snapshot set is unchanged, and the hosted site
      offers no live data for the profile (`surfaces.json`'s
      profiles), under tests.
    - BQL's opt-in is a setting only (never an argument a surface
      passes), and its query text is held to the provider's id
      pattern and length; no query reaches a log.
  </security>

  <context>
    pyeconomics. Phase 6. Step 13: Bloomberg mappings, lookup and
    consensus.

    Current state (post-Phase-6 Step 12):

    - The `bloomberg` provider answers historical data, reference
      data, field search and field info within the hit budget,
      Windows-only and local-only; `Tier.PREMIUM` exists with no
      candidate.
    - `openfigi` is a hosted-safe `records` provider
      (`/v3/mapping`, `/v3/search`, `/v3/filter`; 25 mapping
      requests a minute without a key and 250 with
      `X-OPENFIGI-APIKEY`, read 2026-11-30); its terms dedicate
      FIGI identifiers to the public domain.
    - `macro.policy_rule` binds realized data (`default`),
      `us_output_gap`, `us_sep`, `us_spf`, `ea`, `gb` and `ca`; a
      parameterized concept (`us.sep.*` by meeting) fills
      `{parameter}` placeholders in a candidate's series key. The
      archived `archive/0.2-dev-wip` branch's
      `pyeconomics/utils/utils.py` built `ECCCUS Q<q><yy> INDEX`
      (core PCE, year over year) and `ECUPUS Q<q><yy> INDEX`
      (unemployment) for a target quarter. Secondary sources (read
      2026-11-30) show Bloomberg's economic-forecast securities
      named `EC` + indicator + country (`ECGDUS`, `ECPIUS`);
      `ECCCUS` and `ECUPUS` were not confirmed off a Terminal.
    - Concept ids are permanent once released (the
      `released-concept` rule); a new profile on a headline model
      may change its MCP tool's schema, which reruns the agent
      evaluation.

    Files to read (every file before drafting):
    - `AGENTS.md` (Catalog, Bindings, MCP and Premium data rules);
      `docs/adr/0014-premium-data.md` (decisions 11 and 14);
      ADR-0011 decisions 15 and 16.
    - `src/pyeconomics/data/providers/bloomberg.py`,
      `src/pyeconomics/data/transport/bloomberg.py`,
      `src/pyeconomics/data/providers/openfigi.py`,
      `src/pyeconomics/data/catalog/` (definitions, the topic
      modules, `checks.py`),
      `src/pyeconomics/models/macro/policy_rule.py` and its tests,
      `tests/parity/parity_world.py`,
      `scripts/mcp/agent_tasks.py`.
  </context>

  <goal>
    Models can bind Bloomberg data through verified catalog
    candidates and the consensus profile; users find securities by
    name or identifier without spending hits; BQL is available to
    those who opt in; and nothing unverified or hosted ever
    touches it.
  </goal>

  <requirements>
    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: on the
      Terminal, check each proposed candidate's security (SECF)
      and field (FLDS) and the consensus securities for two target
      quarters, reporting each as verified or not with the date
      (no value); approve the merge and the MCP agent evaluation
      if the profile changes `macro.policy_rule`'s tool schema.
    </requirement>

    <requirement>
      Premium candidates: for each row of ROADMAP §4 6.5's table
      with a Bloomberg column, compare the Bloomberg security and
      field with the concept's definition (measure, unit,
      frequency, seasonal adjustment, timing); a match becomes a
      `tier=premium` candidate with the definition in its note and
      a row in `data/catalog/premium.py`'s ledger once the
      maintainer reports it verified; a mismatch is recorded for
      Step 15 to decide (its own concept or omitted).
      `registry.validate()` gains a rule (`premium-verified`)
      refusing a premium candidate the ledger lacks.
    </requirement>

    <requirement>
      Lookup and identifiers: `//blp/instruments`' security, curve
      and government lookups answer the provider's `search` (with
      the request's type as a query option); an ISIN, CUSIP or
      FIGI given in a Bloomberg query resolves first through
      `openfigi` (the user's OpenFIGI key if any, else keyless
      within its limits) to the security sent, recorded in the
      result's `DataSource`; tests over the fake session and
      `openfigi`'s cassettes.
    </requirement>

    <requirement>
      BQL: with `bloomberg_bql = true`, a Bloomberg series whose
      key starts `bql:` sends the query to `//blp/bqlsvc` and
      answers a table; without the setting it is refused with
      `invalid-configuration` naming it; the docs and
      `docs/public-api.md` mark it experimental and outside the
      promise; tests over the fake session with a minimal schema
      of the test's own.
    </requirement>

    <requirement>
      Consensus: concepts `us.consensus.core_pce_inflation` and
      `us.consensus.unemployment` (a `quarter` parameter, the
      target quarter as `YYYYQn`; ids permanent once released),
      each with its verified Bloomberg candidate (`tier=premium`)
      and its note; `macro.policy_rule` gains a `us_consensus`
      profile binding `inflation` and `unemployment` to them, with
      `natural_unemployment`, `neutral_real_rate` and
      `previous_rate` as `us_spf` binds them; the card describes
      the profile and its source; the model's version does not
      move (outputs for given inputs are unchanged);
      `parity_world.GIVEN` and the stand-in world serve the
      profile in tests; rerun `scripts/mcp_agent_eval.py` and
      commit `docs/mcp-evaluations.md` if the tool schema changed.
    </requirement>

    <requirement>
      Docs and records: concept pages generate from the catalog;
      `docs/public-api.md` lists the new concept ids, the profile
      and the setting, with the fingerprint in `CHANGELOG.md`; a
      changelog entry.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001).
    </requirement>
  </requirements>
</task>
```

### Step 13 acceptance criteria

- Every premium candidate matches its concept's definition and appears in the
  verification ledger with the maintainer's date and Terminal function;
  `registry.validate()` refuses an unverified one.
- Security, curve and government lookups answer `search`; an ISIN, CUSIP or FIGI
  resolves through `openfigi` without a Bloomberg hit, under tests.
- BQL answers only with `bloomberg_bql = true`, documented as experimental and
  outside the promise.
- The consensus concepts and `macro.policy_rule`'s `us_consensus` profile bind
  on the user's machine, under tests with the stand-in world; hosted mode
  refuses them and the site offers no live data for the profile; the MCP
  evaluation is rerun if the tool changed.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded; through the edge with the Access service token, a staging
  run of `macro.policy_rule` with `?profile=us_consensus` is refused with
  `licence-refused` before any request, while its default profile still answers
  200, and `/version` reports the merge commit's SHA.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — the ledger holds no Terminal value, and hosted mode
  refuses every premium candidate and the new profile under tests.

## Step 14 — Institutional and SDK Vendors ✅

**Status:** Complete — PR #526 (2026-12-22)

> **Goal:** Add the batch-2 vendors ADR-0014 decision 1 admits — those of
> Databento, Interactive Brokers, Trading Economics and FactSet for which the
> maintainer holds an account or a trial (ROADMAP §4 6.3; ADR-0014 decisions 1,
> 2 and 5). Databento, Trading Economics and FactSet are read over their
> documented HTTPS APIs through the existing transport, as batch 1 is, and
> Interactive Brokers through a session transport to the user's own TWS or IB
> Gateway on loopback, with `ib_async` as its client. An HTTPS vendor's provider
> declares its hosts and its credential parts (Databento's key; Trading
> Economics' key in its `Authorization` header; FactSet's OAuth client
> credentials or its username-serial and key) like any batch-1 provider;
> Interactive Brokers gets a module in `src/pyeconomics/data/transport/ibkr.py`
> that imports `ib_async` lazily, a provider declaring `access=Access.SESSION`,
> no hosts and the `[ibkr]` extra; each records its class and `llm_use` from its
> terms, its plans and its errors; the client's closure passes the licence
> allowlist, and a client without a wheel for a CI cell joins its extra only
> under the Wheel rule. Each carries synthetic cassettes the maintainer records
> from their own account, notices rows, docs and an owner smoke. Each batch-2
> vendor not admitted — LSEG Workspace, WRDS, Macrobond and Morningstar Direct
> in every case, and any of the four candidates without an account — gets its
> own issue, labelled for a later phase, holding the research this roadmap and
> ADR-0014 recorded (client, licence, pins, authentication, terms), so it can be
> built when its blocker lifts. Interactive Brokers, a broker-dealer, is
> documented without a referral link. Parent: ROADMAP §4 6.3; §5 "Dependency
> licences", "No securities referrals"; ADR-0002; ADR-0004; ADR-0014 decisions
> 1, 2 and 5.

**Branch:** `feature/phase06-step14-vendors-sdk`

**Deploys:** staging — the merge's `deploy-staging.yml` run deploys an API that
registers each admitted provider and refuses it, and an image whose derived
banned list holds each new client; users get them with the next release. As
shipped (edited 2026-12-22, when the step ran): `databento` alone, read over
HTTPS with no client, so the banned list gains nothing and keeps `blpapi` and
xbbg.

|               |          | Cost              | Balanced          | Quality           |
| ------------- | -------- | ----------------- | ----------------- | ----------------- |
| **Pick**      | Model    | **GPT-6.3 Astra** | **GPT-6.3 Astra** | **GPT-6.3 Astra** |
|               | Platform | Codex             | Codex             | Codex             |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈169.9            | ≈172.3            | ≈173.5            |
|               | Price    | $8.57/1M          | $9.29/1M          | $10.44/1M         |
| **Runner‑up** | Model    | **Sonnet 5.5**    | **Opus 5.5**      | **Fable 5.2**     |
|               | Platform | Claude Code       | Claude Code       | Claude Code       |
|               | Level    | XHigh             | XHigh             | XHigh             |
|               | ECI      | ≈164.8            | ≈167              | ≈171.3            |
|               | Price    | $3.72/1M          | $8.29/1M          | $17.81/1M         |
| **Backup**    | Model    | **Gemini Carbon** | **Gemini Neon**   | **Gemini Neon**   |
|               | Platform | Antigravity       | Antigravity       | Antigravity       |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈166.7            | ≈169.3            | 170.5             |
|               | Price    | $4.67/1M          | $10.29/1M         | $20.14/1M         |

Ranked for coding, high complexity. Price: list $ per 1M tokens (3 in : 1 out),
the output part scaled by the tokens the model writes at that level. ≈ estimated
from the model's measured levels or its previous version's.

> Ran 2026-12-22: Quality Runner-up — Fable 5.2 · XHigh.

**Conversation:** New

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.136): Cost Pick was GPT-6.2
> Sol · High; Balanced Pick was Opus 5.5 · High; Quality Pick was Opus 5.5 ·
> XHigh; Balanced Runner-up was GPT-6.3 Astra; Quality Runner-up was Gemini
> Neon; Cost Backup was Gemini Neon; Quality Backup was GPT-6.3 Astra.

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.135): Cost Pick was Gemini
> 4 Carbon · Low; Balanced Pick was Gemini 4 Argon · High; Cost Runner-up was
> GPT-6.2 Sol; Balanced Runner-up was Opus 5.5; Quality Runner-up was Gemini 4
> Argon; Cost Backup was Sonnet 5.5; Balanced Backup was GPT-6.2 Sol; Quality
> Backup was GPT-6.2 Sol.

**Model rationale:** Coding is PRIMARY and knowledge SECONDARY: up to three
HTTPS providers with institutional authentication (OAuth client credentials
among them) and one socket client to a desktop application, each with its own
licence and terms, plus the licence check on the one client's closure and the
deferral issues. Complexity is High because the one client is a new dependency
with its own sockets, which the session-transport rule must contain, and each
class decides where the data may flow; it is not novel, because Step 12 proved
the session transport and Steps 10 and 11 the paid-provider pattern. On the step
alone, the Balanced Pick fits best: GPT-6.3 Astra on Codex at Intelligence High.
The Cost Pick (GPT-6.3 Astra at Low) risks a dependency or terms mistake, and
the Quality Pick (GPT-6.3 Astra at XHigh) adds depth that the per-vendor
checklist already demands. New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step14-vendors-sdk`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 14 is
       complete. You can now move
       on to Step 15." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 15.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - `ib_async` is imported only inside
      `data/transport/ibkr.py`'s functions; no model, surface or
      `core/` module imports it (the layering test); it connects
      only to a loopback host; an OAuth secret or key reaches the
      transport only from the chain (the `secret-reveal` rule) and
      never a log, which the transport configures to keep
      credentials and account identifiers out.
    - Each new extra's closure passes pip-audit and the licence
      allowlist (MIT, BSD, Apache-2.0, ISC, NCSA, PSF; a reviewed
      exception only with the maintainer's approval and a record
      in `scripts/checks/licence_exceptions.toml`); none is AGPL
      or GPL.
    - Licensed data as in Steps 10 to 12: synthetic cassettes only,
      owner smokes printing outcomes and shapes, nothing live in
      the agent's session; Interactive Brokers' terms forbid
      disseminating its data to third parties, so its guide says
      the data stays with the account holder.
  </security>

  <context>
    pyeconomics. Phase 6. Step 14: the institutional and SDK
    vendors.

    Current state (post-Phase-6 Step 13):

    - ADR-0014 decision 1 lists the batch-2 vendors the maintainer
      holds accounts or trials for (recorded at Step 2); the
      others are deferred by issue here.
    - Step 12's `data/transport/bloomberg.py` is the
      session-transport precedent; Steps 10 and 11 the
      paid-provider pattern; Step 8 the framework (credentials in
      parts suit a username and a key, or a client id and a
      secret).
    - As shipped (written by Step 11, 2026-12-22): Steps 12 and 13
      are deferred (#444), so no session transport exists yet;
      the paid providers on `main` are `tiingo` (Step 10), `eodhd`
      and `nasdaq_data_link` (Step 11). Deferred
      by issue: Massive #495, Twelve Data #496, Finnhub #503, Alpha
      Vantage #504 (no key held for either) and Financial Modeling
      Prep #509 (its terms class testing a product made available
      to others as Commercial Use). AGENTS.md's "Premium data
      rules" has Step 11's rules: a query-only key's parameter name
      joins redaction and the cassette scan first; what chooses a
      paid series travels in its id; an error is classed by what
      the source answers a made-up key, not by its published table;
      every registered paid provider has its own check in
      `deploy-staging.yml`, held by
      `tests/server/test_server_hosted.py`.
    - Facts read 2026-11-30 (Step 2 records them in ADR-0014;
      re-check each at kickoff):
      - Databento: historical data at `https://hist.databento.com`
        with the user's key (32 characters, starting `db-`;
        `DATABENTO_API_KEY` is the vendor's variable); live data
        on `{dataset}.lsg.databento.com:13000`, out of scope; new
        users get $125 of historical credits for six months, and
        the Standard plan is $199 a month; historical (T+1) data
        needs no exchange licence unless redistributed; its legal
        page did not render, so its storage and AI clauses are
        TBD. Client `databento` 0.91.0 (Apache-2.0) with
        `databento-dbn` 0.75.0, not needed over HTTPS.
      - Interactive Brokers: a socket to the user's TWS (7496
        live, 7497 paper) or IB Gateway (4001, 4002) on 127.0.0.1
        with a client id, after "Enable ActiveX and Socket
        Clients"; data needs an account and its market-data
        subscriptions; its API page forbids disseminating data to
        third parties without written approval. IB's own API ships
        only as a download (`ibapi` on PyPI is a 2020 source
        release under a non-commercial licence); `ib_async` 2.1.0
        implements the protocol itself (BSD-2-Clause in its
        repository, "Other/Proprietary License" in its wheel's
        classifiers, `tzdata` pinned below 2026). Interactive
        Brokers is a broker-dealer: no referral link.
      - Trading Economics: `https://api.tradingeconomics.com` with
        the key in an `Authorization` header (or a `c` parameter);
        a paid, non-refundable trial limited to 100 requests and
        100,000 data points; terms grant "a limited, personal,
        nontransferable, revocable license to analyse data", with
        no storage, redistribution or AI clause; it runs its own
        MCP server for assistants. Client `tradingeconomics`
        4.5.11 (MIT), not needed over HTTPS.
      - FactSet: `https://api.factset.com/content` with OAuth 2.0
        client credentials from its Developer Portal, or HTTP
        Basic with a username-serial and an API key; prices and
        API terms are contractual and were not readable. Clients
        `fds.sdk.*` (Apache-2.0), not needed over HTTPS.
      - Deferred whatever the accounts: LSEG (`lseg-data` 2.1.1
        pins pandas below 3; a developer's licence for anyone
        passing on an app built on it), WRDS (`wrds` 3.5.0 pins
        pandas below 2.3 and needs LGPL `psycopg2-binary`;
        academic, non-commercial use only; its AI policy bars
        loading its data into language models), Macrobond (its
        Master Subscription Licence Agreement of 2026-02-03, section
        2.1(x), bars automated downloading through third-party
        software outside its Data Feed Service, and 2.1(xiii) any AI
        system its AI policy does not permit; its trial agreement of
        2026-10-13 counts an agent or MCP client as an AI system)
        and Morningstar Direct (`morningstar-data` 1.13.0
        pins pandas below 3; a distribution licence for anyone
        distributing applications built on it).
      - ADR-0014's re-read of 2026-12-01 confirmed the client pins
        above, Databento's key format and variable, `ib_async`'s
        classifier and `tzdata` pin, and Trading Economics' licence
        and trial. It could not read Databento's terms (the page
        rendered no text), prices or hosts, Interactive Brokers' API
        page (403), Trading Economics' prices and authentication, or
        FactSet's authentication: read each at the kickoff of this
        step, never guess. `databento` 0.91.0 now asks Python 3.11 or
        later; it stays unneeded while the HTTPS API serves the data.

    Files to read (every file before drafting):
    - `AGENTS.md` (Data layer and Premium data rules, the Wheel
      rule); `docs/adr/0014-premium-data.md` (decisions 1, 2 and
      5).
    - `src/pyeconomics/data/transport/bloomberg.py`,
      `src/pyeconomics/data/providers/bloomberg.py`, one of Step
      10's providers; `tests/data/test_layering.py`;
      `scripts/checks/licences.py`, `licence_exceptions.toml`;
      `tests/extra_gaps.py`.
  </context>

  <goal>
    Every batch-2 vendor the maintainer can test works on the
    user's own account through its own client on every local
    surface, contained by its session transport and refused by
    hosted mode; every other one has an issue a later phase can
    build from.
  </goal>

  <requirements>
    <requirement>
      Bloomberg is deferred (ADR-0014 decision 1, issue #444; Steps 12
      and 13 read Deferred). Skip every item below that needs the
      Bloomberg provider, its session transport, its catalog candidates,
      its consensus profile or a Terminal, build nothing for it, keep
      `blpapi` and xbbg in the derived banned list, and list what was
      skipped in the pull request. Batch 2 is Databento alone, the
      maintainer's answer at Step 2: read it over its documented HTTPS
      API, and defer Interactive Brokers, Trading Economics and FactSet
      to their own issues, so this step builds no vendor client and no
      session transport.
    </requirement>

    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Permission close-out (added by Step 11, which ran on
      2026-12-22): the follow-ups of 2026-12-13 to the IMF (#311),
      the Cleveland Fed (#314) and CFA Institute (#315) had no
      answer on 2026-12-20; the Atlanta Fed (#313) granted its
      uses on 2026-12-14, and `gdpnow` stays library-only until
      its own reclassification pull request merges. If today is
      before 2027-01-12, do nothing here but copy this requirement,
      unchanged apart from its "added by" line, into the next
      Phase 6 step's task block in this step's pull request. On or
      after 2027-01-12: read the maintainer's mail first
      (`python -I C:\Users\Admin\.pyeconomics-mail\mail.py read
      <file> --full-after 2026-12-14`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is
      its own reclassification pull request, ADR-0005 rule 7);
      close each issue still unanswered as "no answer" (each
      issue's own rule), with a dated line in `permissions.md`.
      The source stays library-only.
    </requirement>

    <requirement>
      Carried Alpaca provider (added by Step 11, which ran on
      2026-12-22, from Step 10): Alpaca's 30-day advance written
      notice went by email on 2026-12-02 (UTC), so 30 days elapse on
      2027-01-01 (Alpaca Support replied 2026-12-02 that a library
      each user runs with their own credentials for personal analysis
      fits personal, non-commercial use; a multi-user or public app
      needs written approval). If this step runs on or after
      2027-01-01, include `alpaca` here (`https://data.alpaca.markets`,
      `/v2` US stock bars and `/v1beta3` crypto bars; two-part
      header credentials `APCA-API-KEY-ID` and `APCA-API-SECRET-KEY`
      via `Authentication.in_parts`; Basic 200/min, Algo Trader Plus
      10,000/min; `X-RateLimit-Limit`, `-Remaining` and `-Reset`;
      no referral link because Alpaca Securities LLC is FINRA CRD
      288202; synthetic cassettes, notices, docs and owner smoke),
      with its key in this step's kickoff request; otherwise carry
      this requirement into the next Phase 6 step's task block.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: confirm the
      admitted vendors and that each account's credentials are in
      the keyring (`pyeconomics keys set <provider>`, every part)
      or, for Interactive Brokers, that IB Gateway or TWS runs on
      their machine with socket clients enabled when the recorder
      and the smoke run; approve `ib_async`'s licence exception
      and extra if Interactive Brokers is admitted, and the merge.
    </requirement>

    <requirement>
      For each admitted vendor: re-read its terms (and, for
      Interactive Brokers, `ib_async`'s licence, version, Python
      support, wheels and its `tzdata` pin against the core's
      resolution, deferring the vendor if they conflict); for an
      HTTPS vendor, the provider as Steps 10 and 11 build one; for
      Interactive Brokers, the extra with
      `uv add --no-config --optional ibkr` (pip-audit and the
      licence allowlist with its reviewed exception) and the
      session transport (lazy import, loopback host and the user's
      port as settings, timeouts, errors mapped to the taxonomy,
      the client's logging kept free of account identifiers); the
      provider (class, `llm_use`, cache policy, plans, parts,
      aliases, capabilities, `cases`); synthetic cassettes
      recorded from the maintainer's account; notices rows; docs;
      the owner smoke's summary in the PR.
    </requirement>

    <requirement>
      For each vendor not admitted: an issue titled
      `Provider: <vendor> (deferred from Phase 6)` with the class
      it would take, its client, licence and version, its
      authentication, the terms clauses that bind it, and what an
      account would let a later phase record; listed in this
      roadmap's Not-in-scope section.
    </requirement>

    <requirement>
      Records: entry points; the layering test's module lists; the
      derived banned list proven to hold each new client by the
      container job; `docs/public-api.md` (the ids, extras,
      variables) with the fingerprint in `CHANGELOG.md`; a
      changelog entry.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001).
    </requirement>
  </requirements>
</task>
```

### Step 14 acceptance criteria

- Every admitted batch-2 vendor registers, passes the registry's validation and
  the contract suite over synthetic cassettes, and passed its owner smoke,
  recorded as pass or fail only. Databento (`databento`) is the one admitted
  (edited 2026-12-22, when the step ran).
- Each client is imported only inside its session transport, each extra's
  closure passes pip-audit and the licence allowlist, and any wheel gap is a
  marker with its issue and asserted gap. No vendor is reached through a
  client in this step, so it adds no extra, no dependency and no session
  transport (edited 2026-12-22).
- Each vendor not admitted has its issue with the recorded research, listed in
  Not-in-scope: Interactive Brokers #519, Trading Economics #520, FactSet #516,
  LSEG Workspace #517, WRDS #518, Macrobond #521 and Morningstar Direct #522.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded; through the edge with the Access service token, a series
  request naming each admitted provider answers 403 `licence-refused`, and
  ci.yml's `container` job shows none of the new clients in the image.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean, every new closure within the licence allowlist — and
  no credential or live answer reached a log, a cassette or the agent's session.

## Step 15 — Fallback Policy and Premium-Only Datasets ✅

**Status:** Complete — PR #563 (2026-12-23)

> **Goal:** Wire the paid providers into the catalog under one fallback policy
> (ROADMAP §4 6.5; ADR-0014 decision 16). `catalog.definitions.Tier` gains
> `vendor` (a commercial source on the user's own paid key) between `aggregator`
> and `premium`, and `registry.validate()` gains a rule that a concept's
> candidates run originator, then aggregator, then vendor, then premium. The
> parent's table becomes catalog entries under the rule Phase 3 fixed — the
> resolver fails over only between identical definitions: a vendor or Bloomberg
> series joins a concept as a candidate only where its definition is the
> concept's (the same measure, unit, frequency, seasonal adjustment and timing,
> checked against the vendor's own documentation and recorded in the candidate's
> note); a series that differs (a generic Bloomberg yield against Treasury's par
> curve, a vendor's FX close against the ECB's 14:15 CET reference rate, an
> ETF's adjusted close against an index's total return) becomes a premium-only
> or vendor-only concept of its own, with a permanent id. `strict` joins
> `surfaces/series.py SERIES_OPTIONS`, so the CLI, the REST API and MCP's
> `get_series` take it as `data.get` does, and `pyeconomics.bind` gains
> `strict=`; every `DataSource` keeps the chain tried, now through the vendor
> and premium tiers. `docs/data/fallback.md` publishes the policy and the table,
> and the MCP agent evaluation is rerun for the changed tool. Parent: ROADMAP §4
> 6.5; §5 "Data licensing policy" rule 3; ADR-0011 decisions 15 and 16; ADR-0014
> decision 16.

**Branch:** `feature/phase06-step15-fallback`

**Deploys:** staging — the merge's `deploy-staging.yml` run deploys an API and
MCP endpoint whose series routes take `strict`; production at the next release.

|               |          | Cost              | Balanced          | Quality           |
| ------------- | -------- | ----------------- | ----------------- | ----------------- |
| **Pick**      | Model    | **GPT-6.3 Astra** | **GPT-6.3 Astra** | **GPT-6.3 Astra** |
|               | Platform | Codex             | Codex             | Codex             |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈169.9            | ≈172.3            | ≈173.5            |
|               | Price    | $8.57/1M          | $9.29/1M          | $10.44/1M         |
| **Runner‑up** | Model    | **Sonnet 5.5**    | **Opus 5.5**      | **Fable 5.2**     |
|               | Platform | Claude Code       | Claude Code       | Claude Code       |
|               | Level    | XHigh             | XHigh             | XHigh             |
|               | ECI      | ≈164.8            | ≈167              | ≈171.3            |
|               | Price    | $3.72/1M          | $8.29/1M          | $17.81/1M         |
| **Backup**    | Model    | **Gemini Carbon** | **Gemini Neon**   | **Gemini Neon**   |
|               | Platform | Antigravity       | Antigravity       | Antigravity       |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈166.7            | ≈169.3            | 170.5             |
|               | Price    | $4.67/1M          | $10.29/1M         | $20.14/1M         |

Ranked for coding, high complexity. Price: list $ per 1M tokens (3 in : 1 out),
the output part scaled by the tokens the model writes at that level. ≈ estimated
from the model's measured levels or its previous version's.

> Ran 2026-12-23: Quality Runner-up — Fable 5.2 · XHigh.

**Conversation:** New

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.136): Cost Pick was GPT-6.2
> Sol · High; Balanced Pick was Opus 5.5 · High; Quality Pick was Opus 5.5 ·
> XHigh; Balanced Runner-up was GPT-6.3 Astra; Quality Runner-up was Gemini
> Neon; Cost Backup was Gemini Neon; Quality Backup was GPT-6.3 Astra.

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.135): Cost Pick was Gemini
> 4 Carbon · Low; Balanced Pick was Gemini 4 Argon · High; Cost Runner-up was
> GPT-6.2 Sol; Balanced Runner-up was Opus 5.5; Quality Runner-up was Gemini 4
> Argon; Cost Backup was Sonnet 5.5; Balanced Backup was GPT-6.2 Sol; Quality
> Backup was GPT-6.2 Sol.

**Model rationale:** Coding is PRIMARY and knowledge SECONDARY: a tier and its
validation rule, catalog entries that each need a definition checked against a
vendor's documentation, a contract addition on four surfaces with its snapshots
and parity, and the MCP evaluation. Complexity is High because a candidate whose
definition only resembles the concept's would silently change a model's input,
and the surface change touches every series route; it is not novel, since Phase
3 built the rule and Phase 5 added a series option the same way. On the step
alone, the Balanced Pick fits best: GPT-6.3 Astra on Codex at Intelligence High.
The Cost Pick (GPT-6.3 Astra at Low) risks a loose definition check, and the
Quality Pick (GPT-6.3 Astra at XHigh) adds depth a per-candidate checklist
already enforces. New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step15-fallback`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 15 is
       complete. You can now move
       on to Step 16." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 16.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - Hosted mode still resolves only originators: a test proves
      no `vendor` or `premium` candidate is tried in hosted mode,
      `strict` or not, and the snapshot set's size is unchanged
      (`tests/data/snapshots/test_snapshot_set.py`).
    - The chain in a `DataSource` names provider ids and skip
      reasons only — never a key, a plan, a usage count or a URL —
      under LeakCheck with planted keys for every paid provider.
    - The MCP gate still withholds `forbidden` data and asks the
      opt-in for `unclear` data whatever tier answers; Bloomberg's
      `forbidden` data never reaches a tool's answer, under a
      test.
  </security>

  <context>
    pyeconomics. Phase 6. Step 15: the fallback policy and
    premium-only datasets.

    Current state (post-Phase-6 Step 14):

    - The resolver walks a concept's candidates in order, skips
      each with its reason (`key_missing`, `extra_missing`,
      `licence_refused`, `llm_use`, `definition_mismatch`, ...),
      fails over only between identical definitions, honours
      `strict=True` in the Python API, and records
      `fallback_chain` in every `DataSource`. `Tier` has
      `originator`, `aggregator` and `premium`; Step 13 added
      Bloomberg's verified `premium` candidates to the concepts
      its ledger maps, and the consensus-forecast concepts.
    - Steps 10, 11 and 14 added the `byok` providers (batch 1:
      Tiingo, Massive, Alpaca, FMP, EODHD, Finnhub, Alpha Vantage
      and Nasdaq Data Link, as ADR-0014 decision 1 admitted them;
      batch 2 likewise), each with synthetic cassettes, owner
      smoke runs and no catalog candidates yet. Of batch 1, Steps
      10 and 11 shipped `tiingo`, `eodhd` and `nasdaq_data_link`
      (written by Step 11, 2026-12-22); Massive (#495), Twelve Data
      (#496), Finnhub (#503), Alpha Vantage (#504) and FMP (#509)
      are deferred by issue, and Alpaca is carried into this step
      (its requirement below).
      Nasdaq Data Link's data is never stored and a table is read
      one request at a time (#510), which a fallback or a
      premium-only dataset over it must allow for. Of batch 2,
      Step 14 shipped `databento` (written by Step 14, 2026-12-22):
      daily bars for one symbol of one dataset
      (`XNAS.ITCH:AAPL`, `GLBX.MDP3:ES.c.0:continuous`). A bar is
      one UTC day of that dataset's own trades, with no official
      close or settlement price and no adjustment, so it is no
      exact substitute for a concept that is an exchange's daily
      close (as recorded on 2026-12-23, a US equity's bars held a
      Saturday: Friday's last hour of extended trading, after
      midnight UTC), and Databento bills its account for each
      time-series request, which a fallback that reaches it must
      say.
      Interactive Brokers (#519), Trading Economics (#520) and
      FactSet (#516) are deferred by issue, as are LSEG Workspace
      (#517), WRDS (#518), Macrobond (#521) and Morningstar Direct
      (#522).
    - `SERIES_OPTIONS` is `start`, `end`, `as_of`, `vintage`,
      `provider`, `transform`;
      `tests/surfaces/test_series_options.py` holds the OpenAPI
      parameters, MCP's input schema and the CLI signature to it;
      `tests/parity/test_parity_series.py` holds one concept's
      bytes equal on four surfaces.
    - ROADMAP §4 6.5's table (US CPI, the Treasury curve,
      corporate spreads, company fundamentals, equity prices, the
      S&P 500's total return, options and implied volatility, FX
      rates) lists candidate sources per column; whether each is
      an identical definition was never checked.

    Files to read (every file before drafting):
    - `AGENTS.md` (Catalog, Bindings, Surface, MCP, Parity and
      Premium data rules); `docs/adr/0014-premium-data.md`
      (decision 16); ADR-0011 decisions 15 and 16.
    - `src/pyeconomics/data/catalog/definitions.py`, `checks.py`,
      the topic modules the table touches (`prices.py`,
      `rates.py`, `markets.py`, `international.py`, `factors.py`),
      `src/pyeconomics/data/resolver.py`, `bindings.py`, `api.py`.
    - `src/pyeconomics/surfaces/series.py`,
      `src/pyeconomics/server/`, `src/pyeconomics/mcp/tools.py`,
      `src/pyeconomics/cli/data_commands.py`;
      `tests/surfaces/test_series_options.py`;
      `tests/parity/test_parity_series.py`.
    - Every paid provider's module and its docs;
      `scripts/mcp/agent_tasks.py`, `scripts/mcp_agent_eval.py`,
      `docs/mcp-evaluations.md`.
  </context>

  <goal>
    Every paid source is reachable through the catalog exactly
    where it is a true substitute, and as its own concept where it
    is not; fallback runs free, then the user's key, then premium,
    with `strict` on every surface and the chain in every
    manifest.
  </goal>

  <requirements>
    <requirement>
      Bloomberg is deferred (ADR-0014 decision 1, issue #444; Steps 12
      and 13 read Deferred). Skip every item below that needs the
      Bloomberg provider, its session transport, its catalog candidates,
      its consensus profile or a Terminal, build nothing for it, keep
      `blpapi` and xbbg in the derived banned list, and list what was
      skipped in the pull request. No `premium` candidate exists in this
      phase: the 6.5 table's premium-only column is recorded as waiting
      for issue #444, and the `premium` tier keeps its place in the
      order.
    </requirement>

    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Permission close-out (added by Step 14, which ran on
      2026-12-22): the follow-ups of 2026-12-13 to the IMF (#311),
      the Cleveland Fed (#314) and CFA Institute (#315) had no
      answer on 2026-12-20; the Atlanta Fed (#313) granted its
      uses on 2026-12-14, and `gdpnow` stays library-only until
      its own reclassification pull request merges. If today is
      before 2027-01-12, do nothing here but copy this requirement,
      unchanged apart from its "added by" line, into the next
      Phase 6 step's task block in this step's pull request. On or
      after 2027-01-12: read the maintainer's mail first
      (`python -I C:\Users\Admin\.pyeconomics-mail\mail.py read
      <file> --full-after 2026-12-14`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is
      its own reclassification pull request, ADR-0005 rule 7);
      close each issue still unanswered as "no answer" (each
      issue's own rule), with a dated line in `permissions.md`.
      The source stays library-only.
    </requirement>

    <requirement>
      Carried Alpaca provider (added by Step 14, which ran on
      2026-12-22, from Step 10): Alpaca's 30-day advance written
      notice went by email on 2026-12-02 (UTC), so 30 days elapse on
      2027-01-01 (Alpaca Support replied 2026-12-02 that a library
      each user runs with their own credentials for personal analysis
      fits personal, non-commercial use; a multi-user or public app
      needs written approval). If this step runs on or after
      2027-01-01, include `alpaca` here (`https://data.alpaca.markets`,
      `/v2` US stock bars and `/v1beta3` crypto bars; two-part
      header credentials `APCA-API-KEY-ID` and `APCA-API-SECRET-KEY`
      via `Authentication.in_parts`; Basic 200/min, Algo Trader Plus
      10,000/min; `X-RateLimit-Limit`, `-Remaining` and `-Reset`;
      no referral link because Alpaca Securities LLC is FINRA CRD
      288202; synthetic cassettes, notices, docs and owner smoke),
      with its key in this step's kickoff request; otherwise carry
      this requirement into the next Phase 6 step's task block.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: approve the
      merge, and schedule the MCP agent evaluation on their
      machine (`scripts/mcp_agent_eval.py`, its cost recorded in
      the PR).
    </requirement>

    <requirement>
      `Tier.VENDOR` with its docstring; a `registry.validate()`
      rule (`tier-order`) that a concept's candidates do not go
      back to an earlier tier; the site data's `concepts.json` and
      the concept pages show a candidate's tier by name (no web
      code beyond the label table, which a test holds to the
      enum).
    </requirement>

    <requirement>
      The table: for each row of ROADMAP §4 6.5, a checklist in
      `docs/data/fallback.md` names each candidate, the
      documentation page that defines it, and whether it matches
      the concept on measure, unit, frequency, seasonal adjustment
      and timing. A match becomes a candidate (`tier=vendor` or
      `premium`) with the definition in its note; a mismatch
      becomes a concept of its own (a permanent dotted id under
      ADR-0011 decision 15, `vendor` or `premium` candidates only)
      or is left out with the reason. Every new candidate is
      answered once by its provider's owner smoke
      (`scripts/byok_smoke.py`, or the Bloomberg smoke on the
      Terminal machine) through `data.get(concept, provider=...)`,
      recorded as pass or fail only.
    </requirement>

    <requirement>
      `strict`: `SERIES_OPTIONS` gains `strict` (a boolean,
      `false` by default; `?strict=true` on REST, `--strict` on
      the CLI, a boolean in `get_series`' schema);
      `pyeconomics.bind` and `bind_model` take `strict=` and pass
      it to every field's resolution;
      `tests/surfaces/test_series_options.py`, the OpenAPI and MCP
      snapshots (reviewed) and
      `tests/parity/test_parity_series.py` (a concept with and
      without `strict`) move with it.
    </requirement>

    <requirement>
      Tests: resolution order across the four tiers with scripted
      providers (a missing key skips to the next tier with
      `key_missing`, a refused licence in hosted mode never
      reaches a vendor, `strict` stops at the first); the chain in
      a bound model's manifest lists every tier it tried; the MCP
      gate over a `premium` answer; and the stand-in world's
      concepts unchanged for every existing parity case.
    </requirement>

    <requirement>
      Docs and records: `docs/data/fallback.md` (the policy, the
      tiers, `strict`, the checklist and its outcomes) joined to
      the data index; `docs/data/index.md`'s overview;
      `docs/public-api.md` (the option, the tier value, `bind`'s
      argument, the new concept ids) with the fingerprint in
      `CHANGELOG.md`; rerun `scripts/mcp_agent_eval.py` and commit
      `docs/mcp-evaluations.md`.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001).
    </requirement>
  </requirements>
</task>
```

### Step 15 acceptance criteria

- `Tier.VENDOR` exists, and `registry.validate()` refuses a concept whose
  candidates go back a tier.
- Every row of ROADMAP §4 6.5 has a recorded checklist; every vendor and premium
  candidate in the catalog matches its concept's definition, and every mismatch
  is its own concept or a recorded omission; each new candidate passed its owner
  smoke once, recorded as pass or fail only.
- `strict` works on the CLI, the REST API, MCP and `bind`, held equal by the
  series-options test and the parity suite; every manifest's chain lists the
  tiers tried.
- Hosted mode never tries a vendor or premium candidate, and the snapshot set is
  unchanged, under tests.
- `docs/data/fallback.md`, `docs/public-api.md` (fingerprint in `CHANGELOG.md`)
  and `docs/mcp-evaluations.md` are updated.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded; through the edge with the Access service token,
  `GET /v1/series/us.prices.cpi?strict=true` answers 200 from BLS's snapshot
  with a chain of one, a series request naming a `byok` provider answers 403
  `licence-refused`, and `tools/list` on staging's `/mcp` shows `strict` in
  `get_series`' input schema.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — no chain or manifest holds a key, plan or URL under
  LeakCheck, and the MCP gate withholds every `forbidden` answer whatever its
  tier.

## Step 16 — OpenBB Bridge ✅

**Status:** Complete — PR #576 (2026-12-25)

> **Goal:** Integrate with OpenBB's platform in both directions (ROADMAP §4 6.4;
> ADR-0001; ADR-0014 decision 18), never as a hard or AGPL dependency. An
> `openbb` extra carries `openbb-core` and nothing AGPL. The `openbb` provider
> is a meta-provider: through a session transport in `data/transport/openbb.py`,
> which imports OpenBB lazily, it reaches the providers the user has configured
> in OpenBB (with OpenBB's own credentials, which pyeconomics never reads), and
> each series takes the class and `llm_use` of the OpenBB provider behind it
> from a declared table, an unlisted one counting as `byok` with `llm_use`
> `unclear`; hosted mode refuses it, and it joins no catalog concept. In the
> other direction, pyeconomics models reach OpenBB users as an OpenBB extension
> registered as an `openbb_core_extension` entry point named `pyeconomics` that
> resolves to a constructed OpenBB `Router`, so `obb.pyeconomics` lists,
> describes and runs any registered model through `surfaces.invoke` and returns
> its canonical result; the extension imports OpenBB only when OpenBB loads it.
> A CI job installs OpenBB 5.x beside pyeconomics on Python 3.12 to 3.14 and
> runs a model from OpenBB's Python API. Parent: ROADMAP §4 6.4; §5 "Dependency
> licences", "Risks & mitigations" (ecosystem churn); ADR-0001; ADR-0004;
> ADR-0014 decision 18.

**Branch:** `feature/phase06-step16-openbb`

**Deploys:** staging — the merge's `deploy-staging.yml` run deploys an API that
registers the `openbb` provider and refuses it, and an image without OpenBB;
users get the bridge with the next release.

|               |          | Cost              | Balanced          | Quality           |
| ------------- | -------- | ----------------- | ----------------- | ----------------- |
| **Pick**      | Model    | **GPT-6.3 Astra** | **GPT-6.3 Astra** | **GPT-6.3 Astra** |
|               | Platform | Codex             | Codex             | Codex             |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈169.9            | ≈172.3            | ≈173.5            |
|               | Price    | $8.57/1M          | $9.29/1M          | $10.44/1M         |
| **Runner‑up** | Model    | **Sonnet 5.5**    | **Opus 5.5**      | **Fable 5.2**     |
|               | Platform | Claude Code       | Claude Code       | Claude Code       |
|               | Level    | XHigh             | XHigh             | XHigh             |
|               | ECI      | ≈164.8            | ≈167              | ≈171.3            |
|               | Price    | $3.72/1M          | $8.29/1M          | $17.81/1M         |
| **Backup**    | Model    | **Gemini Carbon** | **Gemini Neon**   | **Gemini Neon**   |
|               | Platform | Antigravity       | Antigravity       | Antigravity       |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈166.7            | ≈169.3            | 170.5             |
|               | Price    | $4.67/1M          | $10.29/1M         | $20.14/1M         |

Ranked for coding, high complexity. Price: list $ per 1M tokens (3 in : 1 out),
the output part scaled by the tokens the model writes at that level. ≈ estimated
from the model's measured levels or its previous version's.

> Ran 2026-12-25: Balanced Runner-up — Opus 5.6 · XHigh (supersedes Opus 5.5).

**Conversation:** New

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.136): Cost Pick was GPT-6.2
> Sol · High; Balanced Pick was Opus 5.5 · High; Quality Pick was Opus 5.5 ·
> XHigh; Balanced Runner-up was GPT-6.3 Astra; Quality Runner-up was Gemini
> Neon; Cost Backup was Gemini Neon; Quality Backup was GPT-6.3 Astra.

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.135): Cost Pick was Gemini
> 4 Carbon · Low; Balanced Pick was Gemini 4 Argon · High; Cost Runner-up was
> GPT-6.2 Sol; Balanced Runner-up was Opus 5.5; Quality Runner-up was Gemini 4
> Argon; Cost Backup was Sonnet 5.5; Balanced Backup was GPT-6.2 Sol; Quality
> Backup was GPT-6.2 Sol.

**Model rationale:** Coding is PRIMARY and knowledge SECONDARY: a meta-provider
whose licence class varies by the source behind it, an extension written to
another platform's mechanism, and a CI job that pins that platform's moving
versions. Complexity is High because the bridge must never let an AGPL package,
a key of OpenBB's or a licensed value cross into pyeconomics' metadata, logs or
hosted service, and OpenBB's governance changed in 2026; it is not novel, since
the session transport exists and OpenBB documents its extension points. On the
step alone, the Balanced Pick fits best: GPT-6.3 Astra on Codex at Intelligence
High. The Cost Pick (GPT-6.3 Astra at Low) risks a licensing slip, and the
Quality Pick (GPT-6.3 Astra at XHigh) adds depth that the class table and the CI
job already enforce. New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step16-openbb`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 16 is
       complete. You can now move
       on to Step 17." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 17.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - Licences: the `openbb` extra's closure passes pip-audit and
      the licence allowlist and names no AGPL package; a test
      reads its resolved closure from `uv.lock` and fails on AGPL
      or GPL metadata; the docs tell users that installing an AGPL
      OpenBB provider extension is their own choice, outside
      pyeconomics.
    - Credentials: pyeconomics reads none of OpenBB's credentials
      or its user settings file; the meta-provider asks OpenBB to
      fetch, and LeakCheck proves no OpenBB credential (planted
      through OpenBB's own mechanism in the test) reaches a
      pyeconomics log, problem, manifest or cassette.
    - The extension runs models only through `surfaces.invoke`,
      takes inputs as a model's schema allows (no code, no URL),
      and returns canonical results; a hostile input reaches the
      model's own validation, under a test.
  </security>

  <context>
    pyeconomics. Phase 6. Step 16: the OpenBB bridge.

    Current state (post-Phase-6 Step 15):

    - ADR-0001 chose "integrate": OpenBB as an optional
      meta-provider and pyeconomics as an OpenBB extension, never
      a hard dependency and never an AGPL extension; ADR-0004
      records OpenBB's move to Apache-2.0 at `openbb-v5.0.0`
      (2026-09-30) and the provider extensions still AGPL then.
    - Every paid provider is in the catalog through Step 15's
      tiers; `surfaces.invoke` is the one way a surface runs a
      model.
    - OpenBB facts read 2026-11-30 (re-check at kickoff): `openbb`
      5.0.0 (2026-09-29, a metadata-only wheel) and `openbb-core`
      2.0.1 (2026-09-28, which ships the importable `openbb`
      package) are Apache-2.0, `>=3.10,<4`; Apache-2.0 provider
      extensions at 2.0.x cover BLS, Cboe, the CFTC, Deribit, the
      ECB, Fama and French, the Federal Reserve, FINRA, FRED, the
      US government, the IMF, JODI, Nasdaq, the OECD, the SEC, TMX
      and the EIA; the AGPL-3.0-only extensions (FMP, Intrinio,
      Tiingo, Polygon, Alpha Vantage, Trading Economics and
      others) pin `openbb-core` below 2.0, and `openbb-yfinance`
      2.1.0 is AGPL-3.0-only on `openbb-core` 2.0.1.
      `openbb-core`, `openbb-platform-api` and the FRED and
      economy extensions resolve on Python 3.15; the full `openbb`
      bundle does not (its `pywry` dependency stops at 3.14), and
      its README targets 3.11 to 3.14. Extension groups:
      `openbb_core_extension` (routers: the entry point resolves
      to a constructed `openbb_core.app.router.Router`, its name
      becomes the `obb.<name>` namespace and `/api/v1/<name>/`,
      commands are `@router.command(model=...)`),
      `openbb_provider_extension` (a `Provider` with fetchers) and
      `openbb_obbject_extension`. Importing `openbb` compares its
      recorded extensions with the installed entry points and
      rebuilds its static package into site-packages when they
      differ (`OPENBB_AUTO_BUILD=false` stops it; `openbb-build`
      runs it), while `openbb-api` (127.0.0.1:6900) reads entry
      points at every launch and serves `/widgets.json` to
      Workspace-style clients. `openbb-core` 2.0.1 requires
      `fastapi>=0.137.2`, `pydantic>=2.12.3,<3`,
      `uvicorn>=0.48.0`, `requests`, `aiohttp`, `websockets` and
      `ruff>=0.15` at run time, and resolves with this package's
      floors. Stewardship passed to the OpenBQ Foundation (funded
      by BrightQuery) in 2026; the repository moved to
      `github.com/openbq-org/OpenBB`; no `openbb` or `openbb-core`
      release has followed 5.0.0; `pro.openbb.co` now redirects to
      BrightQuery's Workspace, and the Workspace code is to be
      stewarded by FINOS (a plan, not a release, on ADR-0014's
      re-read of 2026-12-01). That re-read confirmed from the
      `openbb-core` 2.0.1 wheel that `openbb_core_extension`
      accepts a `Router`, a FastAPI app or an `APIRouter`, that
      `OPENBB_AUTO_BUILD` defaults to true and that `openbb-build`
      is its console script; the `openbb-api` port and
      `/widgets.json` were not re-read (they live in
      `openbb-platform-api`). The core's `develop` branch already
      asks Python 3.11.5 or later.

    Files to read (every file before drafting):
    - `AGENTS.md` (Surface, Data layer and Premium data rules);
      `docs/adr/0014-premium-data.md` (decision 18); ADR-0001;
      ADR-0004.
    - `src/pyeconomics/surfaces/invoke.py`, `registry_export.py`;
      `src/pyeconomics/data/transport/bloomberg.py` (the session
      pattern); `scripts/checks/licences.py`.
    - OpenBB's extension documentation and template, at the URLs
      ADR-0014 cites.
  </context>

  <goal>
    OpenBB users reach their configured providers through
    pyeconomics bindings and run any pyeconomics model from `obb`,
    with no AGPL package, OpenBB credential or licensed value
    crossing into pyeconomics' metadata or hosted service.
  </goal>

  <requirements>
    <requirement>
      Bloomberg is deferred (ADR-0014 decision 1, issue #444; Steps 12
      and 13 read Deferred). Skip every item below that needs the
      Bloomberg provider, its session transport, its catalog candidates,
      its consensus profile or a Terminal, build nothing for it, keep
      `blpapi` and xbbg in the derived banned list, and list what was
      skipped in the pull request. OpenBB's meta-provider builds this
      phase's first session transport, with no Bloomberg transport to
      follow.
    </requirement>

    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Permission close-out (added by Step 15, which ran on
      2026-12-23): the follow-ups of 2026-12-13 to the IMF (#311),
      the Cleveland Fed (#314) and CFA Institute (#315) had no
      answer on 2026-12-20; the Atlanta Fed (#313) granted its
      uses on 2026-12-14, and `gdpnow` stays library-only until
      its own reclassification pull request merges. If today is
      before 2027-01-12, do nothing here but copy this requirement,
      unchanged apart from its "added by" line, into the next
      Phase 6 step's task block in this step's pull request. On or
      after 2027-01-12: read the maintainer's mail first
      (`python -I C:\Users\Admin\.pyeconomics-mail\mail.py read
      <file> --full-after 2026-12-14`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is
      its own reclassification pull request, ADR-0005 rule 7);
      close each issue still unanswered as "no answer" (each
      issue's own rule), with a dated line in `permissions.md`.
      The source stays library-only.
    </requirement>

    <requirement>
      Carried Alpaca provider (added by Step 15, which ran on
      2026-12-23, from Step 10): Alpaca's 30-day advance written
      notice went by email on 2026-12-02 (UTC), so 30 days elapse on
      2027-01-01 (Alpaca Support replied 2026-12-02 that a library
      each user runs with their own credentials for personal analysis
      fits personal, non-commercial use; a multi-user or public app
      needs written approval). If this step runs on or after
      2027-01-01, include `alpaca` here (`https://data.alpaca.markets`,
      `/v2` US stock bars and `/v1beta3` crypto bars; two-part
      header credentials `APCA-API-KEY-ID` and `APCA-API-SECRET-KEY`
      via `Authentication.in_parts`; Basic 200/min, Algo Trader Plus
      10,000/min; `X-RateLimit-Limit`, `-Remaining` and `-Reset`;
      no referral link because Alpaca Securities LLC is FINRA CRD
      288202; synthetic cassettes, notices, docs and owner smoke),
      with its key in this step's kickoff request; otherwise carry
      this requirement into the next Phase 6 step's task block.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: approve the
      `openbb` extra's dependency after its licence review, the
      new CI job, and the merge.
    </requirement>

    <requirement>
      The meta-provider: `data/transport/openbb.py` (lazy import;
      calls OpenBB's Python API for a provider and a command the
      query names; maps OpenBB's errors to the taxonomy);
      `data/providers/openbb.py` (`access=Access.SESSION`,
      `extra="openbb"`, a class table mapping OpenBB provider
      names to pyeconomics classes and `llm_use` values from each
      source's terms, unlisted ones `byok` and `unclear`, each
      series' terms overridden from that table as ADR-0011
      decision 7 allows); no catalog candidate; synthetic
      cassettes from a scripted OpenBB in tests.
    </requirement>

    <requirement>
      The extension: a module in
      `src/pyeconomics/integrations/openbb/` (outside `core/`,
      `data/` and `models/`) registered as
      `[project.entry-points."openbb_core_extension"] pyeconomics
      = "pyeconomics.integrations.openbb.router:router"` in
      `pyproject.toml`; when the installed `openbb-core` is a
      major version the module does not support, it registers an
      empty router and warns, so OpenBB's import and rebuild never
      fail on it; exposing commands that list models, describe a
      model and run one through `surfaces.invoke`, returning the
      canonical JSON as OpenBB's result object; it imports OpenBB
      only when OpenBB loads it, and installing pyeconomics
      without OpenBB loads nothing of it (a fresh-interpreter
      test).
    </requirement>

    <requirement>
      CI: a job in ci.yml (not in the `test` aggregate, alarmed
      weekly, as `bloomberg-sdk` is) that installs pyeconomics
      with `[openbb]` and OpenBB's own package at its newest 5.x,
      rebuilds OpenBB's static assets if its mechanism needs that,
      and runs a model from `obb` and the meta-provider over a
      keyless OpenBB source, on Python 3.12 to 3.14 (the versions
      the full bundle resolves on), and starts `openbb-api` once
      to read the pyeconomics commands from `/widgets.json`.
    </requirement>

    <requirement>
      Records: the generated reference page; `docs/public-api.md`
      (the provider id, the extra, the entry point) with the
      fingerprint in `CHANGELOG.md`; a changelog entry.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001).
    </requirement>
  </requirements>
</task>
```

### Step 16 acceptance criteria

- The `openbb` meta-provider fetches through OpenBB with each series classed
  from the declared table, refused by hosted mode, joined to no concept, under
  tests.
- The extension installs beside OpenBB 5.x and runs a pyeconomics model from
  OpenBB's Python API in the new CI job; pyeconomics without OpenBB loads none
  of it.
- The `openbb` extra's closure holds no AGPL or GPL package, under a test.
- **Deployed & verified:** the `deploy-staging.yml` run on this step's merge
  commit succeeded; through the edge with the Access service token, a series
  request naming the `openbb` provider answers 403 `licence-refused`, and
  ci.yml's `container` job shows no OpenBB package in the image.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean, the extra's closure within the licence allowlist — and
  no OpenBB credential or licensed value reached a pyeconomics log, problem,
  manifest or cassette.

## Step 17 — Premium-Data Guides and Referral Links ✅

**Status:** Complete — PR #589 (2026-12-27)

> **Goal:** Document what Phase 6 built, for the user who pays for data (ROADMAP
> §4 6.6; ADR-0014 decision 19). `docs/data/premium/` holds one guide per paid
> provider — Bloomberg, each batch-1 vendor, each batch-2 vendor Step 14
> shipped, and the OpenBB bridge — in one shape: what it covers and which
> concepts it can answer, how to install and set its key (every part, the
> aliases, the keyring), its plans and how to name yours, the usage ledger and
> what happens at a limit, the terms that bind you (class, `llm_use`, storage,
> display, attribution, the terms page and the date it was read), and what never
> leaves your machine. `docs/data/premium/index.md` adds the capability matrix,
> generated at build time from every provider's metadata (class, capabilities,
> credential parts, plans and limits, platforms, extra, `llm_use`, cache policy,
> terms page and date), and joins `docs/data/fallback.md` and the keys guide in
> the data section. Referral links come from one file,
> `docs/data/referrals.toml` (provider, URL, category `data` or `software`),
> whose `enabled` switch ships `false`; when on, each guide shows its link
> labelled "referral link" beside it, and a test refuses any entry for a
> broker-dealer, an investment adviser or an issuer of securities, any other
> category, or any label missing from the built page. Parent: ROADMAP §4 6.1
> (the matrix) and 6.6 (the guides); §5 "Affiliate disclosure", "No securities
> referrals", "Monetization strategy" (affiliate links); ADR-0007; ADR-0014
> decision 19.

**Branch:** `feature/phase06-step17-guides`

**Deploys:** documentation → Read the Docs `latest` on merge; `stable` serves
the guides from Step 18's release.

|               |          | Cost                | Balanced          | Quality           |
| ------------- | -------- | ------------------- | ----------------- | ----------------- |
| **Pick**      | Model    | **GPT-6.2 Sol**     | **GPT-6.3 Astra** | **GPT-6.3 Astra** |
|               | Platform | Codex               | Codex             | Codex             |
|               | Level    | High                | High              | XHigh             |
|               | ECI      | ≈166.1              | ≈172.3            | ≈173.5            |
|               | Price    | $2.69/1M            | $9.29/1M          | $10.44/1M         |
| **Runner‑up** | Model    | **Gemini Hydrogen** | **Gemini Carbon** | **Gemini Carbon** |
|               | Platform | Antigravity         | Antigravity       | Antigravity       |
|               | Level    | Low                 | Low               | High              |
|               | ECI      | ≈162.2              | ≈166.7            | 169.1             |
|               | Price    | $3.17/1M            | $4.67/1M          | $22.80/1M         |
| **Backup**    | Model    | **Opus 5.5**        | **Fable 5.2**     | **Fable 5.2**     |
|               | Platform | Claude Code         | Claude Code       | Claude Code       |
|               | Level    | High                | High              | XHigh             |
|               | ECI      | ≈165.8              | ≈170.1            | ≈171.3            |
|               | Price    | $6.76/1M            | $14.20/1M         | $17.81/1M         |

Ranked for knowledge, medium complexity. Price: list $ per 1M tokens (3 in : 1
out), the output part scaled by the tokens the model writes at that level. ≈
estimated from the model's measured levels or its previous version's.

**Conversation:** New

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.136): Cost Pick was Haiku
> 5.5 · High; Balanced Pick was Opus 5.5 · High; Quality Pick was Opus 5.5 ·
> XHigh; Cost Runner-up was GPT-6.1 Terra; Balanced Runner-up was GPT-6.2 Sol;
> Quality Runner-up was GPT-6.3 Astra; Cost Backup was Gemini 3.8 Flash;
> Balanced Backup was Gemini Neon; Quality Backup was Gemini Neon.

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.135): Balanced Pick was
> Gemini 4 Argon · High; Balanced Runner-up was Opus 5.5; Quality Runner-up was
> Gemini 4 Argon; Balanced Backup was GPT-6.2 Sol; Quality Backup was GPT-6.2
> Sol.

> Ran 2026-12-27: Cost Backup — Opus 5.6 (supersedes Opus 5.5) on Claude Code;
> the session could not read its level.

**Model rationale:** Knowledge is PRIMARY and coding SECONDARY: guides that must
state each vendor's terms, limits and data flows exactly, a matrix generated
from metadata, and a small guarded data file with its tests. Complexity is
Medium — the shape is fixed and each fact comes from a provider's metadata or
its terms page — and nothing is novel. On the step alone, the Balanced Pick fits
best: GPT-6.3 Astra on Codex at Intelligence High, accurate on factual, cited
prose. The Cost Pick (GPT-6.2 Sol at High) risks a misstated term on pages users
rely on to stay within their licence, and the Quality Pick (GPT-6.3 Astra at
XHigh) adds depth that the generated matrix and the per-guide checklist make
unnecessary. New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step17-guides`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 17 is
       complete. You can now move
       on to Step 18." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 18.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - No guide, example or doctest holds a key, a licensed value
      or a real response: examples use `session_key` with a
      `Secret` read from a prompt, and every shown result is
      invented and labelled so, or a shape without values (the
      Licensed-data rule).
    - A referral link goes only to a data or software company and
      is labelled beside it; the test reads the built HTML, not
      only the source.
    - The docs build stays offline (sockets blocked); the matrix
      reads metadata only.
  </security>

  <context>
    pyeconomics. Phase 6. Step 17: premium-data guides and
    referral links.

    Current state (post-Phase-6 Step 16):

    - `docs/_ext/provider_pages.py` generates one reference page
      per provider; `docs/data/keys.md` covers the chain, the
      keyring and leaks; `docs/data/fallback.md` (Step 15) covers
      the tiers and `strict`; `docs/how-to/local-app.md` covers
      the settings page (Step 9); `AGENTS.md`'s Documentation
      rules govern executed examples (a `python` block runs, a
      `shell` block must stop at the data with exit 7 offline).
    - Every paid provider carries its terms, plans, credential
      parts, aliases and capabilities in its `ProviderInfo` (Steps
      8 to 16); the Bloomberg trademark and non-affiliation notice
      is the provider's own (Step 13).
    - ROADMAP §5 "No securities referrals" bars referral links to
      a broker-dealer, an investment adviser or an issuer of
      securities; Alpaca (a FINRA broker-dealer) and Interactive
      Brokers are documented without one. Read 2026-11-30:
      Financial Modeling Prep (recurring commissions) and EODHD
      (15% of referred payments) run cash referral programmes;
      Twelve Data's gives account credits only; none was found for
      Tiingo, Massive, Alpha Vantage, Finnhub or Nasdaq Data Link.
      A guide or a link is only for a provider on `main`: Financial
      Modeling Prep is not one (#509; written by Step 11,
      2026-12-22). Step 14 added `databento` (written by Step 14,
      2026-12-22): its guide says that Databento bills the account
      for each time-series request, that a bar is a UTC day of one
      dataset's trades and not an exchange's session, and that its
      agreement ends every use of the data with the account;
      whether Databento runs a referral programme was not read.
      Interactive Brokers is deferred (#519), so it has no guide.
      Step 16 added `openbb` (written by Step 16, 2026-12-25), a
      `byok` meta-provider with no key, host or limit of its own:
      each series carries the terms of the OpenBB source behind it.
      Its guide is `docs/data/openbb.md`, whose tables
      `tests/providers/test_provider_openbb.py` holds to the
      provider's own; the premium index links to it instead of a
      second guide under `docs/data/premium/`, and the matrix has
      its row. OpenBB sells no data, so it has no referral entry.

    Files to read (every file before drafting):
    - `AGENTS.md` (Documentation rules, Premium data rules);
      `docs/adr/0014-premium-data.md` (decision 19); ADR-0007.
    - `docs/_ext/provider_pages.py`, `docs/conf.py`,
      `docs/data/index.md`, `docs/data/keys.md`,
      `docs/data/fallback.md`, `docs/how-to/local-app.md`,
      `docs/notices.md`.
    - Every paid provider's module and its tests; `tests/docs/`
      (the guide and cross-link tests).
  </context>

  <goal>
    Every paid provider has a guide that tells a user how to use
    it within their licence and what stays on their machine; the
    capability matrix compares them all from metadata; referral
    links exist, labelled and guarded, switched off.
  </goal>

  <requirements>
    <requirement>
      Bloomberg is deferred (ADR-0014 decision 1, issue #444; Steps 12
      and 13 read Deferred). Skip every item below that needs the
      Bloomberg provider, its session transport, its catalog candidates,
      its consensus profile or a Terminal, build nothing for it, keep
      `blpapi` and xbbg in the derived banned list, and list what was
      skipped in the pull request. No Bloomberg guide is written, and
      the capability matrix lists the Bloomberg provider only once it
      exists.
    </requirement>

    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Permission close-out (added by Step 16, which ran on
      2026-12-25): the follow-ups of 2026-12-13 to the IMF (#311),
      the Cleveland Fed (#314) and CFA Institute (#315) had no
      answer on 2026-12-20; the Atlanta Fed (#313) granted its
      uses on 2026-12-14, and `gdpnow` stays library-only until
      its own reclassification pull request merges. If today is
      before 2027-01-12, do nothing here but copy this requirement,
      unchanged apart from its "added by" line, into the next
      Phase 6 step's task block in this step's pull request. On or
      after 2027-01-12: read the maintainer's mail first
      (`python -I C:\Users\Admin\.pyeconomics-mail\mail.py read
      <file> --full-after 2026-12-14`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is
      its own reclassification pull request, ADR-0005 rule 7);
      close each issue still unanswered as "no answer" (each
      issue's own rule), with a dated line in `permissions.md`.
      The source stays library-only.
    </requirement>

    <requirement>
      Carried Alpaca provider (added by Step 16, which ran on
      2026-12-25, from Step 10): Alpaca's 30-day advance written
      notice went by email on 2026-12-02 (UTC), so 30 days elapse on
      2027-01-01 (Alpaca Support replied 2026-12-02 that a library
      each user runs with their own credentials for personal analysis
      fits personal, non-commercial use; a multi-user or public app
      needs written approval). If this step runs on or after
      2027-01-01, include `alpaca` here (`https://data.alpaca.markets`,
      `/v2` US stock bars and `/v1beta3` crypto bars; two-part
      header credentials `APCA-API-KEY-ID` and `APCA-API-SECRET-KEY`
      via `Authentication.in_parts`; Basic 200/min, Algo Trader Plus
      10,000/min; `X-RateLimit-Limit`, `-Remaining` and `-Reset`;
      no referral link because Alpaca Securities LLC is FINRA CRD
      288202; synthetic cassettes, notices, docs and owner smoke),
      with its key in this step's kickoff request; otherwise carry
      this requirement into the next Phase 6 step's task block.
    </requirement>

    <requirement>
      Guides: `docs/data/premium/<provider>.md` for every paid
      provider, in the shape the goal names, each joined to
      `docs/data/premium/index.md`'s toctree and to
      `tests/docs/`'s lists; every terms statement carries the
      provider's terms page and the date its metadata records, and
      a test holds each guide's class, `llm_use` and storage lines
      to the metadata.
    </requirement>

    <requirement>
      The matrix: a Sphinx extension (or `provider_pages.py`'s
      index) generates the capability matrix from every installed
      provider's metadata at build time, offline; a test fails
      when a provider's metadata and its row differ.
    </requirement>

    <requirement>
      Referral links: `docs/data/referrals.toml` with
      `enabled = false` and one entry per vendor that runs a
      referral programme and is a data or software company; a docs
      extension renders an entry, when enabled, as a link followed
      by "(referral link)"; `tests/docs/test_referrals.py` refuses
      an entry whose provider is on the declared list of
      broker-dealers, investment advisers and issuers (Alpaca and
      Interactive Brokers among them), any category but `data` or
      `software`, and, with the switch on in a test build, any
      rendered link without its label.
    </requirement>

    <requirement>
      `docs/data/index.md` and the README's data section point to
      the premium guides; a changelog entry under `[Unreleased]`.
    </requirement>

    <requirement>
      Filepath comment: every new Python file gets the three-line
      header (CPY001); TOML starts with `# <path>`.
    </requirement>
  </requirements>
</task>
```

### Step 17 acceptance criteria

- Every paid provider has a guide in the shared shape, held to its metadata by a
  test, and the documentation builds with warnings as errors.
- The capability matrix is generated from metadata and fails its test when a row
  and its provider differ.
- `docs/data/referrals.toml` ships with `enabled = false`; its test refuses a
  broker-dealer, adviser or issuer, any other category and any unlabelled link.
- **Deployed & verified:** Read the Docs' build of `latest` for this step's
  merge commit passed, and `https://docs.pyeconomics.dev/en/latest/` serves the
  premium index, the matrix and one guide per paid provider, with no referral
  link on any page.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — and no guide, example or doctest holds a key or a
  licensed value.

## Step 18 — Release: the Next Minor ✅

**Status:** Complete — PR #624 (2026-12-31)

> **Goal:** Ship Phase 6 as the next free minor release, expected `1.1.0`
> (ROADMAP §4 6.6; §5 "Release & tagging"; ADR-0014 decision 21): `1.1.0` if no
> Phase 7 batch release has taken it, otherwise the next unused minor, which
> this roadmap calls `1.Y.0`. Run one dogfooding round on staging and the local
> app, with the settings page's task, to the protocol's rules (no open Blocker
> or High, no drop in the median against the last recorded round). Run every
> batch-1 provider's owner smoke with the maintainer's test keys and the
> Bloomberg owner smoke on the Terminal machine, recording pass or fail only.
> Rehearse the exact candidate as `v1.Y.0.devN` on TestPyPI, with clean installs
> of each provider extra; then set `1.Y.0`, write `docs/releases/1.Y.0.md` and
> the dated changelog section, regenerate the released-id ledgers, tag `v1.Y.0`,
> and verify both distributions on PyPI with attestations, the GitHub release,
> the MCP Registry, Read the Docs `stable` with the premium-data guides, and
> production — whose deploy promotes staging's image through data, API and site,
> whose `/version` reports `1.Y.0`, and whose image holds no vendor SDK.
> Production also gets the carried changes of Steps 3 to 6, which this step
> verifies there. Parent: ROADMAP §4 6.6; §5 "Release & deployment strategy",
> "Design & UX quality"; ADR-0003; ADR-0013 decisions 4 and 18; ADR-0014
> decision 21.

**Branch:** `feature/phase06-step18-release`

**Deploys:** PyPI (`pyeconomics` and `pyeconomics-app` `1.Y.0`, with
`v1.Y.0.devN` on TestPyPI first), the GitHub release, the MCP Registry entry,
Read the Docs `stable`, and production (API, snapshot job and site) through
`deploy-production.yml` on the tag — every one verified below.

|               |          | Cost              | Balanced          | Quality           |
| ------------- | -------- | ----------------- | ----------------- | ----------------- |
| **Pick**      | Model    | **Opus 5.6**      | **Opus 5.6**      | **Opus 5.6**      |
|               | Platform | Claude Code       | Claude Code       | Claude Code       |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈169.9            | ≈172.3            | ≈173.5            |
|               | Price    | $6.28/1M          | $6.71/1M          | $7.26/1M          |
| **Runner‑up** | Model    | **GPT-6.3 Astra** | **GPT-6.3 Astra** | **GPT-6.3 Astra** |
|               | Platform | Codex             | Codex             | Codex             |
|               | Level    | Low               | High              | XHigh             |
|               | ECI      | ≈169.9            | ≈172.3            | ≈173.5            |
|               | Price    | $8.57/1M          | $9.29/1M          | $10.44/1M         |
| **Backup**    | Model    | **Gemini Neon**   | **Gemini Neon**   | **Gemini Neon**   |
|               | Platform | Antigravity       | Antigravity       | Antigravity       |
|               | Level    | Medium            | High              | XHigh             |
|               | ECI      | ≈168.5            | ≈169.7            | 170.9             |
|               | Price    | $9.08/1M          | $10.29/1M         | $20.05/1M         |

Ranked for agentic, high complexity. Price: list $ per 1M tokens (3 in : 1 out),
the output part scaled by the tokens the model writes at that level. ≈ estimated
from the model's measured levels or its previous version's.

**Conversation:** New

> Ran 2026-12-31: Cost Pick at Low, Balanced Pick at High or Quality Pick at
> XHigh — Opus 5.6 (the session could not read its level).

> Settings updated 2026-12-31: was GPT-6.3 Astra · High (Balanced Pick). Opus 5.6
> is every column's Pick in roadmodel's live ladder, where the release ran.

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.136): Cost Pick was GPT-6.2
> Sol · Medium; Balanced Pick was GPT-6.2 Sol · XHigh; Quality Pick was Opus 5.5
> · XHigh; Balanced Runner-up was Sonnet 5.5; Quality Runner-up was GPT-6.3
> Astra; Cost Backup was Gemini Hydrogen; Balanced Backup was Gemini Hydrogen.

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.135): Cost Pick was Gemini
> 4 Carbon · Low; Balanced Pick was Sonnet 5.5 · XHigh; Cost Runner-up was
> GPT-6.2 Sol; Balanced Runner-up was Gemini 4 Argon; Quality Runner-up was
> GPT-6.2 Astra; Cost Backup was Sonnet 5.5; Balanced Backup was GPT-6.2 Sol;
> Quality Backup was Gemini 4 Argon.

**Model rationale:** Agentic is PRIMARY and knowledge SECONDARY: a release run
across TestPyPI, PyPI, GitHub, the MCP Registry, Read the Docs and production, a
dogfooding round with fresh evaluators, owner smoke runs and release notes.
Complexity is High because a PyPI upload is permanent and production changes for
everyone, and the evidence spans every surface; it is not novel, since Phase 5
ran the same pipeline three times. On the step alone, the Balanced Pick fits
best: GPT-6.3 Astra on Codex at Intelligence High, steady across a long,
approval-gated tool run with careful checks at each stage. The Cost Pick
(GPT-6.3 Astra at Low) trades verification depth for price on an irreversible
step, and the Quality Pick (GPT-6.3 Astra at XHigh) adds reasoning the release's
checklists make unnecessary. New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step18-release`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 18 is
       complete. You can now move
       on to Step 19." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Step 19.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO:
    - Publishing stays OIDC Trusted Publishing with attestations
      from the protected `testpypi` and `pypi` environments; no
      token is created or stored.
    - The owner smoke runs print no value (decision 9):
      `scripts/byok_smoke.py` with the maintainer's keys from the
      keyring, and the Bloomberg smoke on the Terminal machine,
      report case names, pass or fail, counts and types only; the
      PR records only that.
    - Image inspection: the production image's installed
      distributions hold none of the banned list Step 8 derives
      (every non-hosted provider's client, `blpapi` included),
      checked on the digest production runs.
    - Through production, a series request naming each `byok` or
      `premium-local` provider answers 403 `licence-refused`
      before any request.
    - The dogfooding harness sends no credential to any origin but
      the site's (#407's pattern), and no evaluator reads a
      picture outside the allowed folders.
  </security>

  <context>
    pyeconomics. Phase 6. Step 18: the release.

    Current state (post-Phase-6 Step 17):

    - `main` is at `1.Y.0.devN` (Step 1 moved it to `1.1.0.dev1`;
      a Phase 7 batch release moves it on). Every Phase 6 step has
      left `main` releasable: changelog entries under
      `[Unreleased]`, `docs/public-api.md` and its fingerprint
      current.
    - `release.yml` publishes both distributions on a `v*` tag
      (`.devN` to TestPyPI); `deploy-production.yml` runs on a
      `v*` tag that is not `.devN` (four jobs in the protected
      `production` environment, which the maintainer approves, or
      which the agent approves through the API after the
      maintainer says "deploy" in chat); `mcp-registry.yml` runs
      on the published release; Read the Docs builds `stable` from
      the greatest stable tag.
    - Production runs `1.0.0` (or a Phase 7 release); Steps 3 to 6
      changed the snapshot writer, the New York Fed disclaimer,
      the privacy page's switch, the providers and the transport,
      verified on staging only.
    - The last recorded dogfooding round is in
      `docs/design/rounds/` (Phase 5's production round, median
      7.38, or a later one); Step 9 added the settings page's task
      to `docs/design/dogfooding.md`.
    - Safe TestPyPI installs use `--find-links` for the
      rehearsal's files and PyPI for dependencies, never TestPyPI
      as an index for everything.

    Files to read (every file before drafting):
    - `AGENTS.md` (the step lifecycle, Premium data rules, Design
      rules); `docs/adr/0014-premium-data.md` (decision 21);
      ADR-0003.
    - `docs/releases/1.0.0.md`, `docs/releases/1.0.0-readiness.md`
      (shape only), `CHANGELOG.md`, `docs/public-api.md`.
    - `.github/workflows/release.yml`, `deploy-production.yml`,
      `mcp-registry.yml`, `release-smoke.yml`;
      `docs/operations/production.md`.
    - `scripts/release_ledger.py`,
      `src/pyeconomics/data/_released.py`,
      `src/pyeconomics/core/_released.py`.
    - `docs/design/dogfooding.md`,
      `docs/design/rounds/summary.md`, `web/tests/dogfood/`.
    - `scripts/byok_smoke.py`, the Bloomberg smoke script (Step
      12), `scripts/verify_launch.py` (checks to reuse).
  </context>

  <goal>
    `1.Y.0` of both distributions is on PyPI and is what
    `pip install pyeconomics` gives, with every provider extra
    installing cleanly; production, the MCP Registry and Read the
    Docs serve it; every paid provider passed its owner smoke; the
    site passed its dogfooding round; and no vendor SDK or
    licensed value reached anything pyeconomics hosts.
  </goal>

  <requirements>
    <requirement>
      Bloomberg is deferred (ADR-0014 decision 1, issue #444; Steps 12
      and 13 read Deferred). Skip every item below that needs the
      Bloomberg provider, its session transport, its catalog candidates,
      its consensus profile or a Terminal, build nothing for it, keep
      `blpapi` and xbbg in the derived banned list, and list what was
      skipped in the pull request. No Bloomberg owner smoke runs, and
      the release notes say the Bloomberg provider is deferred to issue
      #444.
    </requirement>

    <requirement>
      Permission close-out (added by Step 17, which ran on
      2026-12-27): the follow-ups of 2026-12-13 to the IMF (#311),
      the Cleveland Fed (#314) and CFA Institute (#315) had no
      answer on 2026-12-20; the Atlanta Fed (#313) granted its
      uses on 2026-12-14, and `gdpnow` stays library-only until
      its own reclassification pull request merges. If today is
      before 2027-01-12, do nothing here but copy this requirement,
      unchanged apart from its "added by" line, into the next
      Phase 6 step's task block in this step's pull request. On or
      after 2027-01-12: read the maintainer's mail first
      (`python -I C:\Users\Admin\.pyeconomics-mail\mail.py read
      <file> --full-after 2026-12-14`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is
      its own reclassification pull request, ADR-0005 rule 7);
      close each issue still unanswered as "no answer" (each
      issue's own rule), with a dated line in `permissions.md`.
      The source stays library-only.
    </requirement>

    <requirement>
      The Alpaca provider stays out of this release (the maintainer,
      2026-12-30), although its 30-day notice ends on 2027-01-01. Do
      not add `alpaca` here, whatever the date, and do not carry it
      into Step 19: it follows the release in a pull request of its
      own. What that pull request needs is in "Carried over during
      execution" at the end of this roadmap.
    </requirement>

    <requirement>
      From Step 17 (2026-12-27), the premium guides. The README links
      them under `latest`, because `stable` lacks them until this
      release: change that one link to `stable` with the version. This
      step ships no new paid provider, so it adds no guide. If the
      maintainer turns referral links on, that is a pull request of its
      own, which puts the link the vendor issued to Pyeconomics LLC in
      `docs/data/referrals.toml`: the
      documentation build refuses the programme's page in its place.
      EODHD (15% of referred payments, read 2026-12-27) is the one
      entry; no programme was found for Tiingo, Nasdaq Data Link or
      Databento.
    </requirement>

    <requirement>
      Carried from Step 5 (#158): the release notes' upgrade notes say
      that `econometrics.time_series`'s default profile now binds US
      headline and core PCE inflation (`us.inflation.pce.yoy`,
      `us.inflation.pce_core.yoy`), whose window may span October 2025,
      and that the former default, CPI inflation and the unemployment
      rate, is the `us_cpi_unemployment` profile: a script that binds
      the default profile now reads other series, and one that wants
      the old pair passes `profile="us_cpi_unemployment"`. The model's
      version did not move.
    </requirement>

    <requirement>
      Read all files listed in context before making any changes.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer with each
      action and its effect, in order: run the Bloomberg owner
      smoke on the Terminal machine and report its summary lines;
      confirm the batch-1 test keys are in the keyring for
      `scripts/byok_smoke.py`; approve the merge; push
      `v1.Y.0.devN` and then `v1.Y.0`; approve `testpypi`, `pypi`,
      production's four jobs (or say "deploy" so the agent
      approves them) and `mcp-registry`; publish the GitHub
      release; and decide whether referral links stay off
      (ADR-0014 decision 19; off unless the maintainer says
      otherwise). Record the approvals, never a value, in the PR.
    </requirement>

    <requirement>
      Owner smoke: `scripts/byok_smoke.py` for every batch-1
      provider (and each batch-2 provider Step 14 shipped) with
      the maintainer's test keys, and the Bloomberg smoke on the
      Terminal machine; the PR records a table of provider, cases
      and pass or fail. A failure is a bug fixed on its own branch
      before the tag, never waived.
    </requirement>

    <requirement>
      Dogfooding: run the harness on staging and against the local
      app (`npm run dogfood`, the protocol unchanged except for
      Step 9's dated addition), then one round of fresh evaluators
      to `docs/design/dogfooding.md`'s rules, recorded in
      `docs/design/rounds/phase06.md` and the summary. A Blocker
      or High is fixed before the tag; Medium and Low findings
      become issues; the median may not drop below the last
      recorded round's.
    </requirement>

    <requirement>
      Version and records: set every version file to `1.Y.0.devN`
      for the rehearsal and `1.Y.0` for the release
      (`tests/unit/test_app_version.py`); `docs/releases/1.Y.0.md`
      (premium data first: the providers, the framework,
      Bloomberg, the fallback policy, OpenBB, the carried fixes;
      what never leaves the user's machine; upgrade notes);
      `CHANGELOG.md` `[1.Y.0] - <date>`;
      `scripts/release_ledger.py` adds every new provider and
      concept id with `1.Y.0`; `docs/public-api.md`'s fingerprint
      in the changelog. Phase 7's merged work since the last
      release is listed under its own heading.
    </requirement>

    <requirement>
      Rehearsal, before this step's pull request merges: with
      `main`'s head at `1.Y.0.devN` (the dogfooding and smoke
      fixes merged), tag it `v1.Y.0.devN`, so the rehearsal
      differs from the release only in the version and the
      records; TestPyPI holds both files with attestations; in
      fresh virtual environments on Windows and Linux, install
      from the rehearsal's files with `--find-links` and PyPI for
      dependencies, once plain and once with each provider extra
      (`[bloomberg]`, each batch-2 extra, `[openbb]`), run
      `pyeconomics --version`, a model, `pyeconomics data sources`
      and `pip show` on each extra, and confirm `[bloomberg]`
      installs no `blpapi` and no file names Bloomberg's index. A
      failure is a NO-GO: fix it on a `fix/` branch, move to the
      next `.devN`, rehearse again.
    </requirement>

    <requirement>
      Release: tag `v1.Y.0`; after `release.yml`, compare PyPI's
      files with the local builds; approve production's jobs;
      publish the GitHub release (which runs `mcp-registry.yml`);
      confirm Read the Docs `stable` serves `1.Y.0` with the
      premium-data guides.
    </requirement>

    <requirement>
      Filepath comment: every new file gets its repo-relative path
      as the first line where the type allows.
    </requirement>
  </requirements>
</task>
```

### Step 18 acceptance criteria

- Every batch-1 provider, each batch-2 provider Step 14 shipped and the
  Bloomberg provider passed its owner smoke, recorded as pass or fail only.
- One dogfooding round on staging and the local app found no open Blocker or
  High, held the median at or above the last round's, and is recorded with its
  issues.
- The `v1.Y.0.devN` rehearsal installed cleanly from TestPyPI with each provider
  extra on Windows and Linux, and `[bloomberg]` brought no `blpapi` and named no
  index.
- `docs/releases/1.Y.0.md`, the dated changelog section, the regenerated ledgers
  and `docs/public-api.md` are on `main`.
- **Deployed & verified:** `pip install pyeconomics` in a fresh environment
  gives `1.Y.0` with attestations on both files, and each provider extra
  installs from PyPI; production's `/version` reports `1.Y.0` and the tag's SHA;
  the production image's distributions hold nothing on the derived banned list;
  through production, a series naming each paid provider answers 403
  `licence-refused`, the New York Fed concept page shows its disclaimer as
  static HTML, the privacy page carries the switch, and the first scheduled
  snapshot run after the deploy succeeded; the MCP Registry lists `1.Y.0`; Read
  the Docs `stable` serves `1.Y.0` and the premium-data guides.
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff — secret/PII scan clean, SAST clean,
  dependency audit clean — both distributions carry attestations from Trusted
  Publishing, no owner smoke printed a value, and no vendor SDK is in the
  production image.

## Step 19 — QA and Verification Script

**Status:** Not started

> **Goal:** Package the phase's verification into `scripts/verify-phase06.sh`,
> with its twin `scripts/verify_phase06_live.py` and
> `tests/repo/test_phase06.py`, in the eight modes Phase 5's script defines
> (`--fast`, `--python`, `--node`, `--container`, `--security`, `--live`,
> `--all`, `--post`): about 70 static checks across Steps 1 to 18, five
> self-checks and the V1–V19 matrix. Write `docs/phase06-qa-findings.md` (every
> finding, its class, its guard and its destination; the acceptance audit
> against ROADMAP §4 Phase 6; the pre-ship owners for Phase 7, Phase 8 or
> later). Add `06` to both jobs of `.github/workflows/phase-verify.yml`, make
> them required (preserving Phase 7's `07` if it is there), dispatch a
> providers-live run inside the eight-day window, run the canonical `--post`
> (which nests `verify-phase05.sh --post`, and through it every earlier
> phase's), and mark Phase 6 complete here and in the parent roadmap. Parent:
> ROADMAP §5 "Defect handling & triage", "Operations & observability strategy";
> the template's QA step.

**Branch:** `feature/phase06-step19-verify`

**Deploys:** nothing beyond merge — the CI matrix entry is live on merge, and
the branch protection change makes it required.

|               |          | Cost                | Balanced          | Quality           |
| ------------- | -------- | ------------------- | ----------------- | ----------------- |
| **Pick**      | Model    | **GPT-6.2 Sol**     | **GPT-6.3 Astra** | **GPT-6.3 Astra** |
|               | Platform | Codex               | Codex             | Codex             |
|               | Level    | High                | Medium            | High              |
|               | ECI      | ≈166.1              | ≈171.1            | ≈172.3            |
|               | Price    | $2.69/1M            | $8.58/1M          | $9.29/1M          |
| **Runner‑up** | Model    | **Gemini Hydrogen** | **Sonnet 5.5**    | **Fable 5.2**     |
|               | Platform | Antigravity         | Claude Code       | Claude Code       |
|               | Level    | Low                 | Medium            | High              |
|               | ECI      | ≈162.2              | ≈162.4            | ≈170.1            |
|               | Price    | $3.17/1M            | $3.18/1M          | $14.20/1M         |
| **Backup**    | Model    | **Sonnet 5.5**      | **Gemini Carbon** | **Gemini Neon**   |
|               | Platform | Claude Code         | Antigravity       | Antigravity       |
|               | Level    | Medium              | Low               | High              |
|               | ECI      | ≈162.4              | ≈166.7            | ≈169.3            |
|               | Price    | $3.18/1M            | $4.67/1M          | $10.29/1M         |

Ranked for coding, medium complexity. Price: list $ per 1M tokens (3 in : 1
out), the output part scaled by the tokens the model writes at that level. ≈
estimated from the model's measured levels or its previous version's.

**Conversation:** New

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.136): Cost Pick was GPT-6.2
> Sol · Medium; Balanced Pick was Opus 5.5 · Medium; Quality Pick was Opus 5.5 ·
> High; Cost Runner-up was Gemini 3.8 Flash; Balanced Runner-up was GPT-6.2 Sol;
> Quality Runner-up was Gemini Neon; Balanced Backup was Gemini Neon; Quality
> Backup was GPT-6.3 Astra.

> Settings updated 2026-12-21 (rerank, roadmodel 0.2.135): Cost Pick was Gemini
> 3.8 Flash · Medium; Balanced Pick was Gemini 4 Carbon · Low; Quality Pick was
> Gemini 4 Argon · High; Cost Runner-up was GPT-6.2 Sol; Balanced Runner-up was
> Opus 5.5; Quality Runner-up was Opus 5.5; Balanced Backup was GPT-6.2 Sol;
> Quality Backup was GPT-6.2 Sol.

**Model rationale:** Coding is PRIMARY and agentic SECONDARY: the mechanical
translation of `verify-phase05.sh` into this phase's deliverables, a findings
rollup, a matrix entry and a branch-protection change, then a canonical `--post`
that runs every earlier phase's verification. Complexity is Medium — the pattern
is fixed and each check is a grep or a test — and nothing is novel. On the step
alone, the Quality Pick fits best: GPT-6.3 Astra on Codex at Intelligence High,
because Phase 5's canonical `--post` found a real defect in each of its first
five runs, and diagnosing a failure across five phases' checks needs more depth
than the Balanced Pick's Medium setting. The Balanced Pick (GPT-6.3 Astra at
Medium) suits the translation itself, and the Cost Pick (GPT-6.2 Sol at High)
suits nothing beyond it. New conversation per phase-boundary hygiene.

```xml
<task>
  <lifecycle>
    This step MUST follow all six
    stages, in order. Stages 1, 3,
    4, 5, 6 are AS BINDING as any
    `<requirement>` below. Do not
    emit the Stage 6 completion
    line until the PR is merged and
    every acceptance criterion for
    this step is affirmatively met.

    1. CREATE THE BRANCH. Before
       any Read / Edit / Bash, run
       `git checkout -b
       feature/phase06-step19-verify`
       from a clean, up-to-date
       `main`. The exact branch
       name is in this step's
       `**Branch:**` line above.
       If the Worktree rule
       applies, use `git fetch
       origin && git worktree add
       -b <branch> <path>
       origin/main` instead, then
       bootstrap the worktree.

    2. WORK ON THE BRANCH. All
       commits land here. `main`
       is protected with
       `enforce_admins: true` —
       direct pushes will be
       rejected.

    3. OPEN THE PR, THEN MARK THE
       STEP. `gh pr create --base
       main --head <branch>` with a
       Conventional Commits title
       and a body that references
       this roadmap step and its
       acceptance criteria. One PR
       per step. Then, in this
       roadmap file: set this
       step's `**Status:**` line
       (directly under its heading)
       to `Complete — PR #<n>
       (<YYYY-MM-DD>)`, append ` ✅`
       to the step's `## Step`
       heading, and set its
       Summary Table Status cell to
       `Complete — PR #<n>`. If a
       sibling parallel PR merged
       first, rebase onto
       `origin/main` preserving
       other steps' marks. Commit
       that edit on the step
       branch and push — the PR
       carries its own completion
       mark, so the roadmap on
       `main` marks this step
       complete exactly when the PR
       merges (Status rule). Same
       commit: on the phase's first
       step (while still `Not
       started`), set this roadmap's
       phase-level `**Status:**`
       (under its title) and the
       parent project roadmap's
       Phase 6 `**Status:**` to
       `In progress`; on the final
       step (all siblings Complete
       on `origin/main`), both to
       `Complete`, with ` ✅`
       appended to this roadmap's
       `# ` title and to the
       parent's `### Phase 6`
       heading.

    4. WAIT FOR GREEN CHECKS, THEN
       SQUASH-MERGE. Every required
       check must pass. If the PR
       falls behind main, refresh
       with `gh pr update-branch
       --rebase` — never merge main
       into the branch
       (`required_linear_history:
       true`). Once green:
       `gh pr merge <PR> --squash
       --delete-branch` (in a
       linked worktree, omit
       `--delete-branch` so git does
       not try to check out `main`).
       If this step's `**Deploys:**`
       line names a surface, the
       merge is not the finish
       line: run the Deployed &
       verified check against the
       target environment before
       declaring the step complete.

    5. RETIRE THE BRANCH. Sync
       local: `git switch main &&
       git pull --ff-only origin
       main && git fetch --prune
       origin`. Prune any local
       `[gone]` branches. If the
       step ran in a worktree,
       remove ONLY this worktree
       from outside it FIRST (`git
       worktree remove <path>`),
       leaving sibling worktrees
       untouched, then bring the
       primary tree to
       `origin/main` when it has
       no uncommitted edits and is
       on `main` (`pull --ff-only`)
       or detached at a commit
       `origin/main` contains
       (`checkout --quiet --detach
       origin/main`); otherwise
       leave it and say so before
       the completion line.

    6. DISPOSE OF EVERY FINDING,
       DECLARE COMPLETION, THEN
       NEW CONVERSATION. First
       send every finding this
       step surfaced to its
       destination (Triage rule):
       a note for a later step →
       edit that step's <task>
       block now; spec rot → edit
       this roadmap now; a bug →
       fixed in-step or an issue
       number; a judgement call in
       the diff → the PR body; a
       process lesson → written
       where the next conversation
       reads it. A finding you can
       only describe is NOT
       disposed of, and counts as
       an unmet criterion. Only
       once the PR is merged — and
       `main` therefore carries
       this step's `Complete`
       Status line — every
       acceptance criterion is
       affirmatively met, and every
       finding has a destination,
       say so plainly: end your
       final response with an
       explicit, unhedged
       completion line — verbatim
       shape "Step 19 is
       complete. Phase 6 is
       complete. You can now move
       on to Phase 7." That
       line is the LAST line of
       the response. NOTHING
       follows it — no "Follow-ups
       (non-blocking)", "Notes",
       "Next", "worth a glance",
       or suggested improvements.
       A short ledger may PRECEDE
       it, one entry per finding
       naming its destination
       (issue #, file edited, PR
       body) — never an open item.
       If any criterion is unmet
       or any finding has no
       destination, state plainly
       that the step is NOT
       complete, name what is
       outstanding, and omit the
       completion line. "Done"
       means done. Then, for
       phase-boundary hygiene, the
       operator closes this
       session and opens a fresh
       one before Phase 7.
  </lifecycle>

  <security>
    Security is a gate on THIS
    step, not a later phase. It is
    AS BINDING as any
    `<requirement>` below. Before
    the Stage-2 commit, this
    step's work MUST pass the
    local, fail-closed security
    gate — the SAME gate wired
    into the pre-commit hook and
    re-run in CI:

    1. SECRET / PII SCAN. No
       credentials, API keys,
       tokens, or real PII in the
       diff (gitleaks /
       detect-secrets or the
       project's equivalent).
       Secrets go in the secrets
       manager, never in source or
       committed env files.

    2. SAST. No new injection,
       unsafe deserialization,
       weak crypto, path
       traversal, or unsafe-eval
       pattern (bandit / semgrep /
       eslint-plugin-security per
       the stack). Suppress a
       finding ONLY with an inline
       justification comment.

    3. DEPENDENCY AUDIT. Any new
       or bumped dependency passes
       the audit (pip-audit / npm
       audit / osv-scanner); no
       known-vulnerable, yanked,
       or typo-squatted package.

    4. SENSITIVE-DATA REVIEW.
       Whatever this step touches
       stays least-privilege,
       encrypted in transit + at
       rest, and out of logs and
       client bundles. If the step
       adds a data path, name how
       PII/secrets are protected.

    A finding blocks the commit —
    fix it in this step, do not
    defer. Do not declare the step
    complete until the gate is
    clean. This is the safety net
    that stops a security issue
    from reaching the branch, the
    PR, or `main`.

    THIS STEP ALSO AUTHORS the `--security` verify mode, so its
    own diff must still pass the gate before commit. At least one
    static check confirms the gate is wired and not bypassed (the
    hooks, the CI security jobs, no PEM header or `AKIA` prefix
    under the phase's paths), and one confirms the licensed-data
    boundary: no cassette under a `byok` or `premium-local`
    provider is unmarked synthetic, no workflow environment holds
    a vendor key, and the container check's banned list is
    derived. `--live` and `--post` read no secret's value and
    print none.
  </security>

  <context>
    pyeconomics. Phase 6. Step 19: QA and the verification script.

    Steps 1 through 17 have been implemented: `1.Y.0` is on PyPI
    and in production. Now create the verification script, the QA
    findings document and the CI matrix update.

    Reference scripts (pattern templates):
    - `scripts/verify-phase05.sh` (closest precedent: modes, the
      record / check / vcheck / vstatic helpers, the bash guard,
      the status-keeping trap, the summary ending in
      `RESULT: PASS`), `scripts/verify_phase05_live.py`,
      `tests/repo/test_phase05.py`.
    - `scripts/verify-phase04.sh` (secondary reference).

    Phase 6 deliverables to verify (about 70 static checks across
    Steps 1 to 18, plus 5 self-checks):

    Step 1 (baseline) — this roadmap and the kit tracked; one
    `setup-uv` version and its test; the gitleaks credential-URL
    rule and its planted test; no yanked pin in `uv.lock` and the
    `lock-yanked` hook; pip-audit's `--timeout`; no Wheel-rule
    marker left (`arch>=9.0`, the `fuzz` group unmarked); the
    parallel-phase rule in `AGENTS.md`. The QA findings give #438
    (the OpenSSF Best Practices badge, which the maintainer
    recorded for later at Step 1) its disposition. Step 2 (ADR-0014) —
    Accepted, indexed, linked from the parent roadmap where it
    amends it. Step 3 (operations) — every rollback step names
    `cancelled()` and its test; the writer's per-provider deadline
    and its test; the production runbook's monitor row; the
    staging suite's per-origin headers; the New York Fed
    disclaimer's dist test; the switch's tests. Step 4 (hardening)
    — the cache's version field and schema; the body-kind check
    and its contract cases; the live workflow's rerun; the
    empty-window contract case. Step 5 (long histories) — BLS's
    windowed read; CBO's historical file; the declared vintage
    start; the time-series profile's record. Step 6 (proxies and
    Pyodide) — the transport's proxy path and its loopback tests;
    the `proxy` setting; the Pyodide refusal script in the
    `pyodide` job. Step 8 (framework) — credentials in parts,
    session keys and aliases; plans and `data/usage/` on
    `IO_MODULES`; the `quota-exceeded` row and guide; the terms
    notice; `cache_licensed`; `scripts/byok_smoke.py`; the derived
    banned list; providers-live's class skip; `AGENTS.md`'s
    Premium data rules. Step 9 (settings) — `server/local_keys.py`
    and its guards' tests; the app-only page and the flavour dist
    tests; the network-log and canary tests; the protocol's dated
    task. Steps 10 and 11 (batch 1) — each provider's entry point,
    class, terms, notice row, synthetic cassettes, docs page and
    owner-smoke record. Steps 12 and 13 (Bloomberg) — the session
    transport's lazy import only in `data/transport/bloomberg.py`;
    Windows-only platforms; `premium-local` and `forbidden`; the
    budget's refusal test; the `bloomberg-sdk` job; the mapping
    ledger; the consensus profile; no index in any metadata. Step
    14 (batch 2) — each shipped provider as for batch 1, each
    deferred one's issue. Step 15 (fallback) — `Tier.VENDOR` and
    the order rule; `strict` in `SERIES_OPTIONS`;
    `docs/data/fallback.md`; the MCP evaluation page. Step 16
    (OpenBB) — the meta-provider and its class table; the
    extension's entry point; the OpenBB CI job. Step 17 (guides) —
    a guide per provider; the capability matrix;
    `docs/data/referrals.toml` off and its test. Step 18 (release)
    — `v1.Y.0` on `main`; the dated changelog; the release notes;
    the regenerated ledgers; the dogfooding record. Step 19
    self-checks — `verify-phase06.sh` executable and indexed;
    `docs/phase06-qa-findings.md`; this roadmap; both matrices
    include `06`; the credential backstop and the licensed-data
    boundary.

    Files to read:
    - `scripts/verify-phase05.sh`,
      `scripts/verify_phase05_live.py`,
      `tests/repo/test_phase05.py`.
    - `docs/phase05-qa-findings.md` (the rollup's shape) and every
      Phase 6 pull request body (the findings to roll up).
    - All Phase 6 implementation files from Steps 1 to 18.
  </context>

  <goal>
    Create `scripts/verify-phase06.sh` with about 70 static
    deliverable checks, 5 self-checks and the V1–V19 matrix in
    eight modes; its twin and live helper;
    `docs/phase06-qa-findings.md`; matrix entry `06`, required;
    and the phase marked complete.
  </goal>

  <requirements>
    <requirement>
      Bloomberg is deferred (ADR-0014 decision 1, issue #444; Steps 12
      and 13 read Deferred). Skip every item below that needs the
      Bloomberg provider, its session transport, its catalog candidates,
      its consensus profile or a Terminal, build nothing for it, keep
      `blpapi` and xbbg in the derived banned list, and list what was
      skipped in the pull request. `scripts/verify-phase06.sh` keeps
      only the Bloomberg checks that hold without the provider (no
      `blpapi` or extra index in published metadata, the banned list in
      the image), and V12 and V13 read deferred.
    </requirement>

    <requirement>
      Permission close-out (added by Step 18, which ran on
      2026-12-31): the follow-ups of 2026-12-13 to the IMF (#311),
      the Cleveland Fed (#314) and CFA Institute (#315) had no
      answer on 2026-12-20; the Atlanta Fed (#313) granted its
      uses on 2026-12-14, and `gdpnow` stays library-only until
      its own reclassification pull request merges. If today is
      before 2027-01-12, do nothing here but copy this requirement,
      unchanged apart from its "added by" line, into the next
      Phase 6 step's task block in this step's pull request. On or
      after 2027-01-12: read the maintainer's mail first
      (`python -I C:\Users\Admin\.pyeconomics-mail\mail.py read
      <file> --full-after 2026-12-14`); record any reply in
      `docs/operations/permissions.md` and its issue (a grant is
      its own reclassification pull request, ADR-0005 rule 7);
      close each issue still unanswered as "no answer" (each
      issue's own rule), with a dated line in `permissions.md`.
      The source stays library-only.
    </requirement>

    <requirement>
      Read `scripts/verify-phase05.sh` end to end for structure,
      flag parsing, output format, the record / check / vcheck /
      vstatic conventions and the final summary. Mirror it
      exactly, including the bash guard and the trap, so the Phase
      6 script reads as Phase 5's does in CI logs.
    </requirement>

    <requirement>
      Kickoff, ONE batched request to the maintainer: approve the
      merge and the branch-protection change that requires
      `phase-verify-fast (06)` and `phase-verify-security (06)`
      (28 strict checks, or 30 with Phase 7's `07`).
    </requirement>

    <requirement>
      Modes: `--fast` (static checks only, CI-safe on Ubuntu,
      under 30 seconds); `--python` (the suite with the floors,
      parity, the docs build, both package builds and their
      allowlists, the cassette scan); `--node` (`web/`'s checks,
      the local suite with the settings page, `tools/node/`);
      `--container` (the image build and smoke with the derived
      banned list); `--security` (the whole-tree gate, licences
      for Python and the bundle, npm audit for both projects, the
      headers check); `--live` (GitHub: required checks,
      environments, no repository secret and no vendor key in any
      environment; staging and production through their edges,
      each paid provider refused with 403; PyPI for both
      distributions at `1.Y.0` with attestations; the MCP
      Registry; Read the Docs `stable`; the newest deploy, release
      and providers-live runs); `--all`; `--post` (all, live,
      clean installs of `1.Y.0` with each provider extra, the
      Phase 6 alarm evidence, `verify-phase05.sh --post`, and
      `gh pr checks`).
    </requirement>

    <requirement>
      The V-matrix: V1–V18, one per step (static checks, the
      step's suite slice, its live check where it deployed), and
      V19 — CI integration and security: `--fast` green on Ubuntu;
      the matrix includes `06`; every static check passes;
      `--security` exits 0; Phases 1–5 green and their `--post`
      passing; `main`'s required checks; the environments hold no
      vendor key. Mirror Phase 5's V-section format in this
      roadmap's Post-Implementation Verification.
    </requirement>

    <requirement>
      `docs/phase06-qa-findings.md`: a rollup per step (findings,
      class, guard, destination), the cross-phase narrowing with
      its addendum lines, the alarm evidence (Step 3's monitor,
      seen to fire), the acceptance audit against ROADMAP §4 Phase
      6's criteria (with ADR-0014's amendments named), the final
      verification evidence (the canonical `--post`'s commit and
      duration), and "Pre-ship items and owners" naming Phase 7,
      Phase 8 or a later phase for every open item.
    </requirement>

    <requirement>
      `.github/workflows/phase-verify.yml`: append `06` to both
      jobs' `matrix.phase`, preserving every other entry; make
      both required after the maintainer's approval; dispatch
      `providers-live.yml` on `main` before the canonical
      `--post`, so Phase 3's V6.3 sees a run within eight days.
    </requirement>

    <requirement>
      Mark the phase complete in the SAME Stage-3 commit that
      marks this step (Status rule): in `docs/roadmap/ROADMAP.md`,
      `### Phase 6` gets `**Status:** Complete — <YYYY-MM-DD>; PR
      #<n>; v1.Y.0; phase06-roadmap.md` under a heading ending in
      ✅, its row in "Phase Complexity Summary" reads `Complete`,
      the header `> **Status:**` line names Phase 6 as shipped and
      the phase or phases next (Phase 7 if it is still running;
      Phase 8 behind Gate G3), and Phase 6's acceptance criteria
      there match this roadmap's V1–V19 with ADR-0014's
      amendments; in this roadmap, the phase-level Status line
      reads `Complete — <YYYY-MM-DD>`, the title and every step
      heading end in ✅, and every Summary Table Status cell reads
      `Complete — PR #<n>`.
    </requirement>

    <requirement>
      The script is executable (`git update-index --chmod=+x`),
      prints PASS or FAIL per check, exits 0 on success and 1 on
      any failure; `--fast` runs in under 30 seconds on Ubuntu CI.
    </requirement>

    <requirement>
      Filepath comment: every new file gets its repo-relative path
      as the first line.
    </requirement>
  </requirements>
</task>
```

### Step 19 acceptance criteria

- `scripts/verify-phase06.sh` exists, is executable, and passes on a clean tree
  post-implementation, with about 70 static checks, 5 self-checks and the V1–V19
  matrix in all eight modes.
- `--fast` runs in under 30 seconds on Ubuntu CI, and `--post` passes on the
  maintainer's machine with every live check and published install green,
  nesting `verify-phase05.sh --post`.
- `docs/phase06-qa-findings.md` is complete with every rollup section, the alarm
  evidence, the acceptance audit and the pre-ship owners.
- `.github/workflows/phase-verify.yml`'s matrix includes `06`, both jobs pass on
  every PR, and `main` requires them, strictly.
- `--security` exists and exits 0 (secret/PII scan, SAST, dependency audit for
  Python and both Node projects, licences for Python and the bundle, the
  cassette scan and the headers check clean over the phase's surface); V19.4 is
  green.
- Branch protection still passes on the resulting PR.
- **Operations:** this phase added no runtime surface; the alarm it added — Step
  3's Better Stack keyword monitor on a production golden case — fired once on a
  forced mismatch, confirmed from the maintainer's mail, and is recorded in
  `docs/phase06-qa-findings.md` with its runbook row (ROADMAP §5 "Operations &
  observability strategy").
- **Security gate clean** (always the final criterion): the pre-commit security
  gate passed on this step's diff and the security workflow is green.
- **Phase closed, nothing carried.** Every finding recorded in
  `docs/phase06-qa-findings.md` has a destination (fixed, an issue number, or a
  named phase that owns it), the "Not in scope" section below is current, and no
  un-tracked item remains. Every step of this roadmap, this one included, reads
  `**Status:** Complete — PR #…` on `main` under a ✅ heading, the Summary
  Table's Status column and this roadmap's phase-level Status line say
  `Complete` under a ✅ title, and the parent project roadmap's Phase 6 entry
  (under a ✅ heading), its summary-table row, and its header status line say
  `Complete` — all landed in this step's PR. This step's final response ends
  with two lines and nothing after them: "Step 19 is complete. Phase 6 is
  complete. You can now move on to Phase 7." — same Stage 6 rule: no
  "Follow-ups", no trailer.

---

## Post-Implementation Verification

Every V1–V19 check below runs **automatically in CI** on every push and pull
request — no manual invocation required — except the live and post checks, which
need the maintainer's machine: `--live` reads GitHub, staging and production
through their edges, PyPI, the MCP Registry and Read the Docs; `--post` adds
clean installs of the release with each provider extra and the nested
`verify-phase05.sh --post`. Three kinds of evidence are operator wall-clock work
by design and are recorded, never automated: the owner smoke runs of every paid
provider (Steps 10 to 14 and 18), which use the maintainer's own keys and print
no value; the Bloomberg owner smoke on a Terminal machine (Steps 12, 13 and 18);
and the dogfooding round's fresh evaluators (Step 18).

| Mode          | Run by                      | Coverage                     |
| ------------- | --------------------------- | ---------------------------- |
| `--fast`      | `phase-verify.yml`, `06`    | Static checks; V1.1–V18.1    |
| `--security`  | `phase-verify.yml`, `06`    | V19.4                        |
| `--python`    | local; ci.yml on every PR   | Suite slices behind V3–V17   |
| `--node`      | local; ci.yml's `web` job   | V3, V9, V17 site and app     |
| `--container` | local; ci.yml's `container` | V8.3, V18.3 image checks     |
| `--live`      | the maintainer's machine    | Live rows of V1–V19          |
| `--all`       | local                       | All above but `--live`       |
| `--post`      | the maintainer's machine    | All, live, installs, V19.5–6 |

Local invocations remain available for ad-hoc runs and pre-release sweeps:

```bash
./scripts/verify-phase06.sh --post   # all + live + installs + Phase 5 --post
```

`--post` is the canonical command to run before the phase is declared complete.

Other modes:

```bash
./scripts/verify-phase06.sh             # static checks only (same as --fast)
./scripts/verify-phase06.sh --fast      # static checks (Ubuntu CI)
./scripts/verify-phase06.sh --python    # the suite slices, docs, both builds
./scripts/verify-phase06.sh --node      # web/, the local suite, tools/node
./scripts/verify-phase06.sh --container # image build, smoke, banned list
./scripts/verify-phase06.sh --security  # secret/PII scan + SAST + audits
./scripts/verify-phase06.sh --live      # GitHub, edges, PyPI, registry, RTD
./scripts/verify-phase06.sh --all       # everything but --live
```

The script reports each V-check by id (V1.1, V2.1, ...) so a failure in any
workflow above maps directly to the corresponding row below.

### V1 — Baseline and carried process fixes

> **Automated in CI.** `phase-verify.yml` → V1.1; `--python` → V1.2.

| ID   | Check                                             | Run by     |
| ---- | ------------------------------------------------- | ---------- |
| V1.1 | Step 1's static checks pass                       | `--fast`   |
| V1.2 | Workflow-pin, gitleaks-rule and version tests     | `--python` |
| V1.3 | Issues #431 #364 #109 #110 #184 #148 #417 closed  | `--live`   |

### V2 — ADR-0014

> **Automated in CI.** `phase-verify.yml` → V2.1.

| ID   | Check                                             | Run by     |
| ---- | ------------------------------------------------- | ---------- |
| V2.1 | ADR-0014 Accepted, indexed, linked from ROADMAP   | `--fast`   |

### V3 — Operations and legal follow-ups

> **Automated in CI.** `phase-verify.yml` → V3.1; `--python` and `--node` →
> V3.2; `--live` → V3.3.

| ID   | Check                                             | Run by     |
| ---- | ------------------------------------------------- | ---------- |
| V3.1 | Step 3's static checks pass                       | `--fast`   |
| V3.2 | Rollback, writer-deadline, disclaimer, switch     | `--python` |
| V3.3 | Production monitor up; disclaimer live            | `--live`   |

### V4 — Provider and cache hardening

> **Automated in CI.** `phase-verify.yml` → V4.1; `--python` → V4.2; `--live` →
> V4.3.

| ID   | Check                                             | Run by     |
| ---- | ------------------------------------------------- | ---------- |
| V4.1 | Step 4's static checks pass                       | `--fast`   |
| V4.2 | Cache version, body-kind and empty-window tests   | `--python` |
| V4.3 | A providers-live run within eight days is green   | `--live`   |

### V5 — Long histories and gated binds

> **Automated in CI.** `phase-verify.yml` → V5.1; `--python` → V5.2; `--live` →
> V5.3.

| ID   | Check                                             | Run by     |
| ---- | ------------------------------------------------- | ---------- |
| V5.1 | Step 5's static checks pass                       | `--fast`   |
| V5.2 | BLS windows, CBO history, vintage-start tests     | `--python` |
| V5.3 | Hosted long-window bind resolves to originators   | `--live`   |

### V6 — Proxies and the Pyodide boundary

> **Automated in CI.** `phase-verify.yml` → V6.1; `--python` and ci.yml's
> `pyodide` job → V6.2.

| ID   | Check                                             | Run by     |
| ---- | ------------------------------------------------- | ---------- |
| V6.1 | Step 6's static checks pass                       | `--fast`   |
| V6.2 | Proxy, leak and Pyodide refusal tests             | `--python` |

### V7 — Pyeconomics LLC

> **Automated in CI.** `phase-verify.yml` → V7.1; `--python` → V7.2; `--node` →
> V7.3; `--live` → V7.4.

| ID   | Check                                             | Run by     |
| ---- | ------------------------------------------------- | ---------- |
| V7.1 | LLC in NOTICE, legal.ts, funding.json, ADR-0009   | `--fast`   |
| V7.2 | Header test and Python legal-page tests           | `--python` |
| V7.3 | Legal unit and dist tests name the LLC            | `--node`   |
| V7.4 | Staging pages name the LLC; application on file   | `--live`   |

### V8 — Bring-your-own-key framework

> **Automated in CI.** `phase-verify.yml` → V8.1; `--python` → V8.2;
> `--container` → V8.3.

| ID   | Check                                             | Run by        |
| ---- | ------------------------------------------------- | ------------- |
| V8.1 | Step 8's static checks pass                       | `--fast`      |
| V8.2 | Parts, ledger, quota, notice, opt-in cache tests  | `--python`    |
| V8.3 | The image holds nothing on the derived list       | `--container` |

### V9 — Local app key settings

> **Automated in CI.** `phase-verify.yml` → V9.1; `--python` and `--node` →
> V9.2; `--live` → V9.3.

| ID   | Check                                             | Run by     |
| ---- | ------------------------------------------------- | ---------- |
| V9.1 | Step 9's static checks pass                       | `--fast`   |
| V9.2 | Guard, canary and network-log tests               | `--node`   |
| V9.3 | Staging has no settings page and no key route     | `--live`   |

### V10 — Market-data vendors

> **Automated in CI.** `phase-verify.yml` → V10.1; `--python` → V10.2.

| ID    | Check                                            | Run by     |
| ----- | ------------------------------------------------ | ---------- |
| V10.1 | Step 10's static checks pass                     | `--fast`   |
| V10.2 | Contract suite over synthetic cassettes          | `--python` |
| V10.3 | Owner smoke recorded in the step's pull request  | `--live`   |

### V11 — Fundamentals and dataset vendors

> **Automated in CI.** `phase-verify.yml` → V11.1; `--python` → V11.2.

| ID    | Check                                            | Run by     |
| ----- | ------------------------------------------------ | ---------- |
| V11.1 | Step 11's static checks pass                     | `--fast`   |
| V11.2 | Contract suite over synthetic cassettes          | `--python` |
| V11.3 | Owner smoke recorded in the step's pull request  | `--live`   |

### V12 — Bloomberg: session, requests and budget

> **Automated in CI.** `phase-verify.yml` → V12.1; `--python` → V12.2; ci.yml's
> `bloomberg-sdk` job → V12.3.

| ID    | Check                                            | Run by     |
| ----- | ------------------------------------------------ | ---------- |
| V12.1 | Step 12's static checks pass                     | `--fast`   |
| V12.2 | Fake-session, budget and platform tests          | `--python` |
| V12.3 | `bloomberg-sdk` job green on its newest run      | `--live`   |
| V12.4 | Owner smoke on a Terminal recorded               | `--live`   |

### V13 — Bloomberg: mappings, lookup and consensus

> **Automated in CI.** `phase-verify.yml` → V13.1; `--python` → V13.2.

| ID    | Check                                            | Run by     |
| ----- | ------------------------------------------------ | ---------- |
| V13.1 | Step 13's static checks pass                     | `--fast`   |
| V13.2 | Ledger, lookup, BQL opt-in, profile tests        | `--python` |

### V14 — Institutional and SDK vendors

> **Automated in CI.** `phase-verify.yml` → V14.1; `--python` → V14.2.

| ID    | Check                                            | Run by     |
| ----- | ------------------------------------------------ | ---------- |
| V14.1 | Step 14's static checks pass                     | `--fast`   |
| V14.2 | Each shipped provider's contract suite           | `--python` |
| V14.3 | Each deferred provider's issue is open           | `--live`   |

### V15 — Fallback policy and premium-only datasets

> **Automated in CI.** `phase-verify.yml` → V15.1; `--python` → V15.2; `--live`
> → V15.3.

| ID    | Check                                            | Run by     |
| ----- | ------------------------------------------------ | ---------- |
| V15.1 | Step 15's static checks pass                     | `--fast`   |
| V15.2 | Tier order, strict parity, series-option tests   | `--python` |
| V15.3 | Production takes `strict`; paid providers 403    | `--live`   |

### V16 — OpenBB bridge

> **Automated in CI.** `phase-verify.yml` → V16.1; ci.yml's OpenBB job → V16.2.

| ID    | Check                                            | Run by     |
| ----- | ------------------------------------------------ | ---------- |
| V16.1 | Step 16's static checks pass                     | `--fast`   |
| V16.2 | OpenBB job green: extension runs a model         | `--live`   |

### V17 — Premium-data guides and referral links

> **Automated in CI.** `phase-verify.yml` → V17.1; `--python` (docs build) →
> V17.2.

| ID    | Check                                            | Run by     |
| ----- | ------------------------------------------------ | ---------- |
| V17.1 | Step 17's static checks pass                     | `--fast`   |
| V17.2 | Guides build; referral test; matrix generated    | `--python` |

### V18 — Release

> **Automated in CI.** `phase-verify.yml` → V18.1; `--live` → V18.2; `--post` →
> V18.3.

| ID    | Check                                            | Run by     |
| ----- | ------------------------------------------------ | ---------- |
| V18.1 | Step 18's static checks pass                     | `--fast`   |
| V18.2 | 1.Y.0 on PyPI, registry, RTD; production version | `--live`   |
| V18.3 | Clean installs with each extra; image inspected  | `--post`   |

### V19 — CI integration + security

> **Automated in CI.** `phase-verify.yml` → V19.1 through V19.4 on every
> push/PR; `--post` → V19.5 and V19.6; `--live` → V19.7.

| ID    | Check                                            | Run by       |
| ----- | ------------------------------------------------ | ------------ |
| V19.1 | `verify-phase06.sh --fast` exits 0 on Ubuntu CI  | `--fast`     |
| V19.2 | `phase-verify.yml` matrix includes `06`          | `--fast`     |
| V19.3 | All static checks pass                           | `--fast`     |
| V19.4 | `--security` exits 0                             | `--security` |
| V19.5 | The monitor's alarm proof recorded               | `--post`     |
| V19.6 | Phases 1–5 green; their `--post` passes          | `--post`     |
| V19.7 | Required checks; no vendor key in any env        | `--live`     |

---

## Summary Table

| Step | Scope                          | Model           | Status             |
| ---- | ------------------------------ | --------------- | ------------------ |
| 1    | Baseline + process fixes       | Gemini 4 Carbon | Complete — PR #439 |
| 2    | ADR-0014                       | Opus 5.5        | Complete — PR #445 |
| 3    | Operations + legal follow-ups  | Sonnet 5.5      | Complete — PR #449 |
| 4    | Provider + cache hardening     | Gemini 4 Argon  | Complete — PR #451 |
| 5    | Long histories + gated binds   | Gemini 4 Argon  | Complete — PR #453 |
| 6    | Proxies + Pyodide boundary     | Gemini 4 Argon  | Complete — PR #455 |
| 7    | Pyeconomics LLC + trademark    | Opus 5.5        | Complete — PR #486 |
| 8    | BYOK framework                 | Opus 5.5        | Complete — PR #488 |
| 9    | Local app key settings         | Opus 5.5        | Complete — PR #493 |
| 10   | Market-data vendors            | Opus 5.5        | Complete — PR #497 |
| 11   | Fundamentals + dataset vendors | GPT-6.3 Astra   | Complete — PR #511 |
| 12   | Bloomberg: session + budget    | GPT-6.3 Astra   | Deferred — #444    |
| 13   | Bloomberg: mappings, consensus | GPT-6.3 Astra   | Deferred — #444    |
| 14   | Institutional + SDK vendors    | GPT-6.3 Astra   | Complete — PR #526 |
| 15   | Fallback + premium datasets    | GPT-6.3 Astra   | Complete — PR #563 |
| 16   | OpenBB bridge                  | GPT-6.3 Astra   | Complete — PR #576 |
| 17   | Guides + referral links        | GPT-6.3 Astra   | Complete — PR #589 |
| 18   | Release: the next minor        | Opus 5.6        | Complete — PR #624 |
| 19   | QA + verify-phase06.sh         | GPT-6.3 Astra   | Not started        |
| V1   | Baseline + process fixes       | CI              | --                 |
| V2   | ADR-0014                       | CI              | --                 |
| V3   | Operations + legal             | CI              | --                 |
| V4   | Provider + cache hardening     | CI              | --                 |
| V5   | Long histories + binds         | CI              | --                 |
| V6   | Proxies + Pyodide              | CI              | --                 |
| V7   | Pyeconomics LLC                | CI              | --                 |
| V8   | BYOK framework                 | CI              | --                 |
| V9   | Local key settings             | CI              | --                 |
| V10  | Market-data vendors            | CI              | --                 |
| V11  | Fundamentals vendors           | CI              | --                 |
| V12  | Bloomberg session              | CI              | --                 |
| V13  | Bloomberg mappings             | CI              | --                 |
| V14  | Batch-2 vendors                | CI              | --                 |
| V15  | Fallback + strict              | CI              | --                 |
| V16  | OpenBB bridge                  | CI              | --                 |
| V17  | Guides + referrals             | CI              | --                 |
| V18  | Release                        | CI              | --                 |
| V19  | CI integration                 | CI              | --                 |

---

## Model selection blocks

Each block restates the option its step's Model rationale names as the best fit
on the step's merits; the step's own ladder holds the other columns and ranks,
and the operator picks the option.

```text
PROMPT: Step 1 — Baseline and Carried Process Fixes
MODEL: Gemini 4 Carbon
BACKUP: GPT-6.2 Sol — Codex · Intelligence Medium
PLATFORM: Antigravity
EFFORT: Low
THINKING: On
CONVERSATION: New
RATIONALE: TASK: coding, agentic secondary — eleven small, diagnosed fixes
across workflows, the gate, the lockfile and ty, plus the version move.
PICK: the ladder's Balanced Pick for coding at Medium (AA Intelligence
Index ≈46.2). EFFORT: Low, the ladder's value, because each fix is written
down in its issue and prek and CI check every one.

PROMPT: Step 2 — ADR-0014: Premium Data
MODEL: Opus 5.5
BACKUP: GPT-6.2 Sol — Codex · Intelligence XHigh
PLATFORM: Claude Code
EFFORT: XHigh
ORCHESTRATION: None
CONVERSATION: New
RATIONALE: TASK: planning, knowledge secondary — twenty-one interacting
decisions on credentials, licensed data, vendor terms and public API. PICK:
the ladder's Quality Pick for planning at High (AA Intelligence Index 56).
EFFORT: XHigh, the ladder's value, for decisions later steps cannot reopen.

PROMPT: Step 3 — Operations and Legal Follow-ups
MODEL: Sonnet 5.5
BACKUP: GPT-6.2 Sol — Codex · Intelligence XHigh
PLATFORM: Claude Code
EFFORT: XHigh
ORCHESTRATION: None
CONVERSATION: New
RATIONALE: TASK: agentic, coding secondary — deploy rollbacks, the snapshot
writer's deadline, a monitor fired once, legal fixes and mail. PICK: the
ladder's Balanced Pick for agentic at High (AA Intelligence Index 51.9).
EFFORT: XHigh, the ladder's value, because the deploy path reaches
production.

PROMPT: Step 4 — Provider and Cache Hardening
MODEL: Gemini 4 Argon
BACKUP: GPT-6.2 Sol — Codex · Intelligence High
PLATFORM: Antigravity
EFFORT: High
THINKING: On
CONVERSATION: New
RATIONALE: TASK: coding — a cache-contract change, a base-class check, a
live rerun and five providers' fixes. PICK: the ladder's Balanced Pick for
coding at High (AA Intelligence Index 52.6). EFFORT: High with thinking on,
for a change under every provider.

PROMPT: Step 5 — Long Histories and Gated Binds
MODEL: Gemini 4 Argon
BACKUP: GPT-6.2 Sol — Codex · Intelligence High
PLATFORM: Antigravity
EFFORT: High
THINKING: On
CONVERSATION: New
RATIONALE: TASK: coding, knowledge secondary — windowed reads, a
historical file, a resolver rule for vintage starts and a profile. PICK:
the ladder's Balanced Pick for coding at High (AA Intelligence Index 52.6).
EFFORT: High with thinking on, for the real-time rule's edge cases.

PROMPT: Step 6 — Proxies and the Pyodide Boundary
MODEL: Gemini 4 Argon
BACKUP: GPT-6.2 Sol — Codex · Intelligence High
PLATFORM: Antigravity
EFFORT: High
THINKING: On
CONVERSATION: New
RATIONALE: TASK: coding — CONNECT proxies with a scrubbed credential and a
browser refusal proven in Pyodide. PICK: the ladder's Balanced Pick for
coding at High (AA Intelligence Index 52.6). EFFORT: High with thinking on,
for a new secret path under every provider.

PROMPT: Step 7 — Pyeconomics LLC: IP Assignment, Operator Switch and Trademark
MODEL: Opus 5.5
BACKUP: GPT-6.2 Astra — Codex · Intelligence High
PLATFORM: Claude Code
EFFORT: High
ORCHESTRATION: None
CONVERSATION: New
RATIONALE: TASK: agentic, knowledge secondary — the maintainer's signing,
tax, bank and payout steps, the operator and copyright switch across the site
and every file, and a trademark application from the USPTO's rules. PICK: the
ladder's Quality Pick for agentic at Medium (AA Intelligence Index 53.6).
EFFORT: High, the ladder's value, because an application under the wrong
owner is void and its fee is lost.

PROMPT: Step 8 — Bring-Your-Own-Key Framework
MODEL: Opus 5.5
BACKUP: GPT-6.2 Sol — Codex · Intelligence XHigh
PLATFORM: Claude Code
EFFORT: XHigh
ORCHESTRATION: None
CONVERSATION: New
RATIONALE: TASK: coding, planning secondary — credentials in parts, plans,
a usage ledger, quotas, a notice, opt-in caching and the licensed-data
guards. PICK: the ladder's Quality Pick for coding at High (AA Intelligence
Index 56). EFFORT: XHigh, the ladder's value, because every later provider
inherits these shapes.

PROMPT: Step 9 — Local App Key Settings
MODEL: Opus 5.5
BACKUP: GPT-6.3 Astra — Codex · Intelligence High
PLATFORM: Claude Code
EFFORT: High
ORCHESTRATION: None
CONVERSATION: New
RATIONALE: TASK: coding, multimodal secondary — a page that hands a key to
loopback routes guarded against other origins. PICK: the ladder's Balanced
Pick for coding at High, novel (AA Intelligence Index 53.6). EFFORT: High,
the ladder's value, for a security design with no precedent here.

PROMPT: Step 10 — Market-Data Vendors
MODEL: Opus 5.5
BACKUP: Gemini Neon — Antigravity · Effort High
PLATFORM: Claude Code
EFFORT: High
ORCHESTRATION: None
CONVERSATION: New
RATIONALE: TASK: coding, knowledge secondary — three HTTPS providers on the
new framework, each classified from its terms. PICK: the ladder's Balanced
Pick for coding at High (AA Intelligence Index 53.6). EFFORT: High, the
ladder's value, because a wrong licence class is a High defect.

PROMPT: Step 11 — Fundamentals and Dataset Vendors
MODEL: GPT-6.3 Astra
BACKUP: Gemini Neon — Antigravity · Effort High
PLATFORM: Codex
EFFORT: High
THINKING: On
CONVERSATION: New
RATIONALE: TASK: coding, knowledge secondary — five HTTPS providers, records and
tables, each classified from its terms. PICK: the ladder's Balanced Pick for
coding at High (ECI ≈172.3). EFFORT: High, the ladder's value, for the same
reason as Step 10.

PROMPT: Step 12 — Bloomberg Provider: Session, Requests and Budget
MODEL: GPT-6.3 Astra
BACKUP: Gemini Neon — Antigravity · Effort High
PLATFORM: Codex
EFFORT: High
THINKING: On
CONVERSATION: New
RATIONALE: TASK: coding, knowledge secondary — a desktop-API session provider, a
hit budget and an SDK test harness without a Terminal in CI. PICK: the ladder's
Balanced Pick for coding at High, novel (ECI ≈172.3). EFFORT: High, the ladder's
value.

PROMPT: Step 13 — Bloomberg Provider: Mappings, Lookup and Consensus
MODEL: GPT-6.3 Astra
BACKUP: Gemini Neon — Antigravity · Effort High
PLATFORM: Codex
EFFORT: High
THINKING: On
CONVERSATION: New
RATIONALE: TASK: coding, knowledge secondary — verified catalog candidates,
identifier lookup, an experimental BQL path and a policy-rule profile. PICK: the
ladder's Balanced Pick for coding at High (ECI ≈172.3). EFFORT: High, the
ladder's value.

PROMPT: Step 14 — Institutional and SDK Vendors
MODEL: GPT-6.3 Astra
BACKUP: Gemini Neon — Antigravity · Effort High
PLATFORM: Codex
EFFORT: High
THINKING: On
CONVERSATION: New
RATIONALE: TASK: coding, knowledge secondary — institutional HTTPS providers and
one socket client, each with its own credentials and terms. PICK: the ladder's
Balanced Pick for coding at High (ECI ≈172.3). EFFORT: High, the ladder's value.

PROMPT: Step 15 — Fallback Policy and Premium-Only Datasets
MODEL: GPT-6.3 Astra
BACKUP: Gemini Neon — Antigravity · Effort High
PLATFORM: Codex
EFFORT: High
THINKING: On
CONVERSATION: New
RATIONALE: TASK: coding, knowledge secondary — a tier, definition checks per
candidate and `strict` on four surfaces. PICK: the ladder's Balanced Pick for
coding at High (ECI ≈172.3). EFFORT: High, the ladder's value, because a loose
definition silently changes a model's input.

PROMPT: Step 16 — OpenBB Bridge
MODEL: GPT-6.3 Astra
BACKUP: Gemini Neon — Antigravity · Effort High
PLATFORM: Codex
EFFORT: High
THINKING: On
CONVERSATION: New
RATIONALE: TASK: coding, knowledge secondary — a meta-provider over OpenBB's
platform and an OpenBB extension, tested beside OpenBB 5.x. PICK: the ladder's
Balanced Pick for coding at High (ECI ≈172.3). EFFORT: High, the ladder's value.

PROMPT: Step 17 — Premium-Data Guides and Referral Links
MODEL: GPT-6.3 Astra
BACKUP: Fable 5.2 — Claude Code · Effort High
PLATFORM: Codex
EFFORT: High
THINKING: On
CONVERSATION: New
RATIONALE: TASK: knowledge, coding secondary — a guide per provider from its
terms and limits, a generated matrix and a guarded referral file. PICK: the
ladder's Balanced Pick for knowledge at Medium (ECI ≈172.3). EFFORT: High, the
ladder's value.

PROMPT: Step 18 — Release: the Next Minor
MODEL: GPT-6.3 Astra
BACKUP: Gemini Neon — Antigravity · Effort High
PLATFORM: Codex
EFFORT: High
THINKING: On
CONVERSATION: New
RATIONALE: TASK: agentic, knowledge secondary — a dogfooding round, owner
smokes, a rehearsal, the release and production. PICK: the ladder's Balanced
Pick for agentic at High (ECI ≈172.3). EFFORT: High, the ladder's value, for an
irreversible upload.

PROMPT: Step 19 — QA + verify-phase06.sh
MODEL: GPT-6.3 Astra
BACKUP: Gemini Neon — Antigravity · Effort High
PLATFORM: Codex
EFFORT: High
THINKING: On
CONVERSATION: New
RATIONALE: TASK: mechanical translation of the prior verify-script template into
this phase's deliverables, then a canonical --post across five earlier phases.
PICK: the ladder's Quality Pick for coding at Medium (ECI ≈172.3). EFFORT: High,
the ladder's value, for diagnosing a failure in another phase's checks.
```

---

## Not in scope (from product roadmap)

The parent ROADMAP's Phase 6 section has no list of its own; every item below is
deferred by its sections 6.2, 6.3 and 6.5, its phase boundaries and its §6 "Out
of Scope" ([`docs/roadmap/ROADMAP.md`](ROADMAP.md)):

- Real-time subscriptions, streaming quotes, and tick and intraday data. ROADMAP
  6.2 puts Bloomberg's real-time subscriptions out of scope and §6 excludes tick
  and intraday data in every phase; ADR-0014 decision 11 defers 6.2's intraday
  bars and ticks with them.
- Any Bloomberg path in the hosted app or API, Bloomberg Anywhere credentials,
  port 8194 beyond localhost, Bloomberg data in the repository or any shared
  cache, feeding firm databases from the Desktop API, spreading load across
  Terminals and automating the Terminal's login (6.2's forbidden list).
  Bloomberg's Server API, B-PIPE and Data License stay out as enterprise
  contracts (6.3).
- Sending Bloomberg data to a language model, publicly displaying outputs
  derived from it, or bridging the hosted UI to locally fetched data: each waits
  for Bloomberg's written confirmation (6.2), and none is planned.
- S&P Capital IQ, Intrinio, Haver, CEIC and IEX Cloud (6.3's skipped list).
- A hosted pass-through of a user's own key, which only Tiingo's terms allow:
  Phase 8, behind Gate G3 (ADR-0005; 6.3's table).
- New models: Phase 7 owns them. This phase adds one binding profile to
  `macro.policy_rule` (the consensus forecasts, Step 13) and changes a default
  profile (Step 5), neither a new model id.
- Accounts, API keys, quotas for the hosted service, paid plans and remote MCP
  with OAuth: Phase 8, behind Gate G3.

Additionally not in scope for this phase:

- The Bloomberg provider (Steps 12 and 13): deferred by ADR-0014 decision 1 to
  issue #444, because the Terminal permission its owner smoke needs is not held
  (Step 2's kickoff). ADR-0014 decisions 10 to 15 keep its design for the phase
  that builds it.
- Twelve Data, in the parent's batch 1: deferred by ADR-0014 decision 1, because
  its terms of 2026-11-28 allow programmatic processing and storage only on its
  Ultra plan; its issue keeps the research for a later phase.
- `${VAR}` placeholders in `pyeconomics.toml`: declined by ADR-0014 decision 4
  unless the maintainer amends it.
- Live data in the browser: Step 6 refuses a fetch under Pyodide and keeps the
  cache closed there (#114, #116); a later phase may prove a source that allows
  cross-origin reads.
- LSEG Workspace (#517), WRDS (#518), Macrobond (#521) and Morningstar Direct
  (#522): deferred by ADR-0014 decision 1 whatever the accounts, because
  `lseg-data`, `wrds` and `morningstar-data` pin pandas below 3 and LSEG's and
  Morningstar's terms ask a developer or distribution licence, WRDS is
  academic-only with an LGPL dependency, and Macrobond's licence bars automated
  downloads through third-party software and agents without its data feed.
  Each keeps its research, as re-read by Step 14 on 2026-12-22, in its own
  issue for a later phase.
- Interactive Brokers (#519), Trading Economics (#520) and FactSet (#516): the
  batch-2 vendors for which the maintainer holds no account at Step 14, each
  deferred to its own issue with the research re-read on 2026-12-22. Step 14
  built Databento's provider alone, over its HTTPS API, so this phase builds no
  vendor client and no session transport.
- OpenBB Workspace and FINOS Workspace: OpenBB's hosted Workspace now redirects
  to BrightQuery's product and FINOS's stewardship of the Workspace code is
  only planned (re-read 2026-12-01, ADR-0014 decision 18), so this phase builds
  the `obb` extension only; `openbb-api` serves it to any Workspace-style
  client unchanged.
- OpenBB's AGPL provider extensions and any AGPL OpenBB package (ADR-0001,
  ADR-0004): the bridge depends on Apache-2.0 packages only.
- Turning referral links on: Step 17 ships them switched off, and turning them
  on is the maintainer's decision in a pull request of its own, after this
  phase's release.
- Phase 7's share of Phase 5's open findings (#112, #137, #139, #143, #149,
  #151, #152, #155, #156, #174, #197, #234, #245, #256, #348, #359, #371–#377,
  #408, #409, #416), as `docs/phase05-qa-findings.md` assigns them; #298 (the
  Gate G3 ledger) and #406's Florida question before any paid tier stay with
  Phase 8's gate.

Carried over during execution — the Triage rule's carry-over checklist: each
upstream gap or deferred finding, the step whose `<task>` was patched, and the
step or phase that owns it. Phase 7's roadmap and Phase 8's carry forward
whatever is still open here.

- From Phase 5's "Pre-ship items and owners" (`docs/phase05-qa-findings.md`),
  absorbed by this roadmap:
  - #431, #364, #109, #110, #184, #148, #417, #229, #52, #62, #154 and #182 —
    Step 1;
  - #294, #403, #404, #407, #406 (its code changes and runbook tasks), #306,
    #311, #313, #314 and #315 — Step 3;
  - #136, #163, #430, #437, #131, #135, #196, #159 and #164 — Step 4;
  - #141, #142, #158 and #195 — Step 5;
  - #113, #114 and #116 — Step 6;
  - #393, assigned to this phase, was closed by Phase 5 Step 22 (PR #432); #405
    was closed by PR #436.
- From Phase 5's Not-in-scope list: the bring-your-own-key vendors, the
  Bloomberg provider, the OpenBB bridge, the local app's key settings page and
  the referral links in the provider documentation — Steps 8 to 17.
- From Step 2 (ADR-0014's kickoff, 2026-12-01): the Bloomberg provider deferred
  to #444, Steps 12 and 13 marked Deferred, and Steps 14 to 19 told what to
  skip; the keys held recorded in Steps 10 and 11; batch 2 narrowed to Databento
  in Step 14.
- From Step 14 (2026-12-22): seven vendors deferred by issue (#516 to #522,
  above); the permission close-out and the carried Alpaca provider copied into
  Step 15's task block; and what Step 14 shipped written into Step 15's and
  Step 17's context. Facts the roadmap recorded that had moved by 2026-12-22,
  each in its issue: `ib_async` 3.1.0 declares `BSD-2-Clause` and no longer
  pins `tzdata` below 2026, Interactive Brokers now releases its own TWS API
  client under the GPL (#519), and `tradingeconomics` is 4.6.0 (#520).
- From Step 16 (2026-12-25): the permission close-out and the carried Alpaca
  provider copied into Step 17's task block, both still before their dates; and
  what Step 16 shipped written into Step 17's context (the `openbb` guide stands
  outside `docs/data/premium/`). Bloomberg is deferred (#444), so nothing of it
  was built.
- From Step 18 (2026-12-31): the permission close-out copied into Step 19's task
  block, before its date (2027-01-12).
- From the maintainer (2026-12-30): the Alpaca provider (`alpaca`), carried from
  Step 10 to Step 18, stays out of `1.1.0`. It follows the release in a pull
  request of its own and ships in a later minor. That pull request needs:
  - no wait: the 30-day notice went by email on 2026-12-02 (UTC) and ends on
    2027-01-01. Alpaca Support replied on 2026-12-02 that a library each user
    runs with their own credentials for personal analysis fits personal,
    non-commercial use; a multi-user or public app needs written approval;
  - the source: `https://data.alpaca.markets`, `/v2` US stock bars and `/v1beta3`
    crypto bars; the two-part header credentials `APCA-API-KEY-ID` and
    `APCA-API-SECRET-KEY` through `Authentication.in_parts`; 200 requests a
    minute on Basic and 10,000 on Algo Trader Plus; and `X-RateLimit-Limit`,
    `-Remaining` and `-Reset`;
  - synthetic cassettes, its notices, reference page and owner smoke, with the
    maintainer's test key asked for when it starts;
  - its guide, `docs/data/premium/alpaca.md`, its line in that directory's index
    and its file name in `docs/conftest.py` (`tests/docs/test_premium_guides.py`);
  - no referral link: Alpaca Securities LLC is a FINRA broker-dealer (CRD 288202).
- From the maintainer (2026-12-03): the operator switch to Pyeconomics LLC,
  which this roadmap had listed as outside its steps, together with the
  assignment of the project's intellectual property and the trademark filing —
  Step 7, inserted by amendment; Steps 7 to 18 became Steps 8 to 19, and
  ADR-0014's step numbers moved with them.
- Contract additions under the contract-change rule: none yet; each step that
  makes one records it here with the step that owns it.

---

_This roadmap is the execution plan for Phase 6. Each step's `**Status:**` line
is flipped by that step's own PR (Status rule), so this file on `main` is the
phase's ledger — `grep -n '^\*\*Status:\*\*'` reports progress. After all steps
and verification pass, and every finding has a destination, Phase 6 is complete
— declared with the line "Phase 6 is complete. You can now move on to Phase 7."
and nothing after it — and Phase 7 (Catalog Completion: CFA Program & Beyond),
running beside it, and Phase 8 (Accounts, API Plans & Monetization), behind Gate
G3, inherit the next minor release on PyPI with every paid provider in it: a
bring-your-own-key framework (credentials in parts, plans, a usage ledger,
quotas, a terms notice and opt-in caching of licensed data) that any later
provider plugs into; a Bloomberg provider on the Desktop API with its hit budget
and verified mappings; the HTTPS and SDK vendors; a fallback policy that runs
free, then the user's key, then premium, with `strict` on every surface; the
OpenBB bridge in both directions; the local app's key settings; premium-data
guides; and a hosted service that provably never sees a key or a licensed value
— the boundary Phase 8's per-request pass-through and metering would build on._
