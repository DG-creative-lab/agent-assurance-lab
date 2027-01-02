import { execFileSync } from "node:child_process";
import {
  act,
  render,
  screen,
  waitFor,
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
  vi.stubGlobal("fetch", async (path: string) => {
    calls.push(path);
    const value = data.get(path.endsWith("/projects") ? label : path);
    return value ? Response.json(value) : new Response(null, { status: 403 });
  });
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
