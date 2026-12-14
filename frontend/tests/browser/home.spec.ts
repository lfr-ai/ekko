import { expect, test } from "./fixtures";

test.describe("App shell", () => {
  test("renders core layout and metadata", async ({ page }) => {
    await page.goto("/", { waitUntil: "domcontentloaded" });
    await expect(page).toHaveTitle("EKKO — Live conversation summaries");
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
      page.getByRole("heading", { level: 1, name: /Live conversation summaries/ }),
    ).toBeVisible();
    await expect(page.getByRole("tab", { name: "Recording" })).toHaveAttribute(
      "aria-selected",
      "true",
    );
    await expect(page.getByRole("button", { name: "Start recording", exact: true })).toBeVisible();
    await expect(page.getByRole("textbox", { name: "Transcript" })).toHaveCount(0);
  });

  test("keeps a single light theme without repository or theme buttons", async ({ page }) => {
    await page.emulateMedia({ colorScheme: "dark" });
    await page.addInitScript(() => localStorage.setItem("theme", "dark"));
    await page.goto("/", { waitUntil: "domcontentloaded" });
    await expect(page.locator("html")).not.toHaveClass(/dark/);
    await expect(page.locator('meta[name="color-scheme"]')).toHaveAttribute("content", "light");
    await expect(page.getByRole("button", { name: /Switch to .* theme/ })).toHaveCount(0);
    await expect(page.getByRole("link", { name: "Source code on GitHub" })).toHaveCount(0);
    await expect(page.getByRole("contentinfo")).toContainText(/may be inaccurate or incomplete/i);
  });

  test("has no top-level JavaScript runtime errors on load", async ({ page }) => {
    const pageErrors: string[] = [];
    page.on("pageerror", (error) => pageErrors.push(error.message));

    await page.goto("/", { waitUntil: "domcontentloaded" });
    await page.getByRole("tab", { name: "Summary template" }).click();
    await expect(page.getByRole("textbox", { name: "Summary template" })).toBeVisible();

    expect(pageErrors).toEqual([]);
  });
});
