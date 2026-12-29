# Premium data rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

From Phase 6 Step 8, which builds the bring-your-own-key framework (ADR-0014
decisions 3 to 9; `docs/data/keys.md`, and "A paid provider" in
`docs/data/writing-a-provider.md`):

- A credential in parts is `Authentication.in_parts(KeyPart(...), ...)`: each
  part is read as `<PROVIDER>_<PART>`, from the `.env` file and from the keyring
  (user `<provider>:<part>`), and the transport puts each in its own slot. A
  vendor's own variable names are `aliases`, taken only from its documentation
  or SDK. The chain, per part: the argument, `session_key` (process memory
  only, the current context), `<PROVIDER>_...`, the aliases, `.env`, the
  keyring. A key is never a setting: `[keys]` in a settings file is
  `ConfigError`. `keys set` prompts for each part (or reads one per line with
  `--stdin`), `keys list` has a row per part and `keys delete` removes every
  part.
- A `byok` or `premium-local` provider declares `plans` (`Plan`: limits per
  minute, hour, day and month, a monthly symbol limit, and `storage`,
  `processing` and `models`), the most restrictive first, which holds a user
  who names none; no other class may (`registry.validate()`'s `plans` rule).
  The user names a plan in `[plans]` or `PYECONOMICS_PLAN_<PROVIDER>`; an
  unknown provider or plan is `ConfigError`. In `DataProvider._gate`,
  `quota.check_use` refuses what the plan forbids before any request
  (`licence-refused`, naming the plan; a model's binding runs inside
  `quota.for_model()`), and `quota.reserve` counts each call in the usage
  ledger before it is sent: warning `quota_near` at 80% and `quota_exceeded`
  past a limit, and for `premium-local` raising `QuotaExceededError`
  (`quota-exceeded`, 429, exit 7) unless inside `quota.override()`. The
  limiter adds the plan's per-minute and per-hour limits.
- The ledger (`data/usage/ledger.py`) is one owner-only SQLite file beside the
  cache, made on the first count: provider ids, plan names, UTC periods,
  counts and salted digests of symbols, never a symbol, a series or a key. It
  fails open with one `usage_ledger_unavailable` warning, and keeps nothing in
  a browser. A vendor whose terms forbid tracking usage without consent sets
  `usage_opt_in` and is counted only under `track_usage`. `pyeconomics data
  usage` prints it.
- The first fetch under a terms date that passes its checks warns
  `terms_notice` once, recorded in the owner-only `notices.json` beside the
  cache (`data/usage/notices.py`); a new `Terms.checked` shows it again.
- A paid source's data is cached only with `cache_licensed`
  (`PYECONOMICS_CACHE_LICENSED`) on and a plan whose `storage` allows it
  (`cache._licensed`, through `may_store(terms, licensed=...)`). A plan that
  forbids storage deletes the source's entries at its first lookup in a
  process (`licensed_cache_purged`), the first stored frame warns
  `licence_notice` once per process, and `CachePolicy.FORBIDDEN` terms win over
  both.
- A vendor reached through its own client, not HTTPS (a terminal's desktop
  API), declares `access=Access.SESSION` and no hosts, overrides `exchange`,
  and keeps the client in `data/transport/<vendor>.py`, imported lazily; its
  extra stays out of `[all]`.
- No licensed value reaches an agent session, the repository or the hosted
  service. An agent never reads what a paid source sent live. The owner tools
  print and keep none: `scripts/byok_smoke.py` prints counts, column names,
  value kinds, warning codes and problem slugs; the recorder refuses a paid
  cassette whose `synthesize()` left an observed number or free text
  (`leftovers` names the path, never the value) and names a paid source's
  failure by its class only. A paid source's live checks run on the
  maintainer's machine only: `providers-live.yml` skips both classes
  (`test_provider_contract.py live_providers`, `test_live_concepts.py pairs`),
  and `test_live_workflows.py` fails if its environment names a key that is not
  a free source's.
- The container's banned list is derived (`scripts/checks/hosted_banned.py`):
  the requirements of every extra that only providers which are not
  hosted-safe declare, less what anything else needs, plus `keyring` and
  `blpapi`. ci.yml's `container` job runs it inside the image and
  `tests/server/test_container.py` holds the Dockerfile to it, so a new
  vendor's client is banned by declaring its extra.
- Hosted mode refuses a paid source before any request: at the provider gate,
  in the resolver and in the snapshot set. `tests/providers/test_paid_boundary.py`
  proves it, and runs every registered paid provider over a fake pool with a
  socket guard and `LeakCheck`: its own hosts only, never a pyeconomics host.
  Test with the toys in `tests/providers/paid_toys.py`; a test that is not
  about the notice filters `terms_notice`.

From Phase 6 Step 11, which adds the fundamentals and dataset vendors (EODHD
and Nasdaq Data Link):

- A vendor that takes its key only in the query string (EODHD's `api_token`)
  has the parameter's name in `redaction.CREDENTIAL_PARAMETERS` and in both of
  the cassette scan's patterns (`credential-assignment` and
  `credential-parameter` in `transport/cassette.py`) before its provider is
  written: `registry.validate()` refuses a slot the redaction layer does not
  know, and `tests/providers/test_cassette.py` holds the scan to the name.
- The surfaces hand a provider a series id and a window, nothing else, so what
  chooses a paid series travels in its id: a statement's period
  (`income_statement:AAPL.US:quarterly`), a table's filters
  (`SHARADAR/SF1:ticker=AAPL:dimension=MRY`). A `Query` subclass may take the
  same choice as a field, for Python callers.
- A statement is a `Table` by fiscal period end, `IRREGULAR`, under the
  vendor's own line-item names, with `period:`, `basis:` and
  `reporting_currency:` notes and the currency as each money column's unit.
  Where the vendor does not say whether its figures are as reported or
  restated, the basis note says so, never a guess.
- A dataset vendor's table (Nasdaq Data Link) is read one request at a time,
  with no cursor paging: an answer with more rows than a request reads, or two
  rows for one date, is a `DataError` that says what to narrow. Its terms keep
  the data on the subscriber's machine, so its cache policy is `FORBIDDEN`, no
  plan allows storage, and its notice and the keys guide say so.
- An error is classed by what the source answers, asked with a made-up key
  before the provider's cases are fixed: Nasdaq Data Link answers a key it does
  not recognise HTTP 429 `QELx06` ("your account has temporarily been
  disabled"), which the provider reads as `CredentialError`, never as a limit
  to wait out. A vendor's published error table is a guide, not the record.
- A paid table's synthetic answer keeps a date, a boolean, a null and a text
  the request itself named (a filter's value); every other number and text is
  replaced, and a column keeps its name and type only.
- Every registered paid provider has its own check in `deploy-staging.yml` (a
  series of its own answers 403 `licence-refused` with its terms page);
  `tests/server/test_server_hosted.py` fails on one that has none, and asks
  each through the REST route in hosted mode.
- A paid cassette keeps no `ETag`: it is a fingerprint of the answer the source
  sent, never of the made-up body. The recorder drops it
  (`FINGERPRINT_HEADERS`), and `tests/providers/test_record_paid.py` fails on a
  committed paid cassette that holds one. Read a new vendor's first recordings
  for what its headers carry, not only its bodies.
- The first-use notice (`data/usage/notices.py`) says what a source's cache
  policy means: one whose terms forbid storage is never kept, whatever
  `cache_licensed` says, and the notice must not offer the setting.
- A case that reads the maintainer's own account is chosen from what that
  account answers: a filter the key holds no rows for records an empty table,
  which proves nothing. Count the rows of a first recording before fixing a
  case.

From Phase 6 Step 14, which adds Databento, the one batch-2 vendor admitted:

- A vendor that takes its key as HTTP Basic credentials declares
  `Authentication.key("Authorization", KeyPlacement.HEADER, scheme="Basic")`.
  The transport sends the key as the user name with no password, encodes the
  pair and registers the encoded token with redaction; a key that holds `:` is
  `CredentialError`. A provider never builds the header. A canary's needles
  (`tests/data/leakcheck.py`) hold the token's forms too, so `LeakCheck` finds
  the key in a sink as written or as encoded.
- A source that reads an HTML form gets `Request(form=True)`: a `POST` whose
  body is a flat mapping of plain names to text, sent as
  `application/x-www-form-urlencoded`. The recorder counts a form's values as
  what the request named (`_asked`), so a synthetic answer may keep a symbol
  the request itself sent.
- A vendor that bills for what a request sends is asked as little as the
  answer needs (`databento.exchange`): the dataset's range under the key
  first, the window kept inside it, and no time-series request at all for a
  window outside it. Its bars answer an unknown symbol and a window with no
  trade alike (HTTP 206 with the header row and nothing under it, as recorded
  on 2026-12-23, where its error table says 404), so the vendor's symbology
  decides: only a symbol it does not map is `SeriesNotFoundError`, and an
  `exchange` that asked symbology in the bars' place returns that answer in
  the bars' slot.
- What a vendor answers "given the user's entitlements" is the account's, a
  date included. Databento's dataset range ends at the instant the key could
  read up to when it asked, so `synthesize()` keeps each end's day and no time
  of day, which is all the provider reads. Read a first recording for what
  only that account could have answered, not only for numbers and free text,
  then record again: the recorder's leftover check passes a date.
- A test harness that rebuilds a request off the wire reads a form as well as
  JSON (`test_provider_proxy.py Replaying.request`): the first form-encoded
  provider stopped its source thread there, which showed as a read timeout.
- A daily bar built from one dataset's trades over a UTC day is not an
  exchange's session bar and holds no official close or settlement price: the
  frame says so in its notes (`bar_basis`, `price_basis`), and it is no exact
  candidate for a concept that means an exchange's close.
- A vendor's licence and pins move between a roadmap and its step: re-read
  each client on PyPI at kickoff (`ib_async` went from "Other/Proprietary" with
  a `tzdata` pin to `BSD-2-Clause` without one in three weeks), and record
  what a page said only with the date it was read. A deferred vendor's issue
  says which facts were re-read and which are an earlier reading.

From Phase 6 Step 15, which builds the fallback policy (ROADMAP §4 6.5;
ADR-0014 decision 16; `docs/data/fallback.md`):

- A concept's candidates run in four tiers (`catalog.definitions.Tier`):
  `originator`, `aggregator`, `vendor` (a `byok` provider) and `premium` (a
  `premium-local` provider). `registry.validate()` holds the catalog to them
  (`catalog/checks.py`): `tier-order` refuses candidates that go back a tier,
  and `tier-class` a candidate whose tier and provider's class disagree. A
  `Concept` no longer checks the order when it is built, so a test of a
  backwards concept asks `checks.problems(registry, concepts=...)`. No
  `premium` candidate exists while Bloomberg is deferred (#444).
- Hosted mode refuses a paid tier (`Tier.paid`) by the tier itself, before any
  request: in `resolver._refusal` and `_try_derived`, whatever class the
  provider declares, and `CandidateInfo.hosted_allowed` says so. The snapshot
  set takes originators only; a new concept leaves its pinned size alone unless
  it adds a hosted-safe originator.
- A vendor's series joins a concept only where its definition is identical on
  five points: measure, unit, frequency, seasonal adjustment and timing. Check
  each against the vendor's own documentation, and record the page and the day
  it was read in the candidate's `note` and in the checklist of
  `docs/data/fallback.md`, row by row of ROADMAP §4 6.5. A series that differs
  is a vendor-only concept of its own, with a permanent id and notes that say
  so, or stays a provider series with the reason in the checklist. Two
  vendors' adjusted closes are two series, never candidates of one concept.
- A new vendor candidate is read once through its concept by the owner smoke,
  on the maintainer's machine: `uv run --no-config python scripts/byok_smoke.py
  <provider> --concept <id> [--param name=value]`. Record pass or fail and the
  date in the fallback page's table, and nothing the source sent.
- `strict` is a flag among the series options (`surfaces/series.py
  FLAG_OPTIONS`): its text is exactly `true` or `false` (`flag_text`), MCP's
  `get_series` takes a JSON boolean only, and the command line's `--strict`
  has no negative form. It keeps the first candidate after `provider=` has
  narrowed them. `bind` and `bind_model` pass it to every field, and a strict
  bind as of a past date judges vintages by each field's first candidate alone
  (`_serves_vintages(strict=)`). A model's run takes no `strict` on any
  surface: only the series routes and Python's `bind` do.
- A source record's chain (`fallback_chain` and the `skipped_<provider>_<reason>`
  codes) holds provider ids and reasons only.
  `tests/data/catalog/test_fallback_tiers.py` runs every registered paid
  provider through a four-tier chain under `LeakCheck`, so a new paid provider
  is covered by being registered.
- A concept added after a release joins `data/_released.py` with the release
  that first ships it, not in its step: `UNRELEASED` in
  `tests/data/catalog/test_catalog_contents.py` lists such ids until then. A
  test that resolves a concept with a paid candidate filters `terms_notice`,
  and the stand-in world's `KEYED` (`test_world_resolution.py`) names the
  provider.
- `deploy-staging.yml`'s check 12 asks the deployed service for a strict
  concept and for `strict` in `get_series`' schema; `test_server_hosted.py`
  holds the workflow to it, and `test_server_snapshots.py` and
  `test_mcp_transports.py` send the same two requests locally.
- The agent evaluation keeps what Claude Code says each request cost
  (`total_cost_usd`, the request without the server included): it prints the
  total, and the page's `Cost` line gives it, so a rerun's cost goes in its
  pull request from the run itself. A run in which any request reported none
  gives no total (`tests/mcp/test_mcp_agent_eval.py`).

From Phase 6 Step 16, which builds the OpenBB bridge (ADR-0014 decision 18;
`docs/data/openbb.md`):

- The `openbb` extra carries `openbb-core` alone and stays out of `[all]`.
  `tests/data/test_openbb_closure.py` walks its closure in `uv.lock` and fails on
  an AGPL or GPL package and on any other `openbb-*` package: OpenBB's source
  extensions are the user's own choice, and no page tells a user to install an
  AGPL one without saying so.
- The meta-provider is `data/providers/openbb.py` (pure) over
  `data/transport/openbb.py`, the only module that imports OpenBB, and only inside
  a function. An id is `<openbb provider>:<command>` and then
  `:<name>=<value>` clauses; the window never travels in the id, and a parameter
  is never a credential. An example names a command plain `openbb` lists, under
  the source's own name (`federal_reserve.ny.sofr`): with `openbb[routers]` some
  commands move to a topic router (`fixedincome.rate.sofr`) and leave the first
  place. The scripted OpenBB cannot show that; the `openbb-bridge` job's first
  run did (2026-12-25).
- A series' class, `llm_use`, attribution and notice come from `SOURCES`. An
  OpenBB provider joins it only when the terms of one pyeconomics provider cover
  every dated table it serves (ours, read from its `ProviderInfo`, never copied);
  a source that marks some series as restricted is held to the marked class
  (`_marked`), because OpenBB drops the mark. Any other is `byok` and `unclear`.
  A row moves with the tables of `docs/data/openbb.md`, which
  `tests/providers/test_provider_openbb.py` holds equal.
- Nothing read through the bridge is stored, joins a concept, feeds a binding or
  runs in hosted mode, whatever its class: the provider's own terms are `byok`
  with storage forbidden, and its one plan allows no model.
- OpenBB's words never pass on. The transport reads an error by its type and
  answers a code and plain names; `_run` records OpenBB's warnings and passes on
  their count. OpenBB copies its dotenv file into the environment when it is
  imported, so the transport takes the added names out again.
- `integrations/openbb/router.py` is what the `openbb_core_extension` entry point
  names. OpenBB loads it with no guard, so it never raises: another major version
  of `openbb-core` gets an empty router and one warning. It has no postponed
  annotations, because OpenBB reads each command's real ones. What a command
  answers is `commands.py`, which imports nothing of OpenBB and runs a model only
  through `surfaces.invoke`; nothing in pyeconomics imports either
  (`tests/surfaces/test_surface_layering.py`).
- OpenBB is loaded once in a process and fixes its home directory then, so every
  test that needs it takes the session-wide `openbb` fixture (`tests/conftest.py`,
  `tests/integrations/openbb_support.py`): the real core, a home of its own,
  scripted extensions and two canaries. A module that imports OpenBB at its top is
  in a `collect_ignore`, because doctest collection would import it first. Its
  cassettes are written from that fixture by
  `tests/integrations/build_openbb_cassettes.py`, never from a live source.
- ci.yml's `openbb-bridge` job calls `openbb-bridge.yml` (OpenBB's own package at
  its newest 5.x, Python 3.12 to 3.14) and is no part of `test`: OpenBB's release
  must not stop a pull request. `openbb-weekly.yml` calls the same file on a
  schedule and opens an issue on a failure or a timeout. They are two files
  because a called workflow's job may ask for no permission its caller lacks.

From Phase 6 Step 17, which writes the premium guides (ADR-0014 decision 19;
`docs/data/premium/`):

- Every paid provider has a guide, `docs/data/premium/<provider>.md`, in one
  shape (`SECTIONS` in `tests/docs/test_premium_guides.py`), listed in that
  directory's index and in `docs/conftest.py`. The test holds its facts table,
  plans, quoted notice and hosts to the provider's metadata, so a terms date, a
  plan or a notice moves in the guide with the provider. OpenBB's is
  `docs/data/openbb.md`. Never write that a guide's reader may do something the
  terms do not say.
- The capability matrix is `provider_pages.matrix`, written at each build to the
  git-ignored `docs/data/premium/_matrix.md`, which the index includes. Never
  write a row by hand; a new field of `ProviderInfo` a user would compare gets
  its column there and its check in the test.
- A referral link is declared in `docs/data/referrals.toml` and nowhere else.
  `docs/_ext/referrals.py` refuses a broker-dealer, an investment adviser or an
  issuer of securities (`INELIGIBLE`: add a vendor that is one with its provider),
  any category but `data` or `software`, and, with links on, a `url` that is
  still the programme's page. It reads every HTML build back and fails on a
  declared link that is unlabelled, outside its guide or shown while `enabled` is
  false. Turning it on is the maintainer's, in a pull request of their own.
  ci.yml's docs job runs `tests/docs/test_referrals.py`, because its small builds
  need Sphinx, which the test cells lack.
- An example in a guide reads a key from a prompt into a `Secret` and shows no
  answer; it is a `pycon` block, which does not run.
