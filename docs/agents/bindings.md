# Bindings rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

From Phase 3 Step 12, which binds models to data (ADR-0011 decision 16):

- A model reads data only through `bindings=(Binding(field, concept, ...),)` on
  `@model`: plain data from `pyeconomics.core`, never a fetch in `compute`. A
  model with bindings declares a `default` profile, binds a numeric field once
  per profile, gives an array field `AsOf.WINDOW` with a `window` within its
  `max_length` (or, for a curve's row of tenors, `tenors=` naming the array of
  years that pairs with it; a matrix field, a tuple of rows, reads a table
  concept's window of rows, with `columns=` to keep some columns in order), and
  names a catalog concept (permanent ids, decision 15).
  `registry.validate()` reports the structural problems under the `bindings`
  rule; `uv run python -c "from pyeconomics import data;
  data.validate_bindings()"` checks the concepts against the catalog.
- Resolution lives in `pyeconomics.data.bindings` (a pure module on
  `PURE_MODULES`); `pyeconomics.core.binding` imports nothing from the data
  layer. `pyeconomics.bind` is exported lazily, so `import pyeconomics` still
  loads no data module: keep any new package-root function that needs the data
  layer behind the same lazy import (`tests/data/test_layering.py`).
- Real time is the default. A bind with an `as_of` date reads the vintage
  published by then; where no source usable in the mode keeps vintages, or the
  policy is `LATEST`, it reads the latest data and records `revised_data` in the
  field's `DataSource` and in the result's warnings. Never pass revised data off
  as real-time, and never turn a missing key or an empty offline cache into
  revised data: those raise. A frame note that describes the whole series becomes
  a record's warning code only if `cache.policy.NOTE_WARNINGS` lists it.
- Manifest schema 2: `data_sources` holds one record per bound field, sorted by
  field. A record holds no URL but the terms page, no host, path or key, and a
  retrieval time that is a fact about the data; the manifest holds no clock of the
  run. `result_sha256` and `inputs_sha256` never cover the manifest. An override is
  recorded as user-supplied by field, never by value.
- Test a bind with `bind_model(model, registry=..., transport=...)` over scripted
  providers (`tests/data/bindings/bound_support.py`), offline, and prove a key
  reaches no sink with `LeakCheck.bound` and `LeakCheck.result`.
- A model with several calculations is bound with `calculation=...` and reads
  only that calculation's fields, so one profile serves the family. A value from
  periods back is bound with the `lag(periods=n)` transform; an `AsOf.PERIOD`
  binding reads up to the end of the period containing the date, no further. With
  no date it reads the period containing the day the data was read
  (`retrieved_at`, never a clock), because a projection's last observation is
  years ahead.
- Window bindings of one frequency end on one date (the earliest last
  observation), so a model may pair array fields by position; a window read
  through `convert` is sized in the target frequency. A growth rate bound with
  `pct_change` is a `Return`; shared least squares is `core.least_squares`.
