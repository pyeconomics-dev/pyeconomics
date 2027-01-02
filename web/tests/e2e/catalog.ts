// web/tests/e2e/catalog.ts
// The registry and the syllabus seed as the end-to-end tests read them: from
// the site data the build used (src/data/generated/), so an expected count is
// always the data's, never a number written into a test. Phase 7 Step 7 adds
// the public site's pages, as their paths (sitePaths), for the local app's
// page-for-page check: src/lib/pages.ts sitePages is the list itself, which a
// browser test cannot import (it reads the data through the build's own
// loader), so tests/unit/models.test.ts holds this one equal to it.
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { DOMAINS, conceptPath, domainPath, modelPath } from "../../src/lib/paths.ts";

const GENERATED = fileURLToPath(new URL("../../src/data/generated/", import.meta.url));

/** What the tests read of a model. */
export interface CatalogModel {
  id: string;
  title: string;
  domain: string;
  evidence: string | null;
  cost: string | null;
  tags: string[];
  bindings: unknown[];
}

/** Every registered model, sorted by id. */
export const MODELS: readonly CatalogModel[] = (
  JSON.parse(readFileSync(`${GENERATED}registry.json`, "utf8")) as { models: CatalogModel[] }
).models;

/** The seed: per model id, its topic ids. */
export const SEED: ReadonlyMap<string, readonly string[]> = new Map(
  Object.entries(
    (JSON.parse(readFileSync(`${GENERATED}syllabi.json`, "utf8")) as { syllabi: { models: Record<string, string[]> }[] })
      .syllabi[0]?.models ?? {},
  ),
);

/** The pages that come from no data: the indexes, the fixed pages and the legal pages. */
const FIXED = [
  "/",
  "/models/",
  "/data/",
  "/search/",
  "/coverage/",
  "/about/",
  "/assistants/",
  "/newsletter/",
  "/pro/",
  "/legal/",
  "/legal/terms/",
  "/legal/privacy/",
  "/legal/disclaimers/",
  "/legal/licence/",
  "/sources/",
  "/problems/",
] as const;

/**
 * Every page the public site has, as its path, sorted: the fixed pages, a page
 * for each domain, model, data concept and problem type. The local app has
 * each of them, and /settings/ besides (ADR-0015 decision 10).
 */
export function sitePaths(): string[] {
  const read = <T>(file: string): T => JSON.parse(readFileSync(`${GENERATED}${file}`, "utf8")) as T;
  const concepts = read<{ concepts: { id: string }[] }>("concepts.json").concepts;
  const problems = read<{ problems: { slug: string }[] }>("problems.json").problems;
  return [
    ...FIXED,
    ...DOMAINS.map((domain) => domainPath(domain.id)),
    ...MODELS.map((model) => modelPath(model.id)),
    ...concepts.map((concept) => conceptPath(concept.id)),
    ...problems.map((problem) => `/problems/${problem.slug}/`),
  ].sort();
}
