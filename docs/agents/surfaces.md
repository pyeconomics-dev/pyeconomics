# Surface rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

From Phase 4 Step 2, which builds the surface core (ADR-0012):

- A surface (the CLI, the REST API, the MCP server, the exports) runs a model
  only through `pyeconomics.surfaces.invoke`, never `core.runner`,
  `pyeconomics.run` or `pyeconomics.bind`, and returns
  `envelope.canonical_bytes(result)` unchanged; a table or a summary goes beside
  those bytes, never in their place.
- No module under `core/` or `data/` imports a surface package, `surfaces/`
  imports no framework, and `import pyeconomics.surfaces` loads no data module
  (`tests/surfaces/test_surface_layering.py`).
- An error reaches a user only as `problems.problem_for(error)`, or through
  `problems.report`, which also logs one scrubbed record: the exit code, the
  HTTP status and the detail come from the table, never a raw message or a
  traceback. A new `PyeconomicsError` subclass in core, the data layer or the
  surfaces gets its own row in `problems.ROWS`, or the walking test fails; a new
  sink joins `tests/surfaces/test_problem_canary.py`.
- Decode a caller's inputs with `surfaces.codec`; hosted mode passes
  `budgets.HOSTED_BODY_LIMIT`. Validation stays the model's own.
- `pyeconomics.surfaces` exports the function `invoke`, which hides the module
  of that name: `import pyeconomics.surfaces.invoke as m` binds the function, so
  import from the module with `from pyeconomics.surfaces.invoke import ...`.
- The command line (`pyeconomics.cli`, Phase 4 Step 4) loads Cyclopts and rich
  only when it is built, and `--version` and `--help` discover no model
  (`tests/surfaces/test_surface_layering.py`). A command takes `context:
  ContextParameter`, writes UTF-8 bytes through `cli.output.Streams` (never
  `print`), imports the data layer inside its body, and raises: the exit code
  comes from the error table, and `cli.context.UsageError` (exit 2) is only for
  a command line written wrongly. A generated command sets both its
  `__signature__` and its `__annotations__`, because Cyclopts reads the latter.
- A key reaches the command line only in `keys set`, from a hidden prompt or
  `--stdin`, wrapped in a `Secret` at once and stored with
  `data.credentials.store_key`; never as an argument or an option.
- The exports (`pyeconomics.exports`, Phase 4 Step 5) read every value through
  `exports.layout.subject`, so each format carries the data's attributions,
  notices and manifest; a new format or exportable type adds its case there and
  to `tests/providers/test_export_notices.py`. A CSV or XLSX text cell goes
  through `escape_text`; a number never does. XLSX numbers are written as their
  shortest round-trip text (openpyxl's own `%.16g` drops a bit), and an XLSX
  file records the second it was written, so a test compares two by their
  sheets' values (`export_support.xlsx_sheet`), never their bytes. `check_bundle`
  reads the JSON members only and executes nothing; `reproduce.py`'s text is
  the `exports.reproduction.REPRODUCE_SCRIPT` constant (the wheel admits only
  `.py` files), standard library until it imports pyeconomics.
  `docs/cli.md`'s `console` examples run in the tests and exit 0, its `shell`
  examples read live data and must exit 7 offline, and `text` examples do not
  run (`tests/cli/test_cli_docs.py`).
- The REST API (`pyeconomics.server`, Phase 4 Step 6) builds every route from
  the registry in `create_app`. A run reads the raw body (or decodes
  `?inputs=`), runs `invoke` through the worker pool (`server.pool`) and answers
  its bytes unchanged; every error reaches the caller through the exception
  handlers or the guard middleware as `problem_response(problem)`. A serving
  error (a route, a method, a host, a full queue) is a class in
  `surfaces/service.py` with its own row. Messages to a worker are canonical
  JSON headers and raw bytes (`server.work`), never a pickle, and the modules a
  worker loads (`pool`, `work`, `formats`, `settings`, `logs`) import no web
  framework (`tests/server/test_server_layering.py`). The server logs route
  templates and problem records only (`server.logs`), never a path or a query.
- A server test uses `server_support.client()` (an inline pool, addressed to
  127.0.0.1, which a local server requires) and carries `pytestmark =
  LOOPBACK_ONLY`: asyncio's event loop needs a socket pair, which
  `--disable-socket` refuses, so loopback hosts are allowed and every other
  connection is still refused; a doctest cannot carry the mark, so no doctest
  starts an event loop. A toy a spawned worker runs lives in `server_support.py`
  (importable by name) and is installed through `ServerSettings.worker_setup`.
  The OpenAPI snapshot records each model's own schemas by digest; after an
  intended change, `uv run pytest tests/server --snapshot-update` and review.
- Hosted mode (Phase 4 Step 7): `_Guard` runs the edge check
  (`server.edge`) and the rate limits (`server.limits`) before any route.
  The edge credential and the Redis URL come only from the environment, are
  registered with redaction and never logged; the credential is held as its
  digest and compared in constant time, and only a matched request's
  `CF-Connecting-IP` is read (local mode never reads the credential). Limits
  key by `edge.client_key`, keep counts in Redis only from
  `PYECONOMICS_RATELIMIT_URL` (`rediss://` for a remote host), and fail closed
  for runs and series. A hosted-mode test that is not about limits passes
  `rate_limits=RateLimits.off()`, or the default limits answer its loop 429.
- A GET run answers through `server.run_cache` (`ETag: W/"<result_sha256>"`,
  `Cache-Control` from the worker's data records: a bound run is cacheable only
  when every record is hosted-safe under terms that allow storage); a POST run
  and every problem are `no-store` and never cached. A problem's text that
  points to local mode gives the command (`budgets.local_command`).
- The API fuzz (`tests/server/test_api_fuzz.py`, marker `fuzz`, the `fuzz`
  group) runs only in ci.yml's `api-fuzz` job, with keys present and every data
  request answered 404 by `server_support.install_fuzz_world`, so any 5xx it
  finds is a bug. The generated clients run only in the `clients` job; Node
  tooling lives in `tools/node` (`npm ci --ignore-scripts`, lockfile committed,
  `npm audit --audit-level=high` in the gate, a patched transitive version
  pinned through `overrides`).
