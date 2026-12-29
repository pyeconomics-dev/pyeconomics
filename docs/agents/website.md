# Website rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

From Phase 7 Step 3, which decides the redesign (ADR-0015; decision numbers are
its own). Steps 5 to 18 build to these rules, and each names the test that holds
it. A test marked with a step does not exist until that step adds it; until then
the site is as Phase 5 built it, and the rule says what to build.

How a website step works:

- **Findings.** `docs/design/phase07-findings.md` is the ledger. A website step
  is complete only when each row it owns carries the check that passed, the
  evidence that the finding no longer applies, or a decision with its tracking
  issue. Cite a finding by its review number everywhere.
- **Generated pages.** Model, series, Field Guide and study path pages are
  generated from the registry, the catalog and the site data, never written for
  one model. Canonical outputs, every path in `web/released-pages.json`, privacy,
  source terms, the hosted/local boundary and the one policy stay as they are
  (`scripts/indexing.ts`, `scripts/headers.ts`, `user-data.spec.ts`,
  `npm run test:parity`). A change that needs a new origin, cookie, use of
  storage or analytics event is an amendment to ADR-0015 first.
- **Pictures.** A change to how a page is drawn ends with its picture looked at by
  whoever made it; a visual baseline is redrawn only by CI, committed from its
  artifact, with each change explained (Design rules).
- **Both builds.** Check every change in the app build too (`npm run e2e:local`).
  The app differs from the site only in `/settings/`, no analytics or error
  tracking, no sign-up form, never being indexed, and availability in local mode
  (decision 10; a page-for-page check in `tests/local/local-app.spec.ts`,
  Step 7). Phase 6 owns what `/settings/` does and Phase 7 how it looks:
  `key-settings.spec.ts` passes unedited (11).
- **Widths.** Every page reflows from 320 CSS px and is checked at 320, 390, 412
  and 1440 px in both themes; only a formula, a table, code or a chart scrolls,
  in its own box (9; `pages.spec.ts`, and `reflow.spec.ts` for every page at 320).
  Under 360 px the header tightens its gaps, sets its wordmark a size down and
  draws the menu button as its bars alone, its word kept for a screen reader
  (`global.css`): each header control is a 44 px target there too, and a new one
  has to fit with the scrollbar drawn.
  CI's Linux letters are wider than Windows': before pushing, probe a page at 320
  with `* { letter-spacing: 0.04em }`, which found what only the runner had. A
  select is as wide as its longest option, so its field takes `max-w-full`.
- **Protocol.** `docs/design/dogfooding.md` changes only by a dated entry in its
  change log, and an evaluator runs on another model than the step's implementer
  (12). P1's task 6 never changes a median.

What the pages do:

- **Layouts (1).** Every route has one layout, Library, Workbench or Field Guide,
  in `web/src/lib/layouts.ts` (`LAYOUTS`), written as `data-layout` on the body;
  a new route joins the table, or the build stops (`tests/site/site.test.ts`,
  Step 7; `tests/unit/layouts.test.ts` reads the table out of ADR-0015 itself).
  Two routes are not in the ADR's table by name and take the Library's: the 404
  page, which it names in a word, and `/problems/`, the index of the problem
  pages, which it does not name (`UNNAMED_ROUTES`). A model's page
  runs calculator, calculation, method, evidence, code; a Field Guide page runs
  question, answer, givens, steps, formula, evidence, sources.
- **Navigation (2).** Models, Data and search are visible at every width, one
  action away; a menu is the platform's popover, so Escape closes it and returns
  focus with no script; the footer is at most 480 px tall at 390 × 844 with no
  notice folded (`navigation.spec.ts`, Step 9). The Field Guide lives at
  `/guide/`, `/guide/<domain>/<name>/` and `/guide/paths/<syllabus>/<level>/`;
  no domain may be called `paths` (Step 15). A section's id on a shipped page is
  an address: keep it when the section moves (`site.test.ts`, Step 13). A query
  holds ids from closed sets only, apart from `/search/`'s `q`.
- **Design system (3).** A `[data-layout]` rule sets `--space-block`,
  `--space-row` and `--space-inline` and nothing else, and a component never asks
  which layout it is in (`tokens.test.ts`, Step 7). A single rate, return or
  volatility is shown and typed as a percentage with the decimal that is sent
  beneath it, converted by moving the decimal point in the text, never by
  arithmetic (`calculator.test.ts`, Step 13); lists, files, code and JSON keep
  decimals. A currency appears only where the field states one.
- **Previews and runs (4).** A preview is a published worked example from
  `worked.json`, with one assumption at three to five published values: choosing
  one sends no request and needs no script, and a preview offers no copy or
  download. It opens the calculator at `?example=<id>`, an id the page lists,
  never a value (`handoff.spec.ts`, Step 11). A number of the visitor's own is a
  run through the API. No model is reimplemented in the browser.
- **A result's lifecycle (5).** A result is current only while the form would send
  the request it was sent with, compared as text and held in the island's memory.
  Otherwise it is stale: said in words, announced, copy and downloads off. A late
  answer to another request is dropped; a refused run replaces the result it would
  have updated. JSON is the displayed bytes; any other format repeats the
  displayed run's own request, never the form's, and the page says when that reads
  a source again (`calculator.spec.ts`; `explorer.spec.ts`, Step 14). In the
  calculator (Step 5) `run-request.ts requestText` is the one identity of a
  request, and `CalculatorForm.tsx` compares it at each render: never add a
  "changed" flag beside it. A new outcome, download or copy control takes `stale`
  and is off while it is set, and a request in flight is sent with the `signal`
  an edit aborts.
- **Availability (6).** `web/src/lib/availability.ts` alone decides what is served
  `here`, in the `local` app or in `python` only (a series that needs
  parameters), for a concept and for a bound model's live data. Nothing else reads
  the snapshot flag, a binding's hosted flag or a concept's parameters to decide
  what to offer (`availability.test.ts`, whose `READERS` names each file that reads
  one for another purpose, with its reason). A page's lists, labels and counts use
  the build's own mode (`build-info.ts buildMode`); an action that sends a request
  waits for the server's.
- **Search (7).** An exact title, id or tag is looked up and comes first, before
  Pagefind ranks anything. A model's other names, acronyms included, are its
  `tags` on `@model`: never a list in `web/`, and never its `aliases`, which are
  retired ids. A new model declares the names people know it by
  (`search.spec.ts`, Step 12).
- **Coverage (8).** `/coverage/` shows planned, implemented and verified as counts
  and links: no percentage, no date for a planned entry, and no claim about an
  exam (`catalog.test.ts` and `site.test.ts`, Step 12).
- **Targets (9).** A control a task depends on (header links, menus, fields,
  selects, buttons, copy and download, tabs, filters, paging) responds over at
  least 44 × 44 CSS px at every width; any other target over 24 × 24 or WCAG 2.2's
  spacing exception; a link inside a sentence is exempt (`targets.spec.ts`,
  Step 7).
