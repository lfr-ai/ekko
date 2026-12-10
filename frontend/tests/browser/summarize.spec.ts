import { expect, test } from "./fixtures";

test("summarizes pasted text and renders provider failures", async ({ page }) => {
  await page.route("**/summarize", async (route) => {
    expect(route.request().postDataJSON()).toEqual({
      chunks: ["A synthetic transcript."],
    });
    await route.fulfill({ json: { summary: "A synthetic summary." } });
  });
  await page.goto("/");
  await page.getByRole("textbox", { name: "Transcript" }).fill("A synthetic transcript.");
  await page.getByRole("button", { name: "Summarize", exact: true }).click();
  await expect(page.getByText("A synthetic summary.", { exact: true })).toBeVisible();

  await page.route("**/summarize", (route) =>
    route.fulfill({ status: 503, json: { detail: "The summary provider is unavailable." } }),
  );
  await page.getByRole("button", { name: "Summarize", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("The summary provider is unavailable.");
  await expect(page.getByText("A synthetic summary.", { exact: true })).toHaveCount(0);
});

test("lists prompts and reveals their content on demand", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("tab", { name: "Prompts" }).click();

  const prompts = page.getByRole("list", { name: "Prompts" }).getByRole("listitem");
  await expect(prompts).toHaveCount(2);
  await expect(prompts.first().locator("pre")).toHaveCount(0);

  await page.getByRole("switch", { name: "Show content" }).click();
  await expect(prompts.first().locator("pre")).toBeVisible();
  await expect(prompts.first()).toContainText("v3");
  await expect(page.getByRole("alert")).toHaveCount(0);
});
