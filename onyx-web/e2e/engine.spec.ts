import { expect, test } from "@playwright/test";
import { expectAccessible, watchErrors } from "./helpers";

test.describe("the Python engine in the browser", () => {
  test("recomputes edited evidence in the Signal Lab under the site's CSP @mobile", async ({ page }) => {
    const errors = watchErrors(page);
    await page.goto("lab/?scenario=same-start-divergent&edit=1");
    await expect(page.getByText("Synthetic scenario.")).toBeVisible();
    const editor = page.locator("#editor-panel");
    await editor.getByRole("checkbox").nth(1).uncheck();
    await page.getByRole("button", { name: "Recalculate with the Python engine" }).click();
    await expect(page.getByText(/Python engine ready: onyx_core intel \d+\.\d+\.\d+/)).toBeVisible({ timeout: 60_000 });
    await expect(page.getByRole("heading", { name: /\(edited\)/ }).first()).toBeVisible({ timeout: 60_000 });
    await expectAccessible(page);
    expect(errors).toEqual([]);
  });

  test("shows copies counted once", async ({ page }) => {
    await page.goto("lab/?scenario=copies-vs-independent");
    const first = page.getByRole("article", { name: /198\.51\.100\.7/ });
    await expect(first.getByText("Feeds mentioning it")).toBeVisible();
    await expect(first.locator("dd").nth(1)).toHaveText("5");
    await expect(first.locator("dd").nth(2)).toHaveText("1");
  });

  test("lets the chart be read with the keyboard", async ({ page }) => {
    await page.goto("lab/");
    const chart = page.getByRole("img", { name: /Confidence over time/ });
    await chart.focus();
    await page.keyboard.press("Home");
    await expect(page.getByText(/^Score on /).first()).toBeVisible();
    await page.keyboard.press("Escape");
    await expect(page.getByText("Score now").first()).toBeVisible();
  });

  test("compares two groups", async ({ page }) => {
    // Works with any dataset: open the first group, compare with the first other group offered.
    await page.goto("actors/");
    await page.locator("tbody tr a").first().click();
    await expect(page).toHaveURL(/actors\/view\/\?id=G\d+/);
    await page.getByLabel("Other group").selectOption({ index: 1 });
    await page.getByRole("button", { name: "Compare with the Python engine" }).click();
    await expect(page.getByText("Weighted similarity").last()).toBeVisible({ timeout: 60_000 });
  });
});
