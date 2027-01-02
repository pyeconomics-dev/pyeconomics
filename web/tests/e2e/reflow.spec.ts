// web/tests/e2e/reflow.spec.ts
// Every page reflows at 320 CSS pixels with its scrollbar drawn, and in a
// window 1,280 wide at 400% zoom (Phase 7 Step 5; the website review's finding
// 32; WCAG 2.2, 1.4.10). Headless Chromium hides scrollbars, and a scrollbar
// takes 15 of the 320 pixels on Windows and Linux, which is where the header
// ran off the page: this file's browser draws them (a browser's switches are
// set for a whole file). A page may still hold a formula, a table, code or a
// chart wider than the window, in a box of its own that scrolls. The narrow
// phones' widths, with each island loaded, are pages.spec.ts's.
import type { Page } from "@playwright/test";

import { SAMPLE } from "./sample.ts";
import { expect, pages, strayScroll, test } from "./support.ts";

test.use({ launchOptions: { ignoreDefaultArgs: ["--hide-scrollbars"] } });

/** How far a page is wider than its window, with the innermost boxes past its edge, or null when it fits. */
async function overflow(page: Page): Promise<string | null> {
  return page.evaluate(() => {
    const root = document.documentElement;
    if (root.scrollWidth <= root.clientWidth) return null;
    const reach = (element: Element) => {
      // A box that cuts its own words short (the trail's last crumb) reaches as far as its edge and no further.
      if (getComputedStyle(element).overflowX !== "visible") return element.getBoundingClientRect().right;
      const range = document.createRange();
      range.selectNodeContents(element);
      return Math.max(element.getBoundingClientRect().right, range.getBoundingClientRect().right);
    };
    // What a box scrolls or clips does not widen the page, so it is never the cause.
    const held = (element: Element) => {
      for (let box = element.parentElement; box && box !== document.body; box = box.parentElement) {
        if (getComputedStyle(box).overflowX !== "visible") return true;
      }
      return false;
    };
    const past = [...document.body.querySelectorAll("*")].filter((element) => reach(element) > root.clientWidth + 0.5 && !held(element));
    const innermost = past.filter((element) => !past.some((other) => other !== element && element.contains(other)));
    const names = innermost.slice(0, 3).map((element) => `${element.tagName.toLowerCase()}.${[...element.classList].join(".")}: ${(element.textContent ?? "").trim().slice(0, 40)}`);
    return `${String(root.scrollWidth)} of ${String(root.clientWidth)} pixels, ${names.join(" and ")}`;
  });
}

test("every page fits a window 320 pixels wide with its scrollbar drawn", async ({ page, context }) => {
  test.setTimeout(120_000);
  const waiting = pages();
  expect(waiting.length).toBeGreaterThan(250);
  const wide: string[] = [];
  let drawn = 0;
  // Four tabs share the list: the pages are read as built, before any island is in view.
  const tabs = [page, ...(await Promise.all([1, 2, 3].map(() => context.newPage())))];
  await Promise.all(
    tabs.map(async (tab) => {
      await tab.setViewportSize({ width: 320, height: 568 });
      for (let path = waiting.shift(); path !== undefined; path = waiting.shift()) {
        await tab.goto(path, { waitUntil: "load" });
        const found = await overflow(tab);
        if (found !== null) wide.push(`${path}: ${found}`);
        if ((await tab.evaluate(() => window.innerWidth - document.documentElement.clientWidth)) > 0) drawn += 1;
      }
    }),
  );
  expect(wide).toEqual([]);
  // The scrollbars were there, or this measured nothing more than pages.spec.ts does.
  expect(drawn).toBeGreaterThan(250);
});

test.describe("at 400% zoom of a window 1,280 by 1,024", () => {
  // What a page is given at 400%: a quarter of the pixels each way, four device pixels to each.
  test.use({ viewport: { width: 320, height: 256 }, deviceScaleFactor: 4 });

  for (const path of SAMPLE) {
    test(`page ${path} fits, with its islands loaded, and its header's controls are in view`, async ({ page, api }) => {
      await page.goto(path, { waitUntil: "load" });
      const right = await page.evaluate(() => document.documentElement.clientWidth);
      expect(right).toBeLessThan(320);
      const banner = page.getByRole("banner");
      for (const control of [
        banner.getByRole("link", { name: "pyeconomics" }),
        banner.getByRole("link", { name: "Search the site" }),
        banner.getByRole("button", { name: "Menu" }),
      ]) {
        const box = await control.boundingBox();
        expect(box?.x ?? -1).toBeGreaterThanOrEqual(0);
        expect((box?.x ?? 0) + (box?.width ?? 999)).toBeLessThanOrEqual(right);
        // Each is a primary control, here as at any width (ADR-0015 decision 9; targets.spec.ts).
        expect(box?.height ?? 0).toBeGreaterThanOrEqual(44);
      }
      // Each island in turn is brought into view, which is when it loads. (Not the whole page in steps: a page is
      // up to a hundred of these windows tall, and drawing it at four device pixels to each took 20 seconds.)
      const islands = page.locator("main astro-island");
      for (let index = 0; index < (await islands.count()); index += 1) {
        await islands.nth(index).evaluate((island) => (island.firstElementChild ?? island).scrollIntoView({ behavior: "instant" }));
        await page.waitForTimeout(100);
      }
      const calculator = page.locator("[data-calculator]");
      if ((await calculator.count()) > 0) {
        await calculator.first().scrollIntoViewIfNeeded();
        await expect(page.locator("[data-calculator][data-ready=true]").first()).toBeVisible();
      }
      await page.waitForLoadState("networkidle", { timeout: 5_000 }).catch(() => undefined);
      expect(await overflow(page), path).toBeNull();
      // The narrowest a calculator's lists are given: each scrolls within a height of its own.
      expect(await strayScroll(page), path).toEqual([]);
      expect(api.requests.every((request) => request.method === "GET")).toBe(true);
    });
  }
});
