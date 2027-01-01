// web/tests/e2e/calculator.spec.ts
// The calculators (Phase 5 Step 6; ADR-0013 decisions 8, 9 and 11), served as
// Cloudflare serves them, with the page's /v1/ requests forwarded to the local
// hosted-mode API over stand-in providers (support.ts `api`). Each test also
// fails on any Content Security Policy violation or console error the page
// raises: no validator is compiled in the browser, and Plotly injects no style.
// A run is bound to the request it was sent with (Phase 7 Step 5; ADR-0015
// decision 5): the tests under "a result's lifecycle" edit, undo, refuse, hold
// back and download around one.
import { readFileSync } from "node:fs";

import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";

import { displayValue } from "@/lib/results";
import { REDIRECTED } from "@/lib/run-request";

import { API_ORIGIN, expect, test } from "./support.ts";

const AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const DURATION = "/models/fixed-income/duration/";

/** Open a model page and wait for its calculator to hydrate and load its model. */
async function openCalculator(page: Page, path: string): Promise<void> {
  await page.goto(path);
  const section = page.locator("#calculator");
  await section.scrollIntoViewIfNeeded();
  await expect(section.locator("[data-calculator][data-ready=true]")).toBeVisible();
}

async function run(page: Page): Promise<void> {
  await page.locator("#calculator").getByRole("button", { name: "Run", exact: true }).click();
  // A model's first run in the test API's worker imports its libraries (OLS's
  // statsmodels), which took over 5 s on a loaded Windows machine during
  // verify-phase05.sh --post (Phase 5 Step 22): wait for the answer, not a guess.
  await expect(page.getByRole("heading", { name: "Result", exact: true })).toBeFocused({ timeout: 20_000 });
}

test("a calculator posts its first example's JSON to its run route and shows the result", async ({ page, api, watch }) => {
  await openCalculator(page, DURATION);
  await run(page);
  const [request] = api.requests;
  expect(request?.method).toBe("POST");
  expect(request?.url).toBe("/v1/models/fixed_income.duration/run");
  expect(request?.contentType).toBe("application/json");
  expect(JSON.parse(request?.body ?? "{}")).toMatchObject({ calculation: "macaulay_modified" });
  const outputs = page.getByRole("table", { name: "Outputs of this run" });
  // Each output under its name in words, with its id and its unit.
  await expect(outputs.getByRole("rowheader", { name: /^Macaulay duration\s*macaulay_duration/ })).toBeVisible();
  await expect(outputs.getByRole("cell", { name: "years" }).first()).toBeVisible();
  await expect(page.locator("#calculator").getByRole("status")).toContainText("Done.");
  expect(watch.violations).toEqual([]);
  expect(watch.errors).toEqual([]);
});

test("every control works from the keyboard, and the run moves focus to the result", async ({ page, api, watch }) => {
  await openCalculator(page, DURATION);
  await page.locator("#calculator select, #calculator input:not([type=hidden]), #calculator textarea").first().focus();
  const runButton = page.locator("#calculator").getByRole("button", { name: "Run", exact: true });
  for (let presses = 0; presses < 80 && !(await runButton.evaluate((button) => button === document.activeElement)); presses += 1) {
    await page.keyboard.press("Tab");
  }
  await expect(runButton).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("heading", { name: "Result", exact: true })).toBeFocused();
  expect(api.requests).toHaveLength(1);
  expect(watch.violations).toEqual([]);
});

test("axe finds no WCAG 2.2 AA violation on a calculator before and after a run", async ({ page, api, watch }) => {
  for (const colorScheme of ["light", "dark"] as const) {
    await page.emulateMedia({ colorScheme });
    await openCalculator(page, DURATION);
    for (const state of ["before", "after"] as const) {
      if (state === "after") await run(page);
      const results = await new AxeBuilder({ page }).include("#calculator").withTags(AXE_TAGS).analyze();
      expect(results.violations.map((v) => `${colorScheme} ${state} ${v.id}: ${v.help}`)).toEqual([]);
    }
  }
  expect(api.requests.length).toBeGreaterThan(0);
  expect(watch.violations).toEqual([]);
  expect(watch.errors).toEqual([]);
});

test("a field the model refuses is announced, and the server is not asked", async ({ page, api, watch }) => {
  await openCalculator(page, DURATION);
  const coupon = page.locator("#calculator").getByLabel("Coupon Rate", { exact: false }).first();
  await coupon.fill("7");
  await page.locator("#calculator").getByRole("button", { name: "Run", exact: true }).click();
  const status = page.locator("#calculator").getByRole("status");
  await expect(status).toContainText("1 input needs fixing before the run: Coupon rate must be 1 or less");
  // Only the chosen calculation's requirements, not every member's of the oneOf.
  await expect(status).not.toContainText("Curve Tenors");
  expect(api.requests).toEqual([]);
  expect(watch.violations).toEqual([]);
});

test("live data binds a profile, shows its sources, and the CSV carries the attribution block", async ({ page, api, watch }) => {
  await openCalculator(page, "/models/macro/policy-rule/");
  await page.getByLabel(/^Live data/).check();
  await expect(page.locator("[data-live=hosted]")).toBeVisible();
  await run(page);
  expect(api.requests[0]?.url).toBe("/v1/models/macro.policy_rule/run?profile=default");
  const sent = JSON.parse(api.requests[0]?.body ?? "{}") as Record<string, unknown>;
  expect(sent.calculation).toBe("taylor_1993");
  expect(sent).not.toHaveProperty("inflation");
  await expect(page.getByRole("heading", { name: "Sources" })).toBeVisible();
  await expect(page.getByText("Source: U.S. Bureau of Economic Analysis.").first()).toBeVisible();
  // The values the data filled in, which the form does not show (Phase 6 Step 18's round).
  const read = page.locator("#calculator [data-read-values]");
  await expect(read.locator('[data-read-value="inflation"] td')).toHaveText(/^0\.\d+ \([\d.]+%\)$/);
  await expect(read.locator('[data-read-value="unemployment"]')).toContainText("Bureau of Labor Statistics");

  const download = page.waitForEvent("download");
  await page.locator("#calculator").getByRole("button", { name: "CSV", exact: true }).click();
  const file = await download;
  expect(file.suggestedFilename()).toBe("macro.policy_rule.csv");
  expect(api.requests.at(-1)?.url).toBe("/v1/models/macro.policy_rule/run?profile=default&format=csv");
  expect(api.requests.at(-1)?.body).toBe(api.requests[0]?.body);
  const csv = readFileSync((await file.path()) ?? "", "utf8");
  expect(csv).toMatch(/^# pyeconomics: /);
  expect(csv).toContain("# attribution: Source: U.S. Bureau of Economic Analysis.");
  expect(csv).toMatch(/^# notice: /m);
  expect(watch.violations).toEqual([]);
  expect(watch.errors).toEqual([]);
});

test("every download format answers a file under the response's name", async ({ page, api, watch }) => {
  await openCalculator(page, DURATION);
  await run(page);
  const names: Record<string, string> = {
    JSON: "fixed_income.duration.json",
    CSV: "fixed_income.duration.csv",
    XLSX: "fixed_income.duration.xlsx",
    Parquet: "fixed_income.duration.parquet",
    Arrow: "fixed_income.duration.arrow",
    "Reproducibility bundle": "fixed_income.duration.zip",
  };
  for (const [label, name] of Object.entries(names)) {
    const download = page.waitForEvent("download");
    await page.locator("#calculator").getByRole("button", { name: label, exact: true }).click();
    const file = await download;
    expect(file.suggestedFilename(), label).toBe(name);
    const bytes = readFileSync((await file.path()) ?? "");
    expect(bytes.length, label).toBeGreaterThan(0);
    if (label === "JSON") {
      // The JSON download is the run's own bytes, as received.
      const first = await page.request.post(`${API_ORIGIN}/v1/models/fixed_income.duration/run`, {
        headers: { "Content-Type": "application/json" },
        data: api.requests[0]?.body ?? "",
      });
      expect(bytes.equals(await first.body())).toBe(true);
    }
  }
  expect(api.requests.map((r) => new URL(r.url, "http://x").searchParams.get("format"))).toEqual([
    null,
    "csv",
    "xlsx",
    "parquet",
    "arrow",
    "bundle",
  ]);
  expect(watch.violations).toEqual([]);
  expect(watch.errors).toEqual([]);
});

test("a chart loads Plotly only when it renders, with its stylesheet and no injected style", async ({ page, api, watch }) => {
  const loaded: string[] = [];
  // Plotly is its bundle and its stylesheet; src/lib/plotly.ts, the small
  // loader the calculator and the data explorer share, is not.
  const isPlotly = (path: string) => /\/plotly-basic\.min\.[\w-]+\.js$|\/plotly\.[\w-]+\.css$/.test(path);
  page.on("request", (request) => loaded.push(new URL(request.url()).pathname));
  await openCalculator(page, "/models/econometrics/ols/");
  expect(loaded.some(isPlotly)).toBe(false);
  await run(page);
  expect(api.requests).toHaveLength(1);
  await expect(page.locator("#calculator .js-plotly-plot svg.main-svg").first()).toBeVisible();
  expect(loaded.filter(isPlotly).length).toBe(2);
  expect(await page.locator('link[data-plotly][rel="stylesheet"]').count()).toBe(1);
  expect(await page.locator("style[id^='plotly.js-style']").count()).toBe(0);
  expect(watch.violations).toEqual([]);
  expect(watch.errors).toEqual([]);
});

test("a problem's text is rendered as text, links its page and is announced", async ({ page, watch }) => {
  const markup = '<img src="x" onerror="document.body.dataset.owned=1"><b>bold</b>';
  await openCalculator(page, DURATION);
  await page.route("**/v1/models/fixed_income.duration/run", (route) =>
    route.fulfill({
      status: 422,
      contentType: "application/problem+json",
      body: JSON.stringify({
        type: "https://pyeconomics.dev/problems/invalid-input",
        title: `Invalid input ${markup}`,
        status: 422,
        detail: `The inputs failed ${markup}`,
        errors: [{ loc: ["macaulay_modified", "coupon_rate"], msg: `too high ${markup}`, type: "less_than_equal" }],
      }),
    }),
  );
  await page.locator("#calculator").getByRole("button", { name: "Run", exact: true }).click();
  const panel = page.locator("[data-problem=invalid-input]");
  await expect(panel).toBeVisible();
  // The title and each field's error, as text; the detail, which repeats the
  // field errors in the API's own words, is left out when there are any.
  await expect(panel.getByText(`Invalid input ${markup}`)).toBeVisible();
  await expect(panel.locator("li")).toHaveText([`Coupon rate: Too high ${markup}`]);
  await expect(panel).not.toContainText("The inputs failed");
  expect(await panel.locator("img, b").count()).toBe(0);
  expect(await page.locator("body").getAttribute("data-owned")).toBeNull();
  await expect(panel.getByRole("link", { name: /What this problem means/ })).toHaveAttribute("href", "/problems/invalid-input/");
  await expect(page.locator("#calculator").getByRole("status")).toContainText("The run failed");
  await expect(page.locator("#calculator").getByText(`too high ${markup}`).first()).toBeVisible();
  expect(watch.violations).toEqual([]);
});

test("a problem that points to local mode gives the command, and a 429 when to retry", async ({ page }) => {
  await openCalculator(page, DURATION);
  for (const [status, slug, retry] of [
    [413, "input-too-large", null],
    [429, "too-many-requests", "7"],
  ] as const) {
    await page.unroute("**/v1/models/fixed_income.duration/run");
    await page.route("**/v1/models/fixed_income.duration/run", (route) =>
      route.fulfill({
        status,
        contentType: "application/problem+json",
        headers: retry ? { "Retry-After": retry } : {},
        body: JSON.stringify({ type: `https://pyeconomics.dev/problems/${slug}`, title: slug, status, detail: "x" }),
      }),
    );
    await page.locator("#calculator").getByRole("button", { name: "Run", exact: true }).click();
    const panel = page.locator(`[data-problem=${slug}]`);
    await expect(panel).toBeVisible();
    if (slug === "input-too-large") {
      await expect(panel.getByText("pyeconomics models run fixed_income.duration --inputs FILE")).toBeVisible();
    } else {
      await expect(panel.getByText("try again in 7 seconds")).toBeVisible();
    }
  }
});

// The 2026-11-23 report: production's Solow page, open after its Access
// session ran out, said "the run was not sent". Access redirects a run to its
// sign-in on another origin; the run follows no redirect, so it asks nothing
// of that origin, raises no policy violation, and says what to do.
test("a run redirected to a sign-in, or refused by the network, says so in words", async ({ page, network, watch }) => {
  const route = "**/v1/models/fixed_income.duration/run";
  const calculator = page.locator("#calculator");
  await openCalculator(page, DURATION);
  await page.route(route, (request) =>
    request.fulfill({ status: 302, headers: { Location: "https://sign-in.example/cdn-cgi/access/login/x" } }),
  );
  await calculator.getByRole("button", { name: "Run", exact: true }).click();
  await expect(calculator.getByText(`The run could not reach the server: ${REDIRECTED}`)).toBeVisible();
  await expect(calculator.getByRole("status")).toHaveText("The run could not reach the server.");
  expect(network.requests.filter((request) => new URL(request.url).host === "sign-in.example")).toEqual([]);
  expect(watch.violations).toEqual([]);

  await page.unroute(route);
  await page.route(route, (request) => request.abort("failed"));
  await calculator.getByRole("button", { name: "Run", exact: true }).click();
  await expect(calculator.getByText(/^The run could not reach the server: the browser could not connect \(.+\)\. Check the connection, then try again\.$/)).toBeVisible();
});

test("a bound model whose data the hosted site cannot serve says which fields, and offers the alternatives", async ({ page, api }) => {
  await openCalculator(page, "/models/equity/cape/");
  await page.getByLabel(/^Live data/).check();
  const note = page.locator("[data-live=unserved]");
  await expect(note).toBeVisible();
  await expect(note).toContainText("price");
  await expect(note).toContainText("My own values");
  await expect(note).toContainText("pyeconomics models run equity.cape --profile default");
  // Finding 26: a visitor's own numbers run here, and the choice says where the live data does.
  await expect(page.getByRole("radio", { name: /^Live data: on your own computer only/ })).toBeChecked();
  await run(page);
  // Unservable data is never asked for: the run sends the form's own values.
  expect(api.requests[0]?.url).toBe("/v1/models/equity.cape/run");
});

test("the snippets name the public endpoint and the form's own inputs", async ({ page }) => {
  await openCalculator(page, DURATION);
  // The snippets are in view beside the form, one at a time, chosen from a row of buttons.
  const code = page.locator("#calculator [data-snippets]");
  await expect(code.locator("[data-snippet=python] pre")).toBeVisible();
  const text = async (kind: string) => {
    await code.locator(`[data-snippet-tab=${kind}]`).click();
    await expect(code.locator(`[data-snippet-tab=${kind}]`)).toHaveAttribute("aria-pressed", "true");
    return (await code.locator(`[data-snippet=${kind}] pre`).textContent()) ?? "";
  };
  expect(await text("python")).toContain('pyeconomics.run("fixed_income.duration", inputs)');
  expect(await text("cli")).toContain("pyeconomics models run fixed_income.duration --inputs - <<'JSON'");
  expect(await text("curl")).toContain("https://pyeconomics.dev/v1/models/fixed_income.duration/run");
  const mcp = JSON.parse(await text("mcp")) as { name: string; arguments: { model_id: string } };
  expect(mcp).toMatchObject({ name: "run_model", arguments: { model_id: "fixed_income.duration" } });
  for (const kind of ["python", "cli", "curl", "mcp"]) {
    expect(await text(kind)).not.toMatch(/cookie|cf-access|authorization|127\.0\.0\.1/i);
  }
});

test("no input reaches storage or the URL", async ({ page, api }) => {
  await openCalculator(page, DURATION);
  await run(page);
  expect(api.requests).toHaveLength(1);
  expect(page.url()).toMatch(/\/models\/fixed-income\/duration\/$/);
  const stored = await page.evaluate(() => ({
    local: Object.keys(localStorage).length,
    session: Object.keys(sessionStorage).length,
    cookies: document.cookie,
  }));
  expect(stored).toEqual({ local: 0, session: 0, cookies: "" });
});

// Phase 5 Step 18's round 1. The class, not the instance: a result must be
// readable on a phone with no sideways scroll, whatever the model's outputs.
for (const path of ["/models/performance/risk-adjusted/", "/models/fixed-income/bond-pricing/", "/models/macro/policy-rule/"]) {
  test(`a result on ${path} fits a phone: every value and unit, with no sideways scroll`, async ({ page, api }) => {
    // At 320 too, which is a desktop window at 400% zoom (Phase 7 Step 5): the widest first, then narrowed.
    await page.setViewportSize({ width: 390, height: 844 });
    await openCalculator(page, path);
    await run(page);
    for (const width of [390, 320]) {
      await page.setViewportSize({ width, height: 844 });
      const outputs = page.locator("#calculator [data-outputs]");
      await expect(outputs).toBeVisible();
      const fit = await outputs.evaluate((table) => {
        const within = (element: Element) => element.getBoundingClientRect().right <= window.innerWidth + 0.5;
        const scrollers = [...document.querySelectorAll("#calculator [data-outcome] *")].filter((element) => {
          const style = getComputedStyle(element);
          return ["auto", "scroll"].includes(style.overflowX) && element.scrollWidth > element.clientWidth + 1 && element.tagName !== "PRE";
        });
        return {
          table: within(table),
          cells: [...table.querySelectorAll("th, td")].every(within),
          units: [...table.querySelectorAll("[data-unit]")].every(within),
          scrollers: scrollers.map((element) => element.tagName.toLowerCase()),
          page: document.documentElement.scrollWidth <= document.documentElement.clientWidth,
        };
      });
      expect(fit, String(width)).toEqual({ table: true, cells: true, units: true, scrollers: [], page: true });
    }
    expect(api.requests).toHaveLength(1);
  });
}

test("the form asks first for what a run needs, names its options, and keeps optional inputs in a disclosure", async ({ page }) => {
  await openCalculator(page, "/models/fixed-income/bond-pricing/");
  const form = page.locator("#calculator form");
  // The fields a run cannot do without come first, in the model's own order.
  const labels = await form.locator("[data-fields] label").allTextContents();
  expect(labels.map((label) => label.replace("*", "").trim()).slice(0, 4)).toEqual([
    "Settlement",
    "Maturity",
    "Coupon rate",
    "Yield to maturity",
  ]);
  // An option reads as words, with its id beside a name that does not spell it.
  await expect(form.getByLabel("Day count").locator("option").first()).toHaveText("Actual/Actual ICMA (act_act_icma)");
  await expect(form.getByLabel("Frequency").locator("option").first()).toHaveText("Annual");
  // An example is named in words, and its note sits under the picker. The first is a bond a reader
  // recognises (issue #351), and its note gives the answer and what the price is per.
  const picker = page.locator("#calculator").getByLabel("Start from an example");
  await expect(picker.locator("option").first()).toHaveText("Five year annual");
  await expect(page.locator("#calculator [data-example-note]")).toContainText("95.6705 per 100 of face value");
  await expect(form.getByLabel("Frequency").locator("option:checked")).toHaveText("Annual");
  // A field that may be left out waits in a disclosure that names it.
  const optional = form.locator("[data-optional-fields]");
  await expect(optional.locator("summary")).toContainText("1 optional input");
  await expect(optional.locator("summary")).toContainText("Issue date");
  expect(await optional.evaluate((details) => (details as HTMLDetailsElement).open)).toBe(false);
  await optional.locator("summary").click();
  expect(await optional.evaluate((details) => (details as HTMLDetailsElement).open)).toBe(true);
  await expect(optional.getByRole("combobox").first()).toBeVisible();
  await expect(optional.getByRole("combobox").first().locator("option")).toHaveText(["Enter a value", "Leave it out"]);
});

test("an error about two inputs together marks both, in plain words, once", async ({ page, api, watch }) => {
  await openCalculator(page, "/models/fixed-income/bond-pricing/");
  const form = page.locator("#calculator form");
  await form.getByLabel(/^Settlement/).fill("2031-01-01");
  await form.getByLabel(/^Maturity/).fill("2026-01-01");
  await page.locator("#calculator").getByRole("button", { name: "Run", exact: true }).click();
  const problem = page.locator("#calculator [data-problem=invalid-input]");
  await expect(problem).toBeVisible();
  // Once, in a reader's words: no calculation name, no "Value error".
  await expect(problem.locator("li")).toHaveText(["Settlement must be before maturity"]);
  await expect(problem).not.toContainText("Value error");
  await expect(problem).not.toContainText("price_from_yield");
  // Both fields the message names carry it, each under its own input.
  await expect(form.locator("[data-fields]").getByText("Settlement must be before maturity", { exact: true })).toHaveCount(2);
  for (const label of [/^Settlement/, /^Maturity/]) {
    const described = (await form.getByLabel(label).getAttribute("aria-describedby")) ?? "";
    const error = described.split(" ").find((id) => id.endsWith("__error")) ?? "";
    await expect(form.locator(`[id="${error}"]`)).toHaveText("Settlement must be before maturity");
  }
  expect(api.requests).toHaveLength(1);
  expect(watch.violations).toEqual([]);
});

test("a run says it finished, shows the manifest's hashes, and names the model's two MCP tools", async ({ page, api }) => {
  await openCalculator(page, "/models/performance/risk-adjusted/");
  await run(page);
  const result = page.locator("#calculator [data-outcome=result]");
  await expect(result.locator("[data-run-summary]")).toHaveText("The run finished: 16 outputs, no warnings.");
  // Round 3: the line under the form gives the same count as the result's summary
  // (it said one more, counting a family's calculation), and a result of more
  // than eight outputs lists them without their descriptions until asked.
  await expect(page.locator("#calculator p[role=status]").filter({ hasText: "Done." })).toHaveText(
    "Done. The result has 16 outputs and 0 warnings.",
  );
  const outputs = result.locator("[data-outputs]");
  await expect(outputs.locator("tbody tr")).toHaveCount(16);
  await expect(outputs).not.toContainText("Mean excess return over its standard deviation");
  await result.locator("[data-describe] input").check();
  await expect(outputs).toContainText("Mean excess return over its standard deviation");
  // The package's install line is beside the Python snippet.
  await expect(page.locator("#calculator [data-install-note]")).toContainText("pip install");
  // The hashes are in view beside the result, not behind a disclosure (round 2).
  const manifest = result.locator("[data-manifest]");
  await expect(manifest).toContainText("Inputs SHA-256");
  await expect(manifest.locator("dd").filter({ hasText: /^[0-9a-f]{64}$/ })).toHaveCount(2);
  const code = page.locator("#calculator [data-snippets]");
  // Round 2: the run as code is one click from the Run button, its copy control
  // is above the code (under a tall snippet it was out of sight), and a year of
  // returns fills a few lines, not a dozen.
  await expect(page.locator("#calculator [data-code-link]")).toHaveAttribute("href", "#calculator-code");
  const copy = await code.getByRole("button", { name: "Copy Python" }).boundingBox();
  const box = await code.locator("pre").boundingBox();
  expect((copy?.y ?? 0) + (copy?.height ?? 0)).toBeLessThanOrEqual(box?.y ?? 0);
  const python = (await code.locator("pre").textContent()) ?? "";
  expect(python.split(/\n/).length).toBeLessThan(30);
  await code.locator("[data-snippet-tab=mcp]").click();
  await expect(code.locator("[data-mcp-note]")).toContainText("run_model");
  await expect(code.locator("[data-mcp-note]")).toContainText("performance_risk_adjusted");
  await expect(code.locator("[data-mcp-note]").getByRole("link", { name: "How to connect an assistant" })).toHaveAttribute("href", "/assistants/");
  expect(api.requests).toHaveLength(1);
});

// The confirmation round on staging (Phase 5 Step 18): a select is as wide as
// its longest option, and once an option read "Default (United States data):
// your own computer only" the profile picker pushed a phone's page to 504
// pixels. No check chose live data on a phone. Where a profile runs is now its
// group's name, and the page keeps its width whichever profile is chosen.
for (const [path, groups] of [
  ["/models/equity/cape/", ["On your own computer only"]],
  ["/models/macro/policy-rule/", ["Runs on this site", "On your own computer only"]],
] as const) {
  test(`choosing live data on ${path} keeps a phone's page in its width, whichever profile`, async ({ page, api }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await openCalculator(page, path);
    const section = page.locator("#calculator");
    await section.getByRole("radio", { name: /Live data/ }).check();
    const picker = section.locator("fieldset select");
    await expect(picker).toBeVisible();
    expect(await picker.locator("optgroup").evaluateAll((found) => found.map((group) => (group as HTMLOptGroupElement).label))).toEqual([
      ...groups,
    ]);
    const options = await picker
      .locator("option")
      .evaluateAll((found) => found.map((option) => ({ value: (option as HTMLOptionElement).value, text: option.textContent ?? "" })));
    expect(options.length).toBeGreaterThan(0);
    for (const option of options) {
      // An option is its profile's name: nothing about where it runs.
      expect(option.text, option.value).not.toMatch(/computer|this site/);
      await picker.selectOption(option.value);
      const widths = await page.evaluate(() => [document.documentElement.scrollWidth, document.documentElement.clientWidth]);
      expect(widths[0], `${path} ${option.value}`).toBeLessThanOrEqual(widths[1] ?? 0);
      const box = await picker.boundingBox();
      expect((box?.x ?? 0) + (box?.width ?? 0), `${path} ${option.value}`).toBeLessThanOrEqual(390);
    }
    // Choosing asks the server's mode and runs nothing.
    expect(api.requests).toEqual([]);
  });
}

// Phase 7 Step 5 (the website review's findings 19 and 20; ADR-0015 decision 5).
// After an edit the earlier answer stood as it was, with every download on; an
// invalid input left it too; and an answer that came late was shown beside
// inputs it was not for.
const ANNUITY = "/models/foundations/time-value/";
const ANNUITY_RUN = "**/v1/models/foundations.time_value/run*";
const DOWNLOADS = ["JSON", "CSV", "XLSX", "Parquet", "Arrow", "Reproducibility bundle", "Copy JSON", "Copy the manifest's facts"];

/** The controls that hand a result over, each on or off. */
async function expectExports(page: Page, state: "on" | "off"): Promise<void> {
  for (const name of DOWNLOADS) {
    const control = page.locator("#calculator [data-outcome]").getByRole("button", { name, exact: true });
    if (state === "on") await expect(control, name).toBeEnabled();
    else await expect(control, name).toBeDisabled();
  }
}

/** Press a download and read the file it saves. */
async function saved(page: Page, name: string): Promise<Buffer> {
  const download = page.waitForEvent("download");
  await page.locator("#calculator").getByRole("button", { name, exact: true }).click();
  return readFileSync((await (await download).path()) ?? "");
}

/** The outputs table as it reads: each output's id, with the text of its value. */
async function table(page: Page): Promise<Record<string, string>> {
  const rows = await page
    .locator("#calculator [data-outputs] [data-output]")
    .evaluateAll((found) => found.map((row) => [row.getAttribute("data-output") ?? "", row.querySelector("td > span")?.textContent ?? ""]));
  return Object.fromEntries(rows) as Record<string, string>;
}

/** A CSV download's one row: the comment lines aside, each column by its name. */
function csvRow(text: string): Map<string, string> {
  const lines = text.split(/\r?\n/).filter((line) => line !== "" && !line.startsWith("#"));
  expect(lines).toHaveLength(2);
  const cells = (line: string) => [...line.matchAll(/(?:^|,)(?:"((?:[^"]|"")*)"|([^,]*))/g)].map((cell) => (cell[1] ?? cell[2] ?? "").replaceAll('""', '"'));
  const values = cells(lines[1] ?? "");
  return new Map(cells(lines[0] ?? "").map((name, at) => [name, values.at(at) ?? ""]));
}

/** That the JSON and CSV files hold the answer the page shows, and that the JSON is the API's own bytes. */
async function expectFilesMatch(page: Page, answer: Buffer): Promise<void> {
  const shown = await table(page);
  expect(Object.keys(shown).length).toBeGreaterThan(0);
  const json = await saved(page, "JSON");
  expect(json.equals(answer)).toBe(true);
  const document = JSON.parse(json.toString("utf8")) as { outputs: Record<string, unknown>; manifest: { result_sha256: string } };
  const outputs = new Map(Object.entries(document.outputs));
  await expect(page.locator("#calculator [data-manifest]")).toContainText(document.manifest.result_sha256);
  const csv = csvRow((await saved(page, "CSV")).toString("utf8"));
  expect(csv.get("result_sha256")).toBe(document.manifest.result_sha256);
  for (const [name, text] of Object.entries(shown)) {
    const value = outputs.get(name);
    // The table shows a value to ten digits, with a rate's percent after it; the files hold all of them.
    expect(text.startsWith(displayValue(value)), `${name}: ${text}`).toBe(true);
    if (typeof value === "number") expect(Number(csv.get(`outputs.${name}`)), name).toBe(value);
  }
}

test.describe("a result's lifecycle", () => {
  test("an edit marks the answer as the earlier inputs' at once, undoing it makes it current, and an invalid input replaces it", async ({
    page,
    api,
    watch,
  }) => {
    await openCalculator(page, ANNUITY);
    const section = page.locator("#calculator");
    const payment = section.getByLabel(/^Payment/);
    const status = section.locator("form + p[role=status]");
    await expect(payment).toHaveValue("500");
    await run(page);
    const answer = await table(page);
    const outcome = section.locator("[data-outcome]");
    await expect(outcome).toHaveAttribute("data-current", "true");
    await expectExports(page, "on");

    // 500 to 800: said beside the answer, beside Run and to assistive technology, with no press of anything.
    await payment.fill("800");
    await expect(outcome).toHaveAttribute("data-current", "false");
    await expect(section.getByRole("heading", { name: "Result for the earlier inputs" })).toBeVisible();
    await expect(section.locator("[data-stale]")).toContainText("The inputs have changed since this run");
    await expect(status).toHaveText(/^The inputs have changed since the last run\./);
    await expect(outcome).not.toContainText("The run finished");
    expect(await table(page)).toEqual(answer);
    await expectExports(page, "off");

    // The same request again: the answer is current, by comparison and not by a flag.
    await payment.fill("500");
    await expect(outcome).toHaveAttribute("data-current", "true");
    await expect(section.getByRole("heading", { name: "Result", exact: true })).toBeVisible();
    await expect(section.locator("[data-stale]")).toHaveCount(0);
    await expectExports(page, "on");

    // A payment the model refuses takes the answer's place: nothing beside it says that a run finished.
    await payment.fill("");
    await payment.pressSequentially("1e99");
    await section.getByRole("button", { name: "Run", exact: true }).click();
    await expect(section.getByRole("heading", { name: "The run was not sent" })).toBeVisible();
    await expect(section.locator("[data-refused] li")).toHaveCount(1);
    await expect(section.locator("[data-refused] li")).toContainText("Payment");
    await expect(section.locator("[data-outputs]")).toHaveCount(0);
    await expect(outcome).not.toContainText(/finished|Download/);
    await expect(status).toContainText("1 input needs fixing before the run");
    expect(api.requests).toHaveLength(1);

    // And a valid one runs again.
    await payment.fill("800");
    await run(page);
    await expect(outcome).toHaveAttribute("data-current", "true");
    expect(await table(page)).not.toEqual(answer);
    expect(JSON.parse(api.requests.at(-1)?.body ?? "{}")).toMatchObject({ payment: 800 });
    expect(watch.violations).toEqual([]);
    expect(watch.errors).toEqual([]);
  });

  test("axe finds no WCAG 2.2 AA violation beside a stale answer, a refused run or a cancelled one", async ({ page, api, watch }) => {
    const section = page.locator("#calculator");
    for (const colorScheme of ["light", "dark"] as const) {
      await page.emulateMedia({ colorScheme });
      await openCalculator(page, ANNUITY);
      await run(page);
      const payment = section.getByLabel(/^Payment/);
      const check = async (state: string) => {
        const results = await new AxeBuilder({ page }).include("#calculator").withTags(AXE_TAGS).analyze();
        expect(results.violations.map((v) => `${colorScheme} ${state} ${v.id}: ${v.help}`)).toEqual([]);
      };
      await payment.fill("800");
      await expect(section.locator("[data-stale]")).toBeVisible();
      await check("stale");
      await payment.fill("1e99");
      await section.getByRole("button", { name: "Run", exact: true }).click();
      await expect(section.locator("[data-refused]")).toBeVisible();
      await check("refused");
      // A run the test never answers, cancelled by an edit.
      await page.route(ANNUITY_RUN, () => undefined);
      await payment.fill("600");
      await section.getByRole("button", { name: "Run", exact: true }).click();
      await expect(section.getByRole("heading", { name: "Running the model…" })).toBeVisible();
      await payment.fill("700");
      await expect(section.getByRole("heading", { name: "Run cancelled" })).toBeVisible();
      await check("cancelled");
      await page.unroute(ANNUITY_RUN);
    }
    expect(api.requests).toHaveLength(2);
    expect(watch.violations).toEqual([]);
  });

  test("a run whose answer comes after an edit is cancelled, and its answer is never shown", async ({ page, api, watch }) => {
    await openCalculator(page, ANNUITY);
    const section = page.locator("#calculator");
    const payment = section.getByLabel(/^Payment/);
    // Registered after the api fixture's route, so it runs first: hold the first run until it is let go.
    const { promise: held, resolve: release } = Promise.withResolvers<undefined>();
    let sent = 0;
    await page.route(ANNUITY_RUN, async (route) => {
      sent += 1;
      if (sent === 1) await held;
      await route.fallback();
    });
    await section.getByRole("button", { name: "Run", exact: true }).click();
    await expect(section.getByRole("heading", { name: "Running the model…" })).toBeFocused();
    await payment.fill("800");
    await expect(section.getByRole("heading", { name: "Run cancelled" })).toBeVisible();
    await expect(section.locator("form + p[role=status]")).toContainText("The run was cancelled because an input changed");
    await expect(section.locator("[data-pending]")).toContainText("it has no answer");
    await expectExports(page, "off");
    // Typing goes on where it was: nothing took the focus from the field.
    await expect(payment).toBeFocused();

    // The second run answers; then the first one's answer is let go, and changes nothing.
    await run(page);
    const answer = await table(page);
    release(undefined);
    await page.waitForTimeout(700);
    expect(sent).toBe(2);
    expect(await table(page)).toEqual(answer);
    await expect(section.locator("[data-outcome]")).toHaveAttribute("data-current", "true");
    const direct = await page.request.post(`${API_ORIGIN}/v1/models/foundations.time_value/run`, {
      headers: { "Content-Type": "application/json" },
      data: api.requests.find((request) => (JSON.parse(request.body ?? "{}") as { payment?: number }).payment === 800)?.body ?? "",
    });
    const outputs = ((await direct.json()) as { outputs: Record<string, unknown> }).outputs;
    expect(answer.present_value).toBe(displayValue(outputs.present_value));
    expect(watch.violations).toEqual([]);
  });

  test("a file is the displayed run's, its JSON byte for byte, and one an edit overtakes is not saved", async ({ page, api, watch }) => {
    await openCalculator(page, ANNUITY);
    const section = page.locator("#calculator");
    const payment = section.getByLabel(/^Payment/);
    await payment.fill("800");
    const answered = page.waitForResponse(ANNUITY_RUN);
    await run(page);
    await expectFilesMatch(page, await (await answered).body());
    expect(api.requests.map((request) => request.body)).toEqual([api.requests[0]?.body, api.requests[0]?.body]);
    // The inputs came from the form, so no file reads anything again.
    await expect(section.locator("[data-reads-again]")).toHaveCount(0);

    // A file on its way when an input changes is not handed over as the current one.
    let downloads = 0;
    page.on("download", () => {
      downloads += 1;
    });
    await page.route(`${ANNUITY_RUN}format=csv`, async (route) => {
      await new Promise((resolve) => setTimeout(resolve, 600));
      await route.fallback();
    });
    const late = page.waitForResponse((response) => response.url().endsWith("format=csv"));
    await section.getByRole("button", { name: "CSV", exact: true }).click();
    await payment.fill("900");
    await late;
    await page.waitForTimeout(300);
    expect(downloads).toBe(0);
    await expect(section.locator("[data-stale]")).toBeVisible();
    expect(watch.violations).toEqual([]);
    expect(watch.errors).toEqual([]);
  });

  test("a change of data profile makes the answer stale, and each profile's files are its own", async ({ page, api, watch }) => {
    await openCalculator(page, "/models/macro/policy-rule/");
    const section = page.locator("#calculator");
    // The example that gives an output gap, which both profiles below fill: a profile that fills the gap another way
    // is refused beside a gap the form still holds (docs/design/phase07-findings.md, B6).
    await section.getByLabel("Start from an example").selectOption({ label: "Taylor 1999 on the output gap" });
    await section.getByRole("radio", { name: /^Live data/ }).check();
    const profile = section.getByLabel("Profile");
    const route = "**/v1/models/macro.policy_rule/run*";
    for (const id of ["us_output_gap", "ea"]) {
      await profile.selectOption(id);
      if (id === "ea") {
        // Finding 20: the CSV was asked for with the profile the form no longer named, with no word of it.
        await expect(section.locator("[data-outcome]")).toHaveAttribute("data-current", "false");
        await expectExports(page, "off");
      }
      const before = api.requests.length;
      const answered = page.waitForResponse(route);
      await run(page);
      await expectFilesMatch(page, await (await answered).body());
      expect(api.requests.slice(before).map((request) => request.url)).toEqual([
        `/v1/models/macro.policy_rule/run?profile=${id}`,
        `/v1/models/macro.policy_rule/run?profile=${id}&format=csv`,
      ]);
      // Live data: every file but the JSON reads its sources again, and the page says so.
      await expect(section.locator("[data-reads-again]")).toContainText("Every other file reads the live data again");
    }
    // Back to the form's own values: another request, so the answer is stale again.
    await section.getByRole("radio", { name: /^My own values/ }).check();
    await expect(section.locator("[data-outcome]")).toHaveAttribute("data-current", "false");
    expect(watch.violations).toEqual([]);
    expect(watch.errors).toEqual([]);
  });

  test("the code panel says that it follows the form, which a stale answer does not", async ({ page, api }) => {
    await openCalculator(page, ANNUITY);
    const section = page.locator("#calculator");
    await run(page);
    await section.getByLabel(/^Payment/).fill("800");
    await expect(section.locator("[data-code]")).toContainText("The code follows the form as it stands now, not the result above.");
    await expect(section.locator("[data-snippet=python] pre")).toContainText('"payment": 800');
    await expect(section.locator("[data-stale]")).toBeVisible();
    expect(api.requests).toHaveLength(1);
  });
});
