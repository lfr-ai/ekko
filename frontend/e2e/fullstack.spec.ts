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

test("keeps the managed prompt catalog available for API consumers", async ({ request }) => {
  const response = await request.get("/prompts?include_content=true");
  expect(response.ok()).toBe(true);
  const catalog: unknown = await response.json();
  expect(catalog).toMatchObject({
    selector: "filesystem",
    prompts: expect.arrayContaining([
      expect.objectContaining({ key: "summary_chunks", version: expect.stringMatching(/^local-/) }),
    ]),
  });
});

test("reports disabled desktop capture through the real API without a fake recording", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Start recording", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText(/unavailable|disabled/i);
  await expect(page.getByRole("button", { name: "Stop and summarize", exact: true })).toHaveCount(
    0,
  );
});
