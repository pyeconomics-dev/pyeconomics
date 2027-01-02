// web/src/components/calculator/CalculatorForm.tsx
// A model's calculator once its model is loaded (Phase 5 Step 6; ADR-0013
// decisions 8, 9 and 11): the island (Calculator.tsx) imports this module only
// when it first renders in view, with its own styles (src/styles/
// calculator.css, adopted below), so no page carries the form's code or styles
// until it is used. It renders the model's input schema with RJSF and its
// shadcn/ui theme, prefilled with the first example, and posts the inputs'
// JSON to the run route on the site's own origin (src/lib/run-request.ts). The answer's bytes are kept as
// received: the outputs table, the chart and the sources panel are drawn
// beside them, "copy JSON" and the JSON download hand them over unchanged, and
// every other download is the same POST with ?format=. A run is bound to the
// request it was sent with (Phase 7 Step 5; ADR-0015 decision 5): its answer is
// current only while the form would send the same one, an edit marks it as the
// earlier inputs' answer and turns copying and downloading off, an edit during a
// run cancels it, and a run refused before it is sent takes the earlier
// answer's place. What this site serves of a bound model's live data is
// src/lib/availability.ts's to say, for the mode the page was built for; in the
// local app every profile is offered, read with the user's own keys, and a run
// the hosted site would refuse waits for the server to say that it is the local
// app (GET /version). "Use my own data"
// (UserDataPanel.tsx, Phase 5 Step 9) fills the array inputs from a CSV or XLSX file read in a
// Web Worker; only the values it writes into the form travel, in the run's
// body. Snippets for the other surfaces follow the form. No input is kept in
// storage, the URL or analytics; text from the server is rendered as text.
import Form from "@rjsf/shadcn";
import type { ErrorSchema, RJSFValidationError } from "@rjsf/utils";
import { useEffect, useMemo, useRef, useState } from "react";

import ChartPanel from "@/components/calculator/ChartPanel";
import CheckboxWidget from "@/components/calculator/CheckboxWidget";
import CopyButton from "@/components/calculator/CopyButton";
import CopyCommand from "@/components/calculator/CopyCommand";
import FieldError from "@/components/calculator/FieldError";
import FieldTemplate from "@/components/calculator/FieldTemplate";
import { Description, Help, Shapes } from "@/components/calculator/FieldText";
import FieldsTemplate from "@/components/calculator/FieldsTemplate";
import InputTemplate from "@/components/calculator/InputTemplate";
import ListWidget from "@/components/calculator/ListWidget";
import ProblemPanel, {
  fieldPath,
  fieldProblems,
  plainMessage,
  type FieldProblem,
  type ProblemDocument,
} from "@/components/calculator/ProblemPanel";
import ResultPanel, { PendingResult } from "@/components/calculator/ResultPanel";
import SelectWidget from "@/components/calculator/SelectWidget";
import SnippetsPanel from "@/components/calculator/SnippetsPanel";
import UserDataPanel from "@/components/calculator/UserDataPanel";
import { buttonVariants } from "@/components/ui/button";
import {
  boundFields,
  exampleLabel,
  fieldTitle,
  inputUnits,
  outputTable,
  plainErrors,
  propertiesFor,
  runInputs,
  tidyErrors,
  uiSchemaFor,
  type CalculatorProps,
} from "@/lib/calculator";
import { adoptStyles } from "@/lib/adopt-styles";
import { liveAvailability, notServed } from "@/lib/availability";
import { profileLabel } from "@/lib/profiles";
import { report } from "@/lib/error-reporting";
import { track } from "@/lib/events";
import { LOCAL_APP } from "@/lib/explorer";
import { applicable, chartsFor } from "@/lib/figure";
import { decode, outputCount, parseResult, requestText, type Result, type RunRequest } from "@/lib/results";
import { RUN_FORMATS, runModel, type RunAnswer, type RunFormat, type RunOptions } from "@/lib/run-request";
import { serverMode, type ServerMode } from "@/lib/series-request";
import type { LoadedModel } from "@/lib/validators";
import stylesheet from "@/styles/calculator.css?inline";

// The form's styles arrive with its code, as a constructed stylesheet: a
// stylesheet the page links would load before anyone uses a calculator, and
// the policy allows a sheet built through the CSS object model. Rules the page
// already has are left out, so the page's responsive rules keep winning
// (src/lib/adopt-styles.ts).
if (typeof document !== "undefined") adoptStyles(stylesheet);

// Every part of the form is the kit's (Phase 7 Step 7): the theme supplies the form itself and nothing a visitor sees.
const WIDGETS = { list: ListWidget, SelectWidget, CheckboxWidget };
const TEMPLATES = {
  ObjectFieldTemplate: FieldsTemplate,
  FieldTemplate,
  BaseInputTemplate: InputTemplate,
  DescriptionFieldTemplate: Description,
  FieldHelpTemplate: Help,
  FieldErrorTemplate: FieldError,
  MultiSchemaFieldTemplate: Shapes,
};

/** The downloads beside a result, each the same run with ?format=. */
const DOWNLOADS: readonly { format: Exclude<RunFormat, "json">; label: string; extension: string }[] = [
  { format: "csv", label: "CSV", extension: "csv" },
  { format: "xlsx", label: "XLSX", extension: "xlsx" },
  { format: "parquet", label: "Parquet", extension: "parquet" },
  { format: "arrow", label: "Arrow", extension: "arrow" },
  { format: "bundle", label: "Reproducibility bundle", extension: "zip" },
];

const SECTION = "flex flex-col gap-3";
const HEADING = "text-xl font-semibold";
const QUIET_BUTTON = buttonVariants({ variant: "outline" });

/** What a run came to. */
type Ending =
  // A run on its way: its result's skeleton is shown from the press of Run.
  | { kind: "running" }
  // A run whose inputs the visitor changed on its way: the skeleton keeps its place.
  | { kind: "cancelled" }
  | { kind: "result"; answer: RunAnswer; result: Result }
  | { kind: "problem"; answer: RunAnswer; problem: ProblemDocument }
  // A run the form refused, never sent: each input to fix.
  | { kind: "refused"; reasons: string[] }
  | { kind: "error"; message: string };

/** What the page shows of a run, with the request it was made for and that request's text (results.ts requestText). */
type Outcome = Ending & { request: RunRequest; asked: string };

/** What is said beside Run once the form no longer asks what the run below it did. */
const STALE_RESULT = "The inputs have changed since the last run. The answer below is for the earlier inputs: press Run to update it.";
const STALE_FAILURE = "The inputs have changed since the last run. Press Run to try them.";

/** Hand bytes to the browser as a file to save. */
function save(bytes: Uint8Array, filename: string, type: string): void {
  const url = URL.createObjectURL(new Blob([bytes.slice()], { type: type || "application/octet-stream" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.hidden = true;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 0);
}

/**
 * A problem's field errors, placed on the form's own fields. An error about
 * the inputs together ("settlement must be before maturity") is placed on
 * each field its words name, so the fields to change are marked (Step 18's
 * round 1: such an error showed only in a box under the form).
 */
function errorSchemaOf(problems: readonly FieldProblem[], fields: readonly string[], calculation: unknown): ErrorSchema | undefined {
  const found = new Map<string, string[]>();
  const add = (field: string, text: string) => found.set(field, [...(found.get(field) ?? []), text]);
  for (const { loc, msg } of problems) {
    // A family's error names its calculation first, as Pydantic's union does.
    const path = fieldPath(loc, calculation);
    const field = path.at(0);
    const message = plainMessage(msg);
    if (typeof field === "string" && fields.includes(field)) {
      add(field, `${message}${path.length > 1 ? ` (at ${path.slice(1).join(".")})` : ""}`);
    } else if (path.length === 0) {
      const words = ` ${msg.toLowerCase().replace(/[^a-z0-9_]+/g, " ")} `;
      for (const name of fields) {
        if (words.includes(` ${name} `) || words.includes(` ${name.replaceAll("_", " ")} `)) add(name, message);
      }
    }
  }
  if (found.size === 0) return undefined;
  return Object.fromEntries([...found].map(([field, errors]) => [field, { __errors: errors }])) as ErrorSchema;
}

function problemOf(answer: RunAnswer): ProblemDocument {
  try {
    const parsed: unknown = JSON.parse(decode(answer.bytes));
    return typeof parsed === "object" && parsed !== null ? (parsed as ProblemDocument) : {};
  } catch {
    return {};
  }
}

/** Names as a sentence lists them: "A", "A and B", "A, B and C". */
function sentence(names: readonly string[]): string {
  if (names.length < 2) return names.join("");
  return `${names.slice(0, -1).join(", ")} and ${names.at(-1) ?? ""}`;
}

/** The heading over what a run came to. */
function headingOf(kind: Ending["kind"], stale: boolean): string {
  switch (kind) {
    case "running":
      return "Running the model…";
    case "cancelled":
      return "Run cancelled";
    case "result":
      return stale ? "Result for the earlier inputs" : "Result";
    case "refused":
      return "The run was not sent";
    default:
      return "The run failed";
  }
}

/** The local app's two commands: the install, then the server. */
const [INSTALL_APP = LOCAL_APP, SERVE_APP = ""] = LOCAL_APP.split(" then ");

export default function CalculatorForm({ model, ...props }: CalculatorProps & { model: LoadedModel }) {
  const { schema, examples, validator } = model;
  const [example, setExample] = useState(0);
  const [formData, setFormData] = useState<Record<string, unknown>>(() => structuredClone(examples[0]?.inputs ?? {}));
  const [source, setSource] = useState<"values" | "data">("values");
  const [profile, setProfile] = useState(props.profiles[0]?.profile ?? "");
  const [asOf, setAsOf] = useState("");
  const [outcome, setOutcome] = useState<Outcome | null>(null);
  // A download's own failure, shown beside the downloads: the result above it still stands.
  const [failedDownload, setFailedDownload] = useState<{ answer: RunAnswer; problem: ProblemDocument } | null>(null);
  const [announcement, setAnnouncement] = useState("");
  const [extraErrors, setExtraErrors] = useState<ErrorSchema | undefined>(undefined);
  const [server, setServer] = useState<ServerMode | null>(null);
  // The run on its way, and what cancels it.
  const flight = useRef<{ asked: string; controller: AbortController } | null>(null);
  const resultHeading = useRef<HTMLHeadingElement>(null);

  const regions = useMemo(() => new Map(Object.entries(props.profileRegions ?? {})), [props.profileRegions]);
  const calculation = formData.calculation;
  const fields = propertiesFor(schema, calculation);
  const chosen = props.profiles.find((entry) => entry.profile === profile);
  const bound = source === "data" ? boundFields(schema, chosen, calculation) : [];
  // The mode the page was built for, until the local app's server has answered.
  const mode = server ?? props.mode;
  const unserved = notServed(bound, mode);
  const live = source === "data" && bound.length > 0 && unserved.length === 0;
  // Data the hosted site would refuse is asked for only once the server says it is the local app.
  const waiting = live && props.mode === "local" && server === null && notServed(bound, "hosted").length > 0;
  // Issue #320: which profiles this site runs, for this calculation, so "Live
  // data" says so before it is chosen.
  const served = liveAvailability(
    props.profiles.map((entry) => ({ profile: entry.profile, fields: boundFields(schema, entry, calculation) })),
    mode,
  );
  // The picker's groups: the profiles this site runs with live data, then those a visitor's own computer runs.
  const profileGroups = [
    { here: true, label: "Runs on this site", entries: props.profiles.filter((entry) => served?.here.includes(entry.profile)) },
    { here: false, label: "On your own computer only", entries: props.profiles.filter((entry) => served?.local.includes(entry.profile)) },
  ].filter((group) => group.entries.length > 0);
  const profileOption = (entry: (typeof props.profiles)[number]) => (
    <option key={entry.profile} value={entry.profile}>
      {profileLabel(entry.profile, regions.get(entry.profile) ?? null)}
    </option>
  );
  const chosenNote = props.liveNotes.find((note) => note.profile === profile);
  // The profile's fields this site may not serve, each with the words for its series.
  const missing = unserved.map(({ field }) => ({
    field,
    label: chosenNote?.fields.find((entry) => entry.field === field)?.label ?? fieldTitle(field),
  }));
  const filled = live ? bound.map((field) => field.field) : [];
  const filledKey = filled.join(",");
  const uiSchema = useMemo(
    () => uiSchemaFor(schema, filledKey ? filledKey.split(",") : [], props.inputOrder),
    [schema, filledKey, props.inputOrder],
  );
  const options: RunOptions = live ? { profile, ...(asOf ? { asOf } : {}) } : {};
  const inputs = runInputs(
    Object.fromEntries(Object.entries(formData).filter(([name]) => fields.includes(name))),
    filled,
  );
  const request: RunRequest = { modelId: props.modelId, inputs, options };
  const asked = requestText(request);
  const running = outcome?.kind === "running";
  // Whether what is shown answers an earlier request than the form's. A run on its way is cancelled instead.
  const stale = outcome !== null && !running && outcome.kind !== "cancelled" && outcome.asked !== asked;
  // What a download checks when its file arrives: the page as it is by then.
  const latest = useRef({ asked, outcome });
  useEffect(() => {
    latest.current = { asked, outcome };
  });

  // An edit during a run cancels it: its answer would be to a request the form no longer makes.
  useEffect(() => {
    const flying = flight.current;
    if (flying === null || flying.asked === asked) return;
    flight.current = null;
    flying.controller.abort();
    setOutcome((shown) => (shown?.kind === "running" ? { kind: "cancelled", request: shown.request, asked: shown.asked } : shown));
    setAnnouncement("The run was cancelled because an input changed. Press Run to run the model on the inputs as they are now.");
  }, [asked]);

  // The result comes into view with its heading focused, so a visitor who
  // pressed Run at the foot of a long form sees it (round 0: it stayed below
  // the fold). At once, not as a glide: a jump link's smooth scroll over a
  // dozen screens left the form in view for a second (Step 18's round 1).
  // It comes into view when Run is pressed, with the run's skeleton under it,
  // not when the answer arrives: a page that moves more than half a second
  // after a press is a layout shift, and a visitor who has scrolled on while
  // waiting is not pulled back (the confirmation round on staging). Nor is one
  // who has gone back to a field, or whose run was cancelled or refused there.
  useEffect(() => {
    const heading = resultHeading.current;
    if (!outcome || !heading || outcome.kind === "cancelled" || outcome.kind === "refused") return;
    if (outcome.kind !== "running" && document.activeElement?.matches("input, select, textarea")) return;
    const box = heading.getBoundingClientRect();
    const inView = box.top >= 0 && box.bottom <= window.innerHeight;
    if (outcome.kind === "running" || !inView) heading.scrollIntoView({ block: "start", behavior: "instant" });
    if (outcome.kind === "running" || document.activeElement !== heading) heading.focus({ preventScroll: true });
  }, [outcome]);

  // The local app's server is asked only once live data is chosen, so a page
  // view sends no request of its own; the hosted site needs no answer.
  useEffect(() => {
    if (source !== "data" || props.mode !== "local") return;
    let current = true;
    void serverMode().then((found) => {
      if (current) setServer(found);
    });
    return () => {
      current = false;
    };
  }, [source, props.mode]);

  const choose = (index: number) => {
    setExample(index);
    setFormData(structuredClone(examples.at(index)?.inputs ?? {}));
    setExtraErrors(undefined);
  };

  const run = async () => {
    const sent = { request, asked };
    const mine = { asked, controller: new AbortController() };
    flight.current = mine;
    setOutcome({ kind: "running", ...sent });
    setFailedDownload(null);
    setExtraErrors(undefined);
    setAnnouncement("Running the model…");
    // An answer counts only while this run is the one on its way: an edit has cancelled any other.
    const settle = (ending: Ending, words: string): boolean => {
      if (flight.current !== mine) return false;
      flight.current = null;
      setOutcome({ ...ending, ...sent });
      setAnnouncement(words);
      return true;
    };
    let answer: RunAnswer;
    try {
      answer = await runModel(props.modelId, request.inputs, request.options, { signal: mine.controller.signal });
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      settle({ kind: "error", message }, "The run could not reach the server.");
      return;
    }
    if (!answer.ok) {
      const problem = problemOf(answer);
      const title = typeof problem.title === "string" ? problem.title : `HTTP ${String(answer.status)}`;
      if (settle({ kind: "problem", answer, problem }, `The run failed: ${title}.`)) {
        setExtraErrors(errorSchemaOf(fieldProblems(problem), fields, calculation));
      }
      return;
    }
    let result: Result;
    try {
      result = parseResult(answer.bytes);
    } catch (error) {
      // The server answered 200 with bytes that are not a result: a fault to
      // report, never the visitor's.
      if (settle({ kind: "error", message: "The server's answer could not be read." }, "The server's answer could not be read.")) {
        void report(error, "calculator");
      }
      return;
    }
    const warnings = result.warnings.length;
    // The same count the result's own summary gives (round 3: this line said 6, the summary 5).
    const outputs = outputCount(result);
    const done = `Done. The result has ${String(outputs)} output${outputs === 1 ? "" : "s"} and ${String(warnings)} warning${warnings === 1 ? "" : "s"}.`;
    if (settle({ kind: "result", answer, result }, done)) track("calculator_run", { model: props.modelId });
  };

  // Every file but the JSON is the displayed run's own request again with
  // ?format=, never the form's, and none is handed over once the form asks
  // something else.
  const download = async (format: Exclude<RunFormat, "json">, extension: string) => {
    if (outcome?.kind !== "result" || stale) return;
    const shown = outcome;
    setFailedDownload(null);
    setAnnouncement(`Preparing the ${format} download…`);
    const { inputs: sentInputs, options: sentOptions } = shown.request;
    const answer = await runModel(props.modelId, sentInputs, { ...sentOptions, format }).catch(() => null);
    if (latest.current.outcome !== shown) return;
    if (latest.current.asked !== shown.asked) {
      setAnnouncement(`The ${format} download was cancelled because an input changed.`);
      return;
    }
    if (answer === null) {
      setAnnouncement("The download could not reach the server.");
      return;
    }
    if (!answer.ok) {
      setFailedDownload({ answer, problem: problemOf(answer) });
      setAnnouncement("The download failed.");
      return;
    }
    save(answer.bytes, answer.filename ?? `${props.modelId}.${extension}`, answer.contentType);
    track("download", { model: props.modelId, format });
    setAnnouncement(`The ${format} download is ready.`);
  };

  // The downloads beside a result; off, in the same place, while its run is on
  // its way (no answer) and once an input has changed. `reads` says whether the
  // run read live data.
  const downloads = (answer: RunAnswer | null, reads: boolean) => (
    <div className="flex flex-col gap-2">
      <h4 className="type-label">Download</h4>
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          className={QUIET_BUTTON}
          disabled={answer === null || stale}
          onClick={() => {
            if (answer === null || stale) return;
            save(answer.bytes, `${props.modelId}.json`, "application/json");
            track("download", { model: props.modelId, format: "json" });
          }}
        >
          JSON
        </button>
        {DOWNLOADS.map((entry) => (
          <button
            key={entry.format}
            type="button"
            className={QUIET_BUTTON}
            disabled={answer === null || stale}
            onClick={() => void download(entry.format, entry.extension)}
          >
            {entry.label}
          </button>
        ))}
        <CopyButton text={() => (answer === null ? "" : decode(answer.bytes))} label="Copy JSON" disabled={answer === null || stale} />
      </div>
      {reads && (
        <p className="text-sm" data-reads-again="">
          The JSON is this result, unchanged. Every other file reads the live data again when you download it, so it can
          hold a newer observation than this page; each file records what it read.
        </p>
      )}
      {failedDownload && (
        <ProblemPanel
          problem={failedDownload.problem}
          status={failedDownload.answer.status}
          retryAfter={failedDownload.answer.retryAfter}
          localSlugs={props.localSlugs}
          localCommand={props.localCommand}
          calculation={calculation}
        />
      )}
      <p className="note">
        Every file carries the result's attributions, notices and manifest: the model's version, the hashes of its inputs
        and result, and where each value came from. The bundle adds a script that runs it again. Formats:{" "}
        {RUN_FORMATS.join(", ")}. <a href="https://docs.pyeconomics.dev/en/main/results.html">What a result holds</a>
      </p>
    </div>
  );

  // A run the form refuses is never sent. It takes the place of the answer it
  // would have updated, so no earlier answer stands beside the refusal.
  const invalid = (errors: RJSFValidationError[]) => {
    const count = errors.length;
    setExtraErrors(undefined);
    setFailedDownload(null);
    setOutcome((shown) => (shown === null ? null : { kind: "refused", reasons: errors.map((error) => error.stack), request, asked }));
    setAnnouncement(`${String(count)} input${count === 1 ? " needs" : "s need"} fixing before the run: ${errors.map((error) => error.stack).join("; ")}`);
  };

  return (
    <>
      {examples.length > 1 && (
        <label className="flex flex-col gap-1.5">
          <span className="type-label">Start from an example</span>
          <select className="control" value={example} onChange={(event) => choose(Number(event.target.value))}>
            {examples.map((entry, index) => (
              <option key={entry.name} value={index}>
                {exampleLabel(entry)}
              </option>
            ))}
          </select>
          {examples.at(example)?.note && (
            <span className="note" data-example-note="">
              {examples.at(example)?.note}
            </span>
          )}
        </label>
      )}

      {props.profiles.length > 0 && (
        <fieldset className="flex min-w-0 flex-col rounded-md border px-4 pb-2">
          <legend className="type-label px-1">Where the data comes from</legend>
          <label className="choice">
            <input type="radio" name={`${props.modelId}-source`} value="values" checked={source === "values"} onChange={() => setSource("values")} />
            My own values: every input from the form
          </label>
          <label className="choice">
            <input
              type="radio"
              name={`${props.modelId}-source`}
              value="data"
              checked={source === "data"}
              onChange={() => setSource("data")}
            />
            {served?.kind === "local" ? (
              <span>
                Live data: on your own computer only
                <span className="note block">
                  This website may not serve this model's data. Choose it to see how to run this page on your computer.
                </span>
              </span>
            ) : (
              <span>Live data: read the model's data from its sources</span>
            )}
          </label>
          {source === "data" && (
            <div className="flex flex-col gap-2 pb-2 pl-8 text-sm">
              <div className="flex flex-wrap gap-4">
                <label className="flex max-w-full min-w-0 flex-col gap-1.5">
                  <span className="type-label">Profile</span>
                  {/* Where a profile runs is its group's name, not a tail on every option: a select is as wide as
                      its longest option, and a long one pushed the page past a phone's edge (the confirmation round). */}
                  <select className="control" value={profile} onChange={(event) => setProfile(event.target.value)}>
                    {profileGroups.length === 1 && profileGroups[0]?.here
                      ? props.profiles.map(profileOption)
                      : profileGroups.map((group) => (
                          <optgroup key={group.label} label={group.label}>
                            {group.entries.map(profileOption)}
                          </optgroup>
                        ))}
                  </select>
                </label>
                <label className="flex flex-col gap-1.5">
                  <span className="type-label">As of (optional)</span>
                  <input className="control" type="date" value={asOf} onChange={(event) => setAsOf(event.target.value)} />
                </label>
              </div>
              {bound.length === 0 ? (
                <p data-live="none">This profile binds none of this calculation's inputs: every input comes from the form.</p>
              ) : unserved.length > 0 ? (
                <div data-live="unserved" className="flex flex-col gap-2 rounded-md border border-dashed p-3">
                  <p>
                    <strong>This website may not serve these data.</strong>{" "}
                    {chosenNote && chosenNote.sources.length > 0
                      ? `The terms of ${sentence(chosenNote.sources)} let pyeconomics read them on your own computer, but not serve them from this site. `
                      : "Their sources' terms let pyeconomics read them on your own computer, but not serve them from this site. "}
                    The data:{" "}
                    {missing.map((entry, index) => (
                      <span key={entry.field}>
                        {index > 0 && ", "}
                        {entry.label} (<code>{entry.field}</code>)
                      </span>
                    ))}
                    .
                  </p>
                  <p>To run this page on your computer with live data, install the local app and start it:</p>
                  <CopyCommand command={INSTALL_APP} />
                  {SERVE_APP && <CopyCommand command={SERVE_APP} />}
                  <p>Or run the model from the command line, once pyeconomics is installed:</p>
                  <CopyCommand command={`pyeconomics models run ${props.modelId} --profile ${profile}`} />
                  <p>
                    On this site, choose "My own values" and enter the numbers yourself, or bring them as a file with "Use
                    my own data".
                  </p>
                </div>
              ) : mode === "local" ? (
                <p data-live="local">
                  Filled from data on this computer: {sentence(filled.map((field) => fieldTitle(field)))}, read from every source your installation
                  reaches, with your own keys where a source needs one. The result lists each source's attribution,
                  notices and terms. The form's other inputs are sent with the run.
                </p>
              ) : (
                <p data-live="hosted">
                  Read from data, {asOf ? `as it stood on ${asOf}` : "at its latest values"}:{" "}
                  {sentence(filled.map((field) => fieldTitle(field)))}. The result lists each series with its source
                  and the date of its last observation. The form's other inputs are sent with the run.
                </p>
              )}
            </div>
          )}
        </fieldset>
      )}

      {source === "values" && (
        <UserDataPanel
          modelId={props.modelId}
          schema={schema}
          calculation={calculation}
          example={examples.at(example)?.inputs ?? {}}
          onFill={(values) => {
            setFormData((current) => ({ ...current, ...values }));
            setExtraErrors(undefined);
          }}
        />
      )}

      <Form
        schema={schema}
        uiSchema={uiSchema}
        validator={validator}
        formData={formData}
        widgets={WIDGETS}
        templates={TEMPLATES}
        extraErrors={stale ? undefined : extraErrors}
        showErrorList={false}
        noHtml5Validate
        focusOnFirstError
        idPrefix={`calculator-${props.modelId.replace(".", "-")}`}
        transformErrors={(errors) =>
          plainErrors(
            tidyErrors(errors).filter(
              (error) => !filled.some((field) => error.property === `.${field}` || error.property?.startsWith(`.${field}.`)),
            ),
            (name) => {
              const field = name.split(".")[0] ?? name;
              const properties = new Map(Object.entries((schema as { properties?: Record<string, { title?: unknown }> }).properties ?? {}));
              const title = properties.get(field)?.title;
              return typeof title === "string" ? title : fieldTitle(field);
            },
          )
        }
        onChange={(event) => setFormData((event.formData ?? {}) as Record<string, unknown>)}
        onError={invalid}
        onSubmit={() => void run()}
      >
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <button type="submit" className={buttonVariants()} disabled={running || waiting}>
            {running ? "Running…" : "Run"}
          </button>
          <span className="note">Inputs marked * are required.</span>
          {/* The run as code is beneath the result, which can be long (Step 18's round 2). */}
          {props.snippets !== false && (
            <a href="#calculator-code" className="text-sm sm:ml-auto" data-code-link="">
              These inputs as code
            </a>
          )}
        </div>
      </Form>

      <p role="status" aria-live="polite" className="text-sm">
        {stale ? (outcome.kind === "result" ? STALE_RESULT : STALE_FAILURE) : announcement}
      </p>

      {outcome && (
        <section
          className={`${SECTION} motion-rise`}
          aria-labelledby="calculator-result"
          data-outcome={outcome.kind}
          data-current={stale ? "false" : "true"}
        >
          <h3 id="calculator-result" ref={resultHeading} tabIndex={-1} className={HEADING}>
            {headingOf(outcome.kind, stale)}
          </h3>
          {(outcome.kind === "running" || outcome.kind === "cancelled") && (
            <>
              <PendingResult table={outputTable(props.outputs, outcome.request.inputs.calculation)} cancelled={outcome.kind === "cancelled"} />
              {chartsFor(props.charts, outcome.request.inputs.calculation ?? null).length > 0 && (
                <div className="flex flex-col gap-4" data-chart-pending="">
                  {chartsFor(props.charts, outcome.request.inputs.calculation ?? null).map((chart) => (
                    <figure key={chart.id} className="flex flex-col gap-2">
                      <div className="min-h-80 w-full rounded-md border border-dashed" />
                      <figcaption className="text-sm text-muted-foreground">{chart.title}</figcaption>
                    </figure>
                  ))}
                </div>
              )}
              {downloads(null, outcome.request.options.profile !== undefined)}
            </>
          )}
          {outcome.kind === "result" && (
            <>
              <ResultPanel result={outcome.result} table={outputTable(props.outputs, outcome.result.inputs.calculation)} sourceNames={props.sourceNames} units={inputUnits(schema, outcome.result.inputs.calculation)} stale={stale} />
              <ChartPanel charts={applicable(props.charts, outcome.result)} document={outcome.result} />
              {downloads(outcome.answer, outcome.request.options.profile !== undefined)}
            </>
          )}
          {outcome.kind === "problem" && (
            <ProblemPanel
              problem={outcome.problem}
              status={outcome.answer.status}
              retryAfter={outcome.answer.retryAfter}
              localSlugs={props.localSlugs}
              localCommand={props.localCommand}
              calculation={outcome.request.inputs.calculation}
            />
          )}
          {outcome.kind === "refused" && (
            <div className="callout flex flex-col gap-2 text-sm" data-tone="problem" data-refused="">
              <p>There is no answer to these inputs until {outcome.reasons.length === 1 ? "this is" : "these are"} fixed:</p>
              <ul className="list-disc pl-6">
                {outcome.reasons.map((reason) => (
                  <li key={reason}>{reason}</li>
                ))}
              </ul>
            </div>
          )}
          {outcome.kind === "error" && <p>The run could not reach the server: {outcome.message}</p>}
        </section>
      )}

      {props.snippets !== false && (
        <section className={SECTION} aria-labelledby="calculator-code" data-code="">
          <h3 id="calculator-code" className={HEADING}>
            The form's inputs as code
          </h3>
          <p className="note">
            The code follows the form as it stands now, not the result above. Python, the command line, a request and an
            MCP call each give the same result, byte for byte.
          </p>
          <SnippetsPanel run={{ modelId: props.modelId, inputs, options }} mcpTool={props.mcpTool} install={props.install} />
        </section>
      )}
    </>
  );
}
