# Design rules

Part of [AGENTS.md](../../AGENTS.md), whose rules apply here too, and as binding.
Paths are from the repository root unless a rule says otherwise, and a section
named here is found through its heading there.

From Phase 5 Step 17, which gave the site its design (ADR-0013 decisions 2, 9 and
19, and its amendment of 2026-11-16; `docs/design/direction.md`):

- Tokens live in one place: the `:root` blocks of `web/src/styles/global.css`, light
  and dark (colour in OKLCH, type, radius, elevation, motion), named for Tailwind in
  `web/src/styles/tokens.css`. (From Phase 7 Step 7 a `[data-layout]` rule there may
  also set the three spacing names, and nothing else: Website rules.) Components and
  pages read tokens only; a new colour is
  a token in both themes and joins `TEXT` (4.5:1) or `BOUNDARIES` (3:1) in
  `web/tests/unit/tokens.test.ts`, which computes every pair from the stylesheet.
  shadcn/ui components are restyled through tokens, never one-off classes. The brand
  blue never carries text on a light surface (`--link` does).
- Fonts: Literata for text and STIX Two Math, set on `math`, for formulas; each
  from its Fontsource package in `dependencies`, declared in `global.css` for its
  latin subset with `font-display: swap`, and served from our own origin under a
  hashed name. Only the text face's upright file is preloaded (`src/lib/fonts.ts`
  `PRELOAD_FONTS`); the math font loads only where a formula renders. No font
  service and no Google Fonts. OFL-1.1 is admitted for these packages only, by the
  font rule in `scripts/checks/web_licences.py` (`FONTS`, held equal to `fonts.ts`
  `FONTS` and listed on `/legal/licence/`) and by name in `security.yml`'s
  dependency-review exceptions; a new font moves all three. Never serve a font whose file declares a
  Reserved Font Name: a package's subset is a Modified Version under the licence.
- A font that arrives after the first paint changes the letters, not the layout
  (issue #354): `global.css` declares fallback faces over the system serifs
  (Georgia; Times New Roman and Liberation Serif; Noto Serif) with Literata's
  metrics, for text, for headings and, in `--font-label`, for the header's words,
  each through `local()`, so no file is fetched. The numbers are Chromium's own
  measurements (`node scripts/fallback-metrics.ts`; refit when the font package
  or the header's words change), and `tests/e2e/late-fonts.spec.ts` holds every
  font file back and requires each page to stay put. A new text font, weight
  class or system fallback gets its face there, never a guess.
- Those faces fit where a letter's width is in proportion to its size. Chromium
  on a Linux desktop at ordinary density, CI's runner included, rounds each
  letter to whole pixels, and no one scale fits there; so `late-fonts.spec.ts`
  starts its browser with `--font-render-hinting=none` (a file of its own,
  because a browser's switches are set for a whole file), and never loosens its
  limit instead. What still moves on such a desktop, and what was not measured
  (macOS, iOS, Android), is in `docs/design/direction.md` under "Late fonts"
  and issue #359. To see what the runner sees, run a probe in
  `mcr.microsoft.com/playwright:v<version>-noble` over a static copy of `dist/`:
  it gave the runner's own figure to three places.
- Motion is CSS: transitions and keyframes in `global.css` (`.motion-rise`, the
  menu panel, a card's or a control's hover), smooth scrolling for jump links only under
  `prefers-reduced-motion: no-preference`, and the reduced-motion rule that ends
  every animation and transition, Plotly's and the calculator's included
  (`web/tests/e2e/motion.spec.ts`). No script animates anything. No transition on a
  link or on anything a closed `<details>` holds: the browser does not render that
  content, so the transition never finishes and `useColorScheme` waits forever. No
  cross-document view transition either.
- An island's own stylesheet is adopted through `src/lib/adopt-styles.ts`, which
  leaves out every rule the page already has: adopted after the page's sheets, a
  duplicated utility (`.hidden`) beat the page's responsive rules (`lg:block`) and
  hid the header on wide screens once a calculator loaded.
- No page scrolls sideways at 390 pixels: a single-column grid uses
  `minmax(0, 1fr)`, and wide content (a formula, a table, a code sample) scrolls in
  its own box. A box that scrolls vertically has a maximum height (#319's
  stray-scroll check in `pages.spec.ts`; the harness reports both).
- A select's open list is drawn by the browser from its options' colours, outside
  the page: no screenshot, axe pass or evaluator sees it (the harness chooses by
  key). Tailwind's preflight leaves options transparent, which Chrome on Windows
  drew as near-white on white in the dark theme (2026-11-23). `global.css` gives
  `option` and `optgroup` the background and foreground tokens, and
  `tests/e2e/select-lists.spec.ts` holds every select on its `PAGES` to opaque
  options at 4.5:1 in both themes; a new kind of select joins `PAGES`.
- Charts take their colours from the tokens through `src/lib/plotly.ts` `themed()`
  (Plotly reads rgb(), which `src/lib/contrast.ts` converts), on a transparent
  background in both themes.
- The dogfooding protocol is `docs/design/dogfooding.md` and runs unchanged in
  Steps 18 and 20: five personas, the eight-dimension rubric, the severity scale and
  the evaluator rules. Its harness is `web/tests/dogfood/` (its own Playwright
  configuration, Chromium without `--hide-scrollbars`, `npm run dogfood`), writing to
  the git-ignored `web/dogfood-out/`; the evaluators' browser is
  `node tests/dogfood/visit.ts` (from Git Bash with `MSYS_NO_PATHCONV=1`). Against a
  deployed site behind Access it reads the service token from the environment and
  sends it only as headers: never print it or let it reach a screenshot or record.
  `deploy-staging.yml`'s site job runs the captures on staging after each deploy and
  uploads them as the `dogfood-staging` artifact; a page that does not answer fails
  the deploy, which rolls the Worker back.
  A change to the personas, rubric, harness or page list is a change to the protocol,
  dated in its change log. Round 0's record is `docs/design/audit-round-0.md`.

From Phase 5 Step 18, which ran the dogfooding loop and locked its result in
(`docs/design/rounds/`: a record for each round, and `summary.md`):

- Visual baselines (`web/tests/visual/`, `npm run e2e:visual`): the first screen of
  decision 19's thirteen pages at 390 and 1440 wide, in light and dark, 52 PNG files
  in `tests/visual/baselines/`. They are the web job's Linux runner's pictures and
  are compared only there, with at most 300 differing pixels; every test skips on
  another platform. No picture holds personal data: a paragraph with a mail
  address in it (the privacy policy's first lines) is masked. Whoever commits a
  baseline says how it was checked: by eye, or, where a session cannot see an
  image, by the page's text and the mask's pixels (the first 52 were checked
  that way, and looked at on 2026-11-18), never "looked at" when it was
  not. To change one on purpose: push the change; the web job's
  comparison fails, draws all 52 again and uploads them as the `visual-baselines`
  artifact; run `gh run download <run-id> -n visual-baselines -D
  web/tests/visual/baselines`, look at each picture that changed, commit them, and
  say in the pull request why each changed. Never draw one on another machine, and
  never raise the limit to pass a change. A new sample page joins
  `tests/visual/sample.ts`, which a unit test holds to Lighthouse's sample.
- Each bug class the rounds found has a check, and a rule that keeps it out:
  - Astro drops a line break between a word and an inline element beside it
    (`the` then `<a>` on the next line built "the<a>"). End such a line with
    `{" "}`, or write the text as one string; `tests/site/` "prose" fails on a
    glued word in any built page.
  - What a visitor types or chooses before an island hydrates is read while it
    hydrates (a lazy `useState`, before React sets the fields) and kept; a control
    that cannot work before its island is `disabled` until then
    (`tests/e2e/hydration.spec.ts`, which holds the site's scripts back).
  - A page holds room for what arrives after it loads, so nothing moves: a
    calculator's card by an invisible `<svg>` of the height `formRoom`
    (`src/lib/calculator.ts`) estimates for its form, set by its `height`
    attribute, never a style; the explorer's chart by `.chart-room`; the search
    results by a minimum height. `tests/e2e/layout-shift.spec.ts` holds each sample
    page under 0.1 at three sizes; a form that outgrows `ROOM`'s fitted numbers
    fails there (`node scripts/form-room.ts` prints each model's measured card
    against its estimate). An island fills the room held for it, so it loads
    from whichever side a visitor reaches it.
  - One control copies (`CopyButton.tsx`), and says so when the browser refuses;
    nothing else under `src/` writes to the clipboard (a unit test), and
    `tests/e2e/copy.spec.ts` refuses the clipboard on every one in a page.
  - A result fits a phone: the outputs table has two columns of fixed width, the
    unit under its value (`calculator.spec.ts` measures three models at 390).
  - A notice never contradicts what the page does: a model the site serves in part
    names the profiles that run here first (`models.ts liveNotice`).
  - Nothing a closed `<details>` holds transitions: `global.css` turns it off, and
    `motion.spec.ts` looks.
- Names reach a visitor as words (`src/lib/calculator.ts`): a field, an output and
  an example through `fieldTitle`, an option through `optionLabel`, with its id
  beside a name that does not spell it. An abbreviation joins `ACRONYMS`, an
  option whose id is one joins `OPTION_NAMES` (a test fails on a name no schema
  offers); never write a label for one model. A form shows the fields a run needs
  first, in the model's own order (`fieldOrder`), two to a row on a wide card, and
  keeps a field that may be left out in a disclosure (`FieldsTemplate.tsx`); a
  field with a default is never hidden, because its value changes the result.
- A concept's page draws its chart when the explorer comes into view: the one
  request a page view sends unasked (`pages.spec.ts` allows only that one), and
  gives a line to cite the series by (`explorer.ts citation`), built only from
  the answer's source record and the page's own address.
- A table a visitor reads row by row fits a phone. A model's variables tables
  (`VariablesTable.astro`) are two columns below 640 pixels, the unit and bounds
  under the name, and four above; `pages.spec.ts` measures three models' at 390
  wide. A dense reference table (a profile's bindings) may scroll in its own
  box, with a minimum width on each column, so none is too narrow to read.
- JSON and Python a page shows go through `src/lib/json-text.ts`: a list of
  plain values stays on one line while short and otherwise fills lines a phone's
  code box shows whole. A unit test parses every golden case's inputs back. A
  block of code has one look everywhere, `.code-box` (the calculator's snippets
  and a worked example's JSON included), and a copy control sits above a block
  that can be taller than the screen, never under it.
- A data profile is named through `src/lib/profiles.ts` (`profileLabel`: its
  name, with its id beside a name that does not spell it); a profile whose id is
  a code joins `PROFILE_NAMES`, and a test fails on a name no model binds.
- `/about/` says who runs the site only in `legal.ts`'s words
  (`OPERATOR_SENTENCE`, which names Pyeconomics LLC and the maintainer as its
  founder, and `CONTACT_EMAIL`), the same sentence the legal index gives; the
  terms and the privacy policy name the company (`OPERATOR`, `OPERATOR_KIND`),
  never the person, as the party (Phase 6 Step 7). It counts every
  number it states from the site data; change what it says about a person only
  with the maintainer's word. `/assistants/` takes its tools, start command and
  client configuration from `src/lib/mcp.ts`, held to the server's
  `DISCOVERY_TOOLS` and to `docs/mcp.md` by `tests/web/test_mcp_tools_listed.py`.
- Search results put a page whose title begins with the query first
  (`search.ts titleFirst`); the footer's links are `links.ts FOOTER_GROUPS`,
  four groups under headings.
- A page whose first screen is followed by formulas passes `paintWith` to
  `Base.astro` (a model page its `formula` section, the home page `try`): a
  `<link rel="expect" blocking="render">` that holds the first paint until that
  element is parsed. MathML takes about a tenth of a second to lay out, and
  where the header was painted alone first, the main text became a later paint
  that Lighthouse's simulation timed at 3.5 seconds, in some runs and not
  others. Read a failing Lighthouse page's `.lighthouse/*.json` for its observed
  first and largest paints before changing anything: when they differ, this is
  why.
- No control's opacity transitions (`ui/button.tsx` transitions colours and
  shadow only): a button that is off until its island loads is either off or
  fully drawn, never mid-fade, where axe once read it at a contrast of 2.6. A
  unit test fails on `disabled:opacity-*` beside `transition-all`.
- Refit `formRoom` (`node scripts/form-room.ts` prints each model's error) when
  the form's or the code section's layout changes: a median error near 30
  pixels is what the layout-shift check was fitted to pass, and a drifted
  estimate fails it only now and then, on whichever page scrolls at the wrong
  moment. The home page's card is a phone's width beside its introduction, so
  it holds the phone's room there.
- A result of more than eight outputs lists them by name, id, value and unit,
  with a box to tick for what each is (`ResultPanel.tsx DESCRIBED_ROWS`); the
  line under the form and the result's summary count outputs with one function
  (`results.ts outputCount`: a family's calculation is not one). A list field's
  help is words (`calculator.ts listHelp`). A profile whose name says nothing of
  where its data is from says so from its series' ids (`profiles.ts
  profileRegion`). The code box's height limit is in two places that move
  together: `SnippetsPanel.tsx PRE` and `calculator.ts codeBox`, with
  `CODE_FRAME` measured, not fitted.
- What a press asks for takes its place with the press. A calculator shows its
  result's heading and skeleton (`ResultPanel.tsx PendingResult`: the outputs
  table with "…" for each value, the manifest's lines, the downloads off) the
  moment Run is pressed, and the answer changes values, not positions. A browser
  counts a move within half a second of a press as the visitor's own; the hosted
  API is a network away, so on staging a result arrived later than that and
  scored 0.5 to 0.7. The local API answers in milliseconds: a check for this
  class holds the request back (`layout-shift.spec.ts`, "a slow run").
- A select is as wide as its longest option. Keep options to a name; say what a
  group of them has in common in an `<optgroup>` (where a profile runs), and
  give a `<fieldset>` `min-w-0`, because it does not shrink below its content
  by default. `calculator.spec.ts` chooses live data on a phone, each profile
  in turn.
- The room held for a series (`.chart-room`) stays on the series that replaces
  the placeholder, and is what a long source record takes on the hosted site,
  measured there: the stand-in data's record is shorter (no line for the site's
  daily copy, a shorter notice), so a room fitted to it was 190 pixels short on
  staging. `explorer.spec.ts` holds space to spare locally. Measure a change to
  how a source record is shown on staging, not only here.
- A source record reads as words: a data warning's sentence with its code after
  it, a retrieval time to the minute (`results.ts retrievedText`); the JSON
  holds the code and the source's own timestamp.
- The harness chooses a select's option with `support.ts choose` (a key press
  first), so a visitor's own choice is not scored as a layout shift, and takes a
  picture only once the page has stopped scrolling (`support.ts settled`): a
  control given focus is scrolled into view smoothly, and a picture on the way
  showed the unpainted part of a phone's screen as a blank strip.
- An evaluator is an Agent subagent on another model than the implementer's, given
  the protocol's prompt word for word and, after it, working notes that change no
  rule (where to run `visit`, which run folder, to skip the session-start routine
  and read no memory, handoff or source file); `docs/design/rounds/round-1.md`
  records them. It is shown the previous round's list only after it has returned
  its scores, through `SendMessage`.
- A round on a deployed site runs the harness there first and reads its records
  before any evaluator starts: latency and a real record's length show only
  there (`docs/design/rounds/confirmation.md`). An evaluator that could not see
  its screenshots is not counted, whatever it returns, and nothing works around
  what kept it from seeing them: that is the maintainer's to lift. Since
  2026-11-18 the maintainer's machine lets an agent read the pictures under
  `web/dogfood-out/` and `web/tests/visual/baselines/`, and no others: read one,
  in a throwaway subagent too, before a round's evaluators start.
- A picture is looked at, not only measured (the confirmation round): #363's
  two-line formulas passed every measurement of width and stood misaligned in
  14 model pages' pictures until the first look. A change to how a page is drawn
  ends with its picture, by whoever made it.
- A series' page says the dates it drew (`explorer.ts readSummary`), and says so
  when the start asked for is earlier than anything held by more than a period;
  its status line holds room for three lines on a phone. A deployed copy's
  history is held by `tests/staging/explorer.spec.ts`: the local build's
  stand-in data cannot show a copy cut short.
- The loop stopped at round 3 (`docs/design/rounds/summary.md`: medians 5.75,
  7.00, 7.50 and 7.38; no High since round 2). Step 20's round is held to round
  3's. What returned each round and belongs to the models is issues #350 and
  #351; what was disputed each time is listed in the summary, with its reason.

From Phase 7 Step 2, which measured the released site before its redesign
(`docs/design/phase07-baseline.md`; the round is
`docs/design/rounds/phase07-baseline.md`: median 7.38 on the tasks every round
asks, which Step 17 is held to, and 6.63 on the Phase 7 tasks):

- `docs/design/phase07-findings.md` is the ledger of the website review's 36
  findings and the ten inherited issues, each with its issue, its owning step,
  the review's check and what was measured on 1.0.0. A website step fills the
  Status of the rows it owns (`Closed`, `No longer applies` or `Decided`, as
  the ledger's first section says), and a website finding a later step owns
  joins it as a `B` row with its own issue. A capture is named there, never
  committed.
- The harness captures five widths (320, 390, 412, 820 and 1440), and
  `web/tests/e2e/pages.spec.ts` checks sideways scrolling at 320, 390 and 412
  on the sample pages. `reflow.spec.ts` (Step 5) opens every page at 320 with its
  scrollbar drawn, and the sample at 400% zoom with its islands loaded.
- `node tests/dogfood/baseline.ts` (in `web/`, with `DOGFOOD_BASE_URL` for a
  deployed copy) repeats the review's measurements and writes them, with first
  screens, under the run's `baseline/` folder: use it to show that a row's
  figure has moved.
- No picture or text the harness writes holds a mail address: `support.ts`
  masks a paragraph that has one in every picture (`personal`) and replaces it
  in every text (`redact`), and `visit.ts` does the same.
- A picture reaches an agent only under about half a megabyte and 2,000 pixels
  a side (2026-12-23: 489 KB was read and 567 KB was not; 1,934 pixels and not
  2,247). The teardown draws a contact sheet over 450 KB once for each theme
  and lists any other picture too large in `index.md`; read a page's tiles,
  never its `.full.png`.
- An evaluator does its Phase 7 task after its first scores are in and scores
  the eight dimensions a second time; the round's median is still the first
  set's, and a record gives both. Its brief is a file under the run's
  `prompts/`: the protocol's prompt word for word, then the working notes.
  `visit.ts` takes `{"back": true}` for the browser's Back button and chooses
  a select's option by its words or by how they begin.

From Phase 7 Step 7, which built the design system ADR-0015 decides (decisions 1, 3,
9 and 11; findings 31 and 33 and the baseline's B2; issues #359 and #409):

- **The kit.** A page is composed from `web/src/styles/kit.css` and
  `web/src/components/ui/`, each part written once from the tokens: `control` on
  a field (an input, a select, a text box); `choice` on the label of a checkbox or
  a radio button, which is a native input inside it; `buttonVariants()` on a button
  or a link that acts as one; `tab` on one of a row of choices that show one thing
  at a time; `panel` round a tool (`--surface-panel`) and `answer` round what a run
  or an example gives (`--surface-answer`); `pill` on a short status; `callout`
  (with `data-tone`: `problem`, `done` or `stale`) on a message set apart;
  `skip-link`; and `code-box`, with `code-box-tall` for a snippet. A page never
  writes a control's edge, height, ring or colour of its own.
  `tests/unit/kit.test.ts` fails on a one-off class anywhere under `src/`: a
  colour, type size, radius, shadow or ring in brackets, a palette colour, a
  `dark:` variant, a token at part strength (`bg-muted/40`), and, outside `ui/`,
  `border-input`, a ring or `outline-none`. Brackets that place things (a grid's
  columns, a width) are layout and stay. It fails too on a colour written in
  `kit.css` or outside `global.css`'s `:root` blocks.
- **Type steps.** Four, each a utility in `tokens.css` that sets its size, weight
  and figures together: `type-label` (the words beside a control or over a
  group), `type-value` (what a field holds or a run gives, in lining figures of
  one width, at 16 pixels so a phone does not zoom in on a field), `type-answer`
  (the figure a page exists to give) and `type-id` (the name the API takes, in the
  code face, beside its words and never in their place). What a field means and
  how to fill it are long text: `note`. Never write a size and a weight for one of
  these at the call site. The names start `type-`, not `text-`: the class merger
  (`cn`) reads an unknown `text-…` as a colour and drops the colour beside it.
- **The form is the kit's.** The calculator's field, input, checkbox, description,
  help and one-of frame are its own templates (`FieldTemplate.tsx`,
  `InputTemplate.tsx`, `CheckboxWidget.tsx`, `FieldText.tsx`), beside the select,
  list, fields and error templates it already had; the form theme supplies the
  form and nothing a visitor sees. To change how a theme part looks, replace its
  template; never restyle it by class or by a rule on `data-slot`.
- **Density.** `--space-block` (between a page's sections), `--space-row` (between
  the rows of one block) and `--space-inline` (between things side by side, and a
  box's padding) are set by each `[data-layout]` rule in `global.css`, which sets
  nothing else; `mt-layout-block`, `gap-layout-row`, `p-layout-inline` and the
  like name them. A component reads the names and never asks which layout it is
  in: nothing under `src/` but `Base.astro` and `layouts.ts` names `data-layout`
  (`tokens.test.ts`).
- **A spacing key in `tokens.css` is never a word a display class ends in**
  (`block`, `flex`, `grid`, `table`): Tailwind reads `inline-<key>` as a width
  and `block-<key>` as a height, so the key `block` made every `inline-block`
  three rem wide, and the pills on `/sources/` broke after each word. No local look had opened that page at that width; the
  runner's baselines showed it. `tokens.test.ts` refuses such a key, and
  `site.test.ts` fails on a display class that sets anything but `display` in
  the built stylesheets. Look at every baseline the runner draws, not at a
  sample of them.
- **Targets and focus.** A primary control (ADR-0015 decision 9's list) is at
  least `--target-primary`, 44 CSS pixels, each way, and is drawn at that size: a
  compact layout sets controls closer together, never smaller. Every other target
  is `--target-min`, 24, or has WCAG 2.2's room round it; a link in a sentence is
  exempt. A header link's hover and current marks are drawn inside its 44-pixel
  box (`background-clip`). The one focus indicator is the page's `:focus-visible`
  outline, two pixels of `--ring`, which `tokens.test.ts` holds to 3:1 on every
  surface. `tests/e2e/targets.spec.ts` measures every target on the sample pages
  at 1440, 390 and 320 pixels with the islands loaded, each focus ring in both
  themes, Escape and focus return on every popover and on the search list, the
  skip link, and that every field is a `control` and every checkbox and radio
  button sits in a `choice`. A new kind of control joins its `PRIMARY`.
- **Menus.** A menu is the platform's popover: a `<button popovertarget>` and an
  element with `popover`, so Escape and a press outside close it and focus
  returns, with no script. Its open look is written under `:popover-open` alone,
  placed on the page under the header's row (`position: absolute`), so a browser
  that does not know `popover` shows its links in the page. A rule that names
  `:popover-open` stands alone: a browser drops a whole rule for one selector it
  does not know.
- **Code** is drawn as the characters written: `code`, `kbd`, `samp`, `pre`,
  `.code-box`, `.font-mono` and `type-id` turn ligatures off by the variant and by
  the features, because a feature setting outranks the variant and the body asks
  for `liga` (`targets.spec.ts` reads both; issue #565).
- **The trail is one line** at every width and in every font (`.breadcrumb`):
  where it does not fit, the page's own crumb, the last, is cut short with an
  ellipsis, and under 360 pixels the trail starts at its second crumb. Only the
  last crumb may shrink: a crumb asked to give up a hundredth of a pixel, its
  share when all may shrink, loses its last letters to an ellipsis on a Linux
  desktop ("Mod…"), which only the runner's baselines showed.
  A row near the top of a page that wraps in one face and not in the other moves
  the whole page when the font arrives (issue #409): hold its room, or keep it to
  one line. `late-fonts.spec.ts` holds the trail's height before and after, on
  the phone Lighthouse measures on (412 pixels wide at a density of 1.75).
- **No width in `ch`.** `ch` is the width of the zero of whichever font is drawn,
  and the fallback faces' zero is 13% wider than Literata's (their figures are
  not scaled as their letters are): a box sized in `ch` changes width when the
  font arrives, and everything it holds is set again. The reading measure is 68
  of Literata's figures written in rem (`--measure-reading`, `max-w-reading`,
  `.measure`), and `tokens.test.ts` fails on a `ch` length in a stylesheet or a
  class. That measure, not the faces' fit, was most of issue #359.
- **Late fonts are measured where they are read.** `node
  scripts/late-font-probe.ts` (in `web/`, after a build; it serves `dist/`
  itself) holds every font file back and prints, for each page, browser and
  device profile, the browser's own layout shift and the same quantity worked
  out from the elements' places, which is the only figure WebKit has. The
  workflow `late-fonts.yml` runs it on Linux (as the runner sets text, in
  proportion, and with Android's serif in place of the runner's) and on macOS;
  dispatch it after a change to the fonts or their fallback faces, and record
  what it prints in `docs/design/direction.md` under "Late fonts". The gate is
  still `late-fonts.spec.ts`, now at 390, 412 (Lighthouse's phone), 820 and 1440
  pixels. What is left is one paragraph at a time: a face matches a paragraph's
  width, not each word's, so one that ends within a word of its line's edge can
  break at another word, and the browser scores the word's move across the page
  (0.11 to 0.13 measured). The spec's `REMAINDER` names each page where that
  was measured, with issue #359; nothing joins it without a figure and the
  issue, and its limit is never raised.
- **`formRoom` is refitted by a fit, not by hand.** `calculator.ts roomParts`
  counts a form's parts; `node scripts/form-room.ts --json FILE` measures every
  model's card; `ROOM`'s numbers are the least-squares fit of the second on the
  first, and `CODE_FRAME` is measured. Step 7 refitted both when the form became
  the kit's.
