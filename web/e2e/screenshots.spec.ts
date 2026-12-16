import { expect, test } from "@playwright/test";

// Captures the screenshots used in the README and docs. Run with SCREENSHOTS=1.
// CI uploads them as the "screenshots" artifact; Finalize-ONYX.ps1 (kept outside the repository)
// copies them into docs/images in a signed commit.
test.skip(!process.env.SCREENSHOTS, "screenshots are only taken on request");

const OUT = "screenshots";
const SHOTS: [string, string][] = [
  ["", "home"],
  ["dashboard/", "overview"],
  ["lab/?scenario=same-start-divergent", "signal-lab-divergence"],
  ["lab/?scenario=copies-vs-independent", "signal-lab-copies"],
  ["actors/view/?id=G0016", "group"],
  ["attack/", "attack-matrix"],
];

for (const [path, name] of SHOTS) {
  test(`screenshot ${name}`, async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    await page.waitForTimeout(1200); // let entrance animations finish
    await page.screenshot({ path: `${OUT}/${name}.png` });
  });
}

test("screenshot workspace", async ({ page }) => {
  test.skip(!process.env.NEXT_PUBLIC_API_URL, "needs a running API");
  await page.setViewportSize({ width: 1280, height: 1100 });
  await page.goto("workspace/");
  await expect(page.getByText(/scoring algorithm/)).toBeVisible({ timeout: 60_000 });
  await page.getByRole("button", { name: /^Explain/ }).first().click();
  await expect(page.getByText(/^Observations \(\d+\)$/)).toBeVisible();
  await page.waitForTimeout(800);
  await page.screenshot({ path: `${OUT}/workspace.png`, fullPage: true });
});
