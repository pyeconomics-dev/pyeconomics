// web/tests/unit/tokens.test.ts
// The design tokens' contrast (Phase 5 Step 17), computed from global.css in
// both themes: every pair of a text token and the surface it is written on
// reaches 4.5:1 (WCAG 2.2 SC 1.4.3), and every interface boundary and the
// focus ring reaches 3:1 against the surfaces they sit on (SC 1.4.11). A new
// token that carries text or marks a control joins TEXT or BOUNDARIES. axe
// checks the rendered pages; this checks the palette itself, every pair, in
// both themes, including pairs no sample page happens to show.
//
// Phase 7 Step 7 (ADR-0015 decisions 3 and 9) adds the kit's tokens: the two
// surfaces join the pairs below; the type steps, the reading measure and the
// two target sizes are held to what the decisions say; and density is three
// spacing names that each layout sets and nothing else, in a rule that sets
// nothing else, which no component asks about.
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

import { contrastRatio, oklchToRgb, parseColour, themeTokens } from "@/lib/contrast";
import { LAYOUT_NAMES } from "@/lib/layouts";

const SOURCE = fileURLToPath(new URL("../../src/", import.meta.url));
const CSS = readFileSync(join(SOURCE, "styles", "global.css"), "utf8");
const KIT = readFileSync(join(SOURCE, "styles", "kit.css"), "utf8");
const THEMES = themeTokens(CSS);

/** Text tokens and the surfaces each is written on: 4.5:1. */
const TEXT: readonly [string, readonly string[]][] = [
  ["foreground", ["background", "card", "muted", "accent", "secondary", "surface-panel", "surface-answer"]],
  ["card-foreground", ["card"]],
  ["muted-foreground", ["background", "card", "muted", "surface-panel", "surface-answer"]],
  // A button's words, at rest and under the pointer (ui/button.tsx).
  ["primary-foreground", ["primary", "primary-hover"]],
  ["secondary-foreground", ["secondary", "accent"]],
  ["accent-foreground", ["accent"]],
  ["link", ["background", "card", "muted", "surface-panel", "surface-answer"]],
  // A field's error and a run's outcome are written on a tool's panel.
  ["destructive", ["background", "card", "surface-panel"]],
  ["success", ["background", "card", "surface-panel"]],
  ["highlight-foreground", ["highlight"]],
  // The header's words on its ground, and the code box's on its own.
  ["header-fg", ["header-bg", "header-hover"]],
  ["header-muted", ["header-bg", "header-hover"]],
  ["code-fg", ["code-bg"]],
];

/** Interface boundaries and focus, and the surfaces they sit on: 3:1. */
const BOUNDARIES: readonly [string, readonly string[]][] = [
  // A field's edge (the kit's control), on the page, a card and a tool's panel.
  ["input", ["background", "card", "surface-panel"]],
  ["ring", ["background", "card", "muted", "surface-panel", "surface-answer", "header-bg"]],
  ["primary", ["background", "card", "surface-panel"]],
  // An answer's rule at its leading edge, and a callout's edge by its tone.
  ["link", ["surface-answer"]],
  ["destructive", ["background", "card", "surface-panel"]],
  ["success", ["background", "card", "surface-panel"]],
  // The edge of the header's search box and menu button.
  ["header-border-strong", ["header-bg", "header-input-bg"]],
];

describe("contrast arithmetic", () => {
  it("matches WCAG's own end points", () => {
    const black = parseColour("#000000", new Map());
    const white = parseColour("#ffffff", new Map());
    expect(contrastRatio(black, white)).toBeCloseTo(21, 5);
    expect(contrastRatio(white, white)).toBeCloseTo(1, 5);
  });

  it("converts OKLCH to sRGB", () => {
    const white = oklchToRgb(1, 0, 0);
    expect(white.r).toBeCloseTo(1, 3);
    expect(white.g).toBeCloseTo(1, 3);
    expect(white.b).toBeCloseTo(1, 3);
    // CSS Color 4's example: oklch(62.8% 0.2577 29.23) is sRGB red.
    const red = oklchToRgb(0.628, 0.2577, 29.23);
    expect(red.r).toBeCloseTo(1, 2);
    expect(red.g).toBeCloseTo(0, 2);
    expect(red.b).toBeCloseTo(0, 2);
  });

  it("composites a translucent colour over its surface", () => {
    const tokens = new Map([["base", "#ffffff"]]);
    const half = parseColour("oklch(0 0 0 / 50%)", tokens);
    expect(half.a).toBe(0.5);
    expect(contrastRatio(half, parseColour("var(--base)", tokens))).toBeLessThan(5);
  });
});

for (const [theme, tokens] of Object.entries(THEMES)) {
  describe(`the ${theme} theme`, () => {
    const colour = (name: string) => {
      const value = tokens.get(name);
      if (value === undefined) throw new Error(`global.css sets no --${name} in the ${theme} theme`);
      return parseColour(value, tokens);
    };

    for (const [text, surfaces] of TEXT) {
      for (const surface of surfaces) {
        it(`--${text} on --${surface} reaches 4.5:1`, () => {
          expect(contrastRatio(colour(text), colour(surface))).toBeGreaterThanOrEqual(4.5);
        });
      }
    }

    for (const [boundary, surfaces] of BOUNDARIES) {
      for (const surface of surfaces) {
        it(`--${boundary} against --${surface} reaches 3:1`, () => {
          expect(contrastRatio(colour(boundary), colour(surface))).toBeGreaterThanOrEqual(3);
        });
      }
    }
  });
}

/** A length a token holds, in CSS pixels at the default size of 16. */
function pixels(value: string | undefined): number {
  const found = /^(-?[\d.]+)(rem|px)$/.exec(value ?? "");
  if (!found) throw new Error(`not a length this test reads: ${String(value)}`);
  return Number(found[1]) * (found[2] === "rem" ? 16 : 1);
}

/** Every rule of a stylesheet: its selector and its declarations, comments left out and at-rules opened. */
function rules(css: string): { selector: string; declarations: string[] }[] {
  const text = css.replace(/\/\*[\s\S]*?\*\//g, "");
  return [...text.matchAll(/([^{}]+)\{([^{}]*)\}/g)].map((found) => ({
    selector: (found[1] ?? "").trim(),
    declarations: (found[2] ?? "")
      .split(";")
      .map((part) => part.trim())
      .filter(Boolean),
  }));
}

function files(directory: string): string[] {
  return readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const path = join(directory, entry.name);
    return entry.isDirectory() ? files(path) : [path];
  });
}

describe("the kit's tokens (Phase 7 Step 7; ADR-0015 decisions 3 and 9)", () => {
  const light = THEMES.light;

  it("names a type step for a label, a value, an answer and an id, each with a weight apart from the text's", () => {
    for (const step of ["text-label", "text-value", "text-id"]) expect(pixels(light.get(step)), step).toBeGreaterThanOrEqual(12);
    expect(light.get("text-answer")).toMatch(/^clamp\(/);
    // What is typed in a field is a value: under 16 pixels, a phone zooms the page in on it.
    expect(pixels(light.get("text-value"))).toBeGreaterThanOrEqual(16);
    // An id is smaller than the words it stands beside, a label smaller than a value.
    expect(pixels(light.get("text-id"))).toBeLessThan(pixels(light.get("text-label")));
    expect(pixels(light.get("text-label"))).toBeLessThan(pixels(light.get("text-value")));
    const weights = ["weight-text", "weight-value", "weight-label", "weight-answer"].map((name) => Number(light.get(name)));
    expect(weights.every(Number.isFinite)).toBe(true);
    expect(weights).toEqual([...new Set(weights)].sort((a, b) => a - b));
  });

  it("sets the reading measure at 68 characters of the text face, in rem, and the two target sizes at WCAG's 44 and 24 pixels", () => {
    // 68 of Literata's figures at 16 pixels: 630 pixels (scripts/late-font-probe.ts measured the figure's width).
    expect(pixels(light.get("measure-reading"))).toBe(630);
    expect(pixels(light.get("target-primary"))).toBe(44);
    expect(pixels(light.get("target-min"))).toBe(24);
  });

  it("writes no width in ch, which is the width of whichever font is drawn (issue #359)", () => {
    // The fallback faces' zero is 13% wider than Literata's: a box sized in ch
    // changes width when the font arrives, and what it holds is set again.
    const lengths = (css: string) => css.replace(/\/\*[\s\S]*?\*\//g, "").match(/\b\d*\.?\d+ch\b/g);
    expect(lengths(CSS)).toBeNull();
    expect(lengths(KIT)).toBeNull();
    const classes = files(SOURCE)
      .filter((path) => /\.(?:astro|ts|tsx)$/.test(path))
      .filter((path) => /\d+ch\]|\bmax-w-prose\b/.test(readFileSync(path, "utf8")))
      .map((path) => path.slice(SOURCE.length).split("\\").join("/"));
    expect(classes).toEqual([]);
  });

  it("gives each layout the three spacing names, and a [data-layout] rule nothing else", () => {
    const SPACING = ["--space-block", "--space-inline", "--space-row"];
    const found = [...rules(CSS), ...rules(KIT)].filter((rule) => rule.selector.includes("data-layout"));
    expect(found.map((rule) => rule.selector)).toEqual(LAYOUT_NAMES.map((name) => `[data-layout="${name}"]`));
    for (const rule of found) {
      expect(rule.declarations.map((line) => line.split(":")[0]?.trim()).sort(), rule.selector).toEqual(SPACING);
      for (const line of rule.declarations) expect(pixels(line.split(":")[1]?.trim()), line).toBeGreaterThan(0);
    }
    // The names have a value before any layout sets one (a page drawn outside the three).
    for (const name of SPACING) expect(pixels(light.get(name.slice(2))), name).toBeGreaterThan(0);
    // The Workbench is the compact one.
    const row = (layout: string) => pixels(found.find((rule) => rule.selector.includes(layout))?.declarations.find((line) => line.startsWith("--space-row"))?.split(":")[1]?.trim());
    expect(row("workbench")).toBeLessThan(row("library"));
    expect(row("workbench")).toBeLessThan(row("field-guide"));
  });

  it("names no spacing key after what a display class ends in (the pills of /sources/)", () => {
    // Tailwind reads `inline-<key>` as a width and `block-<key>` as a height. A
    // spacing key named `block` made the class `inline-block` three rem wide,
    // and `flex`, `grid` and `table` would do the same to their inline classes.
    const TOKENS = readFileSync(join(SOURCE, "styles", "tokens.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
    const keys = TOKENS.split("--spacing-").slice(1).map((rest) => rest.slice(0, rest.indexOf(":")).trim());
    expect(keys).toEqual(["target", "target-min", "layout-block", "layout-row", "layout-inline"]);
    const ENDINGS = ["block", "flex", "grid", "table", "inline"];
    expect(keys.filter((key) => ENDINGS.includes(key))).toEqual([]);
  });

  it("is asked about by no component: only the layout itself and its table name data-layout", () => {
    const asking = files(SOURCE)
      .filter((path) => /\.(?:astro|ts|tsx|css)$/.test(path))
      .filter((path) => /data-layout|\[layout=|dataset\.layout/.test(readFileSync(path, "utf8")))
      .map((path) => path.slice(SOURCE.length).split("\\").join("/"))
      .sort();
    expect(asking).toEqual(["layouts/Base.astro", "lib/layouts.ts", "styles/global.css"]);
  });

  it("turns ligatures off in code, by the variant and by the features (the baseline's B2)", () => {
    const code = rules(CSS).find((rule) => /(^|,)\s*code\s*,/.test(rule.selector) && rule.declarations.some((line) => line.startsWith("font-variant-ligatures")));
    expect(code?.selector.split(",").map((part) => part.trim())).toEqual(expect.arrayContaining(["code", "kbd", "samp", "pre", ".code-box"]));
    expect(code?.declarations).toContain("font-variant-ligatures: none");
    expect(code?.declarations).toContain('font-feature-settings: "liga" 0, "clig" 0, "calt" 0');
  });
});
