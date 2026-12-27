// web/src/lib/availability.ts
// The one rule for what this site offers of a series and of a model's live
// data (Phase 7 Step 5; ADR-0015 decision 6), and the words for each answer.
// Three answers: `here`, read and charted on this copy of the site; `local`,
// read on the visitor's own computer, because the hosted site may not or does
// not serve it; `python`, a series that needs parameters, which the series
// route takes on no server. The hosted site and the local app answer
// differently, so every function takes the mode. A page's lists, labels,
// counts and headings use the mode of its build (build-info.ts buildMode); an
// action that would send a request the hosted site refuses waits for the
// server's own word (series-request.ts serverMode).
//
// Nothing else under src/ reads a concept's snapshot flag or parameters, or a
// binding's hosted flag, to decide what to offer: tests/unit/
// availability.test.ts fails on another reader. Findings 25 and 26 of the
// website review were two pages with a test each. Pure: no network, no storage.
import type { ServerMode } from "@/lib/series-request";
import type { ConceptEntry } from "@/lib/site-data";

/** Where something is read: on this site, on the visitor's computer, or from Python alone. */
export type AvailabilityKind = "here" | "local" | "python";

/** What a concept's page offers, with the command or the call it gives instead of a chart. */
export type Availability =
  | { kind: "here" }
  | { kind: "local"; command: string }
  | { kind: "python"; snippet: string };

/** The facts of a concept the rule reads. */
type ConceptFacts = Pick<ConceptEntry, "id" | "snapshot" | "parameters" | "local_command">;

/** The Python call that reads a concept with parameters, which the series route does not take. */
export function parameterSnippet(id: string, parameters: readonly { name: string; example: string }[]): string {
  const given = parameters.map(({ name, example }) => `${JSON.stringify(name)}: ${JSON.stringify(example)}`).join(", ");
  return `pyeconomics.data.get(${JSON.stringify(id)}, parameters={${given}})`;
}

/**
 * What this site offers of a concept. One that needs parameters is read from
 * Python on any server; otherwise the hosted site reads only what its snapshot
 * holds and gives the local command for the rest, and the local app reads
 * every concept.
 */
export function availability(concept: ConceptFacts, mode: ServerMode): Availability {
  if (concept.parameters.length > 0) return { kind: "python", snippet: parameterSnippet(concept.id, concept.parameters) };
  if (mode === "hosted" && !concept.snapshot) return { kind: "local", command: concept.local_command };
  return { kind: "here" };
}

/** A concept's answer in each mode: what its page hands the explorer. */
export type Offers = Record<ServerMode, Availability>;

export function offersOf(concept: ConceptFacts): Offers {
  return { hosted: availability(concept, "hosted"), local: availability(concept, "local") };
}

/** How many concepts have each answer in a mode. */
export function countAvailability(concepts: readonly ConceptFacts[], mode: ServerMode): Record<AvailabilityKind, number> {
  const counts: Record<AvailabilityKind, number> = { here: 0, local: 0, python: 0 };
  for (const concept of concepts) counts[availability(concept, mode).kind] += 1;
  return counts;
}

/** The words a list and a series' page use for an answer. */
export interface SeriesWords {
  /** Under a series in a list. */
  label: string;
  /** Beside "On this site" on the series' page. */
  onThisSite: string;
  /** The heading over what the page offers. */
  heading: string;
}

export function seriesWords(kind: AvailabilityKind, mode: ServerMode): SeriesWords {
  switch (kind) {
    case "here":
      return {
        label: "Charted on this site",
        onThisSite:
          mode === "local"
            ? "Charted and downloaded here, read from its source by this computer."
            : "Charted and downloaded here, from this site's daily copy of its source.",
        heading: "Chart and download",
      };
    case "local":
      return {
        label: "Read it on your own computer",
        onThisSite: "Not served here: read it on your own computer.",
        heading: "Read it on your own computer",
      };
    case "python":
      return {
        label: "Read it with the Python API",
        onThisSite: "Not charted here: it needs a parameter, so it is read with the Python API.",
        heading: "Read it with the Python API",
      };
  }
}

/** What /data/ says of its counts: how many series are read here, and where the others are. */
export function catalogSentence(counts: Readonly<Record<AvailabilityKind, number>>, mode: ServerMode): string {
  const python = `${String(counts.python)} need a parameter, such as a meeting's date, and are read with the Python API`;
  if (mode === "local") {
    return (
      `This copy of the site runs on your own computer: it charts and downloads ${String(counts.here)} of them, with ` +
      `your own keys where a source needs one. The other ${python}.`
    );
  }
  return (
    `This site charts and downloads the ${String(counts.here)} it serves from its daily snapshot of the sources that ` +
    `allow it. Another ${String(counts.local)} are read with pyeconomics on your own computer, and ${python}.`
  );
}

/** One thing a mode may or may not serve: a bound field, or a source by its terms. */
interface Servable {
  hosted: boolean;
}

/** The entries a mode does not serve: none in the local app, which reads every source. */
export function notServed<T extends Servable>(entries: readonly T[], mode: ServerMode): T[] {
  return mode === "local" ? [] : entries.filter((entry) => !entry.hosted);
}

/** Where a model's live data is read: with which of its data profiles here, and which on the visitor's computer. */
export interface LiveAvailability {
  /** `here` when this site serves at least one profile whole; a model's own values always run. */
  kind: "here" | "local";
  here: string[];
  local: string[];
}

/** The rule for a bound model's live data; null for a model that binds none. */
export function liveAvailability(
  profiles: readonly { profile: string; fields: readonly Servable[] }[],
  mode: ServerMode,
): LiveAvailability | null {
  if (profiles.length === 0) return null;
  const whole = (entry: (typeof profiles)[number]) => notServed(entry.fields, mode).length === 0;
  const here = profiles.filter(whole).map((entry) => entry.profile);
  const local = profiles.filter((entry) => !whole(entry)).map((entry) => entry.profile);
  return { kind: here.length > 0 ? "here" : "local", here, local };
}
