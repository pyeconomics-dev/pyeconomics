// web/tests/unit/og-image.test.ts
// The font of the social images (src/lib/og-image.ts). The library that draws
// them never fails on a font it lacks: without the bold file it thickens the
// regular one, for an unknown font name it takes any font it was given, and for
// a missing letter it draws an empty box. Each image stays a 1200x630 PNG, so
// the built site's tests pass. These tests compare no picture with a stored one,
// so a font update that keeps its name, its two weights and the letters passes.
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { pathToFileURL } from "node:url";

import type { CanvasKit, CanvasKitInitOptions } from "canvaskit-wasm";
import { beforeAll, describe, expect, it } from "vitest";

import { drawOgImage, OG_FONT_FILES, OG_TEXT } from "@/lib/og-image";
import { sitePages, type SitePage } from "@/lib/pages";

type Weight = "Bold" | "Normal";

const WORDS = "Bond pricing and yield";
const TEXTS = [
  {
    text: "title",
    file: OG_FONT_FILES.title,
    font: OG_TEXT.title,
    weight: "Bold",
    read: (page: SitePage) => page.title,
    page: { title: WORDS, description: "" },
    set: (weight: Weight) => ({ ...OG_TEXT, title: { ...OG_TEXT.title, weight } }),
  },
  {
    text: "description",
    file: OG_FONT_FILES.description,
    font: OG_TEXT.description,
    weight: "Normal",
    read: (page: SitePage) => page.description,
    page: { title: " ", description: WORDS },
    set: (weight: Weight) => ({ ...OG_TEXT, description: { ...OG_TEXT.description, weight } }),
  },
];

let kit: CanvasKit;

beforeAll(async () => {
  // The copy of CanvasKit the library itself draws with.
  const library = createRequire(createRequire(import.meta.url).resolve("astro-og-canvas"));
  const entry = pathToFileURL(library.resolve("canvaskit-wasm/full")).href;
  const { default: init } = (await import(/* @vite-ignore */ entry)) as {
    default: (options: CanvasKitInitOptions) => Promise<CanvasKit>;
  };
  kit = await init({ locateFile: (file) => library.resolve(`canvaskit-wasm/bin/full/${file}`) });
});

/** A font file's bytes, as CanvasKit takes them. */
function fontData(file: string): ArrayBuffer {
  return new Uint8Array(readFileSync(file)).buffer;
}

/** The last column of an image that holds text. */
function rightEdge(png: Uint8Array): number {
  const image = kit.MakeImageFromEncoded(png);
  if (!image) throw new Error("the image does not decode");
  const [width, height] = [image.width(), image.height()];
  const pixels = image.readPixels(0, 0, {
    width,
    height,
    colorType: kit.ColorType.RGBA_8888,
    alphaType: kit.AlphaType.Unpremul,
    colorSpace: kit.ColorSpace.SRGB,
  });
  if (!pixels) throw new Error("the image has no pixels");
  // Red alone: the text is near white, the ground and the accent are not.
  let edge = 0;
  for (let at = 0; at < pixels.length; at += 4) {
    if (Number(pixels.at(at)) > 150) edge = Math.max(edge, (at / 4) % width);
  }
  return edge;
}

describe("the social images' font", () => {
  it.each(TEXTS)("is the one the $text names", ({ file, font }) => {
    const name = kit.FontMgr.FromData(fontData(file))?.getFamilyName(0);
    expect(font.families).toEqual([name]);
  });

  it.each(TEXTS)("has every letter of every page's $text", ({ file, read }) => {
    const typeface = kit.Typeface.MakeTypefaceFromData(fontData(file));
    if (!typeface) throw new Error(`${file} is not a font`);
    const pages = sitePages("app"); // the site's pages and the local app's own
    const missing = pages.flatMap((page) =>
      [...new Set(read(page))]
        .filter((letter) => typeface.getGlyphIDs(letter).at(0) === 0)
        .map((letter) => `${page.path}: ${letter}`),
    );
    expect(pages.length).toBeGreaterThan(0);
    expect(missing).toEqual([]);
  });

  // A real bold's letters are wider than the regular's. A thickened regular's
  // are not, and neither are those of a font standing in for both weights.
  it.each(TEXTS)("draws the $text in its own weight", async ({ font, weight, page, set }) => {
    const draw = async (drawn: Weight) => {
      const png = new Response(await drawOgImage(page, { cacheDir: false, font: set(drawn) }));
      return rightEdge(new Uint8Array(await png.arrayBuffer()));
    };
    expect(font.weight).toBe(weight);
    expect((await draw("Bold")) / (await draw("Normal"))).toBeGreaterThan(1.02);
  });
});
