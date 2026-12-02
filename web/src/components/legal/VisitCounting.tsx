// web/src/components/legal/VisitCounting.tsx
// The privacy page's "Count my visits" switch (#406), in production builds only,
// where the analytics tracker runs: the right to object the policy states. Off
// sets localStorage["umami.disabled"], which the tracker reads before each send,
// and On removes it (src/lib/analytics.ts); nothing is sent, and no other item
// is stored. The choice is read once the island hydrates, and until then both
// options are disabled, so nothing chosen before it is lost. A browser that
// refuses storage is told so, and that Do Not Track stops counting too.
import { useEffect, useState } from "react";

import { chooseCounting, counting, type Counting } from "@/lib/analytics";

function storage(): Storage | null {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

const SAID = new Map<Counting, string>([
  ["on", "Your visits are counted, without cookies."],
  ["off", "Your visits are not counted in this browser."],
  ["unknown", "This browser does not let the site store your choice. Do Not Track stops counting too."],
]);

export default function VisitCounting() {
  const [state, setState] = useState<Counting | null>(null);
  useEffect(() => {
    setState(counting(storage()));
  }, []);
  const ready = state === "on" || state === "off";
  return (
    <fieldset
      id="count-my-visits"
      className="mt-4 min-w-0 rounded-md border p-3"
      data-visit-counting=""
      data-hydrated={state === null ? "false" : "true"}
    >
      <legend className="px-1 font-medium">Count my visits</legend>
      <div className="flex gap-6">
        {(["on", "off"] as const).map((value) => (
          <label key={value} className="flex items-center gap-2">
            <input
              type="radio"
              name="count-my-visits"
              value={value}
              checked={state === value}
              disabled={!ready}
              onChange={() => {
                setState(chooseCounting(storage(), value === "on"));
              }}
            />
            {value === "on" ? "On" : "Off"}
          </label>
        ))}
      </div>
      <p className="mt-2 min-h-5 text-sm text-muted-foreground" role="status">
        {state === null ? "" : SAID.get(state)}
      </p>
    </fieldset>
  );
}
