import { expect, test } from "@playwright/test";
import { watchErrors } from "./helpers";

// Runs the real SciBERT model in the browser. Skipped when the site was built without it.
test("the analyzer suggests a technique and extracts an indicator", async ({ page }) => {
  test.setTimeout(240_000);
  const errors = watchErrors(page);
  await page.goto("analyzer/");
  const head = await page.request.head("model/model_quantized.onnx");
  test.skip(!head.ok() && !process.env.ONYX_REQUIRE_MODEL, "built without the model");
  await page.getByLabel("Confidence threshold").selectOption("0.7");
  await page.getByRole("button", { name: "Analyze report" }).click();
  await expect(page.getByRole("link", { name: "T1003.001" })).toBeVisible({ timeout: 200_000 });
  await expect(page.getByRole("link", { name: "T1566.001" })).toBeVisible();
  await expect(page.getByText("https://update.example.com/a", { exact: true })).toBeVisible();
  expect(errors).toEqual([]);
});
