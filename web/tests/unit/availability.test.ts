// web/tests/unit/availability.test.ts
// The one availability rule (src/lib/availability.ts; Phase 7 Step 5, ADR-0015
// decision 6), run over every entry of concepts.json and every bound model, in
// the hosted site's mode and the local app's: what each is offered as, the
// command or call it gives, the counts and the words; and that nothing else
// under src/ reads the flags the rule reads to decide what to offer. The
// website review's finding 25 was a list whose filter counted a series no page
// charts, and finding 26 a page that promised a chart and gave a call: each had
// a test of its own.
import { readFileSync, readdirSync } from "node:fs";
import { join, relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

import {
  availability,
  catalogSentence,
  countAvailability,
  liveAvailability,
  notServed,
  offersOf,
  seriesWords,
  type AvailabilityKind,
} from "@/lib/availability";
import { buildMode } from "@/lib/build-info";
import { boundFields, propertiesFor } from "@/lib/calculator";
import { dataProfiles, liveNotice, unservedSources } from "@/lib/models";
import { conceptData, registryData, sourceData, surfaceData } from "@/lib/site-data";

const MODES = ["hosted", "local"] as const;
const KINDS: readonly AvailabilityKind[] = ["here", "local", "python"];

function concept(id: string) {
  const found = conceptData.find((entry) => entry.id === id);
  if (!found) throw new Error(`${id} is not in concepts.json`);
  return found;
}

describe("a series", () => {
  for (const mode of MODES) {
    it(`gets one answer for every concept in ${mode} mode, with what it gives instead of a chart`, () => {
      expect(conceptData.length).toBeGreaterThan(100);
      for (const entry of conceptData) {
        const offer = availability(entry, mode);
        if (entry.parameters.length > 0) {
          // On any server: the series route takes no parameters.
          expect(offer.kind, entry.id).toBe("python");
          if (offer.kind !== "python") continue;
          const given = entry.parameters.map(({ name, example }) => `"${name}": "${example}"`).join(", ");
          expect(offer.snippet, entry.id).toBe(`pyeconomics.data.get("${entry.id}", parameters={${given}})`);
        } else if (mode === "local" || entry.snapshot) {
          expect(offer, entry.id).toEqual({ kind: "here" });
        } else {
          expect(offer, entry.id).toEqual({ kind: "local", command: `pyeconomics data get ${entry.id}` });
        }
        const offers = offersOf(entry);
        expect(mode === "local" ? offers.local : offers.hosted, entry.id).toEqual(offer);
      }
    });

    it(`counts every concept once in ${mode} mode`, () => {
      const counts = countAvailability(conceptData, mode);
      expect(counts.here + counts.local + counts.python).toBe(conceptData.length);
      expect(counts.here).toBeGreaterThan(100);
      expect(counts.python).toBe(conceptData.filter((entry) => entry.parameters.length > 0).length);
      if (mode === "local") expect(counts.local).toBe(0);
      const numbers = catalogSentence(counts, mode).match(/\d+/g)?.map(Number);
      expect(numbers).toEqual(mode === "local" ? [counts.here, counts.python] : [counts.here, counts.local, counts.python]);
    });
  }

  it("never offers a chart of a series the snapshot holds but that needs a parameter (finding 25)", () => {
    // The Fed's long-run projections are in the snapshot, by meeting.
    const both = conceptData.filter((entry) => entry.snapshot && entry.parameters.length > 0);
    expect(both.length).toBeGreaterThan(0);
    for (const entry of both) expect(availability(entry, "hosted").kind, entry.id).toBe("python");
  });

  it("says a series no snapshot holds is read on the visitor's own computer, and here in the local app (finding 26)", () => {
    const cpi = concept("us.prices.cpi_long_run");
    expect(availability(cpi, "hosted")).toEqual({ kind: "local", command: "pyeconomics data get us.prices.cpi_long_run" });
    expect(availability(cpi, "local")).toEqual({ kind: "here" });
  });

  it("has words for each answer, and only a chart's say chart", () => {
    for (const mode of MODES) {
      const words = KINDS.map((kind) => seriesWords(kind, mode));
      expect(new Set(words.map((entry) => entry.label)).size).toBe(KINDS.length);
      expect(new Set(words.map((entry) => entry.heading)).size).toBe(KINDS.length);
      expect(words.map((entry) => /chart/i.test(entry.heading))).toEqual([true, false, false]);
      expect(words.map((entry) => /^Charted/.test(entry.label))).toEqual([true, false, false]);
    }
    // The local app reads the source itself: it has no daily copy to speak of.
    expect(seriesWords("here", "local").onThisSite).not.toContain("daily copy");
  });
});

describe("a bound model's live data", () => {
  const bound = registryData.models.flatMap((model) => {
    const surface = surfaceData.find((entry) => entry.id === model.id);
    return surface && surface.profiles.length > 0 ? [{ model, surface }] : [];
  });

  it("covers every model that declares a binding", () => {
    const declared = registryData.models.filter((model) => (model.bindings as unknown[]).length > 0);
    expect(bound.map((entry) => entry.model.id)).toEqual(declared.map((model) => model.id));
    expect(bound.length).toBeGreaterThan(10);
  });

  for (const mode of MODES) {
    it(`names the profiles that run here in ${mode} mode, the same beside the calculator and in it`, () => {
      const kinds = new Set<string>();
      for (const { model, surface } of bound) {
        // What the calculator reads: each profile's fields, with the binding's own flag.
        const live = liveAvailability(surface.profiles.map((entry) => ({ profile: entry.profile, fields: entry.fields })), mode);
        expect(live, model.id).not.toBeNull();
        if (live === null) continue;
        kinds.add(live.kind);
        expect([...live.here, ...live.local].sort(), model.id).toEqual(surface.profiles.map((entry) => entry.profile).sort());
        expect(live.kind, model.id).toBe(live.here.length > 0 ? "here" : "local");
        if (mode === "local") expect(live.local, model.id).toEqual([]);
        // What the page says beside it: from the catalog's flags, which must agree.
        const profiles = dataProfiles(model.bindings as never, conceptData, sourceData);
        const page = liveAvailability(profiles.map((entry) => ({ profile: entry.profile, fields: entry.rows })), mode);
        expect(page, model.id).toEqual(live);
        const notice = liveNotice(profiles, mode);
        expect(notice === null, model.id).toBe(live.local.length === 0);
        expect(unservedSources(profiles, mode).length > 0, model.id).toBe(live.local.length > 0);
        if (notice) expect(notice.served === null, model.id).toBe(live.kind === "local");
      }
      expect([...kinds].sort()).toEqual(mode === "local" ? ["here"] : ["here", "local"]);
    });
  }

  it("is served for a calculation only when every field that calculation binds is", () => {
    for (const { model, surface } of bound) {
      const schema = model.input_schema as Record<string, unknown>;
      const calculations = (schema.oneOf as unknown[] | undefined) ? Object.keys((schema.discriminator as { mapping?: object } | undefined)?.mapping ?? {}) : [undefined];
      for (const calculation of calculations) {
        for (const profile of surface.profiles) {
          const fields = boundFields(schema, profile, calculation);
          expect(fields.every((field) => propertiesFor(schema, calculation).includes(field.field)), model.id).toBe(true);
          expect(notServed(fields, "local"), model.id).toEqual([]);
          expect(notServed(fields, "hosted").length, model.id).toBe(fields.filter((field) => !field.hosted).length);
        }
      }
    }
  });

  it("is on the visitor's own computer for CAPE, and nothing for a model that binds none", () => {
    const cape = bound.find((entry) => entry.model.id === "equity.cape");
    const profiles = (cape?.surface.profiles ?? []).map((entry) => ({ profile: entry.profile, fields: entry.fields }));
    expect(liveAvailability(profiles, "hosted")).toEqual({ kind: "local", here: [], local: ["default", "nominal"] });
    expect(liveAvailability(profiles, "local")).toEqual({ kind: "here", here: ["default", "nominal"], local: [] });
    expect(liveAvailability([], "hosted")).toBeNull();
  });
});

describe("the mode a build describes", () => {
  it("is local in the app wheel's build and hosted in every other", () => {
    expect(buildMode("app")).toBe("local");
    for (const flavour of [undefined, "", "staging", "production"]) expect(buildMode(flavour)).toBe("hosted");
  });
});

/** The flags the rule reads: a property read by name, by a string, or taken apart in a pattern. */
const FLAGS = /\.(snapshot|hosted|parameters)\b|\[["'](snapshot|hosted|parameters)["']\]|\{[^{}]*\b(snapshot|hosted|parameters)\b[^{}:]*\}\s*(?:=|\)\s*=>)/g;

/**
 * Every other reader under src/, with why it decides nothing: it copies the
 * flag for the rule to read, or prints a source's terms as a fact. A line is
 * matched whole, so a new use in one of these files fails too.
 */
const READERS: readonly { file: string; line: string; why: string }[] = [
  { file: "lib/models.ts", line: "hosted: candidate.hosted,", why: "copies a candidate's terms into a binding's row" },
  { file: "lib/models.ts", line: "hosted: concept.hosted,", why: "copies a concept's flag into a binding's row, which the rule reads" },
  { file: "components/models/ModelPage.astro", line: '{source.name} ({source.licence}; {source.hosted ? "hosted" : "not hosted"})', why: "a candidate's terms, in the bindings table" },
  { file: "components/explorer/SeriesExplorer.tsx", line: 'const confirmed = server !== null || offer.kind !== "here" || props.offers.hosted.kind === "here";', why: "the rule's own answer for the hosted mode, not a flag" },
  { file: "pages/data/[...concept].astro", line: 'const offer = mode === "local" ? offers.local : offers.hosted;', why: "the rule's own answer for the build's mode, not a flag" },
  { file: "pages/data/[...concept].astro", line: "parameterNames={concept.parameters.map((parameter) => parameter.name)}", why: "the names the explorer lists beside the rule's call" },
  { file: "pages/data/[...concept].astro", line: '<td class="py-2 pr-4">{candidate.hosted ? "yes" : "no"}</td>', why: "a candidate's terms, in the sources table" },
  { file: "pages/sources/index.astro", line: ") : source.hosted ? (", why: "a source's terms, on the page that lists them" },
  { file: "pages/sources/index.astro", line: '<td class="py-2 align-top">{entry.hosted}</td>', why: "the words for a licence class" },
  { file: "pages/sources/index.astro", line: ": source.hosted", why: "a source's terms, on the page that lists them" },
];

describe("the rule is the only reader of its flags", () => {
  const SRC = fileURLToPath(new URL("../../src/", import.meta.url));

  function files(directory: string): string[] {
    return readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
      const path = join(directory, entry.name);
      const name = relative(SRC, path).split(sep).join("/");
      // Generated files are the data, not readers of it.
      if (entry.isDirectory()) return name === "data/generated" ? [] : files(path);
      return /\.(ts|tsx|astro)$/.test(entry.name) ? [name] : [];
    });
  }

  function readersIn(text: string): string[] {
    return text
      .split("\n")
      .filter((line) => !/^\s*(\/\/|\*|\/\*)/.test(line))
      .filter((line) => line.match(FLAGS) !== null)
      .map((line) => line.trim());
  }

  it("finds no other under src/, but those that copy a flag or print a source's terms", () => {
    const found = files(SRC)
      .filter((file) => file !== "lib/availability.ts")
      .flatMap((file) => readersIn(readFileSync(join(SRC, file), "utf8")).map((line) => `${file}: ${line}`));
    const known = READERS.map((reader) => `${reader.file}: ${reader.line}`);
    // Both ways: a reader not listed, and a row whose reader is gone.
    expect(found.sort()).toEqual([...known].sort());
  });

  it("would find one, however it is written", () => {
    for (const line of [
      "const here = concept.snapshot;",
      'if (concept["parameters"].length > 0) return null;',
      "const { snapshot, id } = concept;",
      "concepts.filter(({ hosted }) => hosted)",
    ]) {
      expect(readersIn(line), line).toEqual([line]);
    }
    expect(readersIn("const snapshot = 1; // concept.id")).toEqual([]);
  });
});
