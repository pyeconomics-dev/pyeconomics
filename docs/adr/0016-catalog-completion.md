# ADR-0016: Catalog completion

- Status: Accepted
- Date: 2026-12-25
- Deciders: Nathan Ramos, CFA (maintainer)
- Parent: ROADMAP §4 7.1 to 7.6; §5 "Model quality & governance", "Legal & brand
  guardrails" and "Release & tagging"
- Extends: ADR-0003 (permanent ids, minor releases), ADR-0004 (the licence
  allowlist), ADR-0012 decisions 13 and 14 (the MCP server's tools) and ADR-0013
  decision 12 (the syllabus seed), by addition
- Amended 2026-12-27 (syllabus files, Phase 7 Step 6): the 2026 CFA® Program
  gets no file, the CIPM® file waits for Step 32 and the CMT® file for Step 28,
  and no file carries exam weights. See "Amendment of 2026-12-27" under decision
  7.

## Context and problem

The registry holds 50 models in 13 domains. Phase 7 adds about 460 more in 23
batches (Steps 20 to 44), most of them in parallel worktrees, each batch in a
conversation that has read none of the others. What an entry is, when it counts
as verified, what it may wrap, how it runs on the hosted site and how it names a
certification program have to be settled once, before Step 6 writes the plan.

What the repository and the outside world hold today, checked on 2026-12-25:

- **Nothing records what is planned.** `/coverage/` says each registered model
  "is verified", meaning that it meets the definition of done. 31 of the 50 have
  a test against an independent library (`@pytest.mark.oracle`); 19 have none.
- **CI is slower than the roadmap's draft assumed.** In the last four successful
  runs on `main` the longest job, `web`, took 16.5, 17.6, 19.8 and 23.4 minutes,
  and a run took 25 to 43 minutes from its first job's start to its last job's
  end, waits for a runner included.
- **Hosted mode limits time only.** Five models are `heavy`. No model can say
  that hosted mode takes fewer paths than the package does, and nothing can keep
  a model off the hosted site.
- **Two issuers reserve their names.** GARP's and the CAIA Association's terms
  allow no use without written consent. GARP's, CFA Institute's and the CMT
  Association's sites also refuse AI tools (decision 7).
- **Libraries differ by platform.** CI runs Python 3.12 to 3.15 on three
  systems, and several optimisation libraries lack a wheel on one of those
  twelve cells (decision 9).

## Decision drivers

- **A count means what it says.** Planned, implemented and verified each have
  one definition and a test.
- **Quality does not fall as the catalog grows.** The four-hundredth model meets
  what the first one met.
- **Batches do not wait for each other.** A session finds every shared rule
  written down and every shared mechanism built.
- **Respect for the issuers.** Their names, pages and text are used only as this
  record allows.
- **A small install and an open licence.** ADR-0004's allowlist and the Wheel
  rule hold for every new library.

## Considered options

The overall choice:

1. **One plan, one definition of verified, batches released in three waves.**
   The fifteen decisions below.
2. **Add models as demand appears, with no plan.** Rejected: ROADMAP §4 7.1
   promises a public measure of progress and 7.6 requires a complete CFA®
   Program outline, and neither can be shown without a list.
3. **Wrap a large library and expose its functions.** Rejected: the card, the
   units, the citations and the tested values are what pyeconomics adds, and no
   wrapped function brings them.

## Decision outcome

Chosen option: **1**, because a list with tested statuses is what makes both the
targets and the progress checkable, and it lets batches run side by side.

### 1. The catalog plan and its statuses

**Context.** ROADMAP §4 7.1 asks for a matrix of planned, implemented and
verified. The registry knows only what exists. `scripts/web/syllabi.py` loads
every TOML file in `syllabi/` as a syllabus, limits every text to 40 characters
and accepts model ids of exactly two parts.

**Options.**

1. *Drafted:* `syllabi/plan.toml` with its own JSON Schema, loaded only by
   `scripts/web/syllabi.py`, one of three statuses for each entry.
2. GitHub issues, one for each entry. Rejected: a build cannot read them
   offline, and no test can hold them to the registry.
3. Placeholder models in the registry. Rejected: a surface would offer a model
   that does not run.

**Decision.** Option 1. `syllabi/plan.toml` is validated by
`syllabi/plan.schema.json`, and the syllabus loader skips it by name. An entry
holds:

| Field | Content |
| --- | --- |
| `id` | The permanent id, of exactly two parts (decision 3). The domain is its first part and is not stored again |
| `title` | At most 80 characters, in our own words |
| `topics` | The syllabus topics it serves, as `<syllabus id>:<topic id>` |
| `targets` | The neutral id of each target it counts towards, which a program without a file in the repository still has (decision 7) |
| `evidence` | The evidence status its card will carry |
| `status` | `planned`, `implemented` or `verified` |
| `batch` or `deferred` | For a planned entry, the step that builds it or the reason it waits (at most 200 characters) |
| `checks` | For a verified entry, what decision 2 records |

A second list names each topic that no formula serves, with its reason, so none
counts as a gap or as covered. The loader refuses an issuer's mark anywhere in
the plan. A test fails when a registered model is missing from the plan, when an
entry marked `implemented` or `verified` is not registered, or when a topic or a
batch does not exist.

**Consequences.** Step 6 writes the plan, the schema, the loader and the test.
Step 12's `/coverage/` and the documentation's matrix read the statuses from it.
A batch edits the plan in the pull request that adds its models.

**Sources.** ROADMAP §4 7.1 and 7.5; `scripts/web/syllabi.py` (`load`,
`MAX_TEXT`); `syllabi/schema.json`.

### 2. What verified requires

**Context.** The draft counts an entry as verified when a library agrees on
every golden case, or when an evaluator on another model re-derives every one.
31 models have a library test today. Such a library often cannot compute a
model's edge cases, or computes them by another convention.

**Options.**

1. *Drafted:* one kind of check covers every golden case.
2. Either kind, case by case, until every case is covered. A library checks the
   cases it computes and an evaluator the rest.
3. The definition of done alone, as `/coverage/` says today. Rejected: it is the
   implementer's own work, and a formula read wrongly passes its own tests.

**Decision.** Option 2. An entry is `verified` when every one of its golden
cases is covered by at least one recorded check:

- **An oracle:** a library that did not compute the model's own answer agrees
  within the case's tolerance, in a test marked `oracle`.
- **An evaluator:** a subagent on another model than the implementer's is given
  the case's inputs, its citation and the card's formulas, and neither the
  implementation nor the expected value. It writes its own calculation, and its
  answer agrees within the stated tolerance.

A check records its kind, the library with its version or the evaluator's model,
the date, the model's version and the names of the cases. An evaluator that
could not open the cited source says so, and the case then counts only if its
citation was checked against the publisher or Crossref. The loader refuses
`verified` when a golden case has no check or when the model's version has
moved, so a changed model goes back to `implemented` until it is checked again.

No model is `verified` because it was registered before this record. Step 6
records the checks that exist, and the batch of each model's domain completes
the rest.

**Consequences.** The first honest count is lower than what `/coverage/` says
today: at most 31 of 50 before the batches start. Step 12 replaces the page's
sentence. An evaluator run is part of every batch's cost.

**Sources.** The count of `@pytest.mark.oracle` marks under `tests/` against the
registry, 2026-12-25; `web/src/pages/coverage/index.astro`; ROADMAP §5 "Model
quality & governance".

### 3. Entries, ids and subpackages

**Context.** An id is permanent once released (ADR-0003). The registry's pattern
admits two or three parts, but the site's addresses, the syllabus schema and the
documentation's paths have only ever held two.

**Options.**

1. *Drafted:* an entry is a family of related formulas, built as one model with
   calculations; a domain may grow subpackages.
2. A model for each formula. Rejected: it multiplies pages and golden files
   without telling a reader more.
3. Three-part ids that follow the subpackage. Rejected: an id would then change
   meaning when code moves, and every address rule would need a second case.

**Decision.** Option 1, with four rules:

- **Every id has exactly two parts**, `<domain>.<name>`, whatever package holds
  the module. The plan's schema enforces it.
- **A subpackage is a place for files and nothing else.** A batch may add one
  when three or more related modules belong together, and lists its models in
  the domain's own `__all__`. Step 29 places its credit families in
  `fixed_income/credit/`. A released model's module never moves.
- **`micro` and `alternatives` turn live with their first models** (Steps 25 and
  28): an entry point in `pyproject.toml`, `planned: null` in
  `web/src/lib/paths.ts` and a gallery script, in the same pull request.
- **A new domain needs an amendment to this record.** None may be named `paths`,
  which ADR-0015 decision 2 reserves.

**Consequences.** The fifteen domains in `core/spec.py` are the whole list. An
extension of a released model by a new calculation is a minor change; one that
changes an existing output moves its version.

**Sources.** `src/pyeconomics/core/spec.py` (`MODEL_ID`, `DOMAINS`);
`web/src/lib/paths.ts`; `syllabi/schema.json`; ADR-0003; ADR-0015 decision 2.

### 4. The batch, its size and the CI budget

**Context.** The draft set 30 minutes for a full run ("about 15 today") and 20
minutes for one job. Measured, a run already takes more, and `web` is over the
job limit in one run of four.

**Options.**

1. *Drafted:* at most twenty entries a batch; a full run within 30 minutes and
   no job over 20, from now on.
2. The same limits, with the job limit in force once Step 8 has split the jobs.
3. No limit on size. Rejected: a session loses its thread long before forty
   models, and a reviewer sooner.

**Decision.** Option 2.

- A batch holds **at most twenty entries**. Its session may give entries to
  subagents, each in its own worktree. A domain that needs more gets another
  batch by amendment, never a larger one.
- **A full CI run at the plan's size finishes within 30 minutes**, measured
  along its longest chain of jobs without the wait for a runner.
- **No job takes over 20 minutes** once Step 8 has split `web`, the longest one.
- Step 8 measures the cost of a model in each job and projects it to the plan's
  size in `docs/operations/ci.md`. Each batch adds its measured cost there, and
  one that would break the budget restructures the jobs first.

**Consequences.** Step 8 starts from 16.5 to 23.4 minutes for `web` and up to
16.4 for a Windows test cell. Time spent waiting for macOS runners stays outside
the budget, because no change here shortens it.

**Sources.** The four latest successful `ci.yml` runs on `main`, 2026-12-22 to
2026-12-25, read through GitHub's API on 2026-12-25.

### 5. Waves, their order and their releases

**Context.** ROADMAP §4 7.2 says a minor release follows each batch, and §5's
table says "one per batch". There are 23 batches. A release takes a rehearsal on
TestPyPI, four production approvals from the maintainer and a check in
production.

**Options.**

1. *Drafted:* three waves, each released as one minor version.
2. A release for each batch. Rejected: 23 rehearsals and 92 approvals.
3. One release at the end. Rejected: users would wait for every batch, and one
   late fault would hold back all of them.

**Decision.** Option 1.

| Wave | Batches | Release |
| --- | --- | --- |
| 1, the first families in demand order | Steps 20 to 26 | Step 27 |
| 2, the 2027 CFA® Program outline | Steps 28 to 34 | Step 35 |
| 3, the wider literature | Steps 36 to 44 | Step 45 |

Each release takes the next minor version no release has used. A batch still
merges on its own and leaves `main` releasable, so a Phase 6 release may carry
finished batches earlier.

**Consequences.** ROADMAP §4 7.2 and §5's release table are amended by this
step. A user may wait for a whole wave to install a model that is already on
staging.

**Sources.** ROADMAP §4 7.2, §5 "Release & tagging"; `deploy-production.yml`.

### 6. The targets

**Context.** ROADMAP §4 7.6 requires the 2027 CFA® Program outline in full and
left the FRM, CAIA and CIPM targets to be set here.

**Options.**

1. *Drafted:* the outline in full; the quantitative families of FRM, CAIA and
   CIPM; crosswalks only for CMT and CQF.
2. The CFA® Program alone. Rejected: the parent names the others, and most of
   their families serve several programs.
3. Every program in full. Rejected: technical analysis and stochastic calculus
   at the depth CMT and CQF teach would need batches that serve one program.

**Decision.** Option 1. A target is met when every formula family it names is
`verified` in the plan. A topic no formula serves counts neither way.

| Target | Met by |
| --- | --- |
| The 2027 CFA® Program: every formula family in the 28 topic areas of its three levels, the three Level III pathways among them | Step 35 |
| FRM Part I: its four areas (risk management foundations, quantitative analysis, markets and products, valuation and risk models) | Step 35 |
| FRM Part II: the formula families of market, credit, operational, and liquidity and treasury risk, and of risk in investment management; none for current issues | Step 45 |
| CAIA Level I: every topic on its 2027 public page | Step 35 |
| CAIA Level II: its quantitative families | Step 45 |
| CIPM: both levels, multi-currency and fixed-income attribution and style analysis among them | Step 35 |
| CMT and CQF: a crosswalk of what exists and what is planned | No target |

The CAIA Association's page shows six Level I topics, with private equity and
private debt sharing one; the roadmap's draft counted seven. The families are
the same.

**Consequences.** 23 batches of twenty hold about 460 entries beside the 50
registered. Step 6 states the count for each target and wave, and proposes a
further batch where a target needs one. These targets claim formula families and
nothing about an exam.

**Sources.** ROADMAP §4 7.1 and 7.6; [S1] for CAIA; `syllabi/analyst-program-
2027.toml` for the 28 areas; the roadmap's own reading of 2026-12-20 for FRM and
CIPM, which a person confirms in Step 6 (decision 7).

### 7. The issuers' marks

**Context.** Five bodies issue the programs above. Their rules, read again on
2026-12-25:

| Issuer | On its name and marks | On links | On AI and automated reading |
| --- | --- | --- | --- |
| CFA Institute | Adjective use; the symbol at the first and most prominent use of each mark on a page and the first use in a section; its own notice; no mark in a URL [S2] | Text links open to anyone [S3] | Refused, simple access included [S3] |
| GARP | No use of "GARP's name, trademarks, logos, or other proprietary material without GARP's prior written consent" (section 3) [S4] | Text links, removed on request [S4] | Refused; content may not "feed, seed, or prompt any generative AI systems" (section 7) [S4] |
| CAIA Association | No use of its marks "without our prior express written permission specifically for each use" [S5]; never a noun, plural or possessive, and the Association's names always with ® [S6] | Deep links prohibited; it may reject any link [S5] | No rule found |
| CMT Association | "CMT Marks can only be used by charterholders who are Members in good standing"; adjective use; its own notice [S7] | No rule found | `robots.txt` refuses AI crawlers and says access accepts its signals [S8] |
| CQF Institute (Fitch Learning) | No rule on the name; its home page writes "CQF®" as its trademark [S9] | No rule found for its pages | No rule found; no systematic download into a database [S10] |

An AI legal review, by an evaluator on another model, answered on the same day
whether this project needs consent for a crosswalk file, a coverage page, a
study path and a release note. It is recorded in
[`counsel-review.md`](../operations/counsel-review.md) as an AI review, never as
counsel's. In short: United States law asks for no consent to name a program
truthfully, but the federal appeals court that covers Florida has left open
whether the defence other circuits use exists there. It advises naming CFA
Institute's, the CMT Association's and the CQF Institute's programs under
conditions, and asking GARP and the CAIA Association first.

**Options.**

1. *Drafted:* name each program as its issuer's guidance allows, and ask where a
   review finds consent needed. The draft had agents read the issuers' pages.
2. The same, with an issuer's pages read by a person wherever its site refuses
   AI tools, and one stated way out if a letter is never answered.
3. Name every program now, as the law allows. Rejected: it uses two bodies'
   names against terms this project has read, to gain a few months.
4. Name none. Rejected: a reader looks for a program by its name, and three
   issuers give no reason to hold back.

**Decision.** Option 2.

- **Cleared now, under the conditions below:** the CFA® Program and the CIPM®
  designation (CFA Institute), the CMT® Program (CMT Association) and the CQF®
  (CQF Institute).
- **Not cleared: GARP's and the CAIA Association's programs.** Each gets one
  letter once this decision is accepted. Until it answers, its program is
  planned, built and counted, and named on no page of the site or the
  documentation, in no release note and in no card, tag or tool description. It
  has no file in `syllabi/`: the plan counts its families under a neutral target
  id. This record, the roadmap, `AGENTS.md`, `counsel-review.md` and
  `permissions.md` name the programs, because they plan the work and ask the
  question; none is published on the site or the documentation.
- **The conditions, for every cleared program:** the name as an adjective, with
  its symbol at the first and most prominent use on each page; the issuer named;
  one plain text link, to the program's own page (for the CAIA Association, once
  cleared, to its home page only); the notice below; no logo; no mark in an id,
  a path, a query or a file name; no "official", "approved", "certified" or exam
  claim. A page says that a model *relates to* a topic area, never that it
  covers a program.
- **A person reads the pages that refuse AI tools:** garp.org, cfainstitute.org
  and cmtassociation.org. No agent opens them, by any tool, a mirror or a search
  limited to them included. A person types the topic names into the syllabus
  file or confirms a list drafted from public sources. For GARP even that waits
  for its answer. An agent may read single pages of the CAIA Association's and
  the CQF Institute's sites, and copies nothing but factual topic names.
- **No answer.** One follow-up goes out after 30 days. Silence is not consent.
  If 30 more days pass, the maintainer decides at the next release step, with
  the recorded review, whether to name the program under the conditions or leave
  it unnamed. A refusal settles it: the program stays unnamed.

The notices, which `docs/_ext/study_paths.py`'s `NOTICES` holds:

| Issuer | Notice |
| --- | --- |
| CFA Institute | "CFA® and Chartered Financial Analyst® are registered trademarks owned by CFA Institute. pyeconomics is not affiliated with, endorsed by, or a Prep Provider of CFA Institute." With the CIPM file, the first sentence reads "CFA®, Chartered Financial Analyst® and CIPM® are …" |
| CMT Association | "CMT® and Chartered Market Technician® are registered trademarks owned by CMT Association. pyeconomics is not affiliated with, endorsed by, or reviewed by CMT Association." |
| CQF Institute | "CQF® is a trademark owned by CQF Institute. pyeconomics is not affiliated with, endorsed by, or reviewed by CQF Institute or Fitch Learning." |
| GARP, CAIA Association | Written with each one's answer |

**Consequences.** Step 6 needs a person to confirm topic names, in one request.
A release may carry families of a program it cannot name. The published 2027
file needs no change; its names are confirmed by a person at Step 6, because the
file's reading of 2026-11-02 did not record who made it. Before this rule was
known, agents had opened pages of garp.org, cfainstitute.org and
cmtassociation.org, on 2026-12-20 and 2026-12-25 among other days; nothing was
downloaded into the repository.

**Sources.** [S1] to [S10]; `docs/operations/counsel-review.md`;
`docs/operations/permissions.md`.

#### Amendment of 2026-12-27: the files that wait

This decision had a person confirm the topic names of three programs at Step 6,
because no agent may open the two issuers' sites. The maintainer decided there
that the files can wait:

- **The 2026 CFA® Program gets no file.** The 2027 outline succeeds it, and no
  target, batch or page depends on it.
- **The CIPM® file joins in Step 32**, the performance batch, before Step 35's
  release needs it. Until then the plan counts that target's families under its
  neutral id, as it does for a program that is not cleared.
- **The CMT® file joins in Step 28**, the batch that builds the first trend
  models. It has no target.
- **Both programs stay cleared.** Without a file no page names them. A person
  still confirms the names before a file joins, and its `checked` holds that
  date.
- **No file carries exam weights.** Format 2 can hold them; the maintainer chose
  names only.
- **The 2027 file's names were not checked again.** They stand as they have
  since 2026-11-02, the date its `checked` keeps, so the consequence above that
  a person confirms them at Step 6 does not hold.

### 8. The worked-example contract

**Context.** Step 10 generates worked examples from each model's own
intermediate values. ADR-0015 decision 4 fixed what a preview shows. What a
model declares, and how a value leaves `compute`, was left to this record.

**Options.**

1. *Drafted:* `compute` hands named values to a recorder that does nothing
   unless a generator listens.
2. A second function for each model that returns the steps. Rejected: two
   implementations drift apart, and the steps would no longer be the model's.
3. Steps as outputs. Rejected: every result, hash and schema would change.

**Decision.** Option 1, with the shapes settled:

- **The recorder.** `note(name, value)` in `pyeconomics.core` hands a number or
  a short array to a context-local collector and returns nothing. Without a
  collector it does nothing. A model notes values it already has and computes
  nothing for the recorder's sake. A second note of one name in one run is an
  error the collector raises, so a loop notes its array once, at the end.
- **The declaration.** `worked=Worked(...)` on `@model` holds the page's
  question, an answer sentence with outputs as named placeholders, one input to
  vary with three to five published values (the first example's own among them),
  and the steps in order. Each step names a noted value, its symbol from the
  card, its unit and a phrase in our own words. `registry.validate()` gains a
  `worked` rule that checks each of these, and ADR-0015's wording rule for the
  question.
- **Where it shows.** In `worked.json`, the site and the documentation. Like
  `symbols=`, it has no key in `registry.describe`, the REST schemas or the MCP
  schemas, so no tool grows.
- **The generator.** `pyeconomics.learn.worked_example(model_id, seed)` draws
  each number near the model's examples and within its field's bounds, rounds it
  to a readable figure, and draws again when the model refuses the inputs, up to
  a fixed number of tries. The same seed gives the same example.
- **The forbidden patterns.** One list, `pyeconomics.learn.FORBIDDEN`, checked
  on every generated string: exam instructions ("calculate", "determine", "which
  of the following", "closest to", "most likely"), learning-outcome phrasing
  ("learning outcome", "candidates should", "be able to"), references to a
  curriculum ("reading 12", "module 3", "mock exam", "question bank") and pass
  claims. The issuers' notices are the only text exempt.
- **A study path** is an ordered list of a cleared syllabus's topics with model
  pages and worked examples. It holds nothing else.

**Consequences.** Step 10 builds all of it and instruments the first seventeen
models. A batch model declares `worked=` or does not merge. A test runs every
golden case with and without a collector and compares the bytes.

**Sources.** ADR-0015 decision 4 and "More information"; ROADMAP §4 7.4;
`src/pyeconomics/core/model.py` (`symbols`).

### 9. Adapters and the estimator protocol

**Context.** ROADMAP §4 7.3 wraps maintained libraries and asks estimated models
to follow scikit-learn's protocol. Two experiments ran on 2026-12-25 with
scikit-learn 1.10.0 on Python 3.15, in a throwaway environment:

- A plain class around `econometrics.ols`, inheriting nothing, passed 49 of
  scikit-learn's 52 checks. One was skipped (an array backend that is not
  configured). Two failed for one reason, that the class kept the `Result`
  object, which cannot be pickled.
- A class that takes one return series, as `econometrics.garch` does, "passed"
  because scikit-learn tests no estimator of one-dimensional input: it warned
  and skipped them all. A pass there proves nothing.

**Options.**

1. *Drafted:* thin classes around the registered functions, every one passing
   `check_estimator`; numerical optimisation native on SciPy; skfolio deferred.
2. The same, with a check of our own for estimators of one series.
3. Inherit from scikit-learn. Rejected: it would become a runtime dependency.

**Decision.** Option 2.

- **An adapter is a model like any other.** Its `compute` imports the library,
  reports its warnings through `core.library_warnings`, and is held to an oracle
  that is not the wrapped library.
- **An estimator is a class beside an estimated model,** in
  `pyeconomics.estimators`. `fit` runs the registered model as every surface
  does and returns itself; fitted values are attributes ending in an underscore,
  equal to the model's outputs. It keeps the result's canonical bytes, not the
  object.
- **An estimator of a design matrix** (`ols`, `factor_regression`) has `predict`
  and `score` and passes `check_estimator`, with one warning filtered by its
  message: that the class does not inherit.
- **An estimator of one series** (`garch`) has `fit(series)`, `forecast(steps)`
  and `score`, and is held to a check of our own: parameters round-trip, a clone
  is unfitted, a fit equals the registered model, a forecast before a fit is
  refused, bad shapes are refused, and it pickles. No document says that it
  passes `check_estimator`.
- **Portfolio optimisation is native on SciPy:** HiGHS through `linprog` and
  `milp`, and SLSQP or trust-constr for the rest. A solver that does not
  converge is a problem, never a partial answer.

The libraries read on 2026-12-25, against the wheels of all twelve CI cells and
ADR-0004's allowlist:

| Library | Licence | Finding | Outcome |
| --- | --- | --- | --- |
| statsmodels 0.15.0, arch 9.0.0 | BSD-3-Clause, NCSA | In `econometrics` today | Stay |
| linearmodels 7.1 | NCSA | Wheels on every cell; adds pyhdfe 0.2.1 (MIT) and uses mypy_extensions (MIT) | Admitted (decision 10) |
| scikit-learn 1.10.0 | BSD-3-Clause | Wheels on every cell | `test` group only |
| skfolio 1.18.4 | BSD-3-Clause | Needs qdldl 0.1.9.post1, which has no Python 3.15 wheel, through cvxpy-base; twelve releases in six days that month | Deferred |
| cvxpy 1.10.0, PyPortfolioOpt 1.6.0 | Apache-2.0, MIT | osqp has no Python 3.15 wheel; scs has none for macOS on Intel | Excluded |
| Riskfolio-Lib 8.0.2 | BSD-3-Clause | Needs vectorbt, under the Commons Clause and not for Python 3.15 | Excluded |
| ecos, cvxopt | GPL-3.0 | The licence; no Python 3.15 wheel either | Excluded |
| numba 0.68.1, py_vollib_vectorized | BSD-2-Clause, MIT | No wheel for macOS on Intel; caps NumPy below 2.6 | Excluded |

skfolio may join when all three hold: a wheel for its whole closure on every
cell, a reviewed exception for the MPL-2.0 code compiled into cvxpy-base, and an
entry in the plan that SciPy cannot solve within its tolerance.

**Consequences.** Step 19 builds both checks and the three classes. ROADMAP §4
7.3's "with Riskfolio-Lib or PyPortfolioOpt as alternatives" is amended.

**Sources.** [S11] for each package; [S12]; the experiment's two results above.

### 10. Extras

**Context.** ROADMAP §4 7.3 names QuantLib as an optional pricing engine, and
the draft gave it an extra of its own. Reading the batches that would use it:

- Every step that prices a bond, a tree, a credit default swap or an option
  (Steps 21, 26, 29, 37 and 38) builds a native model and holds it to QuantLib.
  A model that runs on QuantLib could not be checked by it, and decision 2 needs
  an independent library.
- QuantLib keeps its evaluation date in one process-wide setting, which the
  tests here set by assignment. Two hosted runs in one worker could change each
  other's date, and a model must be a pure function.
- `scripts/checks/licences.py` reads a package's metadata, which says
  BSD-3-Clause. It cannot see the Boost code (BSL-1.0) compiled into the wheel,
  so the drafted exception would be a line nothing reads.
- It has no Pyodide build, and its Linux wheel is 20 MB.

**Options.**

1. *Drafted:* linearmodels in `econometrics`, and QuantLib in a new extra.
2. linearmodels in `econometrics`, and QuantLib stays in the `test` group.

**Decision.** Option 2.

- **`econometrics` gains linearmodels 7.1 or later.**
- **QuantLib and vollib stay oracles** in the `test` group. An entry that native
  code cannot compute, and that another library can check, may reopen this in a
  new record.
- **`all` lists every extra** except `app` and any that needs a vendor's own
  program. No new extra carries an environment marker except under the Wheel
  rule.

**The licence check.** On 2026-12-25 `linearmodels>=7.1` was added to
`econometrics` in a throwaway copy of the repository.
`scripts/checks/licences.py` passed over the whole closure of every extra and
the `hosted` group. The lockfile gained two packages, linearmodels and pyhdfe.
The licence files in the wheels of linearmodels, pyhdfe and mypy_extensions
match their metadata, and pip-audit found no known vulnerability in the three.
Step 19 runs both again when it adds them.

**Consequences.** Nobody gets QuantLib's engines through pyeconomics; a user who
wants them installs QuantLib. Steps 19, 21 and 37 lose their conditions about an
engine. The hosted image does not grow by it. ROADMAP §4 7.3 is amended.

**Sources.** [S11]; `tests/models/derivatives/` (`ql.Settings`);
`scripts/checks/licences.py`; ADR-0004.

### 11. Heavy models

**Context.** Hosted mode stops a run by the clock: 2, 10 or 30 seconds by cost
class. A run that asks for ten million paths spends its 30 seconds and then
fails. The draft caps the parameter instead. Nothing implements that today, and
no step was assigned it.

**Options.**

1. *Drafted:* a declared hosted cap, enforced before `compute`, with the budget
   problem.
2. The same, with a problem of its own. The budget problem's title is "The run
   exceeded its time budget", which is untrue of a run that never started.
3. Lower the field's own bound everywhere. Rejected: it would take the large
   runs away from the package too.

**Decision.** Option 2.

- Every model declares a cost class. One whose work grows with an input (paths,
  steps, grid points, iterations, draws) also declares
  `hosted_limits=(HostedLimit("paths", 100_000),)` on `@model`: an integer
  input, or an array's length, and the most hosted mode accepts.
- `surfaces.invoke` checks it in hosted mode before `compute`, for bound and
  unbound runs alike. A run over it answers the problem `hosted-limit` (HTTP
  422), which names the field, the limit and the command that runs it locally.
- The limit is on the card and in the model's description, so the calculator can
  say it before a run. The package, the command line and the local app have no
  such limit.
- A test runs each model with every declared limit reached at once, within its
  hosted budget, and one step past each limit refused. One limit alone cannot
  bound a product such as paths times steps.

**Consequences.** Step 19 builds the declaration, the check, the problem with
its guide, and the calculator's line, before any batch needs them.
`hosted_limits` is a new key in the description, a compatible change. Phase 8's
jobs raise the limits.

**Sources.** `src/pyeconomics/surfaces/budgets.py`, `invoke.py` and
`problems.py`; ROADMAP §4 7.6.

### 12. Personal circumstances

**Context.** Steps 30 and 34 build models that take a person's taxes, goals,
income or lifespan. ROADMAP §4 7.2 ships them as general calculators and asked
for counsel's review, which the maintainer waived on 2026-11-25 in favour of an
AI legal review. Nothing can keep a registered model off the hosted site today,
and Step 30's goals-based model merges before Step 34 runs its reviews.

**Options.**

1. *Drafted:* one disclaimer, and hosted only after an AI legal review of the
   family.
2. The same, held by a tag and a check in hosted mode, so a model without a
   recorded review is refused by the service and not only by a page.
3. Never host them. Rejected: they are ordinary formulas, and the outline's
   private wealth pathway needs them.

**Decision.** Option 2.

- Such a model declares the tag `personal circumstances`. Its card and its page
  then carry one sentence: "This is a general calculator: it uses only the
  numbers you enter, knows nothing else about you, and its result is not
  advice." The card adds it from the tag; the site's copy is in
  `web/src/lib/legal.ts`, and a test holds the two equal.
- Every rate, horizon and goal is an input. No jurisdiction's law and no
  recommendation is written into a model.
- `surfaces/hosted.py` lists the models whose review is on record, each with its
  date. Hosted mode refuses any other model with the tag (`model-not-hosted`,
  HTTP 403) and gives the local command. A test holds the list to
  `docs/operations/counsel-review.md`.
- The review is by an evaluator on another model than the implementer's, and is
  recorded as an AI review, never as counsel's.

**Consequences.** Step 19 builds the check with decision 11's. A family may
merge before its review, and runs in the package and the local app until then.

**Sources.** ROADMAP §4 7.2; `docs/operations/counsel-review.md` (the waiver of
2026-11-25); `web/src/lib/legal.ts` (`SIMULATED_TAGS`, the pattern).

### 13. The MCP server at scale

**Context.** The server offers sixteen headline tools and five discovery tools,
about 368 KB that cost an agent about 69,000 tokens (#197). Any other model adds
nothing to the list. `search_models` scores words, does not put an exact id
first and cannot show results past its limit of 100.

**Options.**

1. *Drafted:* the list stays; an exact id or title ranks first, with paging; an
   allowance for each model limits growth.
2. The same, with the allowance for each headline tool.
3. A tool for every model. Rejected: at 500 models the list alone would exceed
   an assistant's context.

**Decision.** Option 2.

- The tool list is the headline and discovery tools. Every other model runs
  through `run_model`. The headline list changes only by a decision of its own.
- Step 8's size test holds the list to its new size plus an allowance for each
  **headline** tool, which Step 8 sets from its measurement. A model that is not
  a headline tool may add nothing but its domain's name.
- `search_models` returns an exact id, title or tag first, takes an `offset` and
  returns the `total`. Step 8 builds it with the smaller schemas, so the agent
  evaluation runs once for both.
- The evaluation runs again at each release that changes a tool.

**Consequences.** Both additions to `search_models` are compatible: its name and
every input it accepts stay.

**Sources.** `src/pyeconomics/mcp/headline.py`, `tools.py` and `schemas.py`;
`src/pyeconomics/surfaces/listing.py`; issue #197.

### 14. The curriculum audit

**Context.** ROADMAP §4 7.6 asks for a sampled audit that finds no copied
curriculum text. The auditor cannot compare against a curriculum: this project
holds none and may not read one.

**Options.**

1. *Drafted:* before each wave's release, an evaluator reads a seeded sample, a
   tenth of the new entries and at least ten.
2. Read every entry. Rejected as the standing rule: decision 2 already has every
   golden case checked, and the guard of decision 8 reads every generated
   string.
3. A plagiarism service. Rejected: it would need the curriculum, or send our
   drafts to a third party.

**Decision.** Option 1, saying what it can show. The evaluator runs on a model
that built none of the wave. For each sampled entry it reads the card, the
examples and the worked example for learning-outcome phrasing, for text whose
style breaks from the rest of the card, and for examples that resemble an exam
question; and it checks each golden case's citation against the publisher or
Crossref. One finding blocks the release until it is fixed and the entry is read
again; two in one sample extend the audit to the whole wave. The release notes
give the seed, the sample, the evaluator's model and the outcome, and say that
the audit looks for signs and compares with no curriculum.

**Consequences.** Steps 27, 35 and 45 carry it out.

**Sources.** ROADMAP §4 7.6; ROADMAP §5 "Legal & brand guardrails".

### 15. The wishlist, the prototypes and deferrals

**Context.** ROADMAP §4 7.5 asks for each item of the 2024 wishlist to be
scheduled or deferred. The archived prototypes are at the tag
`archive/legacy-dev-0.2.6`.

**Options.**

1. *Drafted:* every wishlist item and every entry of ROADMAP §4 7.2's table gets
   a plan entry, scheduled or deferred with its reason.
2. Plan only what the targets need and drop the rest. Rejected: a promise that
   disappears silently looks forgotten.

**Decision.** Option 1. A prototype is reference material, and nothing ports
without meeting the definition of done. Stock-to-flow is built in Step 44 with
the evidence status `rejected`, so a reader who looks for it learns why it
fails. A deferred entry stays on `/coverage/` as planned, with its reason and no
date.

**Consequences.** Step 6 writes these entries.

**Sources.** ROADMAP §4 7.2 and 7.5.

### Consequences

Good:

- Progress is a count with a definition, and a test holds it to the registry.
- A batch session finds every shared rule here and every shared mechanism built
  by Steps 6, 8, 10 and 19.
- No new runtime dependency beyond linearmodels and pyhdfe, both permissive.
- The hosted service, not only its pages, refuses what it should not run.

Bad:

- The first public count of verified models is lower than what the site says
  today.
- Two programs stay unnamed until their issuers answer, perhaps for good.
- A person must read three issuers' pages, each time an outline changes.
- Optimisation on SciPy is slower and less general than a conic solver, and
  QuantLib's engines are not offered.
- Three large releases put more into each rehearsal and each rollback than one
  for each batch would.

### Confirmation

| Decision | Check | Built in |
| --- | --- | --- |
| 1 The plan | `plan.schema.json`; the plan and registry agreement test | Step 6 |
| 2 Verified | The loader refuses an uncovered case or a stale version | Step 6 |
| 3 Entries and ids | The two-part pattern in `plan.schema.json`; `registry.validate()` | Step 6 |
| 4 Batches and CI | `docs/operations/ci.md`'s projection; the plan's test of twenty a batch | Steps 6 and 8 |
| 5 Waves | `scripts/release_ledger.py`; the release steps | Steps 27, 35 and 45 |
| 6 Targets | The plan's statuses, checked before each tag | Steps 35 and 45 |
| 7 Marks | The loader's mark rule; the one list of cleared files; the dist test of names on pages | Step 6 |
| 8 Worked examples | The byte-identity test; the `worked` rule; the guard over `FORBIDDEN` | Step 10 |
| 9 Adapters and estimators | `check_estimator`; the series estimators' own check | Step 19 |
| 10 Extras | The `licences` and `pip-audit` hooks; the Wheel rule's CI cells | Step 19 |
| 11 Hosted limits | A test at and past every declared limit | Step 19 |
| 12 Personal circumstances | The hosted refusal; the list held to `counsel-review.md` | Step 19 |
| 13 MCP | The list's size test; the exact-first and paging tests | Step 8 |
| 14 The audit | The release notes' record; the maintainer's review of it | Steps 27, 35 and 45 |
| 15 Wishlist | The plan's test that every item has an entry | Step 6 |

## More information

- Related: ADR-0003, ADR-0004, ADR-0008 (units), ADR-0012 (surfaces), ADR-0013
  decision 12 (syllabi), ADR-0015 (the website, whose decisions 4, 7 and 8 rest
  on decisions 1, 2 and 8 here).
- **How the issuers' pages were read.** [S2] and [S4] were opened by an agent on
  2026-12-25, before [S4]'s section 7 had been read. [S3] was seen only as
  search results' excerpts, without its lead-in or exceptions. [S7] and [S8]
  were opened the same day, [S7] before [S8]. After that no agent opened those
  three sites.
- Sources, each accessed 2026-12-25:
  - [S1] CAIA Association, curriculum page, "CAIA Level I Exam Topics 2027",
    https://caia.org/explore-the-curriculum/.
  - [S2] CFA Institute, trademark guidance (© 2026),
    https://www.cfainstitute.org/programs/candidate-resources/share-achievement.
  - [S3] CFA Institute, Legal Terms and Conditions of Use,
    https://www.cfainstitute.org/about/governance/policies/terms-conditions
    (excerpts).
  - [S4] GARP, Terms of Use, last modified 21 April 2026,
    https://www.garp.org/terms-of-use.
  - [S5] CAIA Association, Terms of Use, updated 1 October 2024,
    https://caia.org/terms-of-use/.
  - [S6] CAIA Association, Intellectual Property Policy and Use of the CAIA
    Marks, updated 1 October 2024,
    https://caia.org/intellectual-property-policy-and-use-of-the-caia-marks/.
  - [S7] CMT Association, trademark usage, modified 22 April 2026,
    https://cmtassociation.org/cmt-program/trademark-usage/.
  - [S8] CMT Association, https://cmtassociation.org/robots.txt.
  - [S9] CQF Institute, home page, https://www.cqfinstitute.org/.
  - [S10] Fitch Group, Terms of Use, version 3.4 (21 February 2023),
    https://www.fitch.group/terms-of-use/.
  - [S11] PyPI's record of each package named, its files and their platforms:
    https://pypi.org/project/<name>/.
  - [S12] scikit-learn, "Developing scikit-learn estimators",
    https://scikit-learn.org/stable/developers/develop.html.
- Amendments made before acceptance: none. The maintainer accepted all fifteen
  decisions as written on 2026-12-25, in pull request #577.
