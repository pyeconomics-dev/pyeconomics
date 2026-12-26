# The permissions programme

pyeconomics' hosted site (pyeconomics.dev) serves a source's data only when the
source's terms allow a third-party service to display it (ADR-0005; ROADMAP §5
"Data licensing policy"). Eight sources the models read are `library-only` today:
users read them on their own computers, under their own acceptance of the terms,
and the hosted site does not serve them. These letters ask each owner whether the
hosted site may, and one asks CFA Institute about its mark in URL paths (ROADMAP
§4 5.7; ADR-0013 decision 20). Letters 9 and 10 ask two issuing bodies whether
pyeconomics may name their certification programs (ADR-0016 decision 7).

The rules:

- **A grant becomes a reclassification pull request**, with the answer quoted in
  the provider's metadata, the provider's tests, the catalog's and the snapshot
  set's tests, and a changelog entry (ADR-0005 rule 7). The hosted snapshot
  follows only once that merges. Nothing in this file changes a licence class.
- **A partial or conditional grant** is applied as written, and nothing more.
- **Silence leaves the source library-only.** One follow-up goes out 30 days after
  the letter; after that, no further chasing. No launch item waits for an answer.
- Each letter has a tracking issue labelled `permissions`. The table below records
  the date each was sent and the answer; the issue holds the correspondence's
  summary (never an address beyond the institution's published contact).
- The letters name only the maintainer's published name and the project's
  published address, nathan.ramos.github@gmail.com. The contacts are those each
  institution publishes, with the page that publishes it.

- **For letters 9 and 10 silence is not consent:** the program stays unnamed. When
  30 days have passed since the follow-up, the maintainer decides at the next release
  step whether to name it under ADR-0016 decision 7's conditions.

Letters 1 to 8 were written in Phase 5 Step 16 (2026-11-12), from each institution's
terms and contact pages read that day; letters 9 and 10 in Phase 7 Step 4
(2026-12-25). No agent opens garp.org, whose terms refuse AI tools (ADR-0016
decision 7).

## Tracking

| Recipient | Published contact | Sent | Issue | Answer | Outcome |
|-----------|-------------------|------|-------|--------|---------|
| Federal Reserve Bank of St. Louis (FRED, ALFRED) | stlsFRED@stls.frb.org ([FRED legal page](https://fred.stlouisfed.org/legal/): "For comments or questions about the data in the FRED® database, we prefer you send an email to stlsFRED@stls.frb.org"; the [contact form](https://fred.stlouisfed.org/contactus/) is the other route) | 2026-11-12, by email | #308 | 2026-11-16, by email from the FRED team, summarised in section 1 because its emails ask not to be quoted: the terms permit no storage, and a web application should give its users only public-domain series, each through the user's own FRED API key | Declined for the hosted site: `fred` stays library-only and pyeconomics.dev never serves it; since #346 the citation names the originating source (section 1) |
| Kenneth R. French (Data Library) | kfrench@dartmouth.edu ([contact page](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/contact_Information.html)) | 2026-11-12, by email | #309 | 2026-11-13, by email from Professor French: we may not include the data in software we distribute. Told the same day that the library downloads his files at a user's request, he wrote that this is fine, and that he may rescind the permission | Declined: `ken_french` stays library-only; nothing we distribute holds the data; the run-time download continues with his consent, which he may rescind (section 2) |
| Robert J. Shiller (US stock market data and CAPE) | laurence.black@theindexstandard.com ([Professor Shiller's data page](http://www.econ.yale.edu/~shiller/data.htm), "For questions or more information") | 2026-11-12, by email | #310 | 2026-11-13, by email: they cannot permit showing S&P data, which belongs to S&P; they named S&P's licensing contact. The file's new layout is expected within two months (#324) | Declined: `shiller` stays library-only; no S&P licence sought (section 3) |
| International Monetary Fund | copyright@imf.org ([copyright and usage](https://www.imf.org/en/about/copyright-and-terms)) | 2026-11-12, by email; followed up 2026-12-13 | #311 | 2026-11-13: an automatic reply only, pointing to the Copyright Clearance Center; no answer from a person yet | |
| Federal Reserve Bank of Philadelphia (RTDSM, SPF) | PHIL.SPF@phil.frb.org, copy Casey.Ross@phil.frb.org ([SPF documentation](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/survey-of-professional-forecasters); [RTDSM page](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/real-time-data-set-for-macroeconomists)) | 2026-11-12, by email | #312 | 2026-11-16, by email from the Real-Time Data Operations Manager: the Bank's online terms of use and privacy notice set the permitted use; nothing further was granted; scheduled daily downloads risk being blocked or rate-limited | No grant: `philadelphia_fed` stays library-only; nothing downloads its files daily (section 5) |
| Federal Reserve Bank of Atlanta (GDPNow) | [GDPNow inquiry form](https://www.atlantafed.org/en/research-and-data/data/gdpnow/gdpnow-inquiry) | 2026-11-12, by web form; followed up 2026-12-13 | #313 | 2026-12-14, by email from the Bank's digital product team: the four uses may go ahead, consistent with the disclaimers on the Bank's terms of use (section 6) | Granted with conditions: `gdpnow` stays library-only until its reclassification pull request merges (ADR-0005 rule 7) |
| Federal Reserve Bank of Cleveland (inflation expectations) | public.information@clev.frb.org ([inflation expectations](https://www.clevelandfed.org/indicators-and-data/inflation-expectations), "For further information") | 2026-11-12, by email; followed up 2026-12-13 | #314 | | |
| CFA Institute (the mark in URL paths) | trademark@cfainstitute.org ([trademark guidance](https://www.cfainstitute.org/programs/candidate-resources/share-achievement)) | 2026-11-12, by email; followed up 2026-12-13 | #315 | 2026-11-13, by email: before answering, they asked for representative mapping pages and whether anything comes from CFA Institute curriculum or other CFA Institute materials | Open: our reply went 2026-11-14; they review our pages before answering (section 8) |
| GARP (naming the FRM® program) | Its terms of use give a "Contact Legal Team" link; a person opens it, because the site refuses AI tools | Not sent: drafted 2026-12-25; waits for that address | #579 | | |
| CAIA Association (naming the CAIA® program) | member@caia.org (its trademark policy, read 2026-12-25) | 2026-12-25, by email | #578 | | |

Letters 1 to 8 went out on 2026-11-12: seven by email from
nathan.ramos.github@gmail.com, sent at the maintainer's request through the Gmail API
with a send-only grant revoked after sending, and the Atlanta Fed's through its web
form. Follow-ups are due on 2026-12-12.

**Checked 2026-12-02 (Phase 6 Step 3):** the maintainer's mail, read through the
helper since 2026-11-12 (Spam and Trash included), holds no new answer: the IMF's
automatic reply is still the only one; the Atlanta and Cleveland Feds have not
written; CFA Institute has not answered our reply of 2026-11-14. The follow-ups
are a kickoff item of Phase 6 Step 5's task block, which carries them to the
first later step that runs on or after 2026-12-12; that step drafts one per
unanswered letter, sends each on the maintainer's word, and records it here.

**Followed up 2026-12-13 (Phase 6 Step 7):** the maintainer's mail, read again
through the helper since 2026-12-02, held no answer from the IMF, the Atlanta Fed,
the Cleveland Fed or CFA Institute. One follow-up each went to the IMF, the
Cleveland Fed and CFA Institute by email in the letter's own thread, and to the
Atlanta Fed through its GDPNow form. Each says that the site has launched, that
Pyeconomics LLC now operates it and that the source stays library-only until the
institution says otherwise; CFA Institute's links the public pages it asked to see.

The three emails said the site "remains free, with no advertising and nothing for
sale", which reads as permanent, while ROADMAP §5 plans optional paid features (a
Pro web tier, a metered API and later lines) and `/pro/` already previews their
prices. A correction went the same day in each thread: the site is free today,
Pyeconomics LLC plans optional paid features, it never charges for the
institution's data, and a grant limited to non-commercial use keeps that source out
of every paid feature; CFA Institute's adds that anything for exam candidates would
follow its Prep Provider rules first. The Atlanta Fed's form text said the same from
the start ("free today, and paid extras may come later"). Silence until 2027-01-12
closes each issue as "no answer", and the source stays library-only.

**Checked 2026-12-20 (Phase 6 Step 8): no new answer.** The maintainer's mail, read
through the helper since 2026-12-14 (Spam and Trash included), holds nothing new from
the IMF, the Cleveland Fed or CFA Institute; the Atlanta Fed's grant of 2026-12-14
is recorded above. The close-out is a kickoff item of Phase 6 Step 9's task block:
on or after 2027-01-12, read the mail again, close #311, #314 and #315 as "no
answer" if still silent, and record any reply here; a grant is its own
reclassification pull request.

**Letter 10 sent 2026-12-25 (Phase 7 Step 4),** to the CAIA Association, by email
from nathan.ramos.github@gmail.com on the maintainer's word, once they had accepted
ADR-0016 decision 7. Its follow-up is due from 2027-01-24: the first Phase 7 step
that runs on or after that day reads the mail, drafts the follow-up if there is no
answer, sends it on the maintainer's word and records it here. Letter 9, to GARP, has
not gone: it waits for the address on GARP's terms page, which the maintainer copies
from a browser, because no agent opens that site. Phase 7 Step 6's kickoff asks for
it.

## What each letter asks

Every letter describes pyeconomics the same way and asks about the same four uses,
leaving out a use that does not apply:

1. **Display** on pyeconomics.dev: the series in charts and in model results.
2. **Snapshots:** a daily copy, kept privately on the site's server, of only the
   series the models use, refreshed from the owner's published files, so the site
   never calls the owner's servers per visit.
3. **Downloads:** the same series and model results as CSV, Excel, Parquet, Arrow
   and JSON files, each carrying the attribution and the owner's notices.
4. **AI assistants:** passing the values, at the time of a request (never for
   training), to an AI assistant a visitor connects to the site through the Model
   Context Protocol.

Each offers the attribution the owner prescribes, says the site is non-commercial
at launch (free, no advertising, nothing sold), says values are never modified but
for percentages shown as decimals (labelled), and promises removal on request.

## The letters

### 1. Federal Reserve Bank of St. Louis: FRED® and ALFRED®

Email stlsFRED@stls.frb.org, the address FRED's legal page prefers for questions
about its data (its [contact form](https://fred.stlouisfed.org/contactus/), topic
"Permissions to use the Data", is the other route). FRED's terms forbid
storing or caching FRED content, and the Bank cannot grant permission for series
owned by third parties, so the letter asks only about what the Bank owns.

> **Subject:** Permission request: FRED and ALFRED data on a non-commercial, open-source model site
>
> Dear FRED team,
>
> I maintain pyeconomics, a free, open-source (Apache-2.0) Python library of economics and finance models with cited formulas and tested values (https://github.com/pyeconomics-dev/pyeconomics). Its users can read FRED and ALFRED series on their own computers through the FRED API, with their own API keys and under the FRED API Terms of Use; pyeconomics never stores or caches FRED content, and shows your required notice.
>
> We are preparing a website, pyeconomics.dev, that runs the same models in a browser and charts the data they use. It is non-commercial at launch: free, with no advertising and nothing for sale. The site serves only data whose owner allows a third-party service to display it, so it reads public series from the agencies that publish them and does not use FRED at all.
>
> We understand the Bank cannot grant permission for series owned by third parties. For data the Bank itself owns or compiles, above all the ALFRED vintages of series whose originators keep no history of revisions, may pyeconomics.dev:
>
> 1. display those series in charts and model results, with the citation you prescribe and a link to FRED;
> 2. keep a daily copy of only the series its models use on its own server, refreshed through the API, so it never calls FRED per visit;
> 3. offer those series and model results as downloadable files, each carrying the citation and your notice; and
> 4. pass those values, at the time of a request and never for training, to an AI assistant a visitor connects to the site?
>
> Separately, a user who runs pyeconomics on their own computer with their own FRED API key can connect their own AI assistant to it. May FRED content reach that assistant at the time of the user's request? It would never be used for training.
>
> We would never imply the Bank's endorsement, would use no FRED mark in a hostname, and would remove the data at once on request. If you can grant only some of these, or under conditions, we will follow them exactly; if we do not hear back, FRED stays available only on users' own computers.
>
> Thank you for FRED, and for considering this.
>
> Nathan Ramos, CFA
> Maintainer, pyeconomics
> nathan.ramos.github@gmail.com · https://github.com/pyeconomics-dev/pyeconomics

**Answer (2026-11-16).** The FRED team answered by email. Its emails ask not to be
quoted or attributed to the Federal Reserve System or the Bank, so this is our
summary, not a statement of the Bank's:

- FRED's terms do not permit indefinite storage, which refuses the daily copy
  (question 2).
- In a web application, users should reach only series tagged "Public Domain:
  Citation Requested". Each user should do so through a free FRED account and their
  own API key passed to the application.
- A series tagged "Copyrighted" needs its originating source's permission, which
  the Bank cannot give.
- Any reuse, even as material for a calculation, should cite both the originating
  source and FRED, with the date accessed. The work should state that it uses FRED
  but is not endorsed or certified by the Bank.
- The API allows 2 requests a second before it throttles, and no higher limit is
  licensed.
- On questions 3 to 5, the reply pointed to the prohibited uses in the terms and
  said nothing more.

**Outcome.** Declined for the hosted site as designed. `fred` stays library-only, and
pyeconomics.dev never serves FRED: no snapshot holds it, and the hosted site takes no
visitor's key (AGENTS.md, "Web rules"). The per-user-key route the reply describes is
already the library's and the local app's (`pyeconomics serve`), where a user's own
key reads FRED on their own computer, under their own acceptance of the terms.
Question 5 got no answer, so `llm_use` stays `forbidden`.

The library already follows the rest:

- FRED's notice appears verbatim (`FRED_NOTICE` in `providers/fred.py`).
- Each series' copyright tag sets its notice (`copyright_terms`).
- There is no cache path.
- The rate limits are 2 requests a second and 120 a minute.
- Every record keeps the retrieval time, which is the access date.

One gap remained. The attribution named FRED as the source, where FRED's terms say to
"cite the source of the data and note that it was accessed via FRED" (the
[legal page](https://fred.stlouisfed.org/legal/), read 2026-11-16). The fix for #346
(2026-11-16) makes each series' attribution name its originating source, then FRED.
For example: "Source: Bureau of Labor Statistics, retrieved from FRED®, Federal
Reserve Bank of St. Louis." The names come from FRED's own metadata (ADR-0011
decision 7, amended 2026-11-16). Issue #308 is closed as declined.

### 2. Kenneth R. French: the Data Library

Email kfrench@dartmouth.edu. The files are copyright Eugene F. Fama and Kenneth R.
French, and they draw on CRSP and, for the one-month bill, Ibbotson Associates and
ICE BofA, so the letter asks about the authors' rights and acknowledges the inputs.

> **Subject:** Permission request: Fama/French factor data on a non-commercial, open-source model site
>
> Dear Professor French,
>
> I maintain pyeconomics, a free, open-source (Apache-2.0) Python library of economics and finance models with cited formulas and tested values (https://github.com/pyeconomics-dev/pyeconomics). Its factor regression, asset pricing test and portfolio models can read files from your Data Library (the Fama/French 3 and 5 factors, the momentum factor, the 12 and 49 industry portfolios and the 25 size and book-to-market portfolios) on a user's own computer, fetched at run time with the attribution "Source: Eugene F. Fama and Kenneth R. French, Data Library" and your copyright line, and never bundled with the software.
>
> We are preparing a website, pyeconomics.dev, that runs the same models in a browser. It is non-commercial at launch: free, with no advertising and nothing for sale. The site serves only data whose owner allows it, so today those models there ask visitors for their own data instead.
>
> May pyeconomics.dev, with that attribution and a link to the Data Library:
>
> 1. display those returns in charts and model results;
> 2. keep a daily copy of only the files its models use on its own server, refreshed from your published files;
> 3. offer the returns its models use, and the models' results, as downloadable files, each carrying the attribution; and
> 4. pass those values, at the time of a request and never for training, to an AI assistant a visitor connects to the site?
>
> We know the files draw on CRSP and other sources; if your permission cannot cover those inputs, we would be grateful to know whom to ask. We would ask Professor Fama too if you prefer, would never imply endorsement, and would remove the data at once on request. If we do not hear back, the Data Library stays available only on users' own computers.
>
> Thank you for the Data Library, and for considering this.
>
> Nathan Ramos, CFA
> Maintainer, pyeconomics
> nathan.ramos.github@gmail.com · https://github.com/pyeconomics-dev/pyeconomics

**Answer (2026-11-13).** Professor French replied himself: "I'm sorry, but you
may not include the data in software you distribute."

**Follow-up (2026-11-13).** Our thanks told him that the site will not use his data,
that nothing we distribute contains it, and that the library's code downloads his
files from his site to a user's own computer when the user asks. It offered to remove
that download if he preferred. He answered: "That's all fine. Thanks. Please be
forewarned, this permission may be rescinded in the future."

**Outcome.** Declined. `ken_french` stays library-only and the hosted site never
serves it, so the live data of `asset_pricing.factor_regression`,
`asset_pricing.factor_model_tests`, `econometrics.garch`,
`portfolio.black_litterman` and `portfolio.risk_based_allocation` runs on a user's
own computer only. An audit the same day found the data in nothing we distribute:

- the wheels hold the provider's code, which downloads the files from his site at
  run time, on the user's machine;
- the provider's cassettes (in the sdist) are synthetic, as every library-only
  source's must be;
- the five models' golden cases cite papers, NIST StRD and identities; and
- their worked examples (on the site and in the app wheel) are invented or
  seeded-simulated values.

Keep it so: no file of his, or values copied from one, is ever committed,
packaged, cached on our servers or shown on the site. Issue #309 is closed as
declined.

The library's run-time download continues with his consent. If he rescinds it, open
an issue that day to retire the provider in the next release. Until that release
ships, users can switch the provider off with the `disabled_providers` setting
(`PYECONOMICS_DISABLED_PROVIDERS`).

### 3. Robert J. Shiller: US stock market data and the CAPE ratio

Email laurence.black@theindexstandard.com, the address Professor Shiller's Yale data
page gives "for questions or more information" (shillerdata.com publishes none). The
file's earnings and dividends are derived from S&P data, so the letter asks about
what the authors can grant.

> **Subject:** Permission request: the U.S. stock market and CAPE data on a non-commercial, open-source model site
>
> Dear Mr Black,
>
> I maintain pyeconomics, a free, open-source (Apache-2.0) Python library of economics and finance models with cited formulas and tested values (https://github.com/pyeconomics-dev/pyeconomics). Its CAPE and equity models can read Professor Shiller's "US Stock Price, Earnings and Dividends as well as Interest Rates and Cyclically Adjusted Price Earnings Ratio (CAPE) since 1871" (ie_data.xls) on a user's own computer, with the attribution "Source: Robert J. Shiller" and the notice the file carries. Professor Shiller's Yale data page names you for questions.
>
> We are preparing a website, pyeconomics.dev, that runs the same models in a browser. It is non-commercial at launch: free, with no advertising and nothing for sale. The site serves only data whose owner allows it, so today the CAPE model there asks visitors for their own data instead.
>
> May pyeconomics.dev, with that attribution, the file's notice and a link to shillerdata.com:
>
> 1. display the series in charts and model results;
> 2. keep a daily copy of only the columns its models use on its own server, refreshed from the published file;
> 3. offer those columns and the models' results as downloadable files, each carrying the attribution and notice; and
> 4. pass those values, at the time of a request and never for training, to an AI assistant a visitor connects to the site?
>
> We understand the earnings and dividends draw on S&P data; if a permission cannot cover them, we would be grateful to know whom to ask. We would never imply endorsement and would remove the data at once on request. If we do not hear back, the data stays available only on users' own computers.
>
> Thank you for considering this.
>
> Nathan Ramos, CFA
> Maintainer, pyeconomics
> nathan.ramos.github@gmail.com · https://github.com/pyeconomics-dev/pyeconomics

**Answer (2026-11-13).** Laurence Black, Index Advisor to Robert Shiller, replied
that they cannot give permission to show S&P data, because it belongs to S&P. He
named a licensing contact at S&P Dow Jones Indices, which answers the letter's
question of whom to ask. He added that the data file's structure will change
shortly (#324). A permission to publish covers its holder, not those who copy the
file, so the hosted site needs S&P's licence, not the authors'.

**Follow-up (2026-11-13).** We asked when the new file will be published, so that the
library's reader can follow it. He answered: "I would expect it to be in the next 2
months". That means by mid-January 2027. The fix for #324 (2026-11-15, before the
release candidate, Step 19) makes the provider read its columns by their header labels
and refuse a layout it does not know, so no frozen release reads a changed file
without noticing. When the new file appears, record a new cassette with
`scripts/record_cassettes.py` and update the labels in `providers/shiller.py` if they
were renamed.

**Outcome.** Declined. `shiller` stays library-only with no change: the library
still reads the file on a user's own computer, under that user's acceptance of the
terms, and the hosted site never serves it, so `equity.cape`'s live data runs
locally only. No S&P licence is sought. Redistributing licensed data is out of
scope in every phase (ROADMAP §6), and an index-data licence would cost money a
free site does not earn. Issue #310 is closed as declined.

### 4. International Monetary Fund

Email copyright@imf.org. The IMF's terms let users distribute its statistical data
with attribution, but ask for permission for commercial reuse and for automated bulk
download, and bar training language models without permission; a daily snapshot is
an automated download, so the letter asks for exactly that.

> **Subject:** Permission request: IMF statistical data on a non-commercial, open-source model site
>
> Dear IMF Permissions Manager,
>
> I maintain pyeconomics, a free, open-source (Apache-2.0) Python library of economics and finance models with cited formulas and tested values (https://github.com/pyeconomics-dev/pyeconomics). Its users can read IMF statistical data (for example the consumer price indices) through the IMF's SDMX API on their own computers, with the attribution "Source: International Monetary Fund, <database name>, <link to the dataset>".
>
> We are preparing a website, pyeconomics.dev, that runs the same models in a browser and charts the data they use. It is non-commercial at launch: free, with no advertising and nothing for sale. The site serves only data whose owner allows it, and your terms ask for permission for automated downloads, so it does not serve IMF data today.
>
> May pyeconomics.dev, with that attribution:
>
> 1. display IMF series in charts and model results;
> 2. download once a day, through the SDMX API, only the series its models use, and keep that copy privately on its own server, so it never calls the IMF per visit;
> 3. offer those series and the models' results as downloadable files, each carrying the attribution and the statement that the data is available free of charge from the IMF; and
> 4. pass those values, at the time of a request and never for training, to an AI assistant a visitor connects to the site?
>
> We would never alter the data except to show percentages as decimals, which we label, would never imply the IMF's endorsement, and would remove the data at once on request. If we do not hear back, IMF data stays available only on users' own computers.
>
> Thank you for considering this.
>
> Nathan Ramos, CFA
> Maintainer, pyeconomics
> nathan.ramos.github@gmail.com · https://github.com/pyeconomics-dev/pyeconomics

**Automatic reply (2026-11-13).** The copyright mailbox answered at once that
permission to reuse IMF content is cleared through the Copyright Clearance Center
(www.copyright.com). No person has answered. The source stays library-only, and the
follow-up on 2026-12-12 stands.

### 5. Federal Reserve Bank of Philadelphia: the RTDSM and the SPF

Email PHIL.SPF@phil.frb.org, with a copy to Casey.Ross@phil.frb.org, whom the SPF
documentation and the RTDSM page both name, for the Real-Time Data Research Center.
The Bank's terms allow informational, educational and research use only.

> **Subject:** Permission request: the Real-Time Data Set and the SPF on a non-commercial, open-source model site
>
> Dear Real-Time Data Research Center,
>
> I maintain pyeconomics, a free, open-source (Apache-2.0) Python library of economics and finance models with cited formulas and tested values (https://github.com/pyeconomics-dev/pyeconomics). Its policy-rule and forecasting models can read the Real-Time Data Set for Macroeconomists and the Survey of Professional Forecasters on a user's own computer, with the attribution "Source: Federal Reserve Bank of Philadelphia. Croushore and Stark (2001), A Real-Time Data Set for Macroeconomists."
>
> We are preparing a website, pyeconomics.dev, that runs the same models in a browser. It is non-commercial at launch: free, with no advertising and nothing for sale, and educational in purpose. Your terms allow informational, educational and research use; because a public website could be read as more than that, the site does not serve your data today.
>
> May pyeconomics.dev, with that attribution and a link to your pages:
>
> 1. display the RTDSM and SPF series its models use, in charts and model results;
> 2. keep a daily copy of only those series on its own server, refreshed from your published files;
> 3. offer those series and the models' results as downloadable files, each carrying the attribution; and
> 4. pass those values, at the time of a request and never for training, to an AI assistant a visitor connects to the site?
>
> We would never use the Bank's name to endorse anything, would remove the data at once on request, and would follow any conditions you set. If we do not hear back, your data stays available only on users' own computers.
>
> Thank you for the Real-Time Data Set and the SPF, and for considering this.
>
> Nathan Ramos, CFA
> Maintainer, pyeconomics
> nathan.ramos.github@gmail.com · https://github.com/pyeconomics-dev/pyeconomics

**Answer (2026-11-16).** Casey W. Ross, the Real-Time Data Operations Manager,
replied that the Bank's online terms of use and privacy notice "specify the
permissible use of our website's information, materials, or other content available
through it". That is the page the provider's `terms_url` already names. He granted
nothing beyond it. He added: "by scheduling daily downloads to our site, your IP
address runs the risk of being flagged as suspicious by our servers and blocked or
'rate-limited'."

**Outcome.** No grant, so `philadelphia_fed` stays library-only: a pointer to the
terms counts as silence does. The hosted site never serves the RTDSM or the SPF.

The warning applies only to the daily copy that question 2 asked about, and nothing
makes one:

- the snapshot set leaves the source out, because it is not hosted-safe;
- the daily heartbeat (`providers-heartbeat.yml`) asks only GitHub about the live
  run; and
- the one scheduled fetch is the weekly live check (`providers-live.yml`, Mondays).

A user's library downloads the files only when that user asks, and keeps them for
the provider's declared day (`ttl_seconds`). Keep it so: never schedule a daily
download of the Bank's files. Issue #312 is closed as declined.

### 6. Federal Reserve Bank of Atlanta: GDPNow

Send through the [GDPNow inquiry form](https://www.atlantafed.org/en/research-and-data/data/gdpnow/gdpnow-inquiry).
The GDPNow page grants reproduction "for personal and educational use only"; the
Bank's terms of use allow reproduction "not for commercial gain or monetary profit"
with attribution.

The form's Question field takes at most 512 characters, and its server refuses as
"invalid input" both a version with quotation marks, apostrophes, parentheses and a
slash and one naming the site's domain. So the form carried this plain 469-character
version of the letter below, submitted on 2026-11-12 (the page answered "You should
receive a response within 48 hours"); the full letter goes by email if the team asks
for detail:

> I maintain pyeconomics, a free and open source Python library of economics models, published on GitHub as pyeconomics-dev. May our non-commercial website display the GDPNow estimates in charts, keep a daily copy, offer them as downloads and pass them to an AI assistant a visitor connects, never for training, each credited to the Federal Reserve Bank of Atlanta, GDPNow? Until you allow it, GDPNow stays on the computers of our users only. Thank you. Nathan Ramos, CFA

The full letter:

> **Subject:** Permission request: GDPNow on a non-commercial, open-source model site
>
> Dear GDPNow team,
>
> I maintain pyeconomics, a free, open-source (Apache-2.0) Python library of economics and finance models with cited formulas and tested values (https://github.com/pyeconomics-dev/pyeconomics). It can read GDPNow's own estimates (the current estimate and the historical tracking workbook, never the Blue Chip forecasts) on a user's own computer, with the attribution "Source: Federal Reserve Bank of Atlanta, GDPNow."
>
> We are preparing a website, pyeconomics.dev, that runs models in a browser and charts the data they use. It is non-commercial at launch: free, with no advertising and nothing for sale. The GDPNow page permits reproduction for personal and educational use only, so the site does not serve GDPNow today.
>
> May pyeconomics.dev, with that attribution and a link to the GDPNow page:
>
> 1. display GDPNow's estimates in charts;
> 2. keep a daily copy of those estimates on its own server, refreshed from your published workbook;
> 3. offer the estimates as downloadable files, each carrying the attribution; and
> 4. pass them, at the time of a request and never for training, to an AI assistant a visitor connects to the site?
>
> We would never use the Bank's name to endorse anything, would send you a copy of any reproduced content if you wish, and would remove the data at once on request. If we do not hear back, GDPNow stays available only on users' own computers.
>
> Thank you for considering this.
>
> Nathan Ramos, CFA
> Maintainer, pyeconomics
> nathan.ramos.github@gmail.com · https://github.com/pyeconomics-dev/pyeconomics

**Answer (2026-12-14).** A lead digital product administrator at the Bank answered
our follow-up of 2026-12-13 by email:

> While the terms prohibit copying our copyrighted materials for commercial gain, they do not prohibit use of the information contained within the materials for personal profit. As long as it is consistent with the disclaimers on the terms of use page, your organization can use information from GDPNow for the purposes you describe below.

The answer also repeats the terms' disclaimer: the information is for general
informational purposes only, is not financial, investment, tax or legal advice,
and recommends no security. The follow-up it answers had said that the site is
free today and that paid extras may come later.

The grant is applied as written, and nothing more, in its own reclassification
pull request: the four uses only (charts, a daily copy, downloads, and an AI
assistant a visitor connects, never for training); each credited to the Federal
Reserve Bank of Atlanta, GDPNow; the information shown with the terms'
disclaimers (no warranty, provided as is; general information, not advice; no
recommendation of any security); the Bank's name never used as an endorsement;
and the data removed at once on request. Read against the terms of use
(https://www.atlantafed.org/terms-of-use) on 2026-12-15.
We thanked the Bank on 2026-12-15, in the same thread, confirming those terms.

### 7. Federal Reserve Bank of Cleveland: inflation expectations

Email public.information@clev.frb.org. Since the provider was classified (from the
Bank's 2022 terms: noncommercial, personal or educational use), the inflation
expectations page has added "This work by Federal Reserve Bank of Cleveland is
licensed under Creative Commons Attribution-ShareAlike 4.0 International" (read
2026-11-12). The letter asks the Bank to confirm that the licence covers the data
file, which would make the source hosted-safe under its terms.

> **Subject:** Question: does the CC BY-SA 4.0 licence cover the inflation expectations data file?
>
> Dear Public Information Office,
>
> I maintain pyeconomics, a free, open-source (Apache-2.0) Python library of economics and finance models with cited formulas and tested values (https://github.com/pyeconomics-dev/pyeconomics). It can read the Bank's inflation expectations, real interest rates and risk premia (the inflation-expectations workbook) on a user's own computer, with the attribution "Source: Federal Reserve Bank of Cleveland" and your suggested citation.
>
> The inflation expectations page now says the work is licensed under Creative Commons Attribution-ShareAlike 4.0 International, while the Bank's terms of use (last updated April 13, 2022) allow reproduction for noncommercial, personal or educational purposes. We are preparing a website, pyeconomics.dev, that runs models in a browser and charts the data they use; it is non-commercial at launch. Could you confirm:
>
> 1. whether the CC BY-SA 4.0 licence covers the data in the downloadable workbook, as well as the page; and
> 2. if it does, that pyeconomics.dev may display the series, keep a daily copy of them on its server, offer them as downloadable files and pass them to an AI assistant a visitor connects to the site, each with your citation, the licence named and the share-alike terms passed on?
>
> We would never use the Bank's name to endorse anything and would remove the data at once on request. Until we hear from you, the data stays available only on users' own computers.
>
> Thank you for considering this.
>
> Nathan Ramos, CFA
> Maintainer, pyeconomics
> nathan.ramos.github@gmail.com · https://github.com/pyeconomics-dev/pyeconomics

### 8. CFA Institute: the mark in URL paths and filter values

Email trademark@cfainstitute.org. CFA Institute's guidance answers "No" to the mark
in "a company name, product name, URL, email address, or social media handle", and
publishes no rule that tells a URL's path from its domain, so the site keeps neutral
slugs until it answers (ROADMAP §5 "CFA Institute marks and content"; ADR-0013
decisions 2 and 12).

> **Subject:** Question about the CFA® mark in URL paths on a non-affiliated open-source site
>
> Dear Legal Services Group,
>
> I am a CFA charterholder, and I maintain pyeconomics, a free, open-source (Apache-2.0) Python library of economics and finance models with cited formulas and tested values (https://github.com/pyeconomics-dev/pyeconomics). Its website, pyeconomics.dev, maps its models to the topic areas of the 2027 CFA® Program as factual tags that link to cfainstitute.org. It copies no curriculum content, sells no exam preparation, uses no logo, and carries this notice on every page: "CFA® and Chartered Financial Analyst® are trademarks owned by CFA Institute. pyeconomics is not affiliated with, endorsed by, or a Prep Provider of CFA Institute."
>
> Your trademark guidance answers "No" to using the marks in a URL. Today the site and its documentation therefore use neutral identifiers in their addresses, for example pyeconomics.dev/models/?level=1&topic=l1-fixed-income and docs.pyeconomics.dev/en/main/study-paths/analyst-program-2027/. Could you tell us:
>
> 1. whether we may use "cfa" in the path or query of a page address on our own domains, such as /study-paths/cfa-program-2027/ or ?syllabus=cfa-program-2027, for these factual mapping pages; and
> 2. whether you would prefer different wording for the notice above, such as "registered trademarks", which your website's footer uses?
>
> We will keep the neutral identifiers unless you say otherwise, and will follow any conditions you set.
>
> Thank you for your guidance.
>
> Nathan Ramos, CFA
> Maintainer, pyeconomics
> nathan.ramos.github@gmail.com · https://github.com/pyeconomics-dev/pyeconomics

**Answer (2026-11-13).** CFA Institute's trademark team asked two things before
answering, so that they can understand how pyeconomics maps its models to the CFA®
Program and what sources the mappings use:
- links to representative pages, with their topic-area references, formulas,
  descriptions, tested values, citations and study paths; and
- whether any formulas, descriptions, examples, test values, topic descriptions,
  Learning Outcome Statements, curriculum structure or other material on the site or
  in the repository is taken from, reproduced from or adapted from CFA Institute
  curriculum or other CFA Institute materials.

**Our reply.** An audit on 2026-11-14 found:
- `syllabi/analyst-program-2027.toml` holds only the 28 topic-area names and the three
  levels, from cfainstitute.org's public exam pages read on 2026-11-02, plus links to
  those pages and model ids. The mapping was drafted from those names and the model
  cards, and the maintainer approved it in full on 2026-11-02 (PR #240).
- The golden cases cite 41 papers, 32 official documents, 16 textbooks from independent
  publishers (none from the CFA Institute Investment Series), 4 NIST datasets and 96
  identities. `tests/golden/_citations.py` refuses a CFA Program source.
- Five models cite the *Financial Analysts Journal* article that first published their
  method: Black and Litterman (1992); Brinson, Hood and Beebower (1986); Kalotay,
  Williams and Fabozzi (1993), whose worked example the golden cases check; Beneish
  (1999); and Fuller and Hsia (1984). CFA Institute publishes the journal, so the reply
  names them.
- The letter's example study-path address has no page. The pages are
  `docs.pyeconomics.dev/en/main/study-paths/analyst-program-2027/level-<n>.html`.
- The model pages described the tags as topic areas "whose formulas this model
  implements", which could be read as implementing the curriculum's formulas. Both
  the documentation's model pages and the site's now say "topic areas this model
  relates to".

The reply went on 2026-11-14, in their thread, once PR #335 had put that wording live.
It links the three study-path pages, two model pages and the crosswalk file. It
offers screenshots of the site, which stays behind Access until the cutover. Until
CFA Institute answers, URL paths and filter values stay neutral slugs.

### 9. GARP: naming the FRM® program

Send to the address behind "Contact Legal Team" on GARP's terms of use, which a
person opens. Section 3 of those terms asks for prior written consent to use GARP's
name and trademarks, and section 7 refuses AI systems (ADR-0016 decision 7).

> **Subject:** Permission to name the FRM® program on the pyeconomics website
>
> To GARP's legal team,
>
> I maintain pyeconomics, an open-source (Apache-2.0) Python library of economics and finance formulas with published citations and tested values. Pyeconomics LLC operates it and its website, pyeconomics.dev. Both are free today, and we plan optional paid features later.
>
> We would like readers to find our formulas by the topic areas they study. Your terms of use ask for written consent before GARP's name or trademarks are used, so I am asking first. May we name GARP and the FRM® program in these four places?
>
> 1. A mapping file in our public code repository, which lists the names of the FRM® program's topic areas beside our own formulas.
> 2. A public page that counts which topic areas our formulas relate to.
> 3. Reading lists in our documentation, ordered by topic area.
> 4. Release notes, which may say that new formulas relate to some of the program's topic areas.
>
> What we would do in each:
>
> - Write the mark as you ask, with its symbol, and name GARP as its owner.
> - Carry a notice in the wording you prefer, for example: "FRM® and Financial Risk Manager® are trademarks owned by the Global Association of Risk Professionals. pyeconomics is not affiliated with, endorsed by, or reviewed by GARP."
> - Give one plain text link to the program's page on your site.
> - Use no logo, and never say "official", "approved" or "covers the exam".
> - Copy only the names of topic areas: no learning objective, reading, question or example.
>
> One more question. We write software with the help of AI coding assistants, and your terms do not allow your content to be given to AI systems. If I read the topic-area names on your site myself, may an assistant then work with those names in our files?
>
> We sell no exam preparation. If we ever plan a paid study product, we would ask you about it separately first.
>
> Our public planning documents already say that we hope to do this. Until you answer, our website, documentation and releases will not name GARP or the program, and we will follow any conditions you set.
>
> Thank you for considering this.
>
> Nathan Ramos, CFA
> Maintainer, pyeconomics
> nathan.ramos.github@gmail.com · https://github.com/pyeconomics-dev/pyeconomics

### 10. CAIA Association: naming the CAIA® program

Email member@caia.org. The Association's terms ask for permission "specifically for
each use" of its marks and prohibit deep links (ADR-0016 decision 7).

> **Subject:** Permission to name the CAIA® program on the pyeconomics website
>
> To the CAIA Association®,
>
> I maintain pyeconomics, an open-source (Apache-2.0) Python library of economics and finance formulas with published citations and tested values. Pyeconomics LLC operates it and its website, pyeconomics.dev. Both are free today, and we plan optional paid features later.
>
> We would like readers to find our formulas by the topic areas they study. Your terms ask for written permission for each use of your marks, so I am asking about each one first. May we name the CAIA Association® and the CAIA® program in these four places?
>
> 1. A mapping file in our public code repository, which lists the names of the CAIA® program's topic areas beside our own formulas.
> 2. A public page that counts which topic areas our formulas relate to.
> 3. Reading lists in our documentation, ordered by topic area.
> 4. Release notes, which may say that new formulas relate to some of the program's topic areas.
>
> What we would do in each:
>
> - Write the mark as you ask, with its symbol, and name the CAIA Association® as its owner.
> - Carry a notice in the wording you prefer, for example: "CAIA® and Chartered Alternative Investment Analyst® are trademarks owned by the CAIA Association®. pyeconomics is not affiliated with, endorsed by, or reviewed by the CAIA Association®."
> - Give one plain text link, to your home page only.
> - Use no logo, and never say "official", "approved" or "covers the exam".
> - Copy only the names of topic areas: no learning objective, reading, question or example.
>
> We sell no exam preparation. If we ever plan a paid study product, we would ask you about it separately first.
>
> Our public planning documents already say that we hope to do this. Until you answer, our website, documentation and releases will not name the CAIA Association® or the program, and we will follow any conditions you set.
>
> Thank you for considering this.
>
> Nathan Ramos, CFA
> Maintainer, pyeconomics
> nathan.ramos.github@gmail.com · https://github.com/pyeconomics-dev/pyeconomics
