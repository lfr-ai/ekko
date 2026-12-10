import { test as base, expect } from "@playwright/test";

export const MOCK_PROMPT_CATALOG = {
  selector: "filesystem",
  prompts: [
    {
      key: "summary_chunks",
      version: "3",
      content: "Summarize the following content:\n{{content}}",
    },
    { key: "summarizer_system", version: "2", content: "You are a concise summarizer." },
  ],
} as const;

/** Playwright test whose page answers every backend call from in-memory fixtures. */
export const test = base.extend<{ mockApi: undefined }>({
  mockApi: [
    async ({ page }, use) => {
      await page.route("**/prompts?*", async (route) => {
        const includeContent =
          new URL(route.request().url()).searchParams.get("include_content") === "true";
        await route.fulfill({
          json: {
            selector: MOCK_PROMPT_CATALOG.selector,
            prompts: MOCK_PROMPT_CATALOG.prompts.map(({ key, version, content }) => ({
              key,
              version: includeContent ? version : null,
              content: includeContent ? content : null,
            })),
          },
        });
      });
      await page.route("**/summarize", (route) =>
        route.fulfill({ json: { summary: "A mocked summary." } }),
      );
      await use(undefined);
    },
    { auto: true },
  ],
});

export { expect };
