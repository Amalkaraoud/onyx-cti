import { expect, test } from "@playwright/test";
import { expectAccessible, watchErrors } from "./helpers";

// Runs against a real API started by CI (see .github/workflows/ci.yml).
// E2E_ADMIN_USERNAME / E2E_ADMIN_PASSWORD are throwaway CI values, never production ones.
const user = process.env.E2E_ADMIN_USERNAME;
const password = process.env.E2E_ADMIN_PASSWORD;
test.skip(!process.env.NEXT_PUBLIC_API_URL || !user || !password, "needs a running API and CI credentials");

test("an analyst signs in, reads an explanation, records a decision and sees it audited", async ({ page }) => {
  const errors = watchErrors(page);
  const storageWrites: string[] = [];
  await page.exposeFunction("__storageWrite", (k: string) => storageWrites.push(k));
  await page.addInitScript(() => {
    const original = Storage.prototype.setItem;
    Storage.prototype.setItem = function (k: string, v: string) {
      (window as unknown as { __storageWrite: (k: string) => void }).__storageWrite(k);
      return original.call(this, k, v);
    };
  });

  await page.goto("workspace/");
  await expect(page.getByText(/scoring algorithm/).first()).toBeVisible({ timeout: 60_000 });
  await expect(page.getByText(/synthetic/i).first()).toBeVisible();

  // Public read: the list is scored by the API and every value is reserved for documentation.
  const explain = page.getByRole("button", { name: /^Explain/ }).first();
  await explain.click();
  await expect(page.getByText(/^Observations \(\d+\)$/)).toBeVisible();

  // Sign in with the CI administrator.
  await page.getByText("Analyst sign-in").click();
  await page.getByLabel("Username").fill(user!);
  await page.getByLabel("Password").fill(password!);
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText(/Signed in as/)).toBeVisible();

  // Write: record a decision on the selected indicator.
  await page.getByLabel(/Your confidence/).fill("15");
  await page.getByLabel("Note").fill("End-to-end check from CI");
  await page.getByRole("button", { name: "Record decision" }).click();
  await expect(page.getByText("Decision recorded.")).toBeVisible();

  // Accountability: the administrator sees the write in the audit log.
  await page.getByRole("button", { name: "Refresh" }).click();
  await expect(page.getByRole("cell", { name: "decision.add" }).first()).toBeVisible();

  await expectAccessible(page);
  expect(storageWrites).toEqual([]);
  expect(errors).toEqual([]);
});

test("a wrong password gets a generic error", async ({ page }) => {
  await page.goto("workspace/");
  await page.getByText("Analyst sign-in").click();
  await page.getByLabel("Username").fill(user!);
  await page.getByLabel("Password").fill("not-the-password-123");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("alert").filter({ hasText: /wrong username or password/i })).toBeVisible();
});
