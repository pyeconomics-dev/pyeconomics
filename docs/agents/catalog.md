# Catalog rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

From Phase 7 Step 4, which decides how the catalog is completed (ADR-0016;
decision numbers are its own). Every batch step (20 to 26, 28 to 34 and 36 to 44)
follows them, and each names the check that holds it. A check marked with a step
does not exist until that step adds it. The rules for data concepts are under Data
catalog rules.

What a batch builds:

- **Plan (1, 4, 15).** `syllabi/plan.toml` lists every entry, and
  `scripts/web/syllabi.py` is its one loader. A batch builds exactly the entries
  the plan assigns to it, at most twenty, in the plan's order. In the same pull
  request it moves each finished entry from `planned` to `implemented`, and an
  entry it cannot finish to a later batch, with the reason. It adds no entry of its
  own. The plan and the registry agree: `load_plan()` refuses it otherwise, and
  `tests/web/test_plan.py` runs it. A built entry's title, evidence and topics are
  its model's and the syllabus files', word for word.
- **Targets (6).** An entry names a target's topic exactly when it counts towards
  the target, and its batch comes before the target's release. A family that only
  touches a topic (the canon's exchange-rate models, say) names no topic until its
  model maps it. A topic no formula serves is listed under `unserved` with its
  reason.
- **Ids and packages (3).** An entry is a family of related formulas, built as one
  model with calculations. Its id has exactly two parts, whatever package holds the
  module (`syllabi/plan.schema.json`). A subpackage is only a place for files, for
  three or more related modules, listed in the domain's own `__all__`. A released
  model's module never moves. `micro` and `alternatives` turn live with their first
  model: an entry point, `planned: null` in `paths.ts` and a gallery script. A new
  domain needs an amendment to ADR-0016.
- **Definition of done.** Every model meets the Registry rules and ROADMAP §5
  "Model quality & governance" in full before it merges: `registry.validate()`, the
  golden, property, contract and parity suites, a first example a reader
  recognises, an evidence status, a cost class, and `worked=` (below). A model
  that misses one does not merge; the rest of its batch can.
- **Verified (2).** An entry is `verified` when each of its golden cases is covered
  by a recorded check: an oracle (a library that did not compute the model's own
  answer agrees within the case's tolerance, in a test marked `oracle`), or an
  evaluator (a subagent on another model than yours, given the inputs, the citation
  and the card's formulas, never the implementation or the expected value). The
  plan records the kind, the library's version or the evaluator's model, the date,
  the model's version and the cases. The loader refuses `verified` when a case has
  no check, and any check when the model's version has moved. An oracle covers a
  case only when a marked test computes that case's own inputs with the library: a
  test over drawn inputs covers none, which is why no model was `verified` when
  Step 6 wrote the plan. Never record a check that did not run. A batch also
  completes the checks of its domain's older models.
- **Sources (7, 14).** A golden case cites a source a reader can obtain, checked
  against the publisher or Crossref, never memory. No card, example, golden case or
  worked example derives from any program's curriculum, questions or examples
  (`tests/golden/_citations.py`; the audit before each wave's release).

What a model declares:

- **Worked example (8).** `worked=Worked(...)` on `@model`: the question, the
  answer sentence, one input to vary with three to five values, and the steps, each
  a value `compute` hands to `note(name, value)`. `compute` notes values it already
  has and computes nothing for it; a loop notes its array once, at the end. No
  result, hash, description or schema changes (`registry.validate()`'s `worked`
  rule and the byte-identity test, Step 10). `pyeconomics.learn.FORBIDDEN` holds
  the phrases no generated text may contain.
- **Heavy models (11).** A model whose work grows with an input declares
  `hosted_limits=(HostedLimit("paths", 100_000),)`. Hosted mode refuses more before
  `compute`, with the problem `hosted-limit`; the package and the local app do not.
  A test runs it with every limit reached at once, within its hosted budget, and one
  step past each refused (Step 19). Never lower a field's own bound for the hosted
  site's sake.
- **Personal circumstances (12).** A model that takes a person's taxes, goals,
  income, insurance needs or lifespan declares the tag `personal circumstances`,
  which puts the disclaimer on its card and page. Every rate, horizon and goal is an input,
  and no jurisdiction's law or recommendation is in the model. Hosted mode refuses
  it (`model-not-hosted`) until `surfaces/hosted.py` lists it with the date of an
  AI legal review recorded in `docs/operations/counsel-review.md` (a test holds the
  two equal, Step 19). Never call that review counsel's.
- **Adapters and estimators (9, 10).** An adapter is a model like any other, whose
  oracle is not the library it wraps. QuantLib, vollib and scikit-learn stay in the
  `test` group. Portfolio optimisation is native on SciPy, and a solver that does
  not converge raises. An estimator lives in `pyeconomics.estimators`, runs the
  registered model and keeps its canonical bytes. One of a design matrix passes
  `check_estimator`. One of a single series passes our own check, because
  scikit-learn's skips it silently; never write that it passed theirs (Step 19). A
  new library passes `scripts/checks/licences.py` and pip-audit on its whole
  closure and has a wheel on every CI cell. Read the licence files inside its
  wheel: the check reads metadata only.

How a program is named (7):

- **Cleared, under conditions:** the CFA® Program, the CIPM® designation, the CMT®
  Program and the CQF®. **Not cleared:** GARP's and the CAIA Association's. An
  uncleared program appears on no page of the site or the documentation, in no
  card, tag, tool description, release note or changelog entry, and has no file in
  `syllabi/`: the plan counts its families under a neutral target id. An issuer's
  answer is recorded in `docs/operations/permissions.md`, and clearing a program is
  a change to `scripts/web/syllabi.py`, never to a page alone: its file joins
  `CLEARED`, its names leave `UNCLEARED_NAMES` and its notice joins `NOTICES`.
  Every built page is read for those names (`docs/_ext/program_names.py`, which
  fails the documentation build, and `web/tests/site/`), and the loader refuses any
  issuer's mark (`MARKS`) in an id, a file name or the plan.
- **Files that wait** (amendment of 2026-12-27): the CMT® Program's file joins in
  Step 28 and the CIPM® one in Step 32, each once a person has confirmed its names,
  whose date goes in `checked`. Until then no page names either. The 2026 CFA®
  Program gets no file, and no file carries exam weights, though format 2 can.
- The conditions: the name as an adjective, its symbol at the first and most
  prominent use on each page, the issuer named, one plain text link, the notice
  `NOTICES` holds, no logo, and no mark in an id, a path, a query or a file name. A
  page says that a model relates to a topic area, never that it covers a program.
  A model's own text names no program.
- **No agent opens garp.org, cfainstitute.org or cmtassociation.org,** by any tool,
  a mirror or a search limited to them included: those sites refuse AI tools. A
  person reads the topic names and types or confirms them. A mapping changes only
  with the maintainer's review, recorded in the pull request.

How it ships:

- **Surfaces (13).** A batch writes no surface code. It regenerates the OpenAPI, MCP
  and registry snapshots with `--snapshot-update` and reviews them. The MCP tool
  list stays the headline and discovery tools; a batch model runs through
  `run_model` and adds nothing to the list but its domain's name (the list's size
  test, Step 8).
- **CI (4).** A full run at the plan's size stays within 30 minutes along its
  longest chain of jobs, and no job over 20 once Step 8 has split `web`. A batch
  adds its measured cost to `docs/operations/ci.md` (Step 8) and restructures the
  jobs first if it would break either.
- **Releases (5).** Batches merge on their own and ship in three waves (Steps 27, 35
  and 45), after the redesign has shipped. Each leaves `main` releasable, because a
  Phase 6 release may tag it first. Batches of one domain run one after another.
