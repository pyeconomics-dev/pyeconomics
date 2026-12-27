// web/tests/unit/run-request.test.ts
// The calculator's request builder (src/lib/run-request.ts): the route, the
// query (a profile and date for live data, a format for a download), the
// inputs' JSON with Content-Type application/json through the generated
// client, and the answer kept byte for byte, problems and all, with its
// download name and Retry-After.
import { describe, expect, it } from "vitest";

import { REDIRECTED, filenameOf, runBody, runModel, runPath, runQuery, unreached } from "@/lib/run-request";
import { requestText } from "@/lib/results";

/** A fetch that records the request and answers what it is given. */
function answering(body: BodyInit, init: ResponseInit = {}) {
  const seen: Request[] = [];
  const fetch = (async (input: RequestInfo | URL, init2?: RequestInit) => {
    seen.push(new Request(input, init2));
    return new Response(body, init);
  }) as typeof globalThis.fetch;
  return { fetch, seen };
}

describe("the request builder", () => {
  it("names a model's run route and refuses anything that is not a model id", () => {
    expect(runPath("fixed_income.duration")).toBe("/v1/models/fixed_income.duration/run");
    for (const bad of ["fixed_income", "../x.y", "a.b/c", "A.b"]) expect(() => runPath(bad)).toThrow(/not a model id/);
  });

  it("asks for a profile, a date and a format only when given, and checks each", () => {
    expect(runQuery()).toEqual({});
    expect(runQuery({ format: "json" })).toEqual({});
    expect(runQuery({ profile: "default", asOf: "2026-03-15", format: "csv" })).toEqual({
      profile: "default",
      as_of: "2026-03-15",
      format: "csv",
    });
    expect(runQuery({ asOf: "2026-03-15" })).toEqual({});
    expect(() => runQuery({ profile: "x&y" })).toThrow(/profile/);
    expect(() => runQuery({ profile: "default", asOf: "15/03/2026" })).toThrow(/date/);
    expect(() => runQuery({ format: "pdf" as never })).toThrow(/run format/);
  });

  it("posts the inputs' JSON, and reads a download's name safely", () => {
    expect(runBody({ rate: 0.05, flag: true, none: null })).toBe('{"rate":0.05,"flag":true,"none":null}');
    expect(filenameOf('attachment; filename="fixed_income.duration.csv"')).toBe("fixed_income.duration.csv");
    expect(filenameOf('attachment; filename="../../etc/passwd"')).toBe("etc_passwd");
    expect(filenameOf(null)).toBeNull();
  });
});

describe("runModel", () => {
  it("posts to the run route with Content-Type application/json and keeps the bytes as received", async () => {
    const body = new TextEncoder().encode('{"model_id":"a.b","outputs":{"x":1.0}}');
    const { fetch, seen } = answering(body, { status: 200, headers: { "Content-Type": "application/json" } });
    const answer = await runModel("a.b", { rate: 0.05 }, { profile: "default" }, { baseUrl: "http://127.0.0.1:1", fetch });
    const [request] = seen;
    expect(request?.method).toBe("POST");
    expect(request?.url).toBe("http://127.0.0.1:1/v1/models/a.b/run?profile=default");
    expect(request?.headers.get("Content-Type")).toBe("application/json");
    expect(request?.redirect).toBe("manual");
    expect(await request?.text()).toBe('{"rate":0.05}');
    expect(answer.ok).toBe(true);
    expect(answer.bytes).toEqual(body);
    expect(answer.filename).toBeNull();
  });

  it("answers a problem with its status, bytes and Retry-After", async () => {
    const problem = '{"status":429,"title":"Too many requests","type":"https://pyeconomics.dev/problems/too-many-requests"}';
    const { fetch } = answering(problem, {
      status: 429,
      headers: { "Content-Type": "application/problem+json", "Retry-After": "7" },
    });
    const answer = await runModel("a.b", {}, {}, { baseUrl: "http://127.0.0.1:1", fetch });
    expect(answer.ok).toBe(false);
    expect(answer.status).toBe(429);
    expect(answer.retryAfter).toBe(7);
    expect(new TextDecoder().decode(answer.bytes)).toBe(problem);
  });

  it("names a download from its Content-Disposition", async () => {
    const { fetch, seen } = answering("a,b\n", {
      status: 200,
      headers: { "Content-Type": "text/csv", "Content-Disposition": 'attachment; filename="a.b.csv"' },
    });
    const answer = await runModel("a.b", {}, { format: "csv" }, { baseUrl: "http://127.0.0.1:1", fetch });
    expect(seen[0]?.url).toBe("http://127.0.0.1:1/v1/models/a.b/run?format=csv");
    expect(answer.filename).toBe("a.b.csv");
  });
});

// The 2026-11-23 report: production's Solow page, open after its Access
// session ran out, said "the run was not sent". The run was sent; Access
// redirected it to its sign-in on another origin, the policy refused that, and
// the generated client swallowed the browser's reason.
describe("a run that gets no answer from the API", () => {
  const run = (fetch: typeof globalThis.fetch) => runModel("a.b", {}, {}, { baseUrl: "http://127.0.0.1:1", fetch });

  it("says a redirect is one, from Node's fetch (the 3xx itself) and a browser's (an opaque redirect)", async () => {
    const { fetch } = answering("", { status: 302, headers: { Location: "https://example.cloudflareaccess.com/cdn-cgi/access/login/x" } });
    await expect(run(fetch)).rejects.toThrow(REDIRECTED);
    // A browser's manual redirect: type "opaqueredirect", status 0, which no Response can be built with.
    const opaque = (async () => {
      const response = new Response(null, { status: 200 });
      Object.defineProperty(response, "type", { value: "opaqueredirect" });
      return response;
    }) as typeof globalThis.fetch;
    await expect(run(opaque)).rejects.toThrow(REDIRECTED);
  });

  it("keeps the browser's reason when it could not connect", async () => {
    const refused = (async () => {
      throw new TypeError("Failed to fetch");
    }) as typeof globalThis.fetch;
    await expect(run(refused)).rejects.toThrow("the browser could not connect (Failed to fetch). Check the connection, then try again.");
    expect(unreached(undefined)).toBe("the browser could not connect. Check the connection, then try again.");
    expect(unreached(new Error(""))).toBe("the browser could not connect. Check the connection, then try again.");
  });
});

describe("a run's identity (Phase 7 Step 5; ADR-0015 decision 5)", () => {
  const inputs = { rate: 0.05, cash: [1, 2] };

  it("is its path, query and body text, whatever a download's format", () => {
    const asked = requestText({ modelId: "a.b", inputs, options: { profile: "default", asOf: "2026-03-15" } });
    expect(JSON.parse(asked)).toEqual(["/v1/models/a.b/run", { profile: "default", as_of: "2026-03-15" }, runBody(inputs)]);
    expect(requestText({ modelId: "a.b", inputs, options: { profile: "default", asOf: "2026-03-15", format: "csv" } })).toBe(asked);
  });

  it("differs with any input, profile or date, and is the same again when the edit is undone", () => {
    const first = requestText({ modelId: "a.b", inputs, options: {} });
    const others = [
      requestText({ modelId: "a.c", inputs, options: {} }),
      requestText({ modelId: "a.b", inputs: { ...inputs, rate: 0.06 }, options: {} }),
      requestText({ modelId: "a.b", inputs: { ...inputs, cash: [1, 2, 3] }, options: {} }),
      requestText({ modelId: "a.b", inputs, options: { profile: "default" } }),
      requestText({ modelId: "a.b", inputs, options: { profile: "ea" } }),
      requestText({ modelId: "a.b", inputs, options: { profile: "default", asOf: "2026-03-15" } }),
    ];
    expect(new Set([first, ...others]).size).toBe(others.length + 1);
    expect(requestText({ modelId: "a.b", inputs: { ...inputs, rate: 0.05 }, options: {} })).toBe(first);
  });

  it("is never that of a request that was sent, while a date is still being typed", () => {
    const typing = requestText({ modelId: "a.b", inputs, options: { profile: "default", asOf: "20" } });
    expect(typing).not.toBe(requestText({ modelId: "a.b", inputs, options: { profile: "default" } }));
    expect(typing).toContain("refused");
  });

  it("is cancelled through its signal, with no failure left unread", async () => {
    const controller = new AbortController();
    // A server that never answers: the run ends only because it is cancelled.
    const fetch = ((input: RequestInfo | URL, init?: RequestInit) =>
      new Promise<Response>((_resolve, reject) => {
        const { signal } = new Request(input, init);
        if (signal.aborted) reject(signal.reason as Error);
        signal.addEventListener("abort", () => reject(signal.reason as Error));
      })) as typeof globalThis.fetch;
    const run = runModel("a.b", inputs, {}, { baseUrl: "http://127.0.0.1:1", fetch, signal: controller.signal });
    controller.abort();
    await expect(run).rejects.toThrow();
  });
});
