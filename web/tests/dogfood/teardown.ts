// web/tests/dogfood/teardown.ts
// After a harness run: gather every capture's record into index.json and an
// index.md an evaluator reads first (each page type and task, its files, its
// timings, and any overflow, stray scroll box, console error or policy
// violation), and draw a contact sheet per page type and task under sheets/:
// its first screens at every width, light above dark, on one image, so an
// evaluator sees every page type at every width in both themes in a few
// images, and opens the tiles for detail. A sheet too heavy for an agent's
// tools to pass on whole is drawn as one for each theme, and index.md names
// every other picture that is (Phase 7 Step 2).
import { closeSync, existsSync, openSync, readFileSync, readSync, readdirSync, rmSync, statSync } from "node:fs";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

import { chromium } from "@playwright/test";

import { THEMES, VIEWPORTS } from "./pages.ts";
import { BASE_URL, runDirectory, write, type CaptureRecord } from "./support.ts";

/**
 * The height each first screen is drawn at on a contact sheet: five widths
 * side by side stay under 1,600 pixels, so a sheet is read at its own size.
 */
const SHEET_ROW = 400;

/**
 * What an agent's tools pass on as they found it. A picture heavier than about
 * half a megabyte, or longer than 2,000 pixels on a side, is recompressed or
 * shrunk on its way to a model, and the maintainer's gateway withholds a
 * picture that is no longer the file it allowed (AGENTS.md, Design rules). Five
 * widths made 14 of 18 page sheets 550 to 680 KB, which no evaluator could have
 * seen; 489 KB was read and 567 KB was not, and 1,934 pixels was read and 2,247
 * was not (2026-12-23). The weight's limit leaves room; the side's is exact.
 */
const READABLE_BYTES = 450_000;
const READABLE_SIDE = 2_000;

function escape(text: string): string {
  return text.replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
}

/** The contact sheet's HTML: one row per theme, one column per width. */
interface SheetRow {
  theme: string;
  images: { label: string; file: string; width: number; height: number }[];
}

function sheetPage(title: string, rows: readonly SheetRow[], rowHeight: number): string {
  const cells = rows
    .map(
      (row) =>
        `<div class="row">${row.images
          .map(
            (image) =>
              `<figure><img src="../${escape(image.file)}" width="${String(Math.round((image.width * rowHeight) / image.height))}" height="${String(rowHeight)}" alt=""><figcaption>${escape(image.label)} · ${escape(row.theme)}</figcaption></figure>`,
          )
          .join("")}</div>`,
    )
    .join("");
  return `<!doctype html><meta charset="utf-8"><style>
body{margin:0;padding:12px;background:#888;font:14px system-ui,sans-serif;color:#111;width:max-content}
h1{font-size:16px;margin:0 0 8px}.row{display:flex;gap:12px;margin-bottom:12px}
figure{margin:0}img{display:block;border:1px solid #333}figcaption{padding-top:2px}
</style><h1>${escape(title)}</h1>${cells}`;
}

async function sheets(records: readonly CaptureRecord[]): Promise<string[]> {
  const groups = new Map<string, CaptureRecord[]>();
  for (const record of records) {
    const key = `${record.kind}-${record.id}`;
    groups.set(key, [...(groups.get(key) ?? []), record]);
  }
  // A run drawn again leaves no sheet from the time before: one for both
  // themes would sit beside the two that took its place.
  const folder = join(runDirectory(), "sheets");
  if (existsSync(folder)) {
    for (const name of readdirSync(folder)) if (/\.(?:png|html)$/.test(name)) rmSync(join(folder, name));
  }
  const browser = await chromium.launch();
  const written: string[] = [];
  try {
    // A short window, so a sheet of one row is no taller than its row.
    const page = await browser.newPage({ deviceScaleFactor: 1, viewport: { width: 1280, height: 200 } });
    for (const [key, group] of groups) {
      const rows = THEMES.map((theme) => ({
        theme,
        images: VIEWPORTS.flatMap((viewport) => {
          const record = group.find((entry) => entry.viewport === viewport.name && entry.theme === theme);
          // A page's first screen; a task's last state.
          const file = record?.files.filter((name) => name.endsWith(".png") && !name.includes(".tile-") && !name.endsWith(".full.png")).at(record.kind === "page" ? 0 : -1);
          return file ? [{ label: viewport.name, file, width: viewport.width, height: viewport.height }] : [];
        }),
      })).filter((row) => row.images.length > 0);
      if (rows.length === 0) continue;
      const first = group[0];
      const title = `${first?.label ?? key} (${first?.path ?? ""})`;
      const draw = async (name: string, part: readonly SheetRow[], rowHeight: number): Promise<Buffer> => {
        const html = write(`sheets/${name}.html`, sheetPage(title, part, rowHeight));
        await page.goto(pathToFileURL(join(runDirectory(), html)).href);
        await page.waitForLoadState("load");
        return page.screenshot({ fullPage: true });
      };
      // Both themes on one sheet where that is light enough to be read;
      // otherwise a sheet for each, drawn smaller until it is.
      const both = await draw(key, rows, SHEET_ROW);
      if (both.byteLength <= READABLE_BYTES || rows.length === 1) {
        written.push(write(`sheets/${key}.png`, both));
        continue;
      }
      for (const row of rows) {
        let rowHeight = SHEET_ROW;
        let sheet = await draw(`${key}-${row.theme}`, [row], rowHeight);
        while (sheet.byteLength > READABLE_BYTES && rowHeight > 200) {
          rowHeight = Math.round(rowHeight * 0.85);
          sheet = await draw(`${key}-${row.theme}`, [row], rowHeight);
        }
        written.push(write(`sheets/${key}-${row.theme}.png`, sheet));
      }
    }
  } finally {
    await browser.close();
  }
  return written;
}

/** A PNG file's weight and its sides, read from its header. */
function pictureSize(relativePath: string): { bytes: number; width: number; height: number } | null {
  const path = join(runDirectory(), relativePath);
  if (!existsSync(path)) return null;
  const header = Buffer.alloc(24);
  const file = openSync(path, "r");
  try {
    readSync(file, header, 0, 24, 0);
  } finally {
    closeSync(file);
  }
  return { bytes: statSync(path).size, width: header.readUInt32BE(16), height: header.readUInt32BE(20) };
}

/** Why an agent's tools would not pass a picture on whole, or `null` when they would. */
function tooLarge(relativePath: string): string | null {
  const size = pictureSize(relativePath);
  if (!size) return null;
  const reasons = [
    ...(size.bytes > READABLE_BYTES ? [`${String(Math.round(size.bytes / 1000))} KB`] : []),
    ...(Math.max(size.width, size.height) > READABLE_SIDE ? [`${String(size.width)} x ${String(size.height)} pixels`] : []),
  ];
  return reasons.length > 0 ? reasons.join(", ") : null;
}

export default async function teardown(): Promise<void> {
  const folder = join(runDirectory(), "records");
  if (!existsSync(folder)) return;
  const records = readdirSync(folder)
    .filter((name) => name.endsWith(".json"))
    .sort()
    .map((name) => JSON.parse(readFileSync(join(folder, name), "utf8")) as CaptureRecord);
  write("index.json", `${JSON.stringify({ site: BASE_URL, run: process.env.DOGFOOD_RUN, records }, null, 2)}\n`);
  const drawn = await sheets(records);
  const lines = [
    `# Dogfooding harness run ${process.env.DOGFOOD_RUN ?? ""}`,
    "",
    `Site: ${BASE_URL}. Files are relative to this folder.`,
    "",
    "Start with the contact sheets: each shows a page type's first screen at",
    `${VIEWPORTS.map((viewport) => String(viewport.width)).join(", ")} wide, light above dark, or one sheet for each theme where`,
    "one for both would be too heavy to read (a task's last state at the sizes it ran at).",
    "A solid block over a paragraph is the harness's mask of a mail address, not the site's.",
    "",
    ...drawn.map((file) => `- ${file}`),
    "",
    "Each page capture also has viewport-high tiles (`.tile-NN.png`, for reading a",
    "long page), the accessibility tree (`.aria.yml`) and the whole page",
    "(`.full.png`). A whole page is for a person's eye: it is longer than an",
    "agent's tools pass on, so an agent reads the tiles.",
    "",
    "| Kind | Id | Path | Viewport | Theme | Status | LCP ms | CLS | KB | Problems | Files |",
    "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
  ];
  for (const record of records) {
    const measures = record.measures;
    const problems = [
      ...(measures?.overflowX ? ["horizontal overflow"] : []),
      ...(measures?.strayScroll.length ? [`stray scroll: ${measures.strayScroll.join(", ")}`] : []),
      ...record.errors.map((error) => `console: ${error.slice(0, 120)}`),
      ...record.violations.map((violation) => `CSP ${violation.directive}`),
    ];
    lines.push(
      `| ${record.kind} | ${record.id} | ${record.path} | ${record.viewport} | ${record.theme} | ${String(record.status)} | ` +
        `${String(measures?.timings.lcp ?? "")} | ${String(measures?.timings.cls ?? "")} | ` +
        `${String(Math.round((measures?.transfer.bytes ?? 0) / 1024))} | ${problems.join("; ").replaceAll("|", "\\|") || "none"} | ` +
        `${record.files.filter((file) => !file.includes(".tile-")).join("<br>")} |`,
    );
  }
  // The whole pages aside, every picture should reach an agent as it is.
  const heavy = [...drawn, ...records.flatMap((record) => record.files.filter((file) => file.endsWith(".png") && !file.endsWith(".full.png")))]
    .map((file) => ({ file, why: tooLarge(file) }))
    .filter((entry) => entry.why !== null);
  if (heavy.length > 0) {
    lines.push("", "## Pictures too large to read whole", "", "An agent's tools shrink or recompress these, so read a tile or a smaller capture in their place.", "");
    for (const entry of heavy) lines.push(`- ${entry.file}: ${entry.why ?? ""}`);
  }
  const noted = records.filter((record) => (record.notes ?? []).length > 0);
  if (noted.length > 0) {
    lines.push("", "## What the tasks saw", "", "What the site did at each step of a task: a measurement, never a verdict.", "");
    for (const record of noted) {
      lines.push(`- **${record.id}** at ${record.viewport}, ${record.theme}:`, ...(record.notes ?? []).map((text) => `  - ${text}`));
    }
  }
  write("index.md", `${lines.join("\n")}\n`);
}
