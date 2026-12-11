import { expect, test } from "@playwright/test";

test("backend reports liveness", async ({ request }, testInfo) => {
  const backendUrl = String(testInfo.config.metadata["backendUrl"]);
  const response = await request.get(`${backendUrl}/health`);

  expect(response.ok()).toBe(true);
});

test("forwards invalid summary requests to the real backend", async ({ request }) => {
  const response = await request.post("/summarize", { data: { chunks: [] } });

  expect(response.status()).toBe(422);
  expect(response.headers()["content-type"]).toContain("application/json");
  expect(await response.json()).toHaveProperty("detail");
});

test("loads the bundled prompt catalog through the frontend proxy", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("tab", { name: "Prompts" }).click();

  const prompts = page.getByRole("list", { name: "Prompts" }).getByRole("listitem");
  await expect(prompts.first()).toBeVisible();
  await page.getByRole("switch", { name: "Show content" }).click();
  await expect(prompts.first().locator("pre")).toBeVisible();
  await expect(prompts.first()).toContainText("local-");
  await expect(page.getByRole("alert")).toHaveCount(0);
});
