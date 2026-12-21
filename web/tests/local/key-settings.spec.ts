// web/tests/local/key-settings.spec.ts
// Local app key settings end to end (Phase 6 Step 9; ADR-0014 decision 17):
// - `/settings/` loads every keyed provider from same-origin `GET /local/keys`
//   with `X-Pyeconomics-Local: 1`, stores a key in the OS keyring (`PUT`),
//   refuses invalid keys without quoting them and clears password inputs on
//   every response, and deletes keys (`DELETE`).
// - Network log proof: only same-origin requests leave the page, and a key
//   appears in no URL and in only its single `PUT /local/keys/{provider}` body.
// - Canary scan: neither a valid nor an invalid planted key reaches the DOM
//   after submit, `localStorage`, `sessionStorage`, cookies, URLs, response
//   bodies, or the server's log (`test-results/local-api.log`).
// - Accessibility: axe WCAG 2.2 AA passes in light and dark themes at desktop
//   and phone widths with zero horizontal overflow and zero CSP violations.
// - Cross-origin refusal: a page served on a second loopback port cannot read
//   or mutate `/local/keys` via `fetch`.
import { randomBytes } from "node:crypto";
import { readFileSync } from "node:fs";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { fileURLToPath } from "node:url";

import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";

import { LOCAL_LOG_PATH, LOCAL_PORT } from "../../playwright.local.config.ts";
import { expect, test, useColorScheme } from "../e2e/support.ts";

const AXE_TAGS = ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"];
const SERVER_LOG = fileURLToPath(new URL(`../../${LOCAL_LOG_PATH}`, import.meta.url));
const APP_ORIGIN = `http://127.0.0.1:${String(LOCAL_PORT)}`;

test.describe.configure({ mode: "serial" });

async function openSettings(page: Page): Promise<void> {
  await page.goto("/settings/");
  await expect(page.locator('[data-key-settings][data-ready="ready"]')).toBeVisible();
}

/** Collect every browser-side sink that must never hold a planted key. */
async function collectBrowserSinks(page: Page): Promise<Record<string, string>> {
  return page.evaluate(() => {
    const inputValues = Array.from(document.querySelectorAll("input"))
      .map((input) => `${input.name}:${input.value}`)
      .join("\n");
    const localItems = Object.entries(window.localStorage)
      .map(([k, v]) => `${k}=${v}`)
      .join("\n");
    const sessionItems = Object.entries(window.sessionStorage)
      .map(([k, v]) => `${k}=${v}`)
      .join("\n");
    return {
      dom: document.documentElement.outerHTML,
      inputs: inputValues,
      localStorage: localItems,
      sessionStorage: sessionItems,
      cookies: document.cookie,
      url: window.location.href,
    };
  });
}

/** Return the sink names containing any needle (never prints the needle). */
function leakedSinks(sinks: Readonly<Record<string, string>>, needles: readonly string[]): string[] {
  const variants = needles.flatMap((needle) => [needle, encodeURIComponent(needle)]);
  return Object.entries(sinks)
    .filter(([, text]) => variants.some((needle) => text.includes(needle)))
    .map(([name]) => name)
    .sort();
}

test("stores and deletes a key on /settings/ with same-origin-only traffic and zero canary leaks", async ({
  page,
  network,
  watch,
}) => {
  const validCanary = randomBytes(16).toString("hex");
  const invalidCanary = `bad ${randomBytes(12).toString("hex")}`;
  const responseBodies: string[] = [];

  page.on("response", (response) => {
    if (new URL(response.url()).pathname.startsWith("/local/keys")) {
      void response
        .text()
        .then((body) => {
          responseBodies.push(body);
        })
        .catch(() => undefined);
    }
  });

  await openSettings(page);

  // Read-only configuration card and navigation links.
  await expect(page.locator("header")).toContainText("Settings");
  await expect(page.locator("footer")).toContainText("Key settings");
  await expect(page.locator('[data-keyring-available="true"]')).toBeVisible();
  await expect(page.locator('[data-cache-licensed="false"]')).toBeVisible();
  await expect(page.locator('[data-track-usage="false"]')).toBeVisible();

  // BLS starts shadowed by its environment variable; FRED starts unset.
  const bls = page.locator('[data-provider="bls"]');
  await expect(bls.locator('[data-part-status="api_key"]')).toContainText("Environment variable");
  await expect(bls.locator("[data-shadowed]")).toBeVisible();

  const fred = page.locator('[data-provider="fred"]');
  await expect(fred.locator('[data-part-status="api_key"]')).toContainText("Not set");
  const fredInput = fred.locator('input[name="api_key"]');
  await expect(fredInput).toHaveAttribute("type", "password");
  await expect(fredInput).toHaveAttribute("autocomplete", "off");

  // 1. Store a valid key in the OS keyring and confirm the input clears.
  await fredInput.fill(validCanary);
  await fred.getByRole("button", { name: "Save to OS keyring" }).click();
  await expect(fred.locator('[data-provider-feedback="fred"]')).toContainText(/Saved FRED.*to your OS keyring\./);
  await expect(fred.locator('[data-part-status="api_key"]')).toContainText("OS keyring");
  await expect(fred.locator('[data-provider-status="set"]')).toBeVisible();
  await expect(fredInput).toHaveValue("");

  // Zero console errors or CSP violations on the normal flow.
  expect(watch.violations).toEqual([]);
  expect(watch.errors).toEqual([]);

  // 2. Submit an invalid key (contains a space): problem shown, input still cleared.
  await fredInput.fill(invalidCanary);
  await fred.getByRole("button", { name: "Save to OS keyring" }).click();
  await expect(fred.locator('[data-problem="invalid-input"]')).toBeVisible();
  await expect(fredInput).toHaveValue("");

  // 3. Delete the stored key and confirm status returns to Not set.
  await fred.getByRole("button", { name: /Delete from OS keyring/ }).click();
  await expect(fred.locator('[data-provider-feedback="fred"]')).toContainText(
    /Removed stored FRED.*from your OS keyring\./,
  );
  await expect(fred.locator('[data-part-status="api_key"]')).toContainText("Not set");

  // Network log proof: every request stayed on 127.0.0.1:8798.
  const offOrigin = network.requests.filter((req) => new URL(req.url).origin !== APP_ORIGIN).map((req) => req.url);
  expect(offOrigin).toEqual([]);

  // Valid canary appears in zero URLs and in exactly one PUT /local/keys/fred body.
  const validInUrls = network.requests
    .filter((req) => req.url.includes(validCanary) || req.url.includes(encodeURIComponent(validCanary)))
    .map((req) => req.url);
  expect(validInUrls).toEqual([]);
  const validInBodies = network.requests
    .filter((req) => req.body?.toString("utf8").includes(validCanary))
    .map((req) => `${req.method} ${new URL(req.url).pathname}`);
  expect(validInBodies).toEqual(["PUT /local/keys/fred"]);

  // Invalid canary appears in zero URLs and only in its single PUT body.
  const invalidInUrls = network.requests
    .filter((req) => req.url.includes(invalidCanary) || req.url.includes(encodeURIComponent(invalidCanary)))
    .map((req) => req.url);
  expect(invalidInUrls).toEqual([]);
  const invalidInBodies = network.requests
    .filter((req) => req.body?.toString("utf8").includes(invalidCanary))
    .map((req) => `${req.method} ${new URL(req.url).pathname}`);
  expect(invalidInBodies).toEqual(["PUT /local/keys/fred"]);

  // Canary scan across DOM, inputs, storage, cookies, URL, response bodies, and server log.
  const serverLog = readFileSync(SERVER_LOG, "utf8");
  expect(serverLog).toContain("GET /local/keys 200");
  expect(serverLog).toContain("PUT /local/keys/{provider} 204");
  expect(serverLog).toContain("PUT /local/keys/{provider} 422");
  expect(serverLog).toContain("DELETE /local/keys/{provider} 204");

  const sinks: Record<string, string> = {
    ...(await collectBrowserSinks(page)),
    responses: responseBodies.join("\n"),
    serverLog,
  };
  expect(leakedSinks(sinks, [validCanary, invalidCanary])).toEqual([]);
  expect(watch.violations).toEqual([]);
});

test("/settings/ passes axe WCAG 2.2 AA in light and dark themes at desktop and phone widths", async ({
  page,
  watch,
}) => {
  for (const viewport of [
    { width: 1440, height: 900 },
    { width: 390, height: 844 },
  ]) {
    await page.setViewportSize(viewport);
    await openSettings(page);
    for (const scheme of ["light", "dark"] as const) {
      await useColorScheme(page, scheme);
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
      );
      expect(overflow, `${String(viewport.width)}px ${scheme} horizontal overflow`).toBe(false);
      const audit = await new AxeBuilder({ page }).withTags(AXE_TAGS).analyze();
      expect(audit.violations, `${String(viewport.width)}px ${scheme}`).toEqual([]);
    }
  }
  expect(watch.violations).toEqual([]);
  expect(watch.errors).toEqual([]);
});

test("a page on another loopback port cannot read or write /local/keys", async ({ page }) => {
  const server = createServer((_req, res) => {
    res.writeHead(200, { "Content-Type": "text/html; charset=utf-8" });
    res.end("<!doctype html><title>Other local origin</title><h1>Other origin</h1>");
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address() as AddressInfo;
  const otherOrigin = `http://127.0.0.1:${String(port)}`;
  const attemptedKey = randomBytes(16).toString("hex");

  try {
    await page.goto(otherOrigin);
    const results = await page.evaluate(
      async ({ target, secret }) => {
        const probe = async (label: string, run: () => Promise<Response>) => {
          try {
            const response = await run();
            return { label, threw: false, type: response.type, status: response.status };
          } catch {
            return { label, threw: true, type: "error", status: 0 };
          }
        };
        return Promise.all([
          probe("get-with-header", () =>
            fetch(`${target}/local/keys`, { headers: { "X-Pyeconomics-Local": "1" } }),
          ),
          probe("put-with-header", () =>
            fetch(`${target}/local/keys/fred`, {
              method: "PUT",
              headers: { "Content-Type": "application/json", "X-Pyeconomics-Local": "1" },
              body: JSON.stringify({ parts: { api_key: secret } }),
            }),
          ),
          probe("delete-with-header", () =>
            fetch(`${target}/local/keys/fred`, {
              method: "DELETE",
              headers: { "X-Pyeconomics-Local": "1" },
            }),
          ),
          probe("simple-get", () => fetch(`${target}/local/keys`)),
        ]);
      },
      { target: APP_ORIGIN, secret: attemptedKey },
    );

    // Every cross-origin CORS fetch must fail in the browser (no CORS headers / 405 preflight).
    for (const outcome of results) {
      expect(outcome.threw, outcome.label).toBe(true);
    }

    // Confirm nothing was stored by checking `/settings/` on the real app origin.
    await openSettings(page);
    await expect(page.locator('[data-provider="fred"] [data-part-status="api_key"]')).toContainText("Not set");
  } finally {
    await new Promise<void>((resolve, reject) => server.close((err) => (err ? reject(err) : resolve())));
  }
});
