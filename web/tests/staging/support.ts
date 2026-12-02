// web/tests/staging/support.ts
// The deployed-site suite's fixtures: tests/e2e/support.ts's, plus two that
// hold Cloudflare Access's service token to the site's own origin (#407) and
// one that keeps every run out of the site's analytics.
//
// The token is read from CF_ACCESS_CLIENT_ID and CF_ACCESS_CLIENT_SECRET and
// is never printed. It is added per request, never through the config's
// extraHTTPHeaders, which Playwright sends to every origin a page reaches: a
// production build talks to the analytics collector and the error tracker,
// and neither may see it. `guard` routes every request a page makes, adds the
// headers to the site's own and refuses any other outright; `request` (the
// API context the specs read the API with) sends them only to the site's
// origin and throws on any other. A refused request fails the test.
//
// A production build carries the analytics tracker (Phase 5 Step 15), which
// sends nothing while localStorage holds "umami.disabled". Set before any page
// script runs, it keeps a deploy's checks out of the Gate G2 counts; if
// storage refuses the item, the tracker's request is refused by `guard` and
// the test fails, as it should.
import type { APIRequestContext, Page } from "@playwright/test";

import { expect, test as base } from "../e2e/support.ts";

/** Cloudflare Access's headers from the environment, or none. Never printed. */
export function accessHeaders(env: NodeJS.ProcessEnv = process.env): Record<string, string> {
  const id = env.CF_ACCESS_CLIENT_ID ?? "";
  const secret = env.CF_ACCESS_CLIENT_SECRET ?? "";
  return id && secret ? { "CF-Access-Client-Id": id, "CF-Access-Client-Secret": secret } : {};
}

/**
 * Route every request the page makes: a request to `origin` goes on with the
 * headers added, any other is aborted before it leaves the browser. Returns the
 * list the refused origins are added to.
 */
export async function guard(page: Page, origin: string, headers: Record<string, string>): Promise<string[]> {
  const refused: string[] = [];
  await page.route("**/*", async (route) => {
    const request = route.request();
    const where = new URL(request.url()).origin;
    if (where === origin) {
      await route.continue({ headers: { ...request.headers(), ...headers } });
    } else {
      refused.push(where);
      await route.abort("blockedbyclient");
    }
  });
  return refused;
}

const SENDS = new Set(["fetch", "get", "post", "put", "patch", "delete", "head"]);

/**
 * An API context that sends `headers` with each request to `origin` and
 * refuses a request to any other origin, or one not named by a URL string.
 */
export function onOrigin(context: APIRequestContext, origin: string, headers: Record<string, string>): APIRequestContext {
  return new Proxy(context, {
    get(target, property, receiver) {
      const value: unknown = Reflect.get(target, property, receiver);
      if (typeof value !== "function") return value;
      if (typeof property !== "string" || !SENDS.has(property)) return value.bind(target) as unknown;
      return (url: unknown, options: { headers?: Record<string, string> } = {}) => {
        if (typeof url !== "string") throw new Error("the deployed-site suite names each request by a URL string");
        const where = new URL(url, `${origin}/`).origin;
        if (where !== origin) throw new Error(`the deployed-site suite sends no request to another origin: ${where}`);
        return (value as (u: string, o: object) => unknown).call(target, url, {
          ...options,
          headers: { ...options.headers, ...headers },
        });
      };
    },
  });
}

export const test = base.extend<{ untracked: undefined; refused: string[] }>({
  refused: [
    async ({ page, baseURL }, use) => {
      const refused = await guard(page, new URL(baseURL ?? "").origin, accessHeaders());
      await use(refused);
      expect(refused, "requests to another origin were refused").toEqual([]);
    },
    { auto: true },
  ],
  request: async ({ playwright, baseURL }, use) => {
    const context = await playwright.request.newContext({ baseURL });
    await use(onOrigin(context, new URL(baseURL ?? "").origin, accessHeaders()));
    await context.dispose();
  },
  untracked: [
    async ({ page }, use) => {
      await page.addInitScript(() => {
        try {
          window.localStorage.setItem("umami.disabled", "1");
        } catch {
          // Storage refused: see above.
        }
      });
      await use(undefined);
    },
    { auto: true },
  ],
});

export { expect };
