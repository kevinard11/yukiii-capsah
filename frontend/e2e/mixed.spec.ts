import { test, expect } from "@playwright/test";
test.use({ launchOptions: { channel: process.env.CHROME_CHANNEL } });

test("Pair dari dua dek fisik dan dua tumpukan bisa dimainkan", async ({
  page,
}) => {
  await page.goto(process.env.BASE || "http://localhost:5186");
  await page.locator(".tabs").first().getByText("2", { exact: true }).click();
  await page.locator(".tabs").last().getByText("3", { exact: true }).click();
  await page.locator("#first").selectOption({ index: 1 });
  const press = (name: string) =>
    page.getByRole("button", { name, exact: true }).click();
  await page.getByText("Main dengan bot").click();
  const main = page.locator('[data-deck="0"] button');
  await expect(main).toHaveCount(81);
  const labels = await main.evaluateAll((nodes) =>
    nodes.map((n) => n.getAttribute("aria-label")!),
  );
  const pair = labels.flatMap((a, i) =>
    labels
      .slice(i + 1)
      .filter(
        (b) =>
          !a.startsWith("JK") &&
          a.split(" dek ")[0].slice(0, -1) ===
            b.split(" dek ")[0].slice(0, -1) &&
          a.at(-1) !== b.at(-1),
      )
      .map((b) => [a, b]),
  )[0];
  await press("Susun");
  await press(pair[0]);
  await press("+ Dek baru");
  await expect(page.locator('[data-deck="1"] button')).toHaveCount(1);
  await press(pair[0]);
  await press(pair[1]);
  await press("Selesai");
  await expect(page.locator(".hand [aria-pressed=true]")).toHaveCount(2);
  await press("Siap");
  await press("Mainkan (2)");
  await expect(page.locator(".hand button")).toHaveCount(79);
});
