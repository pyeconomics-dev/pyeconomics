// web/scripts/late-font-probe.ts
// How far a page moves when its fonts arrive after its first paint, in the
// browsers and on the devices tests/e2e/late-fonts.spec.ts does not run on
// (Phase 7 Step 7; issues #359 and #409). The site's text font is `swap`, so a
// late one is drawn first in a system serif given Literata's metrics
// (src/styles/global.css; scripts/fallback-metrics.ts fits the numbers). How
// well that holds depends on the system's serif and on how its browser sets
// text, so it is measured where it is read: this opens the pages below with
// every font file held back, in Chromium and in WebKit, at a desktop's size and
// under a phone's and a tablet's emulation, and prints what moved.
//
// Two figures for each page. `shift` is the browser's own cumulative layout
// shift, which only Chromium reports. `moved` is the same quantity worked out
// from where each element stood before and after the fonts arrived (the share
// of the first screen that moved, times how far, as the Layout Instability
// specification defines one shift), so WebKit, which reports none, has a figure
// too; in Chromium the two can be read side by side. 0.1 is the limit Core Web
// Vitals call good, and the limit the gate holds.
//
// It serves dist/ itself, so it needs only the build: no API and no wrangler.
// Its own server holds every font file at a gate, which opens after the places
// are noted: the fonts are late by construction, in every browser alike. That a
// font was late and did come is read off the page, as the width of two test
// strings in the text font before and after; a row whose strings did not change
// measured nothing and says so, with what the browser reports of the face.
// (WebKit's `document.fonts.check` says yes of a font it has not fetched, and
// the first runs' WebKit rows read no movement at all, which no one could tell
// from a hold that never held.) What an island asks the API is left waiting, as
// on a slow connection, so the island keeps the room it holds and only the fonts
// move anything. With --origin it reads a copy already served, and holds the
// fonts in the browser instead.
//
// A page is served without the one word `upgrade-insecure-requests` of its
// policy tag. WebKit obeys it on loopback too (Chromium does not), asks for the
// stylesheet over https, which this server does not speak, and draws the page
// unstyled: its first runs moved nothing because there was no font to change.
// A copy read through --origin must be served over https for WebKit.
//
// Usage, after `npm run build`:
//     node scripts/late-font-probe.ts                         # every profile this machine's browsers allow
//     node scripts/late-font-probe.ts --profile webkit-iphone --hold 300
//     node scripts/late-font-probe.ts --json late-fonts.json  # the rows, for a record
//     node scripts/late-font-probe.ts --flag=--font-render-hinting=none
//     node scripts/late-font-probe.ts --style="body{text-rendering:geometricPrecision}"
// --style adds a rule to every page before it is drawn, to try a remedy without
// a build; the page's policy is set aside for that run alone.
// WebKit needs `npx playwright install webkit`; a browser that is not installed is skipped and named.
import { createReadStream, existsSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { extname, join, normalize, sep } from "node:path";
import { fileURLToPath } from "node:url";

import { chromium, devices, webkit, type Browser, type BrowserContextOptions, type Page } from "@playwright/test";

const DIST = fileURLToPath(new URL("../dist/", import.meta.url));

/** The pages the gate holds, the page of issue #409 and the page of #359's later comment. */
export const PAGES = [
  "/",
  "/models/",
  "/models/fixed-income/duration/",
  "/models/fixed-income/bond-pricing/",
  "/models/econometrics/ols/",
  "/search/?q=sharpe",
  "/sources/",
  "/legal/privacy/",
] as const;

interface Profile {
  name: string;
  browser: "chromium" | "webkit";
  /** What it stands for. */
  what: string;
  context: BrowserContextOptions;
}

/** Each browser and device measured. A device's emulation sets its window, its pixel density and its touch; the fonts are this machine's. */
export const PROFILES: readonly Profile[] = [
  { name: "chromium-desktop", browser: "chromium", what: "Chromium, a desktop window", context: { viewport: { width: 1440, height: 900 } } },
  { name: "chromium-tablet", browser: "chromium", what: "Chromium, a window 820 wide", context: { viewport: { width: 820, height: 1180 } } },
  // Lighthouse's phone: issue #409 was found at this size and density.
  {
    name: "chromium-phone-412",
    browser: "chromium",
    what: "Chromium, a phone 412 wide at a density of 1.75 (Lighthouse's)",
    context: { viewport: { width: 412, height: 823 }, deviceScaleFactor: 1.75, isMobile: true, hasTouch: true },
  },
  { name: "chromium-android", browser: "chromium", what: "Chromium, Android emulation (Pixel 7)", context: { ...devices["Pixel 7"] } },
  { name: "webkit-desktop", browser: "webkit", what: "WebKit, a desktop window", context: { viewport: { width: 1440, height: 900 } } },
  { name: "webkit-iphone", browser: "webkit", what: "WebKit, iOS emulation (iPhone 15)", context: { ...devices["iPhone 15"] } },
  { name: "webkit-ipad", browser: "webkit", what: "WebKit, iPadOS emulation (iPad Pro 11)", context: { ...devices["iPad Pro 11"] } },
];

const TYPES: ReadonlyMap<string, string> = new Map([
  [".html", "text/html; charset=utf-8"],
  [".css", "text/css; charset=utf-8"],
  [".js", "text/javascript; charset=utf-8"],
  [".json", "application/json"],
  [".svg", "image/svg+xml"],
  [".png", "image/png"],
  [".woff2", "font/woff2"],
  [".wasm", "application/wasm"],
  [".xml", "application/xml"],
  [".txt", "text/plain; charset=utf-8"],
]);

/** The file of dist/ a path asks for, or null where it is outside dist/ or not a file. */
export function fileFor(root: string, pathname: string): string | null {
  const decoded = decodeURIComponent(pathname.split("?")[0] ?? "/");
  const wanted = normalize(join(root, decoded.endsWith("/") ? `${decoded}index.html` : decoded));
  const base = normalize(root.endsWith(sep) ? root : `${root}${sep}`);
  if (!wanted.startsWith(base)) return null;
  // eslint-disable-next-line security/detect-non-literal-fs-filename -- a path held inside dist/ by the line above
  return existsSync(wanted) && statSync(wanted).isFile() ? wanted : null;
}

/** The directive of the page's policy tag that this server cannot honour, with the separator after it. */
const UPGRADE = "upgrade-insecure-requests;";

/** What holds the font files of one page back: how many were asked for, how many were let through, and the way to let them. */
interface Gate {
  asked: number;
  sent: number;
  open: () => void;
  opened: Promise<void>;
}

function gate(): Gate {
  let open: () => void = () => undefined;
  const opened = new Promise<void>((resolve) => {
    open = resolve;
  });
  return { asked: 0, sent: 0, open, opened };
}

/** dist/ over loopback, on a port of the system's choosing. A font file waits at the gate `hold` last made. */
async function serve(root: string): Promise<{ origin: string; server: Server; hold: () => Gate }> {
  let current: Gate | null = null;
  const server = createServer((request, response) => {
    const file = fileFor(root, request.url ?? "/");
    if (file === null) {
      response.writeHead(404, { "content-type": "text/plain; charset=utf-8" });
      response.end("not found");
      return;
    }
    const send = () => {
      response.writeHead(200, { "content-type": TYPES.get(extname(file)) ?? "application/octet-stream", "cache-control": "no-store" });
      if (extname(file) === ".html") {
        // Over plain http on loopback, WebKit would upgrade every request the page makes (see the head of this file).
        // eslint-disable-next-line security/detect-non-literal-fs-filename -- fileFor's answer, inside dist/
        response.end(readFileSync(file, "utf8").replace(UPGRADE, ""));
        return;
      }
      // eslint-disable-next-line security/detect-non-literal-fs-filename -- fileFor's answer, inside dist/
      createReadStream(file).pipe(response);
    };
    const held = current;
    if (held === null || extname(file) !== ".woff2") {
      send();
      return;
    }
    held.asked += 1;
    void held.opened.then(() => {
      held.sent += 1;
      send();
    });
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  return {
    origin: `http://127.0.0.1:${String((server.address() as AddressInfo).port)}`,
    server,
    hold: () => {
      current = gate();
      return current;
    },
  };
}

export interface Row {
  profile: string;
  page: string;
  /**
   * Whether the text font came late and did come: the page asked for a font
   * file, and two test strings in the text font were one width when the places
   * were noted and another when they were read again. A row without this
   * measured nothing.
   */
  late: boolean;
  /** The browser's own cumulative layout shift, or null where it reports none. */
  shift: number | null;
  /** The shift worked out from the elements' places before and after. */
  moved: number;
  /** The furthest any element of the first screen moved, in CSS pixels. */
  furthest: number;
  /** What moved furthest. */
  what: string;
}

/** What the page's own font set says of the text font's faces: their states, or the families it does hold. For a row that measured nothing. */
async function textFace(page: Page): Promise<string> {
  return page.evaluate(() => {
    const name = (face: FontFace) => face.family.replaceAll('"', "").replaceAll("'", "").trim();
    const all = [...document.fonts];
    const faces = all.filter((face) => name(face).toLowerCase().startsWith("literata variable"));
    if (faces.length > 0) return faces.map((face) => `${face.style} ${face.status}`).join(", ");
    return `absent from a font set of ${String(all.length)} (${[...new Set(all.map(name))].slice(0, 6).join(", ") || "empty"})`;
  });
}

/**
 * How wide two test strings are in the page's text font, as drawn now. The
 * fallback faces match Literata over running text, never figure for figure or
 * letter for letter, so the strings change width when the face does: the proof
 * that a font was late and did come, read off the page in any browser.
 *
 * The strings are put in the page once, before the places are noted, in a box
 * of no size that clips them, and only read after that. Strings added at each
 * reading, wider than a phone's window, changed the window's own width under a
 * phone's emulation, and Chromium counts no shift in the half second after
 * that: its figure read 0.000 where the page had moved.
 */
async function widths(page: Page): Promise<number[]> {
  return page.evaluate(() => {
    const store = window as unknown as { __strings?: HTMLElement[] };
    if (store.__strings === undefined) {
      const box = document.createElement("div");
      box.setAttribute("aria-hidden", "true");
      // Set one property at a time: the page's policy refuses a style attribute, not the object model.
      box.style.position = "absolute";
      box.style.left = "0";
      box.style.top = "0";
      box.style.width = "0";
      box.style.height = "0";
      box.style.overflow = "hidden";
      box.style.visibility = "hidden";
      store.__strings = ["0".repeat(10), "WWWWWiiiii"].map((text) => {
        const string = document.createElement("span");
        string.textContent = text;
        string.style.position = "absolute";
        string.style.whiteSpace = "nowrap";
        string.style.fontSize = "32px";
        box.append(string);
        return string;
      });
      document.body.append(box);
    }
    return store.__strings.map((string) => Math.round(string.getBoundingClientRect().width * 10) / 10);
  });
}

/** Whether the strings are another width now: by more than a half of one percent, which no rounding gives. */
function changed(was: readonly number[], now: readonly number[]): boolean {
  return was.some((width, at) => Math.abs((now.at(at) ?? width) - width) > width * 0.005);
}

/** Note where every element stands, in the fallback face. */
async function before(page: Page): Promise<void> {
  await page.evaluate(() => {
    const store = window as unknown as { __places?: Map<Element, DOMRect>; __shifts?: number[] };
    store.__places = new Map([...document.querySelectorAll("body *")].map((element) => [element, element.getBoundingClientRect()]));
    store.__shifts = [];
    // A browser that reports no layout shift (WebKit) takes the request and answers nothing: ask first.
    if (!PerformanceObserver.supportedEntryTypes.includes("layout-shift")) {
      delete store.__shifts;
      return;
    }
    new PerformanceObserver((list) => {
      for (const entry of list.getEntries() as (PerformanceEntry & { value: number; hadRecentInput: boolean })[]) {
        if (!entry.hadRecentInput) store.__shifts?.push(entry.value);
      }
    }).observe({ type: "layout-shift", buffered: true });
  });
}

/** What moved since `before`, as one layout shift: the share of the window it touched, times how far it went. */
async function after(page: Page): Promise<Pick<Row, "shift" | "moved" | "furthest" | "what">> {
  return page.evaluate(() => {
    const store = window as unknown as { __places?: Map<Element, DOMRect>; __shifts?: number[] };
    const width = window.innerWidth;
    const height = window.innerHeight;
    // The window as cells four pixels a side: a cell any moved element covered, before or after, is touched.
    const CELL = 4;
    const columns = Math.ceil(width / CELL);
    const rows = Math.ceil(height / CELL);
    const touched = new Uint8Array(columns * rows);
    const mark = (box: DOMRect) => {
      const left = Math.max(0, Math.floor(box.left / CELL));
      const right = Math.min(columns, Math.ceil(box.right / CELL));
      const top = Math.max(0, Math.floor(box.top / CELL));
      const bottom = Math.min(rows, Math.ceil(box.bottom / CELL));
      for (let y = top; y < bottom; y += 1) touched.fill(1, y * columns + left, y * columns + Math.max(left, right));
    };
    const inWindow = (box: DOMRect) => box.width > 0 && box.height > 0 && box.bottom > 0 && box.top < height && box.right > 0 && box.left < width;
    let furthest = 0;
    let what = "";
    for (const [element, was] of store.__places ?? []) {
      if (!element.isConnected) continue;
      const now = element.getBoundingClientRect();
      // What came into the page or left it (a box an island drew, or took away) did not move.
      if (was.width === 0 || was.height === 0 || now.width === 0 || now.height === 0) continue;
      const distance = Math.max(Math.abs(now.left - was.left), Math.abs(now.top - was.top));
      // The specification leaves out a move of under three pixels, and what is outside the window both times.
      if (distance < 3 || !(inWindow(was) || inWindow(now))) continue;
      mark(was);
      mark(now);
      if (distance > furthest) {
        furthest = distance;
        what = `${element.tagName.toLowerCase()}${element.id ? `#${element.id}` : ""}${[...element.classList].slice(0, 2).map((name) => `.${name}`).join("")}`;
      }
    }
    const impact = touched.reduce((sum, cell) => sum + cell, 0) / touched.length;
    const moved = impact * (furthest / Math.max(width, height));
    const shift = store.__shifts === undefined ? null : store.__shifts.reduce((sum, value) => sum + value, 0);
    const round = (value: number) => Math.round(value * 1000) / 1000;
    return { shift: shift === null ? null : round(shift), moved: round(moved), furthest: Math.round(furthest), what };
  });
}

async function measure(browser: Browser, profile: Profile, origin: string, path: string, hold: number, style: string | undefined, held: Gate | null): Promise<Row> {
  const context = await browser.newContext({ ...profile.context, baseURL: origin, bypassCSP: style !== undefined });
  try {
    if (style !== undefined) {
      // The rule goes in as soon as the document has a root, before anything is drawn.
      await context.addInitScript((css) => {
        const add = () => {
          const sheet = document.createElement("style");
          sheet.textContent = css;
          document.documentElement.append(sheet);
        };
        if (document.documentElement) add();
        else {
          const watcher = new MutationObserver(() => {
            if (!document.documentElement) return;
            watcher.disconnect();
            add();
          });
          watcher.observe(document, { childList: true });
        }
      }, style);
    }
    const page = await context.newPage();
    // Every font file waits at a gate, which opens `hold` milliseconds after the places are
    // noted: the fonts are late by construction, however long the page took. The probe's own
    // server holds them; a copy served elsewhere (--origin) has them held in the browser.
    const fonts = held ?? gate();
    if (held === null) {
      await page.route("**/*.woff2", async (route) => {
        fonts.asked += 1;
        await fonts.opened;
        fonts.sent += 1;
        await route.continue();
      });
    }
    // The API is not served here: a request to it waits, and is dropped with the page.
    await page.route(
      (url) => url.pathname === "/version" || url.pathname.startsWith("/v1/"),
      () => undefined,
    );
    await page.goto(path, { waitUntil: "domcontentloaded" });
    // A fallback face is a local font, which a browser also loads, in a few
    // milliseconds: until it has, the text is in the system's serif as it is,
    // which is not the layout a visitor is left looking at.
    await page.waitForTimeout(400);
    await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    const early = await widths(page);
    const faceEarly = await textFace(page);
    await before(page);
    await page.waitForTimeout(hold);
    fonts.open();
    // Wait for the face on the page itself, by the strings' width, for as long as a slow runner may need.
    const until = Date.now() + 15_000;
    let arrived = await widths(page);
    while (!changed(early, arrived) && Date.now() < until) {
      await page.waitForTimeout(100);
      arrived = await widths(page);
    }
    await page.evaluate(() => document.fonts.ready.then(() => undefined));
    await page.waitForLoadState("networkidle", { timeout: 5_000 }).catch(() => undefined);
    await page.waitForTimeout(800);
    const late = fonts.asked > 0 && changed(early, arrived);
    const measured = await after(page);
    if (late) return { profile: profile.name, page: path, late, ...measured };
    const what = `not measured: ${String(fonts.asked)} font files asked for and ${String(fonts.sent)} sent; the test strings were ${early.join(" and ")} px wide before and ${arrived.join(" and ")} after; the text face was ${faceEarly} before and ${await textFace(page)} after`;
    return { profile: profile.name, page: path, late, ...measured, what };
  } finally {
    // A page closed before its fonts were let through must not leave them waiting.
    held?.open();
    await context.close();
  }
}

function option(name: string): string[] {
  return process.argv.slice(2).flatMap((argument, at, all) => {
    if (argument === `--${name}`) return [all[at + 1] ?? ""];
    return argument.startsWith(`--${name}=`) ? [argument.slice(name.length + 3)] : [];
  });
}

async function main(): Promise<number> {
  if (process.argv.includes("--help")) {
    process.stdout.write(`Profiles: ${PROFILES.map((profile) => profile.name).join(", ")}\nOptions: --profile NAME, --page PATH, --hold MILLISECONDS, --origin URL, --json FILE, --flag=SWITCH, --style=RULE\n`);
    return 0;
  }
  const wanted = option("profile");
  const profiles = PROFILES.filter((profile) => wanted.length === 0 || wanted.includes(profile.name));
  const pages = option("page").length > 0 ? option("page") : [...PAGES];
  const hold = Number(option("hold")[0] ?? "1500");
  const flags = option("flag");
  const style = option("style")[0];
  const given = option("origin")[0];
  if (given === undefined && fileFor(DIST, "/") === null) {
    process.stderr.write("dist/ is not built: run `npm run build` first, or give --origin.\n");
    return 2;
  }
  const served = given === undefined ? await serve(DIST) : null;
  const origin = given ?? served?.origin ?? "";
  const rows: Row[] = [];
  const skipped: string[] = [];
  try {
    for (const kind of ["chromium", "webkit"] as const) {
      const mine = profiles.filter((profile) => profile.browser === kind);
      if (mine.length === 0) continue;
      let browser: Browser;
      try {
        browser = kind === "chromium" ? await chromium.launch({ args: flags }) : await webkit.launch();
      } catch (error) {
        skipped.push(`${kind}: ${(error instanceof Error ? error.message : String(error)).split("\n")[0] ?? ""}`);
        continue;
      }
      try {
        for (const profile of mine) {
          for (const path of pages) rows.push(await measure(browser, profile, origin, path, hold, style, served?.hold() ?? null));
        }
      } finally {
        await browser.close();
      }
    }
  } finally {
    await new Promise<void>((resolve) => (served ? served.server.close(() => resolve()) : resolve()));
  }

  process.stdout.write(
    `Fonts held back until ${String(hold)} ms after the page was drawn${flags.length > 0 ? `, Chromium started with ${flags.join(" ")}` : ""}${style === undefined ? "" : `, with the rule ${style}`}, on ${process.platform}.\n\n`,
  );
  process.stdout.write("| Profile | Page | Shift (browser's) | Moved (worked out) | Furthest | What |\n| --- | --- | --- | --- | --- | --- |\n");
  for (const row of rows) {
    // A row that measured nothing prints no figure: its zero is not a result.
    const shift = row.shift === null || !row.late ? "n/a" : row.shift.toFixed(3);
    const moved = row.late ? row.moved.toFixed(3) : "n/a";
    process.stdout.write(`| ${row.profile} | \`${row.page}\` | ${shift} | ${moved} | ${row.late ? `${String(row.furthest)} px` : "n/a"} | ${row.what || "nothing"} |\n`);
  }
  process.stdout.write("\n| Profile | What it is | Largest shift | Largest moved | Pages over 0.1 |\n| --- | --- | --- | --- | --- |\n");
  for (const profile of profiles) {
    const all = rows.filter((row) => row.profile === profile.name);
    if (all.length === 0) continue;
    const mine = all.filter((row) => row.late);
    if (mine.length === 0) {
      process.stdout.write(`| ${profile.name} | ${profile.what} | not measured | not measured | not measured (${String(all.length)} pages) |\n`);
      continue;
    }
    const shifts = mine.flatMap((row) => (row.shift === null ? [] : [row.shift]));
    const over = mine.filter((row) => (row.shift ?? row.moved) >= 0.1).map((row) => row.page);
    const unmeasured = all.length - mine.length;
    process.stdout.write(
      `| ${profile.name} | ${profile.what} | ${shifts.length > 0 ? Math.max(...shifts).toFixed(3) : "n/a"} | ${Math.max(...mine.map((row) => row.moved)).toFixed(3)} | ${over.length > 0 ? over.join(", ") : "none"}${unmeasured > 0 ? ` (${String(unmeasured)} not measured)` : ""} |\n`,
    );
  }
  for (const line of skipped) process.stdout.write(`\nSkipped ${line}\n`);
  const json = option("json")[0];
  // eslint-disable-next-line security/detect-non-literal-fs-filename -- the file the caller names for the record
  if (json !== undefined) writeFileSync(json, `${JSON.stringify({ platform: process.platform, hold, flags, style: style ?? null, rows }, null, 2)}\n`);
  return 0;
}

if (process.argv[1] !== undefined && fileURLToPath(import.meta.url) === normalize(process.argv[1])) process.exit(await main());
