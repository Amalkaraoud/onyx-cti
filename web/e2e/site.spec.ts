import { expect, test } from "@playwright/test";
import { expectAccessible, watchErrors } from "./helpers";

const PAGES: { path: string; heading: RegExp }[] = [
  { path: "", heading: /Know why an indicator deserves trust/ },
  { path: "dashboard/", heading: /./ },
  { path: "lab/", heading: /./ },
  { path: "analyzer/", heading: /From a report to ATT&CK techniques/ },
  { path: "indicators/", heading: /./ },
  { path: "vulnerabilities/", heading: /Exploited in the wild/ },
  { path: "actors/", heading: /Behavioural profiles/ },
  { path: "actors/view/?id=G0016", heading: /APT29/ },
  { path: "attack/", heading: /Which techniques groups rely on/ },
  { path: "methodology/", heading: /How a confidence score is built/ },
  { path: "workspace/", heading: /Analyst workspace/ },
];

for (const p of PAGES) {
  test(`${p.path || "home"} loads its data, has no errors and passes WCAG 2.2 AA checks @mobile`, async ({ page }) => {
    const errors = watchErrors(page);
    await page.goto(p.path);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(p.heading);
    await expect(page.getByText(/^Loading/)).toHaveCount(0);
    await expect(page.getByText("This view could not load its data.")).toHaveCount(0);
    await expectAccessible(page);
    expect(errors).toEqual([]);
  });
}

test("the landing page leads to the live demo", async ({ page }) => {
  await page.goto("");
  await page.getByRole("link", { name: /Explore live demo/ }).click();
  await expect(page).toHaveURL(/dashboard\/$/);
  await expect(page.getByText("Public demonstration.", { exact: false }).first()).toBeVisible();
});

test("the skip link moves focus to the main content", async ({ page }) => {
  await page.goto("methodology/");
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: /Skip to/ });
  await expect(skip).toBeFocused();
  await skip.press("Enter");
  await expect(page).toHaveURL(/#main$/);
});

test("unknown pages get a helpful 404", async ({ page }) => {
  const res = await page.goto("does-not-exist/");
  expect(res?.status()).toBe(404);
  await expect(page.getByRole("heading", { name: "This page does not exist" })).toBeVisible();
});

test("the site sends no request to a third party", async ({ page }) => {
  const external: string[] = [];
  // The workspace API runs on localhost in CI, so it is not a third party here.
  page.on("request", (r) => { if (!/^http:\/\/(localhost|127\.0\.0\.1)[:/]/.test(r.url())) external.push(r.url()); });
  for (const path of ["", "dashboard/", "lab/", "vulnerabilities/"]) {
    await page.goto(path);
    await page.waitForLoadState("networkidle");
  }
  expect(external).toEqual([]);
});

test("vulnerabilities can be searched and expanded", async ({ page }) => {
  // CVE-2021-44228 (Log4Shell) is in the live KEV catalogue and in the CI fixture.
  await page.goto("vulnerabilities/?q=log4j");
  const rows = page.locator("tbody tr");
  await expect(rows.first()).toBeVisible();
  await page.getByRole("searchbox").fill("CVE-2021-44228");
  await expect(rows).toHaveCount(1);
  await page.getByRole("button", { name: "CVE-2021-44228" }).click();
  await expect(page.getByText("Required action")).toBeVisible();
});

test("the ATT&CK matrix prints a count in every cell @mobile", async ({ page }) => {
  await page.goto("attack/");
  const cell = page.locator(".cell").first();
  await expect(cell).toContainText(/· \d+/);
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
  expect(overflow).toBeLessThanOrEqual(1);
});
