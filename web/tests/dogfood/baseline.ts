// web/tests/dogfood/baseline.ts
// The measurements Phase 7's website work is held to (Phase 7 Step 2;
// docs/design/phase07-baseline.md): what the review of 2026-12-20 measured by
// hand (docs/design/phase07-ux-review.md), repeated the same way on any copy of
// the site, so a later step measures its change against the same numbers. On
// the home page: how tall the page is, where the Try section and its Run button
// are, where "Where to start" begins and how tall the footer is, before and
// after a run. On /models/: where the first model is. On both: whether the page
// is wider than its window, and what in the header reaches furthest right.
//
// Each width is measured as a desktop window with its scrollbar drawn, as the
// review measured (a window 320 wide leaves the page 305), and 390 and 412 also
// as the phone the captures emulate (touch, a scrollbar that takes no room).
// Motion is reduced, so a position is where a thing comes to rest. It reads
// the copy named by DOGFOOD_BASE_URL as the captures do (support.ts): the
// Access token only as headers, analytics off, no request to another origin.
// It writes numbers, the site's version and masked first screens under
// web/dogfood-out/<run>/baseline/, and prints the table.
//
//     node tests/dogfood/baseline.ts --help
import { parseArgs } from "node:util";

import { chromium, type Browser, type Page } from "@playwright/test";

import { THEMES, type Theme } from "./pages.ts";
import { BASE_URL, LAUNCH, personal, prepare, scrollThrough, settled, write } from "./support.ts";

const HELP = `Usage: node tests/dogfood/baseline.ts [options]

Measures the home page and /models/ of ${BASE_URL} (DOGFOOD_BASE_URL names
another copy) at 320, 390, 412 and 1440 pixels wide, in light and dark.

Options:
  --name <name>   what this copy is called in file names, such as production
                  or local-app (default: site)
  --run <name>    the run folder under web/dogfood-out/ (default: $DOGFOOD_RUN or adhoc)`;

/** A window to measure in: a desktop window with its scrollbar, or the phone the captures emulate. */
interface Size {
  width: number;
  height: number;
  phone: boolean;
}

/** The review's sizes (390x844, 1440x900 and 320x740), 412 beside them, and the two phones. */
const SIZES: readonly Size[] = [
  { width: 320, height: 740, phone: false },
  { width: 390, height: 844, phone: false },
  { width: 412, height: 915, phone: false },
  { width: 1440, height: 900, phone: false },
  { width: 390, height: 844, phone: true },
  { width: 412, height: 915, phone: true },
];

interface Box {
  top: number;
  height: number;
}

/** Where a page's parts are, in pixels from the top of the page; `null` for a part the page lacks. */
interface Layout {
  clientWidth: number;
  scrollWidth: number;
  pageHeight: number;
  header: { height: number; right: number; furthest: string } | null;
  footer: Box | null;
  /** The home page's parts. */
  hero: Box | null;
  try: Box | null;
  tryIntro: Box | null;
  tryCalculator: Box | null;
  run: number | null;
  whereToStart: number | null;
  /** /models/'s parts. */
  filters: number;
  /** The first model's card, and its title's link, which the review measured. */
  firstModel: { top: number; titleTop: number; title: string } | null;
}

interface Row {
  width: number;
  height: number;
  window: "desktop" | "phone";
  theme: Theme;
  /** The home page once its calculator has loaded, before any run. */
  loaded: Layout | null;
  /** The home page after its calculator's example has run. */
  ran: Layout | null;
  models: Layout | null;
  pictures: string[];
  problems: string[];
}

function layout(page: Page): Promise<Layout> {
  return page.evaluate(() => {
    const box = (selector: string) => {
      const element = document.querySelector(selector);
      if (!element) return null;
      const rect = element.getBoundingClientRect();
      return { top: Math.round(rect.top + window.scrollY), height: Math.round(rect.height) };
    };
    const header = document.querySelector("header");
    let furthest = "";
    let right = 0;
    for (const element of header?.querySelectorAll("*") ?? []) {
      const rect = element.getBoundingClientRect();
      if (rect.width === 0 || rect.height === 0 || rect.right <= right) continue;
      right = rect.right;
      const words = (element.textContent ?? "").trim().replaceAll(/\s+/g, " ").slice(0, 24);
      furthest = `${element.tagName.toLowerCase()}${words === "" ? "" : ` "${words}"`}`;
    }
    const run = [...document.querySelectorAll(".try-calculator button")].find((button) => (button.textContent ?? "").trim() === "Run");
    const first = document.querySelector("[data-model-list] li");
    const title = first?.querySelector(".card-title") ?? first?.querySelector("a") ?? null;
    return {
      clientWidth: document.documentElement.clientWidth,
      scrollWidth: document.documentElement.scrollWidth,
      pageHeight: document.documentElement.scrollHeight,
      header: header ? { height: Math.round(header.getBoundingClientRect().height), right: Math.round(right * 10) / 10, furthest } : null,
      footer: box("footer"),
      hero: box("section.hero"),
      try: box("#try"),
      tryIntro: box(".try-intro"),
      tryCalculator: box(".try-calculator"),
      run: run ? Math.round(run.getBoundingClientRect().top + window.scrollY) : null,
      whereToStart: box("#paths-title")?.top ?? null,
      filters: document.querySelectorAll("[data-model-filters] select").length,
      firstModel: first
        ? {
            top: Math.round(first.getBoundingClientRect().top + window.scrollY),
            titleTop: Math.round((title ?? first).getBoundingClientRect().top + window.scrollY),
            title: (title?.textContent ?? "").trim().slice(0, 60),
          }
        : null,
    };
  });
}

/** What the copy says it is: its package version, its commit and its mode. */
async function identity(page: Page): Promise<{ version: string; commit: string; mode: string }> {
  const read = (path: string) =>
    page.evaluate(async (address) => {
      try {
        const response = await fetch(address);
        return response.ok ? ((await response.json()) as Record<string, unknown>) : {};
      } catch {
        return {};
      }
    }, path);
  const site = await read("/version.json");
  const api = await read("/version");
  const text = (value: unknown) => (typeof value === "string" ? value : "");
  return {
    version: text(site.pyeconomics) || text(api.pyeconomics),
    commit: text(site.git_sha) || text(api.git_sha),
    mode: text(api.mode),
  };
}

async function measureAt(browser: Browser, size: Size, theme: Theme, name: string): Promise<{ row: Row; identity: Awaited<ReturnType<typeof identity>> }> {
  const context = await browser.newContext({
    baseURL: BASE_URL,
    viewport: { width: size.width, height: size.height },
    isMobile: size.phone,
    hasTouch: size.phone,
    deviceScaleFactor: 1,
    colorScheme: theme,
    reducedMotion: "reduce",
  });
  const page = await context.newPage();
  const watch = await prepare(page);
  const row: Row = {
    width: size.width,
    height: size.height,
    window: size.phone ? "phone" : "desktop",
    theme,
    loaded: null,
    ran: null,
    models: null,
    pictures: [],
    problems: [],
  };
  const stem = `baseline/${name}-${String(size.width)}-${row.window}-${theme}`;
  const picture = async (part: string) => {
    await settled(page);
    row.pictures.push(write(`${stem}-${part}.png`, await page.screenshot({ mask: personal(page) })));
  };
  let found = { version: "", commit: "", mode: "" };
  try {
    await page.goto("/", { waitUntil: "load" });
    found = await identity(page);
    await scrollThrough(page);
    const card = page.locator(".try-calculator");
    await card.scrollIntoViewIfNeeded();
    await page.locator('[data-calculator][data-ready="true"]').waitFor({ timeout: 30_000 });
    await page.evaluate(() => window.scrollTo(0, 0));
    await settled(page);
    row.loaded = await layout(page);
    await picture("home");
    await card.getByRole("button", { name: "Run", exact: true }).click();
    await card.getByRole("heading", { name: /^(Result|The run failed)$/ }).waitFor({ timeout: 30_000 });
    await page.waitForLoadState("networkidle", { timeout: 15_000 }).catch(() => undefined);
    await page.evaluate(() => window.scrollTo(0, 0));
    await settled(page);
    row.ran = await layout(page);
  } catch (error) {
    row.problems.push(`home: ${error instanceof Error ? (error.message.split("\n")[0] ?? "") : String(error)}`);
  }
  try {
    await page.goto("/models/", { waitUntil: "load" });
    await page.locator('[data-model-filters][data-ready="true"]').waitFor({ timeout: 30_000 });
    await page.evaluate(() => document.fonts.ready.then(() => undefined));
    await settled(page);
    row.models = await layout(page);
    await picture("models");
  } catch (error) {
    row.problems.push(`models: ${error instanceof Error ? (error.message.split("\n")[0] ?? "") : String(error)}`);
  }
  row.problems.push(...watch.errors.map((text) => `console: ${text.slice(0, 160)}`), ...watch.violations.map((violation) => `CSP ${violation.directive}`));
  await context.close();
  return { row, identity: found };
}

const cell = (value: number | null | undefined): string => (value === null || value === undefined ? "none" : String(value));

function table(rows: readonly Row[]): string[] {
  const lines = [
    "| Width | Window | Theme | Page width | Content width | Header | Furthest right in the header | Try top | Try height | Introduction | Calculator | Run | Where to start | Page height | Footer |",
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
  ];
  const line = (row: Row, state: string, home: Layout | null) =>
    `| ${String(row.width)} | ${row.window}, ${state} | ${row.theme} | ${cell(home?.clientWidth)} | ${cell(home?.scrollWidth)} | ` +
    `${cell(home?.header?.height)} | ${home?.header ? `${String(home.header.right)} (${home.header.furthest.replaceAll("|", "/")})` : "none"} | ` +
    `${cell(home?.try?.top)} | ${cell(home?.try?.height)} | ${cell(home?.tryIntro?.height)} | ${cell(home?.tryCalculator?.height)} | ` +
    `${cell(home?.run)} | ${cell(home?.whereToStart)} | ${cell(home?.pageHeight)} | ${cell(home?.footer?.height)} |`;
  for (const row of rows) lines.push(line(row, "loaded", row.loaded), line(row, "after a run", row.ran));
  lines.push(
    "",
    "| Width | Window | Theme | Page width | Content width | Filters | First model | Its card | Its title | Page height | Footer |",
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
  );
  for (const row of rows) {
    const models = row.models;
    lines.push(
      `| ${String(row.width)} | ${row.window} | ${row.theme} | ${cell(models?.clientWidth)} | ${cell(models?.scrollWidth)} | ${cell(models?.filters)} | ` +
        `${models?.firstModel?.title.replaceAll("|", "/") ?? "none"} | ${cell(models?.firstModel?.top)} | ${cell(models?.firstModel?.titleTop)} | ` +
        `${cell(models?.pageHeight)} | ${cell(models?.footer?.height)} |`,
    );
  }
  return lines;
}

async function main(): Promise<number> {
  const { values } = parseArgs({
    options: {
      name: { type: "string", default: "site" },
      run: { type: "string" },
      help: { type: "boolean", default: false },
    },
  });
  if (values.help) {
    process.stdout.write(`${HELP}\n`);
    return 0;
  }
  if (values.run) process.env.DOGFOOD_RUN = values.run;
  if (!/^[\w-]+$/.test(values.name)) throw new Error("--name may hold letters, digits, '_' and '-' only");

  const browser = await chromium.launch(LAUNCH);
  const rows: Row[] = [];
  let copy = { version: "", commit: "", mode: "" };
  try {
    for (const size of SIZES) {
      for (const theme of THEMES) {
        const measured = await measureAt(browser, size, theme, values.name);
        rows.push(measured.row);
        if (measured.identity.version !== "") copy = measured.identity;
      }
    }
  } finally {
    await browser.close();
  }
  const address = new URL(BASE_URL);
  const site = { origin: address.origin, ...copy };
  write(`baseline/${values.name}.json`, `${JSON.stringify({ site, measured: new Date().toISOString().slice(0, 10), rows }, null, 2)}\n`);
  const lines = [
    `# Baseline measurements: ${values.name}`,
    "",
    `Site: ${site.origin}, pyeconomics ${site.version || "(version not read)"}${site.commit === "" ? "" : `, commit ${site.commit}`}${site.mode === "" ? "" : `, ${site.mode} mode`}.`,
    "Pixels from the top of the page, motion reduced. A desktop window's scrollbar is drawn and takes 15 pixels; a phone's takes none.",
    "",
    ...table(rows),
  ];
  const problems = rows.flatMap((row) => row.problems.map((text) => `- ${String(row.width)} ${row.window} ${row.theme}: ${text}`));
  if (problems.length > 0) lines.push("", "Problems:", "", ...problems);
  write(`baseline/${values.name}.md`, `${lines.join("\n")}\n`);
  process.stdout.write(`${lines.join("\n")}\n`);
  return rows.some((row) => row.loaded === null || row.models === null) ? 1 : 0;
}

process.exit(await main());
