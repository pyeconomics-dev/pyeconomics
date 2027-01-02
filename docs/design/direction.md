# The site's design direction

Chosen on 2026-11-15 in Phase 5 Step 17, from round 0's findings
([audit-round-0.md](audit-round-0.md)), by a panel of three fresh evaluators. The
maintainer sees the directions in the step's pull request and may overrule there;
their acceptance of the design is one question at Step 20's gate.

> **Amended 2026-12-25 (Phase 7 Step 3).** The Textbook direction stands: its
> typefaces, palette and surfaces do not change.
> [ADR-0015](../adr/0015-website-experience.md) builds on it with three page
> layouts (Library, Workbench and Field Guide) at three densities, more
> distinction between labels, values, answers and ids, two target sizes, and an
> order inside each page: a model's page now opens on its calculator rather than
> its formula. Where the layout described below differs, ADR-0015 holds.

## How it was chosen

Round 0 found a site that worked but read as a draft: a stock theme with no
identity (D1, median 5), grey everywhere (D4, 5), flat layouts that buried the
calculator (D2, 5), and formulas in each visitor's own math font. The three
directions below answer the same findings with the same content and layout skeleton
(a home page that shows the product working, model pages laid out around the
formula and the calculator, a one-row phone header), and differ in what a visitor
first feels: the typeface, the palette, the surfaces and the density. Each was built
as real pages on the local build (its tokens in `global.css`, its fonts from our own
origin) and captured by the harness: the home page, `/models/fixed-income/duration/`,
`/models/equity/cape/` and a calculator before and after a run, at three widths in
both themes.

Three panelists, fresh subagents on Claude Sonnet 5.5 (a different model from the
implementer's; Claude Code's subagents run Claude models only), each scored the three
directions with the protocol's rubric from the screenshots alone. They were given no
rationale and no names, only the letters, so nothing but the pages steered them.

## The directions

### A. Textbook (chosen)

A well-set reference book. Round 0's evaluators wanted formulas that "read like a
well-set textbook" (D3's top anchor) and a site a professional would cite (D8); this
direction makes the formula the hero of the page and lets the type carry the
identity: a serif face for text and headings, STIX Two Math for formulas, warm paper
and ink with an oxblood accent for actions, ruled and tinted formula plates, small
radii and almost no shadow. The dark theme is navy ink with a salmon accent, not an
inversion.

| Token | Light | Dark |
| --- | --- | --- |
| background | `oklch(0.985 0.008 85)` | `oklch(0.2 0.015 260)` |
| foreground | `oklch(0.24 0.02 260)` | `oklch(0.93 0.012 85)` |
| primary (actions) | `oklch(0.43 0.13 25)` | `oklch(0.78 0.1 32)` |
| link and focus ring | `oklch(0.45 0.1 235)` | `oklch(0.8 0.09 230)` |
| formula plate | `oklch(0.965 0.02 85)` | `oklch(0.235 0.02 260)` |
| form boundary (input) | `oklch(0.58 0.02 260)` | `oklch(0.6 0.02 260)` |
| text face / radius | Literata (panel: Source Serif 4) / 6 px | |

### B. Instrument

A precise tool. A neutral sans (Inter) for everything, cool neutrals with the brand's
blue carrying actions and focus, tinted formula cards, 12-pixel radii and soft
elevation; a deep navy dark theme. It answers round 0's grey palette and flat
hierarchy with a familiar product look.

| Token | Light | Dark |
| --- | --- | --- |
| background | `oklch(0.99 0.003 250)` | `oklch(0.17 0.025 258)` |
| foreground | `oklch(0.22 0.03 255)` | `oklch(0.95 0.008 250)` |
| primary | `oklch(0.5 0.15 252)` | `oklch(0.72 0.13 245)` |
| formula plate | `oklch(0.97 0.013 240)` | `oklch(0.21 0.035 255)` |
| text face / radius | Inter / 12 px | |

### C. Signal

A high-contrast data terminal. IBM Plex Sans, a near-black header band over white
pages, an electric blue for actions and a signal yellow marking formulas, square
corners and flat surfaces; a near-black dark theme. It answers round 0's missing
identity with the strongest contrast of the three.

| Token | Light | Dark |
| --- | --- | --- |
| background | `oklch(1 0 0)` | `oklch(0.14 0.004 260)` |
| header band | `oklch(0.18 0.01 260)` | `oklch(0.1 0.004 260)` |
| primary | `oklch(0.48 0.2 262)` | `oklch(0.72 0.15 262)` |
| formula plate | `oklch(0.975 0.035 100)` | `oklch(0.2 0.03 100)` |
| text face / radius | IBM Plex Sans / 4 px | |

Every pair of each palette passed the contrast test before the panel saw it: text on
its surface at 4.5:1 and boundaries and focus at 3:1, in both themes.

## The panel's scores

| Panelist | Direction | D1 | D2 | D3 | D4 | D5 | D6 | D7 | D8 | Mean | Rank |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | A | 8 | 7 | 8 | 8 | 6 | 7 | 7 | 8 | 7.38 | 1 |
| 1 | B | 6 | 7 | 7 | 7 | 6 | 7 | 7 | 7 | 6.75 | 3 |
| 1 | C | 7 | 7 | 7 | 6 | 6 | 7 | 7 | 7 | 6.75 | 2 |
| 2 | A | 8 | 7 | 9 | 8 | 6 | 7 | 7 | 8 | 7.50 | 1 |
| 2 | B | 5 | 7 | 7 | 6 | 6 | 7 | 7 | 7 | 6.50 | 3 |
| 2 | C | 6 | 7 | 7 | 6 | 6 | 7 | 7 | 7 | 6.63 | 2 |
| 3 | A | 8 | 7 | 8 | 8 | 6 | 6 | 7 | 7 | 7.13 | 1 |
| 3 | B | 5 | 6 | 5 | 6 | 6 | 6 | 7 | 6 | 5.88 | 3 |
| 3 | C | 6 | 6 | 6 | 5 | 6 | 6 | 7 | 6 | 6.00 | 2 |

Means across the panel: **A 7.33**, B 6.38, C 6.46. All three ranked A first, then C,
then B.

What they said:

- **A:** "the only direction with an identity that matches the product: a typeset,
  citable, textbook feel, with the best formulas and the most polished light and dark
  themes" (panelist 2). Its weaknesses: a small, crowded domain row; serif text at
  small sizes; a long hero paragraph; and, on all three, identifiers that broke
  mid-word in the phone's variable tables and dense calculator results.
- **B:** clean and legible, but "a generic SaaS or documentation template with little
  distinct character" (panelists 1, 2 and 3).
- **C:** a strong technical character, but its yellow plate "clashes" with the blue
  and black, its dark plate looks muddy, and its near-black dark theme is stark.

## What changed after the choice

- **The text face.** Direction A was built on Source Serif 4, whose font file reserves
  the name "Source" (the SIL Open Font License's third condition), and the file the
  site would serve is a subset, a Modified Version under that licence. The face is
  therefore Literata, a serif designed for reading on screens that is closest to
  Source Serif 4 in character, whose licence reserves no name. STIX Two Math reserves
  none either. The direction, its palette and its layouts are unchanged; the
  maintainer can see both faces in the pull request.
- **The panel's notes on A:** the domain row is larger and spaced; the hero paragraph
  is shorter; inline code no longer breaks mid-word (`overflow-wrap: break-word`);
  results show ten significant digits with a decimal's percent; the form's errors
  and success read in plain words.

## Fonts and weight

The text face's upright latin file (52 KB) is the only font every page preloads. Its
italic (about 55 KB) loads only where italic text appears. STIX Two Math's latin file
(394 KB, with its OpenType MATH table) is not preloaded and loads only on a page with
a formula; text never waits for it (`font-display: swap`). Lighthouse's sample holds
the result at 90 or more (the pull request records the run).

### Late fonts

The text face is `swap` too, so a page whose font arrives after its first paint is
drawn in a system serif and then in Literata. The confirmation round on staging
caught a page moving when that happened (issue #354). `global.css` now declares
fallback faces over the system serifs, each scaled to Literata's width and given its
ascent and descent, so the letters change shape and the lines stay where they are.

Measured on 2026-11-17 with every font file held back a second and a half, on six
pages (home, the model list, a model, search, sources, the privacy policy) at 390 and
1440 pixels wide. The figure is the cumulative layout shift; 0.1 is the limit Core
Web Vitals call good.

| Where | Before | After |
| --- | --- | --- |
| Windows, Chromium (Georgia) | 0.146 to 0.314 on 7 of the 12 | 0.004 at most |
| Linux, Chromium, 390 wide (Liberation Serif) | 0.032 to 0.221 | 0.005 at most |
| Linux, Chromium, 1440 wide (Liberation Serif) | 0.147 to 0.383 | 0.041 to 0.228 |
| The same, letter widths in proportion to size | not measured | 0.031 to 0.054 |

What the faces do not reach:

- **A Linux desktop at ordinary density.** Chromium there rounds each letter to
  whole pixels, so the two fonts' widths are not in one proportion: against
  Literata, the scaled Liberation Serif is 7% narrower at 14 pixels and 2% wider
  at 17. A late font still rewraps some paragraphs; the privacy policy at 1440
  wide is the one page of the six over the limit (0.228). The last row of the
  table is the same machine with that rounding off
  (`--font-render-hinting=none`), which is how `tests/e2e/late-fonts.spec.ts`
  runs, because CI's runner is such a desktop and the check is of the faces'
  fit.
- **Each word.** A face matches a line's width, not every word's, so where the
  header's row of links breaks can differ by one link in Times New Roman or
  Liberation Serif. That is the 0.03 to 0.05 left in the last row.
- **What was not measured.** macOS, iOS and Android: no session had one. Georgia
  is the same font on macOS and iOS as on Windows. Android's serif is Noto Serif,
  whose numbers were measured from its files on Windows; whether Chrome on
  Android finds it by `local()` is not known, and where it does not, a page is as
  it was before.

`font-display: optional` would end the swap everywhere: a font that misses the first
paint is not used on that page at all. It was not chosen, because a first visit on a
slow connection would then never show the face the design is built on, and because a
test or a baseline would be drawn in whichever font won a race of a tenth of a
second. Issue #359 keeps the question open with these numbers.

#### Measured again in Phase 7 Step 7 (2026-12-29 and 30)

Issue #359 asked for the platforms no session had, and issue #409 had found a page
that moved at a width no check held. `web/scripts/late-font-probe.ts` is the
instrument. It serves the build, holds every font file at its own server until a
second and a half after the page is drawn, and opens eight pages (the six above, the
bond-pricing page of #409 and the regression page of #359's later comment) in
Chromium and in WebKit, in a desktop's window, a window 820 wide, and under a
phone's and a tablet's emulation. A row counts only when two test strings drawn in
the text font were one width before the fonts came and another after: the proof
that a font was late and did arrive. The workflow `late-fonts.yml` runs it on Linux
and on macOS.

It prints two figures. One is the browser's own cumulative layout shift, which only
Chromium reports. The other is worked out from where each element stood before and
after, so that WebKit has a figure too. The worked-out figure sees a block that
moved. It does not see a word that went to another line inside a paragraph that
kept its place, which Chromium counts by how far across the page the word went:
the terms page below reads 0.117 by Chromium's count and 0.000 worked out.

**What was wrong, and is fixed.**

- **The reading measure was in `ch`.** `ch` is the width of the zero of whichever
  font is drawn. The fallback faces are scaled to Literata's width over running
  text, but their figures are not Literata's: Georgia's zero, scaled, is 10.48
  pixels wide at 16 and Literata's is 9.27, 13% less. A box 68ch wide was 713 pixels
  until the font arrived and 630 after, and every paragraph, list and heading it
  bound was set again. That, not the faces' fit, was most of what a late font moved
  wherever a page was wider than its measure: 0.223 and 0.319 on two model pages in
  a window 820 wide, on Windows, where the faces had been thought to fit. The
  measure is the same 68 characters, written in rem (`--measure-reading`), and no
  width in a stylesheet is in `ch` (`tests/unit/tokens.test.ts`).
- **The trail from the home page wrapped in one face only** (#409). On a phone 412
  wide the bond-pricing page's trail took two lines in the fallback face and one in
  Literata, and the page moved up 24 pixels (0.253). The trail is one line at every
  width in any font: where it does not fit, the page's own crumb is cut short with
  an ellipsis, and under 360 pixels the trail starts at its second crumb.
  `late-fonts.spec.ts` holds that page at Lighthouse's phone (412 wide at a density
  of 1.75), and reads the trail's height before and after.

**What a late font moves now.** Each cell is the largest figure among the pages
measured: Chromium's own count where the browser is Chromium, the worked-out figure
in WebKit. The phone is 412 wide at a density of 1.75 and a Pixel 7 in Chromium, an
iPhone 15 in WebKit; the tablet in WebKit is an iPad Pro 11.

| Where | A desktop, 1440 wide | About 820 wide | A phone |
| --- | --- | --- | --- |
| Windows, Chromium (Georgia), 28 pages | 0.009 | 0.117 | 0.134 |
| macOS, Chromium (Georgia) | 0.001 | 0.016 | 0.134 |
| macOS, WebKit (Georgia) | 0.001 | 0.000 | 0.000 |
| Linux, Chromium (Liberation Serif) | 0.016 | 0.039 | 0.025 |
| The same, letter widths in proportion to size | 0.022 | 0.013 | 0.012 |
| Linux, WebKit (Liberation Serif) | 0.003 | 0.010 | 0.038 |
| Linux, Chromium, Noto Serif the only serif (Android's) | not run | not run | 0.051 |

The Linux desktop at 1440 was the one row over the limit in November (0.228 on the
privacy policy); it reads 0.016. The Linux and macOS rows are the workflow's run on
the pull request's last commit that changed the site or the probe, on 2026-12-30.
Windows was measured by hand on 2026-12-29, and again on 2027-01-01 on the build of
this branch as it stands on release 1.1.0, after the trail's last change and the
fix to the pills of `/sources/`: 28 pages in four windows, all 112 rows counted,
and its row above reads the same. In WebKit on macOS nothing on the eight pages
moved more than 20 pixels in a desktop's window, and nothing more than 5 under the
phone's and the tablet's emulation.

Three things the rows do not say:

- **WebKit under a phone's emulation is WebKit with the runner's fonts,** in an
  iPhone's window at its density. No session had an iPhone. Georgia is the same
  font on iOS as on macOS, so the macOS row is the nearer stand-in.
- **Android's row is the face, not the lookup.** The runner was given Noto Serif as
  its only serif, so that the stack reaches the fallback face fitted to it. Whether
  Chrome on Android finds Noto Serif by `local()` is still not known, and where it
  does not, a page is as it was before the faces.
- **`text-rendering: geometricPrecision`,** which #359 weighed for the Linux
  desktop, reads the same as turning hinting off (0.022, 0.013, 0.012) and is not
  adopted: no row is near the limit with it or without it.

**What is left, and whose it is.** A face matches a paragraph, not each word of it.
Where a paragraph ends within a word of its line's edge, the two faces break it at
different words, and Chromium counts the word's move across the page. Two cases
read over 0.1, both in Georgia:

- the privacy policy on a phone, 0.134 on Windows and on macOS: a link in one
  paragraph moves 175 pixels to the line above;
- the terms in a window 820 wide, 0.117 on Windows: a word inside a paragraph, with
  nothing under it moved.

Every other page and size measured reads 0.051 or less. How well the faces fit, as
the ratio of a text's width in the fallback face to its width in Literata (Windows,
Georgia; the same at 14 to 24 pixels and at densities of 1, 1.75 and 2.625, so a
letter's width is in proportion to its size there):

| Text | Regular | Headings |
| --- | --- | --- |
| Running prose (what the faces were fitted to) | 1.001 | 1.000 |
| The privacy policy's first paragraph | 1.003 | 1.002 |
| Company names and titles, capitalised | 1.011 | 1.012 |
| Figures (`1,234.56`, a date, a rate) | 1.116 | 1.095 |
| Figures set lining and of one width (the kit's `type-value`) | 1.036 | 1.074 |

However close the fit, some paragraph ends a word from its line's edge. Nothing
short of not swapping a late font ends that, which is `font-display: optional`,
weighed above and not chosen. The remainder stays on issue #359, and the choice is
the maintainer's; `late-fonts.spec.ts` names the one case it leaves out of its limit
(`REMAINDER`), so a second one fails the gate.

## Screenshots

Each image shows a page's first screen at 390, 820 and 1440 wide, light above dark.

| Direction | Home | A model page |
| --- | --- | --- |
| A, Textbook | ![Direction A, home](img/direction-a-home.webp) | ![Direction A, model page](img/direction-a-model-family.webp) |
| B, Instrument | ![Direction B, home](img/direction-b-home.webp) | ![Direction B, model page](img/direction-b-model-family.webp) |
| C, Signal | ![Direction C, home](img/direction-c-home.webp) | ![Direction C, model page](img/direction-c-model-family.webp) |

### As built

Direction A across the site, with Literata, captured by the harness (run
`design-3`) at three widths in both themes.

| Home | A model page | A model whose data the site may not serve |
| --- | --- | --- |
| ![The home page as built](img/as-built-home.webp) | ![A model page as built](img/as-built-model-family.webp) | ![The library-only model page as built](img/as-built-library-only.webp) |
