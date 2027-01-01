import { test } from "vitest";
import assert from "node:assert/strict";
import { coverage, provenance } from "../src/observationHistory";

test("Corrections replace the finding and retries keep the assignment", () => {
  const initial = {
    id: "1",
    assignment: "a",
    status: "timed_out",
    origin: "research_probe",
  } as const;
  const retry = {
    ...initial,
    id: "2",
    status: "observed" as const,
    retry_of: "1",
  };
  const correction = {
    ...retry,
    id: "3",
    correction_of: "2",
    status: "failed" as const,
  };
  const other = {
    ...retry,
    id: "4",
    assignment: "b",
    origin: "unknown" as const,
  };
  const result = coverage([initial, retry, correction, other]);
  assert.equal(result.latest.size, 2);
  assert.equal(result.attempts, 3);
  assert.equal(result.missing, 1);
  assert.equal(result.probes, 0);
  assert.equal(result.shoppers, 0);
  assert.equal(result.unknown, 1);
  assert.equal(result.corrected.has("2"), true);
});

test("Legacy briefs and unresolved reference gaps remain visible", () => {
  assert.equal(provenance(null), "Unknown origin");
  const description = provenance(
    {
      origin: "research_probe",
      permission: "unknown",
      merchant: {
        same_day: false,
        variant_confirmed: false,
        revision: "historic",
        permission: "unknown",
      },
    },
    true,
  );
  for (const phrase of [
    "Superseded",
    "Research probe",
    "Permission unconfirmed",
    "Different dates",
    "Intended variant ID unconfirmed",
    "Merchant permission unconfirmed",
  ])
    assert.ok(description.includes(phrase));
});
