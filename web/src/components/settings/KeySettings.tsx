// web/src/components/settings/KeySettings.tsx
// The local app's key-settings island (Phase 6 Step 9; ADR-0014 decision 17).
// Mounted only on `/settings/` in `SITE_FLAVOUR=app`. Reads provider status
// from same-origin `GET /local/keys`, stores keys via `PUT /local/keys/{id}`
// into the operating system keyring, and deletes them via `DELETE`.
//
// Secret handling:
// - Password inputs are uncontrolled (never kept in React state), carry
//   `autocomplete="off"` and `spellCheck={false}`, and are cleared on EVERY
//   response (success, refusal or network failure).
// - Nothing is written to localStorage, sessionStorage, cookies or URLs.
// - Neither error reporting (Sentry) nor analytics is imported here.
//
// Its look is the kit's (Phase 7 Step 7; ADR-0015 decision 11: Phase 6 owns what
// this page does, Phase 7 how it looks): each provider on a tool's panel, its
// fields the kit's controls, its state a pill, its messages callouts, its
// configuration in the site's one code box. Its words, fields and requests are
// Phase 6's, unchanged, and tests/local/key-settings.spec.ts passes unedited.
import { Component, useCallback, useEffect, useRef, useState, type ReactNode, type SyntheticEvent } from "react";

import CopyButton from "@/components/calculator/CopyButton";
import { buttonVariants } from "@/components/ui/button";
import {
  cachePolicyLabel,
  deleteLocalKey,
  fetchLocalKeys,
  formatCounter,
  licenceLabel,
  partLabel,
  planConfigSnippet,
  problemHelpHref,
  safeTermsUrl,
  shadowedByConfig,
  sourceLabel,
  storeLocalKey,
  type KeyProblem,
  type KeyedProvider,
  type LocalKeysDocument,
} from "@/lib/local-keys";

/** A block of configuration, in the site's one look for code. */
const CODE = "code-box min-w-0 flex-1 overflow-x-auto rounded-md px-4 py-3 text-xs";

const CONFIG_SNIPPET = `# In pyeconomics.toml (run \`pyeconomics config path\` to find it):
cache_licensed = true
track_usage = true

# Or via environment variables before running \`pyeconomics serve\`:
# PYECONOMICS_CACHE_LICENSED=1
# PYECONOMICS_TRACK_USAGE=1`;

class SettingsBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  override state = { failed: false };

  static getDerivedStateFromError(): { failed: boolean } {
    return { failed: true };
  }

  override render(): ReactNode {
    if (this.state.failed) {
      return (
        <p className="callout text-sm" data-tone="problem" role="alert">
          Key settings stopped working. Reload this page to try again.
        </p>
      );
    }
    return this.props.children;
  }
}

type Feedback =
  | { kind: "saved"; message: string; note: string | null }
  | { kind: "deleted"; message: string; note: string | null }
  | { kind: "problem"; problem: KeyProblem }
  | { kind: "validation"; message: string };

type LoadState =
  | { kind: "loading" }
  | { kind: "error"; problem: KeyProblem }
  | { kind: "ready"; data: LocalKeysDocument };

function clearFormInputs(form: HTMLFormElement | null): void {
  if (!form) return;
  for (const element of Array.from(form.elements)) {
    if (element instanceof HTMLInputElement && element.type === "password") {
      element.value = "";
    }
  }
  form.reset();
}

function overallStatus(provider: KeyedProvider): string {
  const required = provider.parts.filter((part) => part.required);
  const targets = required.length > 0 ? required : provider.parts;
  const setCount = targets.filter((part) => part.set).length;
  if (setCount === 0) return "Not set";
  if (setCount === targets.length) return "Set";
  return "Partially set";
}

function ProblemAlert({ problem }: { problem: KeyProblem }) {
  const help = problemHelpHref(problem);
  return (
    <div
      className="callout mt-3 flex flex-col gap-1.5 text-sm"
      data-tone="problem"
      role="alert"
      data-problem={problem.slug ?? "unknown"}
    >
      <p className="type-label">{problem.title}</p>
      {problem.detail && <p className="text-foreground">{problem.detail}</p>}
      {help && (
        <p>
          <a href={help}>What this problem means and what to do</a>
        </p>
      )}
    </div>
  );
}

interface ProviderCardProps {
  provider: KeyedProvider;
  keyringAvailable: boolean;
  onChanged: () => Promise<LocalKeysDocument | null>;
}

function ProviderCard({ provider, keyringAvailable, onChanged }: ProviderCardProps) {
  const formRef = useRef<HTMLFormElement | null>(null);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<Feedback | null>(null);

  const termsHref = safeTermsUrl(provider.terms_url);
  const statusText = overallStatus(provider);
  const shadowed = shadowedByConfig(provider);
  const anyKeyring = provider.parts.some((part) => part.source === "keyring");

  const handleSubmit = async (event: SyntheticEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = formRef.current;
    if (!form) return;

    const entries: [string, string][] = [];
    const formData = new FormData(form);
    for (const part of provider.parts) {
      const raw = formData.get(part.name);
      const value = typeof raw === "string" ? raw.trim() : "";
      if (value !== "") entries.push([part.name, value]);
    }

    if (entries.length === 0) {
      clearFormInputs(form);
      setFeedback({ kind: "validation", message: "Enter a key value before saving." });
      return;
    }

    setBusy(true);
    setFeedback(null);
    try {
      const outcome = await storeLocalKey(provider.id, Object.fromEntries(entries));
      // Clear every password input on ANY answer (success or refusal).
      clearFormInputs(form);
      if (!outcome.ok) {
        setFeedback({ kind: "problem", problem: outcome.problem });
        return;
      }
      const updated = await onChanged();
      const latest = updated?.providers.find((entry) => entry.id === provider.id) ?? provider;
      const stillShadowed = shadowedByConfig(latest);
      setFeedback({
        kind: "saved",
        message: `Saved ${provider.name} key to your OS keyring.`,
        note: stillShadowed
          ? "An environment variable or .env file currently takes precedence over the OS keyring until you unset it."
          : null,
      });
    } finally {
      clearFormInputs(form);
      setBusy(false);
    }
  };

  const handleDelete = async () => {
    setBusy(true);
    setFeedback(null);
    clearFormInputs(formRef.current);
    try {
      const outcome = await deleteLocalKey(provider.id);
      if (!outcome.ok) {
        setFeedback({ kind: "problem", problem: outcome.problem });
        return;
      }
      const updated = await onChanged();
      const latest = updated?.providers.find((entry) => entry.id === provider.id) ?? provider;
      const stillShadowed = shadowedByConfig(latest);
      setFeedback({
        kind: "deleted",
        message: `Removed stored ${provider.name} key from your OS keyring.`,
        note: stillShadowed
          ? "This provider still has a key set in your environment or .env file, which local settings do not edit."
          : null,
      });
    } finally {
      clearFormInputs(formRef.current);
      setBusy(false);
    }
  };

  return (
    <section
      className="panel min-w-0"
      aria-labelledby={`provider-${provider.id}`}
      data-provider={provider.id}
      data-licence={provider.licence}
    >
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <div className="min-w-0">
          <h3 id={`provider-${provider.id}`} className="subsection-title">
            {provider.name}
          </h3>
          <p className="note mt-0.5">
            <code>{provider.id}</code> · {licenceLabel(provider.licence)} · Cache: {cachePolicyLabel(provider.cache_policy)}
          </p>
        </div>
        <span
          className="pill"
          data-provider-status={statusText.toLowerCase().replaceAll(" ", "-")}
        >
          {statusText}
        </span>
      </div>

      <p className="note mt-2">
        {termsHref ? (
          <>
            <a href={termsHref} rel="noopener noreferrer">
              Provider terms
            </a>{" "}
            (checked {provider.terms_checked}).
          </>
        ) : (
          <>Provider terms checked {provider.terms_checked}.</>
        )}
      </p>

      {shadowed && (
        <p className="callout mt-3 text-sm" data-shadowed="">
          An environment variable or <code>.env</code> file currently supplies at least one part of this key. Those
          sources take precedence over the OS keyring in the credential chain.
        </p>
      )}

      <form
        ref={formRef}
        method="post"
        action="#"
        autoComplete="off"
        onSubmit={(event) => {
          void handleSubmit(event);
        }}
        className="mt-4 flex flex-col gap-layout-row"
        data-key-form={provider.id}
      >
        {provider.parts.map((part) => {
          const inputId = `key-${provider.id}-${part.name}`;
          const helpId = `${inputId}-help`;
          return (
            <div key={part.name} className="flex flex-col gap-1.5" data-part={part.name}>
              <div className="flex flex-wrap items-baseline justify-between gap-2">
                <label htmlFor={inputId} className="type-label">
                  {partLabel(part, provider.parts.length)}
                  {part.required ? "" : " (optional)"}
                </label>
                <span className="note" data-part-status={part.name}>
                  Status: <strong className="type-label text-foreground">{sourceLabel(part.source, part.set)}</strong>
                </span>
              </div>
              <input
                id={inputId}
                name={part.name}
                type="password"
                autoComplete="off"
                autoCorrect="off"
                autoCapitalize="none"
                spellCheck={false}
                disabled={busy || !keyringAvailable}
                aria-describedby={helpId}
                placeholder={part.set ? "Enter a new value to replace the stored key" : "Paste your key"}
                className="control w-full"
              />
              <p id={helpId} className="note">
                Environment variable: <code>{part.variable}</code>
                {part.aliases.length > 0 ? (
                  <>
                    {" "}
                    (aliases:{" "}
                    {part.aliases.map((alias, index) => (
                      <span key={alias}>
                        {index > 0 ? ", " : ""}
                        <code>{alias}</code>
                      </span>
                    ))}
                    )
                  </>
                ) : null}
                . Stored in your OS keyring, never in <code>pyeconomics.toml</code> or browser storage.
              </p>
            </div>
          );
        })}

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="submit"
            disabled={busy || !keyringAvailable}
            className={buttonVariants()}
          >
            {busy ? "Working…" : "Save to OS keyring"}
          </button>
          <button
            type="button"
            disabled={busy || !keyringAvailable}
            onClick={() => {
              void handleDelete();
            }}
            className={buttonVariants({ variant: "outline" })}
          >
            {anyKeyring ? "Delete from OS keyring" : "Clear OS keyring entry"}
          </button>
        </div>
      </form>

      <div data-provider-feedback={provider.id}>
        {feedback?.kind === "saved" || feedback?.kind === "deleted" ? (
          <div className="callout mt-3 text-sm" data-tone="done" role="status">
            <p className="type-label">{feedback.message}</p>
            {feedback.note && <p className="note mt-1">{feedback.note}</p>}
          </div>
        ) : null}
        {feedback?.kind === "validation" ? (
          <p className="callout mt-3 text-sm" data-tone="problem" role="alert">
            {feedback.message}
          </p>
        ) : null}
        {feedback?.kind === "problem" ? <ProblemAlert problem={feedback.problem} /> : null}
      </div>

      {provider.plan !== null && (
        <div className="mt-5 border-t pt-4 text-sm" data-provider-plan={provider.id}>
          <h4 className="type-label">Plan and usage (read-only)</h4>
          <dl className="mt-2 grid gap-x-6 gap-y-1.5 sm:grid-cols-[12rem_1fr]">
            <dt className="font-medium text-muted-foreground">Active plan</dt>
            <dd className="text-foreground">
              <code>{provider.plan.name}</code> (available:{" "}
              {provider.plan.available.map((planName, index) => (
                <span key={planName}>
                  {index > 0 ? ", " : ""}
                  <code>{planName}</code>
                </span>
              ))}
              )
            </dd>
            <dt className="font-medium text-muted-foreground">Plan permissions</dt>
            <dd className="text-foreground">
              Storage: {provider.plan.storage ? "allowed" : "not allowed"} · Processing:{" "}
              {provider.plan.processing ? "allowed" : "not allowed"} · Models:{" "}
              {provider.plan.models ? "allowed" : "not allowed"}
            </dd>
            {provider.usage !== null && (
              <>
                <dt className="font-medium text-muted-foreground">Usage today (UTC)</dt>
                <dd className="text-foreground">{formatCounter(provider.usage.day)} calls</dd>
                <dt className="font-medium text-muted-foreground">Usage this month (UTC)</dt>
                <dd className="text-foreground">{formatCounter(provider.usage.month)} calls</dd>
                <dt className="font-medium text-muted-foreground">Unique symbols this month</dt>
                <dd className="text-foreground">{formatCounter(provider.usage.symbols_month)}</dd>
              </>
            )}
          </dl>
          {provider.usage !== null && provider.usage.opt_in_required && !provider.usage.counted && (
            <p className="note mt-2">
              Usage counting for this provider requires opt-in (<code>track_usage = true</code> or{" "}
              <code>PYECONOMICS_TRACK_USAGE=1</code>).
            </p>
          )}
          <div className="mt-3">
            <p className="note">
              Change the active plan in <code>pyeconomics.toml</code> or via environment variable, or inspect usage
              with <code>pyeconomics data usage</code>:
            </p>
            <div className="mt-1.5 flex flex-wrap items-start gap-2">
              <pre
                role="region"
                aria-label={`${provider.name} plan configuration`}
                tabIndex={0}
                className={CODE}
              >
                <code>{planConfigSnippet(provider.id, provider.plan.name)}</code>
              </pre>
              <CopyButton
                text={planConfigSnippet(provider.id, provider.plan.name)}
                label="Copy"
                ariaLabel={`Copy ${provider.name} plan configuration`}
              />
            </div>
          </div>
        </div>
      )}
    </section>
  );
}

function KeySettingsInner() {
  const [state, setState] = useState<LoadState>({ kind: "loading" });

  const load = useCallback(async (): Promise<LocalKeysDocument | null> => {
    const outcome = await fetchLocalKeys();
    if (!outcome.ok) {
      setState({ kind: "error", problem: outcome.problem });
      return null;
    }
    setState({ kind: "ready", data: outcome.data });
    return outcome.data;
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="mt-6 flex flex-col gap-layout-block" data-key-settings="" data-ready={state.kind} data-pagefind-ignore="all">
      {state.kind === "loading" && (
        <p className="note" role="status">
          Loading local key settings…
        </p>
      )}

      {state.kind === "error" && (
        <div>
          <ProblemAlert problem={state.problem} />
          <div className="mt-3">
            <button
              type="button"
              className={buttonVariants({ variant: "outline" })}
              onClick={() => {
                setState({ kind: "loading" });
                void load();
              }}
            >
              Retry
            </button>
          </div>
        </div>
      )}

      {state.kind === "ready" && (
        <>
          <section
            className="panel min-w-0"
            aria-labelledby="local-config-heading"
            data-local-config=""
          >
            <h2 id="local-config-heading" className="subsection-title">
              Local configuration (read-only)
            </h2>
            <p className="note measure mt-2">
              Keys saved below travel only to this machine&apos;s loopback server (<code>/local/keys</code>) and are
              stored in your operating system keyring. Nothing entered here is written to{" "}
              <code>pyeconomics.toml</code>, browser storage, cookies, URLs, or any remote host.
            </p>
            <dl className="mt-4 grid gap-x-6 gap-y-2 text-sm sm:grid-cols-[14rem_1fr]">
              <dt className="font-medium text-muted-foreground">OS keyring</dt>
              <dd className="text-foreground" data-keyring-available={String(state.data.keyring_available)}>
                {state.data.keyring_available
                  ? "Available (keys saved here go to your operating system keyring)"
                  : 'Not installed. Install with pip install "pyeconomics[keyring]" or set environment variables.'}
              </dd>
              <dt className="font-medium text-muted-foreground">Licensed caching</dt>
              <dd className="text-foreground" data-cache-licensed={String(state.data.cache_licensed)}>
                {state.data.cache_licensed ? "On (cache_licensed = true)" : "Off (default)"}
              </dd>
              <dt className="font-medium text-muted-foreground">Usage tracking opt-in</dt>
              <dd className="text-foreground" data-track-usage={String(state.data.track_usage)}>
                {state.data.track_usage ? "On (track_usage = true)" : "Off (default)"}
              </dd>
            </dl>
            <details className="mt-2 text-sm">
              <summary className="type-label">
                How to change caching, usage tracking, or active plans
              </summary>
              <p className="note measure">
                Policy settings stay read-only in the browser. Edit <code>pyeconomics.toml</code> or set environment
                variables before starting <code>pyeconomics serve</code>:
              </p>
              <div className="mt-2 flex flex-wrap items-start gap-2">
                <pre
                  role="region"
                  aria-label="Local configuration snippet"
                  tabIndex={0}
                  className={CODE}
                >
                  <code>{CONFIG_SNIPPET}</code>
                </pre>
                <CopyButton text={CONFIG_SNIPPET} label="Copy" ariaLabel="Copy local configuration snippet" />
              </div>
            </details>
          </section>

          <section aria-labelledby="providers-heading" className="flex flex-col gap-layout-row">
            <h2 id="providers-heading" className="section-title">
              Data providers taking a key
            </h2>
            {state.data.providers.length === 0 ? (
              <p className="note">No installed data providers require an API key.</p>
            ) : (
              <div className="flex flex-col gap-layout-inline">
                {state.data.providers.map((provider) => (
                  <ProviderCard
                    key={provider.id}
                    provider={provider}
                    keyringAvailable={state.data.keyring_available}
                    onChanged={load}
                  />
                ))}
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}

export default function KeySettings() {
  return (
    <SettingsBoundary>
      <KeySettingsInner />
    </SettingsBoundary>
  );
}
