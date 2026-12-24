// web/tests/e2e/pages.spec.ts
// Every page the build wrote, and the 404 page, served as Cloudflare serves
// them: decision 9's headers, the layout's notices and landmarks, and no
// inline style, and no executable inline script but the island runtime the
// policy hashes (every page has the header's search island). A sample (decision 19's pages that exist, a model page per
// cost class, a bound model, models with a chart, and a problem page) is also
// checked for a skip link with a visible focus, no WCAG 2.2 AA violation under
// axe in light and dark, and no Content Security Policy violation or console
// error; the calculator's own states (before and after a run) are axe-checked
// in calculator.spec.ts.
import AxeBuilder from "@axe-core/playwright";

import { hashSource } from "../../scripts/headers.ts";
import { AS_IS_NOTICE, CFA_NOTICE, FOOTER_LINKS } from "../../src/lib/links.ts";
import { expect, headerPolicy, pages, test } from "./support.ts";

const AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const NOT_FOUND = "/no-such-page/";

/** The pages axe and the keyboard checks run on. */
const SAMPLE = [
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

/**
 * The widths no page may scroll sideways at: 320 pixels is what a window 1,280
 * wide shows at 400% zoom (WCAG 2.2, 1.4.10 Reflow), 390 and 412 are phones.
 */
const NARROW = [
  { width: 320, height: 568 },
  { width: 390, height: 844 },
  { width: 412, height: 915 },
] as const;

/**
 * The 320-pixel check was added before the site passed it (Phase 7 Step 2, the
 * review's finding 32): the header is wider than the window there, so every
 * page is. Each page fails as expected until Phase 7 Step 5 makes the header
 * reflow; a page that starts to fit fails its expectation, so its path joins
 * REFLOWS_AT_320 with the change that fixed it, and Step 5 ends with both gone.
 */
const REFLOW_PENDING = "the header is wider than 320 pixels: docs/design/phase07-findings.md, finding 32 (Phase 7 Step 5)";
const REFLOWS_AT_320: readonly string[] = [];

test("the sample pages all exist in the build", () => {
  const built = pages();
  for (const path of SAMPLE.filter((p) => p !== NOT_FOUND)) expect(built, path).toContain(path);
});

for (const path of [...pages(), NOT_FOUND]) {
  test(`page ${path} sends decision 9's headers and carries the layout`, async ({ page }) => {
    const response = await page.goto(path);
    expect(response?.status()).toBe(path === NOT_FOUND ? 404 : 200);
    const headers = response?.headers() ?? {};
    const policy = headers["content-security-policy"] ?? "";
    expect(policy).toBe(headerPolicy());
    expect(policy).toContain("frame-ancestors 'none'");
    expect(policy).not.toMatch(/'unsafe-inline'|'unsafe-eval'/);
    expect(headers["strict-transport-security"]).toBe("max-age=63072000; includeSubDomains; preload");
    expect(headers["x-content-type-options"]).toBe("nosniff");
    expect(headers["referrer-policy"]).toBe("strict-origin-when-cross-origin");
    expect(headers["cross-origin-opener-policy"]).toBe("same-origin");
    expect(headers["permissions-policy"]).toContain("camera=()");

    await expect(page.getByRole("banner")).toBeVisible();
    await expect(page.getByRole("main")).toBeVisible();
    const footer = page.getByRole("contentinfo");
    await expect(footer.getByText(CFA_NOTICE, { exact: true })).toBeVisible();
    await expect(footer.getByText(AS_IS_NOTICE, { exact: true })).toBeVisible();
    for (const link of FOOTER_LINKS) {
      await expect(footer.getByRole("link", { name: link.label, exact: true })).toHaveAttribute("href", link.href);
    }
    expect(await page.locator("[style]").count()).toBe(0);
    // Inline scripts: the JSON-LD, which no browser executes, and the islands'
    // runtime (the header's search box on every page), whose every script the
    // policy hashes.
    const inline = await page.locator('script:not([src]):not([type="application/ld+json"])').allTextContents();
    expect(inline.length).toBeGreaterThan(0);
    for (const text of inline) expect(policy).toContain(hashSource(text));
  });
}

for (const path of SAMPLE) {
  test.describe(`sample page ${path}`, () => {
    test("has a skip link to the main content and a visible focus", async ({ page }) => {
      await page.goto(path);
      await page.keyboard.press("Tab");
      const skip = page.getByRole("link", { name: "Skip to content" });
      await expect(skip).toBeFocused();
      await expect(skip).toBeVisible();
      const outline = await skip.evaluate((element) => getComputedStyle(element).outlineStyle);
      expect(outline).not.toBe("none");
      await page.keyboard.press("Enter");
      await expect(page.locator("main#main")).toBeFocused();
    });

    // An island may ask the server's mode (GET /version), which only `api` answers here.
    test("passes axe at WCAG 2.2 AA with no policy violation or console error", async ({ page, api, watch }) => {
      // The site follows the system's colour scheme, so both are checked.
      for (const colorScheme of ["light", "dark"] as const) {
        await page.emulateMedia({ colorScheme });
        await page.goto(path);
        await page.waitForLoadState("load");
        const results = await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze();
        expect(results.violations.map((violation) => `${colorScheme} ${violation.id}: ${violation.help}`)).toEqual(
          [],
        );
      }
      expect(watch.violations).toEqual([]);
      // Chromium logs the 404 page's own status as a resource error.
      const errors = watch.errors.filter((text) => !(path === NOT_FOUND && /404/.test(text)));
      expect(errors).toEqual([]);
      // A page view sends the API nothing, but for a concept's page, whose
      // chart reads its one series when it comes into view (Step 18).
      for (const request of api.requests) {
        expect(path, request.url).toMatch(/^\/data\/.+/);
        expect(`${request.method} ${request.url}`).toMatch(/^GET \/v1\/series\/[a-z0-9_.]+\?/);
      }
    });

    // Phase 5 Step 17's round 0: pages scrolled sideways on a phone, where a
    // long formula, code sample, table or link widened the page. Wide content
    // scrolls or wraps in its own box. The islands load first, with what they
    // ask the API for: a concept's chart and its citation, which Step 18's
    // round 2 found four pixels too wide, are there only once its series is
    // (so `api`, which answers it). Phase 7 Step 2 added 412 pixels (issue
    // #409's phone) and 320 (WCAG 2.2's reflow width: NARROW).
    for (const size of NARROW) {
      test(`does not scroll sideways at ${String(size.width)} pixels`, async ({ page, api }) => {
        test.fail(size.width === 320 && !REFLOWS_AT_320.includes(path), REFLOW_PENDING);
        await page.setViewportSize(size);
        await page.goto(path);
        await page.waitForLoadState("load");
        const height = await page.evaluate(() => document.documentElement.scrollHeight);
        for (let y = 0; y < height; y += 800) {
          await page.evaluate((top) => window.scrollTo(0, top), y);
          await page.waitForTimeout(100);
        }
        await page.waitForLoadState("networkidle", { timeout: 5_000 }).catch(() => undefined);
        await page.waitForTimeout(300);
        const widths = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]);
        expect(widths[0], path).toBeLessThanOrEqual(widths[1] ?? 0);
        expect(api.requests.every((request) => request.method === "GET")).toBe(true);
      });
    }

    // Issue #319's class: a box scrolls vertically only when it is given a
    // maximum height (a code panel). Any other box that overflows by a few
    // pixels shows a stray scrollbar where scrollbars are always drawn
    // (Windows), which headless Chromium hides, so the boxes are measured.
    test("no box scrolls vertically unless it has a maximum height", async ({ page }) => {
      await page.goto(path);
      await page.waitForLoadState("load");
      const stray = await page.evaluate(() =>
        [...document.querySelectorAll("body *")]
          .filter((element) => {
            const style = getComputedStyle(element);
            return (
              ["auto", "scroll"].includes(style.overflowY) &&
              style.maxHeight === "none" &&
              element.scrollHeight > element.clientHeight + 1
            );
          })
          .map((element) => `${element.tagName.toLowerCase()}.${[...element.classList].join(".")}`),
      );
      expect(stray).toEqual([]);
    });
  });
}

// Phase 5 Step 18's round 2: a model's variables tables were four columns that
// ran off a phone's screen, so a description was read only by scrolling its
// table sideways. On a phone each is two columns, and every description is in
// view: the bug class is a reference table whose last column is off the screen.
for (const path of ["/models/performance/risk-adjusted/", "/models/fixed-income/duration/", "/models/macro/policy-rule/"]) {
  test(`${path}: the variables tables fit a phone, each description in view`, async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(path);
    const found = await page.evaluate(() => {
      for (const details of document.querySelectorAll("details.variables-group")) (details as HTMLDetailsElement).open = true;
      const width = document.documentElement.clientWidth;
      return [...document.querySelectorAll("table[data-variables]")].map((table) => {
        const region = table.parentElement;
        const descriptions = [...table.querySelectorAll("tbody td:last-child")].map((cell) => cell.getBoundingClientRect());
        return {
          caption: table.querySelector("caption")?.textContent ?? "",
          scrolls: (region?.scrollWidth ?? 0) > (region?.clientWidth ?? 0) + 1,
          // A description is read where it stands: inside the screen and wide enough for words.
          hidden: descriptions.filter((box) => box.right > width + 1 || box.width < 120).length,
          rows: descriptions.length,
        };
      });
    });
    expect(found.length).toBeGreaterThan(1);
    for (const table of found) {
      expect(table.rows, table.caption).toBeGreaterThan(0);
      expect(table.scrolls, table.caption).toBe(false);
      expect(table.hidden, table.caption).toBe(0);
    }
    // From 640 pixels the table has its unit and bounds columns again.
    await page.setViewportSize({ width: 1280, height: 900 });
    await expect(page.locator("table[data-variables]").first().getByRole("columnheader")).toHaveText(["Name", "Unit", "Bounds", "Description"]);
  });
}

test("formulas render as MathML with no inline style", async ({ page }) => {
  for (const path of ["/", "/models/fixed-income/duration/"]) {
    await page.goto(path);
    const math = page.locator(".katex math");
    await expect(math.first()).toBeAttached();
    expect(await page.locator(".katex [style], .katex-html").count()).toBe(0);
  }
});

// Issue #319: a display formula scrolls sideways only. Headless Chromium hides
// scrollbars, so the check reads the boxes, not the bars: no vertical
// scrolling, and nothing clipped by the rule that prevents it.
test("display formulas never scroll vertically and are not clipped", async ({ page }) => {
  for (const path of ["/models/equity/cape/", "/models/fixed-income/duration/"]) {
    await page.goto(path);
    const boxes = await page.locator(".katex:has(> math[display='block'])").evaluateAll((elements) =>
      elements.map((element) => ({
        overflowY: getComputedStyle(element).overflowY,
        spare: element.clientHeight - element.scrollHeight,
      })),
    );
    expect(boxes.length, path).toBeGreaterThan(0);
    for (const box of boxes) {
      expect(box.overflowY, path).toBe("hidden");
      expect(box.spare, path).toBeGreaterThanOrEqual(0);
    }
  }
});

// Issue #350, from round 3's phone evaluator: a formula wider than a phone's
// screen was read by swiping it sideways in its own box, and 54 of the 194
// were. A browser breaks no line of MathML, so where a formula breaks is its
// author's choice: a long one is written over two lines (an `aligned`
// environment) or as two formulas. Every model's page is opened at a phone's
// width, and no display formula may need more than the plate that holds it.
// The runner's Chromium rounds letters to whole pixels and Windows' does not,
// so a formula a few pixels inside the plate on one is outside it on the
// other: keep one a dozen pixels inside.
//
// A formula over two lines is a table, and its rows line up only where the
// stylesheet says how (2026-11-18, when the visual baselines were first looked
// at): Chromium's MathML has no `columnalign` and centres every cell, so a
// left side stood apart from its "=" and the second line began to the left of
// the first. Each cell of each such table is measured against the alignment
// KaTeX wrote for its column, so an alignment global.css has no rule for
// fails here.
test("no model's formula is wider than a phone's screen, and a formula over two lines is aligned", async ({ page }) => {
  test.setTimeout(240_000);
  await page.setViewportSize({ width: 390, height: 844 });
  const models = pages().filter((path) => /^\/models\/[^/]+\/[^/]+\/$/.test(path));
  expect(models.length).toBeGreaterThan(0);
  const wide: string[] = [];
  const crooked: string[] = [];
  let tables = 0;
  for (const path of models) {
    await page.goto(path, { waitUntil: "load" });
    await page.evaluate(() => document.fonts.ready.then(() => undefined));
    const boxes = await page
      .locator("#formula .katex:has(> math[display='block'])")
      .evaluateAll((elements) => elements.map((element) => ({ needs: element.scrollWidth, has: element.clientWidth })));
    expect(boxes.length, path).toBeGreaterThan(0);
    boxes.forEach((box, index) => {
      if (box.needs > box.has) wide.push(`${path} formula ${String(index + 1)}: ${String(box.needs)} of ${String(box.has)} pixels`);
    });
    const rows = await page.locator("#formula mtable[columnalign]").evaluateAll((found) =>
      found.map((table) => {
        const wanted = (table.getAttribute("columnalign") ?? "").split(/\s+/).filter(Boolean);
        const off: string[] = [];
        table.querySelectorAll(":scope > mtr").forEach((row, rowIndex) => {
          row.querySelectorAll(":scope > mtd").forEach((cell, column) => {
            const content = cell.firstElementChild?.getBoundingClientRect();
            if (!content || content.width === 0) return;
            const style = getComputedStyle(cell);
            const box = cell.getBoundingClientRect();
            const left = box.left + Number.parseFloat(style.paddingLeft);
            const right = box.right - Number.parseFloat(style.paddingRight);
            // KaTeX repeats the last alignment for any column past the list.
            const align = wanted[Math.min(column, wanted.length - 1)] ?? "center";
            const gap = align === "left" ? content.left - left : align === "right" ? right - content.right : (content.left + content.right - left - right) / 2;
            if (Math.abs(gap) > 1.5) off.push(`row ${String(rowIndex + 1)} column ${String(column + 1)} is ${String(Math.round(gap))} pixels off ${align}`);
          });
        });
        return off;
      }),
    );
    tables += rows.length;
    rows.forEach((off, index) => {
      off.forEach((line) => crooked.push(`${path} table ${String(index + 1)}: ${line}`));
    });
  }
  expect(wide).toEqual([]);
  // Some model writes a formula over two lines, or this measures nothing.
  expect(tables).toBeGreaterThan(0);
  expect(crooked).toEqual([]);
});

test("a model page loads no script file until its calculator is in view, and its JSON-LD is not executed", async ({
  page,
  watch,
}) => {
  const loaded: string[] = [];
  page.on("request", (request) => {
    if (request.resourceType() === "script") loaded.push(new URL(request.url()).pathname);
  });
  await page.goto("/models/macro/policy-rule/");
  await page.waitForLoadState("load");
  expect(await page.locator("script[src]").count()).toBe(0);
  expect(loaded).toEqual([]);
  const block = await page.locator('script[type="application/ld+json"]').textContent();
  expect((JSON.parse(block ?? "{}") as { "@type"?: string })["@type"]).toBe("WebPage");
  expect(watch.violations).toEqual([]);
});

test("the policy blocks an inline script, and the listener sees it", async ({ page, watch }) => {
  await page.goto("/");
  await page.evaluate(() => {
    const script = document.createElement("script");
    script.textContent = "document.body.dataset.injected = 'yes';";
    document.body.append(script);
  });
  await expect.poll(() => watch.violations.length).toBeGreaterThan(0);
  expect(watch.violations[0]?.directive).toMatch(/^script-src/);
  expect(await page.locator("body").getAttribute("data-injected")).toBeNull();
});

test("hashed build assets are immutable", async ({ page, request }) => {
  await page.goto("/");
  const stylesheet = await page.locator('link[rel="stylesheet"]').first().getAttribute("href");
  expect(stylesheet).toMatch(/^\/_astro\//);
  const response = await request.get(stylesheet ?? "");
  expect(response.headers()["cache-control"]).toBe("public, max-age=31536000, immutable");
});
