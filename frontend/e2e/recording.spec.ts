import { expect, test } from "@playwright/test";
import { DEFAULT_SUMMARY_TEMPLATE } from "../src/domain/models";

const _TEMPLATE = "## Decisions\nUse concise bullet points.\n## Next steps\nFocus on owners.";

for (const template of [DEFAULT_SUMMARY_TEMPLATE, _TEMPLATE]) {
  test(`streams the complete recording into an automatic summary with the ${template === DEFAULT_SUMMARY_TEMPLATE ? "default" : "custom"} template`, async ({
    page,
  }) => {
    await page.goto("/");
    await page.getByRole("tab", { name: "Summary template" }).click();
    const templateInput = page.getByRole("textbox", { name: "Summary template" });
    await expect(templateInput).toHaveValue(DEFAULT_SUMMARY_TEMPLATE);
    await templateInput.fill(template);
    await page.getByRole("tab", { name: "Recording" }).click();
    await page.getByRole("button", { name: "Start recording", exact: true }).click();
    await expect(page.getByText(/publish the release/i)).toBeVisible();
    const summaryRequest = page.waitForRequest(
      (request) => new URL(request.url()).pathname === "/summarize" && request.method() === "POST",
    );
    await page.getByRole("button", { name: "Stop and summarize", exact: true }).click();
    const request = await summaryRequest;
    expect(request.postDataJSON()).toEqual({
      chunks: [expect.stringMatching(/release notes/i)],
      summary_format_template: template,
    });
    const summary = page.getByRole("region", { name: "Summary", exact: true });
    await expect(summary).toContainText(/release notes/i);
    await expect(page.getByRole("alert")).toHaveCount(0);
    await page.getByRole("tab", { name: "Summary template" }).click();
    await expect(page.getByRole("textbox", { name: "Summary template" })).toHaveValue(template);
    await page.getByRole("tab", { name: "Recording" }).click();
    await expect(summary).toContainText(/release notes/i);
  });
}
