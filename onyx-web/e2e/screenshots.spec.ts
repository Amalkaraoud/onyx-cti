import { test } from "@playwright/test";

// Captures the screenshots used in the documentation. Run with SCREENSHOTS=1.
test.skip(!process.env.SCREENSHOTS, "screenshots are only taken on request");

const SHOTS: [string, string][] = [
  ["", "home"], ["dashboard/", "overview"], ["lab/?scenario=same-start-divergent", "signal-lab-divergence"],
  ["lab/?scenario=copies-vs-independent", "signal-lab-copies"], ["actors/view/?id=G0016", "group"],
  ["attack/", "attack-matrix"], ["methodology/", "methodology"],
];

test("screenshot signal-lab-chart", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 900 });
  await page.goto("lab/?scenario=same-start-divergent");
  const chart = page.getByRole("img", { name: /Confidence over time/ });
  await chart.scrollIntoViewIfNeeded();
  await page.waitForTimeout(1200);
  await chart.screenshot({ path: "screenshots/signal-lab-chart.png" });
});

for (const [path, name] of SHOTS) {
  test(`screenshot ${name}`, async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto(path);
    await page.waitForLoadState("networkidle");
    await page.waitForTimeout(1200); // let entrance animations finish
    await page.screenshot({ path: `screenshots/${name}.png`, fullPage: false });
  });
}
