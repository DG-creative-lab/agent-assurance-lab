import { test, expect } from "@playwright/test";

const demo = "http://127.0.0.1:18767";
const violations = new WeakMap<import("@playwright/test").Page, string[]>();
test.beforeEach(async ({ page, context, baseURL }) => {
  const errors: string[] = [];
  violations.set(page, errors);
  page.on("pageerror", (e) => errors.push(e.message));
  await context.route("**/*", (route) => {
    const { origin, pathname } = new URL(route.request().url());
    const local = origin === baseURL || origin === demo;
    const read =
      /\/(projects|open|catalogue|lab-history|validation-memory)$/.test(
        pathname,
      ) ||
      (origin === baseURL && pathname.endsWith("/lab-recording"));
    if (local && (route.request().method() === "GET" || read))
      return route.continue();
    errors.push(pathname);
    return route.abort();
  });
});
test.afterEach(({ page }) => {
  expect(violations.get(page)).toEqual([]);
});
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
      await expect(page.locator("main[inert] .hamburger")).toHaveAttribute(
        "aria-expanded",
        "true",
      );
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
  await page.keyboard.press("Enter");
  await page.keyboard.press("Shift+Tab");
  await expect(
    page.getByRole("button", { name: "Back to workspace" }),
  ).toBeFocused();
  await page.keyboard.press("Enter");
  const workspace = page.getByRole("button", { name: "Menu", exact: true });
  await expect(workspace).toBeFocused();
  await expect(workspace).toHaveAttribute("aria-expanded", "false");
  await page.keyboard.press("Enter");
  await expect(
    page.getByRole("button", { name: "Close navigation" }),
  ).toBeFocused();
});

test("same-tab bookmarks and history restore separate drafts without writes", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  const message = page.getByRole("textbox", { name: "Message" });
  await page.goto("/");
  await message.fill("Standalone draft");
  const initial = await page.evaluate(() => history.length);
  await page.getByRole("button", { name: "Commerce", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Commerce", exact: true }),
  ).toBeVisible();
  await expect(message).toHaveValue("");
  await message.fill("Commerce draft");
  await page.goto("/#lab/reader");
  const reader = page.getByRole("heading", { name: /cited passage/ });
  await expect(reader).toBeVisible();
  await page.getByRole("button", { name: "← Evaluations" }).click();
  await expect(page).toHaveURL(/#lab\/evaluations$/);
  await expect(
    page.getByRole("heading", { name: "Evaluations", exact: true }),
  ).toBeVisible();
  await page.goBack();
  await expect(reader).toBeVisible();
  await page.goBack();
  await expect(message).toHaveValue("Commerce draft");
  await page.goBack();
  await expect(message).toHaveValue("Standalone draft");
  await page.goForward();
  await expect(message).toHaveValue("Commerce draft");
  await expect(page).toHaveURL(/#Commerce$/);
  expect(await page.evaluate(() => history.state)).toBeNull();
  expect(await page.evaluate(() => history.length)).toEqual(initial + 3);
  await page.goto("/#Commerce/memory");
  await expect(
    page.getByRole("heading", { name: "Validation memory", exact: true }),
  ).toBeVisible();
  await page.goBack();
  await expect(message).toHaveValue("Commerce draft");
  await page
    .getByRole("button", { name: "New chat in project", exact: true })
    .first()
    .click();
  await expect(message).toHaveValue("");
});

test("history rechecks project access and cannot restore a denied draft", async ({
  page,
}) => {
  await page.goto("/#Commerce");
  const message = page.getByRole("textbox", { name: "Message" });
  await message.fill("Discard on revocation");
  await page.goto("/#system");
  await expect(
    page.getByRole("heading", { name: "How Tess learns", exact: true }),
  ).toBeVisible();
  await page.route(
    "**/api/p/Commerce/open",
    (route) => route.fulfill({ status: 403, json: { error: "denied" } }),
    { times: 1 },
  );
  await page.goBack();
  await expect(page.getByRole("alert")).toContainText("unavailable");
  await expect(message).toHaveCount(0);
  await page.goForward();
  await expect(
    page.getByRole("heading", { name: "How Tess learns", exact: true }),
  ).toBeVisible();
  await page.goBack();
  await expect(message).toHaveValue("");
});

test("visitor history never requests a restricted recording", async ({
  page,
}) => {
  await page.goto(demo + "/#lab/skills");
  const denied = page.getByRole("heading", { name: "View unavailable" });
  await expect(denied).toBeVisible();
  await page.goto(demo + "/#new");
  await expect(page.getByRole("textbox", { name: "Message" })).toBeEditable();
  await page.goBack();
  await expect(denied).toBeVisible();
});

for (const [path, name] of [
  ["/#lab/lessons", "Source authority lesson results"],
  ["/#lab/validation", "Validation policy results"],
] as const) {
  test(
    name + " can be reached and scrolled by keyboard only when needed",
    async ({ page }) => {
      await page.goto(path);
      const region = page.getByRole("region", { name });
      await expect(region.getByRole("table", { name })).toBeVisible();
      await expect(region).toHaveAttribute("tabindex", "0");
      await region.focus();
      await page.keyboard.press("Shift+Tab");
      await expect(region).not.toBeFocused();
      await page.keyboard.press("Tab");
      await expect(region).toBeFocused();
      await expect(region).toHaveCSS("outline-style", "solid");
      await page.keyboard.press("ArrowRight");
      await expect
        .poll(() => region.evaluate((el) => el.scrollLeft))
        .toBeGreaterThan(0);
      await page.keyboard.press("ArrowLeft");
      await expect
        .poll(() => region.evaluate((el) => el.scrollLeft))
        .toBeLessThanOrEqual(1);
      expect(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= window.innerWidth,
        ),
      ).toBe(true);
      await page.keyboard.press("Tab");
      await expect(region).not.toBeFocused();
      await page.setViewportSize({ width: 1440, height: 900 });
      await expect(region).not.toHaveAttribute("tabindex", "0");
      expect(
        await region.evaluate((el) => el.scrollWidth <= el.clientWidth),
      ).toBe(true);
    },
  );
}

test("ordinary navigation preserves a project draft until explicitly starting a new chat", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/#Commerce");
  const message = page.getByRole("textbox", { name: "Message" });
  const sidebar = page.locator("aside");
  const memory = sidebar.getByRole("button", { name: "Validation memory" });
  const text = "Unsent question";
  await message.fill(text);
  await memory.click();
  await page
    .getByRole("main")
    .getByRole("button", { name: "Commerce", exact: true })
    .click();
  await expect(message).toHaveValue(text);
  await page.goBack();
  await expect(
    page.getByRole("heading", { name: "Validation memory", exact: true }),
  ).toBeVisible();
  await page.goBack();
  await expect(message).toHaveValue(text);
  await memory.click();
  await sidebar.getByRole("button", { name: "Commerce", exact: true }).click();
  await expect(message).toHaveValue(text);
  await memory.click();
  await page.getByRole("button", { name: "Go to project" }).click();
  await expect(page).toHaveURL(/#Commerce$/);
  await expect(message).toHaveValue(text);
  await sidebar.getByRole("button", { name: "New chat in project" }).click();
  await expect(message).toHaveValue("");
});

test("standalone New chat from a project starts empty and preserves the project draft", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1280, height: 800 });
  await page.goto("/");
  const message = page.getByRole("textbox", { name: "Message" });
  await message.fill("Previous standalone draft");
  const sidebar = page.locator("aside");
  await sidebar.getByRole("button", { name: "Commerce", exact: true }).click();
  await expect(message).toHaveValue("");
  await message.fill("Separate project draft");
  await sidebar.getByRole("button", { name: "New chat", exact: true }).click();
  await expect(page).toHaveURL(/#new$/);
  await expect(message).toHaveValue("");
  await page.goBack();
  await expect(message).toHaveValue("Separate project draft");
});

test("returning from the Lab keeps keyboard focus visible above a long chat", async ({
  page,
}) => {
  await page.route("**/api/p/Commerce/open", async (route) => {
    const response = await route.fetch();
    const data = await response.json();
    data.state.chats = [
      {
        id: "long-chat",
        file: null,
        name: "Coffee notes",
        updated: "2026-01-01T00:00:00Z",
        messages: Array.from({ length: 4 }, (_, i) => [
          { role: "user", text: "Question " + (i + 1) },
          {
            role: "assistant",
            text: "Check the source before comparing these products. ".repeat(
              8,
            ),
          },
        ]).flat(),
      },
    ];
    await route.fulfill({ response, json: data });
  });
  await page.goto("/#Commerce/long-chat");
  const menu = page.getByRole("button", { name: "Menu", exact: true });
  await expect(page.locator(".thread .turn")).toHaveCount(8);
  await expect(page.locator(".thread .turn").last()).toBeInViewport();
  await expect(menu).not.toBeInViewport();
  await expect(menu).not.toBeFocused();
  await menu.press("Enter");
  await page
    .getByRole("button", { name: "Evaluation lab", exact: true })
    .press("Enter");
  await page.getByRole("button", { name: "Lab menu" }).press("Enter");
  await page.getByRole("button", { name: "Back to workspace" }).press("Enter");
  await expect(menu).toBeFocused();
  // Let the restored conversation's effects run before measuring the focus target.
  await page.evaluate(
    () =>
      new Promise<void>((resolve) =>
        requestAnimationFrame(() => requestAnimationFrame(() => resolve())),
      ),
  );
  await expect(menu).toBeInViewport({ ratio: 1 });
  await expect(menu).toBeFocused();
  await expect(menu).toHaveCSS("outline-style", "solid");
});
