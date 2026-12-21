import { test, expect } from "@playwright/test";
test.use({ launchOptions: { channel: process.env.CHROME_CHANNEL } });
test("Buka lobi, mainkan satu langkah dan lanjutkan", async ({ page }) => {
  const base = process.env.BASE || "http://localhost:5186";
  page.on("pageerror", (e) => console.error(e.message));
  await page.goto(base);
  const board = base.includes("/enjoy")
    ? page.frameLocator('iframe[title="Capsah"]')
    : page;
  await expect(board.getByText("Main dengan bot")).toBeEnabled({
    timeout: 8000,
  });
  await board.locator("#first").selectOption({ index: 1 });
  await board.getByText("Main dengan bot").click();
  await board.getByRole("button", { name: "Siap", exact: true }).click();
  await expect(board.locator(".hand button")).toHaveCount(13, {
    timeout: 5000,
  });
  await board.getByText("Riwayat").click();
  await expect(board.locator(".discarded")).toContainText(
    "Dibuang otomatis · 2",
  );
  await expect(board.locator(".discarded span")).toHaveCount(2);
  await expect(board.locator(".discarded")).toContainText("Joker merah");
  await expect(board.locator(".discarded")).toContainText("Joker hitam");
  await board.getByRole("button", { name: "Tutup", exact: true }).click();
  await board.getByText("Petunjuk").click();
  await expect(board.locator(".gold").last()).toBeEnabled();
  await board.getByText("Mainkan").click();
  await expect(board.locator(".pile")).toBeVisible();
  await board.getByText("← Lobi").click();
  await board.getByText("Permainan terakhir").click();
  await board
    .getByText(/Lanjut/)
    .first()
    .click();
  await expect(board.locator(".hand")).toBeVisible();
});
test("Editor dek di ponsel membagi 162 kartu untuk lima pemain", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto(process.env.BASE || "http://localhost:5186");
  const board = (process.env.BASE || "").includes("/enjoy")
    ? page.frameLocator('iframe[title="Capsah"]')
    : page;
  await board.locator(".tabs").first().getByText("5", { exact: true }).click();
  await board.locator(".tabs").last().getByText("3", { exact: true }).click();
  await expect(board.locator(".deal")).toContainText("32 per pemain");
  await board.getByText("Edit dek").click();
  await board
    .getByLabel("Cara membuang sisa")
    .selectOption({ label: "Buang kartu acak" });
  await expect(board.locator(".deal")).toContainText("2 kartu dibuang acak");
  await board.getByLabel("Buang sisa otomatis").uncheck();
  await board.locator(".deck").first().getByText("JK merah").click();
  await board.locator(".deck").last().getByText("JK hitam").click();
  await expect(board.locator('.deck [aria-pressed="true"]')).toHaveCount(2);
  await expect(board.locator(".discarded .red")).toContainText("Joker merah");
  await board.getByRole("button", { name: "Tutup", exact: true }).click();
  await board.getByText("Main dengan bot").click();
  await board.getByRole("button", { name: "Siap", exact: true }).click();
  await expect(board.locator(".hand button")).toHaveCount(32);
  await board.getByText("Riwayat").click();
  await expect(board.locator(".discarded span")).toHaveText([
    "Dek 1 Joker merah",
    "Dek 3 Joker hitam",
  ]);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
});
