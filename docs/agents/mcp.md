# MCP rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

From Phase 4 Step 8, which builds the MCP server (ADR-0012 decisions 13 and 14):

- `pyeconomics.mcp` is built on the SDK's low-level `Server`, because every
  schema is generated (MCPServer derives schemas from Python signatures). Tools
  come from `mcp.tools.build_tools`, sorted by name; a model's own tool is named
  from its id (`^[a-z0-9_]{1,64}$`) and only `mcp/headline.py` names a model id
  (`tests/mcp/test_mcp_layering.py`). A tool's input schema is its model's own;
  every output schema is a self-contained 2020-12 document with an object root.
- A run answers `Result.to_json()` as text, its parsed object as structured
  content and `envelope.summary_of` as a second block; a failure answers its
  problem's JSON (`problems.report`); an unknown tool is a protocol error. No
  title, description or template addresses the assistant
  (`test_no_description_or_title_addresses_the_assistant` scans them).
- The `llm_use` gate: a tool that reads data passes the server's
  `LlmUsePolicy` (`llm_use=` on `invoke`, `bind`, `data.get`, `resolve`) and its
  answer goes through `surfaces.gate.check_document` before it is sent. The
  opt-in to unclear data is the `allow_unclear_llm_use` setting only, read when
  the server is built: never a tool argument, never `configure()`. Without a
  policy the data layer never reads `llm_use`, and `Skip.to_dict` keeps a skip's
  JSON as it was.
- `/mcp` in the REST server runs every run and series through
  `service.outcome(Task(..., llm_use=...))` (the pool and its budgets), never
  through the GET run cache; `route_kind` trusts `Mcp-Method` and `Mcp-Name`
  only on a 2026-07-28 request (the SDK checks them against the body there) and
  counts any other MCP request as a run. The endpoint takes POST only: a GET
  would hold an SSE stream open.
- Test through the SDK's `Client` in memory (`tests/mcp/mcp_support.py`, with
  `LOOPBACK_ONLY`); a protocol error needs `raise_exceptions=False` and a
  `try` inside the client's own work, or the task group wraps it. `stub_world`
  gives every real provider's metadata over canned frames from 2018. After an
  intended tool change, `uv run pytest tests/mcp --snapshot-update` and review.
  The Inspector checks run only in ci.yml's `mcp-inspector` job
  (`scripts/mcp/inspector_checks.py`).
- MCP Apps (Phase 4 Step 9, ADR-0012 decision 15): `mcp/apps.py` holds the
  chart page `ui://pyeconomics/chart` as a string constant. It loads one script,
  Plotly.js pinned by version and Subresource Integrity from the one origin its
  CSP metadata names, with no inline handler, no evaluation and no connection
  (`tests/mcp/test_mcp_apps.py`). `PLOTLY_JS_VERSION` and `PLOTLY_JS_INTEGRITY`
  follow the Plotly.js the `plot` extra's Plotly bundles: when a Plotly bump
  fails that test, check the CDN file is byte for byte the bundled one and move
  both. Every run tool carries `_meta.ui.resourceUri`; a run's figure travels
  only in the result's `_meta` (`pyeconomics/figure`), never in its structured
  content or text.
- The MCP Registry entry is `server.json` (Step 9, decision 16): its versions and
  its `--from "pyeconomics[mcp]==<version>"` follow pyproject.toml's version
  (`tests/mcp/test_mcp_registry_entry.py`), so a version bump edits it too.
  `.github/workflows/mcp-registry.yml` publishes it, through OIDC from the
  protected `mcp-registry` environment, on a published release or a dispatch on
  the release's tag; `mcp-publisher` moves only by version and SHA-256 together.
- The agent tasks are `scripts/mcp/agent_tasks.py`, one table for CI (their
  scripted calls, `tests/mcp/test_mcp_agent_tasks.py`) and the live evaluation
  (`scripts/mcp_agent_eval.py`, the maintainer's machine only), which writes
  `docs/mcp-evaluations.md`. After changing a tool's name, description or schema,
  rerun the evaluation and commit its page.
  Where the agent's requests pass a de-identifying gateway on loopback, a long
  number in a tool's answer reaches the agent as a placeholder, which it takes
  for missing data; the script then tells it `GATEWAY_NOTE`, one sentence that
  names no tool, and the page says so (`tests/mcp/test_mcp_agent_eval.py`).
- The stand-in world (`tests/data/catalog/catalog_world.py`) answers synthetic
  data and refuses to unless `PYECONOMICS_CACHE_DIR` is set: never run it outside
  pytest, where its answers would land in the user's cache and be served later
  as live data.
