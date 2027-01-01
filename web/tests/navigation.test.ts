import { test, expect } from "vitest";
import { bookmark } from "../src/app/navigation";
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
