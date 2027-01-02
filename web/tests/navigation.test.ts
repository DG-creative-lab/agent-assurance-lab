import { test, expect, vi } from "vitest";
import { MessageDrafts } from "../src/features/chat/MessageDrafts";
import { request } from "../src/app/contracts";
import {
  bookmark,
  draftKey,
  fragment,
  hostedBookmark,
  hostedHash,
  type Target,
} from "../src/app/navigation";
import { checkRevision } from "../src/app/Workspace";

test("bookmarks only select projects in the current directory", () => {
  const items = [{ id: "same", name: "Coffee" }];
  expect(bookmark("#same/thread", items)).toEqual({
    id: "same",
    view: "project",
    chat: "thread",
  });
  expect(bookmark("#system", items)).toEqual({ id: "new", view: "learning" });
  expect(bookmark("#same/memory", items)).toEqual({
    id: "same",
    view: "learning",
  });
  expect(bookmark("#lab/reader/same", items)).toEqual({
    id: "same",
    view: "lab",
    study: "reader",
  });
  const unavailable = [
    { id: "same", name: "Unavailable project", unavailable: true },
  ];
  expect(bookmark("#same/thread", unavailable)).toEqual({
    id: "new",
    view: "project",
  });
  expect(bookmark("#lab/reader/same", unavailable)).toEqual({
    id: "new",
    view: "lab",
    study: "reader",
  });
  expect(bookmark("#same/thread", [])).toEqual({ id: "new", view: "project" });
  expect(bookmark("#lab/reader/same", [])).toEqual({
    id: "new",
    view: "lab",
    study: "reader",
  });
});

test("a newer response for the same project in another brand cannot replace state", () => {
  const state = {
    id: "same",
    name: "Coffee",
    instructions: "",
    revision: 3,
    tenant: "North",
    chats: [],
    files: [],
    artefacts: [],
  };
  expect(checkRevision(state, { ...state, revision: 4 }).revision).toBe(4);
  expect(() => checkRevision(state, { ...state, revision: 2 })).toThrow(
    /changed/,
  );
  expect(() =>
    checkRevision(state, { ...state, tenant: "South", revision: 5 }),
  ).toThrow(/unavailable/);
  expect(() => checkRevision(state, { ...state, id: "other" })).toThrow(
    /unavailable/,
  );
});

test("a delayed Admin response cannot cross brands or authorise a later write", async () => {
  // Fixture only. The pilot has no hosted session or assignment switch.
  const person = { North: "Admin", South: "User" };
  const project = "same";
  let session: keyof typeof person = "North";
  const state = {
    id: project,
    name: "Coffee",
    instructions: "",
    revision: 3,
    tenant: "South",
    chats: [],
    files: [],
    artefacts: [],
  };
  let deliver!: () => void;
  const delivered = new Promise<void>((resolve) => {
    deliver = resolve;
  });
  const writes: string[] = [];
  const host = vi.fn(async (path: string) => {
    expect(path).toBe("/api/p/same/settings");
    const tenant = session;
    if (person[tenant] !== "Admin") return new Response(null, { status: 403 });
    writes.push(tenant);
    await delivered;
    return Response.json({
      state: { ...state, tenant, revision: 4 },
      chat: null,
    });
  });
  vi.stubGlobal("fetch", host);
  const save = () =>
    request({ project, tenant: session }, "settings", { revision: 3 });
  const late = save();
  session = "South";
  await expect(save()).rejects.toMatchObject({ kind: "denied" });
  deliver();
  const previous = await late;
  expect(() => checkRevision(state, previous.state)).toThrow(/unavailable/);
  session = "North";
  person.North = "User";
  await expect(
    request({ project, tenant: session }, "settings", {
      revision: previous.state.revision,
    }),
  ).rejects.toMatchObject({ kind: "denied" });
  expect(writes).toEqual(["North"]);
  expect(host).toHaveBeenCalledTimes(3);
});

test("addressable views round trip without exposing drafts or mixing brands", () => {
  const items = [{ id: "same", name: "Coffee" }];
  const targets: Target[] = [
    { id: "same", view: "project", chat: "thread" },
    { id: "same", view: "learning" },
    { id: "new", view: "learning" },
    { id: "same", view: "lab", study: "reader" },
    { id: "new", view: "lab", study: "reader" },
  ];
  for (const target of targets)
    expect(bookmark(fragment(target), items)).toEqual(target);
  const key = draftKey("North", "same", "thread");
  expect(key).not.toBe(draftKey("South", "same", "thread"));
  expect(key).not.toBe(draftKey("North", "same", null));
  expect(key).not.toBe(draftKey("North", "same", "other"));
});

test("a delivery can only retire the edit that was sent", () => {
  const drafts = new MessageDrafts();
  const key = draftKey("North", "same", "thread");
  const other = draftKey("South", "same", "thread");
  drafts.edit(key, "Repeat");
  drafts.edit(other, "Repeat");
  const first = drafts.onDelivery(key);
  drafts.edit(key, "Second version");
  drafts.edit(key, "Repeat");
  first();
  expect(drafts.read(key)).toBe("Repeat");
  const second = drafts.onDelivery(key);
  second();
  expect(drafts.read(key)).toBe("");
  expect(drafts.read(other)).toBe("Repeat");
  const pending = drafts.onDelivery(other);
  drafts.clear();
  drafts.edit(other, "Repeat");
  pending();
  expect(drafts.read(other)).toBe("Repeat");
});

test.each(["new", "lab", "system", "p"])(
  "hosted project %s round-trips every view independently of pilot shortcuts",
  (id) => {
    const targets: Target[] = [
      { id, view: "project" },
      { id, view: "learning" },
      { id, view: "project", chat: "memory" },
      { id, view: "lab", study: "reader" },
    ];
    for (const target of targets)
      expect(hostedBookmark(hostedHash(target))).toEqual(target);
    expect(hostedBookmark("#p/" + id + "/lab/%")).toBeNull();
  },
);
