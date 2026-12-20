import { test, expect } from "@playwright/test";
test.use({ launchOptions: { channel: process.env.CHROME_CHANNEL } });
test("Bergantian, petunjuk, susunan privat dan riwayat", async ({ page }) => {
  await page.goto(process.env.BASE || "http://localhost:5186");
  await page.locator(".tabs").first().getByText("2", { exact: true }).click();
  await page.locator("#first").selectOption({ index: 1 });
  await page.getByText(/Main bergantian/).click();
  const inputs = page.locator("dialog input,.modal input");
  await inputs.nth(0).fill("Aria");
  await inputs.nth(1).fill("Budi");
  await page.getByText("Mulai bergantian").click();
  const hand = page.locator(".hand button");
  const open = page.getByRole("button", { name: "Buka", exact: true });
  await expect(open).toBeVisible();
  await expect(hand).toHaveCount(0);
  await open.click();
  await expect(hand).toHaveCount(27);
  const first = await hand.first().getAttribute("aria-label");
  await page.getByText("Susun", { exact: true }).click();
  await hand.first().click();
  await page.getByText("Pindahkan (1)").click();
  await hand.nth(5).click();
  await expect(hand.nth(4)).toHaveAttribute("aria-label", first!);
  await page.getByText("Selesai", { exact: true }).click();
  await page.getByText("Angka", { exact: true }).click();
  await page.getByText("↶ Kembali").click();
  await expect(hand.nth(4)).toHaveAttribute("aria-label", first!);
  await hand.first().click();
  const selected = page.locator(".hand [aria-pressed=true]");
  await page.getByText("✧ Petunjuk", { exact: true }).click();
  await page.getByText("Petunjuk lain").waitFor();
  const suggestion = await selected.allTextContents();
  await page.getByText("Petunjuk lain").click();
  await expect.poll(() => selected.allTextContents()).not.toEqual(suggestion);
  await page.getByText("Matikan petunjuk").click();
  await expect(hand.first()).toHaveAttribute("aria-pressed", "true");
  await page.getByText("Mainkan (1)").click();
  await expect(page.locator(".handoff")).toContainText("Budi");
  await expect(hand).toHaveCount(0);
  await page.getByText("Riwayat").click();
  await expect(page.locator(".summary span")).toHaveCount(1);
  await page.locator(".modal button.full").first().click();
  await expect(page.locator(".modal li")).toContainText("Aria");
  await page.getByRole("button", { name: "Tutup" }).click();
  await open.click();
  await page.getByRole("button", { name: "Lewat", exact: true }).click();
  await expect(page.locator(".handoff")).toContainText("Aria");
  await open.click();
  await expect(hand.nth(3)).toHaveAttribute("aria-label", first!);
});

test("WARIS berpindah ke pemain pilihan dengan tangan tertutup", async ({
  page,
}) => {
  const base = process.env.BASE || "http://localhost:5186";
  await page.goto(base);
  await page.locator(".tabs").first().getByText("3", { exact: true }).click();
  await page.locator("#first").selectOption({ index: 1 });
  const waris = page.getByRole("checkbox", { name: /WARIS/ });
  await expect(waris).not.toBeChecked();
  await waris.check();
  await page.getByText("Edit dek").click();
  // Sisakan tiga kartu supaya setiap pemain hanya memegang satu kartu.
  await page.locator(".deck button").evaluateAll((buttons) => {
    buttons.slice(3).forEach((button) => (button as HTMLButtonElement).click());
  });
  await page.getByRole("button", { name: "Tutup", exact: true }).click();
  await page.getByText(/Main bergantian/).click();
  const names = page.locator(".modal input");
  for (const [i, name] of ["Ari", "Beni", "Citra"].entries())
    await names.nth(i).fill(name);
  await page.getByText("Mulai bergantian").click();
  const open = page.getByRole("button", { name: "Buka", exact: true });
  await open.click();
  await page.locator(".hand button").click();
  await page.getByText("Mainkan (1)").click();
  for (const name of ["Beni", "Citra"]) {
    await expect(page.locator(".handoff")).toContainText(name);
    await open.click();
    await page.getByRole("button", { name: "Lewat", exact: true }).click();
  }
  await expect(page.locator(".handoff")).toContainText("Ari");
  await page.getByText("Buka WARIS").click();
  await expect(page.locator(".waris-choices button")).toHaveCount(2);
  await page.locator(".waris-choices").getByText(/Citra/).click();
  await expect(page.locator(".handoff")).toContainText("Citra");
  await expect(page.locator(".hand button")).toHaveCount(0);
  await expect(page.getByText("PUTARAN 2", { exact: true })).toBeVisible();
  await page.getByText("Riwayat").click();
  await page.locator(".modal button.full").first().click();
  await expect(page.locator(".modal ol")).toContainText("WARIS → Citra");
});

test("Seret beberapa kartu dan sisipkan di celah tanpa menukar", async ({
  page,
}) => {
  await page.goto(process.env.BASE || "http://localhost:5186");
  await page.locator("#first").selectOption({ index: 1 });
  await page.getByText("Main dengan bot").click();
  const hand = page.locator(".hand button");
  await expect(hand).toHaveCount(13);
  const labels = () =>
    hand.evaluateAll((cards) => cards.map((c) => c.getAttribute("aria-label")));
  const original = await labels();
  await page.getByText("Susun", { exact: true }).click();
  await hand.nth(5).click();
  await hand.nth(3).click();
  await hand.nth(3).dragTo(hand.nth(1), { targetPosition: { x: 6, y: 20 } });
  const expected = [
    original[0],
    original[3],
    original[5],
    original[1],
    original[2],
    original[4],
    ...original.slice(6),
  ];
  await expect.poll(labels).toEqual(expected);
  await hand.nth(1).click();
  await hand.nth(2).click();
  await page.getByText("Pindahkan (2)").click();
  await page.getByText("Ke akhir").click();
  await expect
    .poll(labels)
    .toEqual([expected[0], ...expected.slice(3), expected[1], expected[2]]);
});
