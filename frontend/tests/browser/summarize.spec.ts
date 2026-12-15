import {
  expect,
  FINAL_TRANSCRIPT,
  LIVE_TRANSCRIPT,
  MOCK_SUMMARY,
  SUMMARY_TEMPLATE,
  test,
} from "./fixtures";

test("records live speech and automatically summarizes the final transcript with the template", async ({
  page,
}) => {
  let catalogRequests = 0;
  page.on("request", (request) => {
    if (new URL(request.url()).pathname === "/prompts") catalogRequests++;
  });
  await page.route("**/summarize", async (route) => {
    expect(route.request().postDataJSON()).toEqual({
      chunks: [FINAL_TRANSCRIPT],
      summary_format_template: SUMMARY_TEMPLATE,
    });
    await route.fulfill({ json: { summary: MOCK_SUMMARY } });
  });
  await page.goto("/");
  await page.getByRole("tab", { name: "Summary template" }).click();
  await page.getByRole("textbox", { name: "Summary template" }).fill(SUMMARY_TEMPLATE);
  await page.getByRole("tab", { name: "Recording" }).click();
  await page.getByRole("button", { name: "Start recording", exact: true }).click();
  await expect(page.getByText(LIVE_TRANSCRIPT, { exact: true })).toBeVisible();
  await page.getByRole("tab", { name: "Summary template" }).click();
  await expect(page.getByRole("textbox", { name: "Summary template" })).toBeDisabled();
  await expect(page.getByRole("button", { name: "Reset to default" })).toBeDisabled();
  await page.getByRole("tab", { name: "Recording" }).click();
  await page.getByRole("button", { name: "Stop and summarize", exact: true }).click();
  await expect(page.getByText(MOCK_SUMMARY, { exact: true })).toBeVisible();
  await expect(page.getByText(FINAL_TRANSCRIPT, { exact: true })).toBeVisible();
  await page.getByRole("tab", { name: "Summary template" }).click();
  await expect(page.getByRole("textbox", { name: "Summary template" })).toHaveValue(
    SUMMARY_TEMPLATE,
  );
  await page.getByRole("tab", { name: "Recording" }).click();
  await expect(page.getByText(MOCK_SUMMARY, { exact: true })).toBeVisible();
  expect(catalogRequests).toBe(0);
});

test("retains the finalized transcript when the summary provider fails and permits retry", async ({
  page,
}) => {
  await page.route("**/summarize", (route) =>
    route.fulfill({ status: 503, json: { detail: "The summary provider is unavailable." } }),
  );
  await page.goto("/");
  await page.getByRole("button", { name: "Start recording", exact: true }).click();
  await expect(page.getByText(LIVE_TRANSCRIPT, { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Stop and summarize", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("The summary provider is unavailable.");
  await expect(page.getByText(FINAL_TRANSCRIPT, { exact: true })).toBeVisible();
  await page.route("**/summarize", (route) => route.fulfill({ json: { summary: MOCK_SUMMARY } }));
  await page.getByRole("button", { name: /Retry summary/i }).click();
  await expect(page.getByText(MOCK_SUMMARY, { exact: true })).toBeVisible();
});

test("reports disabled capture instead of pretending to record", async ({ page }) => {
  await page.route("**/stream/start", (route) =>
    route.fulfill({ status: 503, json: { detail: "Audio capture is disabled." } }),
  );
  await page.goto("/");
  await page.getByRole("button", { name: "Start recording", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText(/disabled/i);
  await expect(page.getByRole("button", { name: "Stop and summarize", exact: true })).toHaveCount(
    0,
  );
});
