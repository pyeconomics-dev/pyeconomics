// web/tests/unit/visit-counting.test.tsx
// The privacy page's "Count my visits" switch (#406): Off sets the one item of
// storage the vendored tracker reads before each send, On removes it, a refusal
// is reported as unknown, and nothing else is written. Before it hydrates the
// island renders both options disabled and unchecked, so nothing a visitor
// chooses then is lost. The deployed-site suite drives it in a production build
// (tests/staging/privacy.spec.ts).
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";

import VisitCounting from "@/components/legal/VisitCounting";
import { OPT_OUT_KEY, TRACKER_SOURCE, chooseCounting, counting } from "@/lib/analytics";

class Memory {
  readonly items = new Map<string, string>();
  getItem(key: string): string | null {
    return this.items.get(key) ?? null;
  }
  setItem(key: string, value: string): void {
    this.items.set(key, value);
  }
  removeItem(key: string): void {
    this.items.delete(key);
  }
}

const refusing = {
  getItem(): string | null {
    throw new DOMException("refused", "SecurityError");
  },
  setItem(): void {
    throw new DOMException("refused", "SecurityError");
  },
  removeItem(): void {
    throw new DOMException("refused", "SecurityError");
  },
};

describe("the visitor's choice", () => {
  it("is the very item the vendored tracker reads", () => {
    const tracker = readFileSync(fileURLToPath(new URL(`../../${TRACKER_SOURCE}`, import.meta.url)), "utf8");
    expect(tracker).toContain(`getItem("${OPT_OUT_KEY}")`);
  });

  it("turns counting off by setting the item, and on by removing it, and writes nothing else", () => {
    const storage = new Memory();
    expect(counting(storage)).toBe("on");
    expect(chooseCounting(storage, false)).toBe("off");
    expect([...storage.items.keys()]).toEqual([OPT_OUT_KEY]);
    expect(counting(storage)).toBe("off");
    expect(chooseCounting(storage, true)).toBe("on");
    expect(storage.items.size).toBe(0);
    expect(chooseCounting(storage, true)).toBe("on");
  });

  it("reads as unknown, and changes nothing, where the browser refuses storage", () => {
    expect(counting(null)).toBe("unknown");
    expect(counting(refusing)).toBe("unknown");
    expect(chooseCounting(null, false)).toBe("unknown");
    expect(chooseCounting(refusing, false)).toBe("unknown");
    expect(chooseCounting(refusing, true)).toBe("unknown");
  });
});

describe("the switch before it hydrates", () => {
  const html = renderToString(<VisitCounting />);

  it("names itself and offers On and Off, both disabled and unchecked", () => {
    expect(html).toContain('id="count-my-visits"');
    expect(html).toContain('data-hydrated="false"');
    expect(html).toContain("<legend");
    expect(html).toContain("Count my visits");
    const radios = html.match(/<input[^>]*type="radio"[^>]*>/g) ?? [];
    expect(radios).toHaveLength(2);
    for (const radio of radios) {
      expect(radio).toContain('name="count-my-visits"');
      expect(radio).toContain('disabled=""');
      expect(radio).not.toContain("checked");
    }
    expect(html).toMatch(/>On<\/label>/);
    expect(html).toMatch(/>Off<\/label>/);
  });

  it("holds the room its status line takes, which is empty until then", () => {
    expect(html).toMatch(/<p class="[^"]*min-h-5[^"]*" role="status"><\/p>/);
  });
});
