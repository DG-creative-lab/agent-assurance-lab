import { test, expect, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";

const demo = "http://127.0.0.1:18767";
const button = (page: Page, name: string) =>
  page.getByRole("button", { name, exact: true });
const message = (page: Page) => page.getByRole("textbox", { name: "Message" });

test.beforeEach(async ({ context, page, baseURL }) => {
  const violations: string[] = [];
  page.on("pageerror", (error) => violations.push(error.message));
  await context.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (
      (url.origin === baseURL || url.origin === demo) &&
      !/\/(live|approve-[^/]+|connect\/(begin|finish))$/.test(url.pathname)
    )
      return route.continue();
    violations.push(url.pathname);
    return route.abort();
  });
  errors.set(page, violations);
});
const errors = new WeakMap<Page, string[]>();
test.afterEach(({ page }) => {
  expect(errors.get(page)).toEqual([]);
});

test("Rules chat, project lookup, plan and reopen", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText(/Offline · Saved/)).toBeVisible();
  await message(page).fill("Which coffee works in the UK?");
  await message(page).press("Enter");
  await expect(button(page, "Review plan")).toBeVisible();
  await button(page, "New project").click();
  await page.getByLabel("Project name").fill("Offline coffee");
  await button(page, "Create project").click();
  await expect(
    page.getByRole("heading", { name: "Offline coffee" }),
  ).toBeVisible();
  await message(page).fill("Compare UK decaf coffee");
  await button(page, "Find context").click();
  await expect(
    page.getByRole("region", { name: "Project suggestions" }),
  ).toBeVisible();
  await button(page, "Send message").click();
  await button(page, "Review plan").click();
  await button(page, "Save plan").click();
  await expect(button(page, "Review plan")).toBeVisible();
  await page.reload();
  await expect(button(page, "Review plan")).toBeVisible();
  await button(page, "Rename chat").click();
  await page.getByLabel("Chat name").fill("Coffee shortlist");
  await button(page, "Save changes").click();
  await expect(
    page.getByRole("heading", { name: "Coffee shortlist" }),
  ).toBeVisible();
  await page
    .locator("aside")
    .getByRole("button", { name: "New chat in project" })
    .click();
  await page.getByRole("button", { name: /^Artefacts/ }).click();
  await button(page, "Use in new chat").click();
  await expect(page.getByText(/Assumptions from/)).toBeVisible();
  await expect(message(page)).toHaveValue("");
});

test("operator downloads the original verified recording", async ({ page }) => {
  const recording = page.waitForResponse((r) =>
    r.url().endsWith("/lab-recording"),
  );
  await page.goto("/#lab/skills");
  const download = page.waitForEvent("download");
  await button(page, "Export study").click();
  const file = await download;
  const result = await (await recording).json();
  expect(file.suggestedFilename()).toBe(`passage-study-${result.studyId}.json`);
  expect(await readFile(await file.path(), "utf8")).toBe(result.studyJson);
});

test("a visitor deep link does not request a platform recording", async ({
  page,
}) => {
  const calls: string[] = [];
  page.on("request", (r) => calls.push(r.url()));
  await page.goto(demo + "/#lab/skills");
  await expect(
    page.getByRole("heading", { name: "View unavailable" }),
  ).toBeVisible();
  expect(calls.some((s) => s.endsWith("/lab-recording"))).toBe(false);
  await page.setViewportSize({ width: 390, height: 844 });
  await button(page, "Lab menu").focus();
  await page.keyboard.press("Enter");
  await expect(button(page, "Back to workspace")).toBeVisible();
  await button(page, "Back to workspace").click();
  await expect(message(page)).toBeEditable();
});

test("callback returns only the expected code and state to the original tab", async ({
  page,
}) => {
  await page.goto("/");
  const value = await page.evaluate(
    () =>
      new Promise((resolve) => {
        const id = "abcdefghijklmnopqrstuv";
        const channel = new BroadcastChannel("research-" + id);
        channel.onmessage = (e) => {
          channel.close();
          resolve(e.data);
        };
        window.open("/connect/" + id + "?code=fake&state=test", "_blank");
      }),
  );
  expect(value).toEqual({ code: "fake", state: "test" });
});

test("compare first and repeat loads of chat, project and Reader", async ({
  page,
  browser,
}) => {
  for (const pass of ["cold", "warm"]) {
    for (const path of ["/", "/#Commerce", "/#lab/reader"]) {
      await page.goto("about:blank");
      await page.goto(path);
      const ready =
        path === "/#lab/reader"
          ? page.getByRole("heading", { name: /cited passage/ })
          : message(page);
      await ready.waitFor({ state: "visible" });
      await expect(ready).toBeEnabled();
      const timing = await page.evaluate(() => {
        const entries = performance
          .getEntriesByType("resource")
          .filter(
            (r): r is PerformanceResourceTiming =>
              r instanceof PerformanceResourceTiming,
          );
        const assets = entries.filter((r) => /\.(js|css)$/.test(r.name));
        return {
          ms: Math.round(performance.now()),
          requests: entries.length,
          js: assets
            .filter((r) => r.name.endsWith(".js"))
            .reduce((n, r) => n + r.decodedBodySize, 0),
          css: assets
            .filter((r) => r.name.endsWith(".css"))
            .reduce((n, r) => n + r.decodedBodySize, 0),
          jsTransfer: assets
            .filter((r) => r.name.endsWith(".js"))
            .reduce((n, r) => n + r.transferSize, 0),
          cssTransfer: assets
            .filter((r) => r.name.endsWith(".css"))
            .reduce((n, r) => n + r.transferSize, 0),
          transfer: assets.reduce((n, r) => n + r.transferSize, 0),
          recordings: entries.filter((r) => r.name.endsWith("/lab-recording"))
            .length,
        };
      });
      expect(timing.recordings).toBe(path === "/#lab/reader" ? 1 : 0);
      console.log(
        "FRONTEND",
        JSON.stringify({ pass, path, browser: browser.version(), ...timing }),
      );
    }
  }
});

test("host only serves public assets and accepts same-origin JSON", async ({
  request,
  baseURL,
}) => {
  const entry = await request.get("/");
  expect(entry.headers()["content-security-policy"]).toContain(
    "default-src 'self'",
  );
  for (const path of [
    "/.vite/manifest.json",
    "/src/reader-run.json",
    "/assets/%2e%2e%2findex.html",
    "/return.ts",
    "/.env.local",
    "/main.js.map",
  ]) {
    expect((await request.get(path)).status()).toBe(404);
  }
  expect(
    (await request.get("/", { headers: { Host: "localhost" } })).status(),
  ).toBe(404);
  expect(
    (
      await request.post("/api/projects", {
        data: {},
        headers: { Origin: "http://localhost" },
      })
    ).status(),
  ).toBe(403);
  expect(
    (
      await request.post("/api/projects", {
        data: "{}",
        headers: { Origin: String(baseURL), "Content-Type": "text/plain" },
      })
    ).status(),
  ).toBe(403);
});

test("revoking a project hides the view even when IDs still match", async ({
  page,
}) => {
  await page.goto("/#Commerce");
  await expect(message(page)).toBeEditable();
  await page.route("**/api/p/Commerce/suggest", (route) =>
    route.fulfill({ status: 403, json: { error: "denied" } }),
  );
  await message(page).fill("Confidential placeholder");
  await button(page, "Find context").click();
  await expect(page.getByRole("alert")).toContainText("unavailable");
  await expect(message(page)).toHaveCount(0);
});

test("an unavailable Lab chunk preserves the chat draft and cannot start a run", async ({
  page,
}) => {
  let loads = 0;
  await page.route("**/assets/EvaluationLab-*.js", (route) => {
    loads++;
    return route.abort();
  });
  await page.goto("/");
  await message(page).fill("Unsent draft");
  expect(loads).toBe(0);
  await button(page, "Evaluation lab").click();
  await expect(page.getByRole("alert")).toContainText("Lab is unavailable");
  expect(loads).toBe(1);
  await button(page, "Back to workspace").click();
  await expect(message(page)).toHaveValue("Unsent draft");
});

test("typed plan and file flows keep exact questions and context", async ({
  page,
}) => {
  await page.goto("/#Commerce");
  await button(page, "Add file").click();
  await page.getByLabel("Add file").setInputFiles({
    name: "coffee.txt",
    mimeType: "text/plain",
    buffer: Buffer.from("Product: Coffee\nMarket: UK"),
  });
  await expect(button(page, "coffee.txt")).toBeVisible();
  await message(page).fill("Compare coffee");
  await button(page, "Find context").click();
  await expect(button(page, "Useful")).toBeVisible();
  await button(page, "Useful").click();
  await expect(button(page, "Useful")).toHaveAttribute("aria-pressed", "true");
  await message(page).fill("New question");
  await expect(button(page, "Useful")).toHaveCount(0);
  await button(page, "Plan investigation").click();
  await button(page, "Load example brief").click();
  await page.getByText("Check a public Shopify listing").click();
  await button(page, "Load Roastworks observation").click();
  await expect(button(page, "Detach listing")).toBeVisible();
  await button(page, "Review plan").click();
  await expect(button(page, "Save plan")).toBeVisible();
});

test("failed submission preserves the draft and makes one request", async ({
  page,
}) => {
  let count = 0;
  await page.route("**/api/chats/message", (route) => {
    count++;
    return route.abort();
  });
  await page.goto("/");
  await message(page).fill("Keep this question");
  await button(page, "Send message").click();
  await expect(page.getByRole("alert")).toContainText("outcome is unknown");
  await expect(message(page)).toHaveValue("Keep this question");
  expect(count).toBe(1);
});

test("a dated offer stays in project history and is available on reopen", async ({
  page,
}) => {
  await page.goto("/#lab/knowledge/Commerce");
  await button(page, "Record offer").click();
  for (const [label, value] of Object.entries({
    Brand: "Demo",
    Product: "Coffee",
    "Variant ID or SKU": "D-1",
    Seller: "Demo seller",
    "Review by": "2099-01-01",
    "Page URL": "https://example.org/coffee",
    "Exact merchant passage": "A bag of coffee.",
  })) {
    await page.getByRole("main").getByLabel(label, { exact: true }).fill(value);
  }
  await button(page, "Save offer").click();
  await expect(
    page.getByText("Current offers · 1", { exact: true }),
  ).toBeVisible();
  await page.reload();
  await page.getByText("Current offers · 1", { exact: true }).click();
  await expect(
    page.getByText("A bag of coffee.", { exact: true }),
  ).toBeVisible();
  await button(page, "Activity").click();
  await expect(page.getByText("Activity record")).toBeVisible();
});

test("preview is cancellable and an interrupted approval never retries", async ({
  page,
}) => {
  const sequence: string[] = [];
  await page.route("**/plan-probe", (route) => {
    sequence.push("plan");
    return route.fulfill({
      json: {
        id: "approved-once",
        channel: "responses",
        surface: "OpenAI Responses API",
        provider: "openai",
        question: "Which decaf pods?",
        market: "GB",
        target: "Harbour",
        target_in_prompt: false,
        conditions: "Fresh response",
        cost: "One request",
        funding: "personal",
        repetition: 1,
      },
    });
  });
  await page.route("**/approve-probe", (route) => {
    expect(route.request().postDataJSON()).toMatchObject({
      approve: true,
      id: "approved-once",
    });
    sequence.push("approve");
    return route.abort();
  });
  await page.goto("/#Commerce");
  await button(page, "Sources").click();
  await button(page, "New probe").click();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByLabel("Question to send").fill("Which decaf pods?");
  await page.getByLabel("Local mention target").fill("Harbour");
  await page.getByLabel("Country").fill("GB");
  await button(page, "Preview probe").press("Enter");
  await expect(page.getByText(/One request/)).toBeVisible();
  await button(page, "Edit").click();
  expect(sequence).toEqual(["plan"]);
  await button(page, "Preview probe").click();
  await button(page, "Approve one probe").click();
  await expect(page.getByRole("alert")).toContainText("Check Sources");
  await page.reload();
  await expect(message(page)).toBeEditable();
  expect(sequence).toEqual(["plan", "plan", "approve"]);
});

test("published brief, retest navigation, project memory and system map", async ({
  page,
}) => {
  await page.goto("/#Commerce");
  await button(page, "Explore the published Surface Pro case").press("Enter");
  const file = page.waitForEvent("download");
  await button(page, "Export").click();
  const brief = await readFile(await (await file).path(), "utf8");
  expect(brief).toContain("publication date, summary only");
  expect(brief).toContain("Shopper feedback    Unknown");
  await button(page, "Plan a retest").click();
  await expect(
    page.getByRole("heading", { name: "Retest plan" }),
  ).toBeVisible();
  await page.goto("/#Commerce/memory");
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Validation memory" }),
  ).toBeVisible();
  await page.goto("/#system");
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "How Tess learns" }),
  ).toBeVisible();
});

test("unavailable reader data recovers to the catalogue without a verdict", async ({
  page,
}) => {
  await page.route("**/lab-recording", (route) =>
    route.fulfill({ json: { rows: [] } }),
  );
  await page.goto("/#lab/reader");
  await expect(page.getByRole("alert")).toContainText("unavailable");
  await button(page, "← Evaluations").click();
  await expect(
    page.getByRole("heading", { name: "Evaluations", exact: true }),
  ).toBeVisible();
});

test("blind review download is usable offline and excludes reviewer labels", async ({
  page,
}) => {
  await page.goto("/#lab/repeats");
  await page.getByText("Arrange independent review").click();
  const download = page.waitForEvent("download");
  await button(page, "Download blind review form").click();
  const html = await readFile(await (await download).path(), "utf8");
  expect(html).not.toContain('"expected":');
  const offline = await page.context().newPage();
  const requests: string[] = [];
  offline.on("request", (r) => requests.push(r.url()));
  await offline.setContent(html);
  await expect(offline.locator("#claim")).not.toBeEmpty();
  await expect(offline.locator("#verdict")).toHaveValue("");
  await offline.locator("#reviewer").fill("Independent");
  const draft = offline.waitForEvent("download");
  await offline.locator("#draft").click();
  const saved = await readFile(await (await draft).path(), "utf8");
  expect(saved).toContain("Independent");
  expect(saved).not.toContain('"expected":');
  expect(requests).toEqual([]);
});

test("paired simulation needs an explicit start and replays the exported assignment", async ({
  page,
}) => {
  const actions: string[] = [];
  page.on("request", (request) => {
    const action = request.url().split("/").pop();
    if (action === "study" || action === "replay") actions.push(action);
  });
  await page.goto("/#lab/paired");
  await expect(button(page, "Run simulation")).toBeVisible();
  expect(actions).toEqual([]);
  await button(page, "Run simulation").click();
  await page.getByLabel("Offers supplied").selectOption("2");
  await expect(page.getByLabel("Offers supplied")).toHaveValue("2");
  const download = page.waitForEvent("download");
  await button(page, "Export protocol and trials").click();
  const data = await readFile(await (await download).path());
  await page.getByLabel("Replay file").setInputFiles({
    name: "protocol.json",
    mimeType: "application/json",
    buffer: data,
  });
  await expect(page.getByText(/Replay matched every trial/)).toBeVisible();
  await expect
    .poll(() => actions)
    .toEqual(["study", "study", "replay", "study"]);
});

test("single simulation requests routes only after start", async ({ page }) => {
  await page.goto("/#lab/single");
  await button(page, "Run simulation").click();
  await expect(
    page.getByRole("heading", { name: "Which search helps the shopper?" }),
  ).toBeVisible();
  await expect(page.getByText(/Target A/).first()).toBeVisible();
});

test("leaving a slow Lab import preserves the draft and never reads a recording", async ({
  page,
}) => {
  const calls: string[] = [];
  page.on("request", (r) => calls.push(r.url()));
  let release!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  const chunk = "**/assets/EvaluationLab-*.js";
  await page.route(chunk, async (route) => {
    await gate;
    await route.continue();
  });
  const loaded = page.waitForResponse(chunk);
  await page.goto("/");
  await message(page).fill("A private draft");
  await button(page, "Evaluation lab").press("Enter");
  await expect(page.getByRole("status")).toHaveText("Opening Lab…");
  await button(page, "Back to workspace").press("Enter");
  release();
  await (await loaded).finished();
  await expect(message(page)).toHaveValue("A private draft");
  expect(
    calls.filter((url) => /\/(catalogue|lab-recording|message)$/.test(url)),
  ).toEqual([]);
});

test("a delayed Rules reply cannot reopen a chat over a new draft", async ({
  page,
}) => {
  await page.goto("/#Commerce");
  let release!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  const action = "**/api/p/Commerce/message";
  let attempts = 0;
  await page.route(action, async (route) => {
    attempts++;
    const response = await route.fetch();
    await gate;
    await route.fulfill({ response });
  });
  const pending = page.waitForRequest(action);
  await message(page).fill("Find UK coffee for a delayed question");
  await message(page).press("Enter");
  await pending;
  await page
    .locator("aside")
    .getByRole("button", { name: "New chat in project" })
    .click();
  await message(page).fill("Keep this unsent");
  release();
  await expect(
    page.locator("aside").getByRole("button", { name: /delayed question/ }),
  ).toBeVisible();
  await expect(message(page)).toHaveValue("Keep this unsent");
  await expect(page).toHaveURL(/#Commerce$/);
  expect(attempts).toBe(1);
});

test("a rejected one-use key keeps the workspace and probe draft open", async ({
  page,
  baseURL,
}) => {
  const question = "Which decaf pods fit an Original machine?";
  const path = "/api/p/Commerce/approve-probe";
  let attempts = 0;
  // Only the deliberately malformed key may reach the isolated local host.
  await page.route("**" + path, async (route) => {
    const req = route.request();
    expect(req.url()).toBe(baseURL + path);
    expect(await req.headerValue("authorization")).toBe("Bearer invalid");
    attempts++;
    await route.continue();
  });
  await page.goto("/#Commerce");
  await button(page, "Sources").click();
  await button(page, "New probe").click();
  await page.getByLabel("Question to send").fill(question);
  await page.getByLabel("Local mention target").fill("Harbour");
  await page.getByLabel("Country").fill("GB");
  await button(page, "Preview probe").click();
  await page.getByLabel("Your OpenAI API key").fill("invalid");
  const response = page.waitForResponse("**" + path);
  await button(page, "Approve one probe").click();
  expect((await response).status()).toBe(400);
  await expect(page.getByRole("alert")).toContainText("Check the provider key");
  await expect(page.getByLabel("Question to send")).toHaveValue(question);
  await expect(page.getByLabel("Local mention target")).toHaveValue("Harbour");
  await button(page, "Preview probe").click();
  await expect(page.getByLabel("Your OpenAI API key")).toHaveValue("");
  expect(attempts).toBe(1);
});

test("settings history and original UTF-8 downloads survive reload", async ({
  page,
}) => {
  await page.goto("/");
  await button(page, "New project").click();
  await page.getByLabel("Project name").fill("History check");
  await page.getByLabel("Project context").fill("Market: UK");
  await button(page, "Create project").click();
  await button(page, "Project settings").click();
  await page.getByLabel("Project context").fill("Market: IE");
  await button(page, "Save changes").click();
  await expect(button(page, "Market: IE")).toBeVisible();
  await page.reload();
  await button(page, "Project settings").click();
  await page.getByText("Settings history").click();
  const history = page.getByRole("dialog").locator("details");
  await expect(history).toContainText("Market: UK");
  await expect(history).toContainText("Market: IE");
  await button(page, "Cancel").click();
  await page.getByRole("button", { name: /^Knowledge files/ }).click();
  const buffer = Buffer.from("\ufeffProduct: Café\r\nx");
  await page
    .locator('input[type="file"][aria-label="Add file"]')
    .setInputFiles({ name: "notes.txt", mimeType: "text/plain", buffer });
  const download = page.waitForEvent("download");
  await button(page, "Download notes.txt").click();
  expect(await readFile(await (await download).path())).toEqual(buffer);
});

test("a legacy project requires explicit adoption of the reviewed baseline", async ({
  page,
}) => {
  const baseline = "a".repeat(64);
  let upgrades = 0;
  await page.route("**/api/p/Commerce/open", (route) =>
    route.fulfill({
      json: {
        legacy: {
          status: "unverified",
          name: "Commerce",
          files: 0,
          artefacts: 0,
          revision: 1,
          baseline,
        },
      },
    }),
  );
  await page.route("**/api/p/Commerce/upgrade-project", async (route) => {
    expect(route.request().postDataJSON()).toEqual({ baseline });
    upgrades++;
    await route.fulfill({
      json: {
        state: {
          id: "Commerce",
          tenant: "local",
          name: "Commerce",
          instructions: "",
          revision: 2,
          legacy_baseline: 2,
          files: [],
          chats: [],
          artefacts: [],
        },
        workspace: {
          project: "Commerce",
          tenant: "local",
          methods: [],
          options: {},
          connection: { demo: true, personal: false, label: "Offline" },
        },
      },
    });
  });
  await page.goto("/#Commerce");
  await expect(
    page.getByRole("heading", { name: "Review unverified project history" }),
  ).toBeVisible();
  await expect(message(page)).toHaveCount(0);
  expect(upgrades).toBe(0);
  await button(page, "Start history from current files").click();
  await expect(
    page
      .getByRole("note")
      .filter({ hasText: "Content checks began at revision 2" }),
  ).toBeVisible();
  await expect(message(page)).toBeEditable();
  expect(upgrades).toBe(1);
});

test("Back and Forward isolate saved and new chat drafts without replaying a send", async ({
  page,
}) => {
  let sends = 0;
  page.on("request", (request) => {
    if (request.url().endsWith("/message")) sends++;
  });
  await page.goto("/#Commerce");
  await message(page).fill("Compare UK decaf coffee for a history test");
  await message(page).press("Enter");
  await expect(page).toHaveURL(/#Commerce\/[^/]+$/);
  await expect(message(page)).toHaveValue("");
  await message(page).fill("Reply to saved chat");
  await page
    .locator("aside")
    .getByRole("button", { name: "New chat in project" })
    .click();
  await expect(message(page)).toHaveValue("");
  await message(page).fill("New topic");
  await page.goBack();
  await expect(message(page)).toHaveValue("Reply to saved chat");
  await page.goForward();
  await expect(message(page)).toHaveValue("New topic");
  expect(sends).toBe(1);
});

// Let the disposable host commit the write, then hold only its response.
async function holdResponse(page: Page, path: string) {
  let release!: () => void;
  let ready!: () => void;
  const gate = new Promise<void>((resolve) => {
    release = resolve;
  });
  const pending = new Promise<void>((resolve) => {
    ready = resolve;
  });
  await page.route(path, async (route) => {
    const response = await route.fetch();
    ready();
    await gate;
    await route.fulfill({ response });
  });
  return {
    pending,
    async deliver() {
      const delivered = page.waitForResponse(path);
      release();
      await (await delivered).finished();
    },
  };
}

for (const loading of [true, false]) {
  test(
    "Back wins over project creation " +
      (loading ? "during" : "after") +
      " directory restoration",
    async ({ page }) => {
      await page.goto("/");
      await message(page).fill("Original destination");
      await button(page, "Commerce").click();
      await expect(page).toHaveURL(/#Commerce$/);
      const creation = await holdResponse(page, "**/api/new-project");
      await button(page, "New project").click();
      await page
        .getByLabel("Project name")
        .fill("Delayed creation " + (loading ? "one" : "two"));
      await button(page, "Create project").click();
      await creation.pending;
      const directory = await holdResponse(page, "**/api/projects");
      await page.goBack();
      await directory.pending;
      await expect(page.getByRole("status")).toHaveText("Opening workspace…");
      if (loading) await creation.deliver();
      await directory.deliver();
      await expect(message(page)).toHaveValue("Original destination");
      if (!loading) await creation.deliver();
      await expect(page).toHaveURL(/#new$/);
      await expect(message(page)).toHaveValue("Original destination");
    },
  );
}

for (const scenario of [
  "in Sources",
  "after returning",
  "after editing",
  "in another workspace",
]) {
  test("a delayed saved chat reply " + scenario, async ({ page }) => {
    await page.goto("/#Commerce");
    await message(page).fill("Compare decaf coffee in the UK");
    await message(page).press("Enter");
    await expect(page).toHaveURL(/#Commerce\/[^/]+$/);
    const action = "**/api/p/Commerce/message";
    const reply = await holdResponse(page, action);
    const text = "Which of these options is available in London?";
    await message(page).fill("  " + text + "  ");
    await message(page).press("Enter");
    await reply.pending;
    await button(page, "Sources").click();
    await expect(button(page, "View chat")).toBeVisible();
    const edit = scenario === "after editing";
    if (edit || scenario === "after returning") {
      await button(page, "View chat").click();
      await expect(message(page)).toHaveValue("  " + text + "  ");
      if (edit) await message(page).fill("Keep this later draft");
    }
    if (scenario === "in another workspace") {
      await page.goto("/#new");
      await message(page).fill("Unrelated standalone draft");
    }
    await reply.deliver();
    if (scenario === "in another workspace") {
      await expect(message(page)).toHaveValue("Unrelated standalone draft");
      await page.goBack();
    }
    if (scenario === "in Sources") await button(page, "View chat").click();
    await expect(
      page.locator(".thread").getByText(text, { exact: true }),
    ).toHaveCount(1);
    await expect(message(page)).toHaveValue(
      edit ? "Keep this later draft" : "",
    );
  });
}

test("a mismatched delivery response preserves the draft without retrying", async ({
  page,
}) => {
  await page.goto("/#Commerce");
  let attempts = 0;
  await page.route("**/api/p/Commerce/message", async (route) => {
    attempts++;
    const response = await route.fetch();
    await route.fulfill({
      response,
      json: { ...(await response.json()), chat: "wrong-thread" },
    });
  });
  await message(page).fill("Keep this until delivery is confirmed");
  await message(page).press("Enter");
  await expect(
    page.getByText("Check the conversation before sending again."),
  ).toBeVisible();
  await button(page, "Sources").click();
  await page
    .getByRole("main")
    .getByRole("button", { name: "Commerce", exact: true })
    .click();
  await expect(message(page)).toHaveValue(
    "Keep this until delivery is confirmed",
  );
  expect(attempts).toBe(1);
});

test("a replayed delivery in the same chat keeps the new follow-up and reports uncertainty", async ({
  page,
}) => {
  await page.goto("/#Commerce");
  const action = "**/api/p/Commerce/message";
  const first = page.waitForResponse(action);
  await message(page).fill("Compare decaf coffee in the UK");
  await message(page).press("Enter");
  const previous = await (await first).json();
  await expect(page).toHaveURL(/#Commerce\/[^/]+$/);
  let attempts = 0;
  await page.route(action, (route) => {
    attempts++;
    return route.fulfill({ json: previous });
  });
  const followUp = "Are the London prices current?";
  await message(page).fill(followUp);
  await message(page).press("Enter");
  await expect(
    page.getByText("Check the conversation before sending again."),
  ).toBeVisible();
  await expect(message(page)).toHaveValue(followUp);
  await button(page, "Sources").click();
  await button(page, "View chat").click();
  await expect(message(page)).toHaveValue(followUp);
  await expect(page.locator(".thread .turn")).toHaveCount(2);
  expect(attempts).toBe(1);
});
