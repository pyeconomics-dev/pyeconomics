# Phase 7 website review and acceptance checks

The [project roadmap](../roadmap/ROADMAP.md) assigns the website redesign
to §7.6. This review supplies the baseline for planning. The Phase 7 roadmap
will assign the work to steps and record their status.

## What visitors encountered

The 2026-12-20 review covered 22 routes on pyeconomics.dev 1.0.0 and six
additional Federal Reserve projection pages. It used Chromium, rendered
text, layout measurements and interaction checks. The review did not
include a user study or visual sign-off. Repeat the measurements on the
release used for the Phase 7 baseline and inspect the pages in both themes.

| Before running the example | Desktop (1440 × 900) | Phone (390 × 844) |
| --- | ---: | ---: |
| Height of the home page's Try section | 1,222 px | 1,737 px |
| Distance to Run from the top of the page | 1,913 px | 2,681 px |
| Distance to Where to start | 2,070 px | 2,834 px |
| Total height | 4,581 px | 7,615 px |

On desktop the introduction occupied 289 px beside the 1,222 px form.
On a phone the first model title on the catalog page started at 823 px.
The site offered 50 models and 171 series. These figures describe one
release and serve as comparison points. Derive counts from the current
registry and catalog in every build.

## How to use the findings

Keep the review numbers when mapping each row to its Phase 7 step, issue
and evidence. Priority describes the impact estimated in this review.
Apply the [visitor protocol](dogfooding.md) independently for scoring and
release severity. Reproduce implementation bugs and follow §5 triage.
For each row, record the check that passed, the evidence that the finding
no longer applies, or the decision and tracking issue for work that remains.
The release rule for Blocker and High findings still applies.

### Home and navigation

| ID | Priority | Finding | Check |
| --- | --- | --- | --- |
| 01 | High | The full calculator dominates Home. | Show one adjustable assumption and a solved example. On a 390 × 844 phone the answer and search are visible before scrolling. The full form opens on the model page. |
| 02 | High | The main action jumps to another introduction. | Give the action a specific name. Open the matching calculation with the chosen example and term intact. |
| 03 | Medium | Installation, audiences and a formula compete with the introduction. | Lead with one clear description. Count models and formulas separately and group installation with developer guidance. |
| 04 | High | Fifteen domains compete with primary navigation. | Reach Models, Data and search directly on desktop and phone. Keep all domain links available under Models. |
| 05 | Medium | Planned sections look available. | Identify empty sections before the click and retain their URLs, coverage links and a useful next choice. |
| 06 | Medium | Evidence and other tasks appear late. | Link evidence from the first example and offer tasks across domains before detailed code. |

### Discovery and coverage

| ID | Priority | Finding | Check |
| --- | --- | --- | --- |
| 07 | High | Searching for TVM finds nothing. | Find time value of money by acronym, name and ID. A mortgage query can suggest amortization with its limits explained. |
| 08 | Medium | Broad matches obscure the intended result. | Prefer exact titles, identify forecasts, show search progress and support filtering by result kind. Test bond duration and unemployment rate. |
| 09 | High | Seven filters precede the models. | At 390 × 844 show the first result before scrolling. Keep advanced filters, counts, reset and shareable filter state. |
| 10 | Medium | Repeated metadata makes the list hard to scan. | Use compact results with a task and availability. IDs remain searchable and details remain accessible. |
| 11 | Medium | Cost class sounds like a fee. | Explain run time and data requirements in plain language. Preserve the documented limits. |
| 12 | Medium | Syllabus mappings dominate Coverage. | Offer domain and syllabus views at the top. A visitor can move from bond duration to bond pricing. |

### Calculator and method

| ID | Priority | Finding | Check |
| --- | --- | --- | --- |
| 13 | High | The annual rate appears as a long monthly decimal. | State the period and rate convention. For the nominal 8% example show the conversion to a monthly rate and submit the full-precision decimal. |
| 14 | High | Leaving out the term silently changes the question. | Distinguish a finite stream from a perpetuity and show payment timing. Verify 20 years maps to 240 monthly payments. |
| 15 | Medium | Examples and calculations look interchangeable. | Explain what each selector changes, preserve edits when switching views and make resetting intentional. |
| 16 | Medium | Raw bounds and schema terms crowd the inputs. | Show units and accessible validation. Explain the rows and columns of an ordinary least squares example. |
| 17 | High | The calculator follows several screens of reference material. | Open a usable example directly. Check calculation, method, evidence and code links for time value, bonds, policy rules and regression. |
| 18 | Medium | Several code blocks use different assumptions. | Distinguish current inputs from the published example. Preserve values when moving between the example, method and calculator. |

### Results and recovery

| ID | Priority | Finding | Check |
| --- | --- | --- | --- |
| 19 | High | An earlier answer still looks current after an edit. | Run the monthly annuity, change 500 to 800, then enter an invalid payment. Invalidate the answer on edit and reject late responses for older inputs. |
| 20 | High | Export remains available for the previous run. | Prevent export as the current scenario until recalculation. Verify JSON and CSV against the displayed run, including a change of data profile. |
| 21 | Medium | An unformatted value obscures its meaning. | Lead with the answer, amount, period and unit. Use currency only when specified. Keep full precision available. |
| 22 | Medium | The manifest pushes actions below the result. | Present edit, copy and download alongside the answer. Keep warnings visible and the full manifest available. |
| 23 | Medium | A long list of formats hides common actions. | Make CSV and Excel easy to find. Retain every format and explain the reproducibility bundle. |
| 24 | Medium | Error help starts with developer diagnostics. | Put the repair first, identify the field, move focus to it and preserve inputs. Test scalar, list and server errors. |

### Data and sources

| ID | Priority | Finding | Check |
| --- | --- | --- | --- |
| 25 | High | Six parameterized series pass the chart filter. | Derive the filter, labels, counts and detail action from the same availability rule. Test every catalog entry in hosted and local modes. |
| 26 | High | Local instructions appear under a chart heading. | Show the right action for Python, local access or an online chart. Test long-run CPI and manual CAPE inputs. |
| 27 | Medium | Live data can mean a daily copy. | Distinguish observation, retrieval and forecast dates. Identify revisions and show which values a calculation used. |
| 28 | High | The data list buries usable entries. | Lead with search, access choices and useful results. Retain the full catalog and topic links. |
| 29 | Medium | The chart and download are far apart. | Group dates, units, chart and download. Give feedback near the action and preserve attribution, transforms and citations. |
| 30 | Medium | Different source counts lack context. | Explain the distinction between supported providers, providers represented in the catalog and providers served here. Link to full terms. |

### Presentation and access

| ID | Priority | Finding | Check |
| --- | --- | --- | --- |
| 31 | Medium | Controls and reference prose have similar visual weight. | Distinguish labels, long text, formulas, values and IDs. Check legibility, contrast and layout as fonts load in both themes. |
| 32 | High | At 320 px the mobile header extends beyond the page. | With scrollbars visible, check page reflow at 320 CSS px and 400% zoom. Confine necessary scrolling to wide content. |
| 33 | Medium | Small actions and the long menu slow repeat use. | Aim for 44 px touch controls. Verify visible focus, Escape and focus return, the skip link and reduced motion. |
| 34 | Medium | The footer alone takes 905 px on a phone. | Use a compact newsletter entry with full consent at sign-up. Keep required notices and grouped links reachable. |
| 35 | Medium | Developer setup begins deep in configuration. | Distinguish hosted and local setup. Offer copyable examples, prerequisites and a way to verify the first result. |
| 36 | Low | The Pro preview separates plans from benefits. | Make the comparison scannable. Preserve the disclosure, free offering, indicative prices and optional waitlist. |

## Inherited issues

The [Phase 5 handoff](../phase05-qa-findings.md) assigns the following
issues to Phase 7. Read each full issue when planning. Some cover more
than one finding or include checks outside this review.

| Issues | Work to carry forward | Related IDs |
| --- | --- | --- |
| [#359][359], [#409][409] | Late fonts, platform differences and the 412 px bond breadcrumb | 31–32 |
| [#371][371] | Search focus, status, ranking, excerpts and filters | 07–10 |
| [#372][372] | Navigation, form width, filter depth and code on phones | 01, 04, 09, 16–18, 32–34 |
| [#373][373] | Validation, recovery and result presentation | 16, 21–24 |
| [#374][374] | Series actions, projections, missing values and sources | 25–30 |
| [#375][375] | Terminology, count scope and claims about evidence | 03, 06, 11, 30, 34 |
| [#376][376] | Developer examples, setup and reproducibility | 18, 22–23, 35 |
| [#377][377] | Time value of money rate and example | 01, 13–14, 21 |
| [#408][408] | Production evaluation, related models, delayed forms and chart placement | 12, 17, 24, 29 |

## Verification before the first domain release

- Add tasks for new page types before evaluation. Keep the existing
  persona scores comparable. Test phone, tablet and desktop in both
  themes, including delayed scripts, delayed fonts and slow responses.
  Add 320 and 412 px regression cases to the existing width checks.
- Exercise discovery with 1,500 synthetic catalog entries in a test build.
  Test exact and alias searches, combined filters, result counts, empty
  states, reset and back navigation. Keep generated examples out of the
  published registry, sitemap and search index.
- Test one continuous path through each layout. Find a model, run and
  export it, then check its assumptions against the worked example.
  Change the yield on a five-year, 4% annual coupon bond from 5% to 4%
  on a coupon date. Verify the price moves from about 95.67 to 100 per
  100 of face value against the model. Check that a series chart and
  its export agree on dates, units and attribution.
- Apply the §5 release gates to each site release. Record evidence from
  staging and the local app before release, then repeat the key tasks
  against production and the released app. Keep the review numbers in
  the phase verification record so the results can be traced back here.

[359]: https://github.com/pyeconomics-dev/pyeconomics/issues/359
[371]: https://github.com/pyeconomics-dev/pyeconomics/issues/371
[372]: https://github.com/pyeconomics-dev/pyeconomics/issues/372
[373]: https://github.com/pyeconomics-dev/pyeconomics/issues/373
[374]: https://github.com/pyeconomics-dev/pyeconomics/issues/374
[375]: https://github.com/pyeconomics-dev/pyeconomics/issues/375
[376]: https://github.com/pyeconomics-dev/pyeconomics/issues/376
[377]: https://github.com/pyeconomics-dev/pyeconomics/issues/377
[408]: https://github.com/pyeconomics-dev/pyeconomics/issues/408
[409]: https://github.com/pyeconomics-dev/pyeconomics/issues/409
