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
  await page.getByRole("button", { name: "Siap", exact: true }).click();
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
  await page.getByRole("button", { name: "Siap", exact: true }).click();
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
  await page.getByRole("button", { name: "Tutup", exact: true }).click();
  await open.click();
  await page.locator(".hand button").click();
  await page.getByText("Mainkan (1)").click();
  await expect(page.locator(".outcome p")).toHaveText([
    "#1 · Ari",
    "#2 · Citra",
    "#3 · Pecundang · Beni",
  ]);
});

test("Seret beberapa kartu dan sisipkan di celah tanpa menukar", async ({
  page,
}) => {
  await page.goto(process.env.BASE || "http://localhost:5186");
  await page.locator("#first").selectOption({ index: 1 });
  await page.getByText("Main dengan bot").click();
  await page.getByRole("button", { name: "Siap", exact: true }).click();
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

test("Seret ke tepi kosong di kedua ujung tangan", async ({ page }) => {
  await page.goto(process.env.BASE || "http://localhost:5186");
  await page.locator("#first").selectOption({ index: 1 });
  await page.getByText("Main dengan bot").click();
  await page.getByRole("button", { name: "Siap", exact: true }).click();
  const hand = page.locator(".hand");
  const cards = hand.locator("button");
  await expect(cards).toHaveCount(13);
  const order = () =>
    cards.evaluateAll((buttons) =>
      buttons.map((b) => b.getAttribute("aria-label")),
    );
  const original = await order();
  await cards.nth(6).dragTo(hand, { targetPosition: { x: 5, y: 42 } });
  const first = [original[6], ...original.slice(0, 6), ...original.slice(7)];
  await expect.poll(order).toEqual(first);
  await page.getByText("Susun", { exact: true }).click();
  await cards.nth(2).click();
  await cards.nth(0).click();
  const width = await hand.evaluate((el) => el.clientWidth);
  await cards.nth(0).dragTo(hand, { targetPosition: { x: width - 5, y: 42 } });
  await expect
    .poll(order)
    .toEqual([first[1], ...first.slice(3), first[0], first[2]]);
  await cards.nth(11).click();
  await cards.nth(12).click();
  await page.getByRole("button", { name: /Ke awal/ }).click();
  await expect
    .poll(order)
    .toEqual([first[0], first[2], first[1], ...first.slice(3)]);
});

for (const mode of ["auto", "show", "reject"]) {
  test("Penawaran bergantian · " + mode, async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto(process.env.BASE || "http://localhost:5186");
    await page.locator(".tabs").first().getByText("3", { exact: true }).click();
    await page.locator("#first").selectOption({ index: 1 });
    await page
      .locator("#offer-mode")
      .selectOption(mode === "show" ? "show" : "auto");
    await page.getByText(/Main bergantian/).click();
    const inputs = page.locator(".modal input");
    for (const [i, name] of ["Ari", "Beni", "Citra"].entries())
      await inputs.nth(i).fill(name);
    await page.getByText("Mulai bergantian").click();
    await page.getByRole("button", { name: "Siap", exact: true }).click();
    const hand = page.locator(".hand button");
    const button = (name: string) =>
      page.getByRole("button", { name, exact: true });
    await button("Buka").click();
    await hand.nth(5).click();
    await button("Main & tawarkan").click();
    await expect(hand).toHaveCount(17);
    await hand.first().click();
    await button("Kirim tawaran").click();
    const order = mode === "show" ? ["Citra", "Beni"] : ["Beni", "Citra"];
    await page.getByLabel("Pilih pemilih").selectOption({ label: order[0] });
    for (const name of order) {
      await expect(page.locator(".handoff")).toContainText(name);
      await expect(hand).toHaveCount(0);
      await button("Buka").click();
      await expect(page.locator(".offer-panel")).toContainText(
        "Ari menawarkan kartu",
      );
      await expect(page.locator(".offer-card .card")).toHaveCount(1);
      await expect(button("Lewat")).toHaveCount(0);
      await button(
        name === "Citra" && mode === "reject" ? "Tolak" : "Setuju",
      ).click();
    }
    await expect(page.locator(".handoff")).toContainText(
      mode === "show" ? "Ari" : "Beni",
    );
    await expect(page.locator(".play .row strong").first()).toContainText(
      mode === "reject" ? "PUTARAN 1" : "PUTARAN 2",
    );
    await expect(page.locator(".pile")).toHaveCount(mode === "show" ? 0 : 1);
    await page.getByText("Riwayat").click();
    await expect(page.locator(".summary span")).toHaveCount(
      mode === "auto" ? 2 : 1,
    );
    await page.getByText("Putaran 1", { exact: true }).click();
    await expect(page.locator(".modal ol")).toContainText(
      mode === "reject" ? "Menolak tawaran" : "Ari menang putaran",
    );
  });
}

test("Anggota memilih ruang grup dari lobi tanpa mengisi kode", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  const club = {
    code: "TESTGROUP123",
    title: "Teman",
    joined: true,
    owner: false,
    requests: [],
    members: [
      { name: "Dian", score: 8, memberKey: "dian" },
      { name: "Ari", score: 0, memberKey: "ari" },
    ],
  };
  const rooms = ["ROOM000001", "ROOM000002"].map((code, i) => ({
    code,
    host: "Ari",
    occupied: 1,
    capacity: 4,
    seated: i === 0,
  }));
  let joined = "";
  await page.route("**/api/capsah-banting", async (route) => {
    const { action, code } = route.request().postDataJSON();
    if (action === "join") {
      joined = code;
      return route.fulfill({
        json: {
          lobby: true,
          code,
          clubTitle: club.title,
          names: ["Ari", "Dian"],
          players: 4,
        },
      });
    }
    return route.fulfill({
      json: {
        name: "Dian",
        guest: false,
        games: [],
        ranking: [],
        clubs: [{ ...club, rooms: action === "list" ? [] : rooms }],
      },
    });
  });
  await page.routeWebSocket("**/ws/capsah-banting/**", () => {});
  await page.goto(process.env.BASE || "http://localhost:5186");
  await expect(page.locator(".clubs")).toHaveCount(0);
  await page.getByRole("button", { name: "Grup", exact: true }).click();
  await expect(page).toHaveURL(/#grup$/);
  await expect(page.getByText(/Main dengan bot/)).toHaveCount(0);
  const panel = page.locator(".clubs");
  await expect(panel.getByText(club.code)).toBeVisible();
  await panel.getByText("Buat ruang", { exact: true }).click();
  await expect(page.getByText("Level bot")).toHaveCount(0);
  await expect(page.getByText("Buka ruang grup")).toBeVisible();
  await expect(page.locator("#first option")).toHaveText([
    "3 tertinggi",
    "Dian",
    "Ari",
  ]);
  await page.locator("#first").selectOption({ label: "Ari" });
  await expect(page.locator("#first")).toHaveValue("ari");
  await page.getByText("Batal", { exact: true }).click();
  await expect(panel.locator(".room")).toHaveCount(2, { timeout: 10000 });
  await expect(panel.getByText("Kembali ke ruang")).toBeVisible();
  await expect(page.getByPlaceholder("Kode ruang")).toHaveCount(0);
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await panel
    .locator(".room")
    .filter({ hasText: rooms[1].code })
    .getByRole("button", { name: "Gabung" })
    .click();
  await expect(page.locator(".waiting")).toContainText("Ari · Dian");
  expect(joined).toBe(rooms[1].code);
  await page.getByRole("button", { name: "← Grup" }).click();
  await expect(panel).toBeVisible();
  await page.getByRole("button", { name: "← Lobi" }).click();
  await expect(page.getByText(/Main dengan bot/)).toBeVisible();
});
