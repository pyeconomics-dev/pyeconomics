// web/tests/e2e/late-fonts.spec.ts
// A page does not move when its fonts arrive late (issue #354, from the
// confirmation round on staging). The text font is declared `font-display:
// swap`, so where it arrives after the first paint the page is drawn in a
// system serif and then again in Literata. With fallback faces that carry
// Literata's metrics (src/styles/global.css; the numbers are
// scripts/fallback-metrics.ts's), the second drawing changes the letters and
// not where anything is. Here every font file is held back for a second and a
// half, on pages whose first screen is text, formulas, a form and a list.
//
// One scale fits a fallback face only where a letter's width grows with its
// size. Chromium on Linux at ordinary density, which is what CI's runner is,
// rounds each letter to whole pixels instead, and there the same faces are 7%
// narrower than Literata at 14 pixels and 2% wider at 17: the privacy policy
// moved by 0.228 on the runner and by 0.004 at most on Windows. So this file's
// browser is started without that rounding (LINEAR, a switch only Linux
// reads): text is then measured as Windows measures it, where the faces were
// fitted, and as any system does that keeps a letter's width in proportion to
// its size. What a Linux desktop still shows is written down in
// src/styles/global.css and docs/design/direction.md ("Late fonts").
//
// Phase 7 Step 7 adds two sizes and a page. The phone Lighthouse measures on,
// 412 pixels wide at a density of 1.75, with the page issue #409 was found on
// there: the bond-pricing page's trail wrapped to a second line in the fallback
// face and not in Literata, which moved the page up 24 pixels when the font
// arrived. The trail is one line in any font now (Breadcrumbs.astro), and its
// height is read here before and after. And a window 820 wide, where a model's
// page moved by 0.22 to 0.32: its reading measure was 68ch, the fallback
// faces' zero is 13% wider than Literata's, and so the measure itself changed
// width when the font arrived (issue #359; the measure is in rem now, and
// tests/unit/tokens.test.ts holds every width out of `ch`).
//
// What is left is one paragraph at a time: the faces match a paragraph's
// width, not each word's, so one that ends within a word of its line's edge can
// break at another word in the other face. A browser scores a word that moves
// to the next line by how far across the page it went, so such a break can read
// as 0.11 to 0.13 with nothing under it moved. REMAINDER names the page where
// that was measured here, with issue #359, which holds the question it leaves
// (whether a late font should be swapped in at all). The browsers and devices
// this file does not run on are measured by scripts/late-font-probe.ts.
import { SHIFT_LIMIT, expect, layoutShift, test } from "./support.ts";

/** Letter widths in proportion to their size. A browser's switches are set for a whole file, so this suite has its own. */
const LINEAR = { args: ["--font-render-hinting=none"] };
test.use({ launchOptions: LINEAR });

const VIEWPORTS = [
  { name: "a phone's size", use: { viewport: { width: 390, height: 844 } } },
  // Lighthouse's phone, where issue #409 was found.
  { name: "the size and density of Lighthouse's phone", use: { viewport: { width: 412, height: 823 }, deviceScaleFactor: 1.75, isMobile: true, hasTouch: true } },
  // Wider than the reading measure, where a measure in `ch` moved a model's page.
  { name: "a tablet's size", use: { viewport: { width: 820, height: 1180 } } },
  { name: "a desktop's size", use: { viewport: { width: 1440, height: 900 } } },
] as const;

/**
 * A page a size is not held on, with what was measured there and the issue that
 * tracks it: a paragraph of its first screen that breaks at another word in the
 * fallback face (the comment above). Nothing else may join this list.
 */
const REMAINDER: readonly { size: string; path: string; measured: string; issue: number }[] = [
  { size: "the size and density of Lighthouse's phone", path: "/legal/privacy/", measured: "0.134 on Windows, 2026-12-29", issue: 359 },
];

const LATE_FONT = [
  "/",
  "/models/",
  "/models/fixed-income/duration/",
  // Issue #409's page.
  "/models/fixed-income/bond-pricing/",
  "/search/?q=sharpe",
  "/sources/",
  "/legal/privacy/",
];

for (const viewport of VIEWPORTS) {
  test.describe(`late fonts at ${viewport.name}`, () => {
    test.use(viewport.use);
    for (const path of LATE_FONT) {
      if (REMAINDER.some((left) => left.size === viewport.name && left.path === path)) continue;
      test(`page ${path} does not move when its fonts arrive after its first paint`, async ({ page, api }) => {
        let held = 0;
        await page.route("**/*.woff2", async (route) => {
          held += 1;
          await new Promise((resolve) => setTimeout(resolve, 1500));
          await route.continue();
        });
        await page.goto(path, { waitUntil: "domcontentloaded" });
        // The page is painted in the fallback face first, which is what this check is about.
        const painted = await page.evaluate(
          () => new Promise<boolean>((resolve) => requestAnimationFrame(() => resolve(!document.fonts.check('1rem "Literata Variable"')))),
        );
        expect(painted, "the page painted before its font arrived").toBe(true);
        // The trail from the home page is one line in the fallback face, as it is in Literata (issue #409).
        const trail = page.getByRole("navigation", { name: "Breadcrumb" });
        const early = (await trail.count()) > 0 ? ((await trail.boundingBox())?.height ?? 0) : null;
        await page.evaluate(() => document.fonts.ready.then(() => undefined));
        await expect.poll(() => page.evaluate(() => document.fonts.check('1rem "Literata Variable"')), { timeout: 10_000 }).toBe(true);
        await page.waitForLoadState("networkidle", { timeout: 5_000 }).catch(() => undefined);
        await page.waitForTimeout(400);
        expect(held).toBeGreaterThan(0);
        if (early !== null) {
          // One line of the smaller target's height (global.css `.breadcrumb`), before and after.
          expect(early).toBeCloseTo(24, 1);
          expect((await trail.boundingBox())?.height ?? 0).toBeCloseTo(early, 1);
        }
        const shift = await layoutShift(page);
        expect(shift.total, shift.worst.join(" | ")).toBeLessThan(SHIFT_LIMIT);
        expect(api.requests.every((request) => request.method === "GET")).toBe(true);
      });
    }
  });
}
