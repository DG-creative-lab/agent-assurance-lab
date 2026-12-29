import assert from "node:assert/strict";
import test from "node:test";
import {
  readerGroups,
  readerVersion,
  readerHealth,
} from "../src/readerVersions.mjs";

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
  assert.equal(
    readerVersion(plan),
    "read-passage/v1 · assess-passage@1.0.0 · 12345678",
  );
  assert.equal(readerVersion({ tool: plan.tool }), plan.tool);
});

test("Partial usage cannot lower the mean or clear a reader warning", () => {
  const limits = { p95_ms: 6000, mean_tokens: 800 };
  const row = {
    status: "assessed",
    elapsed_ms: 100,
    usage: { input_tokens: 1500, output_tokens: 50 },
  };
  assert.equal(readerHealth([row], limits).inspect, true);
  for (const field of ["input_tokens", "output_tokens"]) {
    for (const value of [0, -1, 0.5, null, undefined, true, "10"]) {
      const usage = { input_tokens: 10, output_tokens: 10, [field]: value };
      const health = readerHealth([row, { ...row, usage }], limits);
      assert.equal(health.mean, null);
      assert.equal(health.inspect, true);
    }
  }
});

test("Version monitoring separates missing usage, failed requests and observed overruns", () => {
  const limits = { p95_ms: 6000, mean_tokens: 800 };
  const row = {
    status: "assessed",
    elapsed_ms: 6000,
    usage: { input_tokens: 700, output_tokens: 100 },
  };
  assert.deepEqual(readerHealth([row], limits), {
    p95: 6000,
    mean: 800,
    failures: 0,
    inspect: false,
  });
  assert.equal(
    readerHealth([{ ...row, elapsed_ms: 6001 }], limits).inspect,
    true,
  );
  assert.equal(
    readerHealth(
      [{ ...row, usage: { input_tokens: 802, output_tokens: 4 } }],
      limits,
    ).inspect,
    true,
  );
  assert.equal(readerHealth([row, { ...row, usage: null }], limits).mean, null);
  assert.equal(
    readerHealth([row, { status: "unknown" }], limits).inspect,
    true,
  );
  assert.equal(readerHealth([{ status: "pending" }], limits).p95, null);
});
