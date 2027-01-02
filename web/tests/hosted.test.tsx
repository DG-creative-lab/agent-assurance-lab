import { execFileSync } from "node:child_process";
import {
  act,
  render,
  screen,
  waitFor,
  within,
  fireEvent,
} from "@testing-library/react";
import { beforeEach, afterEach, expect, test, vi } from "vitest";
import Hosted from "../src/app/Hosted";

function responses(): Map<string, unknown> {
  const data = execFileSync("python3", ["-B", "-m", "tests.hosted_fixtures"], {
    cwd: "..",
    encoding: "utf8",
  });
  return new Map(Object.entries(JSON.parse(data)));
}

const data = responses();
beforeEach(() => {
  HTMLDialogElement.prototype.showModal ??= function () {
    this.open = true;
  };
  Element.prototype.scrollIntoView ??= vi.fn();
  vi.stubGlobal("scrollTo", vi.fn());
  vi.stubGlobal("matchMedia", () =>
    Object.assign(new EventTarget(), { matches: true }),
  );
  vi.stubGlobal(
    "IntersectionObserver",
    class {
      observe() {}
      disconnect() {}
    },
  );
});
afterEach(() => {
  vi.unstubAllGlobals();
  history.replaceState(null, "", "/");
});

test("hosted navigation forgets old drafts and permissions across a downgrade and brand switch", async () => {
  let current = "north";
  const calls: string[] = [];
  vi.stubGlobal("fetch", async (path: string) => {
    calls.push(path);
    const value = data.get(path.endsWith("/projects") ? current : path);
    return value ? Response.json(value) : new Response(null, { status: 403 });
  });
  history.replaceState(null, "", "/t/north#pilot");
  render(<Hosted />);
  await screen.findByRole("heading", { name: "north pilot" });
  const settings = () =>
    screen.getByRole<HTMLButtonElement>("button", { name: "Project settings" });
  expect(settings().disabled).toBe(false);
  const message = () =>
    screen.getByRole<HTMLTextAreaElement>("textbox", { name: "Message" });
  fireEvent.change(message(), { target: { value: "North secret draft" } });
  await act(async () => {
    window.dispatchEvent(new Event("focus"));
  });
  expect(message().value).toBe("North secret draft");
  current = "limited";
  act(() => {
    window.dispatchEvent(new Event("workspace-session-change"));
  });
  await waitFor(() => expect(settings().disabled).toBe(true));
  expect(message().value).toBe("");
  current = "south";
  act(() => {
    history.pushState(null, "", "/t/south#pilot");
    window.dispatchEvent(new PopStateEvent("popstate"));
  });
  await screen.findByRole("heading", { name: "south pilot" });
  expect(document.body.textContent).not.toContain("north pilot");
  expect(settings().disabled).toBe(true);
  expect(calls.every((path) => path.startsWith("/api/t/"))).toBe(true);
  current = "revoked";
  act(() => {
    window.dispatchEvent(new Event("workspace-session-change"));
  });
  await screen.findByRole("alert");
  expect(screen.queryByRole("heading")).toBeNull();
});

test("a late open cannot replace a different brand's project with the same ID", async () => {
  let resolve!: (response: Response) => void;
  const delayed = new Promise<Response>((done) => {
    resolve = done;
  });
  let pending = "";
  vi.stubGlobal("fetch", async (path: string) => {
    if (path.endsWith("/projects"))
      return Response.json(
        data.get(path.includes("/north/") ? "north" : "south"),
      );
    if (path.includes("/north/")) {
      pending = path;
      return delayed;
    }
    return Response.json(data.get(path));
  });
  history.replaceState(null, "", "/t/north#pilot");
  render(<Hosted />);
  await waitFor(() => expect(pending).toContain("/open"));
  act(() => {
    history.pushState(null, "", "/t/south#pilot");
    window.dispatchEvent(new PopStateEvent("popstate"));
  });
  await screen.findByRole("heading", { name: "south pilot" });
  await act(async () => resolve(Response.json(data.get(pending))));
  expect(document.body.textContent).not.toContain("north pilot");
});

test("invalid session and missing assignment never open a pilot or an unauthorised project", async () => {
  const api = vi.fn(async () => Response.json(data.get("north")));
  vi.stubGlobal("fetch", api);
  history.replaceState(null, "", "/t/north#lab/reader/launch");
  render(<Hosted />);
  await screen.findByText("Project unavailable.");
  expect(api).toHaveBeenCalledTimes(1);
  expect(api).toHaveBeenCalledWith("/api/t/north/projects", expect.anything());
});

test("expiry and an access denial clear cached workspace data", async () => {
  let expired = false;
  vi.stubGlobal("fetch", async (path: string) => {
    if (path.endsWith("/projects")) {
      const listing = data.get("north") as Record<string, unknown>;
      return Response.json(
        expired ? { ...listing, expires: "2000-01-01T00:00:00Z" } : listing,
      );
    }
    if (path.endsWith("/open")) return Response.json(data.get(path));
    return new Response(null, { status: 403 });
  });
  history.replaceState(null, "", "/t/north#pilot");
  render(<Hosted />);
  await screen.findByRole("heading", { name: "north pilot" });
  const message = screen.getByRole("textbox", { name: "Message" });
  fireEvent.change(message, { target: { value: "Is this claim supported?" } });
  fireEvent.keyDown(message, { key: "Enter" });
  await screen.findByText(/Workspace unavailable/);
  expect(document.body.textContent).not.toContain("north pilot");
  expired = true;
  await act(async () => {
    window.dispatchEvent(new Event("workspace-session-change"));
  });
  await screen.findByText(/Workspace unavailable/);
  expect(document.body.textContent).not.toContain("north pilot");
});

function navigate(label: string, hash = "#p/pilot") {
  const calls: string[] = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (path: string) => {
      calls.push(path);
      const value = data.get(path.endsWith("/projects") ? label : path);
      return value ? Response.json(value) : new Response(null, { status: 403 });
    }),
  );
  history.replaceState(null, "", "/t/north" + hash);
  render(<Hosted />);
  return calls;
}

test.each(["new", "lab", "system"])(
  "open assigned project %s from the hosted directory and reload it",
  async (id) => {
    const calls = navigate("reserved", "");
    fireEvent.click(await screen.findByRole("button", { name: "Team " + id }));
    await screen.findByRole("heading", { name: "Team " + id });
    expect(location.hash).toBe("#p/" + id);
    const before = calls.length;
    act(() => {
      window.dispatchEvent(new Event("workspace-session-change"));
    });
    await screen.findByRole("heading", { name: "Team " + id });
    expect(calls.length).toBeGreaterThan(before);
    expect(
      calls
        .filter((p) => p.endsWith("/open"))
        .every((p) => p.startsWith("/api/t/north/p/" + id + "/")),
    ).toBe(true);
    expect(screen.queryByText("Standalone chats")).toBeNull();
  },
);

const button = (name: RegExp | string) =>
  screen.getByRole<HTMLButtonElement>("button", { name });
async function openArtefacts(label: string) {
  const calls = navigate(label);
  fireEvent.click(await screen.findByRole("button", { name: /Artefacts/ }));
  return calls;
}

test.each(["user", "reviewer"])(
  "%s can read a manual brief without a merchant request",
  async (label) => {
    const calls = await openArtefacts(label);
    fireEvent.click(button(/Harbour *Investigation brief/));
    await screen.findByRole("heading", { name: "Harbour" });
    expect(screen.queryByText("Review next step")).toBeNull();
    expect(button("Export").disabled).toBe(true);
    expect(button("Plan a retest").disabled).toBe(label === "reviewer");
    expect(calls).toHaveLength(2);
  },
);

test.each(["user", "reviewer"])(
  "%s retains reading history and sees only permitted checks",
  async (label) => {
    const calls = await openArtefacts(label);
    fireEvent.click(button(/Hidden target *Investigation brief/));
    await screen.findByText("Independent checks");
    expect(screen.queryByText(/Preview Terra/)).toBeNull();
    expect(screen.queryByText("Save claim review")).toBeNull();
    if (label === "user") {
      fireEvent.click(screen.getByText("Review a claim"));
      fireEvent.change(screen.getByLabelText("Answer excerpt"), {
        target: { value: "The entire pack is decaf." },
      });
      expect(button("Preview local investigation").disabled).toBe(false);
      fireEvent.click(button("Preview offline check"));
      await screen.findByText("Run offline check");
      expect(calls.at(-1)).toMatch(/\/plan-reader$/);
    } else {
      expect(screen.queryByText("Review a claim")).toBeNull();
      expect(calls).toHaveLength(2);
    }
  },
);

test.each(["user", "reviewer"])(
  "%s can inspect saved plans without implicit export rights",
  async (label) => {
    const calls = await openArtefacts(label);
    const [plan] = screen.getAllByRole("button", {
      name: /Investigation plan/,
    });
    if (!plan) throw Error("Missing saved plan");
    fireEvent.click(plan);
    expect(button("Export").disabled).toBe(true);
    expect(!!screen.queryByText("Save plan")).toBe(label === "user");
    expect(!!screen.queryByText("Review plan")).toBe(label === "user");
    expect(calls).toHaveLength(2);
  },
);

test.each(["user", "reviewer"])(
  "%s retains source history with imports gated by access",
  async (label) => {
    const calls = navigate(label);
    fireEvent.click(await screen.findByRole("button", { name: "Sources" }));
    await screen.findByText("Collection history");
    expect(!!screen.queryByLabelText("Search Console file")).toBe(
      label === "user",
    );
    expect(!!screen.queryByText("Record")).toBe(label === "user");
    expect(screen.queryByText("New probe")).toBeNull();
    if (label === "reviewer") expect(screen.queryByText("Correct")).toBeNull();
    expect(calls).toHaveLength(2);
  },
);

test("a hosted platform operator can use Rules and inspect recordings without local model controls", async () => {
  const calls = navigate("operator", "#p/pilot/lab/memory");
  fireEvent.click(
    await screen.findByText("Run an offline comparison", {}, { timeout: 5000 }),
  );
  expect(button("Rules only").disabled).toBe(false);
  expect(screen.queryByText("Run Gemma + GEPA")).toBeNull();
  expect(screen.queryByText("Compare Gemma")).toBeNull();
  expect(button("Gemma · Original")).toBeTruthy();
  expect(calls.some((p) => p.endsWith("/memory"))).toBe(false);
});

test("disabling a pinned method preserves chat history and allows an independent fresh chat", async () => {
  const calls = await openArtefacts("fit");
  expect(screen.queryByText("Use in new chat")).toBeNull();
  fireEvent.click(button("Which pods?"));
  await screen.findByRole("heading", { name: "Which pods?" });
  expect(screen.getByText(/method is no longer available/)).toBeTruthy();
  expect(screen.queryByRole("textbox", { name: "Message" })).toBeNull();
  expect(calls).toHaveLength(2);
  fireEvent.click(
    within(screen.getByRole("main")).getByRole("button", {
      name: "New chat in project",
    }),
  );
  const methods = screen.getByRole<HTMLSelectElement>("combobox", {
    name: "Method",
  });
  expect(Array.from(methods.options, (option) => option.text)).toEqual([
    "Auto method",
    "Recommendation Fit",
  ]);
  const message = screen.getByRole("textbox", { name: "Message" });
  fireEvent.change(message, { target: { value: "Which blend fits?" } });
  fireEvent.keyDown(message, { key: "Enter" });
  await screen.findByRole("heading", { name: "Which blend fits?" });
  expect(calls.filter((p) => p.endsWith("/message"))).toHaveLength(1);
  const request = vi.mocked(fetch).mock.calls.at(-1)?.[1];
  expect(JSON.parse(String(request?.body))).toMatchObject({
    chat: null,
    basis: null,
    method: "auto",
  });
  expect(screen.getByRole("textbox", { name: "Message" })).toBeTruthy();
});

test("an older enabled plan cannot reopen a chat pinned to a disabled method", async () => {
  const calls = await openArtefacts("mixed");
  expect(screen.getAllByText("Use in new chat")).toHaveLength(1);
  fireEvent.click(button(/Harbour Select · Recommendation Fit/));
  expect(screen.getByRole("heading", { name: "Saved plan" })).toBeTruthy();
  expect(screen.queryByText("Save plan")).toBeNull();
  expect(screen.queryByText("Review plan")).toBeNull();
  expect(
    screen
      .getAllByRole<HTMLTextAreaElement>("textbox", { name: /query/ })
      .every((field) => field.readOnly),
  ).toBe(true);
  fireEvent.click(button("View chat"));
  expect(screen.getByText(/method is no longer available/)).toBeTruthy();
  expect(screen.queryByRole("textbox", { name: "Message" })).toBeNull();
  expect(calls).toHaveLength(2);

  fireEvent.click(button("New chat"));
  fireEvent.click(button(/Artefacts/));
  fireEvent.click(button("Use in new chat"));
  const message = screen.getByRole("textbox", { name: "Message" });
  fireEvent.change(message, { target: { value: "Compare blends" } });
  fireEvent.keyDown(message, { key: "Enter" });
  await screen.findByRole("heading", { name: "Compare blends" });
  expect(calls).toHaveLength(3);
  expect(calls.at(-1)).toMatch(/\/message$/);
  const request = vi.mocked(fetch).mock.calls.at(-1)?.[1];
  expect(JSON.parse(String(request?.body))).toEqual(data.get("mixed-request"));
});

test("an enabled plan can still be reused and its original chat accepts replies", async () => {
  await openArtefacts("visibility");
  const [reuse] = screen.getAllByText("Use in new chat");
  if (!reuse) throw Error("Missing reuse action");
  fireEvent.click(reuse);
  expect(
    screen.getByRole<HTMLSelectElement>("combobox", { name: "Method" }).value,
  ).toBe("ai_visibility");
  fireEvent.click(button("Which pods?"));
  expect(screen.getByRole("textbox", { name: "Message" })).toBeTruthy();
});

test.each(["visibility", "user"])(
  "%s imports ordinary observations and only offers available Shopify checks",
  async (label) => {
    const calls = navigate(label);
    const enabled = label === "user";
    fireEvent.click(
      await screen.findByRole("button", { name: "Record observation" }),
    );
    expect(screen.getByLabelText("Visible answer")).toBeTruthy();
    expect(!!screen.queryByLabelText("Shopify variant JSON")).toBe(enabled);
    fireEvent.change(screen.getByLabelText("Evidence source"), {
      target: { value: "responses" },
    });
    expect(screen.getByLabelText("Provider JSON export")).toBeTruthy();
    expect(!!screen.queryByLabelText("Shopify variant JSON")).toBe(enabled);
    fireEvent.click(button("Close"));
    fireEvent.click(button("Sources"));
    expect(!!screen.queryByRole("button", { name: "Compare" })).toBe(enabled);
    fireEvent.click(button("Record"));
    expect(!!screen.queryByLabelText("Shopify variant JSON")).toBe(enabled);
    fireEvent.click(button("Close"));
    fireEvent.click(button("Plan investigation"));
    expect(!!screen.queryByText("Check a public Shopify listing")).toBe(
      enabled,
    );
    expect(calls).toHaveLength(2);
  },
);

test("the retest dialog also respects the current import methods", async () => {
  const calls = await openArtefacts("visibility");
  fireEvent.click(button(/Harbour *Investigation brief/));
  fireEvent.click(button("Plan a retest"));
  fireEvent.click(button("Record a new observation"));
  expect(screen.getByText("Record a retest")).toBeTruthy();
  expect(screen.queryByLabelText("Shopify variant JSON")).toBeNull();
  expect(calls).toHaveLength(2);
});

test("Lab displays the assigned project named new on arrival and after switching", async () => {
  const calls = navigate("reserved", "#p/new/lab/inbox");
  const selected = async (id: string, visit: number) => {
    await waitFor(
      () => {
        const histories = calls.filter((path) => path.endsWith("/lab-history"));
        expect(histories).toHaveLength(visit);
        expect(histories.at(-1)).toContain("/p/" + id + "/");
      },
      { timeout: 5000 },
    );
    const select = await screen.findByRole<HTMLSelectElement>(
      "combobox",
      { name: "Client project" },
      { timeout: 5000 },
    );
    expect(select.selectedOptions.item(0)?.text).toBe("Team " + id);
    expect(screen.queryByRole("option", { name: "Select project" })).toBeNull();
    expect(location.hash).toBe("#p/" + id + "/lab/inbox");
    return select;
  };
  const first = await selected("new", 1);
  fireEvent.change(first, { target: { value: "system" } });
  const other = await selected("system", 2);
  fireEvent.change(other, { target: { value: "new" } });
  await selected("new", 3);
});
