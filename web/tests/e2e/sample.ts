// web/tests/e2e/sample.ts
// The pages the slower end-to-end checks run on (pages.spec.ts: axe, the
// keyboard, the narrow widths; reflow.spec.ts: 400% zoom): decision 19's pages
// that exist, a model page per cost class, a bound model, models with a chart,
// a problem page, the legal pages and the 404 page.
export const NOT_FOUND = "/no-such-page/";

/** The sample, each with why it is in it. */
export const SAMPLE = [
  "/",
  "/models/",
  "/models/fixed-income/",
  // light, and decision 19's
  "/models/fixed-income/bond-pricing/",
  "/models/foundations/time-value/",
  // instant and bound, decision 19's
  "/models/macro/policy-rule/",
  // heavy, bound and with a chart, decision 19's
  "/models/econometrics/garch/",
  // instant, reads no data
  "/models/derivatives/black-scholes-merton/",
  // a planned section's empty state
  "/models/micro/",
  "/search/",
  "/data/",
  "/data/us/unemployment/rate/",
  "/coverage/",
  // light, with a chart
  "/models/econometrics/ols/",
  "/problems/",
  "/problems/invalid-input/",
  // Step 15's sign-up forms and the Pro preview
  "/newsletter/",
  "/pro/",
  // Step 16's legal and trust pages: decision 19's two, and the terms
  "/legal/privacy/",
  "/sources/",
  "/legal/terms/",
  // Step 18's round 2: who runs the site, and how to connect an assistant
  "/about/",
  "/assistants/",
  NOT_FOUND,
];
