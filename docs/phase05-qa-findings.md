# Phase 5 QA findings

Phase 5 ships pyeconomics 1.0.0 on PyPI with `pyeconomics-app`, and the public
site at https://pyeconomics.dev: a page, a calculator and an explorer generated
from the registry and the catalog for every model and concept, search, the
coverage matrix and the syllabus seed, the same site locally through
`pyeconomics serve`, the snapshot data plane, production on Cloud Run behind a
Cloudflare Worker with a tag-driven deploy, error tracking, telemetry, uptime
monitors and proven alarms, the growth instruments behind Gate G3, the legal
pages and the permissions programme, the tutorials, how-to guides, gallery and
in-browser examples, and the design system the dogfooding loop settled. The
permanent ledgers hold every earlier id unchanged. This rollup keeps each
step's findings, their class, their destination and the guard that keeps them
out. Nathan Ramos, CFA owns every open issue and the work later phases
inherit. The linked pull requests hold the detailed evidence.

## Step 1 - Launch baseline and carried fixes ([PR #219](https://github.com/pyeconomics-dev/pyeconomics/pull/219))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| `verify-phaseNN.sh` exited 0 under macOS bash 3.2 without running its checks | bug | #217 closed by #219 (exit 2 below bash 4; `EXIT` trap keeps status) | Old-bash and crash tests; CONTRIBUTING "Phase verification" |
| Check 16 misread CRLF from `gh` on Windows | bug | #213 closed by #219 (`tr -d '\r'`) | CRLF twin test on the Linux and macOS cells |
| An env-level `runner` context silently broke a workflow (Phase 4 Step 8) | process | #212 closed by #219 (actionlint v1.7.12, pinned by commit) | `actionlint` hook and the `zizmor` job |
| A rollback pins traffic, so the next deploy got 0% | bug | #210 closed by #219 (`update-traffic --to-latest`) | Deploy's `/version` `git_sha` check |
| The deploy identity held project-level `roles/run.admin` | security | #211 closed by #219 (`roles/run.developer` on the service; no `--allow-unauthenticated`) | Origin `/version` check fails if `allUsers` is lost |
| Task's fallback named `roles/run.admin`; a narrower role was enough | spec-rot | #219 runbook and task edit | Deploy run on the narrowed identity |
| actionlint with shellcheck differs between local and CI | process | #219 runs `-shellcheck= -pyflakes=` | Hook configuration |

## Step 2 - ADR-0013, web app, hosting and launch ([PR #221](https://github.com/pyeconomics-dev/pyeconomics/pull/221))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| Seven drafted defaults changed on the re-read (spend cap, request-log exclusion, soft delete, Cache API reason, plotly.css source, hashed CSP, Buttondown Basic) | spec-rot | ADR-0013 accepted 2026-10-29; parent roadmap sections edited | ADR index check; verify-phase01 checks 17-18 |
| Cloud Run request logs record URL, query and client address | security | ADR-0013 decision 5 (excluded in production) | Decision 5; Step 13 runbook |
| Object Versioning contradicted the snapshot design | spec-rot | ADR-0013 decision 6 (soft delete; `current.json` pointer) | Steps 8 and 20 corrected |
| `@lhci/cli` bundles Lighthouse 12.6.1 | spec-rot | Roadmap dependency table; fixed in Step 3 | Decision 19 names the measure, not the runner |
| Free email and analytics tiers lacked metadata, API or a tracking switch | architecture | ADR-0013 decisions 13 and 14 (Umami Hobby, Buttondown Basic) | Step 15 allowlist and tests |
| Vendor facts left unverified (Better Stack headers, Grafana OTLP, worker CSP, Umami consent) | process | Assigned to Steps 9, 14 and 16 kickoffs | Each step's task carries the check |

## Step 3 - Web foundation ([PR #222](https://github.com/pyeconomics-dev/pyeconomics/pull/222))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| `@lhci/cli` fails `npm audit` (17 high; `extract-zip` unfixed) | spec-rot | #222 Lighthouse 13 run directly; roadmap edited | `scripts/lighthouse.ts`; `npm-audit-web` hook |
| `eslint-plugin-jsx-a11y` peers ESLint 9 at most | spec-rot | #222 `eslint-plugin-jsx-a11y-x` | ESLint, zero warnings |
| `trust: false` still ships untrusted KaTeX commands as text | security | #222 trust callback fails the build | `math.ts` strict; unit test over every formula |
| Astro hashes its island runtime into every page's policy | architecture | #222 `headers.ts` writes the union into `_headers` | `headers.ts` fails on unsafe sources, unhashed inline code, over-long lines |
| A `dependencies` entry that is really a build tool could ship | process | #222 shipped-bundle check | `web_licences.py --shipped` |
| Dependency review flagged dev-only licences and `tslib` (0BSD) | process | #222 named exceptions with reasons in `security.yml` | Dependency-review job |
| shadcn CLI prompts for a preset whose default loads Geist | spec-rot | #222 hand-written `components.json` | AGENTS.md Web rules |

## Step 4 - Staging site on Cloudflare ([PR #225](https://github.com/pyeconomics-dev/pyeconomics/pull/225))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| The edge Worker's old strip list missed `Cf-Access-Authenticated-User-Email`, which reached the origin | security | #225 strips every `cf-access-*` header and cookie | Worker tests |
| Per-Worker Editor role granted nothing through the API (401) | security | #232 recorded the account-wide token; #231 closed (narrowed in Step 13) | Deploy run; `staging.md` 3.4 |
| `wrangler deploy` rewrites the custom domain on every run | architecture | #225 CI uses `versions upload` and `versions deploy` only | `deploy-staging.yml` site job |
| `graphql-core` 3.3.0 CVE and `gh-action-pypi-publish` 1.14.2 advisory blocked the gate | security | #225 bumps; #228 hotfix on `legacy/0.2.x` | pip-audit; zizmor; phase-verify-security (01) |
| Cache-test SQLite busy timeout on Windows 3.12 | bug | #229 (open) | Rerun; tracked |
| Access dashboard dropped "select existing policies" | process | #225 runbook 3.3 names each application's policies | Runbook |
| Hourly probe could alarm mid-deploy | process | #225 probe tolerates an in-progress deploy's SHA | `staging-health.yml` |

## Step 5 - Generated model and problem pages ([PR #233](https://github.com/pyeconomics-dev/pyeconomics/pull/233))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| KaTeX requirement asked for a stylesheet and fonts that MathML needs none of | spec-rot | #233 roadmap requirement edited | Site tests check MathML per page |
| Card text must never reach HTML as markup | security | #233 Astro escaping; `jsonLdText` for JSON-LD | `model-page.test.ts` hostile toy card |
| astro-og-canvas fetches Noto Sans from a remote API | security | #233 local `@fontsource/noto-sans` files | Build makes no network request |
| Footer links to pages Step 16 builds | process | #233 `PLANNED` table; Step 16 task note | Internal-link test fails when the page exists |
| `tests/dist/` ignored by the Python `dist/` rule | process | #233 `web/tests/site/` | Test directory name |
| Aliases and the ledger had no real alias to prove them | process | #233 toy-alias tests; `released-pages.json` | `indexing.test.ts`; build fails on a lost page |

## Step 6 - Calculators and web parity ([PR #235](https://github.com/pyeconomics-dev/pyeconomics/pull/235))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| `plotly.js` source tree fails the licence allowlist | spec-rot | #235 devDependency in `BUILD_OUTPUT`; roadmap table and AGENTS.md | `web_licences.py --shipped` |
| RJSF rewrites `$ref`s of a 2020-12 schema, breaking precompiled validators | bug | #235 compiled schema drops `$schema` | `forms.test.tsx` renders every model with every example |
| RJSF's parser misses `oneOf` members | upstream-gap | #235 `extenderFn` compiles the options | Same test fails on an uncompiled schema |
| Theme `@source` grew every page's CSS from 21.7 to 39.2 KB | architecture | #235 shell island plus adopted stylesheet | Lighthouse; AGENTS.md rule |
| Shared Chrome made Lighthouse fail on unchanged pages (heap walk) | process | #235 a Chrome per run; #274 closed by #282 | `scripts/lighthouse.ts` with kept traces |
| `upload-artifact` skips hidden directories | process | #235 `include-hidden-files: true` | `web-reports` artifact |
| No web evidence in the parity suite | process | #235 `golden.json`, `test:parity`, `check_deployed.py` | `web` job; `deploy-staging.yml` |

## Step 7 - Navigation, search and the syllabus seed ([PR #240](https://github.com/pyeconomics-dev/pyeconomics/pull/240))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| `client:visible` search would load a script on every page | architecture | #240 `client:interaction` directive | Every page's hashed runtime checked by `headers.ts` |
| Pagefind 1.6.0 was one day old | process | #240 pinned 1.5.2 | Lockfile; `web_licences.py` |
| A second syllabus would make query values ambiguous | architecture | #240 `catalog.ts` refuses it; AGENTS.md | Catalog tests |
| No URL path may carry the CFA mark pending CFA Institute | process | #240 neutral slugs; maintainer review of the seed | `tests/site/` scans pages, sitemap, `_redirects` |
| Source and legal pages not yet built | process | #240 Step 16 task note | `PLANNED` table |
| Dependabot alert on minimatch (development scope) | security | #241 closed in #412 (alert withdrawn) | Gate's high threshold |

## Step 8 - Hosted data plane ([PR #242](https://github.com/pyeconomics-dev/pyeconomics/pull/242))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| Task asked for Object Versioning, ruled out by decision 6 | spec-rot | #242 task corrected (soft delete, rollback by `current.json`) | Snapshot writer never overwrites |
| Task asked for a Census key; no Census series is hosted | spec-rot | #242 key left out | Least privilege |
| Better Stack heartbeat host is `incidents.`, not `uptime.` | spec-rot | #242 note for Step 14; later #293 | Writer validates the one host |
| `FAILURE_SLUGS` duplicates the error table (data imports no surface) | architecture | #242 `test_failure_slugs_are_the_error_tables` | That test |
| Windowed histories fill over time (Treasury a year a day) | architecture | #242 Steps 9 and 13 notes; production seeded from staging | `not-in-snapshot` for a window before the history |
| Heartbeat URL is a secret | security | #242 `config.snapshot_heartbeat()` with redaction | LeakCheck over every sink |
| `test_model_imports` recomputed `packages_distributions` (~16 min) | bug | #243 closed by #283 | Suite timing |
| EFFR whole-history 400 and a Sunday observation | bug | #135 and #196 (open) | Declared windows in the snapshot set |

## Step 9 - Data explorer, series transforms and user data ([PR #252](https://github.com/pyeconomics-dev/pyeconomics/pull/252))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| Three hand-kept copies of series options (the stdio executor's missed the new one) | architecture | #252 `surfaces/series.py` single list | `test_series_options.py`; `test_parity_series.py` |
| User files must stay in the browser | security | #252 parse worker, caps, no `xlsx` package | `user-data.spec.ts`; `test_server_user_data.py` |
| A hosted concept outside the snapshot must not be fetched | architecture | #252 local command shown instead | Explorer tests; `/version` mode |
| Nullable array fields emit `minLength` not `minItems` in JSON Schema | bug | #245 (open) | Site reads either |
| `/data/` pages depend on the snapshot set | process | #252 `snapshot` field computed, never hand-edited | `test_explorer_constants.py` |

## Step 10 - Local app and the pyeconomics-app wheel ([PR #254](https://github.com/pyeconomics-dev/pyeconomics/pull/254))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| `[app]` must carry the server extra for `serve` to work | architecture | #254 `[app]` = pin plus server requirements | `test_app_version.py` holds them equal |
| Checks that pick "the wheel" by glob broke with two distributions | upstream-gap | #254 addenda in phase 01-04 roadmaps | verify scripts name `pyeconomics-*.whl` |
| Local site keeps `upgrade-insecure-requests` | security | #254 documented in `docs/cli.md` | Playwright local run |
| App wheel is about 20.5 MB | process | #254 limit check | `app_contents.py` fails over 100 MB |
| Real console script untested by the Playwright run | process | #254 package job and release-smoke | Package job |

## Step 11 - Tutorials, how-to guides and the migration guide ([PR #255](https://github.com/pyeconomics-dev/pyeconomics/pull/255))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| `percent_to_decimal` leaves binary noise in published rates | architecture | #256 (open) | Guides round it; no float shown to its last digit |
| Only `log` runs against a recording; other transforms widen the fetch | process | #255 `diff` proved through a `shell` block | `test_guides.py` |
| Web links point at a host that answers only from the cutover | process | Step 19 task note; checked at Step 21 | Click-through of a sample |
| R, Power Query and xlwings Lite are not run in the suite | process | #255 pages say so | `GUIDES` Sybil session for Python and shell |
| Docs examples can pass on one platform and fail on another | process | #255 AGENTS.md "no float to its last digit" | `test_guides.py`; Sybil |

## Step 12 - Gallery, in-browser examples and finance tutorials ([PR #257](https://github.com/pyeconomics-dev/pyeconomics/pull/257))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| marimo hard-codes Pyodide 314.0.0 (SciPy 1.17) below the wheel's floor and calls `wasm.marimo.app` | spec-rot | #257 committed hash-pinned `pyodide-lock.json`; Step 12 context corrected | `pin_wasm.py`; `e2e:wasm` off-origin check |
| Strict build and every test passed a chart with no x-axis | process | #257 AGENTS.md: look at a chart after changing its renderer | Screenshot check |
| marimo's `mo.ui.number` puts raw HTML in `aria-label` | upstream-gap | Recorded in #257 only (our code has no seam) | — |
| Pin follows the newest PyPI version, so pages can lag | process | Notes to Steps 17 and 19; moved in #419 | `docs/wasm/index.md` says so |
| Docs job had no time limit | process | #257 `timeout-minutes: 15` | Docs job |
| Yanked `soupsieve 3.0` | bug | #110 and #184 (open); CVE fixed in the tree by #307 | Locked audit |

## Step 13 - Production platform behind Access ([PR #289](https://github.com/pyeconomics-dev/pyeconomics/pull/289))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| `imagetools create` wraps a single manifest in a new list with a new digest | bug | #289 `--prefer-index=false` | Digest-equality check in the workflow |
| Both deploy workflows sent raw JSON in `?inputs=` (the server wants base64url) | bug | #289 both workflows and runbook | Two-GET-run check on every deploy |
| Step said the edge cache cannot be proven behind Access; it answered `HIT` | spec-rot | #289 Step 13 and 19 text, runbooks, AGENTS.md | No check fails on a miss |
| Staging token still account-wide | security | #231 closed (per-Worker Editor on each Worker) | Staging deploy run; production token scoped likewise |
| Phase 1 V4.4 read the docs host without `-L` | upstream-gap | #289 addendum line | verify-phase01 V4.4 |
| Deploy identity needs object read on the bucket only | security | #289 `storage.objectViewer` | Runbook |

## Step 14 - Observability, alarms and runbooks ([PR #290](https://github.com/pyeconomics-dev/pyeconomics/pull/290), [#293](https://github.com/pyeconomics-dev/pyeconomics/pull/293), [#296](https://github.com/pyeconomics-dev/pyeconomics/pull/296))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| `production` asks approval on every job, so an hourly check cannot read secrets there | spec-rot | #290 `production-health` environment; task edited | Phase 3 check 78 and Phase 4 check 64 admit it for that workflow only |
| Sentry DSNs with 16-digit org ids were refused; the first deploy's snapshot job failed | bug | #293 patterns accept up to 20 digits | Tests now use 16-digit ids and both boundaries |
| Better Stack's API returned heartbeat URLs on the refused `uptime.` host | spec-rot | #293 runbook says `incidents.` | Writer's single-host check |
| Free plan alerts by email and Slack only | spec-rot | #293 alarm table says email | Alarm proofs in #296 |
| `problems.scrub` would turn a route template into `<path>` | architecture | #290 tags validated, not scrubbed | `clean_event` allowlist and canary |
| Rollbacks skip when a job times out (`cancelled`) | bug | #294 (open) | Tracked |
| Rate-limit storage outage on 2026-11-14 had no runbook | bug | #333 closed by #338 (one repeat of a failed attempt) | Limits tests |

## Step 15 - Feedback channels and Gate G2 ([PR #297](https://github.com/pyeconomics-dev/pyeconomics/pull/297), [#299](https://github.com/pyeconomics-dev/pyeconomics/pull/299), [#300](https://github.com/pyeconomics-dev/pyeconomics/pull/300), [#301](https://github.com/pyeconomics-dev/pyeconomics/pull/301), [#304](https://github.com/pyeconomics-dev/pyeconomics/pull/304))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| Tracker under `web/public/` would ship in every build | spec-rot | #297 copied in production builds only; Step 15 context | `analyticsBuild` refuses an id elsewhere |
| Buttondown's count permission also reads every address | security | #297 sign-up counts stay manual; no key in GitHub | AGENTS.md; runbook section 12 |
| pypistats `/recent` gave 59 for 30 days against a daily sum of 881 | bug | #299 sum the daily series; `pyeconomics-app` reads "not on PyPI" | Recorded fixture |
| Deploy check compared the policy once, racing a Workers rollout | bug | #300 wait up to 120 s, name each differing directive | Both deploy workflows |
| Deployed-site browser checks sent analytics events to production | bug | #301 `umami.disabled` fixture | Network assertions unchanged |
| Buttondown merges a second sign-up, overwriting shared metadata keys | bug | #304 per-list keys | Site and growth e2e tests; ADR amendment line |

## Step 16 - Legal, trust and brand ([PR #318](https://github.com/pyeconomics-dev/pyeconomics/pull/318), [#336](https://github.com/pyeconomics-dev/pyeconomics/pull/336), [#347](https://github.com/pyeconomics-dev/pyeconomics/pull/347))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| CVE in `soupsieve 3.0` blocked every commit | security | #307 merged first | pip-audit |
| New York Fed reference-rate notices were incomplete | upstream-gap | #318 `_reference_notice` | `tests/providers/test_notices.py` |
| Chart note's fallback dropped notices | bug | #318 | Export notice tests |
| Axe failed twice while a button faded after a theme switch | bug | #318 `useColorScheme` awaits CSS transitions | `tests/e2e/support.ts` |
| Processor facts differed from vendors' pages (Grafana DPA, GitHub, Read the Docs ads, Cloudflare logs) | spec-rot | #318 corrected privacy flows | `legal.test.ts`; `test_legal_pages.py` |
| Buttondown soft-deletes subscribers | security | #306 (open) | Privacy policy and runbook describe it |
| FRED terms permit no storage; its attribution named FRED, not the originator | bug | #346 closed by #349; #347 records the reply | Attribution tests; `fred` stays library-only |
| CFA Institute asked for mapping pages before deciding on the mark | process | #336 reply recorded; #315 (open) | Neutral slugs in URL paths |

## Step 17 - Design direction and design system ([PR #344](https://github.com/pyeconomics-dev/pyeconomics/pull/344))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| Header lost its navigation once a calculator loaded (duplicated `.hidden` utility) | bug | #344 `adopt-styles.ts` adopts only missing rules | `navigation.spec.ts` |
| Pages scrolled sideways at 390 px | bug | #344 `minmax(0, 1fr)`; wide content scrolls in its own box | "does not scroll sideways" check on every sample page |
| Source Serif 4 reserves the name "Source"; a subset is a Modified Version | spec-rot | #344 Literata and STIX Two Math | Font rule in `web_licences.py`; `security.yml` exceptions |
| Formula symbols undefined (round 0 H6) | architecture | #343 closed by #352 | `symbols` rule in `registry.validate()` |
| Live-data notice jargon on library-only models | bug | #320 closed by #344 | `liveNotice` tests |
| Cross-document view transitions and link transitions hang the wait for animations | process | #344 AGENTS.md Motion rule | `motion.spec.ts` |
| Implementer and evaluators were both Claude models | process | Step 18 context: another maker's model where possible | Protocol text |

## Step 18 - Dogfooding loop and visual baselines ([PR #352](https://github.com/pyeconomics-dev/pyeconomics/pull/352))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| Undefined formula symbols rated High, so #343 could not stay a later-phase issue | spec-rot | #343 closed by #352; roadmap Step 18 records the change | `test_formula_symbols.py` |
| Word subscripts italic and long formulas | bug | #350 closed by #363 | `test_formula_typography.py`; phone-width page test |
| Bond models take dates and open on a 30-year Treasury | architecture | #351 closed by #365 | `test_bond_first_examples.py` |
| Late text font reflowed pages | bug | #354 closed by #358; Linux desktop residue #359 (open) | `late-fonts.spec.ts` |
| Hosted BLS series held three years, not their history (found by a persona) | bug | PR #370 | Snapshot rule: compare the whole history with the source's own site |
| A window joined by terms restarted each BLS history after one run | bug | PR #378 `writer._shape` compares numbers, not terms | Test with a read-dated notice; AGENTS.md rehearsal rule |
| A gate, not an evaluator, found a two-step paint, drifted room and mid-fade button | process | #352 `paintWith`, `formRoom` refit, no opacity transition | Lighthouse; layout-shift and unit tests |
| Confirmation round left Mediums and Lows | process | #371-#377 (open) | `docs/design/rounds/` records |

## Step 19 - Release candidates 1.0.0rc1 and rc2 ([PR #382](https://github.com/pyeconomics-dev/pyeconomics/pull/382), [#387](https://github.com/pyeconomics-dev/pyeconomics/pull/387), [#388](https://github.com/pyeconomics-dev/pyeconomics/pull/388), [#389](https://github.com/pyeconomics-dev/pyeconomics/pull/389), [#390](https://github.com/pyeconomics-dev/pyeconomics/pull/390), [#391](https://github.com/pyeconomics-dev/pyeconomics/pull/391), [#394](https://github.com/pyeconomics-dev/pyeconomics/pull/394))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| Changelog lacked Steps 3-7, 9, 11 and 12 | upstream-gap | #382 entries added | Changelog fingerprint test |
| Roadmap's new test basename clashed with an existing one | process | #382 renamed `test_data_api.py` | Unique-basename rule |
| README now names the candidate, breaking Phase 4 check 58 | spec-rot | #382 narrowed; Phase 4 addendum | verify-phase04 check 58 |
| App wheel differs across OSes (NumPy last digits, Pagefind source link) | process | #382 explained, not a fault | Hash table with reasons |
| A refused or redirected run read "the run was not sent" | bug | #387 `exchange` with `redirect: "manual"` | AGENTS.md rule; unit tests |
| Select option lists drew near-white on white in the dark theme (High) | bug | #388; #389 ended the rc1 soak for rc2 | `select-lists.spec.ts` |
| Inspector's 15 s connect timeout against a slow `uvx` start | process | #393 (open) | Tracked |
| Plain `pip install pyeconomics` resolves to 0.1.0 on Python 3.13+ | upstream-gap | #394 recorded; 1.0.0 ends it | Step 21 check |

## Step 20 - Launch readiness gate ([PR #402](https://github.com/pyeconomics-dev/pyeconomics/pull/402), [#412](https://github.com/pyeconomics-dev/pyeconomics/pull/412))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| Snapshot job: one unreachable source runs past the 30-minute timeout | bug | #403 (open) | Production runs passed the soak |
| production-health runs about three times a day, not hourly | process | #404 (open) | Heartbeat and uptime monitors |
| OECD series cite "Source: OECD" without the citation its terms require | bug | #405 (open) | Readiness section 7 records it |
| Legal review follow-ups (EFFR disclaimer, analytics switch, postal address) | process | #406 (open) | `CounselNote` stays on the analytics note |
| The deployed-site suite sends the Access token to every origin | security | #407 (open); harness narrowed in #412 | Harness sends headers to the site's origin only |
| Production dogfooding round found related-models, a late calculator and a chart issue | bug | #408 (open) | Round record `production.md` |
| Bond-pricing breadcrumb rewraps at 412 px; Lighthouse performance 84 | bug | #409 (open); waived for 1.0.0 | Waiver recorded in readiness section 5 |
| ZAP false positives and High-alert policy | security | #402 `.zap/rules.tsv`, `no_high.py` | `zap-baseline.yml` |
| Counsel and trademark search waived; AI review substituted | process | #412 `counsel-review.md`; ADR-0009 entry | Notes read "An open legal question" |
| Live run's Penn World Table timeouts from GitHub runners | upstream-gap | #411 (open) | Weekly providers-live |

## Step 21 - 1.0.0 release and cutover ([PR #415](https://github.com/pyeconomics-dev/pyeconomics/pull/415), [#419](https://github.com/pyeconomics-dev/pyeconomics/pull/419))

| Finding | Class | Destination | Guard |
|---|---|---|---|
| `stable`'s in-browser examples cannot pin 1.0.0 before the tag | spec-rot | #415 note; pin moved in #419; Step 22 notes | `pin_wasm.py` |
| Phase 3's plain-install check is V19.3, not V21.3 | spec-rot | #415 addendum | verify-phase03 |
| `mcp-local` compared uvx's server with the checkout's environment | bug | #419 compares with the PyPI release | `verify_launch.py` 20/20 |
| Dependabot hold: group bumps raised floors and broke tests (pydantic plugin group, `BUILD_OUTPUT`) | process | #419 floors kept, test narrowed, `@astrojs/react-renderer` added | CI on each merged group |
| Rules refuse some majors Dependabot proposes | process | #419 `dependabot.yml` ignores; #187, #246, #250, #251 closed | `dependabot.yml` with reasons |
| Property tests fail under the random Hypothesis profile | bug | #416 (open) | CI profile |
| ty 0.0.109 renames rules | process | #417 (open); ty held at 0.0.97 | Pin |
| Newsletter not sent: forms were behind Access, no subscribers | process | #419 recorded; Gate G3 day 1 is 2026-11-28 | Ledger #298 |

## Step 22 - Verification rollup

| Finding | Class | Destination | Guard |
|---|---|---|---|
| `providers-live` has had no green run on `main` since 2026-11-16. Penn World Table's host sends GitHub's runners no file in four of five runs, and single sources glitch in between (Hou-Xue-Zhang's CSV came back without a date column at 00:42 UTC on 2026-11-29 and parsed twelve minutes later). Phase 3's V6.3, nested in every `--post`, needs a green run from the last eight days | upstream-gap | #430 (open, Phase 6: an in-run retry or a file-type check before parsing); the runs dispatched for this step are listed under "Final verification evidence" | Phase 3 V6.3; the `provider-live` alert issues (#428, #429) |
| A dispatched alarm proof is the newest `production-health` run on `main` and fails on purpose, so "the newest run is green" must read the scheduled runs | process | Fixed in this PR: V14.3 and V22.5 read `event=schedule` for the hourly probes | V14.3, V22.5 |
| GitHub sends the maintainer no Actions email; a failed run's notification reaches the GitHub notification inbox only. The maintainer asked Claude to confirm delivery itself, rather than be asked | process | Fixed in this PR: V22.5 reads the notification thread back through the GitHub API; `docs/operations/production.md` 11.2 already names "GitHub issue and failed-run notification" as the path | V22.5 |
| `staging-health` issue #367 (one read timeout on 2026-11-18, triaged then) stayed open after every later probe passed: the report job closes older issues only when a new one opens | process | #367 closed in this step with a link to this record | `staging-health.yml` report job |
| `setup-uv`'s `version:` pins disagree across workflows (0.13.9 in ci and the deploys, 0.12.15 in release, security, phase-verify and providers-live) | process | #431 (open, Phase 6) | `tests/server/test_container.py` holds ci.yml's pins only |
| The first `--live` run failed V6.4 and V13.3's `mcp-hosted`: both compare production's answers with the local Python API, whose manifest records its dependencies' versions, and main's lock has moved since `v1.0.0` (pydantic 2.14.2 to 2.14.4, numpy). Run in the tag's lock under uv's default Python 3.15, the garch case then answered `missing-extra`, because arch's wheel rule stops at 3.15 | process | Fixed in this PR: those two checks run in the tag's tree (`git archive v1.0.0`), locked, on Python 3.14 with the container's five extras, as `check_deployed.py`'s docstring asks | V6.4, V13.3 |
| Static check 2 named the bash guard's variable while looking for it in the earlier verifiers, so `verify-phase05.sh` held it twice and `test_verify_portability.py`'s old-bash stand-in (which renames it) failed on every CI cell; the first canonical `--post` was stopped for it | bug | Fixed in this PR: the check spells the variable in two parts | `tests/repo/test_verify_portability.py` |
| The second canonical `--post` failed one Playwright test of 544 (`calculator.spec.ts`, the chart test): the first OLS run in the test API's worker, importing statsmodels on a loaded Windows machine, missed the 5 s wait for the result's heading. It passed six times of six alone, and in CI | bug | Fixed in this PR: the calculator tests' `run()` waits up to 20 s for the answer, with the reason beside it | `web/tests/e2e/calculator.spec.ts` |
| The third canonical `--post` failed one test of 11,135, `test_a_closed_pool_takes_no_task`: `ProcessPool.close()` interrupts only a live worker process, so a spawn still under way on a loaded machine waited out its 120 s start timeout and the worker lived on after `close()` returned. A REST server stopping during a slow start could leave a worker behind | bug | Fixed in this PR: a starting worker polls in short steps and gives up once its pool is stopping, without logging a failed start | `test_a_worker_whose_pool_is_stopping_does_not_wait_out_its_start` (fails on the old pool); `test_a_closed_pool_takes_no_task` |
| The fourth canonical `--post` failed V21.3's `mcp-local`: the MCP Inspector waits 15 s for a server by default, and `uvx` starting 1.0.0's server on the loaded machine took longer | process | #393, fixed in this PR: `scripts/mcp/inspector_checks.py` passes `--connect-timeout 60000`; a server that never connects still fails within its 300 s limit | V21.3; ci.yml's `mcp-inspector` job |
| In the same run, Phase 4's nested V7.2 failed one Schemathesis subtest of 212 (a fuzzed `POST` of `econometrics.garch`, local mode): Schemathesis' own read timeout is 10 s, while the app it fuzzes grants a heavy model 30 s | bug | Fixed in this PR: the fuzz call's timeout is the longest hosted budget plus 30 s, so the budget answers first | `tests/server/test_api_fuzz.py`; ci.yml's `api-fuzz` job |
| Phase 4's V16.7 held exactly 24 required checks; this step makes them 26 | upstream-gap | Fixed in this PR: the check holds at least 24 with both `(04)` jobs, as Phase 3's does; addendum line in `docs/roadmap/phase04-roadmap.md` | Phase 4 V16.7; this verifier's V22.7 holds 26 exactly |
| Phase 3's V20.5 downloaded the October alarm run's `live-junit` artifact, which GitHub's retention has since deleted | upstream-gap | Fixed in this PR: the artifact is read while it exists, and the alarm issue's recorded test id (already checked) stands after; addendum line in `docs/roadmap/phase03-roadmap.md` | Phase 3 V20.5 |
| The fifth canonical `--post` reached V14.3 at 23:36 UTC, while production's nightly snapshot job (23:30) was still running, and read the running execution as not succeeded | bug | Fixed in this PR: each job's newest finished execution must have succeeded within the last 26 hours; a running one is not judged | V14.3 |
| V14.3 read every workflow's newest run on `main`; `release.yml` runs on a tag and `mcp-registry.yml` on a release, so both read as no run | bug | Fixed in this PR: those two are read without the branch filter | V14.3 |
| Production holds two budgets, the `$10` alerting budget and a `$20` Cloud Run spend cap with no topic, so "one budget scoped to the project" failed | bug | Fixed in this PR: each project's alerting budget is found by its scope and its `<env>-budget-alerts` topic | V14.3 |
| `verify_launch.py`'s `app` check stopped the local server with `terminate()`, which on Windows ends only the launcher; a worker still held the scratch venv's NumPy files when the directory was removed, and V21.3 failed | bug | Fixed in this PR: the server starts in its own process group and stops with Ctrl+Break (Ctrl+C elsewhere), as `verify-phase05.sh`'s `serving` does | V21.3; `app` passed alone afterwards with no directory left |
| The first draft of static check 48 asserted a project name that `deploy-production.yml` reads from environment variables | bug | Fixed in this PR: the check asserts no staging service, host or project instead | Static check 48 |
| Step 22's context calls Phase 3's plain-install check V21.3; it is V19.3 | spec-rot | Recorded by Step 21 (#415) in Phase 3's addendum; nothing else to change | verify-phase03 V19.3 |
| The task asks the twin to prove "its static checks pass"; checks 71, 76 and 82 read tags and `origin/main`, which a test checkout may lack | process | The twin re-proves the self-checks (83-86), the mode list and the numbering; `phase-verify-fast (05)` runs the whole `--fast` on every pull request | `tests/repo/test_phase05.py`; `phase-verify.yml` |

## Alarm evidence

### Step 14's proofs

`docs/operations/production.md` section 11.2 records one synthetic failure for
each alarm of the production surfaces, each undone afterwards. Each was
confirmed by the maintainer on 2026-11-11.

| Surface | Health signal | Alarm and its proof (2026-11-11) |
|---|---|---|
| Production API | `/version`, `/healthz` and a model run, monitored by Better Stack every 3 minutes | Monitor `pyeconomics model run` pointed at a missing model: incident 1050499954, emailed at 04:16:32Z, resolved 04:20:37Z |
| Public site | `/` and `/version.json`, monitored by Better Stack | Same alert path as the run monitor |
| Production snapshot job | Better Stack heartbeat (24 h, 2 h grace) | Period cut to 30 s: incident 1050770649 "Missed heartbeat" at 16:07:28Z, resolved 16:07:43Z |
| Staging snapshot job | Better Stack heartbeat | First ping from staging run `20261111T042908Z-9c848723`; its alert path is production's |
| Server and snapshot errors | Sentry `pyeconomics-api` | Test event `540ed8195f3d4eb68c11fed38e651935` at 16:05:22Z |
| Browser errors | Sentry `pyeconomics-web` | A calculator given an unparsable answer; ingest answered 200 at 16:06:20Z |
| Synthetic check | `production-health.yml`, hourly | Run 43057148476 with `simulate_failure`, issue #295 |
| Production budget | `pyeconomics-production-monthly-budget`, `$10` at 50, 90 and 100% | Unacknowledged pull of `production-budget-alerts-sub`: the notification of 2026-11-06T13:18:33Z |

The only Better Stack incidents in the 14 days before this step were the
missed heartbeats of both snapshot jobs on 2026-11-21. They resolved
themselves and are tracked as #403.

### This step's public re-fire

Public production-health alarm run: https://github.com/pyeconomics-dev/pyeconomics/actions/runs/46207706490

Public production-health issue: https://github.com/pyeconomics-dev/pyeconomics/issues/427

The run was dispatched on `main` at 00:42:48 UTC on 2026-11-29 with
`simulate_failure: true`, against the public site with no Access header (the
cutover removed it). `find the deployed commit` passed. `check production
through the edge` failed on the simulation flag. `report the check's failure`
succeeded and opened #427, labelled `production-health`.

Notification received: GitHub notification thread 27654647200, reason `ci_activity`, "production-health workflow run failed for main branch", delivered to the maintainer's GitHub notification inbox at 00:44:13 UTC on 2026-11-29. Asked to confirm it, the maintainer had Claude read it from their account instead; V22.5 reads the thread back through the API. GitHub sent no email for it: the maintainer's personal inbox holds no GitHub mail from the past seven days.

#427 is closed with a comment linking this record. The newest scheduled
`production-health` run on `main` is green (V22.5 checks it).

## Phase 5 acceptance audit (ROADMAP section 4)

The parent roadmap's Phase 5 acceptance criteria match this roadmap's V1-V22
checks. No criterion lacks a check, so the parent needed no amendment.

| Project criterion | Verification | Evidence |
|---|---|---|
| Every model has a prerendered page in the sitemap; Lighthouse at least 90 in all four categories on decision 19's thirteen pages | V3.2, V5.2, V13.3 (`indexing`) | Lighthouse passes on the web job's local build. At production, the bond-pricing page scored 84 for performance in some runs (a late font rewraps its breadcrumb, #409); the maintainer waived it for 1.0.0 at the gate (readiness record section 5) |
| Calculator outputs equal the Python API's, through the deployed API | V6.3, V6.4 | Every golden case through the calculators' request builder; `check_deployed.py` against production |
| The dogfooding loop met its stopping rule with no open Blocker or High, and the maintainer accepted the design | V18.1, V20.1 | Round 3 (no Blocker or High, median 7.38, -0.13); the production round 7.38 with no High; readiness section 6 records the acceptance |
| `pip install pyeconomics` installs 1.0.0; `pyeconomics serve` serves the same pages locally with library-only sources | V21.2, V21.3, V10.3 | Clean installs on 3.12 and 3.15; `[app]` from PyPI and from the built wheels serves the packaged pages, a library-only source live |
| Deployed and verified: `/version` reports the 1.0.0 SHA; a synthetic check runs one model per domain and downloads an attributed CSV; the snapshot heartbeat is green and fired once; Read the Docs `stable` serves 1.0 | V13.3, V14.3, V21.2, V22.5 | `verify_launch.py` `version`, `models`, `snapshot` and `docs`; the scheduled `production-health` runs; the heartbeat proof above |
| Security: ZAP finds no High; the observatory verifies CSP, HSTS and frame-ancestors; uploads never reach storage; the privacy policy matches the data flows; waitlist PII stays with its processor | V20.2, V13.3 (`observatory`, `headers`), V9.3, V16.2, V15.2, static checks 53 and 87 | ZAP baseline of public production; Observatory A+; the network-log and no-body tests; the data-flows tests; the forms post by navigation and no key that reads addresses is stored |
| Operations: each runtime surface has a health signal and an alarm seen to fire once | V14.3, V22.5 | Step 14's table and this step's public re-fire |

## Pre-ship items and owners

Nathan Ramos, CFA owns each open issue below. Each is a tracked limitation
with a destination, not a waived criterion. Phase 6 and Phase 7 run in
parallel and inherit these items. Phase 6's roadmap takes the data, delivery
and operations items, and Phase 7's takes the model and site items.

| Destination | Owned work | Owner |
|---|---|---|
| #52, #62 | Security advisory CVE id; Scorecard dispositions | Phase 6 |
| #109 | Mirror trufflehog's URI-credential detector in the local gate | Phase 6 |
| #110, #184 | Yanked soupsieve 3.0, one transitive pin | Phase 6 |
| #113, #114, #116 | Proxy support; the transport and the cache under Pyodide (kept out of Phase 5's browser examples, as its roadmap says) | Phase 6 |
| #131, #135, #136, #141, #142, #158, #159, #163, #164, #195, #196 | Data-layer gaps: empty windows, NY Fed history, a parser-aware cache key, BLS and CBO long histories, gated binds, maintenance pages, Yahoo's local harness | Phase 6 |
| #154, #182 | Wheel-rule markers (arch, PyYAML) until cp315 wheels ship | Phase 6 |
| #148 | Changelog dashes | Phase 6 |
| #229 | SQLite busy timeout on Windows runners | Phase 6 |
| #294 | Deploy rollbacks skip on a timed-out job | Phase 6 |
| #306 | Buttondown hard deletion | Phase 6 (the maintainer's setting) |
| #311, #313, #314, #315 | Permission requests; follow-ups due 2026-12-12 | The maintainer, Phase 6 records the answers |
| #364, #393 | pip-audit and Inspector timeouts | Phase 6 |
| #403, #404 | Snapshot job timeout on a dead source; production-health cadence | Phase 6 |
| #405, #406 | OECD citation; legal review follow-ups | Phase 6 |
| #407 | The deployed-site suite's Access headers to every origin | Phase 6 |
| #417 | ty 0.0.109 migration | Phase 6 |
| #430 | Penn World Table from GitHub's runners; a green live run | Phase 6 |
| #431 | `setup-uv` pins | Phase 6 |
| #112, #137, #139, #143, #149, #151, #152, #234, #348, #416 | Property failures under the random profile; fix without weakening bounds | Phase 7 |
| #155, #156 | statsmodels' MacKinnon coefficients and Johansen with `k_ar_diff=0` | Phase 7 |
| #174 | Cross-thread "always" filter window in `library_warnings` | Phase 7 |
| #197 | The MCP tool list's size (a compatible 1.x change under decision 17) | Phase 7 |
| #245, #256 | Nullable arrays' schema keywords; binary noise in published rates | Phase 7 |
| #359, #371-#377, #408, #409 | Dogfooding findings: late fonts, search, phone layout, calculator messages, words, developer pages, the production round | Phase 7 |
| #298 | The Gate G3 ledger: day 1 was 2026-11-28, the window closes 2027-02-25 | Phase 8's gate |
| Phase 6 | Premium and BYOK providers, the Bloomberg adapter, the local app's key settings | Phase 6 |
| Phase 7 | The remaining syllabi and coverage, new models and their pages | Phase 7 |
| Phase 8 | Accounts, API keys, quotas, remote MCP with OAuth, the hosted narrative, behind Gate G3 | Phase 8 |

No credential, token or billing account appears in this record.

## Final verification evidence

The canonical run is `HYPOTHESIS_PROFILE=ci ./scripts/verify-phase05.sh
--post`, on the frozen branch head `006a484` (Windows 11, the maintainer's
machine), from 2026-11-29 23:42 UTC for 9,583 s. Its result: `RESULT: PASS`,
exit 0, with 168 checks passed and none failed.

| Mode | Passed | Failed |
|---|---|---|
| fast (static checks 1-87, V*.1, V2.2, V22.1-V22.3) | 112 | 0 |
| python | 15 | 0 |
| node | 17 | 0 |
| container | 2 | 0 |
| security | 3 | 0 |
| live | 15 | 0 |
| post | 4 | 0 |

- **V22.6**: `verify-phase04.sh --post` passed with its V16.6, which runs Phase
  3's `--post`, which runs Phase 2's and Phase 1's.
- **Live data before the run**: `providers-live` had no green run on `main` since
  2026-11-16. Runs 46207703771 (Hou-Xue-Zhang, #428) and 46209724076 (Penn
  World Table, #429) failed on sources that sent GitHub's runners no file; run
  46210935932 passed with every provider, and `providers-heartbeat` passed at
  01:41 UTC on 2026-11-29. #430 owns the cause.
- **The five earlier canonical runs** each found what the Step 22 table records,
  and each was stopped or ended before this one:

  | Run | Head | Found | Fixed in |
  |---|---|---|---|
  | 1 | `67bb3f2` | The bash guard's variable named twice (every CI test cell too) | `0c55468` |
  | 2 | `0c55468` | A cold first run's 5 s wait; V14.3's release and budget reads; `verify_launch`'s `app` stop on Windows | `6c6b211` |
  | 3 | `6c6b211` | The worker pool's `close()` race | `ae60620` |
  | 4 | `ae60620` | The Inspector's connect timeout (#393); in the nested runs, the fuzz client's timeout, Phase 4's V16.7 count and Phase 3's expired artifact. Phases 2 and 1 passed | `e1bb367` |
  | 5 | `e1bb367` | V14.3 read a snapshot execution still running | `006a484` |

- **Pull request #432**: every check passed on the head the run verified.
- **Required checks on `main`**: 26, strict, including both `phase-verify (05)`
  contexts (V22.7).
- **Alarm**: run 46207706490, issue #427 and notification thread 27654647200
  passed V22.5.
