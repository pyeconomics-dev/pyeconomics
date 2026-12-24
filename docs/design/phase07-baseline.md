# The website before Phase 7: measurements

Phase 7 redesigns the website (ROADMAP §4 7.6). This page records where things
were on the site before any of that work, measured on 2026-12-23 (Phase 7 Step
2), so each later step can show what it moved. It repeats the measurements of
the [review of 2026-12-20](phase07-ux-review.md), which were taken by hand at
two sizes, with a tool, at four widths, in both themes, on both copies of the
site. The review's 36 findings, each reproduced, are in the
[findings ledger](phase07-findings.md); the visitors' round on the same release
is in [rounds/phase07-baseline.md](rounds/phase07-baseline.md).

## What was measured

| Copy | Address | Release | Site built from | Mode |
| --- | --- | --- | --- | --- |
| Production | `https://pyeconomics.dev` | pyeconomics 1.0.0 | commit `e6c4fed` | hosted |
| The local app | `pyeconomics serve`, from `pip install "pyeconomics[app]==1.0.0"` | pyeconomics 1.0.0 | commit `e6c4fed` | local |

Both copies name their release in `/version.json`, which the tool reads and
writes beside its numbers. The local app was installed from PyPI into an empty
environment, with no key, an empty cache and an empty configuration.

- **Tool:** `web/tests/dogfood/baseline.ts` (below), in Chromium 159 under
  Playwright 1.65.1 on Windows 11, launched as the dogfooding harness launches
  it: scrollbars drawn, analytics off, no request to another origin.
- **Windows:** desktop windows 320, 390, 412 and 1440 pixels wide, each with its
  scrollbar, which takes 15 pixels (a window 320 wide leaves the page 305); and
  390 and 412 again as the phones the harness emulates, whose scrollbar takes no
  room. The heights are the review's: 740 at 320, 844 at 390, 915 at 412 and 900
  at 1440.
- **Themes:** light and dark, each measured on its own. Every number below is
  the same in both, on both copies, so the tables give it once.
- **Positions** are CSS pixels from the top of the page to the top of the thing,
  with motion reduced, so each is where the thing comes to rest.
- **States:** the home page as it loads, and again after its example has run;
  `/models/` as it loads.

## The review's numbers, repeated

The review measured the home page before a run at 1440 x 900 and 390 x 844, and
a few things beside. All of it repeats exactly on production.

| Measurement | Review, 1440 | Now, 1440 | Review, 390 | Now, 390 |
| --- | ---: | ---: | ---: | ---: |
| Height of the home page's Try section | 1,222 | 1,222 | 1,737 | 1,737 |
| Distance to Run from the top of the page | 1,913 | 1,913 | 2,681 | 2,681 |
| Distance to "Where to start" | 2,070 | 2,070 | 2,834 | 2,834 |
| Total height of the home page | 4,581 | 4,581 | 7,615 | 7,615 |
| The Try section's introduction, beside the form | 289 | 289 | | |
| First model's title on `/models/` | | | 823 | 823 |
| The footer (finding 34) | | | 905 | 905 |

At 320 the review found the header wider than the page (finding 32): the page
is 305 wide and its content 354, and what reaches furthest is the header's
navigation, whose Menu button ends at 353.7. The first screen shows the button
cut off after its first letter, over a sideways scrollbar, in both themes.

## The home page, on production

Columns after the window: the page's width and its content's (equal unless the
page scrolls sideways), the header's height, then the Try section's top and
height, its introduction's and its calculator's heights, the Run button's top,
the top of "Where to start", the page's height and the footer's.

| Window | State | Page | Content | Header | Try top | Try height | Introduction | Calculator | Run | Where to start | Page height | Footer |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 320 desktop | loaded | 305 | 354 | 61 | 1175 | 1959 | 413 | 1514 | 3025 | 3206 | 8418 | 997 |
| 320 desktop | after a run | 305 | 354 | 61 | 1175 | 3360 | 413 | 2915 | 3025 | 4607 | 9819 | 997 |
| 390 desktop | loaded | 375 | 375 | 61 | 1026 | 1737 | 358 | 1346 | 2681 | 2834 | 7615 | 905 |
| 390 desktop | after a run | 375 | 375 | 61 | 1026 | 2872 | 358 | 2482 | 2681 | 3970 | 8751 | 905 |
| 412 desktop | loaded | 397 | 397 | 61 | 979 | 1666 | 307 | 1326 | 2563 | 2716 | 7427 | 885 |
| 412 desktop | after a run | 397 | 397 | 61 | 979 | 2785 | 307 | 2446 | 2563 | 3836 | 8546 | 885 |
| 1440 desktop | loaded | 1425 | 1425 | 125 | 775 | 1222 | 289 | 1222 | 1913 | 2070 | 4581 | 589 |
| 1440 desktop | after a run | 1425 | 1425 | 125 | 775 | 2066 | 289 | 2066 | 1913 | 2913 | 5425 | 589 |
| 390 phone | loaded | 390 | 390 | 61 | 975 | 1666 | 307 | 1326 | 2560 | 2713 | 7438 | 905 |
| 390 phone | after a run | 390 | 390 | 61 | 975 | 2785 | 307 | 2446 | 2560 | 3832 | 8558 | 905 |
| 412 phone | loaded | 412 | 412 | 61 | 979 | 1666 | 307 | 1326 | 2563 | 2716 | 7345 | 885 |
| 412 phone | after a run | 412 | 412 | 61 | 979 | 2785 | 307 | 2446 | 2563 | 3836 | 8465 | 885 |

Read as screens: on a phone 390 x 844 the Run button is 3.0 screens down the
page and "Where to start" 3.2; after a run the result adds 1,119 pixels, and
"Where to start" is 4.5 screens down. At 1440 x 900 Run is 2.1 screens down. The
hero that comes first is 861 pixels at 390 and 538 at 1440.

## `/models/`, on production

Seven filters stand before the list at every width. The first model is
"Hypothesis tests from summary statistics".

| Window | Page | Content | Filters | First card | Its title | Page height | Footer |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 320 desktop | 305 | 354 | 7 | 829 | 871 | 18961 | 997 |
| 390 desktop | 375 | 375 | 7 | 781 | 823 | 15793 | 905 |
| 412 desktop | 397 | 397 | 7 | 781 | 823 | 15357 | 885 |
| 1440 desktop | 1425 | 1425 | 7 | 623 | 665 | 7155 | 589 |
| 390 phone | 390 | 390 | 7 | 781 | 823 | 15501 | 905 |
| 412 phone | 412 | 412 | 7 | 753 | 795 | 15077 | 885 |

On a phone 844 high the first title starts 21 pixels above the bottom of the
first screen, so no model can be read before scrolling (finding 09).

## The local app

Every position above is the same in the local app, to the pixel, at every
window and in both themes: the two are one build of the site. What differs is
the footer, because the app's build carries no sign-up form, and with it each
page's height.

| Window | Footer, production | Footer, local app | Home, production | Home, local app | `/models/`, production | `/models/`, local app |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 320 desktop | 997 | 691 | 8418 | 8112 | 18961 | 18655 |
| 390 desktop | 905 | 639 | 7615 | 7349 | 15793 | 15527 |
| 412 desktop | 885 | 639 | 7427 | 7181 | 15357 | 15111 |
| 1440 desktop | 589 | 427 | 4581 | 4419 | 7155 | 6993 |
| 390 phone | 905 | 639 | 7438 | 7172 | 15501 | 15235 |
| 412 phone | 885 | 639 | 7345 | 7099 | 15077 | 14831 |

The header overflows at 320 in the app as on production (305 and 354).

## Pictures

The tool saves the first screen of the home page and of `/models/` at each
window in each theme, for each copy: 48 pictures, in the git-ignored
`web/dogfood-out/phase07-baseline/baseline/`, named
`<copy>-<width>-<desktop|phone>-<theme>-<home|models>.png`. A paragraph that
holds a mail address would be masked; these two pages have none.

Eighteen of the 48 were looked at on 2026-12-23, covering every width, both
themes, both pages and both copies: production's home page at 320 (light and
dark), 390 as a desktop window (light and dark), 390 as a phone (dark), 412
(desktop light, phone dark) and 1440 (light and dark); its `/models/` at 320
(light and dark), 390 (dark), 412 (phone, light) and 1440 (light and dark); and
the local app's home page at 320 and 390 (light) and its `/models/` at 1440
(dark). They show what the numbers say: the Menu button cut off at 320 over a
sideways scrollbar; no answer and no search box on a phone's first screen, only
the heading, three buttons, the install line and a formula; the header's two
rows of fifteen domains at 1440; and seven filters filling a phone's first
screen of `/models/`. The dark theme draws the same layout.

## Measuring a change

```text
cd web
DOGFOOD_BASE_URL=https://pyeconomics.dev DOGFOOD_RUN=<run> node tests/dogfood/baseline.ts --name production
DOGFOOD_BASE_URL=http://127.0.0.1:<port> DOGFOOD_RUN=<run> node tests/dogfood/baseline.ts --name local-app
```

It reads any copy that is already serving: a deployed site, a `pyeconomics
serve`, or the local build on `http://127.0.0.1:8788`, its default, once
`wrangler dev` and the test API are up as the harness starts them
(`docs/design/dogfooding.md` section 5). It starts no server of its own. It
writes
`web/dogfood-out/<run>/baseline/<name>.json` (every number, with the site's
version, commit and mode), `<name>.md` (the tables) and the first screens. A
step that moves one of these numbers gives the new one beside the one here; a
part the redesign removes is reported as absent, which is the tool's `null`,
never as zero.
