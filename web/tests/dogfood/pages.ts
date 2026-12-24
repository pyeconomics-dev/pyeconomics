// web/tests/dogfood/pages.ts
// What the dogfooding harness captures (docs/design/dogfooding.md section 5):
// one page of every type, at a narrow window's, two phones', a tablet's and a
// desktop's width, in light and dark. Steps 17, 18 and 20 of Phase 5 ran this
// list at three widths; Phase 7 Step 2 added 320 and 412 pixels. A new page
// type joins it in the same pull request as the protocol's change log.

/** One page type and the page that stands for it. */
export interface PageType {
  /** A short name, used in file names. */
  id: string;
  path: string;
  /** What the page stands for, in the index. */
  label: string;
  /** The status the page answers with: 200, or 404 for the not-found page. */
  status: number;
}

export const PAGE_TYPES: readonly PageType[] = [
  { id: "home", path: "/", label: "Home", status: 200 },
  { id: "models", path: "/models/", label: "Every model, with filters", status: 200 },
  { id: "domain", path: "/models/fixed-income/", label: "A domain", status: 200 },
  { id: "model-instant", path: "/models/performance/risk-adjusted/", label: "A model page: instant", status: 200 },
  { id: "model-bound", path: "/models/macro/policy-rule/", label: "A model page: bound to data", status: 200 },
  { id: "model-chart", path: "/models/econometrics/ols/", label: "A model page: with a chart", status: 200 },
  { id: "model-family", path: "/models/fixed-income/duration/", label: "A model page: a family", status: 200 },
  {
    id: "model-library-only",
    path: "/models/equity/cape/",
    label: "A model page: data the hosted site may not serve",
    status: 200,
  },
  { id: "data", path: "/data/", label: "The data catalog", status: 200 },
  { id: "concept", path: "/data/us/unemployment/rate/", label: "A data concept", status: 200 },
  { id: "coverage", path: "/coverage/", label: "The coverage matrix", status: 200 },
  { id: "search", path: "/search/", label: "Search", status: 200 },
  { id: "problem", path: "/problems/invalid-input/", label: "A problem page", status: 200 },
  { id: "newsletter", path: "/newsletter/", label: "The newsletter sign-up", status: 200 },
  { id: "pro", path: "/pro/", label: "The Pro preview", status: 200 },
  { id: "legal", path: "/legal/privacy/", label: "A legal page", status: 200 },
  { id: "sources", path: "/sources/", label: "The data sources", status: 200 },
  { id: "not-found", path: "/no-such-page/", label: "The 404 page", status: 404 },
];

/** Page types that exist only in the local app wheel (`SITE_FLAVOUR=app`, `DOGFOOD_APP=1`). */
export const APP_PAGE_TYPES: readonly PageType[] = [
  { id: "settings", path: "/settings/", label: "Local app key settings", status: 200 },
];

/** The page types captured for a run: the public site's, plus local-app pages when `app` is true. */
export function pageTypes(app = false): readonly PageType[] {
  return app ? [...PAGE_TYPES, ...APP_PAGE_TYPES] : PAGE_TYPES;
}

/** A browser window size; a phone's is emulated as a phone (touch, overlay scrollbars). */
export interface Viewport {
  name: string;
  width: number;
  height: number;
  phone: boolean;
}

// 320 pixels is a desktop window, its scrollbar drawn: what a 1280-pixel
// window shows at 400% zoom (WCAG 2.2, 1.4.10 Reflow), where the scrollbar
// leaves the page 305 pixels. The Phase 7 review's finding 32 showed only
// there. 412 pixels is a current Android phone, the width issue #409 showed at.
export const VIEWPORTS: readonly Viewport[] = [
  { name: "320x568", width: 320, height: 568, phone: false },
  { name: "390x844", width: 390, height: 844, phone: true },
  { name: "412x915", width: 412, height: 915, phone: true },
  { name: "820x1180", width: 820, height: 1180, phone: false },
  { name: "1440x900", width: 1440, height: 900, phone: false },
];

/**
 * The sizes the scripted task states are captured at: a phone's and a
 * desktop's, as in every round since Phase 5 Step 17. The widths Phase 7 Step 2
 * added are for the page captures; a task state is an interaction, and its
 * round stays the size of the earlier ones.
 */
export const TASK_VIEWPORTS: readonly Viewport[] = VIEWPORTS.filter((viewport) =>
  ["390x844", "1440x900"].includes(viewport.name),
);

export const THEMES = ["light", "dark"] as const;
export type Theme = (typeof THEMES)[number];

/** The most viewport-high tiles kept of one long page. */
export const MAX_TILES = 12;
