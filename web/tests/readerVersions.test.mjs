import assert from "node:assert/strict";
import test from "node:test";
import { readerGroups, readerVersion } from "../src/readerVersions.mjs";

test("Agreement keeps legacy, policy, tool and full procedure revisions separate", () => {
  const legacy = { engine: "terra", model: "terra", policy: "reader/v1" };
  const plan = {
    ...legacy,
    tool: "read-passage/v1",
    skill: "assess-passage@1.0.0",
    skill_sha256: "12345678a",
  };
  const rows = [
    legacy,
    plan,
    { ...plan },
    { ...plan, skill_sha256: "12345678b" },
    { ...plan, tool: "read-passage/v2" },
    { ...plan, policy: "reader/v2" },
    { ...plan, skill: "assess-passage@2.0.0" },
  ].map((plan) => ({ plan }));
  assert.deepEqual(
    [...readerGroups(rows).values()].map((group) => group.length),
    [1, 2, 1, 1, 1, 1],
  );
  assert.equal(readerVersion(legacy), "Version unrecorded");
  assert.equal(readerVersion(plan), "read-passage/v1 · assess-passage@1.0.0 · 12345678");
  assert.equal(readerVersion({ tool: plan.tool }), plan.tool);
});
