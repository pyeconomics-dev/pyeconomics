// web/src/lib/layouts.ts
// Which of the three layouts each route takes (Phase 7 Step 7; ADR-0015
// decision 1): the Library for finding and choosing, the Workbench for using a
// tool, the Field Guide for reading. LAYOUTS is that decision's table, a row
// for each route it names, in the ADR's own spelling. Base.astro writes a
// page's layout as `data-layout` on its <body>, and a page whose route no row
// takes fails the build (layoutOf throws), so a new route joins the table
// before it ships. tests/site/site.test.ts holds every built page to it, and
// tests/unit/layouts.test.ts holds the table to the ADR's.
//
// A layout sets the page's density and nothing else: global.css gives each
// `[data-layout]` its three spacing names (--space-block, --space-row,
// --space-inline), and a component reads those names without asking which
// layout it is in. Nothing under src/ but Base.astro reads this table.

/** The three layouts, as `data-layout` writes them. */
export const LAYOUT_NAMES = ["library", "workbench", "field-guide"] as const;

export type Layout = (typeof LAYOUT_NAMES)[number];

/** One row of the table: a route as ADR-0015 spells it, the paths it takes, and its layout. */
export interface LayoutRow {
  /** The route, in the ADR's spelling: `<name>` stands for one part of a path. */
  route: string;
  layout: Layout;
  /** The parts every path of the row begins with. */
  under: readonly string[];
  /** How many parts follow them, at least and at most. */
  more: readonly [number, number];
}

/**
 * ADR-0015 decision 1's table. Three rows are in the ADR's words and not its
 * code: "404" (the page Astro builds at /404/), "/guide/ and everything under
 * it" (the guide's index, a worked example's page and a study path's) and
 * "/legal/ and its pages". One row is not in it at all: /problems/, the index
 * of the problem pages the ADR gives the Field Guide. It is a list to find a
 * page in, as /models/ is to a model's page, so it takes the Library's layout.
 */
export const LAYOUTS: readonly LayoutRow[] = [
  { route: "/", layout: "library", under: [], more: [0, 0] },
  { route: "/models/", layout: "library", under: ["models"], more: [0, 0] },
  { route: "/models/<domain>/", layout: "library", under: ["models"], more: [1, 1] },
  { route: "/data/", layout: "library", under: ["data"], more: [0, 0] },
  { route: "/search/", layout: "library", under: ["search"], more: [0, 0] },
  { route: "/coverage/", layout: "library", under: ["coverage"], more: [0, 0] },
  { route: "/sources/", layout: "library", under: ["sources"], more: [0, 0] },
  { route: "/pro/", layout: "library", under: ["pro"], more: [0, 0] },
  { route: "/newsletter/", layout: "library", under: ["newsletter"], more: [0, 0] },
  { route: "/404/", layout: "library", under: ["404"], more: [0, 0] },
  { route: "/problems/", layout: "library", under: ["problems"], more: [0, 0] },
  { route: "/models/<domain>/<name>/", layout: "workbench", under: ["models"], more: [2, 2] },
  // A concept's id has three or four parts, each a part of its page's path.
  { route: "/data/<concept>/", layout: "workbench", under: ["data"], more: [3, 4] },
  { route: "/settings/", layout: "workbench", under: ["settings"], more: [0, 0] },
  { route: "/guide/", layout: "field-guide", under: ["guide"], more: [0, 3] },
  { route: "/about/", layout: "field-guide", under: ["about"], more: [0, 0] },
  { route: "/assistants/", layout: "field-guide", under: ["assistants"], more: [0, 0] },
  { route: "/problems/<slug>/", layout: "field-guide", under: ["problems"], more: [1, 1] },
  { route: "/legal/", layout: "field-guide", under: ["legal"], more: [0, 1] },
];

/** The routes LAYOUTS holds that ADR-0015's table does not name in code, each with why (the comment above). */
export const UNNAMED_ROUTES: readonly string[] = ["/404/", "/problems/"];

/** A path as the table reads it: a leading and a trailing slash, and no file name. */
export function routeOf(pathname: string): string {
  const path = pathname.replace(/(?:index)?\.html$/, "").replace(/\/+$/, "");
  return `${path.startsWith("/") ? "" : "/"}${path}/`.replace(/^\/\/$/, "/");
}

/** Whether a row takes a path. */
export function takes(row: LayoutRow, pathname: string): boolean {
  const parts = routeOf(pathname).split("/").filter(Boolean);
  const further = parts.length - row.under.length;
  return further >= row.more[0] && further <= row.more[1] && row.under.every((part, at) => parts.at(at) === part);
}

/** The row a path belongs to, or undefined where the table has none. */
export function layoutRow(pathname: string): LayoutRow | undefined {
  return LAYOUTS.find((row) => takes(row, pathname));
}

/** The layout of the page at `pathname`. A route the table lacks is an error, which fails the build. */
export function layoutOf(pathname: string): Layout {
  const found = layoutRow(pathname);
  if (!found) {
    throw new Error(
      `no layout for the route ${routeOf(pathname)}: add it to LAYOUTS in src/lib/layouts.ts (ADR-0015 decision 1)`,
    );
  }
  return found.layout;
}
