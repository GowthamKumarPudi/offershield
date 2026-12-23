import path from "node:path";
import { expect, test } from "@playwright/test";

const SCREENSHOT_DIR = path.resolve(__dirname, "../../docs/screenshots");

test("full desktop flow: empty error, upload notice, example analysis, reset", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");

  await expect(
    page.getByRole("heading", { name: "Spot fake job offers before you pay or reply" }),
  ).toBeVisible();
  await expect(
    page.getByText("Your content is sent to Google's Gemini API."),
  ).toBeVisible();

  await page.waitForTimeout(400);
  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, "home-desktop.png"),
    fullPage: true,
  });

  // Empty submit shows inline validation error.
  await page.getByRole("button", { name: "Check offer" }).click();
  await expect(page.locator("form").getByRole("alert")).toContainText(
    "Please paste a job offer",
  );

  // Upload file tab shows explicit unmasked warning.
  await page.getByRole("tab", { name: "Upload file" }).click();
  await expect(
    page.getByText("Uploaded files reach Gemini unmasked."),
  ).toBeVisible();

  // Switch back, load example scam message, submit to live FastAPI backend.
  await page.getByRole("tab", { name: "Paste text" }).click();
  await page.getByRole("button", { name: "Try an example" }).click();
  await expect(page.locator("#offer-text")).toHaveValue(/registration fee/i);

  await page.getByRole("button", { name: "Check offer" }).click();

  await expect(page.getByText("High risk", { exact: true })).toBeVisible({
    timeout: 15_000,
  });
  await expect(page.getByText("Warning signs found")).toBeVisible();
  await expect(page.getByText("1930")).toBeVisible();
  await expect(page.getByText("cybercrime.gov.in")).toBeVisible();
  await expect(page.getByText("Your message with highlights")).toBeVisible();

  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, "result-high-risk.png"),
    fullPage: true,
  });

  // Reset returns to empty form.
  await page.getByRole("button", { name: "Check another" }).click();
  await expect(page.locator("#offer-text")).toBeVisible();
});

test("safe negated offer returns low risk without claiming genuine", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");

  await page.locator("#offer-text").fill(
    "Thank you for completing two technical interviews. No registration fee is required at any stage. Reply to careers@infosys.com within five business days.",
  );
  await page.getByRole("button", { name: "Check offer" }).click();

  await expect(page.getByText("Low risk", { exact: true })).toBeVisible({
    timeout: 15_000,
  });
  await expect(page.getByText("No major warning signs found.")).toBeVisible();
  await expect(page.getByText("does not prove the offer is real")).toBeVisible();
});

test("mobile 360px has no horizontal overflow and dark mode works", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 800 });
  await page.goto("/");

  const lightOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth <= document.documentElement.clientWidth,
  );
  expect(lightOverflow).toBe(true);

  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, "home-mobile-360.png"),
    fullPage: true,
  });

  await page.getByRole("button", { name: "Switch to dark mode" }).click();
  await expect(page.locator("html")).toHaveClass(/dark/);

  const darkOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth <= document.documentElement.clientWidth,
  );
  expect(darkOverflow).toBe(true);

  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, "home-dark-360.png"),
    fullPage: true,
  });
});

test("how it works page renders checks, weights, and limits", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/how-it-works");

  await expect(
    page.getByRole("heading", { name: "How OfferShield works" }),
  ).toBeVisible();
  await expect(page.getByText("Starting scoring weights")).toBeVisible();
  await expect(page.getByText("Important limits")).toBeVisible();

  await page.screenshot({
    path: path.join(SCREENSHOT_DIR, "how-it-works.png"),
    fullPage: true,
  });
});
