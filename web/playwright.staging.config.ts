// web/playwright.staging.config.ts
// The deployed calculator, data explorer and user-data upload on staging
// (Phase 5 Steps 6 and 9): tests/staging/ against
// STAGING_BASE_URL (https://staging.pyeconomics.dev by default), through
// Cloudflare Access with the service token in CF_ACCESS_CLIENT_ID and
// CF_ACCESS_CLIENT_SECRET. tests/staging/support.ts adds it per request to the
// site's own origin only, and refuses any other (#407): never set it here as
// extraHTTPHeaders, which go to every origin a page reaches. The edge Worker
// strips it before the API. No local server starts. deploy-staging.yml's site
// job runs it after each deploy, and deploy-production.yml's against production:
//
//     npx playwright test --config playwright.staging.config.ts
import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "tests/staging",
  forbidOnly: Boolean(process.env.CI),
  retries: 1,
  reporter: "list",
  use: {
    baseURL: process.env.STAGING_BASE_URL ?? "https://staging.pyeconomics.dev",
    trace: "off",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
});
