import { test, expect } from "@playwright/test";

test("development proxy only forwards local JSON posts", async ({
  page,
  request,
}) => {
  const origin = "http://127.0.0.1:5173";
  for (const other of ["https://example.invalid", "http://localhost:5173"]) {
    const response = await request.post(origin + "/api/projects", {
      data: {},
      headers: { Origin: other },
    });
    expect(response.status()).toBe(403);
  }
  expect((await request.get(origin + "/src/reader-run.json")).ok()).toBe(false);
  await page.goto(origin);
  await expect(page.getByText(/Offline · Saved/)).toBeVisible();
  await expect(page.getByRole("textbox", { name: "Message" })).toBeEditable();
});
