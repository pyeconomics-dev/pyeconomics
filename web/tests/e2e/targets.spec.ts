// web/tests/e2e/targets.spec.ts
// Targets, focus and the keyboard (Phase 7 Step 7; ADR-0015 decision 9; the
// website review's finding 33), on the sample pages with their islands loaded,
// at a desktop's width and at a phone's two:
//
// - A primary control, one a task depends on (the header's links and menu
//   button, a menu's items, every field, select, choice and button, a link that
//   acts as a button, copy and download, tabs, filters and paging), answers
//   over at least 44 by 44 CSS pixels. A checkbox or a radio button is measured
//   with its label, which is what answers a press.
// - Every other target is at least 24 by 24, or a circle of 24 across, centred
//   on it, meets no other target and no other such circle (WCAG 2.2, 2.5.8). A
//   link inside a sentence is exempt, as the criterion exempts it.
// - Every field is the kit's `control`, and every checkbox and radio button
//   sits in the kit's `choice`: what a class under src/ cannot show
//   (tests/unit/kit.test.ts holds the classes).
// - Each target shows a focus indicator in both themes: an outline at least two
//   pixels wide, at 3:1 or more against the ground it is drawn on.
// - A menu closes on Escape and returns focus to what opened it: the header's
//   menu, which is the platform's popover, and the search box's list.
// - The first Tab reaches the skip link, itself a primary control when it is
//   shown, and it moves focus to the main landmark.
// - Code is drawn as the characters written: ligatures are off in a model
//   page's snippets and in a code sample (the baseline's B2, issue #565).
import type { Page } from "@playwright/test";

import { contrastRatio, type Rgba } from "@/lib/contrast";

import { NOT_FOUND, SAMPLE } from "./sample.ts";
import { expect, test } from "./support.ts";

/** A primary control's side, and every other target's, in CSS pixels (--target-primary, --target-min). */
const PRIMARY_SIDE = 44;
const OTHER_SIDE = 24;
/** Half a pixel for a box a browser rounds. */
const SLACK = 0.5;

/** What a task depends on (ADR-0015 decision 9's list, as selectors). */
const PRIMARY = [
  "header a[href]",
  "header button",
  "[popover] a[href]",
  "[popover] button",
  "input:not([type=hidden])",
  "select",
  "textarea",
  "button",
  "[role=button]",
  "[role=tab]",
  "a.button",
  "a[download]",
].join(", ");

/** Everything that answers a pointer: the primary controls, and every link, disclosure and box that takes focus. */
const TARGETS = `${PRIMARY}, a[href], summary, [tabindex]:not([tabindex="-1"])`;

const SIZES = [
  { name: "a desktop", width: 1440, height: 900 },
  { name: "a phone", width: 390, height: 844 },
  { name: "the narrowest phone", width: 320, height: 568 },
] as const;

interface Target {
  name: string;
  primary: boolean;
  /** A link among the words of a sentence. */
  sentence: boolean;
  left: number;
  top: number;
  width: number;
  height: number;
}

interface Focused {
  name: string;
  style: string;
  width: number;
  /** The outline's colour and the ground's, as the browser paints them: red, green, blue, alpha. */
  colour: number[];
  ground: number[];
}

/** Scroll the page through, so every island loads, and wait for each to be ready. */
async function settle(page: Page): Promise<void> {
  await page.waitForLoadState("load");
  const height = await page.evaluate(() => document.documentElement.scrollHeight);
  for (let y = 0; y < height; y += 600) {
    await page.evaluate((top) => window.scrollTo({ top, behavior: "instant" }), y);
    await page.waitForTimeout(60);
  }
  await page.waitForLoadState("networkidle", { timeout: 5_000 }).catch(() => undefined);
  // An island that hydrates when it comes into view keeps `ssr` until it has; the header's search box waits for a visitor.
  await expect
    .poll(() => page.evaluate(() => document.querySelectorAll('astro-island[ssr][client="visible"], astro-island[ssr][client="load"]').length), { timeout: 20_000 })
    .toBe(0);
  for (const ready of ['[data-calculator]:not([data-ready="true"])', '[data-series-explorer]:not([data-hydrated="true"])']) {
    await expect(page.locator(ready)).toHaveCount(0, { timeout: 20_000 });
  }
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: "instant" }));
  await page.waitForTimeout(150);
}

/** Every target a visitor can see, with its box in the page's own coordinates. */
async function survey(page: Page): Promise<Target[]> {
  return page.evaluate(
    ({ primary, targets }) => {
      const seen = (element: Element): boolean => {
        const box = element.getBoundingClientRect();
        return element.checkVisibility({ visibilityProperty: true }) && box.width > 1 && box.height > 1;
      };
      const name = (element: Element): string => {
        const words = (element.getAttribute("aria-label") ?? element.textContent ?? "").replaceAll(/\s+/g, " ").trim().slice(0, 32);
        const mark = element.id ? `#${element.id}` : [...element.classList].slice(0, 2).map((part) => `.${part}`).join("");
        const type = element instanceof HTMLInputElement ? `[type=${element.type}]` : "";
        return `${element.tagName.toLowerCase()}${type}${mark}${words ? ` "${words}"` : ""}`;
      };
      /** Words of the link's own block that belong to no target: a link among them is in a sentence. */
      const sentence = (element: Element): boolean => {
        if (!(element instanceof HTMLAnchorElement) || getComputedStyle(element).display !== "inline") return false;
        let block = element.parentElement;
        while (block && getComputedStyle(block).display.startsWith("inline")) block = block.parentElement;
        if (!block) return false;
        const walker = document.createTreeWalker(block, NodeFilter.SHOW_TEXT);
        let words = "";
        for (let node = walker.nextNode(); node; node = walker.nextNode()) {
          if (!node.parentElement?.closest("a, button, summary")) words += node.textContent ?? "";
        }
        return /[\p{L}\p{N}]{2,}/u.test(words);
      };
      const found: Target[] = [];
      for (const element of document.querySelectorAll(targets)) {
        if (!seen(element)) continue;
        let box = element.getBoundingClientRect();
        let { left, top, right, bottom } = box;
        // A checkbox or a radio button answers over its label too.
        if (element instanceof HTMLInputElement && (element.type === "checkbox" || element.type === "radio")) {
          for (const label of element.labels ?? []) {
            if (!seen(label)) continue;
            box = label.getBoundingClientRect();
            left = Math.min(left, box.left);
            top = Math.min(top, box.top);
            right = Math.max(right, box.right);
            bottom = Math.max(bottom, box.bottom);
          }
        }
        found.push({
          name: name(element),
          primary: element.matches(primary),
          sentence: sentence(element),
          left: left + window.scrollX,
          top: top + window.scrollY,
          width: right - left,
          height: bottom - top,
        });
      }
      return found;
    },
    { primary: PRIMARY, targets: TARGETS },
  );
}

/** The primary controls under 44 pixels a side, and the other targets under 24 with too little room. */
function tooSmall(targets: readonly Target[]): string[] {
  const size = (target: Target) => `${String(Math.round(target.width))} by ${String(Math.round(target.height))}`;
  const centre = (target: Target) => ({ x: target.left + target.width / 2, y: target.top + target.height / 2 });
  const small = (target: Target) => target.width < OTHER_SIDE - SLACK || target.height < OTHER_SIDE - SLACK;
  const found: string[] = [];
  for (const target of targets) {
    if (target.primary) {
      if (target.width < PRIMARY_SIDE - SLACK || target.height < PRIMARY_SIDE - SLACK) found.push(`primary ${target.name}: ${size(target)}`);
      continue;
    }
    if (target.sentence || !small(target)) continue;
    // WCAG 2.2, 2.5.8, "Spacing": a 24 pixel circle centred on it meets no other target and no other such circle.
    const { x, y } = centre(target);
    for (const other of targets) {
      if (other === target) continue;
      // One inside the other (a link in a region that takes focus) is one place to press.
      const inside = (a: Target, b: Target) => a.left >= b.left - SLACK && a.top >= b.top - SLACK && a.left + a.width <= b.left + b.width + SLACK && a.top + a.height <= b.top + b.height + SLACK;
      if (inside(target, other) || inside(other, target)) continue;
      const near = small(other) && !other.primary
        ? Math.hypot(centre(other).x - x, centre(other).y - y) < OTHER_SIDE - SLACK
        : Math.hypot(Math.max(other.left - x, 0, x - (other.left + other.width)), Math.max(other.top - y, 0, y - (other.top + other.height))) < OTHER_SIDE / 2 - SLACK;
      if (near) {
        found.push(`${target.name}: ${size(target)}, with ${other.name} inside its 24 pixel circle`);
        break;
      }
    }
  }
  return found;
}

/** A colour as focusRings reads it off the page: red, green, blue and alpha, each from 0 to 255. */
function colour(channels: readonly number[]): Rgba {
  const [r = 0, g = 0, b = 0, a = 255] = channels;
  return { r: r / 255, g: g / 255, b: b / 255, a: a / 255 };
}

/** Give each target the keyboard's focus and read the indicator it draws, and the ground it is drawn on. */
async function focusRings(page: Page): Promise<Focused[]> {
  return page.evaluate((targets) => {
    // A computed colour is in whatever space it was written in (oklch, oklab, rgb): a canvas paints it, and its pixel is read.
    const canvas = document.createElement("canvas");
    canvas.width = 1;
    canvas.height = 1;
    const context = canvas.getContext("2d", { willReadFrequently: true });
    const painted = (text: string): number[] => {
      if (!context) throw new Error("no canvas to read a colour with");
      context.clearRect(0, 0, 1, 1);
      context.fillStyle = text;
      context.fillRect(0, 0, 1, 1);
      return [...context.getImageData(0, 0, 1, 1).data];
    };
    const ground = (element: Element): number[] => {
      for (let at = element.parentElement; at; at = at.parentElement) {
        const background = painted(getComputedStyle(at).backgroundColor);
        if ((background[3] ?? 0) === 255) return background;
      }
      // The canvas: a page whose root paints nothing is drawn on the scheme's own ground.
      return matchMedia("(prefers-color-scheme: dark)").matches ? [0, 0, 0, 255] : [255, 255, 255, 255];
    };
    const found: Focused[] = [];
    for (const element of document.querySelectorAll<HTMLElement>(targets)) {
      const box = element.getBoundingClientRect();
      if (!element.checkVisibility({ visibilityProperty: true }) || box.width <= 1 || box.height <= 1) continue;
      if (element.matches(":disabled")) continue;
      // `focusVisible` asks for the indicator the keyboard gets (Chromium).
      element.focus({ preventScroll: true, focusVisible: true } as FocusOptions);
      if (document.activeElement !== element) continue;
      const style = getComputedStyle(element);
      const words = (element.getAttribute("aria-label") ?? element.textContent ?? "").replaceAll(/\s+/g, " ").trim().slice(0, 32);
      found.push({
        name: `${element.tagName.toLowerCase()}${element.id ? `#${element.id}` : ""} "${words}"`,
        style: style.outlineStyle,
        width: Number.parseFloat(style.outlineWidth),
        colour: painted(style.outlineColor),
        ground: ground(element),
      });
    }
    (document.activeElement as HTMLElement | null)?.blur();
    return found;
  }, TARGETS);
}

for (const path of SAMPLE) {
  test.describe(`sample page ${path}`, () => {
    for (const size of SIZES) {
      test(`every primary control is 44 pixels a side at ${size.name}'s width, and every other target has its 24`, async ({ page, api }) => {
        await page.setViewportSize({ width: size.width, height: size.height });
        await page.goto(path);
        await settle(page);
        const targets = await survey(page);
        expect(targets.filter((target) => target.primary).length, "primary controls on the page").toBeGreaterThan(2);
        expect(tooSmall(targets)).toEqual([]);
        // Every field is the kit's control, and every choice the kit's.
        const loose = await page.evaluate(() =>
          [...document.querySelectorAll<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>("input:not([type=hidden]), select, textarea")]
            .filter((element) => element.checkVisibility())
            .filter((element) =>
              element instanceof HTMLInputElement && (element.type === "checkbox" || element.type === "radio")
                ? element.closest("label.choice") === null
                : !element.classList.contains("control"),
            )
            .map((element) => `${element.tagName.toLowerCase()}${element.id ? `#${element.id}` : ""}[name=${element.getAttribute("name") ?? ""}]`),
        );
        expect(loose).toEqual([]);
        expect(api.requests.every((request) => request.method === "GET")).toBe(true);
      });
    }

    test("every target shows a focus indicator at 3:1 in both themes", async ({ page, api }) => {
      await page.setViewportSize({ width: 1440, height: 900 });
      for (const colorScheme of ["light", "dark"] as const) {
        await page.emulateMedia({ colorScheme });
        await page.goto(path);
        await settle(page);
        const rings = await focusRings(page);
        expect(rings.length, colorScheme).toBeGreaterThan(5);
        const faint = rings.flatMap((ring) => {
          if (ring.style === "none" || ring.width < 2) return [`${colorScheme} ${ring.name}: no outline (${ring.style}, ${String(ring.width)} pixels)`];
          const ratio = contrastRatio(colour(ring.colour), colour(ring.ground));
          return ratio < 3 ? [`${colorScheme} ${ring.name}: ${ratio.toFixed(2)}:1 (${ring.colour.join(" ")} on ${ring.ground.join(" ")})`] : [];
        });
        expect(faint).toEqual([]);
      }
      expect(api.requests.every((request) => request.method === "GET")).toBe(true);
    });

    test("the first Tab reaches the skip link, a primary control, which moves focus to the main landmark", async ({ page }) => {
      await page.setViewportSize({ width: 390, height: 844 });
      await page.goto(path);
      await page.keyboard.press("Tab");
      const skip = page.getByRole("link", { name: "Skip to content" });
      await expect(skip).toBeFocused();
      await expect(skip).toBeVisible();
      const box = await skip.boundingBox();
      expect(box?.height ?? 0).toBeGreaterThanOrEqual(PRIMARY_SIDE - SLACK);
      expect(box?.width ?? 0).toBeGreaterThanOrEqual(PRIMARY_SIDE - SLACK);
      expect(await skip.evaluate((element) => getComputedStyle(element).outlineStyle)).not.toBe("none");
      await page.keyboard.press("Enter");
      await expect(page.locator("main#main")).toBeFocused();
      await expect(page.getByRole("main")).toHaveCount(1);
    });
  });
}

// The header's menu is the platform's popover (ADR-0015 decision 2): its button
// opens it, its items are primary controls, and Escape closes it and returns
// focus to the button, with no script. Every popover a sample page has is held
// to it, so a menu Step 9 adds is too.
for (const path of ["/", "/models/fixed-income/bond-pricing/", "/data/us/unemployment/rate/", "/legal/privacy/", NOT_FOUND]) {
  for (const colorScheme of ["light", "dark"] as const) {
    // A concept's page asks the API for its series when its explorer is in view, which only `api` answers here.
    test(`a menu on ${path} closes on Escape and returns focus, in the ${colorScheme} theme`, async ({ page, watch, api }) => {
      await page.emulateMedia({ colorScheme });
      await page.setViewportSize({ width: 390, height: 844 });
      await page.goto(path);
      await page.waitForLoadState("load");
      const openers = page.locator("[popovertarget]");
      const count = await openers.count();
      expect(count).toBeGreaterThan(0);
      // No dialog on the site yet; one that arrives joins this check.
      await expect(page.locator("dialog")).toHaveCount(0);
      for (let at = 0; at < count; at += 1) {
        const opener = openers.nth(at);
        if (!(await opener.isVisible())) continue;
        const menu = page.locator(`#${(await opener.getAttribute("popovertarget")) ?? ""}`);
        await expect(menu).toBeHidden();
        await opener.focus();
        await page.keyboard.press("Enter");
        await expect(menu).toBeVisible();
        expect(await menu.evaluate((element) => element.matches(":popover-open"))).toBe(true);
        // Its items are primary controls, and the next Tab is the first of them.
        const items = (await survey(page)).filter((target) => target.primary && target.name.includes(".menu-link"));
        expect(items.length).toBeGreaterThan(10);
        expect(tooSmall(items)).toEqual([]);
        await page.keyboard.press("Tab");
        await expect(menu.getByRole("link").first()).toBeFocused();
        const ring = await menu.getByRole("link").first().evaluate((element) => getComputedStyle(element).outlineStyle);
        expect(ring).not.toBe("none");
        await page.keyboard.press("Escape");
        await expect(menu).toBeHidden();
        await expect(opener).toBeFocused();
        // A press outside closes it too: here, the page's margin under the panel.
        await opener.click();
        await expect(menu).toBeVisible();
        const panel = await menu.boundingBox();
        expect((panel?.y ?? 0) + (panel?.height ?? 0)).toBeLessThan(820);
        await page.mouse.click(4, (panel?.y ?? 0) + (panel?.height ?? 0) + 12);
        await expect(menu).toBeHidden();
      }
      expect(watch.violations).toEqual([]);
      expect(watch.errors.filter((text) => !(path === NOT_FOUND && /404/.test(text)))).toEqual([]);
      expect(api.requests.every((request) => request.method === "GET")).toBe(true);
    });
  }
}

test("the search box's list closes on Escape and returns focus to the box", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/models/");
  const box = page.getByRole("search", { name: "Site", exact: true }).getByRole("searchbox");
  await box.click();
  await box.pressSequentially("bond");
  const list = page.getByRole("search", { name: "Site", exact: true }).locator("[data-search-results]");
  await expect(list).toBeVisible();
  const links = (await survey(page)).filter((target) => target.name.includes('"All results"'));
  expect(links).toHaveLength(1);
  await page.keyboard.press("Escape");
  await expect(list).toBeHidden();
  await expect(box).toBeFocused();
});

// The baseline's B2 (issue #565): `body` asks for ligatures, which code
// inherited, and the code face's stack names a face whose contextual alternates
// draw `<<` as one glyph. Code turns the variant and the features off.
test("code is drawn as the characters written: ligatures are off in snippets and code samples", async ({ page }) => {
  const off = (page: Page, selector: string) =>
    page.locator(selector).evaluateAll((elements) =>
      elements.map((element) => {
        const style = getComputedStyle(element);
        return `${style.fontVariantLigatures} | ${style.fontFeatureSettings}`;
      }),
    );
  // A browser gives the features back in the order of their names.
  const expected = 'none | "calt" 0, "clig" 0, "liga" 0';

  await page.goto("/models/fixed-income/duration/");
  await page.locator("#calculator").scrollIntoViewIfNeeded();
  await expect(page.locator("[data-calculator][data-ready=true]")).toBeVisible();
  await page.locator('[data-snippet-tab="curl"]').click();
  const snippet = page.locator('[data-snippet="curl"] pre');
  await expect(snippet).toContainText("<<'JSON'");
  expect(await off(page, '[data-snippet="curl"] pre, [data-snippet="curl"] pre code')).toEqual([expected, expected]);
  // Every block of code and every id on the page, the worked example's JSON included.
  const model = await off(page, "main pre, main code, main kbd, main .code-box");
  expect(model.length).toBeGreaterThan(10);
  expect(new Set(model)).toEqual(new Set([expected]));

  // A documentation-style sample: the home page's code blocks.
  await page.goto("/");
  const home = await off(page, ".code-block pre, .code-block pre code, .hero-install code");
  expect(home.length).toBeGreaterThan(2);
  expect(new Set(home)).toEqual(new Set([expected]));
  // The text round it keeps its ligatures: the rule is code's alone.
  expect(await off(page, "main p.hero-lead")).toEqual(['normal | "kern", "liga"']);
});
