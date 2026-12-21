// web/tests/unit/key-settings.test.tsx
// Unit tests for the local app's `/settings/` client and static shell
// (Phase 6 Step 9; ADR-0014 decision 17): request headers, no-store/redirect
// options, JSON parsing, problem parsing, safe terms URLs, formatting helpers,
// and SSR rendering of KeySettings without password inputs or external scripts.
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";

import KeySettings from "@/components/settings/KeySettings";
import {
  LOCAL_HEADER,
  LOCAL_HEADER_VALUE,
  LOCAL_KEYS_PATH,
  cachePolicyLabel,
  deleteLocalKey,
  fetchLocalKeys,
  formatCounter,
  licenceLabel,
  parseLocalKeys,
  parseProblem,
  partLabel,
  planConfigSnippet,
  problemHelpHref,
  safeTermsUrl,
  shadowedByConfig,
  sourceLabel,
  storeLocalKey,
  type KeyedProvider,
  type LocalKeysDocument,
} from "@/lib/local-keys";
import { SETTINGS, sitePages } from "@/lib/pages";

const SAMPLE_DOC: LocalKeysDocument = {
  cache_licensed: false,
  track_usage: true,
  keyring_available: true,
  providers: [
    {
      id: "fred",
      name: "FRED",
      licence: "library-only",
      cache_policy: "forbidden",
      terms_url: "https://fred.stlouisfed.org/docs/api/terms_of_use.html",
      terms_checked: "2026-12-01",
      parts: [
        {
          name: "api_key",
          variable: "FRED_API_KEY",
          aliases: [],
          required: true,
          set: false,
          source: null,
        },
      ],
      plan: null,
      usage: null,
    },
    {
      id: "toy_byok",
      name: "Toy BYOK",
      licence: "byok",
      cache_policy: "allowed",
      terms_url: "https://example.org/terms",
      terms_checked: "2026-12-20",
      parts: [
        {
          name: "key_id",
          variable: "TOY_BYOK_KEY_ID",
          aliases: ["TOYVENDOR_KEY_ID"],
          required: true,
          set: true,
          source: "environment",
        },
        {
          name: "secret",
          variable: "TOY_BYOK_SECRET",
          aliases: [],
          required: true,
          set: false,
          source: null,
        },
      ],
      plan: {
        name: "pro",
        available: ["free", "pro"],
        storage: true,
        processing: true,
        models: true,
      },
      usage: {
        counted: true,
        opt_in_required: false,
        day: { used: 7, limit: 1000 },
        month: { used: 7, limit: null },
        symbols_month: { used: 2, limit: 50 },
      },
    },
  ],
};

describe("local-keys client helpers", () => {
  it("parses valid GET /local/keys documents and rejects malformed shapes", () => {
    expect(parseLocalKeys(SAMPLE_DOC)).toEqual(SAMPLE_DOC);
    expect(parseLocalKeys(null)).toBeNull();
    expect(parseLocalKeys({ ...SAMPLE_DOC, keyring_available: "yes" })).toBeNull();
    expect(parseLocalKeys({ ...SAMPLE_DOC, providers: [{ id: 1 }] })).toBeNull();
    expect(
      parseLocalKeys({
        ...SAMPLE_DOC,
        providers: [{ ...SAMPLE_DOC.providers[0], plan: { name: "bad" } }],
      }),
    ).toBeNull();
  });

  it("parses RFC 9457 problem bodies safely and handles non-JSON errors", () => {
    const parsed = parseProblem(
      501,
      JSON.stringify({
        type: "https://pyeconomics.dev/problems/missing-extra",
        title: "Missing extra",
        detail: 'install pyeconomics[keyring] with pip install "pyeconomics[keyring]"',
      }),
    );
    expect(parsed.slug).toBe("missing-extra");
    expect(problemHelpHref(parsed)).toBe("/problems/missing-extra/");
    expect(parsed.title).toBe("Missing extra");

    const plain = parseProblem(500, "not json");
    expect(plain.slug).toBeNull();
    expect(problemHelpHref(plain)).toBeNull();
    expect(plain.title).toContain("500");
  });

  it("accepts only https:// terms URLs", () => {
    expect(safeTermsUrl("https://fred.stlouisfed.org/terms")).toBe("https://fred.stlouisfed.org/terms");
    expect(safeTermsUrl("http://insecure.example/terms")).toBeNull();
    expect(safeTermsUrl("javascript:alert(1)")).toBeNull();
    expect(safeTermsUrl("not a url")).toBeNull();
  });

  it("formats sources, licences, cache policies, counters, parts, and plan snippets", () => {
    expect(sourceLabel(null, false)).toBe("Not set");
    expect(sourceLabel("keyring", true)).toBe("OS keyring");
    expect(sourceLabel("environment", true)).toBe("Environment variable");
    expect(sourceLabel("dotenv", true)).toBe(".env file");
    expect(licenceLabel("byok")).toBe("Bring your own key");
    expect(licenceLabel("premium-local")).toBe("Premium local");
    expect(cachePolicyLabel("forbidden")).toBe("Never cached (source terms)");
    expect(formatCounter({ used: 1200, limit: 5000 })).toBe("1,200 / 5,000");
    expect(formatCounter({ used: 7, limit: null })).toBe("7 (no plan limit)");
    const [fred, byok] = SAMPLE_DOC.providers as [KeyedProvider, KeyedProvider];
    const [fredPart] = fred.parts;
    const [byokPart] = byok.parts;
    expect(fredPart).toBeDefined();
    expect(byokPart).toBeDefined();
    if (fredPart && byokPart) {
      expect(partLabel(fredPart, 1)).toBe("API key");
      expect(partLabel(byokPart, 2)).toBe("Key id (key_id)");
    }
    expect(shadowedByConfig(fred)).toBe(false);
    expect(shadowedByConfig(byok)).toBe(true);
    expect(planConfigSnippet("toy_byok", "pro")).toContain('toy_byok = "pro"');
    expect(planConfigSnippet("toy_byok", "pro")).toContain("PYECONOMICS_PLAN_TOY_BYOK=pro");
  });

  it("sends same-origin GET/PUT/DELETE with X-Pyeconomics-Local: 1, no-store, and redirect: error", async () => {
    const calls: { url: string; init: RequestInit | undefined }[] = [];
    const fakeFetch: typeof fetch = async (input, init) => {
      const url = typeof input === "string" ? input : input instanceof URL ? input.toString() : input.url;
      calls.push({ url, init });
      if (init?.method === "GET") {
        return new Response(JSON.stringify(SAMPLE_DOC), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      return new Response(null, { status: 204 });
    };

    const listed = await fetchLocalKeys(fakeFetch);
    expect(listed.ok).toBe(true);
    if (listed.ok) expect(listed.data.providers).toHaveLength(2);

    const saved = await storeLocalKey("fred", { api_key: "secret-value-1234" }, fakeFetch);
    expect(saved).toEqual({ ok: true, data: null });

    const deleted = await deleteLocalKey("fred", fakeFetch);
    expect(deleted).toEqual({ ok: true, data: null });

    expect(calls.map((c) => `${c.init?.method ?? "GET"} ${c.url}`)).toEqual([
      `GET ${LOCAL_KEYS_PATH}`,
      `PUT ${LOCAL_KEYS_PATH}/fred`,
      `DELETE ${LOCAL_KEYS_PATH}/fred`,
    ]);
    for (const call of calls) {
      const headers = new Headers(call.init?.headers);
      expect(headers.get(LOCAL_HEADER)).toBe(LOCAL_HEADER_VALUE);
      expect(call.init?.cache).toBe("no-store");
      expect(call.init?.redirect).toBe("error");
    }
  });

  it("handles server problems and network failures without throwing", async () => {
    const failing: typeof fetch = async () =>
      new Response(
        JSON.stringify({
          type: "https://pyeconomics.dev/problems/invalid-input",
          title: "Invalid input",
          detail: "the key is too short",
        }),
        { status: 422, headers: { "Content-Type": "application/problem+json" } },
      );
    const putErr = await storeLocalKey("fred", { api_key: "short" }, failing);
    expect(putErr.ok).toBe(false);
    if (!putErr.ok) {
      expect(putErr.problem.status).toBe(422);
      expect(putErr.problem.slug).toBe("invalid-input");
    }

    const offline: typeof fetch = async () => {
      throw new TypeError("Failed to fetch");
    };
    const getErr = await fetchLocalKeys(offline);
    expect(getErr.ok).toBe(false);
    if (!getErr.ok) expect(getErr.problem.status).toBe(0);
  });
});

describe("sitePages and KeySettings SSR shell", () => {
  it("includes /settings/ in sitePages only for SITE_FLAVOUR=app", () => {
    expect(sitePages("local").some((p) => p.path === SETTINGS.path)).toBe(false);
    expect(sitePages("staging").some((p) => p.path === SETTINGS.path)).toBe(false);
    expect(sitePages("production").some((p) => p.path === SETTINGS.path)).toBe(false);
    expect(sitePages("app").some((p) => p.path === SETTINGS.path)).toBe(true);
  });

  it("renders a static loading shell excluded from Pagefind with no password field before hydration", () => {
    const html = renderToString(<KeySettings />);
    expect(html).toContain('data-key-settings=""');
    expect(html).toContain('data-ready="loading"');
    expect(html).toContain('data-pagefind-ignore="all"');
    expect(html).not.toContain('type="password"');
  });
});
