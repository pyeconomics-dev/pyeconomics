// web/src/lib/results.ts
// How a calculator reads the result bytes it received (ADR-0012 decision 3):
// parsed once for its tables, never re-serialized, so "copy JSON" and the JSON
// download hand over the bytes as the API sent them. The outputs table follows
// the model's output schema (its card's order and units); long arrays are
// shown a page at a time; the sources panel reads the manifest's data_sources,
// one record per bound field (core/provenance.py DataSource). It also holds the
// rule for when a result is current (ADR-0015 decision 5): while the form would
// send exactly the request the result answers, compared as text.
import { runBody, runPath, runQuery, type RunOptions } from "@/lib/run-request";

/** A warning a result carries. */
export interface ResultWarning {
  code: string;
  message: string;
}

/** One data source record of a result's manifest, as far as the page shows it. */
export interface SourceRecord {
  provider: string;
  series_id: string;
  dataset?: string | null;
  concept?: string | null;
  field?: string | null;
  vintage?: string | null;
  realtime?: { realtime_start: string; realtime_end?: string | null } | null;
  observation_start?: string | null;
  observation_end?: string | null;
  transforms?: string[];
  retrieved_at?: string | null;
  licence: string;
  attribution: string;
  notice?: string | null;
  terms_url?: string | null;
  cache_hit?: boolean;
  warnings?: string[];
}

/** A result's canonical JSON, parsed. */
export interface Result {
  model_id: string;
  model_version: number;
  inputs: Record<string, unknown>;
  outputs: Record<string, unknown>;
  warnings: ResultWarning[];
  manifest: { data_sources?: SourceRecord[] } & Record<string, unknown>;
}

/** What one run asks: a model's inputs, and the data profile and date with live data. */
export interface RunRequest {
  modelId: string;
  inputs: Readonly<Record<string, unknown>>;
  options: RunOptions;
}

/**
 * A run's identity: the path, query and body text it sends, a download's
 * format aside. Two requests with one text are one run, so an answer is current
 * while the form's own request has the text the answer was asked with: a
 * comparison and not a flag, so undoing an edit makes the answer current again.
 * The text holds the visitor's inputs: the calculator keeps it in memory and
 * nowhere else.
 */
export function requestText({ modelId, inputs, options }: RunRequest): string {
  const asked: RunOptions = { ...options, format: "json" };
  let query: Record<string, string>;
  try {
    query = runQuery(asked);
  } catch {
    // A date still being typed: no request can be sent with it, so it matches none that was.
    query = { refused: JSON.stringify(asked) };
  }
  return JSON.stringify([runPath(modelId), query, runBody(inputs)]);
}

/** The values one page of an array shows. */
export const PAGE_SIZE = 25;

/** The text of a response body, as UTF-8. */
export function decode(bytes: Uint8Array): string {
  return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
}

/** Parse a result's bytes. */
export function parseResult(bytes: Uint8Array): Result {
  const document = JSON.parse(decode(bytes)) as Partial<Result>;
  if (typeof document.model_id !== "string" || typeof document.outputs !== "object" || document.outputs === null) {
    throw new Error("the answer is not a result");
  }
  return {
    model_id: document.model_id,
    model_version: Number(document.model_version),
    inputs: document.inputs ?? {},
    outputs: document.outputs,
    warnings: Array.isArray(document.warnings) ? document.warnings : [],
    manifest: document.manifest ?? {},
  };
}

/** A scalar output as text: a number as JSON writes it, null as undefined. */
export function formatValue(value: unknown): string {
  if (value === null || value === undefined) return "undefined (null)";
  if (typeof value === "number" || typeof value === "boolean") return String(value);
  if (typeof value === "string") return value;
  return JSON.stringify(value);
}

/** Units whose values are decimals, shown with their percent beside them. */
const PERCENT_UNITS: ReadonlySet<string> = new Set(["rate", "return", "yield"]);

/**
 * A value as the outputs table shows it (Phase 5 Step 17's round 0: raw
 * floats such as 0.10014999999999999 read as noise): a number to ten
 * significant digits, which drops binary rounding's last digits, and a
 * decimal rate, return or yield with its percent beside it. Display only: the
 * result's bytes, "copy JSON" and every download keep the exact values.
 */
export function displayValue(value: unknown, unit = ""): string {
  if (typeof value !== "number" || !Number.isFinite(value)) return formatValue(value);
  const shown = String(Number(value.toPrecision(10)));
  if (!PERCENT_UNITS.has(unit)) return shown;
  return `${shown} (${String(Number((value * 100).toPrecision(8)))}%)`;
}

/** How many pages an array of this length needs. */
export function pageCount(length: number, size = PAGE_SIZE): number {
  return Math.max(1, Math.ceil(length / size));
}

/** One page of an array, with the index of its first value. */
export function pageOf<T>(values: readonly T[], page: number, size = PAGE_SIZE): { start: number; items: T[] } {
  const last = pageCount(values.length, size) - 1;
  const index = Math.min(Math.max(0, page), last);
  return { start: index * size, items: values.slice(index * size, (index + 1) * size) };
}

/** The data sources a result read, from its manifest. */
export function sourceRecords(result: Result): SourceRecord[] {
  const records = result.manifest.data_sources;
  return Array.isArray(records) ? records : [];
}

/** The last of some ISO dates, or undefined for none. */
function lastDate(dates: readonly (string | null | undefined)[]): string | undefined {
  return dates
    .filter((date): date is string => typeof date === "string" && date !== "")
    .sort()
    .at(-1);
}

/**
 * Whether a date of a record is later than the day the record was read: no one
 * had observed it, so it is a projection (the CBO's natural rate of
 * unemployment runs ten years ahead). A record that says no day of reading
 * settles nothing.
 */
export function isProjected(record: SourceRecord, date: string | null | undefined): boolean {
  return Boolean(date && record.retrieved_at && date > record.retrieved_at.slice(0, 10));
}

/** The dates a record covers, saying which of them are projections. */
export function datesText(record: SourceRecord): string {
  const [start, end] = [record.observation_start, record.observation_end];
  const dates = start && start === end ? start : `${start ?? "…"} to ${end ?? "…"}`;
  if (isProjected(record, start)) return `${dates}: a projection, later than the day it was read`;
  if (isProjected(record, end)) return `${dates}: projections after ${String(record.retrieved_at).slice(0, 10)}, the day it was read`;
  return dates;
}

/** One input the data filled: its value, and each source it came from. */
export interface ReadValue {
  field: string;
  value: unknown;
  records: SourceRecord[];
}

/**
 * The inputs a live run took from data, in the order its manifest lists them,
 * with the values it ran on: the result's own `inputs`, never a second read
 * (Phase 6 Step 18's round: a rate no one could check, because only its
 * sources' codes and dates were shown).
 */
export function readValues(result: Result): ReadValue[] {
  const inputs = new Map(Object.entries(result.inputs));
  const found = new Map<string, ReadValue>();
  for (const record of sourceRecords(result)) {
    const field = record.field;
    if (!field || !inputs.has(field)) continue;
    const entry = found.get(field) ?? { field, value: inputs.get(field), records: [] };
    entry.records.push(record);
    found.set(field, entry);
  }
  return [...found.values()];
}

/** How many outputs a result holds, as its table lists them: a family's calculation is not one. */
export function outputCount(result: Result): number {
  return Object.keys(result.outputs).filter((name) => name !== "calculation").length;
}

/**
 * What a run gave, in one line a visitor reads first (Phase 5 Step 18's round
 * 1: nothing said a run had finished, or which data it read): how many outputs
 * and warnings, and, for a run on live data, how many series it read, the date
 * of the latest observation among them and how far any projection runs.
 */
export function runSummary(result: Result): string {
  const outputs = outputCount(result);
  const warnings = result.warnings.length;
  const parts = [
    `The run finished: ${String(outputs)} ${outputs === 1 ? "output" : "outputs"}, ` +
      `${warnings === 0 ? "no warnings" : `${String(warnings)} ${warnings === 1 ? "warning" : "warnings"}`}.`,
  ];
  const records = sourceRecords(result);
  if (records.length > 0) {
    const latest = lastDate(records.map((record) => (isProjected(record, record.observation_end) ? null : record.observation_end)));
    const ahead = lastDate(records.map((record) => (isProjected(record, record.observation_end) ? record.observation_end : null)));
    const spans = [
      ...(latest ? [`observations to ${latest}`] : []),
      ...(ahead ? [`a projection for ${ahead}`] : []),
    ];
    parts.push(
      `It read ${String(records.length)} data series` +
        `${spans.length > 0 ? `, with ${spans.join(" and ")}` : ""}: each is listed under Sources.`,
    );
  }
  return parts.join(" ");
}

/** One fact of a result's manifest, as the page lists it. */
export interface ManifestFact {
  label: string;
  value: string;
}

/**
 * The manifest's facts a reader checks a result by (core/manifest.py): the
 * model and its version, the package's version, and the SHA-256 of the inputs
 * and of the result. Only strings and numbers the manifest holds; a field it
 * lacks is left out.
 */
/** The labels of the facts every result's manifest gives, in order: what a result on its way shows before its values. */
export const MANIFEST_LABELS = ["Model", "pyeconomics version", "Inputs SHA-256", "Result SHA-256", "Manifest schema"] as const;

export function manifestFacts(result: Result): ManifestFact[] {
  const manifest = new Map(Object.entries(result.manifest));
  const text = (key: string): string | null => {
    const value = manifest.get(key);
    return typeof value === "string" || typeof value === "number" ? String(value) : null;
  };
  const rows: [string, string | null][] = [
    ["Model", `${result.model_id}, version ${String(result.model_version)}`],
    ["pyeconomics version", text("package_version")],
    ["Inputs SHA-256", text("inputs_sha256")],
    ["Result SHA-256", text("result_sha256")],
    ["Manifest schema", text("schema_version")],
    ["Seed", text("seed")],
  ];
  return rows.flatMap(([label, value]) => (value === null ? [] : [{ label, value }]));
}

/** What a data warning code means for a reader (data/cache/policy.py NOTE_WARNINGS and bindings). */
export const DATA_WARNINGS: ReadonlyMap<string, string> = new Map(
  Object.entries({
  revised_data:
    "Revised data: the source keeps only its current estimates, so the values are the latest published, " +
    "not those known on the as-of date.",
  served_offline: "Served from the local cache in offline mode.",
  bls_keyless: "Read from the BLS without its catalog, so the series' unit and seasonal adjustment are not known.",
  served_from_snapshot:
    "From this site's daily copy of the source, made at the retrieval time shown; not fetched for this request.",
  stale_snapshot:
    "The snapshot is more than two days old: the source could not be read since, so newer data may exist.",
  off_calendar_dropped:
    "An observation the source dated on a weekend was left out of this business-day series.",
  }),
);

/**
 * A record's retrieval time as a page shows it: to the minute, in UTC
 * ("2026-11-16 23:31 UTC"). The JSON and every download hold the source's own
 * timestamp, which the hosted service writes to the microsecond (the
 * confirmation round on staging, Phase 5 Step 18). Text that is not a time is
 * shown as it is.
 */
export function retrievedText(value: string): string {
  const time = new Date(value);
  if (Number.isNaN(time.getTime())) return value;
  return `${time.toISOString().slice(0, 16).replace("T", " ")} UTC`;
}

/** The as-of words of a record: its real-time period, vintage or last observation. */
export function asOfText(record: SourceRecord): string {
  if (record.realtime?.realtime_start) return `as published on ${record.realtime.realtime_start}`;
  if (record.vintage) return `vintage ${record.vintage}`;
  if (record.observation_end) return `${isProjected(record, record.observation_end) ? "projections" : "observations"} to ${record.observation_end}`;
  return "latest";
}
