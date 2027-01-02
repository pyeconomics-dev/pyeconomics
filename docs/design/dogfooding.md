# The dogfooding protocol

How pyeconomics.dev is looked at as a visitor sees it. Phase 5 Step 17 wrote this
protocol and ran its round 0. Step 18 repeats it after each round of fixes, and
Step 20's readiness gate runs it once more. Every round runs it **unchanged**: the
same personas, tasks, rubric, severity scale, evaluator rules and harness. A
change to any of them is a change to this file, made in its own pull request and
dated below, so the rounds stay comparable.

A round has four parts:

1. The harness captures every page type (section 5).
2. Five evaluators work in parallel, one for each persona (section 4).
3. The implementer merges their findings and scores (section 6).
4. The round's record goes in `docs/design/` (section 6 names the file).

## 1. Personas and tasks

Each evaluator is one persona and does that persona's tasks in a real browser, in
the persona's own words. A task **passes** when the persona finishes it without
help from outside the site. It is **hard** when the persona finishes it only after
a wrong turn or a guess. It **fails** when the persona cannot finish it.

### P1. A CFA® Program candidate

Studying for an exam, checking a formula they half remember, on a laptop in the
evening.

1. "I want to check the formula for a bond's Macaulay and modified duration, and
   what each symbol means."
2. "Compute the price of a 5-year bond with a 4% annual coupon at a 5% yield, and
   see the answer with its units."
3. "Change one input to something impossible, like a negative number of years,
   and see whether the site tells me what is wrong."
4. "Find the other models for the same topic area I am studying."

### P2. A Python developer

Evaluating the library for a project: wants code, not prose.

1. "Find how to install it and run one model from Python."
2. "Get the command-line and curl versions of a calculation I just ran on the
   site."
3. "Find out whether there is an MCP server I can give my AI assistant, and the
   tool's name for a model."
4. "Decide whether the results are reproducible: what comes with a result besides
   the number?"
5. "In the local app (`pyeconomics serve`), open Key settings, store a FRED API
   key in the OS keyring, confirm it shows as set, then delete it and find where
   active plans and licensed caching are configured."

### P3. An economics student

Writing an essay on unemployment and interest rates.

1. "Find the US unemployment rate and look at it as a chart over the last ten
   years."
2. "Download that series as a CSV and check where the data comes from and how to
   cite it."
3. "Find a model that uses live data, such as a policy rule, and run it on the
   latest data."
4. "Find out which data sources the site can and cannot serve, and why."

### P4. A first-time visitor

Arrived from a link and gives the site thirty seconds.

1. "In thirty seconds: what is this, who is it for, and is it free?"
2. "Is it credible? Who made it, where do the formulas come from, is it tested?"
3. "Try one thing without reading any instructions."
4. "Find the terms of use and the privacy policy, and whether I can be told when
   1.0 ships."

### P5. A phone visitor on a slow connection

On a phone in a train, on a slow and patchy connection.

1. "Open the home page and get to a model's calculator."
2. "Run the calculator with its example and read the result without zooming or
   scrolling sideways."
3. "Use the site's search to find 'Sharpe ratio'."
4. "Open the menu of domains and go to one."
5. "Read a long formula on a model page."

### The Phase 7 tasks

Added on 2026-12-23 (Phase 7 Step 2), before any of the pages they are for
exists: a home page that opens on a worked answer, a page that starts from a
question, a calculator that knows when its result is out of date, a catalog too
large to read through, and a series page that offers a chart here or a command
to run at home (ADR-0015 decides their shape). Each task is asked of the site as
it stands, so a later round measures the new pages against what a visitor could
do before them. There is one for each persona, and a second for P1, numbered
after that persona's own tasks:

- **P1, task 5.** "I do not know what the model is called. My question is: if
  yields rise by one percentage point, how much does a bond's price fall? Start
  from the question and find the page that answers it."
- **P1, task 6** (added on 2026-12-25). "I am studying for Level I. Which of its
  topics does this site cover so far, and what is still to come?" Asked last,
  after the second scores below are in, and never scored: its outcome is
  recorded and nothing else.
- **P2, task 6.** "There are dozens of models. Narrow the list to the
  fixed-income ones that run instantly, open one, then go back: is the list
  still narrowed the way I left it?"
- **P3, task 5.** "I need US consumer prices over a century or more. Find that
  series, and decide whether I can look at it as a chart on the site or must
  run a command on my own computer, and which command."
- **P4, task 5.** "The home page shows a calculation already filled in. Change
  one of its numbers and see the new answer, then go to that model's full
  calculator: is my number still there?"
- **P5, task 6.** "Run a calculator, then change one input. Does the page tell
  me that the answer on the screen is for the old numbers? Then type something
  impossible, and get back to a correct answer."

An evaluator does its Phase 7 task **after** it has returned its scores for the
tasks above, and then scores the eight dimensions a second time, for the pages
that task used. The second set never changes the first, so a round's median
stays comparable with every round before these tasks existed. A round's record
gives the two sets side by side (section 6).

## 2. The rubric

Each evaluator scores each of the eight dimensions from 1 to 10 for the pages they
used, against the anchors below. A score between two anchors means "between those
descriptions". Every score of 6 or less comes with at least one finding that
explains it.

| Dimension | 1–2 | 3–4 | 5–6 | 7–8 | 9–10 |
| --- | --- | --- | --- | --- | --- |
| **D1. First impression and identity** | Looks broken or abandoned | Generic template, no identity; reads as a draft | Tidy but stock; nothing says what it is or makes it memorable | A clear identity: you know what it is and it looks deliberate | Distinctive and confident; the first screen shows what it does and invites you in |
| **D2. Hierarchy and layout** | No clear order; things overlap or break | Long undifferentiated columns; hard to tell what matters | Order is clear but flat; every section weighs the same | Clear primary, secondary and tertiary content; good use of width at every size | The layout guides the eye to the task; dense content stays easy to scan |
| **D3. Typography and formulas** | Text or formulas unreadable, clipped or overlapping | Poor measure or leading; formulas cramped or inconsistent | Readable system text; formulas legible but plain | A deliberate type scale; formulas typeset well and alike on every system | Typography carries the identity; formulas read like a well-set textbook |
| **D4. Colour, contrast and theming** | Text fails contrast; a theme is broken | Grey everywhere or clashing colour; dark theme an afterthought | Consistent but colourless; colour carries no meaning | A real palette in both themes; colour marks actions and states | Colour is purposeful and polished in both themes; states are unmistakable |
| **D5. Interaction, feedback and motion** | Controls do not work or give no feedback | Feedback is missing or confusing; states are unclear | Works, with plain feedback; loading, empty and error states are bare | Clear states for loading, empty, error and success; motion helps orientation | Interactions feel immediate and explain themselves; motion is subtle and purposeful |
| **D6. Navigation and findability** | Can't find the main things | Navigation is crowded or hidden; dead ends | You can find things with effort | The main paths are obvious; search and the menus work at every size | You always know where you are and where to go next |
| **D7. Content and microcopy** | Wrong, contradictory or jargon only | Heavy jargon, raw identifiers, unexplained terms | Accurate but dry; some jargon | Plain, accurate words; terms explained where they appear | Clear, warm and exact; every label and message helps |
| **D8. Trust and polish** | Errors, broken pieces or misleading claims | Rough edges everywhere; looks unfinished | Correct but unpolished; inconsistent details | Consistent and careful; sources and caveats are easy to find | Feels like a product a professional would rely on and cite |

## 3. Severity

| Severity | Meaning |
| --- | --- |
| **Blocker** | A task fails, or a page is broken (missing content, a crash, a layout that hides content, a console error). |
| **High** | A task is hard, or a page looks broken or unfinished. |
| **Medium** | Friction or inconsistency: the task works, but something slows it or reads wrong. |
| **Low** | Polish: spacing, alignment, wording that could be better. |

## 4. Evaluators

- **Fresh.** Each evaluator is a new session or subagent. Before its own pass it
  has seen nothing of the implementation: no source code, no diff, no git history,
  no pull request, and no earlier round's findings or record. It must not open
  `docs/design/` (other than this file's sections 1 to 3, which it is given) or
  anything under `web/src/`.
- **Given only:** its persona and tasks (section 1), the rubric and severity scale
  (sections 2 and 3), the harness output for the round, the site's address and the
  harness's `visit` tool (section 5).
- **Model.** Use a model from another maker than the implementer's where the
  platform allows. Where it does not (Claude Code's subagents run Claude models
  only), use a different model than the implementer's and record which model it
  was.
- **In a real browser.** The evaluator does its tasks with the `visit` tool, at
  the widths and themes its persona implies (P5 at 390 wide; the others at 1440
  and at least once at 390), and reads the harness's screenshots for every page
  type at all five widths in both themes.
- **Returns** one JSON document, and nothing else counts:

```json
{
  "persona": "P1",
  "model": "the evaluator's model",
  "tasks": [
    { "task": 1, "outcome": "pass | hard | fail", "notes": "what happened" }
  ],
  "scores": { "D1": 0, "D2": 0, "D3": 0, "D4": 0, "D5": 0, "D6": 0, "D7": 0, "D8": 0 },
  "findings": [
    {
      "page": "/models/fixed-income/duration/",
      "viewport": "320x568 | 390x844 | 412x915 | 820x1180 | 1440x900 | all",
      "theme": "light | dark | both",
      "severity": "Blocker | High | Medium | Low",
      "dimension": "D1 … D8",
      "evidence": "what is seen, and the screenshot file that shows it",
      "fix": "a suggested change, in visitor terms"
    }
  ]
}
```

The prompt every evaluator gets, with `<…>` filled in:

```text
You are evaluating a website as a visitor. You are <persona name and description>.
Do these tasks in a real browser, in this order: <tasks>.

You have:
- the site at <base URL>;
- a browser tool: `node tests/dogfood/visit.ts --help` (run from web/), which
  opens pages in Chromium at a width and theme you choose, follows steps you give
  it (click, fill, select, press, scroll) and saves screenshots you can read;
- the harness's screenshots of every page type at 320, 390, 412, 820 and 1440
  wide in light and dark, listed in <harness index>.

Rules: do not read any source code, diff, git history, pull request or anything
under docs/design/ or web/src/; judge only what a visitor sees. Never print,
log or write an environment variable. Score the site with this rubric
<sections 2 and 3>. Return only the JSON document in <section 4's schema>.
```

Its Phase 7 task reaches an evaluator in a second message, once that document
is in:

```text
Your scores and findings are recorded and will not change. One more task, for
the same visitor, on the same site, with the same tools and rules: <the
persona's Phase 7 task>.

Do it in the browser. Then score the eight dimensions again, with the same
rubric, for the pages this task used and nothing else. Return only a JSON
document in the same schema: this task's number, outcome and notes, the eight
scores, and the findings this task raised.
```

P1's task 6 is a third message, once that second document is in: the task's
words, and "Do it in the browser. Return only this task's number, outcome and
notes, and any finding it raised. Give no scores."

## 5. The harness

`web/tests/dogfood/`, a Playwright configuration of its own that the end-to-end
run does not include. Chromium is launched **without** `--hide-scrollbars`, so
scrollbars are drawn as they are on Windows (issue #319 showed only there).

```text
cd web
npm run build                       # the local build
npm run dogfood                     # every page type: 5 widths x 2 themes
npm run dogfood -- --grep tasks     # the scripted interaction states only
node tests/dogfood/visit.ts --help  # the evaluators' browser tool
node tests/dogfood/baseline.ts --help  # Phase 7's measurements of a copy
```

- **Local** (the default): `wrangler dev` serves `dist/` on 127.0.0.1:8788 and
  `tests/web/e2e_api.py` answers the API on 127.0.0.1:8799, over the catalog
  world's stand-in data. The harness forwards the page's `/v1/` requests and
  `GET /version` to it, as the end-to-end tests do.
- **Local app (`DOGFOOD_APP=1`):** build and package the app flavour first
  (`SITE_FLAVOUR=app npm run build && uv run --no-project python ../scripts/web/package_site.py`),
  then run `DOGFOOD_APP=1 npm run dogfood`. The harness starts
  `tests/web/e2e_api.py --local` on 127.0.0.1:8798 (with an in-memory keyring),
  adds `/settings/` (`APP_PAGE_TYPES`) to the captured page types, and adds the
  `key-settings` scripted task state (empty, saved with a disposable placeholder
  key, and deleted).
- **Deployed:** set `DOGFOOD_BASE_URL` (for example
  `https://staging.pyeconomics.dev`). Behind Cloudflare Access, also set
  `CF_ACCESS_CLIENT_ID` and `CF_ACCESS_CLIENT_SECRET` to the CI service token.
  They travel only as request headers. The harness never prints, logs or writes
  them, and no screenshot or record can show them.
- **Output** goes to the git-ignored `web/dogfood-out/<run>/`:
  - for each capture, a full-page screenshot, the first screen, viewport-high
    tiles cut from the full-page one (for reading a long page), the
    accessibility tree (`.aria.yml`), and a record with load timings, font
    requests, console errors and Content Security Policy violations;
  - `index.json` and `index.md` listing every capture.
- **Page types:** home, `/models/`, a domain, a model page of each kind (instant,
  bound, with a chart, a family, and one whose data the hosted site may not
  serve), `/data/`, a concept, `/coverage/`, `/search/`, a problem page,
  `/newsletter/`, `/pro/`, a legal page, `/sources/` and the 404 page. They are
  listed in `web/tests/dogfood/pages.ts`.
- **Widths and themes:** 320x568, 390x844, 412x915, 820x1180 and 1440x900, each
  in light and dark. 390 and 412 are phones (touch, a scrollbar that takes no
  room). 320 is a desktop window that narrow, with its scrollbar drawn: the
  width WCAG 2.2's reflow criterion (1.4.10) names, at which a page must not
  scroll sideways. A contact sheet shows one page type's first screen at the
  five widths, light above dark.
- **Pictures an agent can read.** An agent's tools pass a picture on as it is
  only while it is under about half a megabyte and no side is longer than
  2,000 pixels; a heavier or longer one is recompressed or shrunk on the way,
  and the maintainer's machine withholds a picture that is no longer the file
  it allowed. So a contact sheet heavier than 450 KB is drawn as one sheet for
  each theme, `index.md` lists every other picture over either limit under
  "Pictures too large to read whole", and a whole page (`.full.png`) is for a
  person's eye: an agent reads its tiles.
- **Task states** (`tasks.spec.ts`), at 390 and 1440 wide: a calculator before
  and after a run, a run with a chart, a family's calculation switched, a
  problem shown for a bad input, the explorer's chart, a search, the domains
  menu open on a phone, and the library-only notice. Sign-up forms are always
  captured empty. For the Phase 7 tasks: a search by a question and by its key
  words, the home page's calculation changed and its model's page opened after
  it, a result with the form edited after the run and with an impossible value,
  the list of models filtered and returned to, and a series the site charts
  beside one it does not. A state that has something to tell beyond its picture
  (whether a change came along, whether a filter was kept) says it in
  `index.md`, under "What the tasks saw". Two of them are also captured on
  staging after each deploy, because their titles hold the word `capture` that
  the deploy asks for: the monthly payment changed after a run and then made
  impossible, and `/data/` filtered to the series the site charts.
- **No personal data.** A paragraph that holds a mail address is masked in
  every picture, and an address in a page's text is replaced before the
  accessibility tree or a `visit` reading is written (`support.ts personal`
  and `redact`), as the visual baselines mask theirs.
- **Phase 7's measurements** (`baseline.ts`): where the home page's Try
  section, its Run button and "Where to start" are, how tall the page and the
  footer are, where the first model on `/models/` is, and whether a page is
  wider than its window, at 320, 390, 412 and 1440 wide in both themes, before
  and after a run. `docs/design/phase07-baseline.md` records them for the
  release Phase 7 starts from; a website step measures its change with the same
  tool.

## 6. Merging a round

1. Read all five JSON documents. Merge findings that share a page type and a
   cause (keep the highest severity, list every persona that found it).
2. Score table: one row per dimension, one column per persona, and the median of
   the five.
3. Findings by severity, Blocker first, each with its personas, page, evidence and
   destination (fixed in the round, an issue number, or a later step).
4. At most twelve key screenshots, as WebP under 200 KB each, in
   `docs/design/img/`, named `round-<n>-<what>.webp`.
5. Task outcomes: one row per persona and task.

Round 0's record is `docs/design/audit-round-0.md`; Step 18's rounds are
`docs/design/rounds/round-<n>.md`. From round 1 on, each evaluator, **after** it
has returned its scores and findings, is shown the previous round's merged list
and says for each item whether it is fixed, still there or made worse; that
second pass never changes its scores. The round's median is the median of the
five evaluators' means over the eight dimensions. Step 18's stopping rule reads
it: stop after the first round, from round 2 on, that finds no Blocker or High
issue and raises the median by less than 0.5 over the round before, and at round
6 regardless.

From 2026-12-23 a round's record also gives the Phase 7 tasks (section 1): a
second score table, one column per persona, with the median of the five means
over it beside the round's own median, and the five outcomes in the task table's
last column. The round's median, the one every rule above reads, is still the
first table's. Findings from both passes are merged into one list. P1's task 6
adds an outcome and its findings, and touches neither median.

## Changes to this protocol

- 2026-11-15: written (Phase 5 Step 17).
- 2026-11-16 (Phase 5 Step 18, after round 1): two faults of the harness itself,
  which round 1's evaluators had charged to the site. Neither changes a persona,
  a task, the rubric, the severity scale or the page list.
  - A capture waits for every animation that ends before it takes its picture
    (`support.ts settled`). The phone menu's 220 ms fade had been captured
    half-transparent in one theme and not at all in the other.
  - The `visit` tool's `click` finds a disclosure's summary by its text as well
    as a button or a link, and prefers a control whose name is exactly the text
    over one that contains it. A `<summary>` has no ARIA role, so no evaluator
    could open the phone menu by name, and `{"click": "Run"}` pressed the link
    "Run the calculator" above the Run button.
- 2026-11-16 (Phase 5 Step 18, after round 2): one more fault of the harness,
  which two of round 2's evaluators read as the site's. It changes no persona,
  task, rubric, severity or page.
  - A scripted choice in a select is made as a visitor makes it, after a key
    press (`support.ts choose`, used by the task states and the `visit` tool).
    Playwright sets a select's value from script, which a browser does not count
    as input, so the taller form of a family's second example was scored as an
    unexpected layout shift of 0.176 on the duration page. A visitor's own
    choice never is: the measure leaves out a shift within half a second of a
    key or a pointer press.
- 2026-11-17 (Phase 5 Step 18, the confirmation round on staging): one more fault
  of the `visit` tool. It changes no persona, task, rubric, severity or page.
  - `fill` and `select` take the first control in view that the label names, and
    only a control (an input, a select, a text area). They took the first element
    of any kind with that label: at a phone's width that is the header's hidden
    search box, or its icon's link, and a fill by "Search" waited thirty seconds
    while the page's own box stood in view.
  - A note for whoever runs a round, with no change to the rules: an evaluator
    that could not see its screenshots is not counted, whatever it returns
    (`docs/design/rounds/confirmation.md`).
- 2026-11-17 (issue #351): the harness keeps capturing what section 5 lists, "a
  family's calculation switched". Its task chose the duration model's second
  example, which was another calculation. The model now opens on a five-year
  annual bond, and its second example is the same calculation as its first, so
  the task chooses the third. No persona, task, rubric, severity or page changes.
- 2026-11-18 (Phase 5 Step 18, the confirmation round's evaluators' pass): a
  fifth fault of the harness, which one evaluator suspected and did not charge
  to the site. It changes no persona, task, rubric, severity or page.
  - A capture waits until the page has stopped scrolling (`support.ts settled`).
    A control that takes focus is scrolled into view smoothly, over about a
    second, and the task that chooses a family's example took its picture on the
    way: the part of the page not yet painted showed as a blank strip, 360
    pixels of a phone's screen in five captures of six. A visitor sees the page
    arrive whole.
  - A note for whoever runs a round, with no change to the rules: the
    maintainer's machine now lets an agent read the pictures under
    `web/dogfood-out/` and `web/tests/visual/baselines/`, and nothing else.
    Check that one picture can be seen, in a throwaway subagent too, before the
    evaluators start.
- 2026-11-27 (Phase 5 Step 20, the round on production): the harness sent the
  Access service token with every request, to any origin, and left the analytics
  tracker on. A production build talks to the analytics collector and to Sentry,
  so on a deployed site `support.ts prepare` now adds Access's headers per request
  on the site's own origin alone, refuses and records a request to any other
  origin, and sets `umami.disabled` before any page script runs, so a round adds
  nothing to the Gate G2 counts. No persona, task, rubric, severity or page
  changes.
- 2026-12-21 (Phase 6 Step 9): added task 5 to P2 (store and delete a FRED API
  key and inspect read-only plan and caching configuration in the local app's
  `/settings/` page) and added the `DOGFOOD_APP=1` local-app harness mode
  (`APP_PAGE_TYPES` with `/settings/`, `key-settings` task state against
  `tests/web/e2e_api.py --local`), for Phase 6 Step 18's dogfooding round. The
  default local, staging and production harness runs stay unchanged.
- 2026-12-23 (Phase 7 Step 2, the baseline for the website's redesign): tasks
  and widths added, nothing taken away. The personas, their tasks, the rubric,
  the severity scale and the page list are as they were, so every earlier
  median stays comparable.
  - **The Phase 7 tasks** (section 1): one more task for each persona, for the
    page types the redesign builds (a question that finds a model, a worked
    answer changed and carried to the full calculator, an edit after a run, a
    filtered list returned to, a chart or a local command for a series). An
    evaluator does its own after its first scores are in and scores the eight
    dimensions a second time; a record reports the two sets side by side
    (sections 4 and 6). The harness captures their states (section 5).
  - **Widths:** the captures add 320x568 and 412x915 to 390, 820 and 1440, and
    `web/tests/e2e/pages.spec.ts` checks sideways scrolling at 320, 390 and 412
    (at 320 as an expected failure on every page until Phase 7 Step 5 narrows
    the header: finding 32). The evaluators' prompt names the five widths.
  - **Personal data:** a paragraph with a mail address is masked in every
    picture and replaced in every text the harness writes, as the visual
    baselines already did. No capture held one that a page does not publish;
    the rule is now the harness's, not the reader's.
  - **`baseline.ts`:** the review's measurements as a tool
    (`docs/design/phase07-baseline.md`).
  - **Pictures an agent can read** (section 5): five first screens on a sheet,
    in two themes, made 14 of the 18 page sheets 550 to 680 KB, and none of
    them reached an agent (489 KB was read and 567 KB was not; a picture 1,934
    pixels long was read and one 2,247 long was not). A sheet that heavy is
    now drawn once for each theme, the index names any other picture too large
    to read whole, and a run drawn again clears the sheets of the run before.
    This is the harness writing pictures of a size the tools pass on, not a
    way round what withholds one.
  - **`visit.ts`**, the evaluators' browser: a step `{"back": true}` presses
    the browser's Back button, which the filtered-list task asks for, and
    `select` takes an option by its words or by how they begin ("Fixed income"
    for "Fixed income (8)"), and says at once which options a list offers where
    it waited thirty seconds before.
- 2026-12-25 (Phase 7 Step 3, ADR-0015 decision 12): one task added, nothing
  taken away. Step 2's five tasks covered every page type the redesign builds
  except the coverage matrix, so **P1 has a task 6** (section 1) that asks which
  of a level's topics the site covers and what is still to come. It is asked in a
  third message, after the second scores are in, and only its outcome and
  findings are recorded (sections 4 and 6), so the round's median and the Phase 7
  tasks' median both stay comparable with the baseline round, which was not asked
  it. The personas, rubric, severity scale, page list, widths and stopping rule
  are unchanged.
- 2026-12-27 (Phase 7 Step 5): two task states added, nothing taken away. No
  persona, task, rubric, severity, page or width changes, and an evaluator is
  asked nothing new.
  - `stale-answer` runs the monthly annuity, changes its payment from 500 to 800
    and then to one the model refuses; `charted-series` filters `/data/` to the
    series the site charts and fails if one of them cannot be charted there.
    Staging captures both after each deploy (section 5).
  - `web/tests/e2e/pages.spec.ts` no longer expects 320 pixels to fail:
    `web/tests/e2e/reflow.spec.ts` holds every page to it (finding 32).
- 2026-12-27 (issue #591): how a page's tiles are made. No persona, task, rubric,
  severity, page or width changes, and an evaluator is asked nothing new.
  - The tiles are cut out of the whole-page picture. Each was a picture of its
    own, placed by the height the page has with its scrollbar and drawn without
    it, so at 320 pixels a tile could start below the end of the page: the
    capture of a series' page failed two staging deploys that way.
  - The whole-page picture shows the page as its window lays it out, beside its
    scrollbar: 305 pixels at 320. Chromium leaves the scrollbar out of such a
    picture, so the tiles showed a page 320 wide, and the whole page was that
    layout with its right edge cut off and, where it was shorter, a blank strip
    below it. The scrollbar's room is now kept while the picture is taken. The
    pictures at 820 and 1440 change by the same 15 pixels; a phone's layout is
    unchanged. `visit.ts` takes its whole pages in the same way.
  - `web/tests/e2e/harness-tiles.spec.ts` holds a page whose two heights have a
    multiple of the window's height between them.
- 2026-12-29 (Phase 7 Step 7, the design system): the phone menu became the
  platform's popover, opened by a button, where it had been a disclosure. The
  task state "the domains menu on a phone" presses whichever the copy under
  test has (`tasks.spec.ts`: `[data-menu-toggle]`, or the disclosure's summary
  on a copy released before this step), so the harness still captures a released
  site. The `visit` tool already finds a button by its name. No persona, task,
  rubric, severity or page changes.
- 2026-12-31 (Phase 6 Step 18): the harness waits for the search page's answer. No
  persona, task, rubric, severity, page or width changes.
  - `/search/` now says "Searching…" until the words asked for have their answer
    (three of the step's five evaluators met the old "Type to search" there), so
    the `question` task state waits for that to end too. Before, it could keep the
    last words' "No results" as the next words' answer, and did, on a phone.
  - The local app's run (`DOGFOOD_APP=1`) leaves out the `library-only` state: the
    app serves every source, so its pages carry no such notice since Phase 7 Step
    5, and the state waited two minutes for one at each size and theme.
