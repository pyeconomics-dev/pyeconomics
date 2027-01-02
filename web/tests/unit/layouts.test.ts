// web/tests/unit/layouts.test.ts
// The layout table (Phase 7 Step 7; src/lib/layouts.ts) is ADR-0015 decision
// 1's: every route the decision's table names, under the layout it gives, read
// here from the ADR itself, so the two cannot drift. What the code adds to the
// ADR's own words is named (UNNAMED_ROUTES), each path belongs to one row, and
// a route no row matches is an error, which is what fails a build
// (Base.astro). tests/site/site.test.ts holds the built pages to the table.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

import { LAYOUTS, LAYOUT_NAMES, UNNAMED_ROUTES, layoutOf, layoutRow, routeOf, takes, type Layout } from "@/lib/layouts";

const ADR = readFileSync(fileURLToPath(new URL("../../../docs/adr/0015-website-experience.md", import.meta.url)), "utf8");

/** The decision's table: each layout's name and the cell that lists its pages. */
function decided(): Map<string, string> {
  const start = ADR.indexOf("| Layout | For | Pages |");
  const lines = ADR.slice(start).split("\n");
  const rows = lines.slice(2, lines.findIndex((line, at) => at > 1 && !line.startsWith("|")));
  return new Map(
    rows.map((line): [string, string] => {
      const cells = line.split("|").map((cell) => cell.trim());
      return [cells[1] ?? "", cells[3] ?? ""];
    }),
  );
}

const slug = (name: string) => name.toLowerCase().replaceAll(" ", "-");

describe("the layout table", () => {
  it("holds every route ADR-0015 decision 1 names, under the layout it gives", () => {
    const table = decided();
    expect([...table.keys()].map(slug)).toEqual([...LAYOUT_NAMES]);
    for (const [name, cell] of table) {
      const named = [...cell.matchAll(/`([^`]+)`/g)].map((found) => found[1] ?? "").sort();
      const held = LAYOUTS.filter((row) => row.layout === slug(name) && !UNNAMED_ROUTES.includes(row.route))
        .map((row) => row.route)
        .sort();
      expect(held, name).toEqual(named);
    }
  });

  it("adds only the 404 page, which the ADR gives the Library in a word, and the problems index", () => {
    expect(UNNAMED_ROUTES).toEqual(["/404/", "/problems/"]);
    expect(decided().get("Library")).toMatch(/, 404$/);
    for (const route of UNNAMED_ROUTES) expect(LAYOUTS.find((row) => row.route === route)?.layout, route).toBe("library");
    // The index of the problem pages is no row of the decision's table.
    expect(ADR).not.toContain("`/problems/`");
  });

  it("gives each path one row", () => {
    const paths: [string, Layout][] = [
      ["/", "library"],
      ["/models/", "library"],
      ["/models/fixed-income/", "library"],
      ["/models/fixed-income/bond-pricing/", "workbench"],
      ["/data/", "library"],
      ["/data/us/unemployment/rate/", "workbench"],
      ["/data/factors/ff3/us/monthly/", "workbench"],
      ["/search/", "library"],
      ["/coverage/", "library"],
      ["/sources/", "library"],
      ["/pro/", "library"],
      ["/newsletter/", "library"],
      ["/404/", "library"],
      ["/problems/", "library"],
      ["/problems/invalid-input/", "field-guide"],
      ["/settings/", "workbench"],
      ["/guide/", "field-guide"],
      ["/guide/fixed-income/bond-pricing/", "field-guide"],
      ["/guide/paths/analyst-program-2027/level-1/", "field-guide"],
      ["/about/", "field-guide"],
      ["/assistants/", "field-guide"],
      ["/legal/", "field-guide"],
      ["/legal/privacy/", "field-guide"],
    ];
    for (const [path, layout] of paths) {
      expect(LAYOUTS.filter((row) => takes(row, path)).map((row) => row.route), path).toHaveLength(1);
      expect(layoutOf(path), path).toBe(layout);
    }
    expect(new Set(paths.map(([, layout]) => layout))).toEqual(new Set(LAYOUT_NAMES));
  });

  it("reads a path as Astro and the build write it", () => {
    expect(routeOf("/404")).toBe("/404/");
    expect(routeOf("/404.html")).toBe("/404/");
    expect(routeOf("/models/index.html")).toBe("/models/");
    expect(routeOf("/index.html")).toBe("/");
    expect(routeOf("/")).toBe("/");
    expect(layoutOf("/404.html")).toBe("library");
  });

  it("refuses a route the table lacks, which stops the build", () => {
    for (const path of ["/new-page/", "/models/a/b/c/", "/legal/a/b/", "/settings/keys/", "/og/index.png", "/data/us/rate/", "/guide/a/b/c/d/"]) {
      expect(layoutRow(path), path).toBeUndefined();
      expect(() => layoutOf(path), path).toThrow(/no layout for the route .* add it to LAYOUTS/);
    }
  });
});
