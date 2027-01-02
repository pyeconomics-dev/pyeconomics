// web/tests/unit/models.test.ts
// What a model page derives from its registry entry: its URL (a bijection with
// the id), its variables tables (equal, row for row, to the card's own, which
// core/cards.py writes), the evidence words the card uses, its bound fields
// joined to the catalog, its citations' links and its description.
import { describe, expect, it } from "vitest";

import {
  COST_MEANING,
  EVIDENCE_MEANING,
  cardOrder,
  dataProfiles,
  describe as describeModel,
  docsUrl,
  domainPath,
  domainTitle,
  formatG,
  idOfPath,
  liveNotice,
  modelPath,
  referenceLink,
  sentenceList,
  symbolsOf,
  variables,
  type VariableTable,
} from "@/lib/models";
import { PROFILE_NAMES, REGIONS, profileLabel, profileName, profileRegion } from "@/lib/profiles";
import { COST, EVIDENCE, parseModels } from "@/lib/registry-schema";
import { LAYOUT_NAMES, layoutOf } from "@/lib/layouts";
import { sitePages } from "@/lib/pages";
import { conceptData, registryData, sourceData } from "@/lib/site-data";

import { sitePaths } from "../e2e/catalog.ts";

const models = parseModels(registryData);

/** The card's variables tables for one heading ("Inputs" or "Outputs"). */
function cardTables(card: string, heading: "Inputs" | "Outputs"): VariableTable[] {
  const start = card.indexOf(`\n### ${heading}\n`);
  const end = card.indexOf(heading === "Inputs" ? "\n### Outputs\n" : "\n## ", start + 1);
  const section = card.slice(start, end);
  const tables: VariableTable[] = [];
  let current: VariableTable | null = null;
  for (const line of section.split("\n")) {
    const calculation = /^#### Calculation `([^`]+)`$/.exec(line);
    if (calculation) {
      current = { calculation: calculation[1] ?? null, rows: [] };
      tables.push(current);
    } else if (line.startsWith("| `")) {
      if (!current) {
        current = { calculation: null, rows: [] };
        tables.push(current);
      }
      const cells = line
        .slice(2, -2)
        .split(/ (?<!\\)\| /)
        .map((cell) => cell.replaceAll("\\|", "|"));
      const [name = "", unit = "", bounds = "", description = ""] = cells;
      current.rows.push({ name: name.slice(1, -1), unit, bounds, description });
    }
  }
  return tables;
}

/** A table as the card writes it: whitespace collapsed in every cell. */
function asCard(tables: VariableTable[]): VariableTable[] {
  const squash = (text: string): string => text.split(/\s+/).filter(Boolean).join(" ");
  return tables.map((table) => ({
    calculation: table.calculation,
    rows: table.rows.map((row) => ({
      name: row.name,
      unit: squash(row.unit),
      bounds: squash(row.bounds),
      description: squash(row.description),
    })),
  }));
}

describe("model URLs", () => {
  it("map every id to its decision-2 page and back", () => {
    const paths = models.map((model) => modelPath(model.id));
    expect(new Set(paths).size).toBe(models.length);
    for (const model of models) {
      expect(idOfPath(modelPath(model.id))).toBe(model.id);
      expect(modelPath(model.id).startsWith(domainPath(model.domain))).toBe(true);
    }
    expect(modelPath("fixed_income.bond_pricing")).toBe("/models/fixed-income/bond-pricing/");
    expect(idOfPath("/models/fixed-income/bond-pricing/")).toBe("fixed_income.bond_pricing");
  });

  it("refuse what is not a model id or a model page", () => {
    expect(() => modelPath("fixed_income")).toThrow(/not a model id/);
    expect(() => modelPath("a.b.c")).toThrow(/not a model id/);
    expect(idOfPath("/models/fixed-income/")).toBeNull();
    expect(idOfPath("/problems/invalid-input/")).toBeNull();
  });

  it("name domains for a reader and link the documentation", () => {
    expect(domainTitle("fixed_income")).toBe("Fixed income");
    expect(docsUrl("fixed_income.duration")).toBe(
      "https://docs.pyeconomics.dev/en/main/reference/models/fixed_income/duration.html",
    );
  });
});

describe("formatG", () => {
  it.each([
    [0, "0"],
    [1, "1"],
    [200, "200"],
    [0.01, "0.01"],
    [10000, "10000"],
    [123456.7, "123457"],
    [999999.5, "1e+06"],
    [1e9, "1e+09"],
    [1e15, "1e+15"],
    [1e-6, "1e-06"],
    [0.0001, "0.0001"],
    [0.00001, "1e-05"],
    [-0.99, "-0.99"],
    [-1e15, "-1e+15"],
    [2.05, "2.05"],
  ])("writes %d as Python's %%g does: %s", (value, text) => {
    expect(formatG(value)).toBe(text);
  });
});

describe("variables", () => {
  it.each(models.map((model) => [model.id, model] as const))(
    "equal the card's tables for %s",
    (_id, model) => {
      const inputs = variables(model.input_schema, cardOrder(model.card, "Inputs"));
      const outputs = variables(model.output_schema, cardOrder(model.card, "Outputs"));
      expect(asCard(inputs)).toEqual(cardTables(model.card, "Inputs"));
      expect(asCard(outputs)).toEqual(cardTables(model.card, "Outputs"));
    },
  );
});

describe("cardOrder", () => {
  it("reads each table's names in the card's order, and nothing from a card without them", () => {
    const card = [
      "# T",
      "## Variables",
      "### Inputs",
      "| Name |",
      "| --- |",
      "| `b` | x |",
      "| `a` | y |",
      "### Outputs",
      "#### Calculation `c`",
      "| `z` | w |",
      "## Assumptions",
      "",
    ].join("\n\n");
    expect(cardOrder(card, "Inputs")).toEqual([["b", "a"]]);
    expect(cardOrder(card, "Outputs")).toEqual([["z"]]);
    expect(cardOrder("# No tables\n", "Inputs")).toEqual([]);
    const schema = { properties: { a: { type: "number" }, b: { type: "number" }, c: { type: "number" } } };
    expect(variables(schema, [["c", "a"]])[0]?.rows.map((row) => row.name)).toEqual(["c", "a", "b"]);
  });
});

describe("evidence and cost", () => {
  it("words each evidence status as the card does", () => {
    for (const model of models) {
      if (model.evidence) {
        expect(model.card).toContain(`Status: **${model.evidence}**. ${EVIDENCE_MEANING[model.evidence]}`);
      }
    }
    expect(Object.keys(EVIDENCE_MEANING)).toEqual([...EVIDENCE]);
    expect(Object.keys(COST_MEANING)).toEqual([...COST]);
  });
});

describe("dataProfiles", () => {
  const bound = models.filter((model) => model.bindings.length > 0);

  it("joins every bound field of every bound model to its concept and sources", () => {
    expect(bound.length).toBeGreaterThan(0);
    for (const model of bound) {
      const profiles = dataProfiles(model.bindings, conceptData, sourceData);
      expect(profiles.map((profile) => profile.profile)).toContain("default");
      const rows = profiles.flatMap((profile) => profile.rows);
      expect(rows).toHaveLength(model.bindings.length);
      for (const row of rows) {
        expect(row.sources.length, `${model.id} ${row.field}`).toBeGreaterThan(0);
        expect(row.hosted).toBe(row.sources.some((source) => source.hosted));
        for (const source of row.sources) expect(source.name).not.toBe("");
      }
    }
  });

  it("words a curve's and a matrix's binding as the card does", () => {
    const curve = bound.find((model) => model.bindings.some((binding) => binding.tenors !== null));
    const row = dataProfiles(curve?.bindings ?? [], conceptData, sourceData)
      .flatMap((profile) => profile.rows)
      .find((entry) => entry.shape?.startsWith("tenors in"));
    expect(row?.rule).toBe("the curve on or before the date: its last row, a value per tenor");
    const matrix = bound.find((model) => model.bindings.some((binding) => binding.columns.length > 0));
    expect(
      dataProfiles(matrix?.bindings ?? [], conceptData, sourceData)
        .flatMap((profile) => profile.rows)
        .some((entry) => entry.shape?.startsWith("columns ")),
    ).toBe(true);
  });

  it("fails on a concept the catalog lacks", () => {
    const binding = { ...bound[0]?.bindings[0], concept: "no.such.concept" } as NonNullable<
      (typeof bound)[number]["bindings"][number]
    >;
    expect(() => dataProfiles([binding], conceptData, sourceData)).toThrow(/the catalog lacks/);
  });
});

describe("citations and descriptions", () => {
  const base = { key: "k", citation: "c", locator: null, isbn: null };

  it("link a DOI first, then a URL, else nothing", () => {
    expect(referenceLink({ ...base, doi: "10.1/x", url: "https://example.org" })).toBe("https://doi.org/10.1/x");
    expect(referenceLink({ ...base, doi: null, url: "https://example.org" })).toBe("https://example.org");
    expect(referenceLink({ ...base, doi: null, url: null })).toBeNull();
  });

  it("cut a long summary at a word", () => {
    expect(describeModel({ summary: "Short." })).toBe("Short.");
    const long = describeModel({ summary: `${"word ".repeat(60)}end` });
    expect(long.length).toBeLessThanOrEqual(160);
    expect(long.endsWith("word…")).toBe(true);
  });
});

describe("the live-data notice (Phase 5 Step 18)", () => {
  const row = (field: string, hosted: boolean, source: string) => ({
    field,
    shape: null,
    concept: `c.${field}`,
    conceptTitle: `Title of ${field}`,
    transform: null,
    rule: "",
    vintage: "",
    sources: [{ provider: source, name: source, licence: hosted ? "hosted-safe" : "library-only", hosted }],
    hosted,
  });

  it("says nothing for a model whose data the site serves, or that reads none", () => {
    expect(liveNotice([], "hosted")).toBeNull();
    expect(liveNotice([{ profile: "default", rows: [row("a", true, "BLS")] }], "hosted")).toBeNull();
  });

  it("names the profiles that run here first, then what the others read and from whom", () => {
    const notice = liveNotice([
      { profile: "default", rows: [row("a", true, "BLS")] },
      { profile: "ea", rows: [row("a", true, "BLS")] },
      { profile: "us_spf", rows: [row("a", false, "A Bank"), row("b", false, "A Bank")] },
    ], "hosted");
    expect(notice?.title).toBe("Live data: some profiles run here, the rest on your own computer");
    // Each profile by its name, its id beside a name that does not spell it (round 2: the notice listed ids).
    expect(notice?.served).toBe('On this site, "Live data" runs with the profiles Default and Euro area (ea).');
    expect(notice?.local).toEqual([
      "The profile US forecasters' survey (us_spf) reads Title of a and Title of b. Their source, A Bank, lets pyeconomics read the data on your own computer but not serve them from this website.",
    ]);
  });

  it("names every profile a model binds, and holds no name for a profile none does", () => {
    const bound = new Set(registryData.models.flatMap((model) => (model.bindings as { profile: string }[]).map((binding) => binding.profile)));
    for (const id of PROFILE_NAMES.keys()) expect(bound.has(id), id).toBe(true);
    for (const id of bound) {
      // A name in words, never the bare code of two or three letters.
      expect(profileName(id), id).toMatch(/^[A-Z]/);
      if (id.length <= 3) expect(PROFILE_NAMES.has(id), id).toBe(true);
    }
    expect(profileLabel("default")).toBe("Default");
    expect(profileLabel("nominal")).toBe("Nominal");
    expect(profileLabel("gb")).toBe("United Kingdom (gb)");
    expect(profileLabel("us_output_gap")).toBe("US output gap");
    // A profile whose name says nothing of where its data is from says so (round 3).
    expect(profileRegion(["us.inflation.cpi.yoy", "us.unemployment.rate"])).toBe("United States");
    expect(profileRegion(["us.inflation.cpi.yoy", "ea.inflation.hicp.yoy"])).toBeNull();
    expect(profileRegion(["pwt.rgdpna.ca.annual"])).toBeNull();
    expect(profileRegion([])).toBeNull();
    expect(profileLabel("default", "United States")).toBe("Default (United States data)");
    expect(profileLabel("ea", "Euro area")).toBe("Euro area (ea)");
    for (const model of registryData.models) {
      const concepts = (model.bindings as { profile: string; concept: string }[]).filter((binding) => binding.profile === "default");
      // Every region a default profile reads is one the table names.
      const prefix = new Set(concepts.map((binding) => binding.concept.split(".")[0] ?? ""));
      if (prefix.size === 1 && REGIONS.has([...prefix][0] ?? "")) {
        expect(profileRegion(concepts.map((binding) => binding.concept)), model.id).not.toBeNull();
      }
    }
  });

  it("says so plainly when no profile runs here", () => {
    const notice = liveNotice([{ profile: "default", rows: [row("a", false, "A Bank")] }], "hosted");
    expect(notice?.title).toBe("Live data runs on your own computer only");
    expect(notice?.served).toBeNull();
    expect(notice?.local[0]).toMatch(/^This model reads Title of a\. Its source, A Bank, /);
    // The local app reads every source, so there is nothing to say (Phase 7 Step 5).
    expect(liveNotice([{ profile: "default", rows: [row("a", false, "A Bank")] }], "local")).toBeNull();
  });

  it("lists names as a sentence does", () => {
    expect(sentenceList([])).toBe("");
    expect(sentenceList(["a"])).toBe("a");
    expect(sentenceList(["a", "b"])).toBe("a and b");
    expect(sentenceList(["a", "b", "c"])).toBe("a, b and c");
  });
});

describe("formula symbols (issue #343)", () => {
  it("reads a card's Where list: each symbol, its meaning and the field it stands for", () => {
    const card = [
      "# Title",
      "",
      "## Formula",
      "",
      "$$",
      "D_{\\mathrm{Mac}} = \\frac{1}{P}",
      "$$",
      "",
      "Where:",
      "",
      "- $D_{\\mathrm{Mac}}$: Macaulay duration, in years (`macaulay_duration`)",
      "- $t_j$: Time to cash flow j, in coupon periods (from settlement)",
      "- $\\frac{\\Delta P}{P}$: The relative change in price (`estimated_change`)",
      "",
      "## Variables",
      "",
      "- $x$: not a symbol of the formula section",
    ].join("\n");
    expect(symbolsOf(card)).toEqual([
      { symbol: "D_{\\mathrm{Mac}}", meaning: "Macaulay duration, in years", field: "macaulay_duration" },
      { symbol: "t_j", meaning: "Time to cash flow j, in coupon periods (from settlement)", field: null },
      { symbol: "\\frac{\\Delta P}{P}", meaning: "The relative change in price", field: "estimated_change" },
    ]);
    expect(symbolsOf("# Title\n\n## Formula\n\n$$\nx\n$$\n\n## Variables\n")).toEqual([]);
  });

  it("finds every model's symbols, each field one the model has", () => {
    for (const model of parseModels(registryData)) {
      const symbols = symbolsOf(model.card);
      expect(symbols.length, model.id).toBeGreaterThanOrEqual(3);
      const fields = new Set(
        [...variables(model.input_schema), ...variables(model.output_schema)].flatMap((table) => table.rows.map((row) => row.name)),
      );
      for (const symbol of symbols) {
        if (symbol.field !== null) expect(fields.has(symbol.field), `${model.id} ${symbol.symbol}`).toBe(true);
        expect(model.formula.some((formula) => formula.includes(symbol.symbol)), `${model.id} ${symbol.symbol}`).toBe(true);
      }
    }
  });
});

// Phase 7 Step 7 (ADR-0015 decisions 1 and 10): every page the site generates
// has a layout, and the list a browser test reads of the site's pages
// (tests/e2e/catalog.ts sitePaths, for the local app's page-for-page check) is
// the build's own.
describe("the site's pages", () => {
  const site = sitePages("production")
    .map((page) => page.path)
    .sort();

  it("are one list, for the build and for a browser test, and the app adds /settings/ alone", () => {
    expect(sitePaths()).toEqual(site);
    for (const flavour of ["local", "staging"]) {
      expect(
        sitePages(flavour)
          .map((page) => page.path)
          .sort(),
        flavour,
      ).toEqual(site);
    }
    expect(
      sitePages("app")
        .map((page) => page.path)
        .filter((path) => !site.includes(path)),
    ).toEqual(["/settings/"]);
  });

  it("each take one of the three layouts, and between them all three", () => {
    const taken = new Set(sitePages("app").map((page) => layoutOf(page.path)));
    // The Field Guide's own pages arrive in Step 15; the about, assistants, problem and legal pages read as it does.
    expect([...taken].sort()).toEqual([...LAYOUT_NAMES].sort());
  });
});
