// web/tests/dogfood/tasks.spec.ts
// The scripted interaction states the evaluators read beside the page captures
// (docs/design/dogfooding.md section 5): a calculator before and after a run, a
// run with a chart, a family's second example, the form's error state, the
// explorer's chart, a search, the domains menu on a phone, and the notice of a
// model whose data the hosted site may not serve. Phase 7 Step 2 added the
// states of the visitor tasks its page types are built for: a search asked as a
// question, one assumption changed on the home page's worked answer and carried
// to the full calculator, an edit after a run and the way back from a bad one,
// a filtered list left and come back to, and a series the site charts beside
// one it gives a local command for. Phase 7 Step 5 added two short ones that
// staging captures after each deploy as well: an answer whose inputs have
// changed, and the list of series filtered to those the site charts. Each at a
// phone's and a desktop's width in both themes. Every state is saved before a step that fails, and the failure
// is recorded and then fails the test. A task says what it saw in its record's
// notes (whether a changed value was still there, what a count read): what the
// site did, never a verdict.
import { expect, test, type Locator, type Page } from "@playwright/test";

import { TASK_VIEWPORTS, THEMES } from "./pages.ts";
import { APP, choose, measure, personal, prepare, redact, settled, write, writeRecord } from "./support.ts";

type Shot = (name: string, target?: Locator) => Promise<void>;
type Note = (text: string) => void;

interface Task {
  id: string;
  path: string;
  label: string;
  /** Phone only (the domains menu is a desktop row). */
  phoneOnly?: boolean;
  /** Not in the local app, which serves every source and so shows no such notice. */
  hostedOnly?: boolean;
  /** Captured on staging after each deploy too, where the workflow runs `--grep capture`. */
  deployed?: boolean;
  run: (page: Page, shot: Shot, note: Note) => Promise<void>;
}

async function calculator(page: Page): Promise<Locator> {
  const section = page.locator("#calculator");
  await section.scrollIntoViewIfNeeded();
  await page.locator('[data-calculator][data-ready="true"]').waitFor({ timeout: 30_000 });
  return section;
}

async function runAndWait(section: Locator): Promise<void> {
  await section.getByRole("button", { name: "Run", exact: true }).click();
  await section
    .getByRole("heading", { name: /^(Result|The run failed)$/ })
    .waitFor({ timeout: 30_000 });
}

/** The form's first number field that holds a value: the one assumption a task changes. */
async function firstValue(section: Locator): Promise<Locator> {
  const fields = section.locator("form input[type='number']");
  for (let index = 0; index < (await fields.count()); index += 1) {
    if ((await fields.nth(index).inputValue()) !== "") return fields.nth(index);
  }
  return fields.first();
}

/** Another value the field takes: the next whole number, or half as much again. */
function another(value: string): string {
  const number = Number(value);
  if (value === "" || Number.isNaN(number)) return "1";
  return Number.isInteger(number) ? String(number + 1) : String(Number((number * 1.5).toPrecision(6)));
}

/** What the result section says of itself: its kind, its summary line and the controls that still answer. */
async function outcome(section: Locator): Promise<string> {
  const panel = section.locator("[data-outcome]");
  if ((await panel.count()) === 0) return "no result is shown";
  const kind = (await panel.getAttribute("data-outcome")) ?? "";
  const summary = panel.locator("[data-run-summary]");
  const line = (await summary.count()) > 0 ? (await summary.first().innerText()).replaceAll(/\s+/g, " ").slice(0, 160) : "";
  const live = await panel.locator("button:enabled, a[download]").count();
  return `the result section reads "${kind}"${line === "" ? "" : `, its summary "${line}"`}, with ${String(live)} controls that answer`;
}

const TASKS: readonly Task[] = [
  {
    id: "calculator-run",
    path: "/models/performance/risk-adjusted/",
    label: "A calculator before and after a run",
    run: async (page, shot) => {
      const section = await calculator(page);
      await shot("before");
      await runAndWait(section);
      await shot("after", section.locator("[data-outcome]"));
    },
  },
  {
    id: "chart-run",
    path: "/models/econometrics/ols/",
    label: "A run that draws a chart",
    run: async (page, shot) => {
      const section = await calculator(page);
      await runAndWait(section);
      await section.locator("figure [role='img'] .main-svg").first().waitFor({ timeout: 30_000 });
      await shot("after", section.locator("figure").first());
    },
  },
  {
    id: "family-example",
    path: "/models/fixed-income/duration/",
    label: "A family's example of another calculation",
    run: async (page, shot) => {
      const section = await calculator(page);
      const picker = section.getByLabel("Start from an example");
      // The third: the first two are the same calculation since issue #351 gave the model a five-year bond first.
      if ((await picker.count()) > 0) await choose(page, picker, { index: 2 });
      await shot("second-example");
    },
  },
  {
    id: "form-error",
    path: "/models/corporate/leverage/",
    label: "The form's error state",
    run: async (page, shot) => {
      const section = await calculator(page);
      await section.locator("form input[type='number']").first().fill("");
      await section.getByRole("button", { name: "Run", exact: true }).click();
      await page.waitForTimeout(500);
      await shot("error");
    },
  },
  {
    id: "explorer",
    path: "/data/us/unemployment/rate/",
    label: "The data explorer's chart",
    run: async (page, shot) => {
      const explorer = page.locator("[data-hydrated]").first();
      await explorer.scrollIntoViewIfNeeded();
      await page.locator('[data-hydrated="true"]').first().waitFor({ timeout: 30_000 });
      await shot("before", explorer);
      await explorer.getByRole("button", { name: "Draw the chart" }).click();
      await explorer.locator("[role='img'] .main-svg").first().waitFor({ timeout: 30_000 });
      await shot("after", explorer);
    },
  },
  {
    id: "search",
    path: "/search/?q=sharpe",
    label: "A search for 'sharpe'",
    run: async (page, shot) => {
      await page.getByRole("main").getByRole("link").first().waitFor({ timeout: 30_000 });
      await page.waitForTimeout(500);
      await shot("results");
    },
  },
  {
    id: "domains-menu",
    path: "/",
    label: "The domains menu on a phone",
    phoneOnly: true,
    run: async (page, shot) => {
      // The menu's button: a popover's since Phase 7 Step 7, a disclosure's summary on a copy released before it.
      await page.locator("[data-menu-toggle], [data-domains-menu] summary").first().click();
      await shot("open");
    },
  },
  {
    id: "library-only",
    path: "/models/equity/cape/",
    label: "A model whose data the hosted site may not serve",
    hostedOnly: true,
    run: async (page, shot) => {
      const section = await calculator(page);
      await shot("notice", page.locator("[data-library-only]"));
      const live = section.getByRole("radio", { name: /Live data/ });
      if ((await live.count()) > 0 && (await live.isEnabled())) {
        await live.check();
        await shot("live-chosen", section.locator("[data-live]"));
      }
    },
  },
  {
    id: "question",
    path: "/search/?q=how+much+does+a+bond%27s+price+change+when+yields+rise",
    label: "A model looked for with a question",
    run: async (page, shot, note) => {
      const status = page.locator("[data-search-status]");
      const asked = async (name: string) => {
        await expect(status).not.toHaveText(/^(Type to search|Searching)/, { timeout: 30_000 });
        await page.waitForTimeout(500);
        note(`${name}: ${redact((await status.innerText()).trim())}`);
        const first = page.locator("[data-search-results] a").first();
        note(`${name}, first result: ${(await first.count()) > 0 ? redact((await first.innerText()).trim()).slice(0, 120) : "none"}`);
        await shot(name);
      };
      await asked("question");
      // The same question in a searcher's words.
      await page.locator("#search-query").fill("bond price yield");
      await expect(status).toHaveText(/bond price yield/, { timeout: 30_000 });
      await asked("keywords");
    },
  },
  {
    id: "worked-answer",
    path: "/",
    label: "One assumption changed on the home page's worked answer, then the full calculator",
    run: async (page, shot, note) => {
      const card = page.locator(".try-calculator");
      await card.scrollIntoViewIfNeeded();
      await page.locator('[data-calculator][data-ready="true"]').waitFor({ timeout: 30_000 });
      await shot("example");
      const field = await firstValue(card);
      const label = redact((await field.evaluate((input) => (input as HTMLInputElement).labels?.[0]?.innerText ?? "")).trim());
      const before = await field.inputValue();
      const changed = another(before);
      await field.fill(changed);
      note(`changed "${label}" from ${before} to ${changed}`);
      await shot("changed");
      await runAndWait(card);
      note(`after the run: ${await outcome(card)}`);
      // The answer alone: the card with its form is longer than a picture an agent can read.
      await shot("answer", card.locator("[data-outcome]"));
      const full = page.locator(".try-intro a").filter({ hasText: /page/i }).first();
      note(`the way to the full calculator: the link "${redact((await full.innerText()).trim())}"`);
      await full.click();
      await page.waitForLoadState("load");
      const section = await calculator(page);
      const carried = await (await firstValue(section)).inputValue();
      const address = new URL(page.url());
      note(`the full calculator opened at ${address.pathname}${address.search === "" ? "" : " with a query"}${address.hash}`);
      note(`its first value reads ${carried}: the change ${carried === changed ? "came with the visitor" : "did not come with the visitor"}`);
      await shot("full-calculator");
    },
  },
  {
    id: "edit-after-run",
    path: "/models/performance/risk-adjusted/",
    label: "An edit after a run, a value the model refuses, and the way back",
    run: async (page, shot, note) => {
      const section = await calculator(page);
      await runAndWait(section);
      note(`after the first run: ${await outcome(section)}`);
      await shot("ran", section.locator("[data-outcome]"));
      const field = await firstValue(section);
      const before = await field.inputValue();
      const changed = another(before);
      await field.fill(changed);
      await page.waitForTimeout(500);
      note(`after changing the first value from ${before} to ${changed} without running: ${await outcome(section)}`);
      await shot("edited");
      await field.fill("");
      await section.getByRole("button", { name: "Run", exact: true }).click();
      await page.waitForTimeout(800);
      const alerts = await section.locator("[role='alert'], [aria-invalid='true']").count();
      note(`after emptying it and pressing Run: ${String(alerts)} fields or messages marked as errors; ${await outcome(section)}`);
      await shot("refused");
      await field.fill(before);
      await runAndWait(section);
      note(`after restoring it and running again: ${await outcome(section)}`);
      await shot("recovered", section.locator("[data-outcome]"));
    },
  },
  {
    id: "stale-answer",
    path: "/models/foundations/time-value/",
    label: "A monthly payment changed after a run, and an impossible one",
    deployed: true,
    run: async (page, shot, note) => {
      const section = await calculator(page);
      await runAndWait(section);
      const panel = section.locator("[data-outcome]");
      await section.locator('[data-outcome="result"][data-current="true"]').waitFor({ timeout: 30_000 });
      note(`after the first run: ${await outcome(section)}`);
      const payment = section.getByLabel(/^Payment/);
      const before = await payment.inputValue();
      await payment.fill("800");
      await section.locator('[data-outcome][data-current="false"]').waitFor({ timeout: 5_000 });
      note(`after changing the payment from ${before} to 800 without running: "${(await section.locator("[data-stale]").innerText()).replaceAll(/\s+/g, " ")}"; ${await outcome(section)}`);
      await shot("form");
      await shot("stale", panel);
      await payment.fill("1e99");
      await section.getByRole("button", { name: "Run", exact: true }).click();
      await section.locator("[data-refused]").waitFor({ timeout: 5_000 });
      note(`after an impossible payment and Run: ${await outcome(section)}`);
      await shot("refused", panel);
    },
  },
  {
    id: "charted-series",
    path: "/data/",
    label: "The list of series filtered to those the site charts",
    deployed: true,
    run: async (page, shot, note) => {
      await page.locator('[data-concept-search][data-ready="true"]').waitFor({ timeout: 30_000 });
      const cards = page.locator("[data-concept]");
      const all = await cards.count();
      await page.getByLabel("Only the series this site charts").check();
      await expect.poll(() => cards.count()).toBeLessThan(all);
      const places = await page.locator("[data-concept] [data-where]").evaluateAll((every) => every.map((card) => card.getAttribute("data-where") ?? ""));
      const said = (await page.locator("[data-catalog-counts]").innerText()).replaceAll(/\s+/g, " ");
      note(`${String(all)} series, ${String(places.length)} with the filter on, ${String(places.filter((where) => where !== "here").length)} of them not charted here; the page says "${said}"`);
      await shot("filtered");
      expect(places.filter((where) => where !== "here")).toEqual([]);
    },
  },
  {
    id: "filters-and-back",
    path: "/models/",
    label: "One model found with filters, opened, and the list come back to",
    run: async (page, shot, note) => {
      const filters = page.locator('[data-model-filters][data-ready="true"]');
      await filters.waitFor({ timeout: 30_000 });
      const count = page.locator("[data-filter-count]");
      const list = page.locator("[data-model-list]");
      note(`unfiltered: ${String(await count.getAttribute("data-filter-count"))} models`);
      const domain = page.locator("#filter-domain");
      const options = await domain.locator("option").evaluateAll((all) => all.map((option) => (option as HTMLOptionElement).value));
      const chosen = options.find((value) => value === "fixed-income") ?? options.find((value) => value !== "") ?? "";
      await choose(page, domain, chosen);
      await page.waitForTimeout(400);
      const filtered = String(await count.getAttribute("data-filter-count"));
      const address = new URL(page.url());
      note(`filtered to "${chosen}": ${filtered} models, the address's query ${address.search === "" ? "empty" : address.search}`);
      await shot("filtered");
      const entry = list.locator("li a").first();
      const top = Math.round((await entry.boundingBox())?.y ?? -1);
      note(`the first model's link is ${String(top)} pixels from the top of the window, the window ${String(page.viewportSize()?.height ?? 0)} high`);
      await entry.click();
      await page.waitForLoadState("load");
      await shot("entry");
      await page.goBack({ waitUntil: "load" });
      await filters.waitFor({ timeout: 30_000 });
      await page.waitForTimeout(400);
      const back = String(await count.getAttribute("data-filter-count"));
      note(`back on the list: ${back} models, the filter ${back === filtered ? "kept" : "lost"}, the domain box reading "${await domain.inputValue()}"`);
      await shot("back");
    },
  },
  {
    id: "chart-or-local",
    path: "/data/",
    label: "A series the site charts and one it gives a local command for",
    run: async (page, shot, note) => {
      await page.locator('[data-concept-search][data-ready="true"]').waitFor({ timeout: 30_000 });
      await page.locator("#concept-search").fill("consumer price index");
      await page.waitForTimeout(400);
      const cards = page.locator("[data-concept]");
      const said = await cards.evaluateAll((all) =>
        all.slice(0, 12).map((card) => `${card.getAttribute("data-concept") ?? ""}: ${(card.lastElementChild as HTMLElement | null)?.innerText ?? ""}`),
      );
      note(`the list for "consumer price index" (${String(await cards.count())} series): ${said.join("; ")}`);
      await shot("list");
      const explorer = async (name: string) => {
        const island = page.locator("[data-hydrated]").first();
        await island.scrollIntoViewIfNeeded();
        await page.locator('[data-hydrated="true"]').first().waitFor({ timeout: 30_000 });
        await page.waitForLoadState("networkidle", { timeout: 15_000 }).catch(() => undefined);
        await page.waitForTimeout(600);
        const drawn = await island.locator("[role='img'] .main-svg").count();
        const commands = await island.locator("pre, code").evaluateAll((all) => all.map((element) => (element as HTMLElement).innerText.trim()).filter((text) => /pyeconomics|pip |uvx /.test(text)).slice(0, 3));
        note(`${name}: ${drawn > 0 ? "a chart is drawn" : "no chart is drawn"}; commands offered: ${commands.length > 0 ? redact(commands.join(" | ")).slice(0, 300) : "none"}`);
        await shot(name, island);
      };
      await page.goto("/data/us/prices/cpi-long-run/", { waitUntil: "load" });
      await explorer("long-run");
      await page.goto("/data/us/prices/cpi/", { waitUntil: "load" });
      await explorer("charted");
    },
  },
  ...(APP
    ? [
        {
          id: "key-settings",
          path: "/settings/",
          label: "Local app key settings: store and delete a key",
          run: async (page: Page, shot: Shot) => {
            await page.locator('[data-key-settings][data-ready="ready"]').waitFor({ timeout: 30_000 });
            const fred = page.locator('[data-provider="fred"]');
            await shot("before", fred);
            await fred.locator('input[name="api_key"]').fill("dogfood-placeholder-0001");
            await fred.getByRole("button", { name: "Save to OS keyring" }).click();
            await fred.locator('[data-provider-status="set"]').waitFor({ timeout: 15_000 });
            await shot("saved", fred);
            await fred.getByRole("button", { name: /Delete from OS keyring/ }).click();
            await fred.locator('[data-provider-status="not-set"]').waitFor({ timeout: 15_000 });
            await shot("deleted", fred);
          },
        } satisfies Task,
      ]
    : []),
];

for (const task of TASKS.filter((entry) => !(APP && entry.hostedOnly))) {
  for (const viewport of TASK_VIEWPORTS.filter((size) => size.phone || !task.phoneOnly)) {
    for (const theme of THEMES) {
      test(`tasks ${task.id} ${viewport.name} ${theme}${task.deployed ? " (capture)" : ""}`, async ({ browser }) => {
        const context = await browser.newContext({
          viewport: { width: viewport.width, height: viewport.height },
          isMobile: viewport.phone,
          hasTouch: viewport.phone,
          deviceScaleFactor: 1,
          colorScheme: theme,
        });
        const page = await context.newPage();
        const watch = await prepare(page);
        const files: string[] = [];
        const notes: string[] = [];
        const shot: Shot = async (name, target) => {
          const stem = `tasks/${task.id}/${viewport.name}-${theme}-${name}.png`;
          // What a visitor sees once the page has stopped moving.
          await settled(page);
          const mask = personal(page);
          // A target's own box, or the window as the visitor sees it.
          files.push(write(stem, target ? await target.screenshot({ mask }) : await page.screenshot({ mask })));
        };
        const response = await page.goto(task.path, { waitUntil: "load" });
        let failure: unknown = null;
        try {
          await task.run(page, shot, (text) => notes.push(text));
        } catch (error) {
          failure = error;
          await shot("failed").catch(() => undefined);
          watch.errors.push(`task step failed: ${error instanceof Error ? error.message.split("\n")[0] ?? "" : String(error)}`);
        }
        writeRecord({
          kind: "task",
          id: task.id,
          path: task.path,
          label: task.label,
          viewport: viewport.name,
          theme,
          status: response?.status() ?? null,
          files,
          measures: await measure(page),
          violations: watch.violations,
          errors: watch.errors,
          notes,
        });
        await context.close();
        expect(failure).toBeNull();
      });
    }
  }
}
