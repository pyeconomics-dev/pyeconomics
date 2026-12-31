# Data layer rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

From Phase 3, which builds the data layer (ADR-0011):

- No module under `src/pyeconomics/core/` imports `pyeconomics.data`, and no
  model does; the vocabulary they need (`DataSource`, `RealtimePeriod`,
  `LicenceClass`, `LlmUse`, later `Binding` and `Bound`) lives in core
  (`tests/data/test_layering.py`).
- Only the data layer's transport, cache, configuration and credential
  modules touch the network, files, the environment or the clock. A new pure
  module joins `PURE_MODULES` in `tests/data/test_layering.py`.
- A frame indexes a period by its last day, marks a missing value `None`
  (never NaN) and holds rates as decimals, converted only in a provider's
  transform step with `percent_to_decimal`.
- A source whose terms forbid storage, FRED and ALFRED among them, is never
  written to disk: no cache path, no opt-in.
- No value type has a field for a URL, host, path or credential; the one URL
  is a source's terms page (`tests/data/test_value_security.py`).
- A key is read only through `pyeconomics.data.credentials` (`resolve_key`)
  and held as a `Secret`. Only `data/credentials/` and `data/transport/` call
  `.reveal()` (the `secret-reveal` semgrep rule). A failure that may hold a
  key or a URL is re-raised with `redaction.call_scrubbed`, never with
  `raise ... from`.
- Every test runs with its own configuration and cache directories, no
  `*_API_KEY` or `PYECONOMICS_*` variable and an in-memory keyring (the
  `isolated` fixture, `tests/config_isolation.py`). Plant keys with
  `tests/data/leakcheck.py`'s `canary()`, never a literal, and check sinks
  with `LeakCheck`: never assert on a key's value in a way pytest could print.
- A source is a `DataProvider` subclass with a `ProviderInfo`, named in the
  `pyeconomics.providers` entry-point group and found through
  `pyeconomics.data.registry` (imported by that path, so it never shadows
  `pyeconomics.registry`). Override only the `build_*` and `parse_*` hooks of
  the declared capabilities; the public `fetch`, `search`, `describe` and
  `vintages` are final (they hold the hosted-mode, platform and status checks).
  A source's explicit opt-in belongs in `check_configuration`, which runs
  before a cache read as well as before any request; a cache hit must never
  bypass disabled-source or missing-extra checks.
  `uv run python -c "from pyeconomics.data import registry; registry.validate()"`
  must pass; it reports `<id>: [<rule>] <detail>`. "Writing a provider"
  (`docs/data/writing-a-provider.md`) is the contract.
- Only `data/transport/` opens a socket, builds a request URL or reveals a key
  (`tests/data/test_layering.py`). A provider builds `Request` values from its
  declared hosts with `request_path`; a `Request` refuses a credential
  parameter, body field or header, because the transport attaches the key from
  the provider's `Authentication`. Parse bodies with `Response.json()`; never
  pickle, `eval` or `yaml.load` a response, and parse XML only with defusedxml.
- Every `Request` a provider builds names the kind of body it expects
  (`expects=`, one of `transport.base.BODY_KINDS`), on every request a case
  sends (`check_body_kinds` in the contract suite). The base class checks a
  successful answer's first bytes before any `parse_*` hook
  (`unexpected_body`: a maintenance page, a file of another type, a gzip stream
  looked inside) and raises `TransportError`; nothing quotes the body. A source
  that sends a special page at HTTP 200 (Google Drive's quota page, the World
  Bank's "No Results") maps it in `classify_error`, which sees such an answer
  first. Before a provider's first live use, record its cases live: a cassette
  is trimmed, so only the source's real body shows what it sends (Eurostat's
  structures are gzip with no header, 2026-12-02).
- A window before or after a series' observations is an empty frame, from every
  provider: the base class keeps only the window's rows (`within`), and
  `SeriesNotFoundError` means the source has no such series. A provider whose
  source answers an empty window as it answers a missing series returns, from
  `probe_window`, the request for the series' latest observation (SDMX, Census,
  BEA, yfinance); a recording trim keeps a row outside an empty window
  (`recording._or_last`). Every fetching provider declares an `empty_window`
  case and an `error_not_found` case for an id it lacks; one it refuses before
  asking records a cassette with no request.
- Storage follows the terms (`pyeconomics.data.cache`). `cache.policy.may_store`
  is the one gate: a provider's or a series' terms with `CachePolicy.FORBIDDEN`,
  and `user-supplied` data, reach no store code at all (no read, no write, no
  file, no opt-in); `cache.memo()` is the only in-process reuse for them. The
  cache is one SQLite file created on the first write, owner-only, never at
  import or inside the repository; payloads are canonical JSON validated back
  into frames (never a pickle); every SQL statement is parameterized; a bad
  entry is deleted and reported, a newer schema left untouched. An entry records
  the pyeconomics version that wrote it (schema 2) and is served only to that
  version: any other deletes and reports it (issue #136), so a parser fix needs
  no cache code. Test a version change with `cache.override(package_version=)`.
  A new
  data-layer module that reads the clock or files joins `IO_MODULES`, a pure one
  `PURE_MODULES` (`tests/data/test_layering.py`). A provider writes no cache
  code: it declares `ProviderInfo.ttl_seconds` and a series' own terms.
  Offline mode (`configure(offline=True)`) serves the cache only; a recorder
  of cassettes runs inside `cache.bypass()`.
- Hosted mode (`PYECONOMICS_MODE=hosted`) refuses a source not classed
  `hosted-safe` or `user-supplied` before any request. A provider declares the
  source's published rate limits; the transport holds it to them.
- Offline tests replay cassettes under `tests/providers/cassettes/<provider>/`,
  recorded only by `uv run --no-config python scripts/record_cassettes.py`,
  never inside a test. A source that is not hosted-safe, or forbids storage,
  records synthetic values through its `synthesize()` hook, and its cassette
  says `"synthetic": true`. Each provider adds its row to
  `tests/providers/test_notices.py` and its cases to `DataProvider.cases`.
  Never provoke a rate limit or an outage to record one: a 429 or 5xx case is
  `Case(simulate=429)`, and a contact source's 403 is `Case(simulate=403)`. A provider module's `__all__` lists its provider
  classes only (the registry refuses anything else), and it joins
  `PURE_MODULES`.
- `providers-live.yml`'s report job runs on a failed or a timed-out job (a
  timeout ends `cancelled`, which `failure()` misses). The failed tests run once
  more after a ten-minute pause (`--last-failed`, pytest's cache under
  `$RUNNER_TEMP`), the run fails only on a second failure, and the report names
  both attempts (`tests/providers/test_live_workflows.py`). The live tests pass
  no transport, so each provider sends through its own (yfinance's session). A
  daily US equity file is a `daily` frame held to `_finance.sessions`
  (Saturdays before 1952-06-01). A live check skips on a
  `RateLimitError` only for a source in `SHARED_QUOTA`
  (`tests/providers/test_provider_contract.py`), whose quota everyone fetching
  the file shares; a source joins it only with that evidence, because every
  other rate limit is an alarm. A source that is down for weeks may have a dated
  entry in `tests/providers/known_outages.py`, which skips its live checks on
  that one 5xx status for 14 days at most: only in a pull request the maintainer
  approved, with the outage's issue, and removed once the source answers.
- The `disabled_providers` setting (issue #162; `PYECONOMICS_DISABLED_PROVIDERS`)
  is enforced by `DataProvider._gate`, first, before `check_configuration` and
  any cache read, so no provider can override it; the resolver skips a
  disabled candidate as `disabled` before any request, and every candidate
  disabled is `SourceDisabledError` (503). Never re-implement it in a provider.
- `PYECONOMICS_EDGE_CREDENTIAL`, `PYECONOMICS_SNAPSHOT_HEARTBEAT`,
  `PYECONOMICS_SENTRY_DSN` and `PYECONOMICS_OTLP_HEADERS` are the
  `PYECONOMICS_*` secrets the settings skip, because they are the hosted
  service's own (`config._SERVER_SECRETS`); provider keys never take the prefix.
