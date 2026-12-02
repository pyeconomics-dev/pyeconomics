// web/tests/staging/privacy.spec.ts
// The privacy page's "Count my visits" switch (#406) on a deployed site: a
// production build, which carries the analytics tracker, hydrates it under the
// one Content Security Policy, and it stores the visitor's choice in the one
// item the tracker reads, sending nothing; staging's build, which carries no
// tracker, has no switch. The suite's fixtures switch counting off before any
// page script runs (support.ts), so the page opens with Off chosen.
import { expect, test } from "./support.ts";

test("the privacy page's counting switch stores the choice and sends nothing, in a production build only", async ({
  page,
  network,
  watch,
}) => {
  await page.goto("/legal/privacy/");
  const tracked = (await page.locator('script[src^="/vendor/umami-"]').count()) > 0;
  const fieldset = page.locator("[data-visit-counting]");
  await expect(fieldset).toHaveCount(tracked ? 1 : 0);
  if (tracked) {
    await fieldset.scrollIntoViewIfNeeded();
    await expect(fieldset).toHaveAttribute("data-hydrated", "true", { timeout: 30_000 });
    const on = fieldset.getByRole("radio", { name: "On" });
    const off = fieldset.getByRole("radio", { name: "Off" });
    await expect(off).toBeChecked();
    const before = network.requests.length;
    await on.check();
    await expect(fieldset.getByRole("status")).toHaveText("Your visits are counted, without cookies.");
    expect(await page.evaluate(() => window.localStorage.getItem("umami.disabled"))).toBeNull();
    await off.check();
    await expect(fieldset.getByRole("status")).toHaveText("Your visits are not counted in this browser.");
    expect(await page.evaluate(() => window.localStorage.getItem("umami.disabled"))).toBe("1");
    expect(network.requests.slice(before).map((r) => r.url)).toEqual([]);
  }
  expect(watch.violations).toEqual([]);
  expect(watch.errors).toEqual([]);
});
