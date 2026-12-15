import AxeBuilder from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";

const _MOBILE_VIEWPORT = { width: 375, height: 812 };
const _DESKTOP_VIEWPORT = { width: 1920, height: 1080 };

async function _expectCoreContent(page: Page): Promise<void> {
  await expect(
    page.getByRole("heading", { level: 1, name: "Live conversation summaries" }),
  ).toBeVisible();
  await expect(page.getByRole("tab", { name: "Recording" })).toBeVisible();
  await expect(page.getByRole("tab", { name: "Summary template" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Start recording", exact: true })).toBeVisible();
  const fitsViewport = await page.evaluate(
    () => document.documentElement.scrollWidth <= window.innerWidth,
  );
  expect(fitsViewport).toBe(true);
}

test.describe("Accessibility and responsiveness", () => {
  test("renders a valid main landmark and heading", async ({ page }) => {
    await page.goto("/", { waitUntil: "domcontentloaded" });

    await expect(page.getByRole("main")).toBeVisible();
    await expect(page.getByRole("banner")).toBeVisible();
    await expect(
      page.getByRole("heading", { level: 1, name: "Live conversation summaries" }),
    ).toBeVisible();
  });

  test("has no WCAG A/AA violations in recording and template views", async ({ page }) => {
    test.slow();
    await page.goto("/", { waitUntil: "domcontentloaded" });
    await expect(page.getByRole("button", { name: "Start recording", exact: true })).toBeVisible();
    const tags = ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"];
    expect((await new AxeBuilder({ page }).withTags(tags).analyze()).violations).toEqual([]);
    await page.getByRole("tab", { name: "Summary template" }).click();
    expect((await new AxeBuilder({ page }).withTags(tags).analyze()).violations).toEqual([]);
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
