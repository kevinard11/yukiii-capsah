import { test, expect } from "@playwright/test";
test.use({ launchOptions: { channel: process.env.CHROME_CHANNEL } });
test.beforeEach(async ({ page }) => {
  await page.goto(process.env.BASE || "http://localhost:5186");
  await page.locator("#first").selectOption({ index: 1 });
});

test("Persiapan, dek pribadi lintas kelompok, obrolan dan layar penuh", async ({
  page,
}) => {
  const press = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.getByText("Main dengan bot").click();
  await expect(page.locator(".preparation")).toContainText(/(60|5\d) dtk/);
  await expect(page.getByRole("button", { name: /Petunjuk/ })).toBeVisible();
  await expect(page.getByRole("button", { name: /^Mainkan/ })).toHaveCount(0);
  await press("Layar penuh");
  await expect(
    page.getByRole("button", { name: "Keluar layar penuh" }),
  ).toBeVisible();
  await press("Keluar layar penuh");
  const hand = page.locator(".hand button");
  await press("Susun");
  await hand.first().click();
  await hand.nth(1).click();
  await press("+ Dek baru");
  const deck = (id: number) => page.locator(`[data-deck="${id}"] button`);
  await expect(deck(1)).toHaveCount(2);
  await expect(deck(0)).toHaveCount(11);
  await deck(0).first().click();
  await press("+ Dek baru");
  await expect(deck(2)).toHaveCount(1);
  await expect(deck(0)).toHaveCount(10);
  await expect(hand).toHaveCount(13);
  await press("Selesai");
  for (const [width, height] of [
    [1366, 768],
    [360, 640],
    [667, 375],
  ]) {
    await page.setViewportSize({ width, height });
    await expect
      .poll(() =>
        page.locator(".hand").evaluate((el) => el.scrollWidth - el.clientWidth),
      )
      .toBeLessThanOrEqual(1);
    for (const id of [0, 1, 2])
      await expect(deck(id).last()).toBeInViewport({ ratio: 1 });
  }
  await deck(2).first().click();
  await deck(1).first().click();
  await expect(page.locator(".hand [aria-pressed=true]")).toHaveCount(2);
  await press("Siap");
  await expect(page.getByText("Mainkan (2)")).toBeEnabled();
  await press("Chat");
  await page.getByLabel("Pesan").fill("Ayo main!");
  await press("Kirim");
  await expect(page.getByRole("log")).toContainText("Ayo main!");
  await page.waitForTimeout(700);
  await press("🔥");
  await expect(page.getByRole("log")).toContainText("🔥");
  await press("Tutup");
  const bubble = page.locator(".seat-anchor:has(.seat[title=Anda]) .seat-chat");
  await expect(bubble).toHaveText("Ayo main!");
  await expect(bubble).toHaveText("🔥");
  await expect(bubble).toHaveCount(0);
  await expect(page.locator(".hand [aria-pressed=true]")).toHaveCount(2);
});

test("Tidak perlu scroll halaman pada meja penuh dan enam kartu lawan tertutup", async ({
  page,
}) => {
  await page.locator(".tabs").first().getByText("9", { exact: true }).click();
  await page.locator("#first").selectOption({ index: 1 });
  await page.getByText("Main dengan bot").click();
  await page.getByText("Siap", { exact: true }).click();
  await expect(page.locator(".danger")).toHaveCount(8);
  for (const [width, height] of [
    [1366, 768],
    [390, 844],
    [360, 640],
    [667, 375],
    [844, 390],
  ]) {
    await page.setViewportSize({ width, height });
    await expect
      .poll(() => page.evaluate(() => document.documentElement.scrollHeight))
      .toBeLessThanOrEqual(height);
    await expect
      .poll(() => page.evaluate(() => document.documentElement.scrollWidth))
      .toBeLessThanOrEqual(width);
    await expect(page.locator(".felt")).toBeInViewport({ ratio: 1 });
    await expect(page.locator(".controls")).toBeInViewport({ ratio: 1 });
    expect((await page.locator(".felt").boundingBox())!.height).toBeGreaterThan(
      145,
    );
  }
  await page.locator(".danger").first().click();
  await expect(page.locator(".opponent i")).toHaveCount(6);
  await expect(page.locator(".opponent .card")).toHaveCount(0);
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.locator(".danger").first().click();
  await expect(page.locator(".opponent")).toHaveCount(0);
});

test("Lewat lebih awal pada perangkat bersama menjaga tangan aktif", async ({
  page,
}) => {
  await page.getByText(/Main bergantian/).click();
  const inputs = page.locator(".modal input");
  for (const [i, n] of ["Ana", "Beni", "Cici", "Don"].entries())
    await inputs.nth(i).fill(n);
  await page.getByText("Mulai bergantian").click();
  const press = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await press("Siap");
  await press("Buka");
  await page.locator(".hand button").first().click();
  await press("Mainkan (1)");
  await press("Buka");
  await page.locator(".seat[title=Cici]").click();
  await press("Lewat lebih awal · Cici");
  await expect(page.locator(".seat[title=Cici]")).toContainText("Lewat");
  await expect(page.locator(".hand button")).toHaveCount(13);
  await press("Lewat");
  await expect(page.locator(".handoff")).toContainText("Don");
});

test("Tiga pak kartu tetap muat saat membuat dek dan menyeret kartu antar dek", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 740 });
  await page.locator(".tabs").first().getByText("2", { exact: true }).click();
  await page.locator(".tabs").last().getByText("3", { exact: true }).click();
  await page.locator("#first").selectOption({ index: 1 });
  await page.getByText("Main dengan bot").click();
  await page.getByText("Susun", { exact: true }).click();
  const main = page.locator('[data-deck="0"] button');
  const other = page.locator('[data-deck="1"] button');
  await expect(main).toHaveCount(81);
  await main.first().click();
  await page.getByText("+ Dek baru").click();
  await expect(other).toHaveCount(1);
  await main.first().dragTo(other.first());
  await expect(other).toHaveCount(2);
  await expect(main).toHaveCount(79);
  await expect
    .poll(() =>
      page.locator(".hand").evaluate((el) => el.scrollWidth - el.clientWidth),
    )
    .toBeLessThanOrEqual(1);
  await expect(other.last()).toBeInViewport({ ratio: 1 });
  await expect(page.locator(".felt")).toBeInViewport({ ratio: 1 });
});

test("Balik kartu menyembunyikan nilai dan mempertahankan pilihan", async ({
  page,
}) => {
  await page.getByText("Main dengan bot").click();
  const hand = page.locator(".hand button");
  await hand.first().click();
  const label = await hand.first().getAttribute("aria-label");
  await page.getByText("Balik kartu", { exact: true }).click();
  await expect(hand).toHaveCount(0);
  await expect(page.locator(".handoff .backs")).toBeVisible();
  await page.getByText("Buka kartu", { exact: true }).click();
  await expect(page.locator(".hand [aria-pressed=true]")).toHaveAttribute(
    "aria-label",
    label!,
  );
});

test("Kick tetap terlihat pada meja bot dan menjelaskan syarat voting", async ({
  page,
}) => {
  await page.setViewportSize({ width: 360, height: 640 });
  await page.getByText("Main dengan bot").click();
  const kick = page.getByRole("button", { name: "Kick", exact: true });
  for (const phase of ["prep", "play"]) {
    if (phase === "play") await page.getByText("Siap", { exact: true }).click();
    await expect(kick).toBeInViewport({ ratio: 1 });
    await kick.click();
    await expect(page.getByRole("dialog")).toContainText(
      "Anda bermain dengan bot",
    );
    await expect(page.getByRole("dialog")).toContainText("Buat ruang");
    await page.getByRole("button", { name: "Tutup", exact: true }).click();
  }
});
