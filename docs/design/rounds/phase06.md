# Phase 6's round, on staging and the local app

The dogfooding round Phase 6 Step 18 ran on 2026-12-31, under the protocol in
[dogfooding.md](../dogfooding.md), before the release of `1.1.0`. The step holds
it to two rules: no open Blocker or High, and a median no lower than the last
recorded round's, 7.38.

**The median is 7.50**, on the tasks every round asks. It found no Blocker and
three High findings on those tasks, all fixed in [#623](https://github.com/pyeconomics-dev/pyeconomics/pull/623), one of
them a wrong number. The Phase 7 tasks' second set has a median of **7.13**
(the baseline round's was 6.63), with three High findings the redesign already
owns.

- **Site:** `https://staging.pyeconomics.dev` at `8c66445`, `main`'s head,
  serving `1.1.0.dev1`, behind Access. The redesign's design system (#597) is not
  in it: it merges after the release. The developer's task 5 ran in the local app,
  built from the same code, with a stand-in keyring and stand-in data.
- **Harness:** both runs together, 15 and 16 minutes. Staging: 180 page captures
  and 58 task states, one capture taken again alone after it timed out. The local
  app: 190 captures and 58 task states; its `library-only` state failed at all
  four sizes, a fault of the harness's own (the app serves every source, so the
  notice the state waits for is not there), fixed in [#623](https://github.com/pyeconomics-dev/pyeconomics/pull/623).
- **Their records, read before any evaluator started:** no console error, no
  policy violation, no sideways scroll at any width, and no stray scroll box. The
  worst shifts on staging were 0.313 on the regression model's page (0.013 when
  taken again alone) and 0.226 on the filtered list (B1). In the local app
  `/settings/` moves 0.433 at 1440 and 0.394 at 820 when its keys arrive.
- **Pictures:** one was read and seen in the main session and one by a throwaway
  subagent on the evaluators' model, before the evaluators started.
- **Evaluators:** five fresh subagents on Claude Sonnet 5.6 (the implementer was
  Claude Opus 5.6), one per persona. Earlier rounds' were Sonnet 5.5, so a small
  move in a score may be the evaluator's. Each read its brief from a file: the
  protocol's prompt word for word, then working notes that change no rule.
- **The protocol's passes, in its order:** the persona's own tasks and scores; its
  Phase 7 task and a second set of scores; P1's task 6; then the baseline round's
  list.

## Scores

The tasks every round has asked, with the developer's local-app task for the first
time:

| Dimension | P1 candidate | P2 developer | P3 student | P4 first visit | P5 phone | Median | Phase 7 baseline |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D1 First impression and identity | 8 | 8 | 8 | 8 | 8 | **8** | 8 |
| D2 Hierarchy and layout | 7 | 8 | 7 | 7 | 7 | **7** | 7 |
| D3 Typography and formulas | 8 | 8 | 8 | 8 | 8 | **8** | 8 |
| D4 Colour, contrast and theming | 8 | 8 | 8 | 8 | 8 | **8** | 7 |
| D5 Interaction, feedback and motion | 7 | 7 | 7 | 7 | 7 | **7** | 7 |
| D6 Navigation and findability | 8 | 7 | 8 | 8 | 8 | **8** | 7 |
| D7 Content and microcopy | 7 | 7 | 6 | 6 | 6 | **6** | 7 |
| D8 Trust and polish | 8 | 7 | 7 | 7 | 8 | **7** | 8 |
| **Mean** | 7.63 | 7.50 | 7.38 | 7.38 | 7.50 | **7.50** | 7.38 |

The Phase 7 tasks, scored a second time for the pages each used:

| Dimension | P1 candidate | P2 developer | P3 student | P4 first visit | P5 phone | Median | Phase 7 baseline |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D1 First impression and identity | 8 | 8 | 8 | 8 | 8 | **8** | 8 |
| D2 Hierarchy and layout | 7 | 8 | 7 | 7 | 7 | **7** | 7 |
| D3 Typography and formulas | 8 | 8 | 8 | 8 | 8 | **8** | 8 |
| D4 Colour, contrast and theming | 8 | 8 | 8 | 8 | 8 | **8** | 7 |
| D5 Interaction, feedback and motion | 6 | 8 | 7 | 6 | 8 | **7** | 6 |
| D6 Navigation and findability | 5 | 8 | 6 | 7 | 7 | **7** | 6 |
| D7 Content and microcopy | 6 | 7 | 6 | 6 | 7 | **6** | 7 |
| D8 Trust and polish | 8 | 8 | 7 | 7 | 8 | **8** | 6 |
| **Mean** | 7.00 | 7.88 | 7.13 | 7.13 | 7.63 | **7.13** | 6.63 |

Words (D7) are the one dimension under 7 in both sets: internal terms, raw
decimals and counts that disagree, which are [#375](https://github.com/pyeconomics-dev/pyeconomics/issues/375) and [#377](https://github.com/pyeconomics-dev/pyeconomics/issues/377).

## Tasks

| Persona | Task 1 | Task 2 | Task 3 | Task 4 | Task 5 | The Phase 7 task |
| --- | --- | --- | --- | --- | --- | --- |
| P1 CFA® Program candidate | pass | pass | pass | pass | | hard: the question finds nothing; keywords reach Bond convexity, whose example answers it |
| P2 Python developer | pass | pass | pass | pass | pass: a FRED key stored, shown as set and deleted in the local app, plans and caching found | pass: the list was still narrowed after Back |
| P3 economics student | pass | pass | pass | pass | | hard: the long series is under "Equity markets", and its page gives no first date |
| P4 first-time visitor | pass | pass | pass | pass | | hard: a payment changed to 750 on the home page was 500 again on the model's calculator |
| P5 phone visitor | pass | pass | pass | pass | pass | pass: the page says the answer is for the earlier inputs, and the way back works |

All 22 tasks passed (the baseline round: 19 of 21). Of the five Phase 7 tasks, two
passed and three were hard (one, three and one failed then). P1's task 6 passed:
nine of Level I's ten topic areas have models, and the page says so.

## A wrong number behind a High finding

"Observations to 2036-12-31" was not only a bad label. With no date, a binding
that reads one period took its series' last observation, and the Congressional
Budget Office projects its natural rate of unemployment ten years ahead. So a live
run of `macro.policy_rule` set today's unemployment against the rate for 2036. On
the data of 2026-12-30 the balanced-approach rule gave 5.54% where it is 5.99%.
`1.0.0a2` to `1.0.0` do the same. [#623](https://github.com/pyeconomics-dev/pyeconomics/pull/623) reads the period of the day the data
was read, and `docs/errata.md` says who is affected.

## Findings

The evaluators returned 6 High, 29 Medium and 35 Low findings: 3, 18 and 23 from the
first pass, 3, 11 and 10 from the Phase 7 tasks, and 2 Low from task 6. Merged by page
and cause they are 6 High, 23 Medium and 19 Low. A number is a row of
[the findings ledger](../phase07-findings.md), and a step without a phase is Phase 7's.

### Blocker

None.

### High

| # | Finding | Personas | Destination |
| --- | --- | --- | --- |
| H1 | A live run of the policy rule shows none of the values it read, only its sources' codes and dates | P3 | Fixed in [#623](https://github.com/pyeconomics-dev/pyeconomics/pull/623) ([#374](https://github.com/pyeconomics-dev/pyeconomics/issues/374)) |
| H2 | The same result says it read observations to 2036-12-31, and nothing calls that a projection | P3 | Fixed in [#623](https://github.com/pyeconomics-dev/pyeconomics/pull/623) ([#374](https://github.com/pyeconomics-dev/pyeconomics/issues/374)); the date was a wrong read, below |
| H3 | A search says "Type to search" for seconds, with the words already in the box | P2 (P1 and P5 as Medium) | Fixed in [#623](https://github.com/pyeconomics-dev/pyeconomics/pull/623) ([#371](https://github.com/pyeconomics-dev/pyeconomics/issues/371)) |
| H4 | Phase 7 task: a question in plain words finds nothing, with no suggestion | P1 (P1 and P2 as Medium in the first pass) | 07 ([#542](https://github.com/pyeconomics-dev/pyeconomics/issues/542)), Phase 7 Step 12 |
| H5 | Phase 7 task: a number changed on the home page is the example's again on the model's calculator | P4 (P2 as Low) | 02 and 18 ([#538](https://github.com/pyeconomics-dev/pyeconomics/issues/538)), Phase 7 Steps 11 and 13 |
| H6 | Phase 7 task: the one price index over a century long is filed under "Equity markets" | P3 | B3 ([#566](https://github.com/pyeconomics-dev/pyeconomics/issues/566)), Phase 7 Step 12 |

H4 to H6 came from the Phase 7 tasks. The baseline round found H4 and H5 as its own
High findings and H6 as Medium, and the redesign's steps were written for them:
ADR-0015 decision 4 settles what the home page hands to a calculator, for one.
The maintainer decided that they do not hold this release: each stays with the
Phase 7 step named here.

### Medium

| # | Finding | Personas | Destination |
| --- | --- | --- | --- |
| M1 | The first calculator opens on a long monthly decimal under "8% a year" | P4 P5 | 13 ([#377](https://github.com/pyeconomics-dev/pyeconomics/issues/377)), Step 13 |
| M2 | The optional "Periods" repeats its name in nested boxes and says "omitted (null)"; a checkbox reads only "Due" | P4 P5 | 14 and 16 ([#545](https://github.com/pyeconomics-dev/pyeconomics/issues/545), [#547](https://github.com/pyeconomics-dev/pyeconomics/issues/547)), Step 13 |
| M3 | "See a model's evidence" and "citations and tests" lead to a section that shows a status and no tests | P4 | [#375](https://github.com/pyeconomics-dev/pyeconomics/issues/375), Step 13 |
| M4 | The home page says of all 173 series "Chart them, and download them"; this site serves 104 | P4 (P3 as Low) | 30 ([#375](https://github.com/pyeconomics-dev/pyeconomics/issues/375)), Step 14 |
| M5 | After "Try a model" Run is off the screen, and at 1440 the form is one column beside an empty half | P4 | 01 ([#537](https://github.com/pyeconomics-dev/pyeconomics/issues/537)), Step 11 |
| M6 | Raw codes in a live result: `revised_data`, `served_from_snapshot`, "hosted-safe" | P3 | 27 ([#374](https://github.com/pyeconomics-dev/pyeconomics/issues/374)), Step 14 |
| M7 | On a phone "Run the calculator" lands on a notice that fills the screen | P3 | 17 ([#548](https://github.com/pyeconomics-dev/pyeconomics/issues/548)), Step 13 |
| M8 | A gap in the unemployment rate's line, late in 2025, is not explained | P3 | [#374](https://github.com/pyeconomics-dev/pyeconomics/issues/374), Step 14 |
| M9 | Two formula rows are wider than a 320 px window and scroll in their box | P5 | [#372](https://github.com/pyeconomics-dev/pyeconomics/issues/372), Step 7; a formula may scroll in its own box (ADR-0015 decision 9) |
| M10 | "Loading the calculator" stands for over three seconds after the jump to it | P1 (P3 as Low) | 17 ([#548](https://github.com/pyeconomics-dev/pyeconomics/issues/548)), Step 13 |
| M11 | Units read "money", "date" and "count" | P1 (P4 P5 as Low) | 21 ([#552](https://github.com/pyeconomics-dev/pyeconomics/issues/552)), Step 13 |
| M12 | A filtered address shows all 50 models first (a shift of 0.226) | P1 (P2 as Low) | B1 ([#564](https://github.com/pyeconomics-dev/pyeconomics/issues/564)), Step 12 |
| M13 | Local app: usage tracking reads "Off (default)" beside "Usage today 0 / 20 calls" | P2 | [#625](https://github.com/pyeconomics-dev/pyeconomics/issues/625) |
| M14 | The "Cost class" filter reads like a price, and the list does not say what its choices mean | P2 (P1 P5 as Low) | 11 ([#375](https://github.com/pyeconomics-dev/pyeconomics/issues/375)), Step 12 |
| M15 | The duration page never gives the price fall for a one-point rise | P1 | B4 ([#567](https://github.com/pyeconomics-dev/pyeconomics/issues/567)), Step 15 |
| M16 | Choosing convexity's price-change estimate leaves its yield change empty, so Run is refused | P1 | 15 ([#546](https://github.com/pyeconomics-dev/pyeconomics/issues/546)), Step 13 |
| M17 | Convexity's estimated change has no percent beside an actual change that has one | P1 | B5 ([#568](https://github.com/pyeconomics-dev/pyeconomics/issues/568)), the model's own |
| M18 | A series not served here gives no first date | P3 | 26 ([#556](https://github.com/pyeconomics-dev/pyeconomics/issues/556)), Step 14 |
| M19 | Its page does not name the source whose terms keep it local, say whether a key is needed, or put the install before the command | P3 | 26 ([#556](https://github.com/pyeconomics-dev/pyeconomics/issues/556)), Step 14 |
| M20 | Its command is cut at a phone's width and has no copy control | P3 | 26 ([#556](https://github.com/pyeconomics-dev/pyeconomics/issues/556)) and [#376](https://github.com/pyeconomics-dev/pyeconomics/issues/376), Step 14 |
| M21 | Back to the home page loses the changed number and its answer | P4 | 02 ([#538](https://github.com/pyeconomics-dev/pyeconomics/issues/538)), Step 11 |
| M22 | The way from the home calculator to the full one is a link away from the result, to the top of the page | P4 | 02 ([#538](https://github.com/pyeconomics-dev/pyeconomics/issues/538)), Step 11 |
| M23 | On a phone, the notice that a result is out of date is several screens below the edited field | P5 | 17 ([#548](https://github.com/pyeconomics-dev/pyeconomics/issues/548)), Step 13 |

### Low

| # | Finding | Personas | Destination |
| --- | --- | --- | --- |
| L1 | Search results: a stray middle dot, and one excerpt repeated for many domains | P2 P5 | 08 ([#371](https://github.com/pyeconomics-dev/pyeconomics/issues/371)), Step 12 |
| L2 | Nested boxes and long bounds make a long scroll to Run | P5 | 16 ([#547](https://github.com/pyeconomics-dev/pyeconomics/issues/547)), Step 13 |
| L3 | A CSV download is not confirmed near its button | P3 | 29 ([#374](https://github.com/pyeconomics-dev/pyeconomics/issues/374)), Step 14 |
| L4 | A series page gives its source's notice three times, under two headings called "Sources" | P3 | [#374](https://github.com/pyeconomics-dev/pyeconomics/issues/374), Step 14 |
| L5 | An answer leads with ten digits, with no separators | P3 P4 | 21 ([#552](https://github.com/pyeconomics-dev/pyeconomics/issues/552)), Step 13 |
| L6 | Empty domains look like any other; what is to come reads "Phase 7" | P1 P4 | 05 ([#371](https://github.com/pyeconomics-dev/pyeconomics/issues/371)), Step 9 |
| L7 | The page behind "Get an email when 1.1 ships" does not name 1.1, and nothing says 1.0 is out | P4 | 34 ([#561](https://github.com/pyeconomics-dev/pyeconomics/issues/561)) and [#375](https://github.com/pyeconomics-dev/pyeconomics/issues/375), Step 9; the preview note goes at `1.1.0` |
| L8 | A date error's message under the form does not link to its fields | P1 | 24 ([#373](https://github.com/pyeconomics-dev/pyeconomics/issues/373)), Step 13; both fields are marked (`calculator.spec.ts`) |
| L9 | Variable tables stand between a formula and its calculator | P1 | 17 ([#548](https://github.com/pyeconomics-dev/pyeconomics/issues/548)), Step 13 |
| L10 | Text set in the header's box before it wakes was lost on Enter | P1 | [#371](https://github.com/pyeconomics-dev/pyeconomics/issues/371), Step 12; typed text is kept (`hydration.spec.ts`) |
| L11 | Local app: "Clear OS keyring entry" is offered with nothing stored, a delete asks nothing, and thirty cards have no index | P2 | [#625](https://github.com/pyeconomics-dev/pyeconomics/issues/625) |
| L12 | A long calculation's name is cut in its list, and a curl line runs off a phone's edge | P2 | [#372](https://github.com/pyeconomics-dev/pyeconomics/issues/372) and [#376](https://github.com/pyeconomics-dev/pyeconomics/issues/376), Step 13 |
| L13 | A limit in an error message has no separators, where the hint has them | P5 | [#373](https://github.com/pyeconomics-dev/pyeconomics/issues/373), Step 13 |
| L14 | Under a refused run the code panel still promises the same result | P5 | 18 ([#549](https://github.com/pyeconomics-dev/pyeconomics/issues/549)), Step 13 |
| L15 | A "Models" link drops the filters; seven filters come before a phone's first model; the Tag list keeps a hundred empty entries | P2 | 09 ([#372](https://github.com/pyeconomics-dev/pyeconomics/issues/372)), Step 12 |
| L16 | The CPI-U page gives neither its first month nor its base period until asked | P3 | [#374](https://github.com/pyeconomics-dev/pyeconomics/issues/374), Step 14 |
| L17 | Under "No results" the header's list offers "All results" | P1 | 07 ([#542](https://github.com/pyeconomics-dev/pyeconomics/issues/542)), Step 12 |
| L18 | Convexity's price-change formula comes last on its page | P1 | B4 ([#567](https://github.com/pyeconomics-dev/pyeconomics/issues/567)), Step 15 |
| L19 | The coverage page gives no total for each level | P1 | 12 ([#544](https://github.com/pyeconomics-dev/pyeconomics/issues/544)), Step 12 |

**New against earlier rounds.** The wrong read behind H2, H3's second fault (the
last words' "No results" given as the next words' answer), and the local app's
settings page, which no round had asked about: M13, L11 and the shift its records
show. The settings page's are in
[#625](https://github.com/pyeconomics-dev/pyeconomics/issues/625). Everything else has a row or an
issue already.

## The baseline round's list, checked after scoring

After both sets of scores, each evaluator was shown the baseline round's merged
list (H1 to H3, M1 to M17 and L1 to L24 there, 44 items) and said, item by item,
whether the site now has it. Of 220 judgments, 44 were "fixed", 174 "still there", 2
"not checked" and none "worse".

- **Fixed, by all five:** a result says when its inputs have changed (H3, L24), and a
  refused run no longer keeps the green line above it (M17); no page scrolls sideways
  at 320 (M1), nor do three text areas (L2); and the result comes into view (L15). They
  are Phase 7 Step 5's.
- **Fixed, by three or four:** a refused run says so once and marks its field (M3,
  four); what the newsletter will announce (M10, three).
- **Still there:** the 32 items not named here, by all five (M8 by four, one not
  having checked it). Nearly all are the redesign's own rows, which its later steps
  close.
- **Judged both ways:** M11, L3 and L6 fixed for two, and L21 for one.

## Cost

- **Harness:** 15 and 16 minutes, side by side, and 1.5 minutes for the captures
  taken again.
- **Evaluators:** 1,330,198 tokens for the five, every pass, as the agent tool
  reported them; the subagent that checked a picture could be seen, 63,677.

## Screenshots

The captures, the evaluators' visits, their briefs and a record of their scores,
outcomes and judgments are in the git-ignored `web/dogfood-out/phase06-staging/` and
`phase06-app/`. No picture is added here.
