import { execFileSync } from "node:child_process";
import {
  act,
  render,
  screen,
  waitFor,
  fireEvent,
} from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import Hosted from "../src/app/Hosted";

function responses(): Map<string, unknown> {
  const data = execFileSync(
    "python3",
    [
      "-B",
      "-c",
      `
import json
from dataclasses import replace
from tests.test_hosted_access import HostedTests, USER
t=HostedTests()
t.setUp()
try:
    replies={}
    for label,tenant in (("north","north"),("limited","north"),("south","south")):
        if label=="limited":
            t.role(USER, USER)
        t.session=replace(t.session,tenant_id=tenant,generation=label)
        replies[label]=t.listing(tenant)
        path=t.prefix(tenant)+"open"
        replies[path]=t.app(path,{})
    print(json.dumps(replies))
finally:
    t.doCleanups()
`,
    ],
    { cwd: "..", encoding: "utf8" },
  );
  return new Map(Object.entries(JSON.parse(data)));
}

const data = responses();
afterEach(() => history.replaceState(null, "", "/"));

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
