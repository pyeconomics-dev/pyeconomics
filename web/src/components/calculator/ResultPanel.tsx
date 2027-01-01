// web/src/components/calculator/ResultPanel.tsx
// A run's result (Phase 5 Step 6): a line that says what the run gave and
// which data it read, the outputs as a table driven by the output schema (each
// under its name in words, with its id and its unit; a long array a page at a
// time), the warnings, the sources panel from the manifest's data_sources
// (attribution, notices, licence class, terms page, as-of and retrieval time,
// and what revised data means), and the manifest's own facts: the versions and
// the two hashes that make the result reproducible. The table has two columns
// of fixed width, so a phone shows every value and unit with no sideways
// scroll (Step 18's round 1). A result whose inputs have since changed says so
// in the place of its summary and hands nothing over until it is run again
// (Phase 7 Step 5; ADR-0015 decision 5). Every value reaches the page as React text,
// never as HTML.
import { useState } from "react";

import CopyButton from "@/components/calculator/CopyButton";
import { buttonVariants } from "@/components/ui/button";
import { fieldTitle } from "@/lib/calculator";
import type { VariableTable } from "@/lib/models";
import {
  DATA_WARNINGS,
  MANIFEST_LABELS,
  PAGE_SIZE,
  asOfText,
  datesText,
  displayValue,
  formatValue,
  pageCount,
  pageOf,
  readValues,
  sourceRecords,
  manifestFacts,
  retrievedText,
  runSummary,
  type ReadValue,
  type Result,
  type SourceRecord,
} from "@/lib/results";

const CELL = "py-2 pr-3 align-top wrap-anywhere";
/** Units that say nothing beside a value: a choice's text and a flag. */
const SILENT_UNITS: ReadonlySet<string> = new Set(["", "text", "flag"]);
/** Paging is a primary control (ADR-0015 decision 9). */
const BUTTON = buttonVariants({ variant: "outline" });

function ArrayValue({ name, values }: { name: string; values: readonly unknown[] }) {
  const [page, setPage] = useState(0);
  if (values.length === 0) return <span>(empty)</span>;
  const pages = pageCount(values.length);
  const { start, items } = pageOf(values, page);
  return (
    <div className="flex flex-col gap-1">
      <ol start={start + 1} className="list-decimal pl-8 font-mono text-xs">
        {items.map((item, index) => (
          <li key={start + index}>{Array.isArray(item) ? item.map(formatValue).join(", ") : formatValue(item)}</li>
        ))}
      </ol>
      {pages > 1 && (
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <button type="button" className={BUTTON} disabled={page === 0} onClick={() => setPage(page - 1)}>
            Previous
          </button>
          <span>
            {name}: values {start + 1}–{start + items.length} of {values.length} ({PAGE_SIZE} a page)
          </span>
          <button type="button" className={BUTTON} disabled={page >= pages - 1} onClick={() => setPage(page + 1)}>
            Next
          </button>
        </div>
      )}
    </div>
  );
}

/**
 * A result of more outputs than this lists them without their descriptions
 * until a visitor asks: sixteen described rows were a dozen screens on a phone,
 * and the figure looked for was several screens down (Phase 5 Step 18's rounds
 * 2 and 3). Each output keeps its name in words, its id, its value and unit.
 */
const DESCRIBED_ROWS = 8;

function OutputsTable({ table, outputs }: { table: VariableTable | undefined; outputs: Record<string, unknown> }) {
  const known = new Set(table?.rows.map((row) => row.name) ?? []);
  const rows = [
    ...(table?.rows ?? []).filter((row) => row.name in outputs),
    ...Object.keys(outputs)
      .filter((name) => !known.has(name))
      .map((name) => ({ name, unit: "", bounds: "", description: "" })),
  ].filter((row) => row.name !== "calculation");
  // A long result lists its outputs without their descriptions until asked.
  const [described, setDescribed] = useState(rows.length <= DESCRIBED_ROWS);
  const long = rows.length > DESCRIBED_ROWS && rows.some((row) => row.description !== "");
  return (
    <div className="flex flex-col gap-2">
      {long && (
        <label className="choice text-sm" data-describe="">
          <input type="checkbox" checked={described} onChange={(event) => setDescribed(event.target.checked)} />
          Say what each of the {rows.length} outputs is
        </label>
      )}
    {/* The run's answer, on the answer's ground (Phase 7 Step 7): each output a label with its id, its value in the value's type. */}
    <div className="answer">
    <table className="w-full table-fixed border-collapse text-left text-sm" data-outputs="">
      <caption className="mb-2 text-left">
        <span className="type-label">Outputs of this run</span>
        <span className="note block">
          Shown to ten significant digits; the JSON and every download hold the exact values.
        </span>
      </caption>
      <thead>
        <tr className="border-b">
          <th scope="col" className={`${CELL} w-[55%]`}>
            Output
          </th>
          <th scope="col" className={`${CELL} pr-0`}>
            Value
          </th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => {
          const value = outputs[row.name];
          return (
            <tr key={row.name} className="border-b" data-output={row.name}>
              <th scope="row" className={`${CELL} font-normal`}>
                <span className="type-label block">{fieldTitle(row.name)}</span>
                <code className="type-id block text-muted-foreground">{row.name}</code>
                {described && row.description && <span className="mt-1 block text-muted-foreground">{row.description}</span>}
              </th>
              <td className={`${CELL} pr-0`}>
                <span className="type-value">
                  {Array.isArray(value) ? <ArrayValue name={row.name} values={value} /> : displayValue(value, row.unit)}
                </span>
                {!SILENT_UNITS.has(row.unit) && (
                  <span className="block text-xs text-muted-foreground" data-unit="">
                    {row.unit}
                  </span>
                )}
              </td>
            </tr>
          );
        })}
      </tbody>
    </table>
    </div>
    </div>
  );
}

/** One source record: its attribution, notice, licence class, as-of and terms page. */
export function Source({ record, names }: { record: SourceRecord; names: Readonly<Record<string, string>> }) {
  return (
    <li className="flex flex-col gap-1 rounded-md border p-3">
      <p>
        <strong>{names[record.provider] ?? record.provider}</strong>, series <code>{record.series_id}</code>
        {record.field && (
          <>
            {" "}
            for <code>{record.field}</code>
          </>
        )}
      </p>
      <p>{record.attribution}</p>
      {record.notice && <p className="text-muted-foreground">{record.notice}</p>}
      <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1 text-xs">
        <dt className="text-muted-foreground">Licence class</dt>
        <dd>{record.licence}</dd>
        <dt className="text-muted-foreground">As of</dt>
        <dd>{asOfText(record)}</dd>
        {(record.observation_start ?? record.observation_end) && (
          <>
            <dt className="text-muted-foreground">Observations</dt>
            <dd>{datesText(record)}</dd>
          </>
        )}
        {record.retrieved_at && (
          <>
            <dt className="text-muted-foreground">Retrieved</dt>
            <dd>{retrievedText(record.retrieved_at)}</dd>
          </>
        )}
        {record.transforms && record.transforms.length > 0 && (
          <>
            <dt className="text-muted-foreground">Transforms</dt>
            <dd>{record.transforms.join(", ")}</dd>
          </>
        )}
        {record.terms_url?.startsWith("https://") && (
          <>
            <dt className="text-muted-foreground">Terms</dt>
            <dd>
              <a href={record.terms_url} rel="noopener noreferrer">
                The source's terms
              </a>
            </dd>
          </>
        )}
      </dl>
      {/* A note in words, with the code the JSON holds after it (the confirmation round: the code led). */}
      {record.warnings?.map((code) => (
        <p key={code} className="text-xs" data-data-warning={code}>
          {DATA_WARNINGS.get(code) ?? "A note about this series."} <code className="text-muted-foreground">{code}</code>
        </p>
      ))}
    </li>
  );
}

/**
 * The values a live run took from its sources, beside the names of the inputs
 * they filled: what a reader needs to check the answer or repeat it by hand.
 */
function ReadValues({ values, names, units }: { values: ReadValue[]; names: Readonly<Record<string, string>>; units: Readonly<Record<string, string>> }) {
  const unitOf = new Map(Object.entries(units));
  return (
    <table className="w-full table-fixed border-collapse text-left text-sm" data-read-values="">
      <caption className="mb-2 text-left">
        <span className="type-label">Values this run read</span>
      </caption>
      <thead>
        <tr className="border-b">
          <th scope="col" className={`${CELL} w-[55%]`}>
            Input
          </th>
          <th scope="col" className={`${CELL} pr-0`}>
            Value
          </th>
        </tr>
      </thead>
      <tbody>
        {values.map(({ field, value, records }) => (
          <tr key={field} className="border-b" data-read-value={field}>
            <th scope="row" className={`${CELL} font-normal`}>
              <span className="type-label block">{fieldTitle(field)}</span>
              {records.map((record, index) => (
                <span key={`${record.provider}-${record.series_id}-${String(index)}`} className="block text-xs text-muted-foreground">
                  {names[record.provider] ?? record.provider}, {datesText(record)}
                </span>
              ))}
            </th>
            <td className={`${CELL} pr-0`}>
              <span className="type-value">
                {Array.isArray(value)
                  ? `${String(value.length)} ${value.length === 1 ? "value" : "values"}`
                  : displayValue(value, unitOf.get(field))}
              </span>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export interface ResultPanelProps {
  result: Result;
  table: VariableTable | undefined;
  sourceNames: Readonly<Record<string, string>>;
  /** Each input's unit, for the values a live run read. */
  units: Readonly<Record<string, string>>;
  /** Whether the form has changed since this run: its values are still shown, as the earlier inputs' answer. */
  stale: boolean;
}

/** What stands for a value until the run answers. */
const PENDING = "…";

/**
 * A result while its run is on its way: the same outputs table, with each
 * output's name, id and unit and "…" for its value, and the manifest's lines,
 * so the section is about as tall as the result that replaces it. It is shown
 * the moment Run is pressed. A run that takes more than half a second (any run
 * on a slow connection) otherwise put its result into the page after the
 * browser had stopped counting the press as the cause, and everything under
 * the form moved at once: a layout shift of 0.5 to 0.7 on staging, where the
 * API is a network away (Phase 5 Step 18's confirmation round). A run the
 * visitor cancelled, by changing an input on its way, keeps the same place and
 * says so.
 */
export function PendingResult({ table, cancelled }: { table: VariableTable | undefined; cancelled: boolean }) {
  const outputs = Object.fromEntries((table?.rows ?? []).map((row) => [row.name, PENDING]));
  return (
    <div className="@container flex flex-col gap-4" data-pending="" aria-busy={!cancelled}>
      <p className="callout text-sm" data-run-summary="">
        {cancelled ? "This run was cancelled because an input changed, so it has no answer." : "Running the model…"}
      </p>
      <OutputsTable table={table} outputs={outputs} />
      <div>
        <h4 className="type-label">Warnings</h4>
        <p className="text-sm">{PENDING}</p>
      </div>
      <div className="rounded-md border px-4 py-3" data-manifest="">
        <h4 className="type-label">Manifest: what makes this result reproducible</h4>
        <div className="mt-2 flex flex-col gap-3 text-sm">
          <p className="text-muted-foreground">
            The same model version and inputs give the same result hash on every surface: the website, Python, the
            command line, the REST API and MCP. In Python it is <code>result.manifest.result_sha256</code>.
          </p>
          <dl className="grid grid-cols-1 gap-x-4 gap-y-1 @xl:grid-cols-[auto_minmax(0,1fr)]">
            {MANIFEST_LABELS.map((label) => (
              <div key={label} className="contents">
                <dt className="text-muted-foreground">{label}</dt>
                <dd className="type-id">{PENDING}</dd>
              </div>
            ))}
          </dl>
          <CopyButton text="" label="Copy the manifest's facts" disabled />
        </div>
      </div>
    </div>
  );
}

export default function ResultPanel({ result, table, sourceNames, units, stale }: ResultPanelProps) {
  const records = sourceRecords(result);
  const read = readValues(result);
  const facts = manifestFacts(result);
  return (
    <div className="@container flex flex-col gap-4">
      {stale ? (
        <p className="callout text-sm" data-tone="stale" data-stale="">
          The inputs have changed since this run, so this is the answer to the earlier ones. Press Run to update it;
          until then it cannot be copied or downloaded.
        </p>
      ) : (
        <p className="callout text-sm" data-tone="done" data-run-summary="">
          {runSummary(result)}
        </p>
      )}
      <OutputsTable table={table} outputs={result.outputs} />
      <div>
        <h4 className="type-label">Warnings</h4>
        {result.warnings.length > 0 ? (
          <ul className="list-disc pl-6 text-sm">
            {result.warnings.map((warning, index) => (
              <li key={`${warning.code}-${String(index)}`}>
                <code>{warning.code}</code>: {warning.message}
              </li>
            ))}
          </ul>
        ) : (
          <p className="text-sm">None.</p>
        )}
      </div>
      {read.length > 0 && <ReadValues values={read} names={sourceNames} units={units} />}
      {records.length > 0 && (
        <div className="flex flex-col gap-2">
          <h4 className="type-label">Sources</h4>
          <ul className="flex flex-col gap-2 text-sm">
            {records.map((record, index) => (
              <Source key={`${record.provider}-${record.series_id}-${String(index)}`} record={record} names={sourceNames} />
            ))}
          </ul>
        </div>
      )}
      {facts.length > 0 && (
        <div className="rounded-md border px-4 py-3" data-manifest="">
          <h4 className="type-label">Manifest: what makes this result reproducible</h4>
          <div className="mt-2 flex flex-col gap-3 text-sm">
            <p className="text-muted-foreground">
              The same model version and inputs give the same result hash on every surface: the website, Python, the
              command line, the REST API and MCP. In Python it is <code>result.manifest.result_sha256</code>.
            </p>
            <dl className="grid grid-cols-1 gap-x-4 gap-y-1 @xl:grid-cols-[auto_minmax(0,1fr)]">
              {facts.map((fact) => (
                <div key={fact.label} className="contents">
                  <dt className="text-muted-foreground">{fact.label}</dt>
                  <dd className="type-id wrap-anywhere">{fact.value}</dd>
                </div>
              ))}
            </dl>
            <CopyButton
              text={facts.map((fact) => `${fact.label}: ${fact.value}`).join("\n")}
              label="Copy the manifest's facts"
              disabled={stale}
            />
          </div>
        </div>
      )}
    </div>
  );
}
