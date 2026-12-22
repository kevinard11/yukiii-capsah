import { test, expect } from "@playwright/test";
test.use({ launchOptions: { channel: process.env.CHROME_CHANNEL } });
test("Saran tamu dari lobi dan meja tetap privat", async ({
  page,
  browser,
}) => {
  const url = process.env.BASE || "http://localhost:5186";
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(url);
  const press = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  const message = "Usulan meja " + Date.now();
  await press("Saran");
  await page.locator("#suggestion-text").fill(message);
  await press("Kirim saran");
  await expect(page.getByText(message)).toBeVisible();
  await expect(page.getByText("Masuk", { exact: true })).toHaveCount(0);
  await press("Tutup saran");
  await page.locator("#first").selectOption({ index: 1 });
  await page.getByText("Main dengan bot").click();
  await press("Siap");
  await page.getByText("Petunjuk").first().click();
  const chosen = page.locator(".hand [aria-pressed=true]");
  await expect(chosen.first()).toBeVisible();
  const count = await chosen.count();
  await press("Saran");
  await expect(page.getByText(message)).toBeVisible();
  await page.locator("#suggestion-text").fill("Saat bermain");
  await press("Kirim saran");
  await expect(page.getByText("Saat bermain", { exact: true })).toBeVisible();
  await press("Tutup saran");
  await expect(page.locator(".hand [aria-pressed=true]")).toHaveCount(count);
  const other = await browser.newPage();
  await other.goto(url);
  await other.getByRole("button", { name: "Saran", exact: true }).click();
  await expect(other.getByText("Belum ada saran di sini.")).toBeVisible();
  await other.close();
});
