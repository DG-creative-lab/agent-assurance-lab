// @vitest-environment node
import { test, expect, vi } from "vitest";
import {
  catalogue,
  openWorkspace,
  newProject,
  projects,
  request,
} from "../src/app/contracts";
import { beginConnection } from "../src/features/connection/api";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

function respond(data: unknown, status = 200) {
  const mock = vi.fn(
    async () => new Response(JSON.stringify(data), { status }),
  );
  vi.stubGlobal("fetch", mock);
  return mock;
}

test("the client accepts independent Python projections and rejects a different brand", async () => {
  const raw = execFileSync(
    "python3",
    [
      "-B",
      "-c",
      `
from assurance_lab.bootstrap import local_dispatch
from tempfile import TemporaryDirectory
from pathlib import Path
import json
with TemporaryDirectory() as d:
    dispatch=local_dispatch(Path(d))
    print(json.dumps(dispatch("/api/p/Commerce/open",{})))
`,
    ],
    {
      cwd: fileURLToPath(new URL("../../", import.meta.url)),
      encoding: "utf8",
    },
  );
  const mock = respond(JSON.parse(raw));
  const scope = { project: "Commerce" };
  const result = await openWorkspace(scope);
  if ("legacy" in result) throw Error("Expected a verified project");
  expect(result.workspace.connection.personal).toBe(false);
  await expect(
    openWorkspace({ ...scope, tenant: "South" }),
  ).rejects.toMatchObject({ kind: "denied" });
  await expect(openWorkspace({ project: "Other" })).rejects.toMatchObject({
    kind: "denied",
  });
  expect(mock).toHaveBeenCalledWith(
    "/api/p/Commerce/open",
    expect.objectContaining({ body: "{}" }),
  );
});

test("abort suppresses even an already delivered response", async () => {
  respond([]);
  const controller = new AbortController();
  const pending = projects(controller.signal);
  controller.abort();
  await expect(pending).rejects.toMatchObject({ kind: "cancelled" });
});

test("nullable, renamed and partial data is unavailable", async () => {
  for (const data of [null, { rows: [] }, [{ name: "Missing ID" }]]) {
    respond(data);
    await expect(projects()).rejects.toMatchObject({ kind: "invalid" });
  }
  const mock = respond({ platform: {}, project: {}, studies: null });
  await expect(catalogue({ project: null })).rejects.toMatchObject({
    kind: "invalid",
  });
  expect(mock).toHaveBeenCalledWith("/api/chats/catalogue", expect.anything());
});

test("an untrusted connection URL cannot open a new window", async () => {
  respond({ url: "https://example.invalid", channel: "fake", ticket: "fake" });
  await expect(beginConnection()).rejects.toMatchObject({
    kind: "unknown-outcome",
  });
});

test("denial, stale revisions and unreadable responses cannot become success", async () => {
  for (const [status, kind] of [
    [403, "denied"],
    [409, "conflict"],
    [500, "unavailable"],
  ] as const) {
    respond({ error: "private" }, status);
    await expect(projects()).rejects.toMatchObject({
      kind,
      message: expect.not.stringContaining("private"),
    });
  }
  vi.stubGlobal("fetch", async () => new Response("not json"));
  await expect(projects()).rejects.toMatchObject({ kind: "unavailable" });
});

test("a timeout never retries a mutation or discloses its credential", async () => {
  const mock = vi.fn().mockRejectedValue(new Error("test-key"));
  vi.stubGlobal("fetch", mock);
  const headers = { "X-Model-Route": "test", Authorization: "Bearer test-key" };
  const pending = request(
    { project: "Commerce" },
    "live",
    { text: "hello", revision: 2 },
    headers,
  );
  await expect(pending).rejects.toMatchObject({
    kind: "unknown-outcome",
    message: expect.not.stringContaining("test-key"),
  });
  expect(mock.mock.calls).toEqual([
    [
      "/api/p/Commerce/live",
      expect.objectContaining({
        headers: { ...headers, "Content-Type": "application/json" },
        body: '{"text":"hello","revision":2}',
      }),
    ],
  ]);
});

if (false) {
  // @ts-expect-error -- project creation always includes an instructions field.
  void newProject({ name: "Demo" });
}

test("a correction keeps the original quote and reopens only linked decisions", async () => {
  const { historySchema } = await import("../src/features/knowledge/contracts");
  const raw = execFileSync(
    "python3",
    [
      "-B",
      "-c",
      `
import json
from tests.test_commercial_knowledge import ProjectKnowledgeTests, quote, BASE
test=ProjectKnowledgeTests()
test.setUp()
try:
    first, second=test.observe(),test.observe("two")
    a,b=test.offer(),test.offer(seller="Pier")
    left=test.belief(first,quote(a))
    right=test.belief(second,quote(b))
    test.pattern(left,right)
    test.offer(body="This pack includes regular coffee.",variant="B")
    print(json.dumps(test.app(BASE+"lab-history",{"revision":test.revision})))
finally:
    test.doCleanups()
`,
    ],
    { cwd: "..", encoding: "utf8" },
  );
  const history = historySchema.parse(JSON.parse(raw));
  const beliefs = Object.values(history.knowledge.beliefs);
  expect(beliefs.map((row) => row.status).sort()).toEqual([
    "needs_review",
    "recorded",
  ]);
  expect(
    beliefs.find((row) => row.status === "needs_review")?.facts[0]?.quote,
  ).toBe("only decaf");
});
