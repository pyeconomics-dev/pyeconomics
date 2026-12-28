# Data catalog rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

From Phase 3 Step 11, which builds the semantic catalog and resolver (ADR-0011
decision 15):

- A concept is one `Concept` in a topic module under `src/pyeconomics/data/
  catalog/` (its shapes are in `definitions.py`). Its id is dotted snake_case
  of three or four parts and is permanent once released: the `released-concept`
  rule of `registry.validate()` fails on a released id the catalog lacks.
- A concept is exact. Every candidate must deliver the concept's unit kind,
  frequency and seasonal adjustment (with the declared transforms), and the
  resolver fails over only between candidates that do. List the originator
  first, then a library-only aggregator, then a vendor, then a premium source
  (the four tiers; "The fallback policy" under Premium data rules). A
  hosted-mode request resolves an originator or refuses with a `LicenceError`; it
  never falls back to an aggregator.
- Verify a new concept three ways: `uv run python -c "from pyeconomics.data
  import registry; registry.validate()"`, the offline suites under
  `tests/data/catalog/`, and its live resolution (`uv run pytest -m live
  --force-enable-socket tests/data/catalog/test_live_concepts.py`).
- A transform has its name and schema in `core/transforms.py` and its
  implementation in `data/catalog/transforms.py`; a test holds the two equal.
  A transform never fills a gap, invents a date or carries a value forward.
- A caller's transform (`data.get(..., transform=)`, Phase 5 Step 9) is one of
  `core.transforms.SERIES_TRANSFORMS`, read by `parse_series_transform`: the
  fetch starts at `resolver.widened_start`, the result is cut to the window and
  every source record lists the canonical text last. A table, or a transform
  that combines series or picks a binding's date, is `InputError`.
- A candidate a vintage-keeping provider serves without that series' vintages
  (FRED's daily rates, which ALFRED does not hold) is `vintages=False`: a
  vintage request skips it and a binding reads it as revised data. Probe a new
  FRED candidate as of a past date before you add it. A provider whose archive
  begins on a date declares it, `ProviderInfo.vintages_from` (CBO's first
  report, 2024-02-07; issue #195): a vintage before it is skipped as
  `vintage_unsupported` and a bind as of an earlier date reads revised data,
  labelled, through the same path, so a vintage never archived is never asked
  for and revised data is never passed off as real-time. The stand-in world
  (`catalog_world.py`) honours the declaration. A candidate's `column`
  takes `{parameter}` placeholders as its series key does.
- The resolver reads no clock and does no I/O; providers fetch. Concept pages
  and the sources summary are generated from metadata at documentation build
  time, offline, and read no key.
