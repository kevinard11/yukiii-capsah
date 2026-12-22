import { test, expect } from "@playwright/test";
// Uji iframe juga saat URL lama masih dalam proses pengalihan.
const isEmbedded = (url: string) =>
  /^\/(playground|enjoy)\/capsah\/?$/.test(new URL(url).pathname);
test.use({ launchOptions: { channel: process.env.CHROME_CHANNEL } });
test("Buka lobi, mainkan satu langkah dan lanjutkan", async ({ page }) => {
  const base = process.env.BASE || "http://localhost:5186";
  page.on("pageerror", (e) => console.error(e.message));
  await page.goto(base);
  const board = isEmbedded(page.url())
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
  const chosen = board.locator(".hand button[aria-pressed=true]");
  await expect(chosen.first()).toBeVisible();
  const before = await chosen.evaluateAll((cards) =>
    cards.map((c) => c.getAttribute("aria-label")),
  );
  await board.getByRole("button", { name: /Aturan/ }).click();
  await expect(
    board.getByText("Waktu permainan tetap berjalan."),
  ).toBeVisible();
  await board.getByRole("button", { name: "Tutup", exact: true }).click();
  await expect(chosen).toHaveCount(before.length);
  expect(
    await chosen.evaluateAll((cards) =>
      cards.map((c) => c.getAttribute("aria-label")),
    ),
  ).toEqual(before);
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
  const board = isEmbedded(page.url())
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

test("Aturan Capsah dapat dibaca, dicari, dan ditutup di ponsel dan desktop", async ({
  page,
}) => {
  const base = process.env.BASE || "http://localhost:5186";
  await page.goto(base);
  const board = isEmbedded(page.url())
    ? page.frameLocator('iframe[title="Capsah"]')
    : page;
  await board.getByRole("button", { name: /Aturan/ }).click();
  const guide = board.getByRole("dialog", { name: /Aturan Capsah/ });
  await expect(
    guide.getByText("Cara bermain", { exact: true }).last(),
  ).toBeVisible();
  await guide.getByText("Berikutnya →").click();
  await expect(
    guide.getByRole("heading", { name: "Menyiapkan meja" }),
  ).toBeVisible();
  await guide.getByRole("button", { name: /Kombinasi kartu/ }).click();
  await expect(guide.getByText("8♦", { exact: true }).first()).toBeVisible();
  await page.setViewportSize({ width: 375, height: 667 });
  const search = guide.getByLabel("Cari aturan");
  await search.fill("royal flush");
  await expect(
    guide.getByRole("heading", { name: "BOM royal flush" }),
  ).toBeVisible();
  await search.fill("skip");
  await expect(
    guide.getByRole("heading", { name: "Lewat & suit" }),
  ).toBeVisible();
  await search.fill("tidakditemukan");
  await expect(guide.getByText("0 bab ditemukan")).toBeVisible();
  await guide.getByText("Hapus pencarian").click();
  const select = guide.getByLabel("Pilih bab");
  for (const title of await select.locator("option").allTextContents()) {
    await select.selectOption({ label: title });
    await expect(
      guide.getByRole("heading", {
        name: title.replace(/^\d+\. /, ""),
        exact: true,
      }),
    ).toBeVisible();
    expect(
      await guide
        .locator(".reader")
        .evaluate((el) => el.scrollWidth <= el.clientWidth),
    ).toBe(true);
  }
  await page.keyboard.press("Escape");
  await expect(guide).toHaveCount(0);
});

test("Pilihan BOM royal bergantung pada sakelar BOM meja", async ({ page }) => {
  const base = process.env.BASE || "http://localhost:5186";
  await page.goto(base);
  const board = isEmbedded(page.url())
    ? page.frameLocator('iframe[title="Capsah"]')
    : page;
  const bomb = board.getByRole("checkbox", { name: /^BOM Balas/ });
  const royal = board.getByRole("checkbox", {
    name: /BOM Royal Straight Flush/,
  });
  await expect(bomb).toBeChecked();
  await expect(royal).not.toBeChecked();
  await royal.check();
  await bomb.uncheck();
  await expect(royal).toHaveCount(0);
  await bomb.check();
  await expect(royal).not.toBeChecked();
  await royal.check();
  const request = page.waitForRequest(
    (r) =>
      r.method() === "POST" &&
      r.url().endsWith("/api/capsah-banting") &&
      r.postDataJSON().action === "new",
  );
  await board.getByText("Main dengan bot").click();
  expect((await request).postDataJSON().rules).toMatchObject({
    bomb: true,
    royal_bomb: true,
  });
});
