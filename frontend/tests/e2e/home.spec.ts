import { expect, test } from "@playwright/test";

test.describe("App shell", () => {
  test("renders core layout and metadata", async ({ page }) => {
    await page.goto("/", { waitUntil: "domcontentloaded" });
    await expect(page).toHaveTitle("Ekko — Conversation summaries");
    await expect(page).toHaveURL(/\/$/);

    const lang = await page.locator("html").getAttribute("lang");
    expect(lang).toBe("en");

    await expect(page.locator('meta[name="viewport"]')).toHaveAttribute(
      "content",
      /width=device-width/,
    );
  });

  test("renders primary homepage content", async ({ page }) => {
    await page.goto("/", { waitUntil: "domcontentloaded" });
    await expect(
      page.getByRole("heading", { level: 1, name: "Conversation summaries" }),
    ).toBeVisible();
    await expect(page.getByRole("tab", { name: "Summarize" })).toHaveAttribute(
      "aria-selected",
      "true",
    );
    await expect(page.getByRole("textbox", { name: "Transcript" })).toBeVisible();
  });

  test("toggles the color theme", async ({ page }) => {
    await page.goto("/", { waitUntil: "domcontentloaded" });
    const html = page.locator("html");
    const initiallyDark = (await html.getAttribute("class"))?.includes("dark") ?? false;

    await page.getByRole("button", { name: /Switch to (light|dark) theme/ }).click();

    if (initiallyDark) {
      await expect(html).not.toHaveClass(/dark/);
    } else {
      await expect(html).toHaveClass(/dark/);
    }
  });

  test("has no top-level JavaScript runtime errors on load", async ({ page }) => {
    const pageErrors: string[] = [];
    page.on("pageerror", (error) => pageErrors.push(error.message));

    await page.goto("/", { waitUntil: "domcontentloaded" });
    await page.getByRole("tab", { name: "Prompts" }).click();
    await expect(page.getByRole("heading", { name: "Prompt catalog", exact: true })).toBeVisible();

    expect(pageErrors).toEqual([]);
  });
});
