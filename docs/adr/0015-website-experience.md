# ADR-0015: Website experience

- Status: Accepted
- Date: 2026-12-25
- Deciders: Nathan Ramos, CFA (maintainer)
- Parent: ROADMAP §4 7.6 (items 1 and 2); §5 "Design & UX quality",
  "Security & privacy strategy" and "Monetization strategy & validation
  gates" (Gate G3)
- Extends: ADR-0013 decisions 2, 8, 10, 11, 12, 16 and 19 (URLs, calculators,
  search, the explorer, coverage, the local app and the sample pages), by
  addition, except that decision 10's tag filter leaves the filter panel
  (decision 7 here); and ADR-0014 decision 17 (the local key settings)

## Context and problem

The site shipped with 1.0.0 works, and a visitor still has to learn how it is
built before getting an answer. The website review of 2026-12-20 recorded 36
findings (`docs/design/phase07-ux-review.md`), and Phase 7 Step 2 measured each
one on the released site on 2026-12-23
(`docs/design/phase07-baseline.md`, `docs/design/phase07-findings.md`). On a
390 × 844 phone the home page's Run button is 2,681 px down, the first model
on `/models/` is 823 px down behind seven filters, and the footer alone is
905 px tall. An edited calculator keeps its old answer on show as if it were
current. The `/data/` page counts 110 series as charted here, and six of them
draw no chart.

Phase 7 also multiplies the catalog, from 50 models to several hundred, and
adds a page type the site does not have: a worked example that starts from a
question. Steps 5 to 18 build these pages or rest on them, each in a
conversation of its own, so the choices they share are made once, here.

What already constrains the answer:

- **ADR-0013** fixed the static Astro site with React islands, one Content
  Security Policy for every page (decision 9), page URLs derived from
  permanent ids (2), calculators that post to the run route and show its
  bytes (8), users' files that never leave the browser (11), the analytics
  allowlist (13) and the same site served locally (16).
- **`AGENTS.md`, Web rules**: "The site keeps no input in storage, the URL or
  analytics." This record keeps that rule as it is. Decision 4 exists largely
  because of it.
- **`docs/design/direction.md`** chose the Textbook direction: Literata, STIX
  Two Math, warm paper and ink. This record does not reopen it.
- **ROADMAP §4 7.6** names the three layouts and asks for published examples
  as previews and the same API for runs.

Numbers in brackets such as (19) are the review's finding numbers; B1 to B5 are
the baseline's own.

## Decision drivers

- **A visitor is never misled.** An answer, a file, a count or a label says
  what it is true of, or it is not shown as current.
- **An answer before an explanation.** The first screen of a phone holds
  something useful.
- **Privacy as it stands.** No input reaches storage, an address or analytics,
  and no page talks to a new origin.
- **Generated, at any size.** Nothing is written by hand for one model, and
  what works for 50 entries works for 1,500.
- **One rule, one function, one test.** A later step reads a rule and calls it;
  it does not decide it again.
- **Two builds, one site.** What a visitor learns on the public site holds in
  the local app.

## Considered options

The overall choice:

1. **Three layouts over the pages that exist.** Every page type takes the
   Library, Workbench or Field Guide layout, built from one kit and one set of
   tokens, with the shared rules below. URLs, the stack and the policy stay.
2. **Fix the 36 findings on the present layout.** Rejected: most of them come
   from one layout serving three jobs. The calculator sits seven screens down
   a model's page because the page is laid out as reference (17), and the home
   page carries the whole calculator because there is no smaller form of one
   (01).
3. **A single-page application for the calculators and the explorer.**
   Rejected: it would solve the hand-off between pages by keeping state in
   memory, at the price of the static, indexable pages ADR-0013 chose, a
   script on every page and a second way to reach every URL.

Each decision below lists its own options, the roadmap's drafted one first.
Five differ from the draft, and say so where they do: 4, 5, 6, 7 and 12.

## Decision outcome

Chosen option: **1, three layouts over the pages that exist**, because it
answers the findings at their cause, keeps every address and the policy as
they are, and gives each later step a rule to follow and a test to pass.

### 1. Three layouts

**Context.** One layout serves pages to browse, tools to use and text to read.
The home page shows all three at once (01, 03, 06), a model's page puts
reference before the tool (17), and nothing on the site starts from a question
(B4).

**Options.**

1. *Drafted:* the Library, the Workbench and the Field Guide, each page type
   belonging to one, recorded in a table the tests read.
2. One layout with optional regions. Rejected: it is what the site has now, and
   each page decided its own order.
3. A layout per page type. Rejected: about fifteen, with no shared habits for a
   visitor to learn.

**Decision.** Option 1. `web/src/lib/layouts.ts` holds the table below as
`LAYOUTS`, from route pattern to layout. `Base.astro` writes the layout as
`data-layout` on the page's `<body>`, and a page whose route the table lacks
fails the build.

| Layout | For | Pages |
| --- | --- | --- |
| Library | Finding and choosing | `/`, `/models/`, `/models/<domain>/`, `/data/`, `/search/`, `/coverage/`, `/sources/`, `/pro/`, `/newsletter/`, 404 |
| Workbench | Using a tool | `/models/<domain>/<name>/`, `/data/<concept>/`, and `/settings/` in the app build |
| Field Guide | Reading | `/guide/` and everything under it, `/about/`, `/assistants/`, `/problems/<slug>/`, `/legal/` and its pages |

One header, one footer and the bell-curve mark serve all three. The order
inside a page is fixed where the findings turn on it:

- **Home:** one description; the worked answer (decision 4) and the search box,
  both on the first screen of a 390 × 844 phone; Models and Data; tasks across
  domains; evidence; then one developer block with installation. Models and
  formulas are counted separately (03).
- **A model's page:** title, one-sentence summary and what runs here; the
  calculator, prefilled with an example; the calculation (the worked example);
  the method (formula, variables, assumptions, limitations); the evidence
  (status, citations, syllabus, data, changelog); then the code.
- **A series' page:** title, what it is and what can be done here; the chart
  with its dates, units, download and citation in one group; its source
  record; then the models that read it.
- **A Field Guide page:** the question; the answer in a sentence; the givens
  with the one assumption that can be changed; the steps; then the formula, the
  evidence and the sources, and the way to the calculator.

**Consequences.** Step 7 writes `layouts.ts` and `data-layout`; Steps 11 to 16
compose pages to these orders. A model's page no longer opens on its formula,
so Step 13 also changes what the page's first paint waits for (`paintWith`).
`tests/site/site.test.ts` holds every built page to `LAYOUTS` (Step 7).

**Sources.** ROADMAP §4 7.6; findings 01, 03, 06, 17 and B4.

### 2. Navigation and URLs

**Context.** Fifteen domains sit beside the main links, and on a phone Models is
the menu's sixteenth link (04). Planned sections look like finished ones (05).
The phone menu is long, scrolls away with the header, and does not close on
Escape (33). The footer takes 905 px of a phone (34).

**Options.**

1. *Drafted:* the header reaches Models, Data, the Field Guide and search from
   every page and width; every new path joins `web/released-pages.json` and the
   sitemap; no shipped path moves without a redirect; one neutral prefix for
   the Field Guide; no mark in any address.
2. A fixed bar at the bottom of a phone's screen. Rejected: it covers part of
   every calculator and every open keyboard, and gives phones a second frame.
3. Everything in the menu on a phone. Rejected: two actions for each of the
   three things most visitors want, which is finding 04.

**Decision.** Option 1, with these specifics:

- **The header.** Models, Data and search are visible on every page at every
  width from 320 px, each one action away. The Field Guide joins them once its
  pages exist (Step 15); where a phone has no room for it, it is the first link
  in the menu. Coverage, Documentation, GitHub and About, and Settings in the
  app build, follow where there is room and are in the menu where there is not.
- **The domains** open from Models: all fifteen, planned ones marked "planned"
  before the click, each still leading to its page, its coverage link and
  another place to go.
- **A menu is the platform's own popover** (`popover` with `popovertarget`). It
  closes on Escape and returns focus to its button with no script [S5], so
  every page keeps loading none for its header, and it needs no change to the
  policy. It works in current browsers since January 2025 [S5]; in an older one
  the menu's content is shown in the page, so nothing becomes unreachable.
- **The search icon** on a phone opens `/search/` with the box focused.
- **The footer** is at most 480 px tall on a 390 × 844 phone, with its link
  groups folded: the notices, one line that leads to `/newsletter/` and its
  full consent, four groups and the version. Every required notice stays
  visible without opening anything.
- **Field Guide addresses.** `/guide/`; `/guide/<domain>/<name>/`, mapped from
  the model id exactly as its model page is; and
  `/guide/paths/<syllabus>/<level>/`, from the syllabus's neutral id. `paths`
  is reserved: no domain may take it.
- **Anchors are addresses.** A section's id on a shipped page (`#calculator`,
  `#formula`, `#use-it-elsewhere`) survives a change of order.
- **Queries hold ids from closed sets only:** filters, a page number, a
  published example (decision 4). The one free text is `/search/`'s `q`, as
  today. A value the page does not offer is ignored.

**Consequences.** Step 9 builds the frame and Step 15 adds the Field Guide link
and paths. `navigation.spec.ts` drives the header and menu at 320, 390, 412 and
1440 px and measures the footer (Step 9); `site.test.ts` scans every address for
a mark and holds the anchors (Steps 13 and 15); `scripts/indexing.ts` already
fails on a lost path. The 480 px limit is set from the parts: the notices, a
newsletter line, four folded groups at 44 px and the version come to about
470 px. If a required notice is added, the limit moves with it by a dated
amendment here, and no notice is folded to fit.

**Sources.** [S5]; findings 04, 05, 33, 34; ADR-0013 decision 2.

### 3. One design system

**Context.** Labels, long text, formulas, values and ids have much the same
visual weight (31). A code box draws `<<` as one glyph (B2). The kit has to
serve open pages, compact tools and long reading, in two themes and two builds.

**Options.**

1. *Drafted:* tokens stay in `global.css`; one component kit serves the three
   layouts at three densities, the same for the site and the local app;
   Literata and STIX Two Math stay.
2. A second theme or component set for the Workbench. Rejected: every colour
   pair and component would be kept twice, and the two would drift.
3. A sans-serif face for the interface. Rejected: another font to load and fit
   (#359 and #409 show what a late one costs). Weight, size and spacing can
   carry the difference (31).

**Decision.** Option 1:

- **Colour and type tokens** stay in the `:root` blocks of
  `web/src/styles/global.css`, light and dark. Step 7 adds type steps for a
  label, a value, an answer and an id (`--text-label`, `--text-value`,
  `--text-answer`, `--text-id`); surfaces for a tool's panel and for an answer
  (`--surface-panel`, `--surface-answer`); a reading measure
  (`--measure-reading`, 68 characters); and the two target sizes of decision 9
  (`--target-primary`, `--target-min`). Each new colour joins `TEXT` or
  `BOUNDARIES`.
- **Density is one set of spacing names with three values.** `--space-block`,
  `--space-row` and `--space-inline` are set for each `data-layout`: open in
  the Library, compact in the Workbench, open lines at the reading measure in
  the Field Guide. A `[data-layout]` rule sets spacing and nothing else, so a
  colour never depends on the page. A component reads the names and never asks
  which layout it is in.
- **How a value is written.** A label is words. A value stands out from its
  label and carries its unit. An id is smaller, in the code face, beside the
  words it belongs to and never in their place. A currency appears only where
  the field states one (21).
- **How a rate is written.** A single rate, return or volatility is shown and
  typed as a percentage, with its period and convention beside it, and the
  decimal that will be sent beneath it (13). The conversion moves the decimal
  point in the text and never multiplies, so no digit changes. Lists, users'
  files, code, JSON and the API keep decimals (ADR-0008), and a list says so.
- **Charts and figures** keep one set of conventions: axis titles with units,
  colours from the tokens, a caption that says in a sentence what the figure
  shows, and the numbers it draws available as text on the same page.
- **Code** is set with ligatures off (B2).

**Consequences.** Step 7 builds the tokens and kit; Step 13 applies the rate and
value rules. `tokens.test.ts` computes every new pair, and gains a check that a
`[data-layout]` rule sets only the three spacing names (Step 7).
`calculator.test.ts` holds the conversion both ways over every scalar rate in
`golden.json` (Step 13). The `AGENTS.md` rule that tokens live in the `:root`
blocks gains the spacing exception.

**Sources.** `docs/design/direction.md`; findings 13, 21, 31 and B2; #359, #409;
ADR-0008.

### 4. Previews and runs

**Context.** The home page carries a whole calculator (01), its main action
jumps to another introduction (02), and a number changed there is lost on the
model's page (18, and the baseline round's High H2). ROADMAP §4 7.6 asks for a
worked answer with one assumption to change, on the home page and in the Field
Guide, and a hand-off that keeps it.

Two facts decide how. **The hand-off:** pages are separate documents, and an
input may not travel in storage or an address. **The steps:** the API returns a
model's outputs; the intermediate values exist only in the worked example the
build exports (Step 10). Send a changed assumption to the API, and a Field
Guide page would show a new answer above the old steps.

**Options.**

1. *Drafted:* a preview shows a published example's result from the site data;
   changing the assumption sends a real run through the API.
   Rejected in its second half: the steps would not match the answer, the
   number typed could not reach the model's page under the privacy rule, and
   the home page's first impression would wait on the network and share the
   API's rate limits.
2. **The assumption is a choice among published values.** The build exports the
   whole worked example for each choice, so choosing one needs no request, and
   the hand-off is that example's id.
3. As option 1, with the typed value carried in `sessionStorage` or the
   address's fragment. Rejected: either changes the rule that the site keeps no
   input in storage or the URL, the privacy policy and its test, to save a
   visitor one entry.

**Decision.** Option 2. **A preview is published; a run is the visitor's.**

- **A preview** is on the home page and on each Field Guide page. It is the
  model's own first example, worked through, and offers one assumption with
  three to five published values, the example's own among them. The site data
  holds the givens, steps and answer for every value. Choosing one shows that
  example complete, with no request.
- **It works without a script.** The choices are radio buttons and the page's
  CSS shows the chosen example (`:has()`, in every current browser since
  December 2023 [S6]), so it works before anything loads. Each choice's
  accessible description holds its answer, so it is heard as well as seen.
- **It is labelled as published** and offers no copy or download: those belong
  to a run.
- **The hand-off** is a link, named for what it does, to
  `/models/<domain>/<name>/?example=<id>#calculator`. Each choice's example
  carries its own, so the one on show always matches. The id comes from a closed
  set the page itself lists: a published example's name as a slug, or
  `worked-<n>` for the n-th choice of the worked example. The calculator opens
  on that example. An id it does not know opens the first example.
- **A number of the visitor's own** is typed in the Workbench and answered by
  the API, as today. No model is reimplemented in the browser.
- **The way back** from a calculator to the Field Guide says it opens the
  published example, not the visitor's numbers.

**Consequences.** Step 10 exports the worked example once per choice and
declares the assumption beside each model's instrumentation; Step 4 writes both
into the worked-example contract; Steps 11, 13 and 15 build the preview, the
`?example=` reader and the guide. A test follows the hand-off and finds no
request, no number in the address, empty storage and no new analytics event
(`handoff.spec.ts`, Step 11). `user-data.spec.ts` and the analytics allowlist
do not change.

Two costs. A first-time visitor cannot type any number they like on the home
page; the calculator is one click away. And the home page's calculator counts
towards Gate G3's "activated users" today, while a choice between published
answers will not. That count will be lower after Step 11: it then holds only
visitors who used a calculator or downloaded a file.

**Sources.** [S6]; findings 01, 02, 06, 18, B4; ADR-0013 decisions 8, 11 and 13;
ROADMAP §5 Gate G3.

### 5. A result's lifecycle

**Context.** After an edit the earlier answer still looks current, and a late
response can replace a newer one (19). Its files are still offered as the
current scenario (20). A refused run leaves "The run finished" on the page.

**Options.**

1. *Drafted:* a result is bound to the inputs it ran with; an edit marks it
   stale at once and turns its downloads off until it runs again; every copy
   and download hands over the displayed run's bytes; nothing mixes two runs.
2. Clear the result on every edit. Rejected: it moves the page and takes away
   the number a visitor is comparing against.
3. Run again on every edit. Rejected: a request for each key pressed, under
   rate limits, and half-typed inputs refused as errors.

**Decision.** Option 1, stated so that it can be tested:

- **A run's identity is its request**: the query and body text that were sent,
  held in the island's memory and nowhere else. The displayed result is
  *current* when the form would send exactly that request, and *stale*
  otherwise. It is a comparison, not a flag, so undoing an edit makes the
  result current again.
- **Stale** is said in words beside the result and beside Run, is announced to
  assistive technology, and turns copy and download off. The old answer stays
  readable, marked as the answer to the earlier inputs.
- **An edit during a run** cancels it. A response to any request but the form's
  present one is dropped, and the page keeps its room.
- **A refused run** replaces the result it would have updated, and nothing
  beside it says a run finished.
- **What the files are.** "Copy JSON" and the JSON download are the displayed
  bytes, unchanged. Every other format repeats the displayed run's own request
  with `?format=`, never the form's. With the visitor's own numbers that is the
  same result. **With live data the source is read again**, so the file can hold
  a newer observation than the page; the page says so beside those downloads,
  and the file carries its own data record. The draft promised the displayed
  bytes in every format, which the site cannot keep for live data.
- **Code** follows the form's present inputs and says so. It is not a result
  and is never stale.
- **The explorer** follows the same rule: a changed date or transform marks the
  chart and its downloads as drawn for the earlier ones.

**Consequences.** Step 5 builds this for the calculator in
`web/src/lib/results.ts`, and Step 14 for the explorer. `calculator.spec.ts`
runs the review's path, a held response and a change of data profile (Step 5);
`explorer.spec.ts` the explorer's (Step 14). Comparing the hash of a second
run's result was considered and dropped: two instances of the service can
differ in a last digit, because NumPy chooses its kernels by processor, and the
check would refuse good files.

**Sources.** Findings 19, 20; `AGENTS.md`, Web rules ("`check_deployed.py`");
ADR-0013 decision 8.

### 6. One availability rule

**Context.** `/data/` labels, counts and filters series by one test and a
series' own page by another, so six Federal Reserve projection series pass the
chart filter and draw no chart (25), and instructions for a local command stand
under a chart heading (26).

**Options.**

1. *Drafted:* one function decides whether a concept or a bound model is served
   here, in the local app, or in Python only (a library-only source).
2. Correct each page's own test. Rejected: that is how two tests came to
   disagree.
3. Ask the server for each page. Rejected: a request on every list row, for an
   answer the build already knows.

**Decision.** Option 1, with the draft's "Python only" corrected: a library-only
source *can* be read in the local app. Python only means a series that needs
parameters, which the series route does not take, on any server.

`web/src/lib/availability.ts` holds the rule and the words for it, and nothing
else in `web/src/` reads the snapshot flag, a binding's hosted flag or a
concept's parameters to decide what to offer.

| Kind | A series | On the hosted site (173 series, 2026-12-25) | In the local app |
| --- | --- | --- | --- |
| `here` | Needs no parameter, and this server can read it | 104 | 166 |
| `local` | Needs no parameter, and the hosted snapshot does not hold it | 62 | 0 |
| `python` | Needs parameters | 7 | 7 |

A model always runs with the visitor's own numbers. Its *live data* is `here`
when at least one data profile is served whole, naming which, and `local` when
none is.

Lists, labels, counts and headings built into a page use the build's own mode:
local in the app build, hosted in every other. An action that sends a request
waits for `/version`, as the explorer does today.

**Consequences.** Step 5 moves `availability()` out of `explorer.ts` and makes
the filter, counts, labels and action call it; Step 12 uses it in every list,
Step 13 on a model's page and Step 14 on a series'. `availability.test.ts` runs
it over every entry of `concepts.json` and every bound model in both modes, and
a second check fails on any other reader of the flags (Step 5).

**Sources.** Findings 25, 26, 28; `concepts.json` at `f373894`, counted on
2026-12-25; ADR-0013 decisions 6 and 11.

### 7. Search at scale

**Context.** "TVM" finds nothing (07). A broad match hides the page a visitor
named, and forecasts are not marked (08). Seven filters stand before the first
model (09), results repeat metadata (10), and "cost class" reads as a price
(11). A filtered address first paints the whole list (B1).

Search re-orders only the first eight pages Pagefind returns, so a page it ranks
ninth is never lifted, however exactly it was named. At 1,500 entries that will
happen.

**Options.**

1. *Drafted:* keep Pagefind; an exact title, id or alias ranks first; facets for
   domain, syllabus, level, status and cost; results paged; tested over 1,500
   synthetic entries.
2. A hosted search service. Rejected: a new origin, a new processor, and every
   query leaving the page.
3. Our own index in the browser. Rejected: it would rebuild what Pagefind
   already does. Pagefind reports searching a 10,000-page site in under 300 kB,
   its library included [S7].

**Decision.** Option 1, with these specifics:

- **A named page is looked up, not ranked.** Search compares what was typed with
  every page's title, id and other names, without regard to case, and puts an
  exact match first whatever Pagefind returns. Step 12 chooses how the names
  reach the browser, as Pagefind metadata, a Pagefind filter or a generated
  file, by which adds least to a first search; it may add at most 50 kB
  compressed at 1,500 entries. Everything else keeps Pagefind's order, with its
  title weight [S8].
- **Other names are the model's tags.** The registry's `aliases` are retired
  ids, so the draft's source for "TVM" does not exist. An acronym or a common
  name is a `tag` on the model, written with it, exported already, and changing
  no result or version. No list of names for models is kept in `web/`. Step 12
  adds the ones below; every later model brings its own.
- **Filters.** `/models/` leads with results. Domain, syllabus, level, evidence
  status and cost class are the facets, and data needs and topic stay with them
  behind one "Filters" control with counts and a reset. "Status" here is the
  evidence status a model already declares; the plan's status belongs to
  `/coverage/`. The tag filter leaves the panel, because it already offers 187
  values for 50 models, and an address that carries one keeps working. Search
  adds a filter by kind: model, worked example, series, domain or problem.
- **Cost class is worded as what it means**: how long a run takes and what data
  it needs, with the documented limits linked.
- **Results come 25 at a time**, with the full count and a page number in the
  query, so Back returns to the same place. A filtered address never shows the
  whole list first: it holds the list's room until its filter applies. Every
  model stays linked in plain HTML from its domain's page.
- **A result is compact:** its title, the task it does, its availability
  (decision 6), and "forecast" where the series is one.

The names Step 12 adds as tags, each an abbreviation or common name of what the
model computes:

| Model | Tags to add |
| --- | --- |
| `accounting.financial_ratios` | dupont, roe, roa |
| `accounting.scoring_models` | altman z-score, beneish m-score, piotroski f-score |
| `foundations.time_value` | tvm, mortgage, loan payment |
| `fixed_income.bond_pricing` | ytm |
| `derivatives.black_scholes_merton` | bsm |
| `derivatives.binomial_tree` | crr |
| `corporate.capital_budgeting` | npv, irr, mirr |
| `corporate.cost_of_capital` | wacc, capm |
| `corporate.leverage` | dol, dfl, dtl |
| `equity.dividend_discount` | ddm, gordon growth |
| `equity.free_cash_flow` | fcff, fcfe, dcf |
| `equity.implied_risk_premium` | erp |
| `fixed_income.interest_rate_tree` | oas |
| `international.parity_conditions` | ppp, cip, uip |
| `macro.solow_growth` | tfp |
| `performance.return_measurement` | twr, mwr |
| `portfolio.mean_variance` | mvo |
| `risk.value_at_risk` | var, cvar |

**Consequences.** Step 12 builds this, and Step 8's synthetic build tests it.
The seven models that carry no tag today are all in the table. The same tags
feed the command line's and the assistants' model search, which gets better with
them. `search.spec.ts` asks for each model's title, id and every tag above; the
discovery suite runs over 1,500 synthetic entries, where `/models/` must still
score 90 in Lighthouse. A build at that size is also counted against
Cloudflare's limit of 20,000 files for a free Worker's version [S9]: each entry
adds several files, and Pagefind can bundle its own [S10].

**Sources.** [S7], [S8], [S9], [S10]; `web/src/lib/search.ts` and the registry's
tags at `411f7c5`; findings 07 to 12, 28, B1, B3.

### 8. The coverage presentation

**Context.** `/coverage/` counts every registered model as covering its topics
and leads with syllabus mappings (12). ADR-0016 will give each entry a status in
`syllabi/plan.toml`, and a reader will ask what is still missing.

**Options.**

1. *Drafted:* each syllabus's topics with their entries as planned (scheduled
   or deferred), implemented or verified, with counts and links, claiming
   nothing beyond the statuses.
2. A percentage for each syllabus. Rejected: a share of what, when topics differ
   in size and some hold no formula? It invites a claim about exam readiness.
3. Only what exists. Rejected: a gap that is not shown looks like an oversight,
   and ROADMAP §4 7.1 publishes the matrix so that it is not.

**Decision.** Option 1:

- Two views at the top, by domain and by syllabus, with the choice in the query
  by neutral id.
- Each topic shows its entries under the plan's own words: planned, implemented
  or verified. A planned entry is text, not a link, and says "scheduled" or
  "deferred" with the plan's reason. No date is given for either.
- Counts are counts. No percentage, score or bar implies readiness for an exam,
  and the page says what each status means in one sentence.
- A topic no formula serves is listed as such, with its reason, and is neither a
  gap nor covered.
- A program whose issuer has not cleared its name is counted without it
  (ADR-0016 decision 7, as Step 4 settles it).
- A model's page and its coverage entry link each other, and closely related
  models are listed first, so bond duration leads to bond pricing (12).

**Consequences.** Step 12 builds it from the plan and the registry;
`catalog.test.ts` holds each count to them and `site.test.ts` finds no
percentage on the page (Step 12).

**Sources.** Finding 12; ROADMAP §4 7.1; ADR-0013 decision 12.

### 9. Widths and targets

**Context.** At 320 px every page scrolls sideways (32). Of the home page's 26
controls, 25 are under 44 px (33).

**Options.**

1. *Drafted:* reflow from 320 CSS px; checks at 320, 390, 412 and 1440 px in
   both themes; primary targets at least 44 × 44 CSS px, and every other target
   at WCAG 2.2's 24 × 24 or its spacing exception.
2. 44 × 44 for everything (WCAG's AAA criterion). Rejected: links in lists and
   footers would need twice their height, which the footer's limit cannot hold.
3. 24 × 24 for everything (AA). Rejected: it meets the criterion and still
   leaves a phone's main buttons hard to hit.

**Decision.** Option 1:

- **Reflow.** No page scrolls sideways at 320 CSS px, which WCAG notes is a
  1280 px window at 400% zoom [S1] [S2]. Wide content (a formula, a table, code,
  a chart) scrolls in its own box, and a data table's cells still wrap: the
  criterion excepts the table, "not individual cells" [S1].
- **A primary control** is one a task depends on: the header's links and menu
  buttons, a menu's items, every field, select, choice and button of a form,
  copy and download, tabs, filters and paging. Its target is at least 44 × 44 at
  every width. The target is what responds, not what is drawn, so a compact
  layout may draw a control smaller inside it.
- **Every other target** is at least 24 × 24, or a 24 px circle centred on it
  meets no other target or circle [S1] [S3]. A link inside a sentence is exempt
  [S1].
- **Interaction.** Focus is visible in both themes. A menu or dialog closes on
  Escape and returns focus. The skip link reaches the main landmark. Reduced
  motion ends every animation.

**Consequences.** Step 5 makes every page reflow and Step 7 sets the target
rules. `pages.spec.ts` checks sideways scrolling at 320, 390 and 412 px, today an
expected failure at 320 that Step 5 removes. `targets.spec.ts` measures both
sizes, focus, Escape and the skip link on the sample pages (Step 7). A form gains
some height from taller fields, so Step 13 refits the room held for it.

**Sources.** [S1], [S2], [S3]; findings 32, 33.

### 10. The local app

**Context.** `pyeconomics serve` serves the same build in its app flavour, where
sources the hosted site may not serve are read with the user's own keys
(ADR-0013 decision 16). A redesign checked only on the public site would drift
from it.

**Options.**

1. *Drafted:* the same pages under the same build-flavour rules; a local-only
   offer shows only when `/version` says local; no analytics, error tracking or
   sign-up form; `npm run e2e:local` holds the app to the site.
2. A smaller local interface of its own. Rejected: two sites to design, test and
   explain.

**Decision.** Option 1. The app differs from the site in five things and no
others: `/settings/`; no analytics or error tracking; no sign-up form, with a
link to the public site in its place; never indexed; and availability computed
for local mode (decision 6). A request that only a local server answers still
waits for `/version`.

**Consequences.** Every website step runs `npm run e2e:local` on an app build
(the Both-builds rule). `tests/local/local-app.spec.ts` gains a check that the
app has every page the site has, plus `/settings/` (Step 7).

**Sources.** ADR-0013 decision 16; ADR-0014 decision 17.

### 11. Phase 6's settings page

**Context.** `/settings/` merged on 2026-12-21 (PRs #493 and #494), in the app
build only, on loopback routes Phase 6 owns. Phase 6 is still running beside
this phase and may change it.

**Options.**

1. *Drafted:* Phase 6 owns its behaviour and Phase 7 its look; it is styled from
   the kit, and shared files are rebased, never merged.
2. Leave it as it is until Phase 6 ends. Rejected: the app would show two
   designs for the length of a release.

**Decision.** Option 1. Step 7 restyles it as a Workbench page. Its text, its
fields, its requests and `key-settings.spec.ts` stay exactly as they are; if a
change of look cannot pass that test unchanged, the change is wrong. The page
keeps no key in the page's state longer than Phase 6 wrote it to.

**Consequences.** Binds Step 7. `key-settings.spec.ts` runs unedited, and
`tests/site/` keeps the page out of every other build.

**Sources.** ADR-0014 decision 17; the Phase 6 roadmap, Step 9.

### 12. The protocol's additions

**Context.** The dogfooding protocol measures every round the same way, which is
what makes its medians comparable. The redesign adds page types it had no task
for.

**Options.**

1. *Drafted:* new visitor tasks for the Field Guide, the hand-off and the
   coverage matrix, and the 320 and 412 px widths, dated in the change log;
   personas, rubric, severity and stopping rule unchanged.
2. No new tasks. Rejected: a round could pass without anyone opening the new
   pages.
3. New personas. Rejected: a new persona changes the median itself.

**Decision.** Option 1. Step 2 already added five tasks, one for each persona,
and both widths, on 2026-12-23. None of the five asks about the coverage matrix,
so this step adds that one as P1's task 6: "I am studying for Level I. Which of
its topics does this site cover so far, and what is still to come?" It is asked
after an evaluator's second set of scores and is recorded as pass, hard or fail
only. So neither the round's median (7.38 at the baseline) nor the Phase 7 set
(6.63) changes its meaning. The baseline has no result for it.

**Consequences.** `docs/design/dogfooding.md` gains the task and a dated entry
in its change log in this step's pull request. Step 17 runs the protocol as it
then stands.

**Sources.** `docs/design/dogfooding.md`;
`docs/design/rounds/phase07-baseline.md`.

### Consequences

Good:

- Each later step has a layout, a rule and a test to build to, and the 36
  findings each have a decision or a step behind them.
- The home page and the Field Guide answer at once, with no request, no script
  and nothing to go wrong.
- The privacy rule, the policy, the analytics allowlist and every address stay
  as they are. **No decision adds an origin, a cookie, a use of storage or an
  analytics event**, and none changes a source in `web/csp.config.ts`.

Bad:

- Previews offer published values only. A visitor with a number of their own
  needs the calculator, one click further on.
- Runs counted on the home page end with Step 11, which lowers Gate G3's
  activation count.
- The site data grows: a worked example for each published value, for seventeen
  models at first and hundreds later. Step 10 records the size.
- A CSV of a live-data run can be newer than the page beside it. The page says
  so; it does not prevent it.
- One rule for availability means one mistake would be wrong everywhere, so its
  test covers every entry in both modes.

### Confirmation

| Decision | Check | Built in |
| --- | --- | --- |
| 1 Three layouts | `site.test.ts`: every page's `data-layout` matches `LAYOUTS` | Step 7 |
| 2 Navigation and URLs | `navigation.spec.ts` at four widths and the footer's height; `site.test.ts` for marks and anchors; `scripts/indexing.ts` | Steps 9, 13 and 15 |
| 3 One design system | `tokens.test.ts`; `calculator.test.ts` for the percentage conversion | Steps 7 and 13 |
| 4 Previews and runs | `handoff.spec.ts`; each worked example equal to the model's recorded values | Steps 10, 11 and 15 |
| 5 A result's lifecycle | `calculator.spec.ts`; `explorer.spec.ts` | Steps 5 and 14 |
| 6 One availability rule | `availability.test.ts`, every entry in both modes, and no other reader of the flags | Step 5 |
| 7 Search at scale | `search.spec.ts`; the discovery suite over 1,500 synthetic entries | Steps 8 and 12 |
| 8 Coverage | `catalog.test.ts`; `site.test.ts` | Step 12 |
| 9 Widths and targets | `pages.spec.ts` at 320, 390 and 412 px; `targets.spec.ts` | Steps 5 and 7 |
| 10 The local app | `npm run e2e:local` | Step 7, then every website step |
| 11 The settings page | `key-settings.spec.ts`, unedited | Step 7 |
| 12 The protocol | The change log; a round that records the task | Steps 3 and 17 |
| Privacy, across all twelve | `user-data.spec.ts`, `tests/server/test_server_user_data.py` and `events.test.ts`, unchanged | Every website step |

## More information

- Related: ADR-0003 (permanent ids), ADR-0008 (decimals), ADR-0013 (the site),
  ADR-0014 decision 17 (the settings page), and ADR-0016 (the catalog plan and
  the worked-example contract, Phase 7 Step 4).
- **What later steps leave to themselves.** How long a "secondary" header link
  stays visible as the width shrinks (Step 9), how the names index is built
  (Step 12), and each worked example's question and choices (Step 10) are
  decided there, within the limits above.
- **The question a Field Guide page starts with** is one sentence in plain words
  that a reader might type, ending in a question mark, with no number, no
  formula name it does not explain, and no exam phrasing ("calculate", "which of
  the following", "closest to"). It is written beside the model's
  instrumentation, with a one-sentence answer that takes the example's values,
  and never in `web/`.
- **The first Field Guide pages** are the sixteen headline models
  (`src/pyeconomics/mcp/headline.py`) and `econometrics.ols`, because the
  review's four continuous paths check a regression against its worked example.
  Bond pricing answers B4's question, with the yield as its assumption.
- **Developer setup** (35) lives in three places: `/assistants/`, which sets
  hosted and local use side by side; the home page's developer block; and the
  code section of a model's page. No new page is added.
- Sources, each accessed 2026-12-25:
  - [S1] Web Content Accessibility Guidelines (WCAG) 2.2, W3C Recommendation of
    12 December 2024, https://www.w3.org/TR/WCAG22/. 1.4.10 Reflow (AA):
    content without "scrolling in two dimensions" at "a width equivalent to 320
    CSS pixels", except parts that need two dimensions, among them "data tables
    (not individual cells)". 2.5.8 Target Size (Minimum) (AA): "at least 24 by
    24 CSS pixels", except for spacing, an equivalent control, a target "in a
    sentence", the user agent's own control, or an essential presentation. 2.5.5
    Target Size (Enhanced) (AAA): "at least 44 by 44 CSS pixels".
  - [S2] Understanding 1.4.10 Reflow, updated 4 October 2026,
    https://www.w3.org/WAI/WCAG22/Understanding/reflow.html: "320 CSS pixels is
    equivalent to a starting viewport width of 1280 CSS pixels wide at 400%
    zoom."
  - [S3] Understanding 2.5.8 Target Size (Minimum), updated 16 November 2026,
    https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html.
  - [S4] Astro configuration reference, `security.csp` (added in 6.0.0; the
    site runs 7.5.2),
    https://docs.astro.build/en/reference/configuration-reference/#securitycsp:
    a policy of hashes for each page; not supported in `astro dev`; external
    scripts and styles need their own hashes; no `<ClientRouter />`. Nothing
    here needs more: no decision adds a script, a style source or a view
    transition.
  - [S5] MDN, Popover API ("Baseline 2025", "Since January 2025"), last modified
    10 December 2026,
    https://developer.mozilla.org/en-US/docs/Web/API/Popover_API, and Using the
    Popover API,
    https://developer.mozilla.org/en-US/docs/Web/API/Popover_API/Using: "when
    closing the popover via the keyboard (usually via the Esc key), focus
    returns to the invoker."
  - [S6] MDN, `:has()` ("Baseline: Widely available", since December 2023), last
    modified 11 August 2026,
    https://developer.mozilla.org/en-US/docs/Web/CSS/:has.
  - [S7] Pagefind, https://pagefind.app/: "full-text search on a 10,000 page
    site with a total network payload under 300kB, including the Pagefind
    library itself". The site runs 1.6.0.
  - [S8] Pagefind, ranking (`metaWeights`, title 5.0 by default),
    https://pagefind.app/docs/ranking/; metadata ("searchable by default", one
    value for each key on a page), https://pagefind.app/docs/metadata/; filters
    and their counts, https://pagefind.app/docs/js-api-filtering/.
  - [S9] Cloudflare Workers limits, page dated 2026-12-22,
    https://developers.cloudflare.com/workers/platform/limits/: 20,000 static
    asset files for each version on the free plan and 100,000 on the paid one,
    25 MiB a file.
  - [S10] Pagefind 1.6.0 release notes (1 November 2026), `--max-fragments`,
    https://github.com/Pagefind/pagefind/blob/main/CHANGELOG.md.
- Amendments made before acceptance: none. The maintainer accepted all twelve
  decisions as written on 2026-12-25, in pull request #574.
