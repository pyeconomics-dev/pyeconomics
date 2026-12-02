// web/tests/e2e/access-origin.spec.ts
// The deployed-site suite holds Cloudflare Access's service token to the
// site's own origin (#407; tests/staging/support.ts). Two servers on loopback
// stand for the site and another origin (the analytics collector, the error
// tracker): a page on the site asks the other origin, and that origin
// receives nothing, while the site receives the headers. The API context the
// specs read the API with does the same. The header values here are made-up
// placeholders, never a token.
import { createServer, type IncomingHttpHeaders, type Server } from "node:http";
import type { AddressInfo } from "node:net";

import { expect, test } from "@playwright/test";

import { accessHeaders, guard, onOrigin } from "../staging/support.ts";

const HEADERS = { "CF-Access-Client-Id": "placeholder-id", "CF-Access-Client-Secret": "placeholder-value" };

interface Stand {
  origin: string;
  seen: { path: string; headers: IncomingHttpHeaders }[];
  server: Server;
}

async function stand(html: (other: string) => string, other = ""): Promise<Stand> {
  const seen: Stand["seen"] = [];
  const server = createServer((request, response) => {
    seen.push({ path: request.url ?? "", headers: request.headers });
    response.writeHead(200, { "Content-Type": "text/html; charset=utf-8", "Access-Control-Allow-Origin": "*" });
    response.end(html(other));
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address() as AddressInfo;
  return { origin: `http://127.0.0.1:${String(port)}`, seen, server };
}

async function close(...stands: Stand[]): Promise<void> {
  await Promise.all(stands.map((s) => new Promise((resolve) => s.server.close(resolve))));
}

test("a page's request to another origin is refused and carries no Access header there", async ({ page }) => {
  const elsewhere = await stand(() => "elsewhere");
  const site = await stand(
    (other) => `<!doctype html><title>site</title><p>site</p><script>window.other = ${JSON.stringify(other)};</script>`,
    elsewhere.origin,
  );
  try {
    const refused = await guard(page, site.origin, HEADERS);
    await page.goto(`${site.origin}/`);
    const outcome = await page.evaluate(async () => {
      const other = (window as unknown as { other: string }).other;
      try {
        await fetch(`${other}/beacon`, { method: "POST", body: "{}" });
        return "sent";
      } catch {
        return "refused";
      }
    });
    expect(outcome).toBe("refused");
    expect(refused).toEqual([elsewhere.origin]);
    expect(elsewhere.seen).toEqual([]);
    expect(site.seen.length).toBeGreaterThan(0);
    for (const { headers } of site.seen) {
      expect(headers["cf-access-client-id"]).toBe(HEADERS["CF-Access-Client-Id"]);
      expect(headers["cf-access-client-secret"]).toBe(HEADERS["CF-Access-Client-Secret"]);
    }
  } finally {
    await close(site, elsewhere);
  }
});

test("the suite's API context sends the headers to the site only and refuses any other origin", async ({ playwright }) => {
  const elsewhere = await stand(() => "elsewhere");
  const site = await stand(() => "{}");
  const context = await playwright.request.newContext({ baseURL: site.origin });
  try {
    const api = onOrigin(context, site.origin, HEADERS);
    expect((await api.get("/version.json")).status()).toBe(200);
    expect((await api.get(`${site.origin}/healthz`, { headers: { Accept: "application/json" } })).status()).toBe(200);
    expect(() => api.get(`${elsewhere.origin}/beacon`)).toThrow(/another origin/);
    expect(() => api.fetch({ url: () => elsewhere.origin } as never)).toThrow(/URL string/);
    expect(elsewhere.seen).toEqual([]);
    expect(site.seen.map((s) => s.path)).toEqual(["/version.json", "/healthz"]);
    for (const { headers } of site.seen) expect(headers["cf-access-client-id"]).toBe(HEADERS["CF-Access-Client-Id"]);
    expect(site.seen[1]?.headers.accept).toBe("application/json");
    expect(api.storageState).toBeInstanceOf(Function);
  } finally {
    await context.dispose();
    await close(site, elsewhere);
  }
});

test("the token is read from the environment, and its absence sends nothing", () => {
  expect(accessHeaders({})).toEqual({});
  expect(accessHeaders({ CF_ACCESS_CLIENT_ID: "placeholder-id" })).toEqual({});
  expect(accessHeaders({ CF_ACCESS_CLIENT_ID: "a", CF_ACCESS_CLIENT_SECRET: "b" })).toEqual({
    "CF-Access-Client-Id": "a",
    "CF-Access-Client-Secret": "b",
  });
});
