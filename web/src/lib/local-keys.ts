// web/src/lib/local-keys.ts
// Client helpers for the local app's `/settings/` key-management routes
// (Phase 6 Step 9; ADR-0014 decision 17). Every request stays on the page's
// own loopback origin with `X-Pyeconomics-Local: 1`, `cache: "no-store"` and
// `redirect: "error"`. Nothing here writes to browser storage, cookies or
// URLs, and nothing imports error reporting or analytics.
import { fieldTitle, problemPage, problemSlug } from "@/lib/calculator";

/** The local app's key-settings page path. */
export const SETTINGS_PATH = "/settings/";
/** The local server's key-settings API prefix, outside `/v1/`. */
export const LOCAL_KEYS_PATH = "/local/keys";
/** Custom header required by every `/local/keys` route. */
export const LOCAL_HEADER = "X-Pyeconomics-Local";
/** Required value of {@link LOCAL_HEADER}. */
export const LOCAL_HEADER_VALUE = "1";

/** Status of one credential part, as `GET /local/keys` returns it (never a value). */
export interface KeyPartStatus {
  name: string;
  variable: string;
  aliases: string[];
  required: boolean;
  set: boolean;
  source: string | null;
}

/** One usage counter against an optional plan limit. */
export interface UsageCounter {
  used: number;
  limit: number | null;
}

/** Active and available plans for a `byok` or `premium-local` provider. */
export interface ProviderPlan {
  name: string;
  available: string[];
  storage: boolean;
  processing: boolean;
  models: boolean;
}

/** Usage counts for the current UTC day and month. */
export interface ProviderUsage {
  counted: boolean;
  opt_in_required: boolean;
  day: UsageCounter;
  month: UsageCounter;
  symbols_month: UsageCounter;
}

/** One installed keyed data provider from `GET /local/keys`. */
export interface KeyedProvider {
  id: string;
  name: string;
  licence: string;
  cache_policy: string;
  terms_url: string;
  terms_checked: string;
  parts: KeyPartStatus[];
  plan: ProviderPlan | null;
  usage: ProviderUsage | null;
}

/** Top-level response of `GET /local/keys`. */
export interface LocalKeysDocument {
  cache_licensed: boolean;
  track_usage: boolean;
  keyring_available: boolean;
  providers: KeyedProvider[];
}

/** A problem answer from `/local/keys`, or a transport failure. */
export interface KeyProblem {
  type: string | null;
  slug: string | null;
  title: string;
  detail: string | null;
  status: number;
}

/** Result of a `/local/keys` request. */
export type KeysOutcome<T> = { ok: true; data: T } | { ok: false; problem: KeyProblem };

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isStringArray(value: unknown): value is string[] {
  return Array.isArray(value) && value.every((item) => typeof item === "string");
}

function parseCounter(value: unknown): UsageCounter | null {
  if (!isRecord(value)) return null;
  const { used, limit } = value;
  if (typeof used !== "number" || (limit !== null && typeof limit !== "number")) return null;
  return { used, limit };
}

function parsePart(value: unknown): KeyPartStatus | null {
  if (!isRecord(value)) return null;
  const { name, variable, aliases, required, set, source } = value;
  if (
    typeof name !== "string" ||
    typeof variable !== "string" ||
    !isStringArray(aliases) ||
    typeof required !== "boolean" ||
    typeof set !== "boolean" ||
    (source !== null && typeof source !== "string")
  ) {
    return null;
  }
  return { name, variable, aliases, required, set, source };
}

function parsePlan(value: unknown): ProviderPlan | null {
  if (value === null) return null;
  if (!isRecord(value)) return null;
  const { name, available, storage, processing, models } = value;
  if (
    typeof name !== "string" ||
    !isStringArray(available) ||
    typeof storage !== "boolean" ||
    typeof processing !== "boolean" ||
    typeof models !== "boolean"
  ) {
    return null;
  }
  return { name, available, storage, processing, models };
}

function parseUsage(value: unknown): ProviderUsage | null {
  if (value === null) return null;
  if (!isRecord(value)) return null;
  const { counted, opt_in_required } = value;
  const day = parseCounter(value.day);
  const month = parseCounter(value.month);
  const symbols = parseCounter(value.symbols_month);
  if (typeof counted !== "boolean" || typeof opt_in_required !== "boolean" || !day || !month || !symbols) {
    return null;
  }
  return { counted, opt_in_required, day, month, symbols_month: symbols };
}

function parseProvider(value: unknown): KeyedProvider | null {
  if (!isRecord(value)) return null;
  const { id, name, licence, cache_policy, terms_url, terms_checked } = value;
  if (
    typeof id !== "string" ||
    typeof name !== "string" ||
    typeof licence !== "string" ||
    typeof cache_policy !== "string" ||
    typeof terms_url !== "string" ||
    typeof terms_checked !== "string" ||
    !Array.isArray(value.parts)
  ) {
    return null;
  }
  const parts: KeyPartStatus[] = [];
  for (const item of value.parts) {
    const parsed = parsePart(item);
    if (!parsed) return null;
    parts.push(parsed);
  }
  const plan = value.plan === null ? null : parsePlan(value.plan);
  if (value.plan !== null && plan === null) return null;
  const usage = value.usage === null ? null : parseUsage(value.usage);
  if (value.usage !== null && usage === null) return null;
  return { id, name, licence, cache_policy, terms_url, terms_checked, parts, plan, usage };
}

/** Validate the JSON returned by `GET /local/keys`. */
export function parseLocalKeys(value: unknown): LocalKeysDocument | null {
  if (!isRecord(value)) return null;
  const { cache_licensed, track_usage, keyring_available } = value;
  if (
    typeof cache_licensed !== "boolean" ||
    typeof track_usage !== "boolean" ||
    typeof keyring_available !== "boolean" ||
    !Array.isArray(value.providers)
  ) {
    return null;
  }
  const providers: KeyedProvider[] = [];
  for (const entry of value.providers) {
    const parsed = parseProvider(entry);
    if (!parsed) return null;
    providers.push(parsed);
  }
  return { cache_licensed, track_usage, keyring_available, providers };
}

/** Parse an RFC 9457 problem response body without throwing. */
export function parseProblem(status: number, body: string): KeyProblem {
  let title = `The local server refused the request (HTTP ${String(status)})`;
  let detail: string | null = null;
  let type: string | null = null;
  try {
    const parsed: unknown = JSON.parse(body);
    if (isRecord(parsed)) {
      if (typeof parsed.title === "string" && parsed.title !== "") title = parsed.title;
      if (typeof parsed.detail === "string" && parsed.detail !== "") detail = parsed.detail;
      if (typeof parsed.type === "string" && parsed.type !== "") type = parsed.type;
    }
  } catch {
    // Keep the fixed fallback when the body is not JSON.
  }
  return { type, slug: problemSlug(type), title, detail, status };
}

/** Allow only `https://` terms links from the server response. */
export function safeTermsUrl(url: string): string | null {
  try {
    const parsed = new URL(url);
    return parsed.protocol === "https:" ? parsed.toString() : null;
  } catch {
    return null;
  }
}

/** Describe where a credential part currently comes from. */
export function sourceLabel(source: string | null, isSet: boolean): string {
  if (!isSet) return "Not set";
  switch (source) {
    case "environment":
      return "Environment variable";
    case "dotenv":
      return ".env file";
    case "keyring":
      return "OS keyring";
    case "session":
      return "Session memory";
    case "argument":
      return "Call argument";
    default:
      return "Set";
  }
}

/** Human-readable label for a provider's licence class. */
export function licenceLabel(licence: string): string {
  switch (licence) {
    case "hosted-safe":
      return "Hosted-safe";
    case "library-only":
      return "Library-only";
    case "byok":
      return "Bring your own key";
    case "premium-local":
      return "Premium local";
    case "user-supplied":
      return "User-supplied";
    default:
      return licence;
  }
}

/** Human-readable label for a provider's cache policy. */
export function cachePolicyLabel(policy: string): string {
  switch (policy) {
    case "allowed":
      return "Allowed";
    case "forbidden":
      return "Never cached (source terms)";
    case "ttl":
      return "Cached with TTL";
    default:
      return policy;
  }
}

/** Label for one credential part input. */
export function partLabel(part: KeyPartStatus, totalParts: number): string {
  if (totalParts === 1 && part.name === "api_key") return "API key";
  return `${fieldTitle(part.name)} (${part.name})`;
}

/** Format a usage counter as `used / limit` or `used (no plan limit)`. */
export function formatCounter(counter: UsageCounter): string {
  const used = counter.used.toLocaleString("en-US");
  if (counter.limit === null) return `${used} (no plan limit)`;
  return `${used} / ${counter.limit.toLocaleString("en-US")}`;
}

/** Read-only `pyeconomics.toml` and environment-variable guidance for choosing a plan. */
export function planConfigSnippet(providerId: string, planName: string): string {
  const variable = `PYECONOMICS_PLAN_${providerId.toUpperCase()}`;
  return `[plans]\n${providerId} = "${planName}"\n\n# Or set ${variable}=${planName}`;
}

/** Problem documentation page path, when the problem carries a known slug. */
export function problemHelpHref(problem: KeyProblem): string | null {
  return problem.slug === null ? null : problemPage(problem.slug);
}

/** Whether any part of a provider is shadowed by an environment variable or `.env` file. */
export function shadowedByConfig(provider: KeyedProvider): boolean {
  return provider.parts.some((part) => part.source === "environment" || part.source === "dotenv");
}

/** Read every installed keyed provider's status from `GET /local/keys`. */
export async function fetchLocalKeys(send: typeof fetch = globalThis.fetch): Promise<KeysOutcome<LocalKeysDocument>> {
  try {
    const response = await send(LOCAL_KEYS_PATH, {
      method: "GET",
      headers: {
        Accept: "application/json",
        [LOCAL_HEADER]: LOCAL_HEADER_VALUE,
      },
      cache: "no-store",
      redirect: "error",
    });
    const text = await response.text();
    if (!response.ok) return { ok: false, problem: parseProblem(response.status, text) };
    let parsed: unknown;
    try {
      parsed = JSON.parse(text);
    } catch {
      return {
        ok: false,
        problem: {
          type: null,
          slug: null,
          title: "Unexpected server response",
          detail: "The local server did not return valid JSON for /local/keys.",
          status: response.status,
        },
      };
    }
    const document = parseLocalKeys(parsed);
    if (document === null) {
      return {
        ok: false,
        problem: {
          type: null,
          slug: null,
          title: "Unexpected server response",
          detail: "The local server response did not match the expected key-settings shape.",
          status: response.status,
        },
      };
    }
    return { ok: true, data: document };
  } catch {
    return {
      ok: false,
      problem: {
        type: null,
        slug: null,
        title: "Cannot reach the local server",
        detail: "Start the local app with `pyeconomics serve` on 127.0.0.1 and reload this page.",
        status: 0,
      },
    };
  }
}

/** Store one provider's key parts in the OS keyring via `PUT /local/keys/{provider}`. */
export async function storeLocalKey(
  providerId: string,
  parts: Readonly<Record<string, string>>,
  send: typeof fetch = globalThis.fetch,
): Promise<KeysOutcome<null>> {
  try {
    const response = await send(`${LOCAL_KEYS_PATH}/${encodeURIComponent(providerId)}`, {
      method: "PUT",
      headers: {
        Accept: "application/problem+json, application/json",
        "Content-Type": "application/json",
        [LOCAL_HEADER]: LOCAL_HEADER_VALUE,
      },
      body: JSON.stringify({ parts }),
      cache: "no-store",
      redirect: "error",
    });
    const text = await response.text();
    if (response.status === 204 || response.ok) return { ok: true, data: null };
    return { ok: false, problem: parseProblem(response.status, text) };
  } catch {
    return {
      ok: false,
      problem: {
        type: null,
        slug: null,
        title: "Could not save the key",
        detail: "The local server could not be reached. Nothing was stored in browser storage.",
        status: 0,
      },
    };
  }
}

/** Remove every stored part of a provider's key from the OS keyring via `DELETE /local/keys/{provider}`. */
export async function deleteLocalKey(
  providerId: string,
  send: typeof fetch = globalThis.fetch,
): Promise<KeysOutcome<null>> {
  try {
    const response = await send(`${LOCAL_KEYS_PATH}/${encodeURIComponent(providerId)}`, {
      method: "DELETE",
      headers: {
        Accept: "application/problem+json, application/json",
        [LOCAL_HEADER]: LOCAL_HEADER_VALUE,
      },
      cache: "no-store",
      redirect: "error",
    });
    const text = await response.text();
    if (response.status === 204 || response.ok) return { ok: true, data: null };
    return { ok: false, problem: parseProblem(response.status, text) };
  } catch {
    return {
      ok: false,
      problem: {
        type: null,
        slug: null,
        title: "Could not delete the key",
        detail: "The local server could not be reached.",
        status: 0,
      },
    };
  }
}
