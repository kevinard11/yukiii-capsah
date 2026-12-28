import { test, expect } from "@playwright/test";
import { randomUUID } from "node:crypto";
test.use({ launchOptions: { channel: process.env.CHROME_CHANNEL } });
test("Dua sesi KevInside bergabung dan menyaksikan giliran yang sama", async ({
  browser,
}) => {
  test.skip(!process.env.CAPSAH_TEST_AUTH, "Khusus KevInside dan DB uji lokal");
  const base = "http://localhost:5199";
  async function enter() {
    const context = await browser.newContext();
    const username = "cap" + randomUUID().slice(0, 8),
      password = randomUUID() + "Xy1!";
    const api = async (path: string, data: unknown) =>
      context.request.post(base + path, { headers: { Origin: base }, data });
    const signup = await api("/signup", {
      username,
      password,
      email: username + "@example.com",
      profile: {},
    });
    expect(signup.status()).toBe(201);
    const login = await api("/login", { username, password });
    expect(login.status()).toBe(200);
    const page = await context.newPage();
    await page.goto(base + "/dashboard/capsah");
    const frame = page.frameLocator('iframe[title="Capsah"]');
    await expect(frame.getByText(username, { exact: true })).toBeVisible();
    return frame;
  }
  const a = await enter(),
    b = await enter();
  await a.locator(".tabs").first().getByText("2", { exact: true }).click();
  await a.locator("#first").selectOption({ index: 1 });
  await a.getByText("Buat ruang").click();
  const code = await a.locator(".waiting h2").last().innerText();
  await b.getByPlaceholder("Kode ruang").fill(code);
  await b.getByText("Gabung").click();
  await a.getByRole("button", { name: "Siap", exact: true }).click();
  await b.getByRole("button", { name: "Siap", exact: true }).click();
  await expect(a.locator(".hand button")).toHaveCount(27);
  await expect(b.locator(".hand button")).toHaveCount(27);
  // Tunggu kedua sesi keluar dari persiapan agar petunjuk berlaku untuk giliran aktif.
  await expect(a.locator(".turn")).toHaveText("Giliran Anda");
  await expect(b.locator(".turn")).toBeVisible();
  const pending = b.locator(".hand button").first();
  const label = await pending.getAttribute("aria-label");
  await pending.click();
  await a.getByText("Petunjuk").click();
  await a.getByText("Mainkan").click();
  await expect(b.locator(".turn")).toHaveText("Giliran Anda");
  await expect(b.locator(".hand [aria-pressed=true]")).toHaveAttribute(
    "aria-label",
    label!,
  );
  await expect(
    b.getByRole("button", { name: "Stop", exact: true }),
  ).toHaveCount(0);
  await a.getByRole("button", { name: "Stop", exact: true }).click();
  await a.getByText("Ya, hentikan").click();
  for (const frame of [a, b]) {
    await expect(frame.getByText("Permainan dihentikan pemilik")).toBeVisible();
  }
});
