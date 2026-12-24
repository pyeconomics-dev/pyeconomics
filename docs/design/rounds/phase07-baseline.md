# The baseline round for Phase 7, on production

The dogfooding round Phase 7 Step 2 ran on 2026-12-23, under the protocol in
[dogfooding.md](../dogfooding.md), on the released site before any of the
redesign: the figure the website's readiness round (Step 17) is held to. It is a
measurement, not a gate: it fixes nothing, and every finding goes to a row of
[the findings ledger](../phase07-findings.md).

**The baseline median is 7.38**, with no Blocker and no High on the tasks every
earlier round asked: the same median as round 3, the confirmation round and
[the production round](production.md). On the five tasks added for Phase 7, the
second set of scores has a median of **6.63**, and three of its findings are
High. All three are rows the website review already rates High.

- **Site:** production, `https://pyeconomics.dev`, serving pyeconomics `1.0.0`
  (commit `e6c4fed`), public since the launch, so the harness sent no Access
  token. Its data is real: the daily snapshot the hosted service reads. Phase
  6's later work is on `main` and not yet released.
- **Harness:** `npm run dogfood` against production, run `phase07-round`, 8.5
  minutes: 180 page captures (18 page types at 320, 390, 412, 820 and 1440 wide,
  in two themes) and 50 task states (the eight scripted tasks of earlier rounds
  and the five new ones). All 230 passed; two of the new tasks' scripts were
  changed after that run, and their 8 states drawn again.
- **Its records, read before any evaluator started:** no console error, no
  policy violation. Every one of the 36 page captures at 320 wide scrolls
  sideways, and none at any other width (finding 32). One page has a stray
  scroll box, at 320 only: three text areas of the risk-adjusted calculator.
  The worst layout shift was 0.226, on the new task that narrows the list of
  models, opens one and goes back, at 1440 in both themes (B1 in the ledger);
  the next were 0.055 (the model page with live data, 820 wide) and 0.024. The
  slowest largest paint was 1.6 s. The 404s are the not-found page type's own.
- **Pictures:** the first run's contact sheets held five first screens in two
  themes and 14 of the 18 were 550 to 680 KB, too heavy to reach a reader
  here. The harness now draws a sheet that heavy once for each theme (dated in
  the protocol's change log), and the sheets were drawn again: 46, none over
  448 KB. Before the evaluators started, four pictures of this run were read
  and seen in the main session (the home page's five light first screens, where
  the Menu button is cut at 320; the not-found page's ten; a result of the
  edit-after-run task on a phone; the filtered list after Back) and three by a
  throwaway subagent on the evaluators' model, which described each.
- **Evaluators:** five fresh subagents on Claude Sonnet 5.5 (the implementer was
  Claude Fable 5.2), one per persona. None had seen an earlier round, the
  review, the ledger or anything of the implementation. Each read its brief from
  a file in `web/dogfood-out/phase07-round/prompts/`: the protocol's prompt word
  for word, then working notes that change no rule (the site's address, the run
  name, where the pictures are and how large a picture can be read, the API's
  limits, and that a long number may reach it as a placeholder). Each did its
  tasks in Chromium through `tests/dogfood/visit.ts` and read the contact sheets.
- **One task was not asked.** The developer's task 5, the local app's key
  settings, is for the app build (the protocol's entry of 2026-12-21) and
  production has no such page. So 21 tasks were asked, as in every round before
  it.
- **Three passes, in the protocol's order.** First the persona's own tasks and
  its scores. Then its Phase 7 task and a second set of scores, which changes
  nothing in the first. Then, after both, the production round's merged list of
  25 items, to say which are fixed, still there or worse.

## Scores

The tasks every round has asked:

| Dimension | P1 candidate | P2 developer | P3 student | P4 first visit | P5 phone | Median | Production round |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D1 First impression and identity | 7 | 8 | 8 | 8 | 8 | **8** | 8 |
| D2 Hierarchy and layout | 7 | 7 | 7 | 8 | 7 | **7** | 7 |
| D3 Typography and formulas | 8 | 8 | 8 | 8 | 8 | **8** | 8 |
| D4 Colour, contrast and theming | 7 | 8 | 8 | 7 | 7 | **7** | 7 |
| D5 Interaction, feedback and motion | 7 | 7 | 7 | 7 | 7 | **7** | 7 |
| D6 Navigation and findability | 7 | 7 | 7 | 7 | 6 | **7** | 7 |
| D7 Content and microcopy | 7 | 7 | 7 | 7 | 7 | **7** | 7 |
| D8 Trust and polish | 7 | 7 | 8 | 8 | 8 | **8** | 8 |
| **Mean** | 7.13 | 7.38 | 7.50 | 7.50 | 7.25 | **7.38** | 7.38 |

The round's median is the median of the five means: **7.38**. Every dimension's
median equals the production round's.

The Phase 7 tasks, scored a second time for the pages each used:

| Dimension | P1 candidate | P2 developer | P3 student | P4 first visit | P5 phone | Median |
| --- | --- | --- | --- | --- | --- | --- |
| D1 First impression and identity | 7 | 8 | 8 | 8 | 7 | **8** |
| D2 Hierarchy and layout | 7 | 8 | 7 | 7 | 7 | **7** |
| D3 Typography and formulas | 7 | 8 | 8 | 8 | 7 | **8** |
| D4 Colour, contrast and theming | 7 | 8 | 8 | 7 | 7 | **7** |
| D5 Interaction, feedback and motion | 6 | 8 | 6 | 5 | 5 | **6** |
| D6 Navigation and findability | 5 | 8 | 6 | 6 | 7 | **6** |
| D7 Content and microcopy | 5 | 7 | 7 | 6 | 7 | **7** |
| D8 Trust and polish | 6 | 8 | 8 | 6 | 6 | **6** |
| **Mean** | 6.25 | 7.88 | 7.25 | 6.63 | 6.63 | **6.63** |

The second set's median is **6.63**, three quarters of a point under the first.
The look scores as before; what falls is what the new tasks ask of the site:
feedback after an edit, finding by a question, and trust in a number that is
still on the screen. The one evaluator whose task the site already serves, the
developer's filtered list kept after Back, scored it higher than the first set.

## Tasks

| Persona | Task 1 | Task 2 | Task 3 | Task 4 | Task 5 | The Phase 7 task |
| --- | --- | --- | --- | --- | --- | --- |
| P1 CFA® Program candidate | pass | pass | pass | pass | | hard: the question finds nothing; keywords reach Bond duration, which never says what a duration means for the price |
| P2 Python developer | pass | pass | pass | pass | not asked | pass: the list was still narrowed after Back |
| P3 economics student | pass | pass | pass | pass | | hard: the century-long series is filed under "Equity markets", and its page gives two commands without saying which draws a chart |
| P4 first-time visitor | pass | pass | pass | hard: nothing says 1.0 has shipped or what the newsletter will announce | | fail: a payment changed to 750 on the home page was 500 again on the model's calculator |
| P5 phone visitor | pass | pass | hard: the header's search icon opens a box without focus, and what was typed first was lost | pass | pass | hard: nothing says the result is for the old numbers; the way back to a correct answer works |

Of the 21 tasks every round asks, 19 passed, 2 were hard and none failed
(production round: 18, 3, 0). The candidate's pricing task, hard in the
production round, passed: the duration page's related models now name bond
pricing. Of the five Phase 7 tasks, 1 passed, 3 were hard and 1 failed, the
first task any round has recorded as failed.

## Findings

The evaluators returned 3 High, 20 Medium and 30 Low findings and no Blocker:
13 Medium and 22 Low from the first pass, and 3 High, 7 Medium and 8 Low from
the Phase 7 tasks. Merged by page and cause they are 3 High, 17 Medium and 24
Low. Nothing was fixed in this step. Each finding's destination is a row of the
ledger: a number is one of the review's 36 findings, `B` a row the baseline
added, and an issue alone an inherited issue's own item.

### Blocker

None.

### High

All three came from the Phase 7 tasks.

| # | Finding | Personas | Destination |
| --- | --- | --- | --- |
| H1 | A question in plain words ("how much does a bond's price fall when yields rise one point") answers "No results", in the header's list and on the search page, with no suggestion | P1 | 07 (#542), Step 12 |
| H2 | A payment changed on the home page is discarded on the model's full calculator, without a word | P4 | 02 (#538) and 18 (#549), Steps 11 and 13 |
| H3 | After an edit the earlier result still looks current: the green "The run finished", the "Done" line and every value stay as they were | P5 | 19 (#550), Step 5 |

### Medium

| # | Finding | Personas | Destination |
| --- | --- | --- | --- |
| M1 | At 320 wide every page scrolls sideways and the Menu button is cut at the window's edge | P2 P3 P4 P5 (P1 as Low) | 32 (#559), Step 5 |
| M2 | The header's search icon opens `/search/` with the box unfocused | P5 | #371, Step 12 |
| M3 | A refused run says "The run failed" twice and marks no field | P1 | 24 (#373), Step 13 |
| M4 | The list under a model's formulas prints a field's code name after each meaning | P1 | #375, Step 13 |
| M5 | Five formulas share one panel and one list of symbols | P1 | 17 (#548), Steps 13 and 15; disputed in rounds 2 and 3 and the confirmation round, because a card gives a list with no groups to lay out |
| M6 | The code's tabs are in neither "On this page" nor the header | P2 | 18 (#549) and #376, Step 13 |
| M7 | A download says it is ready far from the button pressed | P3 | 29 (#374), Step 14 |
| M8 | A live result reads "observations to 2036-12-31", shows a warning's code and not the values it read | P3 | 27 (#374), Step 14 |
| M9 | On a phone "Run the calculator" lands on a tall notice, with the form below it | P3 | 17 (#548), Step 13 |
| M10 | Nothing says 1.0 has shipped or what the newsletter will announce | P4 | 34 (#561) and #375, Step 9 |
| M11 | Keywords for the question list Bond duration and About, not Bond convexity, whose example answers it | P1 | 08 (#371) and 12 (#544), Step 12 |
| M12 | The duration page never says what a duration of 4.4 years means for the price | P1 | B4 (#567), Step 15 |
| M13 | The century-long consumer price index is listed under "Equity markets" | P3 | B3 (#566), Step 12 |
| M14 | The page of a series not served here gives two commands and does not say which draws a chart or that the package must be installed; its reason names no source | P3 | 26 (#556), Steps 5 and 14 |
| M15 | That page's command has no copy control and is cut at a phone's width | P3 | 26 (#556) and #376, Step 14 |
| M16 | No action opens the home page's example in the full calculator; the link lands at the top of the model's page | P4 | 02 (#538), Step 11 |
| M17 | A refused run leaves the green "The run finished" on the screen under the error | P5 | 19 (#550), Step 5 |

### Low

| # | Finding | Personas | Destination |
| --- | --- | --- | --- |
| L1 | A question typed into the search gets no hint of what to try | P1 P2 P5 | 07 (#542), Step 12 |
| L2 | Three text areas scroll in their own boxes at 320 with no maximum height | P4 P5 | 32 (#559), Step 5 |
| L3 | A price's unit reads "money", with no "per 100 of face value" beside the result | P1 | 21 (#552), Step 13; disputed in every round before, now the review's finding |
| L4 | Bond pricing is on another page, the fourth of the duration page's related models | P1 | 12 (#544), Step 12 |
| L5 | A here-document's `<<` is drawn as one glyph in the curl and command-line snippets | P2 | B2 (#565), Step 7 |
| L6 | The install line is small and grey; the MCP tab does not name the model's own tool | P2 | 35 and #376, Steps 13 and 16 |
| L7 | "Loading the calculator…" stands over empty bars | P2 P4 | As round 3's L2: the bars hold the form's room; 17 (#548), Step 13 |
| L8 | The live-data notice lists profile codes | P3 | 27 (#374), Step 14 |
| L9 | `/sources/` gives no reason for "no copy kept yet" and does not explain "library-only" | P3 | 30 (#375), Step 14 |
| L10 | A gap in the unemployment rate's chart, late in 2025, is not explained | P3 | #374, Step 14 |
| L11 | The citation is in no named style | P3 | #374, Step 14 |
| L12 | The header has no link to About | P4 | 04 (#540) and #372, Step 9 |
| L13 | The answer is not set apart, and a wall of hashes follows it | P4 | 21 (#552) and 22 (#553), Step 13 |
| L14 | The Rate field opens on a raw decimal; a select's text is cut off on a phone | P4 P5 | 13 (#377) and #372, Step 13 |
| L15 | The result lands far below the form, with nothing to say so | P5 | 01 (#537) and 22 (#553), Steps 11 and 13 |
| L16 | Formula subscripts are small on a phone | P5 | #372, Step 7 |
| L17 | The phone menu's panel is not a layer of its own and scrolls away with the header | P5 | 04 (#540) and 33 (#560), Step 9 |
| L18 | Convexity's estimated change is a bare decimal beside an actual change with its percent | P1 | B5 (#568), the model's own |
| L19 | The search box's placeholder says "models and data" and its name "models and pages" | P1 | #371, Step 12 |
| L20 | "Runs instantly" is a filter called "Cost class" | P2 | 11 (#375), Step 12 |
| L21 | A filter's option counts follow the other filters | P2 | 09 (#372), Step 12: noted, and no defect, because a count is what the choice would leave |
| L22 | A series that cannot be charted here gives no first date or base to judge it by | P3 | 26 (#556), Step 14 |
| L23 | No message while an impossible value is typed; the summary writes "Periods Per Year" where the field says "Periods per year" | P5 | 24 (#373), Step 13 |
| L24 | Nothing beside Run says a result is out of date | P5 | 19 (#550), Step 5 |

**What was checked before it was filed.** Five claims with no row in the
ledger were checked against the site's source or a picture, and each stood:
the one glyph for `<<` (seen in `visits/p2-phone/03-curl-390-light.png`; the
page turns ligatures on for all text and the code font's stack names a face
that has them), the search box's two wordings, the long-run index's topic (its
concept is declared in the markets module), the two units in the convexity
model, and the two spellings of a field's name (the summary line takes the
schema's own title). The gap in the unemployment chart (L10) was not checked
against the source.

**New against earlier rounds.** The ledger's B2 to B5 (L5, M13, M12 and L18
here), and H2, H3 and M14 to M17, which only the new tasks reach. Everything
else is an item an earlier round or the review found.

## The production round's list, checked after scoring

After both sets of scores, each evaluator was shown the production round's
merged list (M1 to M11 and L1 to L14 there, 25 items) and said, item by item,
whether the site now has it. Of 125 judgments, 29 were "fixed", 77 "still
there", 19 "not checked" and none "worse".

- **Fixed, by at least three:** the duration page's related models now include
  bond pricing (M1, all five); a result leads with its outputs and puts the
  hashes after them (M8, four); `/assistants/` says how to run a model that has
  no tool of its own (L5, four); "Preview" and "rc2" are gone (L11, all five);
  and the duration page's largest paint at 390 is 0.3 to 0.4 s where it was 2.6
  to 2.8 s (L13, all five, from the harness's index).
- **Still there, by all five:** a price's unit "money", ids beside names and
  rates as decimals (M2); About and the legal pages only in the footer (M9);
  the header's domain row as heavy as the main links (M10); the search icon's
  unfocused box (M11); the install line before the try-it area on a phone (L1);
  a manifest that does not say whether a hash holds across platforms (L6);
  profile codes in the live-data notice (L7); a series' chart below the first
  screen at 1440 × 900 (L9); ten digits on a phone (L12); and small subscripts
  (L14).
- **Still there, by three or four:** the curl snippet cut at a phone's edge
  (M4), the install line outside what Copy copies (L3), "Use it elsewhere" in
  narrow boxes (L4), one reason for every local-only source (L8) and the home
  calculator's result below the fold (L10).
- **Judged by too few to say:** M3, M6, M7 and L2, by two each. M5, the policy
  rule's calculator still loading when its heading is reached, was fixed for
  one and still there for two.

So 1.0.0 carries what that round said would go at the release (the preview
note and "rc2"), and the rest is where it was left: in issues #371 to #377 and
#408, which the ledger now assigns to the steps that close them.

## What Step 17 is held to

- The round's median, on the tasks every round asks: **7.38**, with no Blocker
  and no High. Step 17's median must be no lower.
- Beside it, the Phase 7 tasks: a second-set median of **6.63**, one pass,
  three hard and one fail, and three High findings (H1 to H3). They are the
  redesign's own measure: Step 17 asks the same five tasks of the pages built
  for them.

## Cost

- **Harness:** 8.5 minutes for 230 states on production, and the 8 drawn again.
- **Evaluators:** 1,025,162 tokens for the five, all three passes, as the agent
  tool reported them (first pass 2 to 10 minutes each, the Phase 7 task 1 to 15,
  the list 3 to 21); the subagent that checked a picture could be seen, 92,583.

## Screenshots

The harness's captures, the evaluators' visits, their briefs and a record of
their scores, outcomes and judgments (`evaluators/results.json`) are in the
git-ignored `web/dogfood-out/phase07-round/`; the evaluators' own JSON documents
are in the session that ran the round. No picture is added here, because the
round changed nothing on the site.
