// web/tests/unit/kit.test.ts
// No component carries a one-off class (Phase 7 Step 7; ADR-0015 decision 3;
// AGENTS.md Design rules). A page is composed from the kit (src/styles/kit.css,
// src/components/ui/) and the tokens' own utilities, so a look is written once.
// A one-off class is one that writes a look no token names or that the kit
// already gives:
//
// - a colour, a type size, a radius, a shadow or a ring written out in
//   brackets (`text-[13px]`, `ring-[3px]`);
// - a colour of Tailwind's palette (`text-white`, `bg-red-500`);
// - a `dark:` variant: the theme is the tokens', which have a dark value each;
// - a token at part strength (`bg-muted/40`), a colour no contrast pair holds;
// - a control's own edge or focus ring (`border-input`, `ring-ring`), which is
//   the kit's `control`, `tab` or `buttonVariants()` to give.
//
// Brackets that place things (a grid's columns, a breakpoint) are layout, not a
// look, and stay. The kit's own stylesheets are held the other way round: they
// write no colour of their own, only tokens. tests/e2e/targets.spec.ts holds
// what a class cannot show: that every field on a sample page is the kit's.
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

const SOURCE = fileURLToPath(new URL("../../src/", import.meta.url));

function files(directory: string): string[] {
  return readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const path = join(directory, entry.name);
    return entry.isDirectory() ? files(path) : [path];
  });
}

const relative = (path: string) => path.slice(SOURCE.length).split("\\").join("/");

/** The properties a bracket may not write: a look. Sizes and places (w-, max-h-, grid-cols-, a breakpoint) are layout. */
const LOOK = "text|bg|border|ring|shadow|rounded|outline|fill|stroke|font|leading|tracking|decoration|accent|caret|from|via|to";
const PALETTE =
  "white|black|(?:slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose)-\\d{2,3}";

/** Each kind of one-off class, with its name. `kit` marks the one the kit's own components may write. */
const ONE_OFF: readonly { name: string; pattern: RegExp; kit?: true }[] = [
  { name: "a look written out in brackets", pattern: new RegExp(`(?<![\\w-])(?:${LOOK})-\\[[^\\]]*\\]`, "g") },
  { name: "a palette colour", pattern: new RegExp(`(?<![\\w-])(?:${LOOK})-(?:${PALETTE})(?![\\w-])`, "g") },
  { name: "a dark: variant", pattern: /(?<![\w-])dark:[\w[\]/.:-]+/g },
  { name: "a token at part strength", pattern: new RegExp(`(?<![\\w-])(?:${LOOK})-[a-z][a-z-]*/\\d+(?![\\w-])`, "g") },
  {
    name: "a control's own edge or focus ring",
    pattern: /(?<![\w-])(?:border-input|(?:focus-visible:|focus:)?ring-(?:ring|destructive)|focus-visible:border-ring|outline-none)(?![\w-])/g,
    kit: true,
  },
];

/** The classes a file writes: every quoted or template string's words. Comments are left out. */
function classes(text: string): string {
  return text.replace(/\/\*[\s\S]*?\*\//g, "").replace(/^\s*\/\/.*$/gm, "");
}

describe("the kit (Phase 7 Step 7)", () => {
  const sources = files(SOURCE).filter((path) => /\.(?:astro|ts|tsx)$/.test(path));

  it("has files to read", () => {
    expect(sources.length).toBeGreaterThan(60);
  });

  it("is what every component is drawn from: no one-off class under src/", () => {
    const found: string[] = [];
    for (const path of sources) {
      const name = relative(path);
      const text = classes(readFileSync(path, "utf8"));
      for (const kind of ONE_OFF) {
        if (kind.kit && name.startsWith("components/ui/")) continue;
        for (const match of text.matchAll(kind.pattern)) found.push(`${name}: ${match[0]} (${kind.name})`);
      }
    }
    expect(found).toEqual([]);
  });

  it("finds each kind of one-off class when there is one", () => {
    const sample: [string, string][] = [
      ['<p class="text-[13px]">', "a look written out in brackets"],
      ['className="focus-visible:ring-[3px]"', "a look written out in brackets"],
      ['class="bg-red-500 p-2"', "a palette colour"],
      ['"bg-destructive text-white"', "a palette colour"],
      ['"border dark:border-input"', "a dark: variant"],
      ['"rounded-md bg-muted/40"', "a token at part strength"],
      ['"rounded-md border border-input px-3"', "a control's own edge or focus ring"],
      ['"focus-visible:ring-ring"', "a control's own edge or focus ring"],
    ];
    for (const [text, name] of sample) {
      const kinds = ONE_OFF.filter((kind) => [...text.matchAll(kind.pattern)].length > 0).map((kind) => kind.name);
      expect(kinds, text).toContain(name);
    }
    // Layout in brackets, a token's own utility and a fraction are not one-offs.
    for (const text of ['"grid grid-cols-[auto_minmax(0,1fr)]"', '"max-w-[calc(100vw-2rem)]"', '"bg-muted text-muted-foreground"', '"w-11/20 border-border-strong"', '"after:content-[\'/\']"']) {
      expect(ONE_OFF.flatMap((kind) => [...text.matchAll(kind.pattern)].map((match) => match[0])), text).toEqual([]);
    }
  });

  it("writes no colour of its own: the kit's stylesheet reads tokens only", () => {
    const kit = readFileSync(join(SOURCE, "styles", "kit.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
    expect(kit.match(/oklch\(|rgba?\(|hsla?\(|#[0-9a-f]{3,8}\b/gi)).toBeNull();
    // Every colour it sets is a token's.
    const COLOURED = /^(?:background|color|accent-color|outline|outline-color|border|border-[a-z-]+)$/;
    const colours = kit
      .split(/[;{}]/)
      .map((line) => line.split(":").map((part) => part.trim()))
      .filter((parts) => parts.length === 2 && COLOURED.test(parts[0] ?? ""))
      .map((parts) => parts[1] ?? "");
    expect(colours.length).toBeGreaterThan(20);
    for (const value of colours) {
      const named = value.replace(/var\(--[\w-]+\)/g, "").replace(/\b(?:\d*\.?\d+(?:rem|px)|solid|transparent|inherit|0)\b/g, "").trim();
      expect(named, value).toBe("");
    }
  });

  it("keeps every colour in the tokens: the site's stylesheet writes one only in its :root blocks", () => {
    const css = readFileSync(join(SOURCE, "styles", "global.css"), "utf8").replace(/\/\*[\s\S]*?\*\//g, "");
    const light = css.search(/^:root\s*\{/m);
    const dark = css.search(/@media \(prefers-color-scheme: dark\)\s*\{/);
    const close = (from: number) => {
      let depth = 0;
      for (let at = css.indexOf("{", from); at < css.length; at += 1) {
        if (css.charAt(at) === "{") depth += 1;
        if (css.charAt(at) === "}") depth -= 1;
        if (depth === 0) return at;
      }
      throw new Error("unbalanced braces");
    };
    const outside = css.slice(0, light) + css.slice(close(light) + 1, dark) + css.slice(close(dark) + 1);
    expect(outside.match(/oklch\(|rgba?\(|hsla?\(|#[0-9a-f]{3,8}\b/gi)).toBeNull();
  });
});
