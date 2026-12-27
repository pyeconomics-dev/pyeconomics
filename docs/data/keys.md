# Keys and configuration

A few data sources ask for a free API key. pyeconomics reads a key only
through its key chain, holds it in memory as a `Secret`, and never logs,
prints, caches or exports it. This page covers where to get each key, where
to put it, the settings file, what stays private, and what to do if a key
leaks. New to keys? {doc}`/tutorials/data-and-keys` walks through setting one.

## Where to register

| Source | Environment variable | Where to get a key |
|--------|----------------------|--------------------|
| FRED and ALFRED (St. Louis Fed) | `FRED_API_KEY` | Sign in at [fredaccount.stlouisfed.org](https://fredaccount.stlouisfed.org/apikeys) and request a key ([how](https://fred.stlouisfed.org/docs/api/api_key.html)) |
| BLS (Bureau of Labor Statistics) | `BLS_API_KEY` | [BLS API registration](https://data.bls.gov/registrationEngine/); optional: without it pyeconomics reads BLS's keyless API v1 at its lower limits |
| BEA (Bureau of Economic Analysis) | `BEA_API_KEY` | [BEA API sign-up](https://apps.bea.gov/API/signup/); BEA calls the key a UserID |
| US Census Bureau | `CENSUS_API_KEY` | [Census API key request](https://api.census.gov/data/key_signup.html); required on every query since May 2026 |
| OpenFIGI | `OPENFIGI_API_KEY` | Optional, for higher rate limits: sign up as the [OpenFIGI documentation](https://www.openfigi.com/api/documentation) describes |
| Tiingo (`byok`) | `TIINGO_API_KEY` | Sign up at [tiingo.com](https://www.tiingo.com/account/api/token); sent as `Authorization: Token <key>`; default plan `starter` (no persistent storage or model bindings; `power` or `power_commercial` enables both); usage counted only under `track_usage = true` |
| EODHD (`byok`) | `EODHD_API_KEY` | [Sign up at eodhd.com](https://eodhd.com/register) for an API token; EODHD takes it only as the `api_token` query parameter, which pyeconomics scrubs from every message, log and recording; default plan `free` (20 calls a day, and a financial statement costs 10); name `subscription` or `enterprise` for a paid plan's limits |
| Nasdaq Data Link (`byok`) | `NASDAQ_DATA_LINK_API_KEY` | Your [account profile](https://data.nasdaq.com/account/profile) shows the key; sent in the `x-api-token` header; the data stays on your machine and is never cached, whatever `cache_licensed` says; default plan `standard`, or `premium` if you subscribe to a premium table |
| Databento (`byok`) | `DATABENTO_API_KEY` | Your [API keys page](https://databento.com/portal/keys) shows the key; sent as the user name of HTTP Basic authentication, with no password; Databento bills the account for what each time-series request sends, so a fetch costs money; default plan `usage_based`, or `standard`, `plus` or `unlimited` for the subscription you hold (the limits and terms are the same on each) |

The `openbb` provider has no key here: OpenBB holds its sources' credentials in
its own settings, which pyeconomics never reads. [OpenBB](openbb.md) says what
OpenBB does with the variables above.

Every variable is the provider's id in capitals followed by `_API_KEY`:

```python
>>> from pyeconomics.data import key_variable
>>> key_variable("fred")
'FRED_API_KEY'
```

## How pyeconomics finds a key

For each provider, pyeconomics takes the first key it finds, in this order:

1. **An argument** you pass to a function that fetches data.
2. **A session key**, set for one block of code with `session_key` (below).
3. **The environment variable**, such as `FRED_API_KEY`.
4. **The vendor's own variable**, for a paid source that declares one (below).
5. **The `.env` file** in your pyeconomics configuration directory. A
   variable set in the real environment always wins over the file, and the
   file is never loaded into the environment.
6. **The OS keyring**: service `pyeconomics`, user name the provider id,
   when the `keyring` extra is installed.

An empty value counts as unset. If no source has a key, the error names the
provider, its variable, the keyring command and this page, never a value.

A session key lives in memory for the block that sets it, and in the threads
and tasks that block starts, and nothing is written anywhere. Use it for a key
your own code fetched from a secrets manager:

```python
>>> import secrets
>>> from pyeconomics.data import has_key, session_key
>>> with session_key("fred", secrets.token_hex(16)):
...     has_key("fred")
True
>>> has_key("fred")
False
```

To check for a key without reading it, use `has_key`. It returns only
`True` or `False`:

```python
>>> from pyeconomics.data import has_key
>>> has_key("fred")  # True once a key is set
False
```

## Setting a key

Replace `<key>` below with the key the source issued you.

### The OS keyring (recommended)

The keyring keeps the key out of files and shell history. Install the extra,
then store each key. `pyeconomics keys set` asks for the key without showing
it, checks it and stores it (the [command line](../cli.md) guide has the
details, including `--stdin` for a key piped from a secrets manager):

```console
pip install "pyeconomics[keyring]"
pyeconomics keys set fred
```

`keyring set pyeconomics fred`, the keyring package's own command, stores the
same entry. `pyeconomics keys list` shows where each key would be read from,
never its value.

If you run the local web app (`pip install "pyeconomics[app]" "pyeconomics[keyring]"`
and `pyeconomics serve`; {doc}`../how-to/local-app`), its **Key settings** page
at `/settings/` stores and deletes the same OS keyring entries over
loopback-only `/local/keys` routes and shows each keyed provider's status,
active plan, UTC usage counts, terms link, and read-only `cache_licensed` and
`track_usage` settings. Nothing entered there is written to `pyeconomics.toml`,
browser storage, cookies, URLs, or server logs, and neither `/settings/` nor
`/local/keys` exists on pyeconomics.dev.

The user name is the provider id: `fred`, `bls`, `bea`, `census`, `openfigi`,
`tiingo`, `eodhd`, `nasdaq_data_link` or `databento`. macOS uses the Keychain,
Windows the Credential Manager, and Linux the Secret Service (GNOME Keyring or
KWallet).
If the keyring cannot be read, pyeconomics skips it with a `keyring_backend_failed` warning that
names the backend.

### An environment variable

On macOS and Linux:

```console
export FRED_API_KEY='<key>'
```

In Windows PowerShell:

```console
$env:FRED_API_KEY = '<key>'
```

### The `.env` file

Put one `NAME=VALUE` per line in the `.env` file in your configuration
directory:

```text
# pyeconomics keys
FRED_API_KEY=<key>
BLS_API_KEY='<key>'
```

| System | File |
|--------|------|
| Linux | `~/.config/pyeconomics/.env` (or `$XDG_CONFIG_HOME/pyeconomics/.env`) |
| macOS | `~/Library/Application Support/pyeconomics/.env` |
| Windows | `%LOCALAPPDATA%\pyeconomics\.env` |

`PYECONOMICS_CONFIG_DIR` moves the directory. pyeconomics never reads a
`.env` file anywhere else, including your project or working directory.

The parser is strict, and nothing in the file is ever executed or expanded:

- A value is taken literally. `$HOME`, `${HOME}` and backslashes stay as
  written.
- Quote a value with single or double quotes on one line. A bare value has
  no spaces, quotes or `#`.
- Lines starting with `#` are comments, as is a `#` after a space at the end
  of a line.
- `export` and multi-line values are errors, as is a name set twice. An
  error names the line number, never the line.

On macOS and Linux, make the file readable by you alone:

```console
chmod 600 ~/.config/pyeconomics/.env
```

Otherwise pyeconomics warns with `credentials_file_permissions`.

## Settings: `pyeconomics.toml`

Settings come from three layers. Each one overrides the one before it, key
by key:

1. `pyeconomics.toml` in your configuration directory (the `.env` table
   above shows where);
2. `pyeconomics.toml` in the working directory;
3. `PYECONOMICS_*` environment variables.

```toml
mode = "library"
offline = false
sec_contact = "Ada Analyst ada.analyst@example.org"

[ttl]
bls = 86400
```

| Setting | Variable | Meaning |
|---------|----------|---------|
| `mode` | `PYECONOMICS_MODE` | `library` (the default), or `hosted`, which serves only sources whose licence allows a hosted service |
| `offline` | `PYECONOMICS_OFFLINE` | Serve only cached data and send no request: `1`, `true`, `yes` or `on` |
| `cache_dir` | `PYECONOMICS_CACHE_DIR` | Where the cache lives, as an absolute path |
| `sec_contact` | `PYECONOMICS_SEC_CONTACT` | The name and email address SEC EDGAR requires in each request |
| `[ttl]` *provider* | `PYECONOMICS_TTL_<PROVIDER>` | How long the cache serves a provider's open data, in seconds; `0` turns that provider's cache off ([the cache](cache.md)) |
| `disabled_providers` | `PYECONOMICS_DISABLED_PROVIDERS` | Providers to turn off, a list in `pyeconomics.toml` or ids separated by commas or spaces in the variable (see below) |
| `allow_unclear_llm_use` | `PYECONOMICS_ALLOW_UNCLEAR_LLM_USE` | Let the MCP server and the AI narrative pass data whose terms are unclear about language models to a model: `1`, `true`, `yes` or `on` ({doc}`../mcp`, {doc}`../ai`); data whose terms forbid it never is |
| `ai_enabled` | `PYECONOMICS_AI_ENABLED` | Turn the optional AI narrative on ({doc}`../ai`); off by default |
| `ai_provider` | `PYECONOMICS_AI_PROVIDER` | The narrative's provider: `openai` (the default), `anthropic`, `gemini` or `openrouter` |
| `ai_model` | `PYECONOMICS_AI_MODEL` | The narrative's model at that provider; its recorded default when unset |
| `[plans]` *provider* | `PYECONOMICS_PLAN_<PROVIDER>` | The plan you hold with a paid source, one of the plans it declares; until you name one, the most restrictive applies (see below) |
| `cache_licensed` | `PYECONOMICS_CACHE_LICENSED` | Let the cache keep a paid source's data where your plan's terms allow storage: `1`, `true`, `yes` or `on`; off by default |
| `track_usage` | `PYECONOMICS_TRACK_USAGE` | Agree to the usage ledger counting a vendor whose terms ask for your consent first; off by default |
| `proxy` | `PYECONOMICS_PROXY` | The proxy to fetch through where no `HTTPS_PROXY` or `ALL_PROXY` variable names one: an address only, never a user name or password ({doc}`networks`) |
| | `PYECONOMICS_CONFIG_DIR` | Where `pyeconomics.toml` and `.env` are read from |

The cache directory defaults to `~/.cache/pyeconomics` on Linux,
`~/Library/Caches/pyeconomics` on macOS and
`%LOCALAPPDATA%\pyeconomics\Cache` on Windows. The files and variables are
read once per process. `configure` overrides settings from Python for the
rest of the process, in every thread, so a server configures once at start
and never per request:

```python
>>> from pyeconomics.data import configure, settings
>>> configure(offline=True).offline
True
>>> settings().mode
'library'
```

`pyeconomics.toml` holds settings only. Any key whose name suggests a
credential (`key`, `token`, `secret`, `password`, `credential` or `auth`) is
refused with a `ConfigError` that names the key, never its value. Keys go in
the keyring, an environment variable or the `.env` file. The one
`PYECONOMICS_*` variable named like a credential is the hosted server's own,
`PYECONOMICS_EDGE_CREDENTIAL` ({doc}`../api`), which these settings ignore.

## Turning a source off

When a source fails or starts answering wrong values, `disabled_providers`
turns it off without a new release: the provider is refused before any cache
read or request (`SourceDisabledError`, the `source-disabled` problem), a
concept passes over it to its next candidate (the skip is recorded as
`skipped_<provider>_disabled` in the data source's warnings), and
`pyeconomics data sources` marks it in a Disabled column.

```shell
PYECONOMICS_DISABLED_PROVIDERS="bls, fred" pyeconomics data get us.unemployment.rate
```

```python
>>> from pyeconomics.data import configure
>>> configure(disabled_providers=["bls"]).disabled_providers
('bls',)
>>> configure(disabled_providers=()).disabled_providers
()
```

## Paid sources

A source you pay for is classed `byok` (your own subscription, with its key
and terms) or `premium-local` (a licence on your own machine, such as a
terminal's). Its data is for you alone: the hosted site, the hosted API and
their snapshots never serve it, and hosted mode refuses it before any request.
The source's own documentation names the keys it issues and its plans, and the
[premium data guides](premium/index.md) cover each one pyeconomics reads.

**Keys in parts.** A vendor that issues a key id and a secret has one
variable for each part, `<PROVIDER>_<PART>` (`ACME_KEY_ID`, `ACME_SECRET` for a
provider `acme`), and a keyring user for each, `<provider>:<part>`. Where the
vendor's own tools read variables of their own, pyeconomics reads those too,
after its own. `pyeconomics keys set acme` asks for each part in turn (or
reads one part per line with `--stdin`), `keys list` shows where each part
would be read from, and `keys delete acme` removes every part. `session_key`
takes the part as its third argument.

**Plans.** Name the plan you hold, so pyeconomics holds you to its limits and
its terms:

```toml
[plans]
acme = "pro"
```

or `PYECONOMICS_PLAN_ACME=pro`. An unknown provider or plan is a
`ConfigError`. Until you name one, the source's most restrictive plan applies,
usually its free tier. A plan whose terms forbid a use refuses it before any
request, naming the plan (`LicenceError`, the `licence-refused` problem): one
that forbids feeding a model refuses a model's live data, for instance. The
rate limiter adds the plan's limits per minute and per hour.

**Quotas.** pyeconomics counts each call to a paid source before it is sent,
against the plan's limits per day and month and its unique symbols per month.
At 80% of a limit a fetch warns `quota_near`, and past one it warns
`quota_exceeded`. A `byok` call still goes: the vendor decides what an extra
call costs. A `premium-local` call is refused before it is sent
(`QuotaExceededError`, the `quota-exceeded` problem, exit code 7), because a
terminal's licence can be suspended for overuse; wrap a call you mean to make
anyway in `quota.override()`, which still counts and warns:

```python
>>> from pyeconomics.data import quota
>>> with quota.override():
...     quota.overridden()
True
```

`pyeconomics data usage` prints the counts, and `pyeconomics data usage acme`
one source's:

```console
$ pyeconomics data usage
The usage ledger holds no call this month.
```

**The usage ledger** is one file beside the cache, `usage.sqlite3`, readable by
your user only and made on the first count. It holds provider ids, plan names,
UTC hours, days and months, counts, and a salted digest of each symbol, never a
symbol, a series, a value or a key. A vendor whose terms forbid tracking your
usage without your consent is counted only once you turn `track_usage` on. If
the file cannot be used, pyeconomics warns `usage_ledger_unavailable` once and
goes on without counting.

**The terms notice.** The first call to a paid source warns `terms_notice`,
with a link to the vendor's terms and the date pyeconomics last read them. It
shows once for each date, recorded in `notices.json` beside the cache
(readable by your user only), so it returns when the terms change.

**Caching.** A paid source's data is not cached unless you turn
`cache_licensed` on and your plan's terms allow storage; the first data
stored in a process warns `licence_notice`. Name a plan that forbids storage,
and that source's cached data is deleted at its next lookup
(`licensed_cache_purged`). A source whose terms forbid storage outright is
never cached, whatever the setting. Nasdaq Data Link is one: its terms license
the data for internal use on systems under your own control, so the data stays
on your machine, in memory only, and each fetch asks Nasdaq again. Databento's
agreement has no clause on storage, so its bars are cached under
`cache_licensed`; it ends every use of the data with the account, so empty the
cache (`pyeconomics cache clear --provider databento`) when you close yours.

## What is never logged or stored

- A key is a `Secret` from the moment it is read. It prints as
  `<Secret fred: redacted>`, and pickling and JSON refuse it.
- Once read, a key is scrubbed from every log record of every logger, URL
  encoded or not. That includes the request lines urllib3 writes at DEBUG,
  which carry FRED's key in the query string. It is also scrubbed from
  pyeconomics' own warnings and error messages.
- The query parameters that carry keys (`api_key`, `registrationkey`,
  `UserID`, `key`, `token`, `api_token`) are removed from any URL before a
  message or a
  log line holds it, and the `Authorization`, `Cookie` and key headers are
  dropped.
- Errors name a provider, a variable, a setting or a line number. They never
  name a value or a file path, and a failed request is reported without the
  original exception attached.
- Manifests, results and their exports (JSON, pandas, Parquet) carry no key,
  no SEC contact, no path and no environment value.
- The SEC contact is sent only in EDGAR's User-Agent header. It prints as
  asterisks and is scrubbed like a key everywhere else.
- The usage ledger and the notices file hold counts, dates, plan names and
  salted digests only: no symbol, series, value or key.
- FRED and ALFRED data are never written to disk, as FRED's terms require, and
  neither is any source or series whose terms forbid storage. What the cache does
  store is canonical JSON of data, never a key, and the file is readable by your
  user only ([the cache](cache.md)).

## If a key leaks

Treat a key that reached a log, a notebook, a commit, a chat or a shared
file as public:

1. **Replace it at the source.** Request a new key, and delete the old one
   where the source allows it: FRED's
   [API keys page](https://fredaccount.stlouisfed.org/apikeys), or a new
   registration with BLS, BEA, the Census Bureau, OpenFIGI or Tiingo, or
   through your account with EODHD, Nasdaq Data Link or Databento.
2. **Update where you keep it.** Run `pyeconomics keys set <provider>`
   again, or edit the environment variable or the `.env` file. Run
   `pyeconomics keys delete <provider>` to remove a stored key.
3. **Remove the copies.** Check shell history, notebook outputs, CI logs and
   commit history. A key pushed to a repository stays in its history until
   the history is rewritten, so replacing the key is what matters.
4. **If pyeconomics leaked it**, through a log line, an error or an export,
   report it privately through the
   [security policy](https://github.com/pyeconomics-dev/pyeconomics/security/policy).
   The maintainers ship a patched release and publish an advisory.
