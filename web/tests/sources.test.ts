// @vitest-environment node
import { test, expect } from "vitest";
import { execFileSync } from "node:child_process";
import { stateSchema } from "../src/app/contracts";
import { approval, proposal, lookup } from "../src/features/sources/contracts";

test("Python probe and merchant receipts preserve scope and provenance with fake transports", () => {
  const raw = execFileSync(
    "python3",
    [
      "-B",
      "-c",
      `
from tests.test_probes import ProbeTests
from tests.test_acquisition import AcquisitionTests
import json
for t in (ProbeTests(), AcquisitionTests()):
    t.setUp()
    try:
        if isinstance(t,AcquisitionTests):
            t.save()
            p=t.plan(handle="pods")
        else:
            p=t.plan()
        print(json.dumps(p))
        t.approve(p)
        print(json.dumps(t.state()))
    finally:
        t.doCleanups()
`,
    ],
    { cwd: "..", encoding: "utf8" },
  )
    .trim()
    .split("\n")
    .map((line): unknown => JSON.parse(line));
  const plan = proposal.parse(raw[0]),
    state = stateSchema.parse(raw[1]);
  expect(state.probes?.[0]?.id).toBe(plan.id);
  expect(state.probes?.[0]?.usage?.requests).toBe(1);
  const discarded = stateSchema.parse({
    ...state,
    probes: [
      {
        ...state.probes?.[0],
        artefact: null,
        status: "discarded",
        usage: { requests: 1, input_tokens: 54, output_tokens: 79 },
      },
    ],
  });
  expect(discarded.probes?.[0]?.usage?.input_tokens).toBe(54);
  expect(discarded.probes?.[0]?.usage?.provider_ids).toBeUndefined();
  expect(
    stateSchema.safeParse({
      ...state,
      probes: [{ ...state.probes?.[0], usage: { requests: 1 } }],
    }).success,
  ).toBe(false);
  expect(state.observations?.[0]?.probe).toBe(plan.id);
  expect(state.observations?.[0]?.source_time).toBeTruthy();
  const merchant = lookup.parse(raw[2]),
    receipt = stateSchema.parse(raw[3]).collections?.[0];
  expect(receipt?.id).toBe(merchant.id);
  expect(receipt?.plan.target).toEqual(merchant.target);
  expect(receipt?.source_revision).toBeTruthy();
  expect(
    approval.safeParse({ id: plan.id, revision: 1, approve: false }).success,
  ).toBe(false);
  expect(proposal.safeParse({ ...plan, cost: null }).success).toBe(false);
});
