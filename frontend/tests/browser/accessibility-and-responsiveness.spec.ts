import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";

const _MOBILE_VIEWPORT = { width: 375, height: 812 };
const _DESKTOP_VIEWPORT = { width: 1920, height: 1080 };

async function _expectCoreContent(page: Page): Promise<void> {
  await expect(
    page.getByRole("heading", { level: 1, name: "Conversation summaries" }),
  ).toBeVisible();
  await expect(page.getByRole("tab", { name: "Summarize" })).toBeVisible();
  await expect(page.getByRole("tab", { name: "Prompts" })).toBeVisible();
  await expect(page.getByRole("textbox", { name: "Transcript" })).toBeVisible();
}

test.describe("Accessibility and responsiveness", () => {
  test("renders a valid main landmark and heading", async ({ page }) => {
    await page.goto("/", { waitUntil: "domcontentloaded" });

    await expect(page.getByRole("main")).toBeVisible();
    await expect(page.getByRole("banner")).toBeVisible();
    await expect(
      page.getByRole("heading", { level: 1, name: "Conversation summaries" }),
    ).toBeVisible();
  });

  test("has no critical accessibility violations in app shell", async ({ page }) => {
    test.slow();
    await page.goto("/", { waitUntil: "domcontentloaded" });
    await expect(page.getByRole("textbox", { name: "Transcript" })).toBeVisible();
    const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa"]).analyze();

    const criticalViolations = results.violations.filter(
      (violation) => violation.impact === "critical",
    );
    expect(criticalViolations).toEqual([]);
  });

  test("renders core content on narrow mobile viewport", async ({ page }) => {
    await page.setViewportSize(_MOBILE_VIEWPORT);
    await page.goto("/", { waitUntil: "domcontentloaded" });

    await _expectCoreContent(page);
  });

  test("keeps core homepage content visible on desktop viewport", async ({ page }) => {
    await page.setViewportSize(_DESKTOP_VIEWPORT);
    await page.goto("/", { waitUntil: "domcontentloaded" });

    await _expectCoreContent(page);
  });
});
