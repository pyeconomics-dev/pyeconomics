# Snapshot rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

From Phase 5 Step 8, which builds the hosted data plane (ADR-0013 decision 6):

- Hosted mode with `PYECONOMICS_SNAPSHOT_DIR` reads every series from the
  snapshot (`data/snapshots/reader.py`), answered in
  `DataProvider.fetch_with_origin` after the licence gate and before the cache
  or any transport; the other operations are refused there, and the service
  never falls back to a live fetch. Without the directory, or inside
  `cache.bypass()`, hosted mode fetches per request as in Phase 4. The resolver
  does not skip a keyed candidate for a missing key while the snapshot answers.
- The set (`data/snapshots/set.py`, pure) is computed: every hosted-safe
  originator candidate of every catalog concept and bound-model profile whose
  terms allow storage. Never edit it by hand: change the catalog, or the
  declared `SEP_MEETINGS` and `HISTORY_STARTS` (a source that serves a series
  only by window). `tests/data/snapshots/test_snapshot_set.py` pins its size.
- A source that answers a read without dates with less than its history is
  read by window too: BLS answers its latest three years, so `bls` names the
  years of every request, from the series' first year in `bls.FIRST_YEARS`
  (checked against the source; `HISTORY_STARTS` reads the same table), and
  `HISTORY_SPANS` says how far one run reaches where one request serves more
  than the writer's year. A hosted-safe source joins the snapshot only after
  its whole-history read has been compared with the history its own site shows.
- The parts of a history read apart are joined by what their numbers are
  (`data/history.py`: `shape`, `alike`, `splice`, which the writer and `bls`'s
  windows share), never by their terms: a notice may carry the day of the read
  (BLS's does), and a history that restarts keeps only its last 45 days. A table
  part whose columns are some of the newest part's joins it with `None` where a
  column did not yet exist (a Treasury tenor before its first day, issue #447);
  one with a column the newest lacks is another shape. Before
  a source is first read by window, rehearse the writer against the source
  itself into a temporary directory: a run as the series is held now, then two
  by window, with the observation counts in the pull request. Unit tests with
  scripted providers did not show what the first staging run did.
- The writer (`python -m pyeconomics.data.snapshots write`) runs only in hosted
  mode, inside `cache.bypass()`, checks the provider's and each series' own
  terms before it keeps anything, never overwrites an object, and writes
  `current.json` last. A failure keeps the last good data, marked with the
  failure's problem slug (`writer.FAILURE_SLUGS`, held equal to the error
  table, since `data/` imports no surface).
- Objects are gzip canonical JSON of the cache's frame codec, read back through
  `snapshots.codec` only: a size and an expansion cap, the SHA-256 in
  `current.json`, and names only of the form `<run-id>/<provider>.json.gz`.
- The heartbeat URL is a secret: read only by `config.snapshot_heartbeat()`,
  registered with redaction, sent through the transport to `writer.HEARTBEAT`'s
  one host. A series outside the snapshot is `SnapshotMissingError`
  (`not-in-snapshot`, 404, exit 7) with `errors.local_data_command`, the same
  text as `budgets.local_data_command`.
- Test with `tests/data/snapshots/snapshot_support.py` (scripted providers, a
  fixed clock, `reader.override`); `isolated_configuration` resets the reader.
