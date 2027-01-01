import { test, expect } from "@playwright/test";

test.use({ viewport: { width: 390, height: 844 } });
for (const { path, trigger, last } of [
  { path: "/", trigger: "Menu", last: "Evaluation lab" },
  { path: "/#lab/reader", trigger: "Lab menu", last: "Back to workspace" },
]) {
  test(
    trigger + " contains keyboard focus, restores it and resets on resize",
    async ({ page }) => {
      await page.goto(path);
      const toggle = page.getByRole("button", { name: trigger, exact: true });
      const message = page.getByRole("textbox", { name: "Message" });
      if (path === "/") await message.fill("Keep this draft");
      await toggle.focus();
      await page.keyboard.press("Enter");
      const drawer = page.getByRole("dialog", { name: trigger });
      const close = drawer.getByRole("button", { name: "Close navigation" });
      await expect(close).toBeFocused();
      await expect(
        toggle.or(page.locator("main[inert] .hamburger")),
      ).toHaveAttribute("aria-expanded", "true");
      await page.keyboard.press("Shift+Tab");
      await expect(
        drawer.getByRole("button", { name: last, exact: true }),
      ).toBeFocused();
      await page.keyboard.press("Tab");
      await expect(close).toBeFocused();
      await page.keyboard.press("Escape");
      await expect(toggle).toBeFocused();
      await expect(toggle).toHaveAttribute("aria-expanded", "false");
      await toggle.click();
      await page.mouse.click(365, 300);
      await expect(toggle).toBeFocused();
      await toggle.click();
      await page.setViewportSize({ width: 1280, height: 800 });
      await expect(drawer).toHaveCount(0);
      await expect(page.locator("aside:visible")).toBeVisible();
      await expect(page.locator("main[inert]")).toHaveCount(0);
      await page.setViewportSize({ width: 390, height: 844 });
      await expect(toggle).toHaveAttribute("aria-expanded", "false");
      if (path === "/") await expect(message).toHaveValue("Keep this draft");
    },
  );
}

test("choosing an item dismisses the drawer and leaves focus in the destination", async ({
  page,
}) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Menu", exact: true }).press("Enter");
  await page
    .getByRole("button", { name: "Evaluation lab", exact: true })
    .press("Enter");
  const toggle = page.getByRole("button", { name: "Lab menu" });
  await expect(toggle).toBeFocused();
  await toggle.press("Enter");
  await page
    .getByRole("button", { name: "Evaluations", exact: true })
    .press("Enter");
  await expect(
    page.getByRole("heading", { name: "Evaluations", exact: true }),
  ).toBeVisible();
  await expect(toggle).toBeFocused();
});
