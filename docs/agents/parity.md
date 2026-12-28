# Parity rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

From Phase 4 Step 10, which proves the surfaces generated (ADR-0012 decisions 2
and 3):

- `tests/parity/` asks every golden case of every model, and every bound
  model's default profile, of the Python API, the CLI (`--format json`, one
  newline removed), the REST API and MCP `run_model` (its text and the canonical
  JSON of its structured content), and requires the same bytes, or the same
  problem slug, status, exit code and detail. A parity failure is a bug in the
  surface that changed the bytes: fix the surface, never loosen a comparison.
- The harness (`tests/parity/parity_support.py`) keeps one CLI application
  (`cli.app.run_line` with a prebuilt app), one REST app and one MCP client per
  module; a new parity module reuses them rather than starting a surface per
  case.
- Bound runs use `parity_world.py`'s stand-ins at `AS_OF`, with canary keys and
  `LeakCheck`, and empty the cache before each surface (a cached series would
  record `cache_hit`). MCP binds under its `llm_use` policy, so its answers are
  compared with the Python API's under the same policy. A new bound model whose
  default profile needs inputs that are not data adds them to
  `parity_world.GIVEN`; one the stand-ins cannot serve gets a frame there.
- `test_generator_guard.py` fails on a string literal (docstrings aside) in
  `cli/`, `server/` or `mcp/` that names a model id; `mcp/headline.py` is the
  one declared list.
- ci.yml's `parity` job repeats the comparison out of process on the built
  wheel (`scripts/parity/check_installed.py`), for one golden case per domain.
