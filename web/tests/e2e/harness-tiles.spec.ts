// web/tests/e2e/harness-tiles.spec.ts
// The dogfooding harness draws a whole page as its window shows it, and cuts the
// page's tiles from that picture (issue #591). Where a scrollbar takes room a
// page has two heights: with it, and as Chromium draws a whole page, without it.
// A tile measured on the first and drawn from the second started below the end
// of the page when a multiple of the window's height lay between the two, and
// the capture of a series' page failed two staging deploys. This
// file's browser draws scrollbars, as the harness's does (a browser's switches
// are set for a whole file); its pages are made up, so it needs no site.
import { randomUUID } from "node:crypto";
import { readFileSync, rmSync } from "node:fs";
import { join } from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { MAX_TILES } from "../dogfood/pages.ts";
import { LAUNCH, runDirectory, screenshots } from "../dogfood/support.ts";

const WINDOW = { width: 320, height: 568 };

test.use({ launchOptions: LAUNCH, viewport: WINDOW });

// A folder of this file's own under the git-ignored web/dogfood-out/, removed after it.
const RUN = `tiles-test-${randomUUID()}`;
let before: string | undefined;
test.beforeEach(() => {
  before = process.env.DOGFOOD_RUN;
  process.env.DOGFOOD_RUN = RUN;
});
test.afterEach(() => {
  rmSync(runDirectory(), { recursive: true, force: true });
  if (before === undefined) delete process.env.DOGFOOD_RUN;
  else process.env.DOGFOOD_RUN = before;
});

/** A picture's sides, from its PNG header. */
function sides(file: string): { width: number; height: number } {
  const data = readFileSync(join(runDirectory(), file));
  return { width: data.readUInt32BE(16), height: data.readUInt32BE(20) };
}

/** The colours of a picture's first and last rows, read on a page of its own. */
async function ends(page: Page, file: string): Promise<number[][]> {
  const data = readFileSync(join(runDirectory(), file)).toString("base64");
  return page.evaluate(
    async (encoded) => {
      const image = new Image();
      image.src = `data:image/png;base64,${encoded}`;
      await image.decode();
      const canvas = document.createElement("canvas");
      canvas.width = image.naturalWidth;
      canvas.height = image.naturalHeight;
      const context = canvas.getContext("2d");
      context?.drawImage(image, 0, 0);
      return [0, image.naturalHeight - 1].map((y) => [...(context?.getImageData(150, y, 1, 1).data ?? [])].slice(0, 3));
    },
    data,
  );
}

/**
 * A page of `bands`, each as high as the window and a colour of its own, a block
 * `rest` high, and two blocks 155 by 240: side by side in the window's 320
 * pixels, one above the other in the 305 its scrollbar leaves.
 */
async function show(page: Page, bands: number, rest: number): Promise<void> {
  const rows = Array.from(
    { length: bands },
    (_, index) => `<div style="height:${String(WINDOW.height)}px;background:rgb(${String(10 + index * 15)},80,120)"></div>`,
  ).join("");
  const block = '<div style="float:left;width:155px;height:240px;background:#888"></div>';
  await page.setContent(
    `<!doctype html><style>body{margin:0}</style>${rows}<div style="height:${String(rest)}px"></div><div style="display:flow-root">${block}${block}</div>`,
  );
}

/** The page's height as the window shows it, and without its scrollbar. */
async function heights(page: Page): Promise<{ shown: number; bare: number; width: number }> {
  return page.evaluate(() => {
    const root = document.documentElement;
    const shown = root.scrollHeight;
    const width = root.clientWidth;
    root.style.scrollbarWidth = "none";
    const bare = root.scrollHeight;
    root.style.scrollbarWidth = "";
    return { shown, bare, width };
  });
}

test("a page with a multiple of the window's height between its two heights is cut whole", async ({ page, context }) => {
  await show(page, 5, 200);
  // The case itself: a seventh tile at 3,408 is inside one height and past the other.
  expect(await heights(page)).toEqual({ shown: 3520, bare: 3280, width: 305 });
  expect(6 * WINDOW.height).toBeGreaterThan(3280);
  expect(6 * WINDOW.height).toBeLessThan(3520);

  const shots = await screenshots(page, "two-heights");
  expect(sides(shots.full)).toEqual({ width: 305, height: 3520 });
  expect(shots.tiles.map(sides)).toEqual([568, 568, 568, 568, 568, 568, 112].map((height) => ({ width: 305, height })));

  // Each tile is its own part of the page, in order.
  const reader = await context.newPage();
  for (const [index, file] of shots.tiles.slice(0, 5).entries()) {
    const band = [10 + index * 15, 80, 120];
    expect(await ends(reader, file), file).toEqual([band, band]);
  }
  // The page is drawn as 305 pixels lay it out: its last block is under the one
  // before. Laid out over 320 they stand side by side, and this tile is blank.
  const grey = [136, 136, 136];
  expect(await ends(reader, shots.tiles[6] ?? "")).toEqual([grey, grey]);
  // The page is left as it was found.
  expect(await heights(page)).toEqual({ shown: 3520, bare: 3280, width: 305 });
});

test("a page longer than the most tiles kept is cut into that many", async ({ page }) => {
  await show(page, MAX_TILES + 2, 0);
  const { tiles } = await screenshots(page, "long");
  expect(tiles).toHaveLength(MAX_TILES);
  expect(tiles.map(sides)).toEqual(tiles.map(() => ({ width: 305, height: WINDOW.height })));
});
