import { test, expect } from "@playwright/test";
import { readFileSync } from "node:fs";
const env = Object.fromEntries(
  readFileSync("../.env", "utf8")
    .trim()
    .split(/\r?\n/)
    .map((x) => x.split("=")),
);
test("monitoring workflow", async ({ page }) => {
  test.setTimeout(90000);
  await page.setViewportSize({ width: 1500, height: 960 });
  page.on("pageerror", (e) => console.log(e.message));
  await page.goto("http://localhost:3000/");
  await page.getByLabel("Email").fill(env.ADMIN_EMAIL);
  await page.getByLabel("Password", { exact: true }).fill(env.ADMIN_PASSWORD);
  await page.getByText("Sign in", { exact: true }).click();
  await expect(page.getByText("Network overview")).toBeVisible();
  await expect(page.getByText("● Live")).toBeVisible();
  await page.locator(".recharts-area-curve").first().waitFor();
  const stamp = page.getByText(/^Updated /);
  const before = await stamp.innerText();
  await expect(stamp).not.toHaveText(before, { timeout: 25000 });
  await page.getByLabel("Time range").selectOption("15");
  await page.locator(".recharts-area-curve").first().waitFor();
  await page.mouse.move(0, 0);
  await page.screenshot({ path: "../docs/screenshots/overview.png" });
  await page.getByTitle("Devices").click();
  await page.getByPlaceholder("Search devices or metrics").fill("Router");
  await expect(page.getByText(/25 devices/)).toBeVisible();
  await page.locator("td a").first().click();
  await expect(page.getByText(/Uptime/)).toBeVisible();
  await page.getByTitle("Alerts").click();
  await page.getByText("Details", { exact: true }).first().click();
  await page.getByText("Close", { exact: true }).click();
  await page.getByTitle("Analytics").click();
  await expect(page.getByText("Latency in milliseconds")).toBeVisible({
    timeout: 30000,
  });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByTitle("Overview").click();
  await expect(page.getByText("Network overview")).toBeVisible();
  await page.waitForTimeout(500);
  await page.screenshot({ path: "../docs/screenshots/mobile.png" });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await page.getByLabel("Toggle navigation").click();
  await page.getByLabel("Log out").click();
  await expect(page.getByText("Welcome back")).toBeVisible();
});
